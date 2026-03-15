"""
FastAPI routes for the inventory REST API.

Endpoints:
  GET    /items                    List items (filter by room, category, status)
  GET    /items/{barcode}          Get single item
  POST   /items                    Receive a new item (assigns barcode)
  PUT    /items/{barcode}          Update item (move, change status, etc.)
  PUT    /items/{barcode}/position Update 3D position from simulation
  DELETE /items/{barcode}          Remove/dispose item
  GET    /items/{barcode}/history  Audit trail for an item
  GET    /report                   Summary statistics
  GET    /health                   Health check
"""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

try:
    from .models import Item, Location, History, BarcodeCounter
except ImportError:
    from models import Item, Location, History, BarcodeCounter

router = APIRouter()

# Will be set by server.py at startup
_Session = None

ROOM_PREFIXES = {
    "receiving": "RCV",
    "store_room": "STR",
    "lab": "LAB",
    "office": "OFF",
    "kitchen": "KIT",
}


def set_session_factory(session_factory):
    global _Session
    _Session = session_factory


def _get_session():
    if _Session is None:
        raise RuntimeError("Database not initialized")
    return _Session()


# ---------------------------------------------------------------------------
# Pydantic models for request/response
# ---------------------------------------------------------------------------

class ItemCreate(BaseModel):
    name: str
    category: str
    asset_type: str
    weight_kg: float = 0.0
    room: str = "receiving"
    location_barcode: str = ""    # LOC-xxx barcode
    location_detail: str = ""

class ItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    current_room: Optional[str] = None
    location_barcode: Optional[str] = None
    location_detail: Optional[str] = None
    status: Optional[str] = None
    weight_kg: Optional[float] = None

class LocationCreate(BaseModel):
    barcode: str                  # e.g., LOC-STR-R1S2
    room: str                     # receiving, store_room, lab, etc.
    zone: str = ""                # ShelfRow1, Bench3, Counter
    spot: str = ""                # Shelf_2, TOP, Drawer_1
    description: str = ""         # "Store Room, Row 1, Shelf 2"
    position_x: float = 0.0
    position_y: float = 0.0
    position_z: float = 0.0
    capacity: int = 0

class PositionUpdate(BaseModel):
    x: float
    y: float
    z: float

class ItemResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: int
    barcode_id: str
    name: str
    category: str
    asset_type: str
    current_room: str
    location_detail: str
    status: str
    position: dict
    weight_kg: float
    received_date: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _next_barcode(session) -> str:
    """Generate next item barcode: ITM-YYYY-NNNNN (location-independent)."""
    prefix = "ITM"
    year = datetime.now().year
    counter = session.query(BarcodeCounter).filter_by(prefix=prefix).first()
    if not counter:
        # Start after any existing items to avoid collisions with migrated data
        max_existing = session.query(Item).count()
        counter = BarcodeCounter(prefix=prefix, next_number=max_existing + 1)
        session.add(counter)
    barcode = f"{prefix}-{year}-{counter.next_number:05d}"
    counter.next_number += 1
    return barcode


def _add_history(session, item, action, from_room="", to_room="",
                 from_location="", to_location="",
                 from_status="", to_status="", details=""):
    entry = History(
        item_id=item.id,
        barcode_id=item.barcode_id,
        action=action,
        from_room=from_room,
        to_room=to_room,
        from_location=from_location,
        to_location=to_location,
        from_status=from_status,
        to_status=to_status,
        details=details,
        position_x=item.position_x,
        position_y=item.position_y,
        position_z=item.position_z,
    )
    session.add(entry)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "Physical AI Simulation Inventory API"}


@router.get("/items")
def list_items(
    room: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    session = _get_session()
    try:
        q = session.query(Item)
        if room:
            q = q.filter(Item.current_room == room)
        if category:
            q = q.filter(Item.category == category)
        if status:
            q = q.filter(Item.status == status)
        total = q.count()
        items = q.offset(offset).limit(limit).all()
        return {
            "total": total,
            "items": [i.to_dict() for i in items],
        }
    finally:
        session.close()


@router.get("/items/{barcode}")
def get_item(barcode: str):
    session = _get_session()
    try:
        item = session.query(Item).filter_by(barcode_id=barcode).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found: {barcode}")
        return item.to_dict()
    finally:
        session.close()


@router.post("/items", status_code=201)
def receive_item(data: ItemCreate):
    session = _get_session()
    try:
        barcode = _next_barcode(session)
        # If location_barcode provided, look up the location to auto-fill room
        room = data.room
        loc_detail = data.location_detail
        if data.location_barcode:
            loc = session.query(Location).filter_by(barcode=data.location_barcode).first()
            if loc:
                room = loc.room
                loc_detail = loc.description or loc_detail
        item = Item(
            barcode_id=barcode,
            name=data.name,
            category=data.category,
            asset_type=data.asset_type,
            current_room=room,
            location_barcode=data.location_barcode,
            location_detail=loc_detail,
            status="received",
            weight_kg=data.weight_kg,
            received_date=datetime.now().strftime("%Y-%m-%d"),
        )
        session.add(item)
        session.flush()  # get the ID

        _add_history(session, item, "received",
                     to_room=data.room, to_status="received",
                     details=f"Received: {data.name}")

        session.commit()
        return item.to_dict()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.put("/items/{barcode}")
def update_item(barcode: str, data: ItemUpdate):
    session = _get_session()
    try:
        item = session.query(Item).filter_by(barcode_id=barcode).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found: {barcode}")

        # If location_barcode is provided, auto-resolve room from location
        new_room = data.current_room
        if data.location_barcode is not None:
            loc = session.query(Location).filter_by(barcode=data.location_barcode).first()
            if loc:
                new_room = loc.room
                if data.location_detail is None:
                    data.location_detail = loc.description

        # Track changes for history
        if new_room and new_room != item.current_room:
            _add_history(session, item, "moved",
                         from_room=item.current_room, to_room=new_room,
                         from_location=item.location_barcode,
                         to_location=data.location_barcode or "")
            item.current_room = new_room
        elif data.location_barcode and data.location_barcode != item.location_barcode:
            _add_history(session, item, "moved",
                         from_room=item.current_room, to_room=item.current_room,
                         from_location=item.location_barcode,
                         to_location=data.location_barcode)

        if data.status and data.status != item.status:
            _add_history(session, item, "status_change",
                         from_status=item.status, to_status=data.status)
            item.status = data.status

        if data.name is not None:
            item.name = data.name
        if data.category is not None:
            item.category = data.category
        if data.location_barcode is not None:
            item.location_barcode = data.location_barcode
        if data.location_detail is not None:
            item.location_detail = data.location_detail
        if data.weight_kg is not None:
            item.weight_kg = data.weight_kg

        session.commit()
        return item.to_dict()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.put("/items/{barcode}/position")
def update_position(barcode: str, data: PositionUpdate):
    session = _get_session()
    try:
        item = session.query(Item).filter_by(barcode_id=barcode).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found: {barcode}")

        item.position_x = data.x
        item.position_y = data.y
        item.position_z = data.z

        _add_history(session, item, "position_update",
                     details=f"Position: ({data.x:.1f}, {data.y:.1f}, {data.z:.1f})")

        session.commit()
        return item.to_dict()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.delete("/items/{barcode}")
def delete_item(barcode: str):
    session = _get_session()
    try:
        item = session.query(Item).filter_by(barcode_id=barcode).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found: {barcode}")

        _add_history(session, item, "disposed",
                     from_room=item.current_room, from_status=item.status,
                     to_status="disposed",
                     details="Item removed from inventory")
        item.status = "disposed"
        session.commit()
        return {"message": f"Item {barcode} disposed", "barcode_id": barcode}
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.get("/items/{barcode}/history")
def get_item_history(barcode: str):
    session = _get_session()
    try:
        item = session.query(Item).filter_by(barcode_id=barcode).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found: {barcode}")
        entries = (session.query(History)
                   .filter_by(barcode_id=barcode)
                   .order_by(History.timestamp.desc())
                   .all())
        return {
            "barcode_id": barcode,
            "name": item.name,
            "history": [e.to_dict() for e in entries],
        }
    finally:
        session.close()


@router.get("/report")
def get_report():
    session = _get_session()
    try:
        items = session.query(Item).filter(Item.status != "disposed").all()
        report = {
            "total": len(items),
            "by_room": {},
            "by_category": {},
            "by_status": {},
        }
        for item in items:
            report["by_room"][item.current_room] = report["by_room"].get(item.current_room, 0) + 1
            report["by_category"][item.category] = report["by_category"].get(item.category, 0) + 1
            report["by_status"][item.status] = report["by_status"].get(item.status, 0) + 1
        return report
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Location endpoints
# ---------------------------------------------------------------------------

@router.get("/locations")
def list_locations(room: Optional[str] = Query(None)):
    session = _get_session()
    try:
        q = session.query(Location)
        if room:
            q = q.filter(Location.room == room)
        locs = q.order_by(Location.barcode).all()
        return {"total": len(locs), "locations": [l.to_dict() for l in locs]}
    finally:
        session.close()


@router.get("/locations/{barcode}")
def get_location(barcode: str):
    session = _get_session()
    try:
        loc = session.query(Location).filter_by(barcode=barcode).first()
        if not loc:
            raise HTTPException(status_code=404, detail=f"Location not found: {barcode}")
        # Also return items currently at this location
        items = session.query(Item).filter_by(location_barcode=barcode).all()
        result = loc.to_dict()
        result["items"] = [i.to_dict() for i in items]
        return result
    finally:
        session.close()


@router.post("/locations", status_code=201)
def create_location(data: LocationCreate):
    session = _get_session()
    try:
        existing = session.query(Location).filter_by(barcode=data.barcode).first()
        if existing:
            raise HTTPException(status_code=409, detail=f"Location already exists: {data.barcode}")
        loc = Location(
            barcode=data.barcode,
            room=data.room,
            zone=data.zone,
            spot=data.spot,
            description=data.description,
            position_x=data.position_x,
            position_y=data.position_y,
            position_z=data.position_z,
            capacity=data.capacity,
        )
        session.add(loc)
        session.commit()
        return loc.to_dict()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.delete("/locations/{barcode}")
def delete_location(barcode: str):
    session = _get_session()
    try:
        loc = session.query(Location).filter_by(barcode=barcode).first()
        if not loc:
            raise HTTPException(status_code=404, detail=f"Location not found: {barcode}")
        # Check if any items are at this location
        item_count = session.query(Item).filter_by(location_barcode=barcode).count()
        if item_count > 0:
            raise HTTPException(status_code=409,
                                detail=f"Cannot delete: {item_count} items at this location")
        session.delete(loc)
        session.commit()
        return {"message": f"Location {barcode} deleted"}
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

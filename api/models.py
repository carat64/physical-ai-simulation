"""
SQLAlchemy models for the inventory database.

Tables:
  items      — current state of each tracked item
  locations  — barcoded physical locations throughout the building
  history    — audit trail of item movements and status changes

Barcode schemas:
  Items:     ITM-YYYY-NNNNN  (location-independent, sequential)
  Locations: LOC-<ROOM>-<DETAIL>  (fixed labels on physical spots)
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, Float, String, DateTime, ForeignKey,
    create_engine, event
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    barcode_id = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # reagent, consumable, sample, etc.
    asset_type = Column(String, nullable=False)  # USD asset name
    current_room = Column(String, nullable=False)
    location_barcode = Column(String, default="")  # LOC-xxx barcode of current location
    location_detail = Column(String, default="")    # human-readable location description
    status = Column(String, nullable=False, default="received")
    position_x = Column(Float, default=0.0)  # 3D position in scene (cm)
    position_y = Column(Float, default=0.0)
    position_z = Column(Float, default=0.0)
    weight_kg = Column(Float, default=0.0)
    received_date = Column(String, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    history = relationship("History", back_populates="item",
                           order_by="History.timestamp.desc()")

    def to_dict(self):
        return {
            "id": self.id,
            "barcode_id": self.barcode_id,
            "name": self.name,
            "category": self.category,
            "asset_type": self.asset_type,
            "current_room": self.current_room,
            "location_barcode": self.location_barcode,
            "location_detail": self.location_detail,
            "status": self.status,
            "position": {
                "x": self.position_x,
                "y": self.position_y,
                "z": self.position_z,
            },
            "weight_kg": self.weight_kg,
            "received_date": self.received_date,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Location(Base):
    """A barcoded physical location in the facility."""
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    barcode = Column(String, unique=True, nullable=False, index=True)
    room = Column(String, nullable=False)          # receiving, store_room, lab, office, kitchen
    zone = Column(String, default="")              # e.g., ShelfRow1, Bench3, Counter
    spot = Column(String, default="")              # e.g., Shelf_2, TOP, Drawer_1
    description = Column(String, default="")       # human-readable: "Store Room, Row 1, Shelf 2"
    position_x = Column(Float, default=0.0)        # 3D position in scene (cm)
    position_y = Column(Float, default=0.0)
    position_z = Column(Float, default=0.0)
    capacity = Column(Integer, default=0)          # 0 = unlimited
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "barcode": self.barcode,
            "room": self.room,
            "zone": self.zone,
            "spot": self.spot,
            "description": self.description,
            "position": {
                "x": self.position_x,
                "y": self.position_y,
                "z": self.position_z,
            },
            "capacity": self.capacity,
        }


class History(Base):
    __tablename__ = "history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    barcode_id = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)  # received, moved, status_change, position_update
    from_room = Column(String, default="")
    to_room = Column(String, default="")
    from_location = Column(String, default="")  # LOC barcode
    to_location = Column(String, default="")    # LOC barcode
    from_status = Column(String, default="")
    to_status = Column(String, default="")
    details = Column(String, default="")
    position_x = Column(Float, default=None)
    position_y = Column(Float, default=None)
    position_z = Column(Float, default=None)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    item = relationship("Item", back_populates="history")

    def to_dict(self):
        return {
            "id": self.id,
            "barcode_id": self.barcode_id,
            "action": self.action,
            "from_room": self.from_room,
            "to_room": self.to_room,
            "from_location": self.from_location,
            "to_location": self.to_location,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "details": self.details,
            "position": {
                "x": self.position_x,
                "y": self.position_y,
                "z": self.position_z,
            } if self.position_x is not None else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class BarcodeCounter(Base):
    """Tracks the next barcode number per prefix (ITM for items, LOC kept for legacy)."""
    __tablename__ = "barcode_counters"

    prefix = Column(String, primary_key=True)
    next_number = Column(Integer, default=1)


# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------

def get_engine(db_path):
    """Create a SQLAlchemy engine for the given SQLite path."""
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    # Enable WAL mode for better concurrent access
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    return engine


def init_db(db_path):
    """Create tables and return a session factory."""
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session

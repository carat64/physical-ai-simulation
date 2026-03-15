# Building Floor Plan

All dimensions in meters. Internal coordinates use centimeters (metersPerUnit = 0.01).

## Overall: ~20m x 18m

Origin (0,0,0) at southwest corner, floor level.
- X axis = East
- Y axis = Up
- Z axis = North

```
     0m        6m        14m       20m
     |         |         |         |
18m  +----+---------+----+---------+
     | Receiving   | Store Room    |  North
     | 6x8m       | 8x8m         |  (rooms 8m deep)
     | [loading   | [shelving     |
     |  dock NW]  |  rows]        |
10m  +----+-------+-------+-------+
     |          HALLWAY (2m)       |
 8m  +----------+--------+--------+
     |   Lab    | Office | Kitchen |  South
     | 10x8m   | 6x8m   | 4x8m   |  (rooms 8m deep)
     | [wheeled | [desks]| [ctr]  |
     | benches] |        |        |
 0m  +----------+--------+--------+
     0m        10m      16m      20m
```

## Room Details

### Receiving (NW corner)
- Footprint: X 0-6m, Z 10-18m
- Loading dock door on north wall (3m wide)
- Raised dock platform (4m x 1.5m, 60cm high) near north wall
- External ramp outside north wall
- Scanner/desk station near hallway door

### Store Room (NE area)
- Footprint: X 6-14m, Z 10-18m
- 6 shelf units in 2 rows of 3 with aisles
- Cabinet for high-value items

### Lab (SW area)
- Footprint: X 0-10m, Z 0-8m
- 4 wheeled lab benches in 2x2 grid
- Shelf for reagents along north wall
- Chemical storage cabinet

### Office (S center)
- Footprint: X 10-16m, Z 0-8m
- 2 desks with monitors
- 2 chairs, bookshelf, filing cabinet

### Kitchen (SE corner)
- Footprint: X 16-20m, Z 0-8m
- L-shaped counter along south and east walls
- Central table with chairs
- Supply cabinet

### Hallway
- Runs east-west: X 0-20m, Z 8-10m (2m wide)
- Connects all rooms
- Main entrance on south wall at X=10m

## Wall Construction
- Exterior walls: 20cm thick concrete
- Interior partitions: 20cm thick
- Ceiling height: 3m
- Standard doors: 1.2m wide x 2.4m tall
- Loading dock door: 3m wide x 2.4m tall

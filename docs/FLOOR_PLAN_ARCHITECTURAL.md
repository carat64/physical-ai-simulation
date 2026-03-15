# Architectural Floor Plan — Physical AI Simulation Facility

All dimensions in **feet** (converted from metric design).
Internal USD coordinates use **centimeters** (1 unit = 1 cm, metersPerUnit = 0.01).

## Conversion Reference
| Metric | Imperial |
|--------|----------|
| 1 m | 3.28 ft |
| 20 m (bldg width) | 65.6 ft |
| 18 m (bldg depth) | 59.1 ft |
| 20 cm (wall thickness) | 7.9 in |
| 3 m (ceiling height) | 9.8 ft |
| 1.2 m (door width) | 3.9 ft |
| 2.4 m (door height) | 7.9 ft |

## Overall Building: 65'-8" x 59'-1" (20m x 18m)

Coordinate system: X = East, Y = Up, Z = North. Origin at SW corner.

```
                          N
                          ^
                          |
     0'         19'8"           45'11"        65'8"
     |            |                |            |
     |            |                |            |
59'1"+============+================+============+ 59'1"
     |  LOADING   |                             |
     | DOCK DOOR  |                             |
     |  (9'10")   |                             |
     |            |                             |
     |  +---------+                             |
     |  | Dock    |                             |
     |  |Platform |                             |
     |  | 13'1"x  |                             |
     |  |  4'11"  |                             |
     |  +---------+                             |
     |            |                             |
     |            |                             |
     | RECEIVING  |        STORE ROOM           |
     |            |                             |
     | 19'8" x    |     26'3" x 26'3"          |
     |  26'3"     |                             |
     |            |                             |
     | [2 heavy   |   [6 shelf units            |
     |  duty      |    in 2 rows of 3           |
     |  racks]    |    with aisles]             |
     |            |                             |
     | [scanner   |   [high-value               |
     |  desk]     D    cabinet]                 |
     |            |                             |
32'10"+-----D-----+-------D-----+--D---+--D----+ 32'10"
     |                                         |
     |              HALLWAY  6'7" wide          |
     |              (runs full 65'8")           |
     |                                         |
26'3" +-----D------+---------D--+--D---+--D----+ 26'3"
     |             |            |      |        |
     |             |            |      |        |
     |             |            |      |        |
     |    LAB      |  OFFICE    |KITCHEN|       |
     |             |            |      |        |
     | 32'10" x    | 19'8" x   |13'1" |        |
     |  26'3"      |  26'3"    |x     |        |
     |             |            |26'3" |        |
     | [4 wheeled  | [2 desks   |      |        |
     |  lab        |  w/        |[L-   |        |
     |  benches    |  monitors] |ctr]  |        |
     |  in 2x2]    |            |      |        |
     |             | [2 chairs] |[tbl] |        |
     | [fume hood] |            |      |        |
     | [reagent    | [bookshelf]|[cab] |        |
     |  shelf]     | [filing    |      |        |
     | [chem cab]  |  cabinet]  |      |        |
     |             |            |      |        |
  0' +===== ENTRANCE (3'11") ===+======+========+ 0'
     0'          32'10"       52'6"   65'8"
                          |
                          v
                          S

     D = Door opening (3'11" wide x 7'11" tall)
     = = Exterior wall (7.9" thick)
     | or - = Interior wall (7.9" thick)
```

## Room Dimensions Detail

### Receiving (NW)
- Interior: 19'8" x 26'3" (6m x 8m)
- Loading dock door: 9'10" wide (3m) on north wall
- Dock platform: 13'1" x 4'11", raised 23.6" (60cm)
- External ramp: 8'2" x 6'7", rises to 23.6"
- Door to hallway: south wall, centered

### Store Room (NE area)
- Interior: 26'3" x 26'3" (8m x 8m)
- Door to hallway: south wall, centered
- Door to receiving: west wall, near hallway

### Lab (SW)
- Interior: 32'10" x 26'3" (10m x 8m)
- Door to hallway: north wall, centered
- Door to office: east wall, near hallway end

### Office (S center)
- Interior: 19'8" x 26'3" (6m x 8m)
- Door to hallway: north wall, centered
- Door to lab: west wall, near hallway end
- Door to kitchen: east wall, near hallway end

### Kitchen (SE)
- Interior: 13'1" x 26'3" (4m x 8m)
- Door to hallway: north wall, centered
- Door to office: west wall, near hallway end

### Hallway
- Runs east-west full building width: 65'8" x 6'7" (20m x 2m)
- Main entrance: south exterior wall at center, 3'11" wide

## Ceiling Height
- 9'10" (3m) throughout

## Camera Locations (10 stationary)
```
  CAM-RCV-01 (wall) ----+   CAM-STR-01 (ceil)   CAM-STR-02 (ceil)
                         |         *                    *
    RECEIVING            |           STORE ROOM
                         |
  CAM-RCV-02 (wall) ----+
  .............. HALLWAY ...............
  CAM-HALL-01 (ceil) *          CAM-HALL-02 (ceil) *

  CAM-LAB-01 (ceil)     CAM-LAB-02 (ceil)
        *                    *           CAM-OFF-01    CAM-KIT-01
      LAB                                 (wall)        (wall)
                              OFFICE       |    KITCHEN   |
```

## Robot
- Mobile robot (AMR): 23.6" x 17.7" (60cm x 45cm)
- Initial position: hallway center
- 4 driven wheels, front LiDAR, front camera

---

## Item Dimensions (all in feet/inches, original cm in parentheses)

### Furniture
| Item | W x H x D | Notes |
|------|-----------|-------|
| Shelf unit | 2'11" x 6'7" x 1'4" (90x200x40cm) | 5 shelves, kinematic |
| Heavy duty rack | 7'10" x 9'2" x 2'7" (240x280x80cm) | 4 levels, kinematic |
| Lab bench (wheeled) | 4'11" x 2'11" x 1'12" (150x90x60cm) | Dynamic, 66 lbs (30kg) |
| Office desk | 3'11" x 2'6" x 1'12" (120x75x60cm) | Kinematic |
| Office chair | 1'6" x 2'8" x 1'5" (45x82x42cm) | Dynamic, 22 lbs (10kg) |
| Kitchen table | 2'7" x 2'6" x 2'7" (80x75x80cm) | Kinematic |
| Kitchen counter | 9'10" x 2'11" x 1'12" (300x90x60cm) | L-shape, kinematic |
| Cabinet | 2'7" x 5'11" x 1'4" (80x180x40cm) | 3 internal shelves, kinematic |

### Scientific Equipment
| Item | Approximate Size | Notes |
|------|-----------------|-------|
| Microscope | 7.9" x 15.7" x 9.8" (20x40x25cm) | Dynamic, 11 lbs |
| Fume hood | 3'11" x 3'3" x 2'4" (120x100x70cm) | Kinematic, glass sash |
| Centrifuge | 1'2" x 1'3" x 1'2" (35x37x35cm) | Dynamic, 17.6 lbs |
| Pipette rack | 5.9" x 9.8" x 3.9" (15x25x10cm) | Dynamic, 1.1 lbs |
| Monitor | 2'0" x 1'10" x 7.1" (62x56x18cm) | Dynamic, 8.8 lbs |
| Barcode scanner | 2.0" x 6.3" x 4.3" (5x16x11cm) | Dynamic, 0.66 lbs |

### Supply Items
| Item | W x H x D | Weight |
|------|-----------|--------|
| Cardboard box (S) | 11.8" x 7.9" x 5.9" (30x20x15cm) | 2.2 lbs |
| Cardboard box (M) | 17.7" x 11.8" x 11.8" (45x30x30cm) | 6.6 lbs |
| Cardboard box (L) | 23.6" x 15.7" x 15.7" (60x40x40cm) | 17.7 lbs |
| Reagent bottle | 3.1" dia x 7.9" (8cm x 20cm) | 1.1 lbs |
| Sample container | 1.2" dia x 3.1" (3cm x 8cm) | 0.11 lbs |
| Supply crate | 15.7" x 9.8" x 11.8" (40x25x30cm) | 4.4 lbs |
| Pallet (Euro) | 3'11" x 5.5" x 2'7" (120x14x80cm) | 55 lbs |

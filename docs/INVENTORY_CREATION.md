Creating items from the Web UI — the item goes into the database only. It won't appear in Isaac Sim   
  automatically because the web app can't modify the USD stage. To see it in Isaac Sim:
  1. Copy the barcode from the web UI (e.g., ITM-2026-00021)
  2. In the extension, paste it in the Barcode field
  3. Click "Spawn on Stage" — it creates the 3D object with all barcode attributes

  Creating items from the Isaac Sim extension — now auto-spawns on the stage AND writes to the database.
   The barcode auto-fills in the Barcode field after receive.

  Existing items with empty barcodes — these were placed by the generators before the inventory system  
  existed. You can link them by:
  1. Select the item in the viewport
  2. Enter its barcode in the Barcode field
  3. Click "Tag Selected Prim"

  The "Spawn on Stage" error is now fixed — if the prim already exists, it just updates position and    
  attributes instead of trying to create a duplicate.


  next iteration:
   1. Items now spawn under /World/Inventory/ — avoids composition arc issues with room references       
  2. Spawned items auto-select — so you can press F to focus on them immediately
  3. Duplicate spawns handled gracefully — updates position instead of erroring
  4. Asset file existence verified before attempting to reference

  Now, to your bigger point about locations — you're absolutely right. Here's the vision we should build
   toward:

  How Location Workflow Should Work

  Physical facility has printed barcode labels at each location:
  - LOC-STR-R1S2 printed and stuck on Store Room shelf
  - LOC-LAB-B3-TOP printed and stuck on Lab Bench 3

  Receiving workflow:
  1. Package arrives → scan package barcode (or assign one: ITM-2026-00021)
  2. Walk to destination → scan location barcode on the shelf (LOC-STR-R1S2)
  3. System logs: "ITM-2026-00021 placed at LOC-STR-R1S2" → auto-resolves to Store Room, Row 1, Shelf 2 

  Finding an item:
  - Search "Potassium Chloride" on web UI
  - See: "Location: Store Room, Row 1, Shelf 2 (LOC-STR-R1S2)"
  - No coordinates needed — just go to that shelf

  The x/y/z coordinates are only for the simulation to know where to render the item. The human-facing  
  interface should always show the location description.
# City-Parkhaus am ZOB — Verified Complete Spatial Blueprint (DO NOT RE-EXPLORE!)

All world coordinates, existing GLB elevations, ramp spans, and engine collider rules below have ALREADY been verified against `zob_visviva_sports.glb`, `build_z5_parkhaus_visviva_v11.py`, and `src/render/landmarks.cpp` + `src/sim/scenery_collider.cpp`. Jump STRAIGHT into writing `build_parkhaus_interior.py` and building `bz_zob_parkhaus_interior.glb`!

## 1. Anchor & Coordinate Transform (`zob_visviva_sports.glb` & `bz_zob_parkhaus_interior.glb`)
- Anchor in `landmarks.json`: `x = 641.7, z = -86.9, yawDeg = 0.0, scale = 1.0`, `anc_y = 209.6304` (exact live FSB ground at anchor).
- Blender local `(bx, by, bz)` -> Engine world `(wx, wy, wz)` (glTF Y-up):
  - `wx = 641.7 + bx`
  - `wy = 209.6304 + bz`
  - `wz = -86.9 - by`  (so `by = -86.9 - wz`)
- Full Parkhaus footprint: `wx = 613.9..682.3`, `wz = -90.1..-52.05`.

## 2. Verified Split-Level (`d'Humy`) Deck Elevations (`wy` in meters)
- **North half** (`wx = 613.9..682.3, wz = -90.1..-73.5`) & **SE half** (`wx = 654.1..677.3, wz = -73.5..-52.05`) & **Central sunken entry lane** (`wx = 647.65..654.1, wz = -73.5..-52.05`):
  - `N/SE-EG` = `208.6504` (`bz = -0.98`)
  - `N/SE-OG1` = `211.0904` (`bz = +1.46`)
  - `N/SE-Roof` = `213.5304` (`bz = +3.90`)
- **SW Raised half** (`wx = 626.05..654.1, wz = -73.5..-52.05`) & **West Landing** (`wx = 614.25..620.85, wz = -67.70..-61.10`):
  - `SW-EG` = `209.8504` (`bz = +0.22`)
  - `SW-OG1` = `212.3104` (`bz = +2.68`)
  - `SW-Roof` = `214.7304` (`bz = +5.10`)
- Clear vertical inter-deck height: `2.44 m` (plenty for all passenger cars & FPV drone!).

## 3. Verified Ramps & Drive-In Entrances (ALL MUST BE SMOOTH `FS_DRIVABLE_*` DECKS!)
1. **South-Central Street Entry Ramp** (`wx = 647.70..654.10`, `wz = -53.25..-44.10`):
   - Connects street/ZOB road (`~209.30` at `wz = -44.10`) smoothly down into central sunken lane `N/SE-EG = 208.65` at `wz = -53.25`.
   - **CRITICAL EXISTING OBSTRUCTION FOUND IN `zob_visviva_sports.glb`!**
     - In `build_z5_parkhaus_visviva_v11.py`, `facade_pier_xs` includes `bx = 8.35` (`wx = 650.05`, width `0.36 m`, `wz = -52.35..-51.88`, `wy = 207.53..215.65`), which puts a concrete pier DEAD CENTER inside the south-central entry ramp portal (`wx = 647.7..654.1`)!
     - **FIX REQUIRED**: Remove/skip `bx = 8.35` from `facade_pier_xs` (and its galvanized rod if hanging below lintel) in `build_z5_parkhaus_visviva_v11.py` AND cleanly update `zob_visviva_sports.glb` (via rebuild or surgical GLB triangle removal of that single `x in [649.85, 650.25], z in [-52.40, -51.85], y < 210.55` pier) so the `6.4 m` wide south entry portal is 100% unobstructed! (Verify `zob_visviva_sports.glb` stays `<= 3.45 MiB` & passes `audit_all_redzone_master.py`!)
2. **SW Exterior Approach Ramp** (`wx = 620.85..626.05`, `wz = -67.30..-51.99`):
   - Connects SW driveway apron (`wz = -51.99..-57.77`, `wy ~ 209.64..210.06` -> SW-EG `209.85` at `wx = 626.0`) and SW corner ramp (`wz = -67.30..-62.30`, `wy = 208.69..209.64`).
3. **West Cross-Ramps** (`wx = 614.25..620.85`, `wz = -74.70..-67.70`, width `6.6 m`, length `7.0 m`):
   - Connects North decks (`wz = -74.70`) <-> West Landing (`wz = -67.70`) <-> SW decks:
     - `N-EG (208.65)` <-> `SW-EG (209.85)`
     - `N-OG1 (211.09)` <-> `SW-OG1 (212.31)`
     - `N-Roof (213.53)` <-> `SW-Roof (214.73)`
4. **East/SE Internal Half-Story Connecting Ramps** (`wx = 654.30..666.30`, `wz = -73.10..-69.40`, length `12.0 m`, width `>= 3.8 m` -> `wz = -73.30..-69.20`):
   - `SW-EG (209.85)` at `wx = 654.30` -> `N-OG1 (211.09)` at `wx = 666.30` (+1.24 m over 12 m = 10.3% grade!)
   - `SW-OG1 (212.31)` at `wx = 654.30` -> `N-Roof (213.53)` at `wx = 666.30` (+1.22 m over 12 m = 10.2% grade!)
   - Verify continuous drive loop: South street -> `N/SE-EG (208.65)` -> West Cross-Ramp -> `SW-EG (209.85)` -> SE Internal Ramp -> `N/SE-OG1 (211.09)` -> West Cross-Ramp -> `SW-OG1 (212.31)` -> SE Internal Ramp -> `N/SE-Roof (213.53)` -> West Cross-Ramp -> `SW-Roof (214.73)`! Every single floor is 100% continuously reachable by car AND FPV drone!

## 4. CRITICAL ENGINE RULES (DO NOT VIOLATE!)
1. **NO INVISIBLE `FS_COLLIDER*` MESHES IN GLB!** `gltf::buildObject()` renders EVERY mesh primitive in a GLB!
   - Only export **VISIBLE** meshes in `bz_zob_parkhaus_interior.glb` (`FS_DRIVABLE_*` epoxy/concrete deck surfaces + visible interior architectural props: painted columns with yellow/black chevron bumpers, white parking stall lines, `2.00 m` height bar, red/white ticket barrier arm `Einfahrt / Ausfahrt`, `Kassenautomat` pay station, glowing `FREI / P1 / P2 / Ausfahrt` LED signs, ceiling LED light tubes, concrete wheel-stops, directional road arrows, stair/elevator vestibule doors, perimeter low parapet curbs!).
   - Put ALL solid 3D vertical-bounded wall/pillar/parapet/staircore collisions in **`collisionBoxes` (`minX, maxX, minZ, maxZ, minY, maxY`)** AND all drivable floors/ramps in **`drivableDecks`** in `landmarks.json` (plus `FS_DRIVABLE_*` meshes which the engine also loads automatically via `drivableDecks` or deck mesh!). Double-check how `src/sim/drivable_parkhaus_test.cpp` or `src/render/landmarks.cpp` consumes `drivableDecks` & `collisionBoxes`!
2. **FSB Ring Suppression WITHOUT Breaking `mask_overlaps == 0`**:
   - `zob_visviva_sports` ALREADY has mask `minX:584.5, maxX:699.0, minZ:-118.0, maxZ:-55.5` covering FSB rings 301/302/303.
   - Add 3D vertical-bounded `collisionBoxes` to `zob_visviva_sports` (Visviva Sports pavilion, Orthopaedie, NE stair/elevator core, north/west outer walls — leaving open Parkhaus drive portals & decks clear!), so `zob_visviva_sports.hasOwnCollision()` becomes `true` and suppresses stock FSB rings 301/302/303 cleanly!
   - Give `bz_zob_parkhaus_interior` `masks: []` (`0` mask overlaps!) + its own 3D `collisionBoxes` + `drivableDecks`.
3. **Deliverables**:
   - `docs/game_assets/landmarks/bz_zob_parkhaus_interior.glb` (`<= 3.45 MiB`, SOF0 JPEG/PNG, 0 Cyrillic, 0 road_hits, 0 mask_overlaps).
   - Updated `docs/game_assets/landmarks.json` (under `flock /tmp/drivesim_landmarks.lock`) + `collision_boxes/parkhaus_zob_collisions.json` + `audit_all_redzone_master.py` = 100% GREEN.
   - `microzones/interiors_parkhaus_zob/fpv_parkhaus_waypoints.json` (verified unobstructed 3D FPV drone fly-through waypoints entering South Portal -> North EG -> West Ramp -> SW EG -> SE Ramp -> OG1 -> Roof -> spiral out!).
   - C++ physics test `drivable_parkhaus_test` PASS (`FS_JOBS=2 ./tools/t.sh drivable_parkhaus_test`) proving a vehicle drives smoothly from South street entry all the way up through EG, SW-EG, OG1, SW-OG1, Roof, SW-Roof with 0 falls & 0 invisible wall hits!
   - 5+ full-world EGL QA renders (`flock /tmp/drivesim_engine_qa.lock ...`) showing: (1) unobstructed South entry portal + barrier + `2.00m` height bar, (2) EG interior parking bays + LED tubes + chevron pillars + `Kassenautomat`, (3) West cross-ramp view, (4) SE internal ramp EG->OG1 view, (5) Roof deck open-air parking + Baunatal skyline!

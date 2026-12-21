# KS-033 — Frankfurter Straße Nord (Tier 2, Südstadt)

## Identity & Bounds
- **Sector**: `KS-033` — Frankfurter Straße Nord (Tier 2, Südstadt)
- **World bbox**: `[5100, 5800, -6000, -5450]` | **Anchor**: `(5450, -5725)` | **Terrain Y**: `140.7–175.1 m` (anchor `165.08 m`)
- **Tiles**: `[[410, 388], [410, 389], [411, 388], [411, 389]]`
- **Supersedes**: `['kassel_frankfurter_str_suedstadt']`
- **Neighbors**: `KS-028`, `KS-032`, `KS-034`, `KS-035`
- **Ground-truth scale**: 180 LoD2 buildings (`area=15,719 m²`, median height `6.5 m`, max `16.9 m`), 635 matched LoD2+OSM building footprints, 138 FSB roads, 59 FSB junctions, 3 FSB stops, 10 OSM tramway ways, 31 crossings, 8 named OSM shops.

## Key Urban Features (from DOP20 + OSM + Street Refs)
1. **Frankfurter Straße B3 Tram Corridor**:
   - Runs NW→SE diagonally across the sector: `(5615, -5405)` → `(5698, -5659)` → `(5720, -5668)` → `(5767, -5751)` → `(5836, -5905)` → `(5920, -6024)`.
   - Double KVG tram tracks in the center of the roadway with overhead catenary masts and contact wires.
   - **Heinrich-Heine-Straße/Universität** tram/bus stop (`place_idx 1149`) with platforms at `(5721.5, -5693.5)` and `(5754.6, -5735.5)`, glass/dark-steel KVG shelters (`commons_06.jpg`), NVV stop pylons, platform curbs, tactile paving.
2. **Heinrich-Heine-Straße**:
   - Connects across Frankfurter Straße at `(5767, -5751)` and branches SW through `(5671, -5855)` → `(5492, -5989)` and east toward `(5880, -5669)`.
3. **Südstadt Commercial Corridor**:
   - Ground-floor shops & retail along Frankfurter Straße: Edeka Aschoff (`5576, -5459`), Ducati (`5634, -5550`), Pool Service Kassel (`5679, -5518`), REWE To Go / Aral (`5691, -5690`), Hip Hair (`5729, -5649`), TEDi (`5765, -5722`), FarmerTec (`5691, -5744`), Asia-Imbiss Große Mauer (`5793, -5774`), Barbier Shop Pfeil (`5309, -5779`).
   - Building typology from `commons_07.jpg` (Frankfurter Str. 88) & `commons_08.jpg` (Eckgebäude Frankfurter Str. 108) & `commons_09.jpg`: 4–6 storey Mietshäuser / mixed-use perimeter blocks with cream/warm plaster & brick-sand facades, bay windows/balconies, red clay or grey slate pitched/mansard roofs, ground-floor shopfronts with signs and awnings.
4. **Institutional & Civic Landmarks**:
   - **Markuskirche** at `(5253, -5662)` (Richard-Wagner-Straße) — church with pitched slate roof & tall tower/spire visible in aerial.
   - **Auefeldschule / Turnhalle** at `(5291, -5630)` — large school hall.
   - **AWO-Altenzentrum / Käthe-Richter-Haus** at `(5526, -5688)` — large institutional complex (10.65 m height, 1278 m² footprint).
   - Large apartment/commercial perimeter block `relation/3440943` at `(5763, -5855)`.

## Sub-Block Partition Plan (4 Disjoint GLBs, <= 2.20 MiB each)
1. **`ks033_nw_quarter`** (`x < 5450, z > -5725`, ~181 blds): NW residential quarter including Markuskirche bespoke tower/nave, Auefeldschule Turnhalle, Richard-Wagner-Straße & Körnerstraße perimeter blocks, courtyards, street trees, lamps, hedges, crosswalks.
2. **`ks033_ne_institutional`** (`x >= 5450, z > -5725`, ~97 blds): NE sector with Käthe-Richter-Haus / AWO complex, Ducati / Edeka Aschoff / Aral commercial corridor ground floors, north section of Frankfurter Straße tram line, catenary masts, sidewalk trees & furniture.
3. **`ks033_sw_residential`** (`x < 5450, z <= -5725`, ~237 blds): SW dense Südstadt residential blocks along Heinrich-Heine-Straße west & Tischbeinstraße, gabled Gründerzeit blocks with balconies, hedges, trees, sidewalk lamps, crosswalks.
4. **`ks033_se_commercial_corridor`** (`x >= 5450, z <= -5725`, ~120 blds): SE Frankfurter Straße commercial/tram hero corridor — Heinrich-Heine-Straße/Universität tram stop platforms, 2 KVG glass shelters, NVV pylons, tram tracks & catenary wires/masts, crosswalk, shopfronts (FarmerTec, Asia-Imbiss, TEDi), large block `relation/3440943`, street trees, benches, planters, bollards.

## Street Reference Takeaways
- `commons_06.jpg`: Tram stop Heinrich-Heine-Str. — dark steel/glass shelters on raised platform alongside middle of Frankfurter Str, catenary wires overhead, cream/sandstone 5-storey Mietshäuser with ground-floor shops across street.
- `commons_07.jpg`: Frankfurter Str. 88 — cream plaster apartment block, boxy bay window, balconies, red clay tile pitched roof, shop awning at ground level.
- `commons_08.jpg`: Frankfurter Str. 108 — prominent corner apartment building, warm plaster/brick, ground-floor retail signage.
- `commons_09.jpg`: Frankfurter Str. 101 — light plaster upper floors, grey commercial plinth, wide concrete-block sidewalk with granite curb and street trees.
- `aerial_dop20.jpg`: Diagonal Frankfurter Straße corridor from top-center to bottom-right with tram median; dense red/grey pitched roofs on left (NW & SW) with green courtyards; larger flat-footprint institutional buildings near `(5526, -5688)` and `(5630, -5712)`.

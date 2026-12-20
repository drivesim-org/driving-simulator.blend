# KS-081 - Nordstadt West / Wolfhager Strasse Sued

## Sector Ground Truth & Visual Survey
- **BBox**: `[5100, 6000, -7480, -7900]` (1000 m x 420 m), Tier 3 Nord-Holland.
- **Terrain**: Rises steeply from ~159 m in the Wolfhager Strasse industrial basin (z ~ -7900..-7640) to ~183 m on the southern ridge (z > -7600, Joseph-Beuys-Strasse / Fraunhofer IEE plateau), max 202.7 m in SW corner.
- **LoD2 / OSM**: 181 matched buildings (154 in-bbox LoD2, 78 OSM); 9 malformed/duplicate records dropped (xnf2, xnfn, uL0G, uKXc, xnLh, xnm2, xnfU, xneR, xnf9); 88 cleaned unique footprints; **89 modeled shells** (87 matched + uLl7 split into 2 asphalt-clear wings).
- **Tall / Hero Landmarks**:
  1. **uLl7 (x=5221, z=-7799; 12,322 m2, 61.08 m)** - West Henschel Works Kraftzentrale. Cycle 1 accidentally dropped the hull due to FSB service road #39 crossing it; Cycle 2 builds two verified asphalt-clear wings (`ULL7_NORTH` 6,144 m2 @ 15.5 m + `ULL7_SOUTH` 5,408 m2 @ 12.5 m) and a sculpted **61.08 m tapered octagonal brick chimney** at (5210,-7772): stepped boiler-house pedestal 10.5 m, octagonal shoulder, 5 bracing bands, vertical ribs, 3 rows of tall lancets on 4 cardinal faces, cornice and dark steel lantern crown + flue (GLB local peak 65.4 m).
  2. **xnfM (x=5704, z=-7811; 927 m2, 46.12 m)** - North industrial tower rebuilt as tapered octagonal brick flue tower (r 3.9 -> 2.35 m) with 4 bracing bands, ribs, lancets and steel lantern crown on 13.85 m base hall (GLB local peak 47.4 m).
  3. **uLih (x=5676, z=-7898; 13,264 m2, 17.86 m)** and **xneZ (x=5634, z=-7693; 8,428 m2, 18.65 m)** - Huge Henschel/Rothenditmold brick halls with 2-3 rows of framed multi-bay industrial windows, pilasters, string courses, north-light sawtooth roof rows, 4 loading docks, HVAC, roof vents, solar strips and "HENSCHEL"/"ROTHENDITMOLD" signboards.
  4. **way/984724352 Fraunhofer IEE (x=5954, z=-7516)** & **way/165013634 DIAkom Kassel (x=5947, z=-7747)** - Modern office/commercial blocks with full ribbon curtain-wall glazing, non-emissive SpandrelPanelDE spandrels, mullions, rooftop HVAC, solar arrays and signboards.
  5. **Heilhaus cluster** (Mehrgenerationenhospiz im Heilhaus `1hDMX`, Heilhaus `uLmy`, Haus unter der Kastanie `X7hG`) - pitched-roof buildings with dentil chimneys, ridge caps, dormers, shopfronts/awnings (`HEILHAUS`, `CAFE KASTANIE`, `HAUSGERAETE`), Haustuer entry doors and Hero 3D recessed windows + metal-railing balcony.
  6. **Fraunhofer Institut bus stop** (NVV stop at x~5667, z~-7545) with glass bus shelter, NVV pylon, benches and nearby sidewalk.

## Cycle 2 Sub-Block Architecture (4 disjoint GLBs <= 2.20 MiB)
- `ks081_west_henschel_works` (x 5100..5500, z -7900..-7480): 36 shells, **2.11 MiB**, 18,650 tris - uLl7 N/S wings + 61 m octagonal Kraftzentrale chimney, uLhF/G/H, hDMX, Heilhaus; 36 trees (linden/oak/birch/conifer), 5 lamps, 4 furniture, 2 hedges, 1 car, 6 pits, 2 sidewalks, 4 curbs, zebra crossing.
- `ks081_north_henschel_halls` (x 5500..5840, z -7900..-7755): 16 shells, **1.67 MiB**, 10,856 tris - uLih, 46 m xnfM tower, 019LiU, xnf0, xnfO, xneN, R01/R02; 30 trees, 5 lamps, 4 furniture, 2 hedges, 2 cars, 6 pits, 1 sidewalk, 2 curbs, zebra.
- `ks081_mid_rothenditmold` (x 5500..5840, z -7755..-7480): 24 shells, **2.01 MiB**, 14,493 tris - xneZ, xneX, xneY, xnf1/3/7/N, Fraunhofer shelter + pylon + benches; 36 trees, 6 lamps, 4 furniture, 3 hedges, 1 car, 8 pits, 1 sidewalk, 3 curbs, zebra.
- `ks081_east_iee_diakom` (x 5840..6000, z -7900..-7480): 13 shells, **1.60 MiB**, 9,827 tris - Fraunhofer IEE, DIAkom Kassel, SE service/industrial; 32 trees, 6 lamps, 5 furniture, 2 hedges, 2 cars, 8 pits, 3 sidewalks, 4 curbs, zebra.

## Technical Notes
- Footprints from LoD2/OSM polygons, collinear-simplified (>=88% area preserved), shrunk only where needed to clear GM_ASPHALT with both edge+pad sampling and collision-OBB 3x3 interior check. uLl7 explicitly split around service road #39 into two verified clear wings.
- Live triangle-cap governor per zone (cap ~13.7k-14.3k + 850-1,500 reserve) guarantees every GLB stays <= 2.11 MiB while filling dense detail.
- Industrial facades: custom framed `THA7WindowAtlasDE` windows with proud mullions/transoms/sills/lintels; vertical brick/concrete pilasters, horizontal string courses; north-light sawtooth roof rows; loading docks with canopies; rooftop HVAC + cylindrical vents; solar strips.
- Residential: pitched-roof chimneys, ridge caps, dormers, shopfronts/awnings, entry doors, compact windows + deep hero window grids/balcony.
- StVO signs use a custom grounded builder (`add_stvo_sign_clean`): mapkit's built-in `add_stvo_sign` had a double-offset bug placing its 2 mounting clamps ~6-7 m in the air (caused 6 levitation failures in first Cycle 2 attempt); custom builder places clamps in consistent world Y (0 levitation).
- RM_ZebraWhiteDE crosswalks auto-fit contiguous asphalt span at +0.018 m; sidewalks use smooth_profile filter (step <= 0.032, curv <= 0.05).
- 134 native `tree_*_lod1.glb` instances (linden 50, birch 34, oak 33, conifer 17) registered with 0 spacing violations; masks exactly partition sector bbox.

## Cycle 2 Audit Result
- **100% PASS**: 4 GLBs 1.599-2.110 MiB (all <= 2.20 MiB), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, 0 tree violations, sacred THA 6/6, 0 Cyrillic/forbidden tokens, 138 registered entries (4 GLBs + 134 trees).

## Follow-ups for Cycle 3
- Add ~24 more parked cars + bays; connect uLl7 north/south wings visually via steel truss pipe bridge over service road; expand yard aprons/dock canopies/containers; more sidewalk/curb segments in Zones B/C; larger signboards; chimneys/vents on flat small buildings.

---

## Cycle 3 Sub-Block Architecture (5 strictly disjoint GLBs <= 2.20 MiB)
- **Split of former West zone**: former `ks081_west_henschel_works` (x 5100..5500, over 16.2k tri budget after Cycle 3 upgrades) split on clean gap x=5281 into:
  - `ks081_west_kraftzentrale` (x 5100..5281, z -7900..-7480): 12 shells, **2.00 MiB**, 14,345 tris, 29,369 verts - uLl7 N/S wings + 61.08 m octagonal chimney, elevated steel-truss steam-pipe bridge over service road #39 (min clearance 6.248 m over live asphalt, 0 road hits), rooftop boiler pipe racks, fire escape, 3 loading aprons with containers/pallets/bumpers, 5 parked cars, bold HENSCHEL WERK / KRAFTZENTRALE fascia signs, 24 trees, 4 lamps, 4 furniture, 2 hedges, 8 pits, 3 zebras.
  - `ks081_west_heilhaus_works` (x 5281..5500, z -7900..-7480): 24 shells, **2.05 MiB**, 23,253 tris, 47,083 verts - uLhF/G/H, 1hDMX Heilhaus, uLmy, uLmp, uLmc, uLmw, junction/xnf4; 14 manual sidewalk strips (12 built) + 14/- curbs, 4 yard aprons, 8 parked cars, 3 junction furniture items, 3 zebras, 32 trees, 5 lamps, 5 furniture, 2 hedges, 8 pits.
- `ks081_north_henschel_halls` (x 5500..5840, z -7900..-7755): 16 shells, **2.15 MiB**, 16,758 tris, 33,979 verts - uLih, 46.12 m xnfM tower, 019LiU, xnf0, xnfO, xneN, Rothenditmold station edge; 3 manual sidewalk strips, 4 dock aprons, 6 parked cars, 3 zebras, fire escape on xnf0, 26 trees, 4 lamps, 4 furniture, 1 hedge, 6 pits.
- `ks081_mid_rothenditmold` (x 5500..5840, z -7755..-7480): 24 shells, **2.04 MiB**, 22,527 tris, 45,450 verts - xneZ, xneX, xneY, xnf1/3/7/N, Fraunhofer shelter + NVV pylon + 2 benches + Deutsche Post mailbox + hex planter + bollard; 5 manual sidewalk strips, 3 dock aprons, 5 parked cars, fire escapes on xneY, 1 zebra, 32 trees, 5 lamps, 6 furniture, 2 hedges, 8 pits.
- `ks081_east_iee_diakom` (x 5840..6000, z -7900..-7480): 13 shells, **2.08 MiB**, 15,595 tris, 32,113 verts - Fraunhofer IEE, DIAkom Kassel, SE service/industrial; 4 auto sidewalks + 4 curbs, 3 dock aprons, 8 parked cars, 2 zebras, 26 trees, 4 lamps, 4 furniture, 2 hedges, 6 pits.

### Cycle 3 Key Technical Fixes
- **Kraftzentrale steam pipe bridge**: `add_steam_pipe_bridge` piers moved to clear yard gaps north z=-7800.25 / south z=-7806.60 (from initial z-0.55 offset which put legs inside the wings and road). Bridge underside y=172.65 (5.90 m above 166.75 road_y; min opaque vertex clearance over live asphalt 6.248 m >= 5.20 m gate). 3 insulated mains (r 0.46/0.34/0.46) + 2 service pipes, expansion flanges, saddles, roof deck, X-bracing & knee braces.
- **Parked car yaw & collision**: mapkit `add_parked_car` transforms local +X forward via `(cos(yaw), -sin(yaw))` in world XZ, so world-angle yaw must be passed as mapkit yaw (`-world_angle`). Collision-box `yaw+90` + verify 3x3 world sampling means cars are validated against asphalt with full-footprint 5x3 grid + 3.0 m ring (margin >= 2.5 m to zone bounds). 32 cars + 32 vehicle colliders across all 5 zones.
- **Manual sidewalks**: `_poly_profile_ok` replicates mapkit `add_sidewalk`'s post-bump `y_top` and audits 1 m-binned granite curb step/curvature; rejects strips where bump >1.5 cm/m. `_zone_props` keepout keeps trees/cars at >=3.1-3.6 m from manual sidewalk centerlines, preventing tree pits from colliding with sidewalk curb tops (which previously caused curb_wavy=1 in mid zone).
- **Auto ribbons skipped in manual zones**: avoided overlapping double curb ribbons that triggered curb_wavy components under 1 m bins.
- **Zebra crossing bounds**: added `bounds=` clip to `add_zebra_auto`; dropped steep plateau zebras (z ~ -7500, 130 mm gap -> false levitation) and kept 8 flush crosswalks on flat basin roads.
- **Signs**: aspect-correct 512x96 scaling (`hm = wm / 5.333`), clamped to wall/face length and 36% wall height; enlarged to 11-19 m requested width (~2.1-3.6 m tall).
- **Dock canopies**: sample 5 depths x 3 u stations against live asphalt and zone bounds; skip blocked segments (road_hits=0).

## Cycle 3 Audit Result
- **100% PASS** (`qa/audit_cycle_03.json`): 5 GLBs 2.002-2.148 MiB (all <= 2.20 MiB), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, 0 tree violations, sacred THA 6/6, 0 Cyrillic/baked trees/SOF2/WebP/Draco. 145 registered entries (5 GLBs + 140 native trees). Global landmarks: 31,323 entries, 19,891 masks, 0 overlaps.
- Cycle 3 renders in `renders/cycle_03/`: 10 matched comparison sheets + 11 diagnostics (overview_45deg, corridor_01..03, junction_curb_01, kraftzentrale_bridge, kraftzentrale_45, henschel_hall_dock, fraunhofer_stop, rothenditmold_station, rothenditmold_hall).
- Honest visual score: **8.2 / 10**.

## Follow-ups for Cycle 4
- Zone A service-road sidewalk/curb strips + extra docks/trucks; more prominent street-facing fire escapes & large rooftop/side hall signs; complex-hull residential pilasters/balconies/shopfronts.

---

## Cycle 4 Sub-Block Architecture (5 strictly disjoint GLBs <= 2.20 MiB)
- `ks081_west_kraftzentrale` (x 5100..5281): 12 shells, **2.16 MiB**, 18,026 tris, 36,750 verts - uLl7 N/S wings + 61.08 m tapered octagonal chimney, steam pipe bridge, rooftop boiler racks, **ear-clipped dark roof decks**, wider sawtooth rows (12/7), 3 **rooftop steel-frame signs** (`HENSCHEL WERK` x2 faces, `KRAFTZENTRALE`), caged fire escape on uLl7_N, 4 manual sidewalk strips, 4 yard aprons (incl. new truck hardstand pad), 1 box truck, 2 transformer cabinets, 2 dock bollards, 2 Z101 signs, 5 parked cars, 24 trees.
- `ks081_west_heilhaus_works` (x 5281..5500): 24 shells, **2.18 MiB**, 25,691 tris, 52,120 verts - uLhF/G/H, Heilhaus, etc.; 14 manual sidewalk strips, 5 aprons, **1 box truck**, 2 cabinets, 2 bollards, 2 Z101 signs, 8 cars, 32 trees.
- `ks081_north_henschel_halls` (x 5500..5840, z -7900..-7755): 16 shells, **1.86 MiB**, 20,542 tris, 41,494 verts - uLih, 46.12 m xnfM tower, 019LiU, xnf0, xnfO, xneN (38 framed windows across 6 faces, all facades decorated), Rothenditmold station edge; rooftop `HENSCHEL` / `WERK SUED` signs, roof hatches, caged fire escapes on uLih, xneZ (x2), 019LiU (x2), 3 manual sidewalks, 5 aprons, **1 box truck**, 2 cabinets, 6 bollards, 3 Z101 signs, 6 cars, 26 trees.
- `ks081_mid_rothenditmold` (x 5500..5840, z -7755..-7480): 24 shells, **2.16 MiB**, 24,869 tris, 50,110 verts - xneZ, xneX, xneY, xnf1/3/7/N, Fraunhofer shelter + pylon + benches + mailbox + planter + bollard; caged fire escapes on xneY, xnf0, xneX, 5 manual sidewalks, 3 aprons, 1 cabinet, 2 bollards, 2 Z101 signs, 5 cars, 32 trees.
- `ks081_east_iee_diakom` (x 5840..6000): 13 shells, **2.17 MiB**, 18,218 tris, 37,413 verts - Fraunhofer IEE, DIAkom Kassel, SE service/industrial; rooftop `Fraunhofer IEE` / `DIAkom Kassel` signs, 4 auto sidewalks + 4 curbs, 4 aprons, **1 box truck**, 2 cabinets, 2 bollards, 2 Z101 signs, 8 cars, 26 trees.

### Cycle 4 Key Technical Additions
- **Roof deck ear-clipping (orientation bug fix)**: mapkit hull footprints are CW in XZ (negative signed area). The first roof-deck implementation assumed CCW outward normals so the inward miter actually moved outward and all decks failed the inside guard (0/19). Flipping the outward-normal sign by signed-area sign and replacing the centroid fan with 2D ear-clipping (`_ear_clip_2d`) made dark bitumen decks cover concave/irregular roofs (18/19 shells, up to 13k m²). Decks sit at `eave_y + 0.195`, above mapkit's `eave_y + 0.16` concrete slab.
- **Sawtooth expansion**: `add_sawtooth_rows` adaptive per-row x-span; `uLl7_N` 12 rows frac_w 0.92 span 0.44; big halls 11 rows frac_w 0.90 span 0.36; medium halls 9 rows frac_w 0.88 span 0.34; dark `KS081_SawRoofDE`.
- **Rooftop steel-frame signs**: `add_rooftop_sign` builds a bold parapet steel lattice frame (legs, braces) carrying an aspect-correct textured signboard above the roof line, readable from 45° overview and street level; applied to HENSCHEL WERK (uLl7_N faces 2 & 4), KRAFTZENTRALE (uLl7_S face 0), HENSCHEL (uLih face 1), ROTHENDITMOLD (xneZ face 1), WERK SUED (019LiU face 1), Fraunhofer IEE & DIAkom Kassel (face 4).
- **Caged fire escapes**: Rewrote `add_fire_escape` with vertical caged ladder (rails, rungs, 4 cage ribs + hoops), landings with guard rails, and diagonal stair flights; floor threshold lowered to `floors >= 2`; now 10 escapes on street/yard facades of uLl7_N, uLih, xneZ x2, 019LiU x2, uLhH, xneY, xnf0, xneX.
- **Facade coverage fix for xneN**: Previously `add_industrial_facade` only used `max_faces=4`, skipping xneN's 5th/6th faces and using dark trim on cream plaster (invisible windows in C3 station render). Facade `max_faces` raised (6-8) and trim forced to `KS081_ConcreteLightDE` for plaster walls; xneN now carries 38 framed windows across its 6 faces, visible from the Rothenditmold station diagnostic. Compact facade window bay caps raised from 3-7 to 10 on industrial faces (kept at 4/7 in Zone D to stay under 2.20 MiB).
- **Industrial fleet & yard props**: `add_box_truck` sculpted German delivery lorries (white cargo box, red cab, roof deflector, windows, chassis, roll-up rear door, roof ribs, side stripe, grille, bumper, headlights, mirrors, 8-seg wheels seated flush) placed on 4 dedicated concrete hardstand pads (Z0/Z1/Z2/Z4) with `vehicle` colliders and `wheel_sink=0`; 9 pad-mounted electrical transformer cabinets (`add_transformer_cabinet`, green/grey steel, rain cap, cooling fins, Z101 warning plate, `prop` collider); 14 steel dock bollards with reflective bands; 11 `Z101` StVO warning signs (custom grounded builder).
- **Zone A sidewalks/curbs**: 4 manual terrain-following granite-curb sidewalk strips in `ks081_west_kraftzentrale` (two corridor strips near uLl7 curved corner were removed after audit flagged 4 road_hits; hardened tree-pit guard using `surface_y(max_ground)` at center/0.55/0.90 radii x 8 angles requiring range < 0.09 fixed 1 levitation).
- **Sunlit concrete yards**: all loading aprons switched to brighter `KS081_ApronConcreteDE` (0.68,0.66,0.62); `decorate_dock_apron` fixed pallet placement and reserves hardstand pads for trucks (`no_decor_pads`). `diag_henschel_hall_dock` mean luminance rose from 50.1 (C3) to 111.3 (C4).
- **Deterministic cars**: `auto_cars=False`; 32 parked cars now placed only from explicit verified flat off-asphalt spots (2 spots adjusted: Z1 5420.5,-7652.5 and Z4 5955.5,-7786.5).

## Cycle 4 Audit Result
- **100% PASS** (`qa/audit_cycle_04.json`): 5 GLBs 1.864-2.182 MiB (all <= 2.20 MiB), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, 0 tree violations, sacred THA 6/6, 0 Cyrillic/baked trees/SOF2/WebP/Draco. 145 registered entries (5 GLBs + 140 native trees). Global landmarks: 36,979 entries, 20,446 masks, 0 overlaps.
- Cycle 4 renders in `renders/cycle_04/`: 10 matched comparison sheets + 11 diagnostics.
- Honest visual score: **8.6 / 10** (Cycle 3: 8.2).

## Follow-ups for Cycle 5
- Add roof-level boiler stacks / rooftop AC units and wall-painted giant lettering bands on uLih/xneZ/xneX; add a couple of district-scale silhouettes (cross-ridge monitors) on uLl7 wings.
- Enrich complex-hull residential shells (corner pilasters, plinths, balconies, secondary shopfronts); add 2-3 delivery vans/forklifts at dock aprons and stacked ISO containers on truck pads.
- Improve diag_rothenditmold_station framing/composition (hillside foreground dominates) or add a dedicated street-facing camera at xng3/xneX; brighten dark pipe-bridge underpass with concrete pier plinths/lights.
- Keep all GLBs <= 2.20 MiB and 0 errors; consider adding 1-2 more roadside sidewalk/curb strips in Zone A if a clear gap is found.

---

## Cycle 5 Sub-Block Architecture (5 strictly disjoint GLBs <= 2.20 MiB)
- `ks081_west_kraftzentrale` (x 5100..5281): 12 shells, **2.19 MiB**, 20,436 tris, 41,554 verts - uLl7 N/S wings + 61.08 m octagonal chimney, pipe bridge (now tall light-concrete plinths + hazard stripe bands + galvanized leg sleeves), 3 rooftop boiler stacks (5259,-7787 h=10.5; 5259,-7747 h=8.8; 5259,-7835 h=9.6), 5 rooftop steel-frame `HENSCHEL WERK`/`KRAFTZENTRALE` signs (up to 3.6 m), 3 caged fire escapes (uLl7_N faces 4 & 2, uLl7_S face 0), 8 manual sidewalk strips (4 new: south yard, west road, north access, spur), 4 aprons, 1 box truck (lite wheels), 2 cabinets, 2 bollards, 2 Z101 signs, 5 cars, 24 trees.
- `ks081_west_heilhaus_works` (x 5281..5500): 24 shells, **2.13 MiB**, 25,571 tris, 51,700 verts - uLhF/G/H, Heilhaus cluster; 14 manual sidewalks, 5 aprons, 1 box truck, 2 cabinets, 2 bollards, 2 Z101 signs, 8 cars, 32 trees.
- `ks081_north_henschel_halls` (x 5500..5840, z -7900..-7755): 16 shells, **1.89 MiB**, 22,012 tris, 44,610 verts - uLih (3 rooftop `HENSCHEL` signs faces 1/2/4 + 2 boiler stacks at 5742,-7890 & 5620,-7890), 46.12 m xnfM tower, 019LiU (`WERK SUED` x2 + 1 stack at 5630,-7793), xnf0 (1 stack at 5586,-7760.5), xnfO (2 stacks at 5745,-7795 & 5690,-7771), xnfw (1 stack at 5608,-7760), xneN (38 windows across 6 faces); 14 fire escapes incl. thickened uLih, xneZ x2, 019LiU x2, xnf0; 3 manual sidewalks, 5 aprons, 1 box truck, 2 cabinets, 6 bollards, 3 Z101 signs, 6 cars, 26 trees.
- `ks081_mid_rothenditmold` (x 5500..5840, z -7755..-7480): 24 shells, **2.18 MiB**, 26,337 tris, 52,934 verts - xneZ (`ROTHENDITMOLD` x2 faces 1 & 4, 2 boiler stacks at 5675,-7736 & 5634,-7662, fire escapes faces 1/4/5), xneX (thickened escape face 1), xneY (escape face 0), xng3 (street facade + new caged escape face 3), Zone D Henschel/truck yard: new 10x4.8 m concrete pad at (5525,-7713) with box truck, orange counterbalance forklift (5537.6,-7714.6), 2 transformer cabinets, 4 dock bollards, 2 Z101 signs, 2 stacked ISO containers at (5632,-7748) (blue base + dark grey upper), 2 added parked vans; 5 sidewalks, 4 aprons, 6 cars, 32 trees.
- `ks081_east_iee_diakom` (x 5840..6000): 13 shells, **2.18 MiB**, 18,098 tris, 37,013 verts - Fraunhofer IEE, DIAkom Kassel, SE service/industrial; 4 auto sidewalks + 4 curbs, 4 aprons, 1 box truck, 2 cabinets, 2 bollards, 2 Z101 signs, 8 cars, 26 trees; lite truck wheels cut ~230 verts.

### Cycle 5 Key Technical Additions
- **Rooftop industrial boiler/exhaust stacks (`add_industrial_boiler_stack`)**: stepped dark-brick octagonal pedestal (r ~1.42x flue) + light-concrete collar + two-section tapered steel flue (`KS081_StackSteelDE`) + two concrete bracing rings + flared dark-steel rain crown + upper flue. 12 stacks total across uLl7_N/S, uLih, xneZ, 019LiU, xnf0, xnfO, xnfw; all plinths verified strictly inside footprints (`_box_inside_poly` 1.7 m clearance), anchored at `eave_y + 0.18`.
- **Larger rooftop steel-frame signs**: HENSCHEL WERK (uLl7_N faces 2/4/0, hm 3.6/3.1/3.3), KRAFTZENTRALE (uLl7_S faces 0/2, hm 3.4/3.2), HENSCHEL (uLih faces 1/2/4, hm 4.1/3.8/3.8), ROTHENDITMOLD (xneZ faces 1/4, hm 4.3/3.9 + fascia sign), WERK SUED (019LiU faces 1/3, hm 2.9). Painted fascia boards enlarged (wm 17-22 m).
- **Thicker caged fire escapes**: all steel members scaled up ~35-50% (stringers 0.14 m, ladder rails 0.086 m, rungs 0.072 m, cage ribs 0.07 m, hoops 0.085 m, landing rail bands 0.15/0.11/0.14 m, side rails 0.11 m, stair flights 0.96x0.105 m). Added escapes on uLl7_N face 2, uLl7_S face 0, xneZ face 4, xng3 face 3 (total ~14).
- **Pipe-bridge underpass upgrade**: tall light-concrete (`KS081_PlinthConcreteDE`) pier plinths 2.3 m above ground on both ends, two yellow/black (`KS081_WarnStripeDE`) hazard bands wrapping each plinth, galvanized (`KS081_RailGalvDE`) leg sleeves + dark cap plates, galvanized cross-braces/tie beam, lighter steel truss chords in galv, saw-roof grey roof deck. Still shaded by south wing walls at 11:30 so frame luminance only moved 54.7 -> 55.0.
- **Zone D loading yard**: new 10.0x4.8 m apron at (5525,-7713) (verified off-asphalt, all 9 points clear), 5th box truck (yaw 0, red/white, lite 6-seg wheels), orange forklift (`add_forklift`: chassis, counterweight, overhead guard, twin mast, carriage, two forks, 4 lite wheels, prop collider), 2 cabinets at (5519.8,-7714.1) & (5536.8,-7710.6) (first attempt at -7716.6 clipped asphalt corner by 0.047 m -> road_hits=1, moved 2.5 m south), 4 new bollards, 2 new Z101 signs. Stacked ISO containers at (5632,-7748): base blue + upper dark-grey container lifted 2.62 m (top y=~164.2) on the clear 6x8 apron. 2 extra parked van spots on the pad south edge.
- **Lite truck wheels (`add_wheel_lite`)**: 6-seg tire band + sidewall band + outer rim disc + inner cap (28 tris vs 72) - box truck drops from 692 to ~460 tris; frees budget for new yard props.
- **Zone A sidewalks**: 8 manual strips now (added south yard strip (5227.4,-7851.6)->(5267.3,-7843.4), west road (5139.9,-7821.5)->(5109.8,-7827.2), north access (5144.3,-7710.8)->(5149.0,-7723.7) and spur (5132.0,-7715.2)->(5136.7,-7728.2)).
- **Budget control**: Zone D trimmed to fit 2.18 MiB (kept 1 hedge instead of 2, dropped one xneZ stack at 5569,-7708, dropped xng3 face-1 escape and one xnf0 loop escape/stack, capped Zone D industrial facade bays at 6). All 5 GLBs 1.887-2.188 MiB <= 2.20 MiB.
- **New Cycle 5 diagnostic cameras** (16 diagnostics total): `diag_uLl7_boiler_stacks` (5200,-7847 looking ENE at uLl7_S stack), `diag_zoneD_truck_yard` (5552,-7737 looking SW at truck/forklift/cabinets), `diag_zoneD_containers` (5568,-7739 looking E at stacked containers), `diag_xneX_facade` (5710,-7782 north toward xneX), `diag_xng3_street` (5740,-7755 heading 62.9 at xng3 street facade).

## Cycle 5 Audit Result
- **100% PASS** (`qa/audit_cycle_05.json`): 5 GLBs 1.887-2.188 MiB, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 errors. 145 entries (5 GLBs + 140 native trees); global 38,759 entries, 20,560 masks.
- Cycle 5 renders in `renders/cycle_05/`: 10 comparison sheets + 16 diagnostics.
- Honest visual score: **8.9 / 10** (Cycle 4: 8.6).

## Follow-ups for Cycle 6
- Pipe bridge underpass still reads dark from the west camera (shade + dark brick wings); consider relocating camera to the sunlit south approach or adding emissive floodlight fixtures + brighter corrugated cladding on bridge roof/fascia.
- Rooftop signs still small in global 45deg overview; add giant painted brick lettering bands on the longest sunlit walls (uLl7_N face 2, uLih face 1, xneZ face 1) using large-height textured boards.
- Zone D yard: add 1 container-handling gantry or stack of pallets/crates near containers; possibly a van-type utility vehicle next to forklift.
- Complex-hull residential shells still lack corner pilasters/balconies/shopfronts; add on xng2/xnfZ/xneA/uLhF/uLmy if budget allows (need to free verts or drop low-value props).
- Keep all GLBs <= 2.20 MiB and 0 audit errors.

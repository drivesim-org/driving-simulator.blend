# ARCHITECTURE_NOTES — KS-080 (Wolfsanger-Hasenhecke / Hasenhecke)

## Sector Overview
- **BBox**: `[8350, 10400, -10200, -9100]` (2050 m E–W × 1100 m N–S), Tier 3 (`Wolfsanger-Hasenhecke` district).
- **Anchor**: `[9375, -9650]`, anchor terrain Y = 211.0 m ASL.
- **Terrain**: 170.2–263.0 m ASL (relief ~92.8 m). Wolfsanger North hillside rises steeply toward the south/southeast (around 190–200 m in SW valley up to 244–263 m on the Hasenhecke ridge NE/NW), creating many sloped roads and terraced residential lots.
- **Ground-Truth**: 180 Hesse INSPIRE LoD2 footprints (heights 1.8–28.8 m, median 7.9 m, total area 29,135 m²) + 827 OSM buildings (with LoD2 matching yielding 800 buildings in bbox, 636 OSM extras; 164 matched LoD2).
- **Reference Photos**: `refs/street_refs/commons_01..10.jpg`:
  - `commons_02` / `commons_03` / `commons_04` — Grenzweg tree-lined avenue (Wolfsanger–Hasenhecke boundary road), 2–3 storey plastered houses with pitched clay/slate gable & hip roofs, garden privet hedges, wg.
  - `commons_05` / `commons_06` / `commons_09` — NVV bus stops along Grenzweg / Unter der Hasenhecke / Auf der Hasenhecke ("Hasenhecke Mitte", "Hasenhecke West", "Unter der Hasenhecke"): glass shelter, NVV H-pylon, timetable board, bench, sidewalk curb along residential collector road.
  - `commons_07` / `commons_10` — Ginsterweg / Schlehenweg hillside terraced housing and bus stop on Höheweg.
  - `commons_08` — Grenzweg near Schule Wolfsanger temporary bus stop (H signs, open green verge).
- **DOP20 Aerial (`aerial_dop20.jpg`)**: Dense green leafy residential quarter on hillside with pitched red/slate roofs; enormous multi-unit terrace/zigzag apartment rows in the NE/E around Auf der Hasenhecke and Triftweg; high-rise residential slab towers (19.2–28.8 m) clustered in SW along Grenzweg / Höheweg / Dessenborn; cemetery (`Friedhof Nordost`) with `Kapelle Friedhof Nordost` at the western edge (`8377, -9546`); small Pumpstation at south edge (`9147, -10189`).

## Sub-Block Split (4 Disjoint GLBs, target <= 2.20 MiB each)
Split at `x = 9375`, `z = -9650` with a 6 m mask gap (x: 9370–9380; z: -9655 to -9645):
1. `ks080_nw_hasenhecke_west` (NW): x `[8350, 9372]`, z `[-10200, -9653]` — Hasenhecke west hillside, Pumpstation, Vor der Hasenhecke / Hasenhecke West stops, steep terrain (mostly 10.65 m OSM buildings + scattered matched LoD2 houses + garage rows).
2. `ks080_ne_hasenhecke_ost` (NE): x `[9378, 10400]`, z `[-10200, -9653]` — Giant zigzag apartment complexes (OSM `way/277204347` 3649 m², `way/277204346` 3067 m², `way/277204338` 2000 m², `way/277204336` 1546 m² sliced along OBB long axis into faithful 16–20 m chunks), warehouse/industrial halls (`way/277204339` 1817 m², `way/277204335` 1004 m²), garages, Getränke Broll & Norkin commercial, Hasenhecke Mitte / Hasenhecke Siedlung stops.
3. `ks080_sw_wolfsanger_north` (SW): x `[8350, 9372]`, z `[-9647, -9100]` — Grenzweg / Höheweg / Dessenborn residential quarter, 15 high-rise apartment towers (19.2–28.8 m) with balconies/canopies/roof HVAC, bespoke `Kapelle Friedhof Nordost` (stone walls, slate hip roof, bell turret + spire + gold cross, arched windows, portal), Höheweg / Schlehenweg / Rotdornweg stops.
4. `ks080_se_grenzweg_wing` (SE): x `[9378, 10400]`, z `[-9647, -9100]` — Grenzweg tree-lined residential corridor, Triftweg detached/terraced houses, Dessenborn stop, garden hedges.

## Materials & Facade Contract
- Window glass: `THA7WindowAtlasDE` only (roughness 0.34).
- `SpandrelPanelDE` / `GarageDoorSteelDE` non-emissive; garage doors on `GarageDoorSteelDE`.
- Custom lean building generator (`add_lean_building`) emits multi-sided footprint polygons (up to 9 vertices, shrunk only as needed off live GM_ASPHALT), 0.55 m plinth with buried skirt to lowest ground − 2.0 m, 3D proud-frame windows (`bare`, `simple`, `casement`, `frame`), gable/hip/flat roofs (with proper 4-sided gable triangles, ridge, parapet/coping), and oriented collision boxes.
- `RM_ZebraStripeDE` solid material for zebra crosswalk bars flush +0.022 m above GM_ASPHALT (passes RM decal gate without road_hits).
- Native trees (`tree_linden_lod1.glb`, `tree_oak_lod1.glb`, `tree_birch_lod1.glb`) registered as separate landmark entries with NO masks, spacing >= 7.2 m and checked against neighboring sectors.

## Cycle 1 Result
See `qa/critique_log.md` and `STATE.json` for historical Cycle 1 baseline (5.6/10).

## Cycle 2 Result (7.1/10, 100% PASS)
- 804 built parts across 4 disjoint GLBs (NW 154 parts/1.845 MiB, NE 257 parts/2.192 MiB, SW 200 parts/2.150 MiB, SE 193 parts/2.052 MiB), 144 native trees (36/GLB).
- Added missing storefronts for `Getraenke Broll` (`way/277204449`) and `Norkin` (`way/277204434`) with `ShopSign_*` textures, awnings, mullions & roadside pylons.
- Fixed bus stop placement (direct calls, not bound method through `try_prop`): shelters/pylons/H-signs at 14 pre-validated stop clusters; glass shelters exported in NE/SW/SE.
- Replaced steep-slope curbs with 8 smooth `granite_de` paver sidewalks (0 road hits, 0 curb_wavy); added RM zebra crosswalks in all 4 blocks (including NW).
- NE zigzag chunks aligned to parent OBB axes with uniform gable ridge axis/height; Kapelle Friedhof Nordost has cemetery wall, gate pillars & headstones; chimneys on ~50% gable houses, warehouse HVAC/skylights.
- Custom `add_clean_stvo_sign` replaces `mapkit.add_stvo_sign` (which had a local-XY transform bug producing floating plates).
- Native tree targets increased to 38/block (152 total across sector).

## Cycle 3 Result (7.9/10, 100% PASS)
- 812 built parts across 4 disjoint GLBs (NW 154 parts/2.035 MiB, NE 257 parts/2.414 MiB, SW 208 parts/2.425 MiB, SE 193 parts/2.204 MiB), 152 native trees (38/GLB).
- **Hedges in all 4 blocks**: tightened `scene_clear_fail` to an 8-point 0.68 m clearance ring outside all hard ground mats {0,1,2,3,7,8,10,12} + 1.2 m footprint margin, placed hedges before props. Every GLB exports `BotanicalLeafMaskDE` + `BotanicalLeafDarkDE` (NE 3 rows incl. cam09 left/right + cam05 + cam06, SW 3 rows incl. cam10/cam07/cam03, SE 3 rows incl. 2 on Grenzweg, NW 4 rows).
- **SW budget reclaimed**: single balcony on tall/slender towers, apartment bay cap 3, cheaper `simple_flat` on small/sub-slim flat roofs, mode escalation margins `M_FULL=12500 / M_SLIM=3500 / M_NONE=1000`, and removed the build-loop break. SW now builds all 202 source buildings (208 parts, zero skipped).
- **Grenzweg `commons_02`**: double linden/oak avenue (12 trees both sides of the path) + bench + postbox + 2 privet hedges on the avenue verge.
- **NVW foreground stops**: verified pylon + H-sign + 2-bay glass shelter (+ bench at cam09/cam10) for cam09 Hasenhecke West, cam06 Hasenhecke Mitte, cam05 Vor der Hasenhecke, cam10 Ginsterweg, plus cam07 pylon and Dessenborn SE stop. Furniture `base_y` uses min `max_ground` − 0.025 m (no levitation on slopes); shelter yaws oriented with open front toward the road.
- **Street life**: compact `add_parked_car_lite` (voxel-sculpted body + greenhouse + 8-seg wheels, solid PBR paint/tire/rim materials, collision boxes `kind="vehicle"`) placed 11 cars across 4 blocks; NW `add_glass_recycling_bank` at `(8444,-9952)` + bench + postbox; SE benches/postboxes.
- **Facade fidelity**: `emit_shed_dormer` (Schleppgaube, 18v) on selected gable houses, `emit_door_canopy` (12v) residential entrance canopies, crisp `casement` windows on 3–4 storey blocks.
- Preserved all hard gates: 0 road hits, 0 levitation, 0 wheel sink, 0 wavy curbs, 0 mask overlaps, 0 Baunatal overlaps, 6/6 sacred THA, 0 close trees.

## Cycle 4 Result (8.5/10, 100% PASS)
- **8-block disjoint split** (2.05 MiB target, all GLBs <= 2.035 MiB, 512 px PBR textures): cuts at `x=8536/8538` (NW), `10117/10119` (NE), `8771/8773` (SW), `9723/9725` (SE) within the north half; main quadrant gap `x 9372..9378`, `z -9653..-9647`; masks inset 2 m. Blocks & anchors:
  - `ks080_nww_hasenhecke_northwest` (8350..8536, -10200..-9653) anchor (8443,-9926) — 76 parts / 75 src / 0 tiny / 1.954 MiB / 27,084 v
  - `ks080_nwe_hasenhecke_west` (8538..9372, -10200..-9653) anchor (8955,-9926) — 118 parts / 118 src / 45 tiny / 1.917 MiB / 25,291 v
  - `ks080_new_hasenhecke_ost_west` (9378..10117, -10200..-9653) anchor (9747,-9926) — 102 parts / 67 src / 2 tiny / 2.005 MiB / 30,202 v
  - `ks080_nee_hasenhecke_ost_east` (10119..10400, -10200..-9653) anchor (10259,-9926) — 147 parts / 142 src / 2 tiny / 2.030 MiB / 29,230 v
  - `ks080_sww_wolfsanger_west` (8350..8771, -9647..-9100) anchor (8560,-9373) — 125 parts / 122 src / 0 tiny / 2.035 MiB / 29,265 v
  - `ks080_swe_wolfsanger_north` (8773..9372, -9647..-9100) anchor (9072,-9373) — 84 parts / 82 src / 2 tiny / 1.989 MiB / 31,167 v
  - `ks080_sew_grenzweg_west` (9378..9723, -9647..-9100) anchor (9550,-9373) — 116 parts / 115 src / 3 tiny / 2.024 MiB / 30,220 v
  - `ks080_see_grenzweg_east` (9725..10400, -9647..-9100) anchor (10062,-9373) — 80 parts / 79 src / 1 tiny / 1.828 MiB / 23,284 v
  - The 4 retired Cycle-3 GLBs (`ks080_nw_hasenhecke_west.glb`, `ks080_ne_hasenhecke_ost.glb`, `ks080_sw_wolfsanger_north.glb`, `ks080_se_grenzweg_wing.glb`) were deleted from `docs/game_assets/landmarks/`.
- **Building coverage 800/800 source buildings (848 parts, 55 tiny recovered)**: `is_selected_building` returns True for every building in bbox; `bld_poly_raw` uses the Hesse LoD2 `hull_world` only when it matches the OSM footprint within 1.45x area (8 zigzag-apartment-row hull outliers use the faithful OSM polygon — fixed the spurious 20 m slab that blocked cam07 in an intermediate build). `is_tiny_shed` + `build_tiny_shed` cap all <22 m² (and small carport/hut/shed/shelter/roof <250 m²) garages as ~2.85 m flat huts with `GarageDoorSteelDE` steel doors; 55 recovered (NWE 45, NEW 2, NEE 2, SWE 2, SEW 3, SEE 1).
- **Facade richness**: 7-variant Hessian wall palette (plaster cream/warm/grey/brick), clay:slate roof palette 4:1, casement windows with sills/lintels + `ShutterGreenDE` shutters on eligible houses, gable shed dormers on `idx%3 != 2` eligible houses (>=65% of eligible), eave fascia strips, entrance canopies + granite steps, dense apartment side-wall window grids (4 bays on long walls), roof HVAC/skylights on halls/towers, chimneys on ~50% gable/hip houses. Full-mode coverage: NWW 74/76, NWE 73/73, NEW 93/100, SEE 79/79, SWE 73/82, NEE 88/146, SEW 68/113, SWW 57/124.
- **Street life**: 32 parked cars (`add_parked_car_lite` with corrected local transform `wz - (lx*sa + lz*ca)`, exact-vertex verified 0 asphalt hits, `wheel_sink=0`), 4 three-igloo glass recycling banks (NWW 8444,-10068; NE 10128,-10156; SEW 8358,-9576; SEE 9738,-9456), 11 NVV H-pylons, 6 glass shelters (NEW: cam06 1-bay kerbside at 9871.59,-10048.35 yaw 137.8, cam09 2-bay 9790.53,-10187.98, cam05 2-bay 9669.66,-10057.71; SWE: cam10 2-bay 8897.27,-9141.46, Hoheweg 2-bay 9010.3,-9192.9; SEW Dessenborn 2-bay 9382.5,-9318.5), 10 benches (incl. cam07 levelled granite pad 3.4×1.55 m + bench 8941.07,-9134.32, cam02 trail bench 9557.21,-9551.29, cam09 bench, cam10 bench), 7 hex concrete planters, 5 Deutsche Post boxes. Cars placed before furniture? No — furniture (EXTRA_FURN) placed first, then lamps, then cars so cars never starve furniture.
- **Sidewalk & curb material**: `add_sidewalk` paver switched from warm-brown `granite_de` to light-grey `BordsteinGranitDE` (procedural flamed granite, 0 extra texture cost, ~256 px) — 28 validated smooth sidewalk lines across all 8 blocks, 0 road hits, 0 wavy curbs.
- **Hedge core fix**: mapkit's `add_hedge` inner core uses alpha-masked `BotanicalLeafDarkDE` (clips away in engine). Added builder `emit_hedge_core()` — outward-wound opaque solid trimmed-privet prism (`HedgePrivetDE`, dark green solid) narrower/shorter than the leaf cards (0.42×width, 0.80×height, buried 0.14 m) under every hedge so hedges render as upright trimmed privet hedges. 38 hedge rows total (NWW 4, NWE 5, NEW 6, NEE 4, SWW 2, SWE 5, SEW 4, SEE 3).
- **Native trees 300** (36/block, SWE 48): linden 133, oak 87, birch 41, conifer 39; 0 GLB tris, `tree_close_outside=0`.
- **Collision sanitizer** restored to mapkit-verify sampling convention (`wz = cz + su*L*sa + sv*W*ca`) allowing shrink down to 1.3×0.85 m so near-road cars/shelters keep boxes instead of being dropped.
- Preserved all hard gates: 0 road hits, 0 levitation, 0 wheel sink, 0 wavy curbs, 0 mask overlaps, 0 Baunatal overlaps, 6/6 sacred THA, 0 SOF2/WebP/Draco, 0 baked trees, 0 bad-emissive.

## Cycle 5 Result (8.7/10, 100% PASS)
- **All 8 GLBs <= 2.059 MiB at 512 px PBR** (nww 1.946, nwe 1.915, new 2.059, nee 2.059, sww 2.021, swe 2.032, sew 2.059, see 1.828 MiB); 234,067 verts total; 848 built parts (800/800 source buildings, 55 tiny recovered); 300 native trees (linden 133, oak 87, birch 41, conifer 39). Audit 100% PASS (0 errors/warnings, 0 road/lev/sink/curb_wavy, 0 mask overlaps, Baunatal 0, THA 6/6, tree_close_outside 0, 308 entries).
- **Per-block vertex budgets**: `BLOCK_BUILD_CAP` (nww 19500, nwe 19500, new 19600, nee 20800, sww 21200, swe 21000, sew 20400, see 19500), `BLOCK_M_FULL` (nww/nwe/see 4000, new 3800, swe 2200, sww 2400, nee 2400, sew 2300), `BLOCK_TOTAL_CAP` (up to 35000). Per-house trims: plinth cap only on hero/hall/tower/shop/idx%3==0; roof cornice only area>=150 non-flat full; `BUILD_GLB_MAX_MIB=2.08`. Full-mode coverage 685 parts (C4 595): SWE 82/82, SEE 79/79, NWW 76/76, NWE 73/73, NEW 98/100, SEW 93/113, NEE 107/146, SWW 77/124.
- **Apartment facade upgrade**: `near_cam` (<=72 m from camera landmark) apartments in full mode get 2-bay framed+sill window grids on their 4 largest faces (L>=8 -> 2 bays, 5-8 -> 1), fixing the blank beige wall at cam07 (dark-window px share 30.4% -> 37.35%); non-camera apartments get framed side windows on 9 m+ walls; tower side windows now `simple`; slim apartments get `simple` windows on two facades, ultra apart `simple` main. Window grids remain `THA7WindowAtlasDE` + sills (non-emissive rules hold).
- **Hedges**: `emit_hedge_core` now 3-ring chamfered prism (base buried 0.14 m, shoulder 0.64 h full width, inset top cap 0.84 h at 0.58 width, beveled end caps); ~36 privet hedge rows total (NEW 8 incl. 2 cam05 stubs). `HedgePrivetDE` dark green solid.
- **cam05 enrichment (Vor der Hasenhecke)**: flush concrete footpath stub (`emit_granite_footpath`, 1.2 m wide, 17 m, `concrete_conc`, top g_hi+0.045, buried skirt 0.30 m, NO BordsteinGranitDE curb ribbon -> 0 curb_wavy); second NVV pylon at (9682.35,-10058.91) yaw 351.2 forming a pylon pair; bench (9683.84,-10059.42, yaw 8.5); hex planter (9684.92,-10059.87); two privet stubs valid with path; NEW bin cluster at (9875,-10110).
- **cam06**: sidewalk line3 now dict entry `{"side":-1,"width":1.25,"curb_h":0.09}` on the flat mat-7 sidewalk plateau (eliminates outer 0.3-0.4 m riser; 0 asphalt hits); `SHELTER_TERRACES['new']` adds a 3.55x2.1 m levelled granite terrace under the 1-bay kerbside shelter (top = max ground +0.032, buried 0.6 m) so shelter sits flush with the sidewalk.
- **Flat roofs**: 4-corner full/slim flat roofs (area>=85, non-garage) get a 0.26 m parapet lip with concrete coping + recessed `RoofGravelDE` ballast deck (new solid mat (0.215,0.205,0.190) rough 0.95); simple flat roofs get flush `RoofGravelDE` (or concrete) cap; `_flat_add` 0.26 subtracted from wall_h so total height stays at LoD2 height; HVAC `plaster_grey_de` box extended to flat area>=150 + every 2nd 3+ storey apartment area>=120, off-center offsets, 2nd `GalvSteelDE` unit on area>=260 (idx%3!=2).
- **Courtyard bins**: `emit_bin_cluster` 3 wheelie bins (0.60x0.62x1.02 m, DarkMetalFrameDE + green/galv lids, 72 verts) at 6 spots: SWW (8694,-9252), SWE (8961,-9141), NEE (10136,-9838), NEW (9875,-10110), SEW (9588,-9292), SEE (9756,-9442).
- **Props**: 32 cars, 4 glass banks, 6 shelters, 12 NVV pylons, 11 benches, 8 planters, 5 postboxes, 6 bin clusters, 36 hedges.
- **cam08 note**: cam08 (9492.12,-8972.38) lies outside KS-080 (z > -9100) inside KS-079 mask `ks079_n3_schule_friedhof` [9292.5,9694.5,-9099.5,-8600.5]; KS-079 untouched; cannot place KS-080 assets there without mask overlap.
- Preserved all hard gates: 0 road hits, 0 levitation, 0 wheel sink, 0 wavy curbs, 0 mask overlaps, 0 Baunatal overlaps, 6/6 sacred THA, 0 SOF2/WebP/Draco, 0 baked trees, 0 bad-emissive.

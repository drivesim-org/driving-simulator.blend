# KS-087 — Oberzwehren Süd / Hannoversche Straße (Tier 3)

## Spatial Identity & Bounds
- `bbox_world`: `[4450, 5800, -2350, -1650]` (1350 m E-W x 700 m N-S), `anchor_xz`: `[5125, -2000]`.
- Strictly inside `z <= -1650` (clear of Baunatal Red-Zone and sacred `theodor_heuss_allee_*`).
- Neighbors: KS-050, KS-083, KS-085, KS-086. `existing_landmark_ids: []`.
- Terrain: anchor y=200.12 m, min 171.06 m, max 203.24 m. 89 FSB road segments, 43 junctions, 3 transit stops, 0 tram rails.

## Cycle 2 Architecture: 6 Clean Sub-Block GLBs (all <= 2.06 MiB)
1. `ks087_west_rural` — bbox `[4450, 4675, -2350, -1650]` — Langes Feld meadow edge: 85 native trees (oak/birch/linden/conifer, >= 7.5 m spacing) in west/south/east belts + interior copses; 335 m of organic `alphaMode="MASK"` wild hedgerows split around farm-track gaps; 5 concrete drainage culvert headwalls (`concrete_conc`, provides PBR normalTexture); wooden fence posts along R2 field track.
2. `ks087_west_nord` — bbox `[4675, 5020, -1890.5, -1650]` — 4 halls: B17 (11k m² clipped cleanly to `z <= -1650.8`), B20 Louis Scheuch (3745 m², green shopfront + sign), B25 (1883 m²), B28 DEKRA (940 m², blue DEKRA sign). All with deep recessed 3D windows on all 4 faces, rooftop HVAC + skylight strips, loading dock doors/canopies where yard clear, concrete aprons, parked trailers/containers, parking bays, 11 native trees.
3. `ks087_west_sued` — bbox `[4675, 5020, -2350, -1890.5]` — 8 trade buildings: B2, B6 Schlosserei Siemon (shopfront + PIL sign), B7 Linss (sign), B8, B10 Foerch (red sign), B22, B23, B27. Deep recessed windows, rooftop plant, dock doors/canopies, concrete aprons/yards, parked trailer + containers, NVV pylon + glass bus shelter at Potsdamer Straße stop (4970, -1908), StVO sign, 10 native trees.
4. `ks087_center_gewerbe` — bbox `[5020.5, 5260, -2350, -1850]` — B15 (gonal 12-edge polygon, 1734 m²) and B24 (shrunk clear of road, 2858 m²), deep ribbon/atelier windows, rooftop HVAC/skylights, dock doors/canopies, concrete aprons, 2 parked trailers + 2 containers + parking bays, 9 native trees, concrete planter + bollard.
5. `ks087_joka_logistik` — bbox `[5260, 5780, -2350, -1850]` — **Jordan JOKA Kassel** 21-edge LoD2 hall polygon (28,042 m², h=10.65 m, chamfered NE dock bays preserved) + B12/B13 annexes (scaled 0.90/0.92 to clear JOKA & asphalt). Roof: 15 skylight strip rows + 9 HVAC/AHU units. Facades: deep ribbon windows on main 90–203 m walls, atelier windows on chamfers, 4 readable blue/white `JOKA KASSEL` fascia signs. NE dock bays: 11 ribbed `GarageDoorSteelDE` sectional doors with dark header/jamb frames, 4 projecting canopies with navy fascia lips + galvanized posts, yellow bollards, ground-locked concrete aprons. NW/SW side concrete aprons, 4 parked semi-trailers (white box bodies, wheels, landing legs, yellow underride bars), 4 shipping containers (blue/red with corner posts & ribs), trailer staging parking bays, 13 native trees.
6. `ks087_north_handel` — bbox `[5020.5, 5780, -1850, -1650]` — 5 buildings along Hannoversche/Stuttgarter/Potsdamer: B11 (small), B18, B19, B26, B29, all deep recessed windows + roofs/details/signs. Streetscape: 9 beveled granite curb + sett gutter + concrete paver sidewalks (~900 m) on R13/R6/R21/R24/R15/R25/R38/R16/R14; 30 galvanized LED streetlamps at pre-verified >= 1.35 m clear stations; 5 marked concrete parking bays (1 with parked cars); 2 NVV stop pylons + 2 dark-glass bus shelters (Hannoversche & Stuttgarter stops); 7 StVO traffic signs (Z205/Z274-30/Z350/H); 13 street trees seated in granite `Baumscheibe` soil pits + green-buffer trees (14 total); concrete planters.

## Key Technical Lessons (Cycle 2)
- `BuildingHandle` multi-vertex polygons need deduplication + collinear cleanup (`clean_poly`) before `sc.add_building`; closed LoD2 ring repeats first vertex causing `ZeroDivisionError` in `_face_frame`.
- `add_lod2_building` injects compact window quads but only deep-recessed mapkit windows on the primary face; custom `add_detailed_building` gives full deep recessed `BuildingHandle` windows (`casement_de`/`atelier`/`ribbon`) + shopfront fascia on all faces within triangle budget.
- `BuildingHandle` automatically inserts an extra outer glass/upper-wall layer regardless of `bays` on flush; keep total tris/building <= 2,500–3,500.
- `poly_inset_ok` margin 7 m skipped both JOKA rooftop penthouse candidates (keep for Cycle 3 with 4.5 m margin).
- Road clearance assertions must check the **actual generated mesh vertices** (especially `add_bus_shelter` 7.2x3.8 footprint and `add_lamp_row` 1.55 m arm clearance), not just anchor points.
- `mask=False` is used on all buildings in Cycle 2 because `kbk.register_sector_scenes` auto-derives tight disjoint masks from collision boxes; combined with 6 non-overlapping bbox partitions this yields 0 mask overlaps across all 16,000+ global masks.

## Cycle 2 Metrics
- 6 GLBs, total 8.39 MiB across sector, 72,242 total tris (rough estimate per GLB: 18,858 + 16,461 + 15,086 + 9,058 + 12,231 + 18,788 = 90,482 tris), 148 registered entries (6 GLBs + 142 native trees).
- Audit: PASS 6/6 GLBs, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6.
- Obsolete `ks087_west_gewerbe.glb` removed after replacement by split sub-blocks.

## Cycle 3 Architecture Additions (All 6 GLBs <= 2.13 MiB, audit PASS)

### New Procedural Assets & Helpers in `build_ks_087.py`
- **`ChainLinkMaskDE`**: procedural 256×256 baseline RGBA diamond-mesh PNG (`cache/ks087_chainlink_mask.png`, 16-px 45° wires + selvedge) registered in `furniture_de._TEX_MAT_DEFS` with `mode="mask"`, `doubleSided=True`; `alphaMode="MASK"` preserved through compaction.
- **`add_chainlink_fence` / `_seg_blocked` / `_emit_vert_cyl`**: polyline fences with buried 4-sided galvanized posts every 3 m, top/bottom rails (2 side quads each), MASK mesh panel quads tiled at 0.95 m. Every panel segment sampled at 0.75 m intervals with 0.42 m lateral pads against `is_asphalt`, collision boxes (coll_pad 0.20) and trees (<1.1 m) — blocked panels/posts skipped automatically. Returns `(posts, panels)`.
- **`add_bollard_line`**: low-poly 4-sided buried steel bollards (0.92 m high, `IndBollardGalv087` / `IndSignYellow087`) skipped if asphalt/collision box conflict.
- **`add_rm_zebra` / `add_rm_cycle_cross` / `_scan_asphalt_span` / `add_rm_*_auto`**: flush `RM_*` decals at `sc.road_y(wx,wz)+0.021` (subdivided along bars/band so every vertex stays in audit's +0.005..+0.040 m window). Auto spans scan live `is_asphalt` outward along cross-axis from a known on-road seed; cycle crossings add brick-red band + dashed white edge lines + white bicycle pictogram bars. All emit only where midpoint is asphalt (except explicit test).
- **`populate_bay_cars` / `add_safe_parked_car`**: seats cars/vans via `sc.add_parked_car(..., base_y_override=sc.ground_y+0.020)` only after 3×3 footprint checks against asphalt & existing colliders, giving `wheel_sink=0`. Uses the same perpendicular `yaw_bl` convention as `add_parking_bay(angle_deg=90)`.
- **`IndSwaleGrass087`, `IndSwaleBed087`, `IndBollardGalv087`, `RM_ZebraStripeDE`, `RM_CycleRedDE`** solid materials registered in `register_mats`.
- **`compact_windows=True`** option on `add_detailed_building`: skips mapkit's heavy deep window grids and emits `kbk._emit_compact_facade_windows` (6 tris/window + sill, THA7WindowAtlasDE) on all faces after `bh.flush_faces()`. Saves ~0.8–0.9 MiB in `north_handel` enabling 15 curated cars, 3rd shelter and RM decals within 1.94 MiB.
- **JOKA roof penthouses**: `pent_specs=[(-28.0,8.0),(76.0,4.0)]` (long-axis/width-offset from polygon centroid), validated by 3×3 corner `poly_inset_ok(..., 2.6)`; skylights/HVAC skipped within 12.5×6.2 m / 11.5×6.8 m of each penthouse; penthouses carry dark cap, door, louver, twin exhaust stacks.

### Key Technical Lessons (Cycle 3)
- Per-vertex budget: 8-sided cylinders + 3-quad rails per 3 m fence panel pushed `west_nord` from 1.45 to 2.69 MiB; switching to 4-sided square posts + 2-quad rails + fewer fence/car placements brought it back to 2.10 MiB. Vehicle ~1000 tris/~1100 verts ≈ 55 KB each -> always dry-run check `verts`/tris.
- Live `GM_ASPHALT` in `north_handel` is concentrated around Hannoversche R15 (x~5020..5200, z -1652..-1744), the Stuttgarter/Hannoversche junction box (x~5170..5255, z -1760..-1830) and Potsdamer R25 (x~5120..5185, z -1750..-1875); the upper Stuttgarter/R6/R21/R24 corridors have no asphalt polygons inside this sector bbox (only sidewalks). RM markings placed only on verified live asphalt centers.
- Early shelter scan wrongly used world-x/z instead of Blender prop transform `_xform_point` (`dx=lx*c - ly*s`, `dz=-(lx*s+ly*c)`); corrected checks confirmed `(5052,-1670) yaw=30` clear (nearest asphalt 8.7 m).
- `audit_kassel_sector.py` reports sizes vs 2.50 MiB Tier 3, while pipeline `build_and_verify(max_mib=2.20)` enforces `<= 2.20 MiB` per GLB.

### Cycle 3 Metrics
- 6 GLBs total ~11.32 MiB: west_rural 2.127 (29,712 tris / 59,424 verts), west_nord 2.097 (25,727 / 52,123), west_sued 2.078 (22,950 / 46,300), center_gewerbe 1.978 (23,758 / 48,650), joka_logistik 1.106 (12,351 / 24,704), north_handel 1.939 (23,340 / 46,625). Sector total 137,838 mesh tris.
- 172 registered entries (6 GLBs + 166 native trees). Audit PASS 6/6, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, audit_cycle_03.json clean.

---

## Cycle 4 Architecture Additions (All 6 GLBs <= 2.195 MiB, audit PASS)

### New Helpers in `build_ks_087.py`
- **`_paint_ground_quad` / `_paint_stripe_line` / `add_stall_markings`**: flush white painted parking stall U-marks (`RM_ParkingLineDE`, lift `+0.032 m` over live FSB `ground_y`, skipped over any asphalt) for yard cars in `west_sued` (63 line quads) and `center_gewerbe` (96 line quads).
- **`_clear_entry_spot` / `_emit_face_poly` / `add_office_entry`**: proud granite portal surround, twin dark steel glazed doors with stainless pull handles, glazed transom where headroom allows, sloped colored entrance awning (`IndAwningRed087` for Linss/Förch, `IndAwningNavy087` for others) with valance skirt and grounded square galvanized corner posts, plus buried concrete landing & up-to-2 granite steps computed from `min(local ground_y)`. Placed on all 9 non-shop medium trade halls (`B2, B7, B8, B10, B15, B22, B23, B24, B27`).
- **`add_wall_ladder`**: galvanized vertical roof-access ladder with rungs, standoff wall brackets, and upper safety hoops; placed on JOKA (3), B15, B24, B2, B8.
- **`add_wall_downspout`**: parapet hopper head + square downpipe + bottom kick-out shoe + galvanized pipe clips; placed along hall perimeters (JOKA 6, plus other halls).
- **Fence rail optimization**: replaced 4-quad/panel top+bottom rail bars in `add_chainlink_fence` with a single upward quad top rail (`height+0.025`, 0.076 m wide) — saves ~40% fence vertex budget and is cleaner from aerial views, enabling full closed parcel runs (west_nord 154, west_sued 236, center 199 panels).
- **Deep primary facade restoration (`deep_primary=True`)**: on `compact_windows` buildings, registers mapkit's deep `ribbon` window grid (`recess=0.135`, `floors=min(floors,3)`, `bays=max(3,min(4,round(L/9.5)))`) on the longest primary edge BEFORE `bh.flush_faces()`, and skips compact quads on that edge afterward. Applied to B18, B19, B29 in `north_handel`.
- **JOKA roof C4**: `can_walkway` / `emit_walkway` / `roof_pt` build 3 elevated `IndWalkway087` grate walkways (1.35 m wide, +0.085 m over `y_deck`, with yellow `IndSignYellow087` side curbs and dark support feet) forming south spine `(-94,-8)->(66,-8)`, penthouse diagonal branch `(60,-8)->(74,4)->(74,12)`, west penthouse link `(-28,-14)->(-28,4.8)`, bay cross-branches at `du=-74,-52,-6,22,40`, and north secondary spine `(-84,24)->(40,24)`; plus 6 extra plant units (AHUs/blowers/condensers) for roof variety.
- **3rd Hannoversche bus shelter relocated** to `(5090.0, -1688.0)` yaw=30 (0 asphalt footprint hits, 5.6 m road clearance, 42+ m separation from all other props/shelters).

### Cycle 4 Metrics
- 6 GLBs total ~12.11 MiB: west_rural 2.127 (29,712 verts/59,424), west_nord 2.138 (26,343/53,355, fence 154 panels), west_sued 2.172 (28,652/57,704, fence 236 panels, 63 stall quads), center_gewerbe 2.195 (26,982/55,098, fence 199 panels, 96 stall quads), joka_logistik 1.296 (15,183/30,368, 3 walkways + 6 plant + 3 ladders + 6 downspouts), north_handel 2.181 (27,556/55,057, 3 deep primary facades + relocated 3rd shelter).
- 172 registered entries (6 GLBs + 166 native trees). Audit PASS 6/6, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `qa/audit_cycle_04.json` exit 0.

---

## Cycle 5 Architecture Additions (All 6 GLBs <= 2.18 MiB, audit PASS)

### New Helpers in `build_ks_087.py`
- **Lean parked-car wheels (`_add_wheel_lean`)**: monkeypatches mapkit `props._add_wheel` to clamp `segs` to `min(segs, 10)` (down from 16). Preserves rounded wheel silhouette while cutting ~37% of parked-car GLB vertices — freed ~80 KB in `north_handel` and reduced west_nord/west_sued/center sizes by 0.11–0.20 MiB.
- **`emit_oriented_quad_uv`**: planar quad emitter auto-orienting away from a reference world point with custom UVs (used for billboard faces, awning end caps, culvert dark mouths).
- **`add_shopfront_awning`**: sloped fabric/metal awning below fascia (`proj=1.14 m`, `drop=0.26 m`, `valance=0.21 m`) with end caps, mounting rail, and grounded square galvanized posts; checks outer edge against `is_asphalt`.
- **`_emit_compact_windows_rows`**: emits crisp framed THA7 windows + 3D sills on selected floor rows only (skips ground floor where secondary shopfront is installed).
- **`add_secondary_shopfront`**: crisp ground-floor glazed shopfront/entry portal on secondary street-visible faces: granite kick plinth + sill ledge, dark anthracite jambs/head/transom, recessed dark glazing (`THA7WindowAtlasDE`), 4–5 bays with central twin-leaf glazed double doorway + stainless pull handles + sidelights, buried concrete landing & up to 2 granite steps, sloped accent awning with grounded posts, and PIL fascia sign. Integrated into `add_detailed_building(..., secondary_shopfront=..., add_fascia_strip=True)` with `_emit_compact_windows_rows` on upper floors.
- **`_make_billboard_tex` / `add_directional_pylon`**: procedural 512×192 baseline SOF0 JPEG directional billboard textures (`ShopSign_BbPylonGewerbe`, `ShopSign_BbPylonHandel`, with crisp arrow shaft/head, header band, title/subtitle + border) and 6.7–7.0 m tall two-sided commercial directional pylons on grounded concrete footing plinths (`-0.45 m` buried), twin galvanized posts, cross braces/ladder rungs, navy secondary directional strip with yellow/grey edge bars, top LED hood & twin spotlight boxes, collision box registered. Dense footprint checks reject asphalt/collider/tree conflicts.
- **`add_swale_culvert`**: concrete culvert headwall + galvanized steel grate built on farm-track swale banks (not road surface): buried invert slab, individually grounded wingwall piers, top lintel beam + concrete coping slab, recessed dark shadow mouth, and 4-bar vertical + twin horizontal galvanized grate. Auto-searches outward along swale tangent for an asphalt-clear bank offset (`0.1 m` steps, generous corner margin `half_w + 0.28`, depth `off ± 0.30`).

### Cycle 5 Additions Per Sub-Block
- **`ks087_north_handel`** (B18, B19, B29): crisp secondary street-visible glazed shopfronts/portals with awnings on B18 `e0` (19.8 m, 11.2 m wide, 4 bays, navy awning + `HANDEL` sign), B19 `e1` (16.6 m, 11.4 m wide, 4 bays, red awning + `GEWERBE` sign), and B29 `e1` (25.5 m, 13.2 m wide, 5 bays, navy awning + `GEWERBE` sign). Upper-floor compact windows preserved above ground storefronts (ground floor suppressed). Corner grey pilasters frame secondary facade corners; deep primary facades gain navy + grey eave fascia accent stripes, granite base band, and a wall ladder. **2 tall commercial directional billboard pylons** placed near Stuttgarter Straße junction at `(5338,-1760) yaw=35°` (`GEWERBE / STUTTGARTER STR.`, 7.0 m) and `(5230,-1742) yaw=61°` (`HANDEL / HANNOVERSCHE STR.`, 6.7 m) — verified 0/45 asphalt footprint hits, 11.8 m / 38.4 m clear of sidewalks, no prop/tree/collider conflicts. Size held to **2.178 MiB** (<= 2.20 MiB pipeline cap).
- **`ks087_joka_logistik`**: SE chamfer architectural detailing on all 6 narrow nib faces (`e05,e07,e10,e12,e15,e17`): twin full-height galvanized/grey corner pilasters with dark reveal strips + base steel corner guards (12 pilasters), horizontal banding bands, upper louvered ventilation grilles (4 blades + dark recess), lower louvered intake panels (3 slats + dark recess). Subtle navy + grey eave fascia accent stripes and corner pilaster ribs on the 5 SE flank spans (`e04,e06,e08,e11,e14`). Added **1 roof-edge galvanized safety guardrail** along cleared south deck rim (`du 14..82, dv=-18.4`, 1.02 m tall with mid rail, posts & dense infill bars) plus **6 slim dark-framed PV/vent glass strip modules** along cleared south roof band (`dv=-16.2`, clear of south spine `dv=-8` and roof rim). Size: 1.421 MiB (was 1.296).
- **`ks087_west_rural`**: **2 galvanized culvert grates & concrete headwalls** at verified farm-track swale crossings — Crossing 1 on R2 track (Am Keilsberg) bank `(4587.4,-1903.5) off=1.80m` and Crossing 2 on R30 (Hamburger Straße) bank `(4551.3,-2111.8) off=3.80m`. Both grounded `-0.45 m` into terrain, 0 road_hits, 0 levitation. Size: 2.152 MiB (was 2.127).
- **`ks087_west_nord` / `ks087_west_sued` / `ks087_center_gewerbe`**: lean wheel geometry reduced sizes to 2.024 / 2.086 / 1.992 MiB (all content, fences, cars, stalls, awnings, ladders preserved).

### Cycle 5 Metrics
- 6 GLBs total ~11.85 MiB, 151,828 mesh tris, 304,349 verts:
  - `ks087_west_rural.glb`: 2.1524 MiB, 30,052 tris, 60,104 verts, 109 trees + 2 culverts/grates
  - `ks087_west_nord.glb`: 2.0242 MiB, 24,831 tris, 50,095 verts, 4 buildings
  - `ks087_west_sued.glb`: 2.0857 MiB, 27,572 tris, 55,388 verts, 8 buildings
  - `ks087_center_gewerbe.glb`: 1.9922 MiB, 24,390 tris, 49,564 verts, 2 buildings
  - `ks087_joka_logistik.glb`: 1.4205 MiB, 17,139 tris, 34,280 verts, 3 buildings (JOKA SE chamfer trim/louvers/guardrail/PV)
  - `ks087_north_handel.glb`: 2.1782 MiB, 27,844 tris, 54,918 verts, 5 buildings + 2 directional pylons
- 172 registered entries (6 GLBs + 166 native trees). Audit PASS 6/6, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 cross-border tree violations, `qa/audit_cycle_05.json` exit 0.

---

## Cycle 6 Architecture Additions (All 6 GLBs <= 2.1524 MiB, audit PASS)

### New Helpers in `build_ks_087.py`
- **`add_telecom_cabinet`**: grounded German street telecom cabinet (Telekom Muffe / VeKa): buried concrete plinth (buried -0.45 m), dark steel base skid, grey steel body (`IndCabinetGrey087`), twin slightly proud door leaves with central shadow seam, stainless T-handles, Telekom magenta brand band (`IndTelekomMagenta087`), horizontal louver vent strips (`FurnDE_CabinetVent087`), overhanging ventilated weather hood/roof cap (`IndCorrGrey087` + dark drip edge), rear upper vent strip, dense 15-point off-asphalt/collider footprint check, and `sc.register_collision_box(..., "prop", ...)`.
- **`add_cycleway_sign`**: grounded German StVO Z229-style round blue cycleway sign on galvanized post with buried skirt: layered 8-seg discs (white back rim, dark back plate, white front rim ring, deep blue `IndSignBlue087` inner disc), 3D white bicycle pictogram (two 8-seg wheel rings + frame/handlebar/seat bar quads), mounting clamps, and `stvo_Z229` prop anchor with `embed_m=0.24`.
- **`add_curb_inlet_grate`**: flush cast-iron stormwater curb inlet grates: concrete surround collar (`concrete_conc`, +0.022 m over local ground), dark cast-iron frame (`IndDockDark087`), 3 parallel galvanized grate bars (`GalvSteelDE`); 9-point off-asphalt footprint check.
- **`_make_handel_sign_atlas`**: shared 512×192 baseline SOF0 JPEG 2×2 fascia sign atlas (`ShopSign_Ks087HandelAtlas`, quality 82, `subsampling=0`, progressive=False) holding HANDEL / GEWERBE / GEWERBE_BLUE / HANDWERK tiles with UV rects; `add_fascia_sign`, `add_secondary_shopfront`, and `add_detailed_building` gained `sign_atlas`, `tex_key`, `uv_rect` support.
- **JOKA SE apron builder helpers**: `_pt_in_jok_coll`, `_annex_blocked` (B12/B13 polygons), `_paint_apron_quad`, `add_loading_arrow` (split shaft quads + 2-part arrowhead in `RM_LoadingArrowDE`), `_flush_concrete_patch`, `_add_safety_bollard` (6-sided square yellow steel bollards `IndSignYellow087`, buried -0.22 m, h=0.98 m).

### Cycle 6 Additions Per Sub-Block
- **`ks087_joka_logistik`** (1.5035 MiB): 11 flush `IndApronSlab087` loading apron slabs along inner SE flank faces (keeping dock faces' outer strip `3.55..5.15` to avoid overlapping existing aprons); 56 painted `RM_LoadingArrowDE` loading-zone arrows at +0.032 m lift; 76 white stall-divider quads (`RM_ParkingLineDE`); 72 yellow protective safety bollards along outer apron edge `d=5.08` (strictly outside JOKA OBB collider); fixed face-13 dock door loop to skip the B13 annex intrusion (`37.5 < u_c < 59.8`) and split face-13 canopy into left/right segments around the annex gap (10 docks preserved with 4 canopies).
- **`ks087_north_handel`** (2.0879 MiB, -90 KiB vs C5): shared 2×2 sign atlas; 4 extra empty striped concrete parking bays (14×4.8 m, 3 bays each, total 9 bays); **Z229 blue cycleway sign** at `(5236.0,-1735.5)` yaw 241 h=2.42; **Telekom utility cabinet** `telecom_cab_stuttgarter_1` at `(5227.8,-1746.0)` yaw 61°; **3 curb inlet grates** at `(5238.5,-1738.5)`, `(5158.38,-1721.71)`, `(5119.33,-1699.14)`; **6 green-buffer trees + 4 Baumscheibe pit street trees** (all >=7.5 m spacing, off asphalt) → 24 north trees total; 15 curated bay cars, 30 lamps, 2 NVV pylons + 3 glass shelters, 7 StVO signs, 56 zebra + 24 cycle-crossing RM quads preserved.
- **Parked-car wheel refinement**: `_add_wheel_lean` now uses 8-seg tire bands (capped from 10), 6-seg alloy rim, 3-spoke hub → cuts 21 verts/wheel (~55 KiB in `north_handel`) while preserving visible rounded tire silhouette + alloy rim face. Reduced west_nord 2.024→1.939, west_sued 2.086→2.026, center_gewerbe 1.992→1.848 MiB.
- **Diagnostic cameras**: `kassel_sector_helpers.py` gained `elif sid == "KS-087":` with 11 Cycle 6 `diagnostic_detail` cameras (`diag_c6_pylons`, `diag_c6_pylon1`, `diag_c6_pylon2`, `diag_c6_sh_b18/b19/b29`, `diag_c6_joka_se`, `diag_c6_joka_aerial`, `diag_c6_culvert`, `diag_c6_culvert2`, `diag_c6_bays`), rendered via Cycle 6 pipeline.

### Cycle 6 Metrics
- 6 GLBs total ~11.56 MiB, 146,974 mesh tris, 293,889 verts:
  - `ks087_west_rural.glb`: 2.1524 MiB, 30,052 tris, 60,104 verts, 109 trees, 5 imgs, 8 mats
  - `ks087_west_nord.glb`: 1.9393 MiB, 23,627 tris, 47,539 verts, 4 buildings, 11 trees
  - `ks087_west_sued.glb`: 2.0258 MiB, 26,712 tris, 53,588 verts, 8 buildings, 10 trees
  - `ks087_center_gewerbe.glb`: 1.8475 MiB, 22,326 tris, 45,212 verts, 2 buildings, 9 trees
  - `ks087_joka_logistik.glb`: 1.5035 MiB, 18,337 tris, 36,676 verts, 3 buildings, 13 trees (C6 SE aprons/arrows/bay lines/bollards + B13 dock/canopy split)
  - `ks087_north_handel.glb`: 2.0879 MiB, 25,920 tris, 50,770 verts, 5 buildings, 24 trees, 30 lamps
- 182 registered entries (6 GLBs + 176 native trees). Audit PASS 6/6, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`, `qa/audit_cycle_06.json` exit 0.


---

## Cycle 7 Architecture Additions (All 6 GLBs <= 2.12 MiB, audit PASS, score 9.6)

### New Helpers in `build_ks_087.py`
- **`_add_hedge_lean` + `MapScene.add_hedge` monkeypatch**: organic alphaMode="MASK" botanical hedge clone matching mapkit's multi-layer leaf cards; tall wild hedgerows (`height >= 1.2`) emit 2 domed top-crown cards (centred +/-0.26 w) instead of 3, saving ~2,362 leaf-card verts in `west_rural`; low sedges and trimmed privet keep 3-card crowns.
- **`_swale_frame` / `_swale_pt`**: orthonormal frame identical to `add_swale_culvert` for placing culvert-flanking props in (u along road, v along swale) coordinates.
- **`emit_boulder`**: 6-sided irregular faceted mossy basalt prism + apex, buried -0.30*height; skips if footprint (r*1.05 ring) touches asphalt.
- **`add_sedge_cluster`**: grounded alphaMode="MASK" riparian reed/sedge cluster of 4 crossed vertical foliage cards (`BotanicalLeafMaskDE`/`BotanicalLeafDarkDE`), asphalt-checked ring.
- **`add_timber_guardrail`**: weathered timber trail guardrail following live ground: buried square posts (0.14 m, -0.34..+0.92 m) every ~2.9 m plus two horizontal rails (0.46 m, 0.78 m) per segment, strict off-asphalt check on 3-line sweep.
- **`emit_wheel_oriented`**, **`add_docked_trailer`**, **`add_tractor_cab`**, **`add_forklift`**, **`add_pallet_stack`**: cycle-7 JOKA freight props with dense footprint checks and prop collision boxes.
  - Docked trailer: 8.0-8.4 m box with rear dark doors/lock rods/alternating red-white reflective strips/yellow underride bar, bogie tyres, landing legs, side underrun bars, mudflaps, blue side band, roof trim; registers `trailer_joka_docked_*`.
  - Tractor cab: cab-over 5.95x2.48 m unit with deflector, blue accent stripe, glazing, mirrors, exhaust, fuel tank, fifth wheel, 6 lean wheels; registers `tractor_joka_*`.
  - Forklift: yellow chassis/counterweight, overhead guard, mast channels/ties, carriage + twin forks, seat/steering/beacon, 4 lean wheels; registers `forklift_joka_*`.
  - Pallet stack: runners + deck boards + cargo variant 0 cardboard / 1 shrink-wrapped white block with blue strapping / 2 red/blue plastic crates; registers `pallet_*`.
- **`add_roof_billboard`**: bold rooftop JOKA KASSEL billboard above parapet: 4 steel H-columns on concrete plinths, 3 truss beams, navy backing board, two-sided 512x96 JOKA texture (`ShopSign_9fcb4a6214`, reused), 3 LED spotlight hoods; verifies all footprint corners against `poly_inset_ok(poly, ..., 0.55)`.
- **`add_bike_rack`**: galvanized Reihenbuegel rack, 3 hoops + top rails + base rails, collision box.
- **`add_waste_bin`**: two-bay waste/recycling station on concrete plinth with lids and blue/yellow label plates.
- **`add_cart_corral`**: galvanized tubular corral (4 posts, top/mid rails) with 3 lean nested red-handle carts.
- New materials: `IndCardboard087`, `RM_LoadingYellow087`, plus Cycle-7 solids `IndMossBasalt087`, `IndForkliftYellow087`, `IndCartRed087`, `IndBinDark087`.
- `build_and_spec` tightened to `max_mib=2.12`; `register_mats` applies 256px texture maps per block: `north_handel` trims secondary paving/concrete/plaster maps (`cobble_cool_de`, `block_warm_de`, `granite_de`, `concrete_conc`, `plaster_cream_de`, `plaster_warm_de`); `west_rural` trims `concrete_conc`.

### Cycle 7 Additions Per Sub-Block
- **`ks087_joka_logistik`** (1.7080 MiB): 7 rooftop billboards; 4 docked trailers; 5 tractors (SE bay, NE bay, 3 NW staging bays); 2 forklifts; 5 pallet stacks; 56 widended yellow `RM_LoadingYellow087` arrows + 102 yellow lane-edge band quads.
- **`ks087_north_handel`** (2.0119 MiB): 5 extra bay cars in 4 Cycle-6 bays (42% occupancy, 20 total); 2 new Telekom cabinets (`telecom_cab_stuttgarter_2/3`), 3 new curb inlet grates (total 6), 2 cart corrals, 3 bike racks, 2 waste/recycling bin stations.
- **`ks087_west_rural`** (2.0593 MiB): 57 guardrail boxes (6 lines) + 11 mossy boulders + 11 sedge/reed clusters around both culverts; lean wild-hedge top crown and 256px concrete maps save ~93 KiB.
- **Diagnostic cameras**: `kassel_sector_helpers.py` KS-087 block gained 9 Cycle 7 cameras: `diag_c7_joka_roof`, `diag_c7_joka_freight`, `diag_c7_dock_trailers`, `diag_c7_dock_close`, `diag_c7_culvert_c0`, `diag_c7_culvert_c1`, `diag_c7_north_furniture`, `diag_c7_north_bays`, `diag_c7_north_bike` (roof/freight pitch fixed to -22/-20 deg before re-render).

### Cycle 7 Metrics
- 6 GLBs total ~10.39 MiB, 127,056 mesh tris, 245,099 audit verts:
  - `ks087_west_rural.glb`: 2.0593 MiB, 29,902 tris, 59,870 verts, 109 trees, 5 imgs, 9 mats
  - `ks087_west_nord.glb`: 1.3421 MiB, 14,683 tris, 29,651 verts, 4 buildings, 11 trees
  - `ks087_west_sued.glb`: 1.7950 MiB, 18,996 tris, 38,156 verts, 8 buildings, 10 trees
  - `ks087_center_gewerbe.glb`: 1.4699 MiB, 16,670 tris, 33,900 verts, 2 buildings, 9 trees
  - `ks087_joka_logistik.glb`: 1.7080 MiB, 21,059 tris, 42,696 verts, 3 buildings, 13 trees, 28 mats
  - `ks087_north_handel.glb`: 2.0119 MiB, 25,746 tris, 50,626 verts, 5 buildings, 24 trees, 30 lamps, 43 imgs, 55 mats
- 182 registered entries (6 GLBs + 176 native trees). Audit PASS 6/6, 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`, `qa/audit_cycle_07.json` exit 0.

## Cycle 8: Finishing Polish (Dock Clearance, Billboard Lattice/Catwalk/Ladder, Cart Corral Detail, Culvert Bevels/Reeds, NW Yard Props)

### Cycle 8 Additions Per Sub-Block
- **`ks087_joka_logistik`** (1.9673 MiB, +0.2593 MiB): lowered face-13 `u=62.173` docked trailer `height_top` 3.42 → 3.27 m (gap to canopy lip 0.167 → 0.317 m, slab 0.347 → 0.497 m; wheels/legs grounded); all 7 rooftop billboards gained X-braced truss diagonals (12 lean `emit_bar_between` struts/board), rear catwalk deck with yellow toe strip + cantilevers/knee braces + galvanized guard/mid rails & stanchions + end returns, and a galvanized maintenance ladder between the middle columns with 3 rungs + grab bends; added 1 extra NW tractor cab (`IndContBlue087`, s=58.25, d=13.0) and 1 extra NW container (`IndContBlue087`, s=106.0, d=23.5). Totals: `roof_signs=7`, `docked_trailers=4`, `tractors=6`, `containers=5`, `forklifts=2`, `pallets=5`.
- **`ks087_north_handel`** (2.0364 MiB, +0.0245 MiB): both cart corrals' 6 nested carts gained twin galvanized wire-basket side rails (per side), red child-seat backrest flap + support ledge bar. No new textures; no extra 256px trim needed.
- **`ks087_west_rural`** (2.0937 MiB, +0.0344 MiB): all 23 guardrail posts gained weathered beveled frustum caps (`IndWoodWeathered087`, tapered 0.150 → 0.078 m, tiny 1 cm skew); all 24 terminal rail ends shortened and extended with tapered weathered end noses past end posts; added 3 taller meadow-edge reed clusters (1.14–1.26 m, 5 cards each) off `GM_ASPHALT`. New material `IndWoodWeathered087`; `guardrail_boxes=57`, `tall_reeds=3`.
- **Diagnostic cameras**: `kassel_sector_helpers.py` KS-087 block gained 5 Cycle 8 cameras: `diag_c8_joka_billboard`, `diag_c8_dock_u62`, `diag_c8_cart_corral`, `diag_c8_joka_nw_yard`, `diag_c8_culvert_posts`.

### Cycle 8 Metrics
- 6 GLBs total ~10.70 MiB, 131,756 mesh tris (dry-run), 253,215 audit verts:
  - `ks087_west_rural.glb`: 2.0937 MiB, 60,870 verts, 30,402 tris, 109 trees, 5 imgs, 10 mats
  - `ks087_west_nord.glb`: 1.3421 MiB, 29,651 verts, 14,683 tris, 4 buildings, 11 trees
  - `ks087_west_sued.glb`: 1.7950 MiB, 38,156 verts, 18,996 tris, 8 buildings, 10 trees
  - `ks087_center_gewerbe.glb`: 1.4699 MiB, 33,900 verts, 16,670 tris, 2 buildings, 9 trees
  - `ks087_joka_logistik.glb`: 1.9673 MiB, 50,472 verts, 24,899 tris, 3 buildings, 13 trees, 28 mats
  - `ks087_north_handel.glb`: 2.0364 MiB, 51,346 verts, 26,106 tris, 5 buildings, 24 trees, 30 lamps, 43 imgs, 55 mats
- 182 registered entries (6 GLBs + 176 native trees). Audit PASS 6/6 (`errors=[]`, `warnings=[]`), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`, `baked_trees=0`, COVER_WATER 0 cells covered, `qa/audit_cycle_08.json` exit 0. Honest visual score 9.7/10.

## Cycle 9: Roof PV Arrays, Billboard Ladder Safety Cage, North Green Buffer, Culvert Duckboard Pad & Extra Boulders

### Cycle 9 Additions Per Sub-Block
- **`ks087_joka_logistik`** (2.0482 MiB, +0.0809 MiB): added 5 large dark tilted PV array blocks (20 rows total, `FurnDE_SolarPanel` procedural cell texture + galvanized rack rails + dark low-edge frame lip, 0 new textures) in verified obstacle-free roof zones `[-9.9..14.1, 62.2..74.2]`, `[-68.1..-44.1, 60.8..72.8]`, `[-112.8..-88.8, 55.6..67.6]`, `[56.2..80.2, 69.3..81.3]`, `[73.8..97.8, 33.0..45.0]`; all 7 rooftop billboards' maintenance ladders gained 2 wall-tie brackets + 2-hoop half-round galvanized safety cage (`GalvSteelDE`).
- **`ks087_north_handel`** (2.0995 MiB, +0.0631 MiB): added 29 m meandering drainage swale ribbon (`swale_quads=92`, `IndSwaleBed087`/`IndSwaleGrass087`, 29 m arc (5258,-1718)->(5312,-1750), half-width 1.45 m, 100% off asphalt), 18 urban scrub clumps (2 crossed `FurnDE_PlanterShrub` MASK leaf cards each, reusing existing 512px alpha-cutout shrub texture, 0 new textures), and 8 site-verified native trees (`ks087_tree_177..184` linden/birch/oak, >=18 m from existing trees, off asphalt/bldgs/props). GLB 2.0995 MiB (close to 2.12 MiB cap).
- **`ks087_west_rural`** (2.0860 MiB, -0.0077 MiB): added 6-plank weathered timber duckboard approach pad with 2 sleeper runners at culvert c0 (u -1.16..1.16, v 3.34..4.68, terrain-conforming); added 4 extra mossy basalt boulders (`boulders=15`, c0/c1 outer banks).
- **Diagnostic cameras**: added 5 Cycle 9 cameras in `kassel_sector_helpers.py` KS-087 block: `diag_c9_joka_pv`, `diag_c9_billboard_cage`, `diag_c9_north_swale`, `diag_c9_north_green`, `diag_c9_swale_pad`.

### Cycle 9 Metrics
- 6 GLBs total ~10.78 MiB, 133,296 mesh tris (dry-run; 133,296): 
  - `ks087_west_rural.glb`: 2.0860 MiB, 61,230 verts, 30,570 tris, 5 imgs, 10 mats, 109 trees
  - `ks087_west_nord.glb`: 1.3421 MiB, 29,651 verts, 14,683 tris, 24 imgs, 34 mats, 4 buildings, 11 trees
  - `ks087_west_sued.glb`: 1.7493 MiB, 38,156 verts, 18,996 tris, 32 imgs, 44 mats, 8 buildings, 10 trees
  - `ks087_center_gewerbe.glb`: 1.4520 MiB, 33,900 verts, 16,670 tris, 22 imgs, 38 mats, 2 buildings, 9 trees
  - `ks087_joka_logistik.glb`: 2.0482 MiB, 52,704 verts, 26,015 tris, 18 imgs, 29 mats, 3 buildings, 13 trees; `pv_blocks=5`, `pv_rows=20`, `roof_signs=7`, `docked_trailers=4`, `tractors=6`, `containers=5`
  - `ks087_north_handel.glb`: 2.0995 MiB, 51,858 verts, 26,362 tris, 43 imgs, 57 mats, 5 buildings, 32 trees, 30 lamps; `swale_quads=92`, `scrubs=18`, new trees=8
- 190 registered entries (6 GLBs + 184 native trees). Audit PASS 6/6 (`errors=[]`, `warnings=[]`), 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`, `baked_trees=0`, COVER_WATER 0 cells covered, `qa/audit_cycle_09.json` exit 0. Honest visual score 9.8/10.

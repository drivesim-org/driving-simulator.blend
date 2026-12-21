# KS-065 — Kirchditmold West / Wahlershausen Nord Architecture Notes

## Sector Identity & Ground Truth
- **Sector**: `KS-065` (Tier 2, Kirchditmold, Kassel — Kirchditmold West / Wahlershausen North, "Kaffeemühle Direction")
- **bbox_world**: `[1500, 2400, -8250, -7100]` (900 m × 1150 m, ~1.035 km²)
- **anchor_xz**: `[1950, -7675]`, tiles `[[403,383],[403,384],[403,385],[404,383],[404,384],[404,385]]`
- **Terrain**: `y` 202.2 m – 259.2 m (steep Habichtswald hillside; valley in east/south, rising westward into Bergpark Wilhelmshöhe foothills).
- **Matched LoD2 + OSM buildings**: 510 total; 467 substantial (area ≥ 12 m², height ≥ 2.2 m; total LoD2 area ~64,086 m²). 43 tiny sub-12 m² sheds filtered.
- **Existing landmarks**: `[]` (`supersedes=[]`).

## Aerial DOP20 & Street Photo Observations
- **Aerial DOP20**: Lush leafy hillside residential suburb (Kirchditmold/Wahlershausen Nord) dominated by mature tree canopy, winding hillside streets, detached/multi-family villas and garden plots. Roofs mostly pitched clay/red-brown and dark slate/grey; facades cream, warm yellow-beige, white plaster, and red sandstone/brick. Large institutional complex of **SVLFG** (Weißensteinstraße 70–72) and **Gartenbetriebshof Bergpark Wilhelmshöhe** (Ochsenallee 91) anchors the NW. Denser multi-storey urban blocks and tram corridor line the southern edge along **Schanzenstraße / Wurmbergstraße** (tram 4 stops: Prinzenquelle, Stahlbergstraße, Hessenschanze). **Katharinenhaus** (Schanzenstraße 71, 19.3 m tall, SE) is the signature tall historic landmark.
- **commons_01 / 03 / 05 (Ochsenallee LSG 378517)**: Leafy hillside lane with old trees, stone/granite retaining walls, trimmed hedges, detached villas with gabled clay/slate roofs, and green garden boundaries.
- **panoramax_4c56eea5 (Weißensteinstraße)**: Curbside German street scene with concrete pavers, street trees, hedges, plaster institutional/residential fronts near SVLFG.

## Sub-Block Partitioning Strategy (Cycle 2: 7 Disjoint GLBs <= 2.20 MiB each)
Balanced 7-block guillotine partition inside bbox, each ~2.04–2.19 MiB, zero heavy decimation:
1. **`ks065_nw_campus`** — x 1500..2100, z -7675..-7100: 31 blds (~10,560 m²): bespoke SVLFG Hochschule (5 wings + forecourt + flagpoles + fascia signs), SVLFG Hauptgebäude (2 wings), Gartenbetriebshof Bergpark (3 pitched metal halls + yard apron + 7 garage doors + green signage), Eiscafé im Bergpark (octagonal kiosk with glazed band + wrap canopy), Stamm Wilhelm Busch; 15 sidewalk ribbons, 12 retaining walls, 8 lamps, 3 hedges, 38 trees.
2. **`ks065_ne_villas`** — x 2100..2400, z -7675..-7100: 72 blds (~9,120 m²): bespoke Zum Herkulesblick (4 wings + balconies + signage); leafy villas; 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 34 trees.
3. **`ks065_w_hills`** — x 1500..1985, z -8250..-7675: 72 blds (~10,608 m²): Ochsenallee hillside villas + Hessenschanze NVV stop hub (shelter, pylons, benches, planters, bollards, StVO signs, RM zebra decal); 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 44 trees.
4. **`ks065_mid_n`** — x 1985..2185, z -8000..-7675: 70 blds (~9,434 m²): Vor der Prinzenquelle north villas; 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 30 trees.
5. **`ks065_mid_s`** — x 1985..2185, z -8250..-8000: 67 blds (~7,296 m²): Prinzenquelle NVV tram/bus hub (2 shelters, pylons, RM zebra decal, benches, planters); 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 24 trees.
6. **`ks065_se_n`** — x 2185..2400, z -7960..-7675: 76 blds (~8,226 m²): Stahlbergstraße north & Zum Berggarten south; 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 24 trees.
7. **`ks065_se_s`** — x 2185..2400, z -8250..-7960: 71 blds (~8,714 m²): bespoke **Katharinenhaus** (4 wings + 12-seg verdigris copper cupola with lantern windows + 4 corner pinnacles + 3 slate dormers) + Stahlbergstraße NVV hub (2 shelters, pylons, RM zebra decal); 15 sidewalks, 12 walls, 8 lamps, 3 hedges, 22 trees.

## Architecture & Material Rules
- Generic buildings use a safe compact window emitter (6-tri framed `THA7WindowAtlasDE` windows + projecting 3D sills on all 4 sides, skipping any bay near live asphalt) with zero collapse decimation.
- Bespoke landmarks built from exact footprint slices in oriented (U,V) local frames: IoU vs OSM polygons 0.77–0.95.
- Custom materials: `CupolaCopperDE` (verdigris copper patina for Katharinenhaus cupola/pinnacles), `RM_ZebraCrossDE` (RM_* crossing decal, +0.020 m above asphalt).
- Safe deterministic builders replace brittle helper paths: linear-profile curb/paver ribbons (`add_safe_sidewalks`, step ≤ 0.03 m, curvature 0), off-road grounded lamps (`add_lamps`), grounded StVO signs (`add_grounded_sign`, fixes mapkit clamp-Z bug), dense asphalt probing (`_any_asphalt`).
- Strict asphalt-guarded placement for every building corner, sidewalk, curb, wall, hedge, lamp, sign, bench, planter, and native tree. 0 baked 3D trees; 0 hedge cores; all masks clipped strictly inside bbox and disjoint.

## Cycle 2 Built Results (100% Audit PASS, exit 0)
- 7 disjoint sub-block GLBs (`<= 2.20 MiB` each):
  - `ks065_nw_campus.glb`: 2.045 MiB, 37,656 verts
  - `ks065_ne_villas.glb`: 2.118 MiB, 49,631 verts
  - `ks065_w_hills.glb`: 2.142 MiB, 46,482 verts
  - `ks065_mid_n.glb`: 2.128 MiB, 40,825 verts
  - `ks065_mid_s.glb`: 2.101 MiB, 44,722 verts
  - `ks065_se_n.glb`: 2.119 MiB, 49,429 verts
  - `ks065_se_s.glb`: 2.186 MiB, 54,402 verts
- 459 generic + 6 bespoke multi-wing landmarks (all 467 substantial LoD2 buildings covered), 105 sidewalk/curb ribbons, 84 stone retaining wall segments, 56 grounded lamps, 21 hedges, 3 zebra crossings, 3 NVV hubs, **216 native `tree_*_lod1.glb` trees** (all >= 10 m, 0 GLB tris), 223 registered entries.
- 0 road_hits, 0 levitation, 0 wheel_sink, 0 curb_wavy, 0 mask_overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, 0 tree separation violations.
- Honest visual score: **8.1/10** (Cycle 1: 6.4/10). Cycle 3 targets: fuller continuous sidewalks/hedges on steep lanes, deeper recessed windows/trim on hero fronts, textured zebra crossings, more street furniture and landmark close-up readability.

---

## Cycle 3 (2026-12-19) — Hero recessed architecture, continuous curbs, 46 striped zebras
- **Builder** `build/build_ks_065.py` now splits the sector into **19 disjoint sub-block GLBs** (masks inset 1.2 m), each <= 2.165 MiB, 661,473 verts total, **zero decimation**.
- **Textures**: local optimised cache `build/tex_cache_opt` (256 px JPEG / alpha PNG, ~17 MB) for fast, small exports.
- **Heroes** (all true 3D recessed `add_window_grid`, granite stringcourses, eave cornices, slate dormers, chimneys):
  - SVLFG Hochschule: 5 wings (`svlfg_hochschule_main/atrium/north/south/annex`) + paver forecourt, 3 flagpoles, SVG sign bands.
  - SVLFG Hauptgebäude: 2 wings (`svlfg_haupt_main/west`).
  - Weissensteinstr. 70: exact 23-vertex DP-simplified OSM polygon, 5 floors, deep grids on 4 largest outer faces, rooftop penthouse/HVAC.
  - Stamm Wilhelm Busch: stone tower hip wing; Gartenbetriebshof: 3 metal halls + yard apron + crates + green signs; Nursery hall 684 m² + roof vents; Eiscafé: exact 8-pt octagon, curtain glazing band, wrap canopy, striped red/cream awnings.
  - Katharinenhaus: 4 wings (`main/north_wing/turret_bay/south_wing`), verdigris copper drum + 8 lantern windows + dome + lantern + mast + 4 corner pinnacles; dormers & cornices.
  - Zum Herkulesblick: 4 wings, balconies (north face2), shopfront with red awning on face2 (needs moving to south face0 in Cycle 4).
- **Sidewalks**: `build/sw_cycle3.json` cache of **478 pre-validated chunks** (~9 km, step 0.92 m, smooth max-road+0.13 profile, slope clamp 0.028, both-diagonal audit sim, seams < 0.62 m deduped, asphalt-grazing end stations trimmed at emit). Cross-section: buried riser, `BordsteinGranitDE` beveled curb 0.16 m, `concrete_block_de` paver 1.35 m, buried outer skirt, end caps. All blocks `curb_wavy=0`, `road_hits=0`.
- **Zebras**: 46 `RM_ZebraWhiteDE` striped crossings from `ZEBRAS` table (bars 0.5 m × ~2.9 m, pitch 1.0 m, lift 0.018, clipped per bar to live asphalt).
- **Garden/furniture**: lean ~76-tri alpha-MASK hedges (`add_lean_hedge`), iron fences (`add_iron_fence`), bike racks (`add_bike_rack`); 90 props (benches, hex planters, NVV pylons, bollards, post boxes, parking meters), 5 NVV shelters (`scene.add_bus_shelter`), 45 grounded StVO signs, 146 stone retaining walls, 133 lamps, 298 native trees.
- **Cameras**: added 18 KS-065 diagnostic_detail cameras in `tools/kassel_sector_helpers.py` (`diag_svlfg_campus`, `diag_katharinenhaus`, `diag_herkulesblick`, `diag_weissenstein70`, `diag_curb_*`, `diag_zebra_*`, etc.).
- **Audit**: 100% PASS exit 0 — 19 GLBs + 298 trees = 317 entries; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6.
- **Known gaps for Cycle 4**: 23 hedges / 6 fences still below 60+ target; 0 recycling banks; 6 buildings skipped (461/467); Herkulesblick shopfront on north face; generic villa facades still compact-window despite flagship deep grids; sidewalk inter-block seam gaps.


---

## Cycle 4 (2026-12-20) — Full building coverage, 61 hedges, 19 recycling banks, 29 bike racks, seam-bridged curbs, worn zebras, Herkulesblick south front
- **Builder** `build/build_ks_065.py` (Cycle 4): all 19 GLBs `<= 2.197 MiB`, **792,543 verts**, **zero decimation**. `SW_CACHE` switched to `build/sw_cycle4.json`; bridge chunks carry a third tuple element `"__bridge__"` and `emit_sidewalk_chunk(..., is_bridge=True)` skips trim for `len<2` bridge chunks.
- **Sidewalk seam bridging**: `build/sw_cycle4.json` = 476 trimmed chunks + **39 same-block seam-bridge ribbons** (|dy| <= 0.05, verified 0 failing components) + **11 cross-block closure extensions** (22 endpoints extended 0.5–0.75 m along tangent to meet the neighbor half-way; all endpoints verified off asphalt). Total **515 runs**; per-block audit sim max_step 0.0344 m, max_curv 0.0223; all blocks curb_wavy=0, road_hits=0. Generator script archived in `/tmp/ks065_make_sw4.py` (pre-extension cache backup `/tmp/ks065_sw_cycle4_pre.json`).
- **Zebras**: added `RM_ZebraWornDE` (0.74,0.74,0.71, rough 0.84) every ~2 of 5 bars (worn narrower 0.93x); base `RM_ZebraWhiteDE` toned to (0.84,0.84,0.82); both registered in `register_extra_mats` (which now also calls `furniture_de._bind_furniture_materials(scene)`). `add_striped_crosswalk` enumerates bars with `bi_idx`.
- **Footprint fitting & height fix**: new helpers `_fast_asph(f, wx, wz, pad)`, `_poly_area_xz`, `_corners_clear_generic`, `_fit_building_footprint(scene, b, bbox)` (primary oriented-rect pad 0.95; fallbacks: OSM polygon shrink pad 0.95/0.80/0.65 with 1.40x area cap; rect/poly shrink+shift offsets up to +/-2 m). Recovered all 6 previously skipped buildings (467/467 built). Main() copies the building dict and overrides unnamed OSM-default 10.65 m heights for **56 low outbuildings**: `garage/garages/carport` -> 2.95 m, `shed/hut/allotment_house < 90 m2` -> 3.40 m, `yes < 36 m2` -> 3.55 m.
- **Generic stock villas**: dynamic face list `range(bh.n_edges)`; polygon footprints get flat roofs; top **3** buildings per block (area>=115, h>=6.5) get true recessed window grids; `frame_de` alternates 1-in-5 `DarkMetalFrameDE`; stringcourses down to area>=130 and a second stringcourse for floors>=3 & area>=165; dormers from area>=72 (twin dormers when L>=9.6 & area>=108); roof clutter/chimneys from area>=42; `_customize_generic` forces plaster_grey_de/gable/clay on sheds/huts/allotments <90 and concrete flat on tiny `yes` <36.
- **Herkulesblick**: `deep_wing(..., shop2=None)` added and shop spec supports `ground_h`. Main wing shop on face0 (south street front): "ZUM HERKULESBLICK", red awning (156,34,26), `ground_h=2.30`; west wing has both `shop` (face2) and `shop2` (face0) with red awning + sign, `ground_h=2.85`. Verified in `diag_herkulesblick.jpg` — dark glazed restaurant front + red awning visible on south facade (partly behind street-tree canopy).
- **Garden generator** (`garden_runs_along_streets`) rewritten: includes named + unnamed `service` streets; per-station progressive offsets 1.90->6.30 m beyond asphalt edge, building pad 0.45, `_fast_asph(...,0.88)`; straight sub-runs <=11 m, perp dev <=0.28, ground relief <=1.65, spacing 4.2 m; 3:1 hedge:fence. `add_garden_hedges_and_fences` uses `rad_clear=0.94` hedge / 0.55 fence, `_any_asphalt`, `b_idx.hit(...,0.44)`; records avoid points in `scene._ks_avoid`. `HEDGE_RUNS` per-block (sum 66) -> **61 hedges + 7 fences**.
- **Street furniture & recycling**: new `add_compact_recycling_bank(scene, wx, wz, yaw_deg)` (~230 verts, 3-igloo bank: buried concrete pad slab + 3x10-seg domes `FurnDE_GlassWhite/Brown/Green` + dark chute hoods; off-asphalt at 0.30, buried pad). `BANK_SITES` has 19 entries (one per block; placed right after hedges so vertex budgets cannot block it; final build 2 placements: ne_herkules (2270.0,-7331.0,0), mid_prinz_e (2184.0,-7819.0,0), se_stahlberg_s (2329.0,-7912.0,0), se_katharinen (2323.0,-8022.0,30)). `place_bench(wx,wz,yaw,length,max_verts)` tries `find_flat_spot` (flat_r 1.0, relief 0.30) then falls back to a graded `concrete_block_de` pad 2.16x1.04 m buried 0.55 m + bench on top (`add_collider=False`). `EXTRA_PROPS` per block and `V_LIMITS` per-block vertex ceilings (49000–54900) added in `build_details`. Final counts: **props 172, bike_racks 29, recycling_banks 19**.
- **Audit**: 100% PASS exit 0 (`qa/audit_cycle_04.json`) — 19 GLBs <= 2.197 MiB (`ks065_se_katharinen`), 792,543 verts, 317 entries, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0. Zero emergency decimation.
- **Renders**: `renders/cycle_04/` 33 shots + `renders/cycle_04/sheets/` 10 matched comparison sheets regenerated after the final build-2 audit.
- **Honest visual score**: **9.0/10** (Cycle 3: 8.5, Cycle 2: 8.1, Cycle 1: 6.4). Remaining gaps for Cycle 5: fences still rare (7 vs 61 hedges), deep recessed windows flagship-only (top-3/block), Herkulesblick awning partly occluded by street trees, Katharinenhaus cupola/lantern coarse, `se_katharinen` at 2.197 MiB headroom, steep-lane short curb runs, recycling banks small/signage-less.
- **Ops note**: `register_sector_scenes` returns `{}` in builder stdout (benign; audit registration check passes with 317 entries).


---

## Cycle 5 (2026-12-20) — 40 fences, 51 promoted deep-window villas, reworked Herkulesblick front, detailed Katharinenhaus cupola/entry, enlarged labelled Altglas banks, NVV hub benches, 91 curb bridges
- **Builder** `build/build_ks_065.py` (Cycle 5): export ceiling lowered to **max_mib=2.13**; all 19 GLBs <= **2.124 MiB** (`ks065_w_ochsen_s`), **804,767 verts**, zero decimation, **zero audit errors/warnings**.
- **Sidewalk emitter rewrite**: `emit_sidewalk_chunk` now emits 5-ring indexed ribbons (riser, 0.16 m granite curb top, 1.35 m paver top, outer skirt, end caps) with shared vertices and `smooth=True` so glTF export merges strip vertices (Blender 54,148 -> ~17.6k sw verts; glTF pos counts ~20–58% savings), freeing ~112k verts across the sector for detail. `SW_CACHE` switched to `build/sw_cycle5.json` = 476 chunks + **91 bridges** (39 C4 + 52 new same-block micro-bridges found by `/tmp/ks065_sw_c5b.py`: coarse 0.32 m stations, smoothstep for d<=2.2 m, |dy|<=0.16, greedy validation against `/tmp/ks065_sw_sim.py` curb-top audit replica; final sim max_step 0.039, max_curv 0.033, 0 bad components).
- **Garden fences/hedges**: `add_iron_fence` rewritten as slim 2.5D picket fence (2 rails + tapered single-quad pickets @0.44 m + buried square posts @2.6 m). `garden_runs_along_streets` assigns fence-eligible street rows (`(hash(nm)+side)%3==0`) with tighter offsets (1.35–5.9 m), keeps hedges at 1.90–6.30 m, adds `_GARDEN_KEEPOUT` `(2150..2193, -7488..-7457)` protecting the Herkulesblick terrace, and selects runs with a 42% fence quota (`HEDGE_RUNS` raised to sum ~88). Final: **49 hedges + 40 fences**.
- **Deep-recessed villa promotion**: `add_generic_building(..., deep1=False)` picks 1 long street/garden-facing face for promoted villas; `DEEP_N` table (sum 52) promotes candidates beyond the top-3 flagships (area>=55 m2, h>=6.0 m). Result: **51 additional villas** realized with recessed window grids (1 poly-blocked in mid_prinz_w), flagship 3/block unchanged.
- **Zum Herkulesblick**: west-wing north face2 now takes a full-width glazed shopfront (`text=None, awning=None, margin 0.035`, ground_h 2.85) and custom code adds the red sloped awning (1.02 m projection, 0.36 drop, valance, side gussets), a 5.0 m garnet/cream `make_shop_sign_tex("ZUM HERKULESBLICK", bg=(104,26,20), fg=(252,238,204))` fascia box on the unoccluded east bay (u 0.55..5.55), plus a double-sided hanging bracket signboard at 0.82 m projection. South face0 shopfront retained (margin 0.07, ground_h 2.85). Removed stale duplicate `build_herkulesblick` definition left by earlier patch.
- **Katharinenhaus**: cupola raised to `top_y = k1.eave_y + 0.78*k1.roof_h`, drum r=2.28 m/16 seg, slate weathering skirt from 3.35 m radius, 8 lantern windows with anthracite mullions + granite sills, 16 standing-seam copper ribs (drum + dome), 3-bay glazed lantern (r=0.74/0.86), mast + copper finial + weathervane cross-bar; 4 copper downspouts with funnels & brackets per wing; entrance on west face0 uc=7.75: granite pilasters, two-tier granite hood, name band (`KATHARINENHAUS`, dark green/cream) at y_d0+3.44..3.94, bronze plaque, grounded granite landing slab + buried sides, cheek walls with stone balls, 8.6×2.2 m paver forecourt apron checked off-asphalt.
- **Recycling banks**: `add_compact_recycling_bank` rebuilt (~430 verts): 1.98×0.64 m concrete pad (buried 0.16 m), 3 × 12-seg smooth domes (r=0.505 m, h~1.60 m) `FurnDE_GlassWhite/Brown/Green`, anthracite rain hoods (5 faces), two dark chute baffle plates per igloo, anthracite label frame + `FurnDE_GlassLabel` plaques (WEISSGLAS/BRAUNGLAS/GRUENGLAS) on local +z front, top hatch lids. All 19 blocks bank=1.
- **NVV hub benches**: new `add_lean_hub_bench` (~180 verts; timber slats, galvanized legs/back uprights); `EXTRA_PROPS[key]["hub_benches"]` adds 4 at Hessenschanze (w_ochsen_s), 4 at Prinzenquelle (mid_schanz_m), 3 at Stahlbergstraße (se_katharinen); all sites pre-probed asphalt=0, relief<=0.16. Final props 185; bike racks 34 (place_bike cap re-enabled by freed budget).
- **Audit**: 100% PASS exit 0 (`qa/audit_cycle_05.json`) — 19 GLBs <= 2.124 MiB, 804,767 verts, 317 entries, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, 0 road_hits/levitation/wheel_sink/curb_wavy.
- **Renders**: `renders/cycle_05/` (33 shots) + `renders/cycle_05/sheets/` (10 comparison sheets), regenerated from final build-2 GLBs.
- **Honest visual score**: **9.4/10** (C4 9.0, C3 8.5, C2 8.1, C1 6.4).
- **Known gaps for Cycle 6**: hedge count dipped 61->49 (fence quota); 1 poly-blocked deep1 villa; Herkulesblick north fascia in shade (needs brighter bg); Katharinenhaus entrance edge-on from hero cam; steep-lane gaps on riedwiesen/am juliusstein/wurmbergstrasse (dy 0.10–0.17); bank plaque single-sided; `se_katharinen` (2.117) / `w_ochsen_s` (2.124) near 2.13 ceiling.

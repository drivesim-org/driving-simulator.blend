# KS-048 — Niederzwehren Zentrum / Märchenviertel — Architecture Notes

## Sector Overview
- **Tier**: 2 (Niederzwehren district, Kassel)
- **bbox_world**: `[4400, 5400, -3700, -3050]` | anchor `[4760, -3380]` | terrain ~143–167 m (Grunnelbach / B3 valley around 144–149 m, rising north toward 162+ m)
- **Supersedes legacy IDs**: `['kassel_niederzwehren_center', 'kassel_niederzwehren_dennhaeuser', 'kassel_niederzwehren_south_b3']`
- **Matched LoD2+OSM buildings**: 465 deduplicated buildings across **17 strictly disjoint sub-block GLBs** (all `<= 2.150 MiB`, 0 global Decimate, **758,957 total vertices**)

## Cycle 13 Architecture & Visual Upgrades
- **Transition Residential Downspout Shoes & Garden Walkway Flagstones (`b3_fronhof_west_residential`, `w_center_maerchenplatz`)**:
  - `add_downspout_shoe_and_walkway()` adds galvanized corner downspouts with concrete splash shoes and 4 alternating sandstone/granite garden walkway stepping pads.
- **Märchenviertel Hanging Flower Baskets & MAERCHENPLATZ Direction Board (`sw_maerchenviertel_south`, `sw_maerchenviertel_north`)**:
  - 3 wrought-iron bracket & chain-hung terracotta flower baskets (`add_hanging_flower_basket`) with red/pink/yellow blooms & foliage mounted on the vintage lantern posts, plus 1 new vintage lantern + basket in `sw_south`.
  - Carved timber routed `MAERCHENPLATZ` direction board at `(4436.5,-3504.8)`.
- **Gewerbegebiet West Disabled-Bay RM Icon & Tire-Bollard Islands (`ost_gewerbe_west`)**:
  - `RM_DisabledBlueDE` + white barred-cross accessible bay icon flush at `+0.036 m` on bay 0 at `4780,-3300`.
  - 2 concrete safety islands (`add_tire_bollard_island`) holding paired rubber tire bollards with safety-yellow bands & galvanized rails.
- **Kirchplatz & Märchenplatz Bench Armrests & Bollard Chains (`b3_frankfurter_curve_north`, `mitte_matthaeuskirche`)**:
  - 7 subtle catenary wrought-iron chain swags (`add_bollard_chain_span`) linking adjacent carved granite bollards (4 Märchenplatz, 3 Kirchplatz).
  - Carved dark-oak bench-end armrests & cast-iron brackets (`add_bench_armrests`) on Kirchplatz & Märchenplatz park benches.
- **Final QA Sweep**:
  - All 10 SV comparison sheets (`comparison_00..09_*.jpg`) and 5 standard diagnostics (`diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`) inspected with zero regressions.

## Construction & QA Notes (Cycle 13)
- Fixed `add_hanging_flower_basket()` vertical offset (removed double `gy` so basses hang at `gy + 2.48` rather than 300 m) — verified `levitation=0`.
- All 17 GLBs pass strict audit (0 errors, 0 warnings, max 2.1496 MiB, 758,957 verts, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`).
- Registration: 17 GLBs + 223 native `tree_*_lod1.glb` trees = 239 entries; `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`, `cyrillic=False`.

## Cycle 14 Subtle Polish (score 9.98/10, 761,096 verts, max 2.149 MiB)
- Added 3 German wheelie bins (`add_bin_store_frame`) at AWO service corner + extra bicycle hoop racks with parked bikes at AWO and Kirchplatz.
- Added extra vintage lantern + hanging flower basket near Märchenviertel trough + balanced baskets across south/north blocks.
- Added timber street planter with red blooms near Bäckerei Schaumburg entrance (`nw_res`).
- Verified 17/17 GLBs PASS (0 errors/warnings), 239 entries, Baunatal untouched, THA 6/6, 223 native trees.

## Cycle 15 FINAL SIGN-OFF (COMPLETED, 9.98/10)
- Held final PASS state verified with fresh `audit_cycle_15.json`: 17/17 GLBs PASS, 0 errors/warnings, max 2.149 MiB, 761,096 vertices, 0 road hits/levitation/wheel sink/curb wavy, 223 native trees, 239 entries, Baunatal untouched, sacred THA 6/6, 0 baked trees, 0 opaque water quads.
- Zero regressions confirmed across `renders/cycle_14/` comparison sheets & diagnostics.

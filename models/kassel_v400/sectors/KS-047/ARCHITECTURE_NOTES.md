# KS-047 — Niederzwehren Nordwest / Korbacher Straße (Architecture Notes)

## Geography & Spatial Layout
- `bbox_world: [3600, 4400, -4300, -3450]`, `anchor_xz: [4100, -3875]`, Tier 2, 800 m × 850 m.
- Terrain slopes down steadily from NW (~193 m) toward SE (~150 m); overall grade ~5% across the sector, local street grades 1.5–3.5%.
- **Korbacher Straße** (tertiary, E-W across center at `z ~ -3617..-3665`), **Am Kranichholz** (living street, N-S at `x ~ 4035..4047`), NVV stop **Am Kranichholz** at `(3990.2, -3620.6)`, **Am Rosengarten** (`z ~ -3775`), **Heckenpfad** (`x ~ 3711`), **An der Turnhalle** (`z ~ -3994`), **Langenhofsweg** (`x ~ 4158..4166`), **Brüder-Grimm-Straße**, **In der Hofstatt** (`x ~ 4210`), **Märchenweg** (`z ~ -3551`), **Leimbornstraße** (`z ~ -4093`).

## Cycle 3 Architecture — 9 Disjoint Sub-Block GLBs (`<= 2.20 MiB` each)

| # | GLB | Rect `[x0,x1] × [z0,z1]` | Blds | Tris | Size | Trees | Curbs | Key content |
|---|-----|--------------------------|------|------|------|-------|-------|-------------|
| 1 | `ks047_01_nw_magazinhof_gewerbe` | `[3600,4030] × [-4300,-4070]` | 62 | 24,133 | 2.176 MiB | 19 | 8 | Bespoke Möbel Boss, Action, Alte Heeresbäckerei, Silos S/N/W, Halle08, Parkhaus + residential |
| 2 | `ks047_02_ne_herz_jesu_zentrum` | `[4030,4400] × [-4300,-4070]` | 56 | 21,135 | 2.021 MiB | 18 | 12 | Refined Herz Jesu Kirche + cloister link, Comenius Schule 4 wings + gym, Pfarrbüro, Kita |
| 3 | `ks047_03_w_turnhalle_heckenpfad` | `[3600,4090] × [-4070,-3890]` | 72 | 21,499 | 2.008 MiB | 21 | 14 | Full-detail residential, Heckenpfad continuous sidewalk, An der Turnhalle curbs |
| 4 | `ks047_04_e_leimborn_langenhof` | `[4090,4400] × [-4070,-3890]` | 75 | 21,121 | 1.985 MiB | 21 | 12 | Full-detail residential, Langenhofsweg sidewalk, Leimbornstraße curbs |
| 5 | `ks047_05_w_rosengarten` | `[3600,3788] × [-3890,-3450]` | 69 | 22,193 | 2.055 MiB | 19 | 17 | Full-detail residential, Am Rosengarten curbs, crosswalks, Korbacher West |
| 6 | `ks047_06_sw_am_kranichholz` | `[3788,4060] × [-3890,-3450]` | 64 | 24,619 | 2.176 MiB | 20 | 14 | Full-detail residential, NVV 2-bay shelter (vitrine/bench/bin) + 2 pylons, Am Kranichholz curbs |
| 7 | `ks047_07_sc_korbacher_mitte` | `[4060,4159] × [-3890,-3450]` | 74 | 21,283 | 2.003 MiB | 19 | 5 | Full-detail residential (no lite mode), Korbacher Mitte sidewalks, garden walls/fences |
| 8 | `ks047_08_se_korbacher_ost` | `[4159,4292] × [-3890,-3450]` | 69 | 22,566 | 2.056 MiB | 17 | 13 | Full-detail residential (no lite mode), Korbacher Ost + In der Hofstatt curbs |
| 9 | `ks047_09_se_hofanlage_korbacher` | `[4292,4400] × [-3890,-3450]` | 70 | 21,296 | 2.009 MiB | 21 | 7 | Bespoke Fränkische Hofanlage (courtyard well/wagon/barrels/bench/flower bed/coping), Highrise mjad |

Totals: **611 modeled buildings**, **175 native trees** (`linden`/`oak`/`birch`/`conifer`/`broadleaf`, spacing >= 6.2 m), **~102 continuous curb/sidewalk runs** across 14 traced lanes, **199,845 tris**, **393,274 exported GLB verts**, total 18.5 MiB across 9 strictly disjoint masks (0.5 m seam clearance), audit 100% PASS with `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`.

## Cycle 3 Key Design Details
- **Full-detail facades everywhere**: `lite=0` globally; 9-block partition keeps every GLB <= 2.20 MiB. All residential homes use full multi-bay/multi-floor casement/raffstore windows with proud frames, sill ledges, mullions, entry portals, and apartment balcony stacks on all 4 faces (front + secondary streets + rear).
- **Roof variety & micro-relief**: deterministic ~18% hipped roofs on residential stock / large footprints, clay vs slate/anthracite cycling, steep 4-slope **mansard caps** with galvanized ridge trim on flat multi-storey apartments, pitched **Dachgauben dormers** on larger gables, zinc eave gutters, vertical zinc downspouts on ~1/3 homes, expanded wall palette (ochre/rose/sage plaster, sand/red brick).
- **Continuous sidewalks & curbs**: `trace_all_lanes(gt)` + `trace_strip_runs` sample road edges at 0.2 m with 1-2-1 lateral smoothing and 0.42 m outward delta across 14 lanes; `emit_sidewalk_continuous` emits shared-vertex 4-strip `BordsteinGranitDE` granite riser/bevel/top + paver top + outer skirt + end caps with Lipschitz slope cap and Gaussian smoothing. `emit_block_streets` clips runs per block, verifies Gate 6d with 1 m bin medians and step<=0.034/curv<=0.062, falls back through tighter step/trim/offset ladders and rolls back on failure.
- **Commercial forecourts (B1)**: Möbel Boss, Action, Silo Süd, Parkhaus each have painted parking bays (manual flush vehicles `wheel_sink=0`, `parking_above_fsb=0.020 m`), lightweight reflective-band steel bollards, and steel shopping-cart corrals with nested carts.
- **NVV Haltestelle Am Kranichholz (B6)**: authentic 2-bay Kassel burgundy shelter at `(3994.0, -3612.6)` with timetable vitrine, bench and waste bin; NVV stop pylons at OSM stop positions `(3990.2,-3626.5)` & `(3990.3,-3614.6)` + bollards; crosswalks across Korbacher and Am Kranichholz.
- **Residential street edge**: sandstone low garden walls with coping or timber post-and-rail fences (`emit_garden_edge`), paved driveway aprons (`emit_driveway_apron`), ceramic house-number plates on ~50% homes.
- **Fränkische Hofanlage (B9)**: material-contrasted wings — `hof_main` sandstone wall + clay roof + deep 0.84 plinth; `hof_barn` sand brick + slate roof + 0.98 plinth; `hof_stable` warm plaster + clay roof + 0.74 plinth; weathered dark sandstone courtyard coping; new courtyard props include octagonal sandstone well with dark water + timber winch + mini clay roof, wooden farm wagon with bed/side boards/wheels/drawbar, two steel-hooped timber barrels, timber bench, and sandstone-edged flower bed with hedge tufts.
- **Heroes retained & polished**: Herz Jesu octagonal rotunda with verdigris roof/lantern/cross/buttresses/portico/cloister link; Comenius 4-wing school+gym; Möbel Boss/Action/Alte Heeresbäckerei/Silos/Halle/Parkhaus bespoke industrial architecture.
- **Crosswalks & planting**: `RM_zebra_stripe` stripes verified on live asphalt at `+0.018 m`; alpha-MASK garden hedges retained; 175 native tree entries with >= 6.2 m spacing.

## Cycle 4 Candidates
- Dormer side cheeks/verge trim, hero ridge/valley metalwork; cart-corral canopies/signage & additional staggered flush cars; NVV tactile strip/stop island/bus-bay marking; Hofanlage 3D cobble ground, protruding Fachwerk beams, ridge tiles/weathervane; rear-courtyard micro-detail and corner curb returns at mask seams.

## Cycle 4 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 4**: 01 `2.051 MiB`, 02 `2.090`, 03 `2.109`, 04 `2.071`, 05 `2.135`, 06 `2.139`, 07 `2.071`, 08 `2.145`, 09 `2.121` (all <= 2.15 MiB); tris 22.3k-24.2k; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **Roof micro-relief**: `RoofClayReliefDE`/`RoofSlateReliefDE` (same Poly Haven diffuse/normal/rough cache, `nor_strength` 1.55/1.45) used on pitched roofs in B2-B9; `add_ridge_cap` emits compact triangular clay `RidgeClayDE` / slate `RidgeSlateDE` ridge prisms with gable end caps on street-facing roofs; `add_dormer` adds mini ridge cap, bargeboard verge strips, apron flashing and cheek fascia; Möbel Boss 22 standing-seam ribs + ridge cap; Heeresbäckerei slate hip ridge cap + ridge vents; silo gable ridge caps; weathervane on Hofanlage.
- **Forecourts**: `add_cart_corral` upgraded with steel dual-slope glass canopy, ridge bar, fascia box and `EINKAUFSWAGEN` PIL sign. `add_parked_car_lite` (sculpted 6-station body + octagonal wheels, `Car*LiteDE` solid paints, ground at min `max_ground` + 0.012, registers `vehicle` collision box) placed 15 flush cars: Möbel Boss 3, Action 4, Silo Süd 2, Parkhaus 3. `add_ground_patch` terrain-following concrete aprons with granite skirts; `add_painted_symbol` accessible (blue/white wheelchair glyph) & loading (yellow frame/cross) stall markings.
- **NVV Am Kranichholz (B6)**: `add_tactile_curb_strip` reads the emitted curb profile `y_top` and lays `TactileYellowDE` strip + ocher border ribs; `add_nvv_stop_island` builds a 7×4 terrain-blended concrete ramp/stop island with granite kerbs from sidewalk top (y~162.56) to shelter terrace (y~162.04); `add_bus_bay_rm` lays `RM_bus_bay` yellow zig-zag bus-bay boundary at `road_y+0.018` (x 3984.6..4005.8); `add_nvv_lightbox` double-sided `NVV FAHRPLAN` ad cabinet at `(3998.7, -3611.75)` with burgundy header; north pylon re-seated to level terrace (no-bin pylons).
- **Fränkische Hofanlage (B9)**: connected U-plan: `hof_main` (u -12.66..12.66, v 0.6..4.84; 2F 3.42 m, stone wall, RoofClayReliefDE, 0.84 plinth), `hof_barn` (u -12.66..-7.2, v -4.84..0.6; 1F 4.55 m brick_sand, RoofSlateReliefDE), `hof_stable` (u 7.0..12.66, v -4.84..0.6; 1F 3.30 m plaster_warm, RoofClayReliefDE). Courtyard `u -7.05..6.85, v -4.67..0.48` paved with 12×5 terrain-conforming `HofCobbleDE` grid (+0.022 m) + granite border/sett bands, dark gutters, flagstone path; segmented terrain-following sandstone garden walls (`add_hof_front_wall`) at north edge + street front; 3D protruding dark-oak Fachwerk (`emit_frame_box` depth 0.10-0.14 m + `add_fachwerk_diag` braces): sill, jetty beam + corbels, wall plate, bay posts, braces, king-post gables; arched oak barn gate, shutters, chimneys, ridge caps, wrought-iron weathervane; courtyard props (well, wagon, barrels, bench, flower bed) re-seated on cobble court.
- **Micro-life & seam joinery**: `scatter_micro_life` places `add_bin_pair` wheelie bins and `add_bike_rack` hoops+bikes in clear rear/side yards (B2-B7/B9); `add_garage_door_facade` adds `GarageDoorSteelDE` steel sectional garage doors with seams, concrete jambs/lintel/threshold and optional apron on secondary faces (B2-B7, B9). `clip_polyline` margin 0.00 with trim ladder (0.10, 0.22, 0.42, 0.68) for seamless cross-block sidewalk/curb joining. Side-branch U-turn tracing was reverted because it violated Gate 6d curb curvature.


## Cycle 5 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 5**: 01 `2.068 MiB`, 02 `2.037`, 03 `2.079`, 04 `2.019`, 05 `2.076`, 06 `2.099`, 07 `2.058`, 08 `1.957`, 09 `2.133` (all <= 2.14 MiB; B8 trimmed <= 2.12); tris 21.8k–24.8k; 175 native trees; 611 modeled buildings; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **Side-street mouth corner returns**: `emit_corner_fillet_strip` + `CYCLE5_CORNER_FILLETS` emit faceted quarter-arc granite curb fillets (riser, bevelled top, paver wedge/apron, buried skirt, end caps) on `granite_de`/`concrete_block_de` strictly off asphalt at Korbacher mouths: B5 x~3788 NW fillet + S bridge; B6 x~3788 NE fillet, x~3788 S bridge, x~4035 Am Kranichholz SW/SE corners + N bridge; B7 x~4080 NW/NE corners, x~4142 Langenhofsweg NW/NE corners + S bridge. `emit_block_streets` N–S lane ownership by median x; `make_curb_y` dynamic downhill slope cap (`m = min(0.036, grade*1.02+0.0015)`) so steep-lane curbs hug FSB terrain.
- **Texture & budget trim**: `stone_wall_de`, `brick_sand_de`, `brick_red_de`, `roof_clay_de`, `roof_slate_de`, `concrete_conc` PBR sets at `max_dim=384`; per-block caps (`b8<=2.12`, others `<=2.14`); all 9 GLBs <= 2.133 MiB.
- **Fränkische Hofanlage (B9) depth**: denser protruding dark-oak Fachwerk (sill, jetty beam + corbels, plinth shadow line, bay lintels & sills, 45° foot braces at post bases, extra upper-floor braces) on main street & courtyard faces; curved 5-voussoir sandstone arch ring + plank seams + iron lantern on barn oak gate; stepped sandstone door head + multi-plank stable door + gable framing; two-tone cobble variation (`HofCobbleDE` warm + `HofCobbleSetterDE` basalt sett borders/checker/cross bands); well windlass drum + crank, hemp rope coil & slung rope, 8-gon timber well bucket with iron hoop + bail handle beside the well.
- **Forecourt micro-life (B1)**: `add_cart_corral` thickened corrugated fascia box + dark valance lip + 4 gutter downspouts + 3 transverse roof ribs + second nested cart row; `add_wheel_stop` yellow precast wheel stops across Möbel Boss, Action, Silo Süd, Parkhaus bays (18 blocks); +1 flush lite car at Möbel Boss south bay, Action east row1, Silo Süd (15 flush cars in B1; `wheel_sink=0`, `road_hits=0`).
- **NVV Am Kranichholz (B6)**: `add_nvv_cycle5_details` adds galvanized pedestrian handrail (5 posts, sloped top + mid rails) at boarding ramp head + east return rail, 12-gon yellow tactile warning dome disc with quadrant bars at ramp head, double-sided `NVV LINIEN` route-map side flag on anthracite post beside the lightbox, sloped paver cheeks + sandstone-edged timber planter bed with hedge softening the rear terrace step; postbox relocated to `(4001.9,-3612.3)` beside the shelter/lightbox/flag cluster.
- **Rear-yard depth (b2–b9)**: `scatter_rear_yard_depth` places compact `add_rear_shed` (2.1×1.56 m timber shed, slate gable roof, ridge cap, plank door), `add_picket_fence` (terrain-following timber picket/rail fence) and `add_garden_planter` (timber planter + soil + shrub tufts) in clear rear/side yards with anti-collision/anti-asphalt guards.
- **Cycle 6 candidates**: x~4205 In der Hofstatt and x~4146 S bridge curb bridges; diagonal lane curb elevation taper/tighter sigma; taller weathervane + hitching post/cart-wheel + sill flower boxes on Hofanlage; bevelled kerb-cut forecourt apron ramps + bay numbering; ground-level rear-yard hedge breaks & garden table/bench clusters.


## Cycle 6 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 6**: 01 `2.082 MiB`, 02 `2.043`, 03 `2.086`, 04 `2.026`, 05 `2.105`, 06 `2.115`, 07 `2.071`, 08 `1.980`, 09 `2.064` (all <= 2.115 MiB); tris 22.1k–25.1k; 175 native trees; 611 buildings; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **Complete mouth corner returns**: `CYCLE6_CORNER_FILLETS` adds x~4205 In der Hofstatt (SW/SE quarter arcs + N bridge, B8), x~4146 Langenhofsweg S bridge (B7), minor west mouths x~3640 & x~3754 (SW/SE corners + N bridges, B5) and x~3877 (N & S corners, B6), using `emit_corner_fillet_strip` (`granite_de` + `concrete_block_de` paver wedge, off-asphalt guarded). `make_curb_y` tested with dynamic `y_floor` slope cap but reverted due to Gate 6d curb_wavy on b4/b6; kept Cycle 5 slope cap (`m <= 0.036` from `y_base` grade).
- **Fränkische Hofanlage (B9) street accents**: weathervane height 2.38 m; stone hitching post at `wpt_local(-4.2, hv+0.85)`; 8-spoke leaning cart wheel with 8 rim felloe segments at `wpt_local(-2.3, hv+1.02)`; timber water trough at `wpt_local(3.8, hv+0.85)` with `SkyGlassDE` water surface; 4 upper-floor window-sill flower boxes (`PicketTimberDE` + `ShrubDarkGreenDE`) at `u = -4.4,-1.5,1.5,4.4`.
- **Forecourt apron finish (B1)**: `add_curb_cut_ramp(scene, x0, x1, z0, z1, drop, nx, along_z)` bevelled concrete ramp (apron top -> -drop street edge + low-edge riser skirt; MB west `3704.4..3712, -4214.6..-4212.2`; Action row2 `3855.2..3858.2, -4253.2..-4244.8`; Action row1 `3852.2..3855.2, -4239.4..-4233.2`). `add_bay_stop_line` paints white stall stop bars (4.6 mm lift) + PIL plate decals `01`/`02` (MB south, z=-4271.85) and `03`/`04` (Action east, x=3854.4).
- **Rear-yard ground life (b2–b9)**: `add_garden_set` timber table + 2 benches on concrete pad via `scatter_rear_yard_depth(..., n_sets=1)` (targets `(1,1,1,1)` per block). `add_rear_shed` gained pale bargeboards, white ridge cap and lintel band above the plank door for roof/fascia contrast.
- **Cycle 7 candidates**: per-strip grade relaxation or split strips for steep Langenhofsweg curbs (eliminate residual ~0.6–1.0 m float); shift cart wheel/hitching post slightly toward courtyard gap + barn gable flower box; fillet-to-curb 0.3 m overlap nosing; enlarge bay-number plates to ~1.0 m + faded yellow cart-bay hatch stripes; add 2–3 native shrubs/small trees behind b6/b7 if headroom allows.


## Cycle 7 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 7**: 01 `2.082 MiB`, 02 `2.044`, 03 `2.084`, 04 `2.019`, 05 `2.105`, 06 `2.117`, 07 `2.076`, 08 `1.980`, 09 `2.070` (all ≤ 2.117 MiB); tris 22.1k–25.1k; **177 native trees** (b7 19→21); 611 buildings; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **Steep-lane curb fix**: In `emit_sidewalk_continuous`, `g_band[i] = max(near_max, min(far_max, near_max + 0.28))` caps far-lateral embankment. `CURB_ODD_PAD` toggles odd-reflection Gaussian end padding in `make_curb_y`; set per-block in `build_all` to `(k != "b6")` because b6 fails Gate 6d with odd padding (max step 0.0647 m). Result: b7/b8 Langenhofsweg worst excess 1.1 m → **0.33 m**, 0 verts >0.55 m.
- **Corner fillet nosing**: `emit_corner_fillet_strip` now emits a 0.30 m top-surface overlap quad past each end cap (`granite_de`, +3 mm lift, guarded off asphalt) to hide vertical seams against adjacent straight curbs (x≈3788, 4205).
- **Hofanlage frontage props**: `hp = wpt_local(-4.2, -hv - 0.85)`, `cw = wpt_local(-2.3, -hv - 1.15)` (street-facing −v side beside front-wall gap); flower box on stable gable lintel (`dc ± 0.64`, y0+3.34..3.70).
- **Forecourt**: bay-number plates enlarged to 1.0 × 0.44 m; 12 `SignYellowDE` cart-bay hatch segments at `x = 3720 ± 1.35`, `z −4251.4..−4244.6`.
- **Trees**: b7 `scatter_trees(..., 21, ..., seed=4799)`; b6 stays 20 (`seed=4777`).
- **Cycle 8 candidates**: split b6 long strips if float needs tightening; 6-point fillet arcs; gravel apron + iron ring at hitching post; 1.2 m Action bay plates / stencil ticks; low shrubs along b6/b7 hedge gaps.


## Cycle 8 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 8**: 01 `2.082 MiB`, 02 `2.044`, 03 `2.084`, 04 `2.019`, 05 `2.130`, 06 `2.140` (cap), 07 `2.116`, 08 `1.995`, 09 `2.075`; 177 native trees; 611 buildings; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **b6 curb padding finding**: Audit welds `BordsteinGranitDE` tris at `weld_cell=0.15 m`; splitting strips (even with 0.6 m overlap) re-joins them, so odd-reflection padding on b6 long strips still yields `curb_wavy` (0.0481 / 0.0615 m). Kept `CURB_ODD_PAD = (k != "b6")` and `CURB_SPLIT_LEN = 0.0`; `_split_long_sub` helper remains for future use.
- **Fillet midpoint refinement**: `emit_mouth_corner_returns` inserts midpoint `(p+q)/2` when off asphalt and >0.12 m from `p`, doubling arc points (8–10 per return) before `emit_corner_fillet_strip`.
- **Hitching-post apron & ring**: 1.1 m `concrete_block_de` patch (`add_ground_patch`, lift 0.022) + 6-segment ring at 0.86 m height (`plinth_dark_de`, r=0.09) on the street (−v) face.
- **Bay-number plates**: 1.2 × 0.52 m in `add_bay_stop_line` (MB south 01/02, Action east 03/04).
- **Shrub clusters**: `add_shrub_cluster(scene, wx, wz, r, h, seed)` — 10-gon shrub dome, off-asphalt guarded; 3 in b6 (x≈3965.9–3968.4, z≈−3638.5..−3640.4), 7 in b7 near hedges 4801–4803. b6 `yard_cfg` `n_sets` 1→0 to hold 2.140 MiB.
- **Cycle 9 candidates**: brass horse ring / rein hooks; vary shrub size/color + add 2–3 in b7 rear yard; reduce fillet nosing lift (2 mm) to avoid z-fight; trim b6 hedge ~0.5 m to reclaim budget headroom.


## Cycle 9 Key Design Details (2026-12-19)
- **GLB sizes after Cycle 9**: 01 `2.082`, 02 `2.044`, 03 `2.084`, 04 `2.019`, 05 `2.130`, 06 `2.140` (cap), 07 `2.122`, 08 `1.995`, 09 `2.075` MiB; 177 native trees; 611 buildings; audit 100% PASS (`road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`).
- **Brass horse ring**: hitching-post ring now `GoldFinialDE`, tube `0.030 m`, 6 segments at 0.86 m height on street face.
- **Fillet nosing**: overlap nosing lift reduced `+0.003 → +0.002 m` in `emit_corner_fillet_strip`.
- **Shrub clusters**: `add_shrub_cluster` calls in b6 (3) and b7 (9, incl. +2 mid-yard at `4079.2,-3797.5` and `4081.6,-3798.8`) now use varied `r` (0.48/0.34/0.54) and `h` (0.52/0.76/0.64).


## Cycle 10 Key Details (2026-12-19)
- GLB sizes: 01 2.082, 02 2.044, 03 2.084, 04 2.019, 05 2.117, 06 2.124, 07 2.123, 08 1.995, 09 2.075 MiB (all <= 2.13 MiB); 177 native trees; audit 100% PASS.
- Added `ShrubOliveGreenDE` solid material; `add_shrub_cluster` alternates `ShrubOliveGreenDE`/`ShrubDarkGreenDE` by seed parity.
- `block_max_mib = 2.12 if k == 'b8' else 2.13`; b5 hedge 3745..3753.5, b6 hedge 3970.8..3974.2, b6 bins 2->1.


## Cycle 11 Key Details (2026-12-20)
- GLB sizes: 01 2.082, 02 2.044, 03 2.084, 04 2.019, 05 2.117, 06 2.124, 07 2.123, 08 2.017, 09 2.085 MiB (all <=2.13); 177 native trees; audit 100% PASS.
- `add_grunnelbach_stream` (StreamWaterDE, concrete_block_de bank lips, ReedGreenDE reed clumps) + 4-bay GalvSteelDE railing in b8 at x≈4219–4244, z≈-3458..-3494; `add_hofanlage_gable_bed` at (4366.8,-3522.2), yaw -17°.


## Cycle 12 Key Details (2026-12-20)
- GLB sizes: 01 2.082, 02 2.044, 03 2.084, 04 2.019, 05 2.117, 06 2.124, 07 2.123, 08 2.023, 09 2.087 MiB (all <=2.13); 177 native trees; audit 100% PASS.
- Footbridge: 5 DarkTimberDE planks at (4230.45,-3473.65) across stream; railing extended to 6 bays via (4226.4,-3482.6),(4223.0,-3488.4); timber bench at (4368.6,-3519.4).


## Cycle 13 Key Details (2026-12-20)
- Added DarkTimberDE handrail posts + sloped top rails on both edges of Grunnelbach footbridge at (4230.45,-3473.65). GLBs 2.019-2.124 MiB; audit PASS.


## Cycle 14 Key Details (2026-12-20)
- GLB sizes: 01 2.083, 02 2.045, 03 2.086, 04 2.020, 05 2.118, 06 2.126, 07 2.124, 08 2.067, 09 2.088 MiB (all <=2.13); 177 native trees; audit 100% PASS.
- Grunnelbach b8 corridor: east-bank concrete_block_de path (0.94 m wide, +0.022 lift) + GalvSteelDE kerb edging + ReedGreenDE tufts along 6 railing bays; west-bank wire fence (7 posts, 3 wires each); 3 U-hoop barriers + reflective plates at path entrance; +2 shrub clusters at (4224.2,-3481.4),(4220.6,-3487.2).


## Cycle 15 Sign-off
- Final audit `qa/audit_cycle_15.json`: 100% PASS, errors=0, warnings=0; 9 GLBs 2.020-2.126 MiB; 177 native trees; 611 buildings; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; mask_overlaps=0; Baunatal untouched; THA 6/6; 0 baked trees. Renders identical to Cycle 14. Status=completed.

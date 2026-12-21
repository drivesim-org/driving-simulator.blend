# KS-030 — Wehlheiden Nord / Kirchweg (Cycle 4 Architecture Notes)

## Sector Identity & Context
- **BBox World**: `[3500, 4250, -6950, -6400]` (750m E-W x 550m N-S), anchor `[3875, -6675]`.
- Terrain elevation 164.4 .. 189.6 m (steep east-west hillside: 186 m west -> 166 m east).
- **LoD2/OSM source**: 442 raw buildings -> 384 unique footprint signatures -> **371 kept footprints**
  (13 nested/duplicate annexes dropped), decomposed by hybrid OBB/slab-grid into **476 rectangular wings**.
- All 371 footprints are rebuilt across **6 weight-balanced, strictly disjoint x-strips** (each <= 2.20 MiB):
  1. `ks030_s0_west_rotes_kreuz.glb` — x=[3500.50, 3669.40] — 65 bldgs (80 wings); Rotes Kreuz stop, west residential blocks.
  2. `ks030_s1_herzzentrum_allee.glb` — x=[3669.40, 3829.64] — 80 bldgs (91 wings); Pflegedienst-PSH, Ambulantes Herzzentrum, Allee west.
  3. `ks030_s2_berlepsch_allee.glb` — x=[3829.64, 3954.13] — 77 bldgs (82 wings); Berlepschstrasse stop, Allee Gruenderzeit blocks.
  4. `ks030_s3_hupfeldschule.glb` — x=[3954.13, 4079.85] — 57 bldgs (79 wings); Hupfeldschule + Hort, Hansteinstrasse.
  5. `ks030_s4_astrid_kindergarten.glb` — x=[4079.85, 4167.28] — 46 bldgs (68 wings); Astrid-Lindgren-Schule, Kindergarten, Haus Salem, Allee east.
  6. `ks030_s5_mutterhaus_kolbe.glb` — x=[4167.28, 4249.50] — 46 bldgs (76 wings); Mutterhauskirche + campanile, Haus Bethesda, Albert-Kolbe-Heim, Ev. Gemeindezentrum.

## Cycle 2–3 Upgrades (retained)
- Full 371-building coverage, multi-wing slab decomposition for schools/hospital/church-campus complexes.
- Tiered facades: rich primary windows (frame/glass/mullion/3D sill/lintel) on tier-4, pilasters, eave cornice,
  stringcourses, shopfronts with glazing/mullions/PIL fascia/blade signs; rear/courtyard fenestration on tier>=2;
  stucco quoins + window surrounds/keystones on tier-4 Gruenderzeit blocks; stone-slab balconies with iron rails.
- Custom slate/zinc mansard roof with roof windows on Albert-Kolbe-Heim; slope-exact dormers (cheeks clipped to
  main roof plane), ridge finials, chimney pots, skylights, HVAC boxes.
- **Mutterhauskirche (Haeseler 1962)**: cruciform steep slate tent roof pulled to ground at four corners, four
  triangular Glasbetonwaben gables (512px honeycomb texture with varied per-gable UVs), concrete grid frames,
  concrete hillside base/fins, portal, bronze cross; freestanding campanile; Gedenkstele.
- **Tram corridor**: 4/4 FSB platform polygons emitted continuously on a single C=0 fitted plane (smooth linear grade,
  curb-class decks `PlatformCurbConcreteSlabDE` + `PlatformCurbGraniteJointDE` borders + `CurbWarnYellowJointDE` tactile
  strip + buried `BordsteinGranitDE` skirts), 54 tapered catenary masts, contact/messenger wires with sag, transverse
  span wires with sag + porcelain insulators, embedded `RM_TramRailSteel` rails.
- Lightweight bespoke furniture (benches, bollards, post boxes, NVV pylons, traffic signals), organic mask-card hedges.

## Cycle 4 Upgrades
- **Texture tier 78q/512px on all six strips (geometry diet).**
  - `_lite_face_box` replaces mapkit's 6-quad box for eave fascias (outward face + soffit) and slim downspout boxes
    (3 faces); installs into `mapkit.architecture._emit_face_box`.
  - `register_custom_materials` clears normal maps for low-frequency materials (`concrete_conc, plinth_dark_de,
    plaster_*, roof_metal_de, block_warm_de, roof_clay_de`) and rough maps for concrete/plinth/plaster/roof-metal while
    keeping normal maps on `roof_slate_de`, `brick_red_de`, `granite_de`, `BordsteinGranitDE` (PBR relief stays on
    high-frequency surfaces).
  - Window density trim: primary `nf_cap` = 1/2/3/5 (was 1/2/4/6), tier-1 main bays 1, stringcourses only on tier 4;
    secondary faces 1 bay for tier<=3, at most 3 rows. Chimney body is a 3-face bar (12 verts), single 5-seg pot.
    Buried curb/platform end caps omitted; rails subdivided at 7.5 m; contact wire is a single horizontal ribbon at
    13 m subdivision; bench ~84 verts, hexagonal planter ~52 verts (shared rings + 3 foliage cards), LED streetlamp
    `lamp_lite` ~74 verts (resampled 22.5 m with road-facing arm). Vertex governor thresholds raised to 45500/39000/33000.
  - Result: geom 1.02–1.40 MiB (was 1.50–1.70), tex 0.64–0.72 MiB, total 1.80–2.18 MiB; each GLB 21–26 images at 512 px.
- **Road markings.** `emit_solid()` emits solid lines as <=7.5 m quads directly (no dash gate). Allee logic samples live
  GM_ASPHALT bands across the rail normal, detects the two carriageways, and emits centre dashes (`RM_LaneLineWhiteDE`)
  plus solid edge lines on both kerb and reservation sides. Counts: s0 `{lane:24, edge:30, park:114, zebra:6, stop:8}`;
  s1 `{49,28,56,0,0}`; s2 `{44,81,78,3,2}`; s3 `{44,82,69,2,2}`; s4 `{30,54,64,5,7}`; s5 `{28,51,36,0,0}` (326 edge lines).
- **Platforms.** Panels narrower than 1.38 m are skipped (1 end panel on each Rotes Kreuz polygon); plat2 28 panels
  1.78–2.20 m, plat3 29 panels 1.98–2.55 m; Berlepsch 17/30 panels 2.57–2.67 / 2.27–2.32 m. Expansion joints only
  between emitted panels; tactile strip continuous on every panel.
- **Balconies & facade detail.** Balcony stacks are placed on the facade whose normal best points toward the Allee
  (`_allee_z`), for all near-Allee tier>=3 non-institutional blocks regardless of roof type (verts<43000). Quoins are
  suppressed on Allee-facing blocks and reduced to 1-in-4 elsewhere. Shopfront fallback names also created for up to 5
  eligible side-street blocks per strip (Hansteinstrasse, Hupfeldstrasse, Oetkerstrasse, Herkulesstrasse, Virchowstrasse,
  Heubnerstrasse, Bergmannstrasse); `emit_shopfront` min length lowered to 5.0 m and falls back to the main edge if
  the OSM-facing edge is too short.
- **Church forecourt.** Per-cell terrain-hugging granite slabs (`emit_cell_terrace`): 8/12 south-apron cells (4x3 grid
  u=-10.6..8.6, v=10.2..16.2) + 18/18 west-walk cells (u=-13.9..-10.6, v=-9..9), each slab at max corner ground + 0.055 m
  with its own buried perimeter skirt (no floating, no terrain poke-through). Three raised portal landing slabs at
  ground + 0.19 m. West retaining edge uses `ForecourtGraniteDE` (keeps curb-wavy at zero on stepped terrain). Notice
  board, bench, bollards and planter urns re-anchored to local terrain height.
- **Campanile.** Added 4 corner pilaster ribs on the shaft, a wider mid stringcourse, pyramid cap block above the
  belfry roof slab, 4 copper hip ribs on the tent spire and a patina collar band at the spire base.
- **North-block furniture.** 18 green litter bins (`BinGreenDE`), 12 extra side-street benches, 12 galvanised bike racks
  near stops/retail/schools, OSM traffic-signal cap 8 -> 14, tree-grate cap 22 -> 28 (vert gate 45000).
  `add_bench_lite` samples terrain under the footprint and buries legs ~0.5 m below lowest ground (fixes levitation on
  sloped verges); church forecourt bench legs extended equally.

## Hard-Gate Results (Cycle 4)
- Audit **100% PASS** (`qa/audit_cycle_04.json`, errors=[], warnings=[]): 6 GLBs (1.8007 .. 2.1815 MiB, all <= 2.20 MiB),
  210 registered entries (6 GLBs + 204 native trees), global landmarks PASS (39,222 entries, 20,429 masks,
  mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, cyrillic=False).
- Every GLB: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, SOF2=0, WebP=0, Draco=0, baked_tree=0, bad_emissive=0.
- Geometry/texture split (all 78q/512px): s0 1.33/0.69 MiB (2.0906); s1 1.39/0.64 (2.0908); s2 1.40/0.71 (2.1815);
  s3 1.30/0.71 (2.0946); s4 1.10/0.65 (1.8127); s5 1.02/0.72 (1.8007). Verts 30,580–41,950.
- Build summary: `build/cycle4_build_summary.json`. Renders: `renders/cycle_04/` (5 diag + 10 SV + 10 comparison sheets);
  closeups in `/home/user/.gemini/antigravity/brain/d847de5a-ba14-4b95-a7d8-ff68b1700294/c4_closeups/`.

## Cycle 5 Changes (2026-12-20)
- **Foliage**: `make_leaf_mask_summer_tex` writes 256 px RGBA `ks030_leaf_mask_summer.png` (deep olive summer green,
  opaque mean RGB 54,70,32); `register_custom_materials` sets `mb._proc_files["BotanicalLeafMaskDE"]` to it and
  `_install_leaf_override` wraps `mb.get` to emit CLIP/MASK `_make_leaf_mat_c5` (multiply 0.64,0.74,0.62 on Dark).
  `FoliageDenseDE` -> (0.055,0.092,0.045). Output GLB embeds 1 PNG (14 KiB) with alphaMode=MASK.
- **Church forecourt**: apron `vb=[10.2,13.2,16.2,19.2]` -> 12/12 cells; west walk `w_vs=[-9..16.2]` -> 24/24 cells;
  build log prints skipped list (empty). Per-cell max-ground+0.055 slabs with buried granite skirts.
- **Campanile**: `apex_y=tg+24.0`; two-stage spire (skirt to belfry_top+2.15 half-width 0.84, then tall pyramid to apex);
  mid patina collar; 8 hip/center ribs; orb finial; cap block 0.58 m; collision height 24.8 m.
- **Side-street retail**: `SIDE_SHOP_POOL` 7 names; up to 10 fallback shops per strip sorted by distance to street
  centerline; building stores `_side_shop_t` street point so shopfront picks the street-facing wing edge.
  Counts: s0 10/10, s1 10/10, s2 10/10, s3 10/10, s4 10/10, s5 0 eligible.
- **Parked cars**: `add_parked_car_c5` (lofted body 6-seg cross-section, glass greenhouse, B pillars, 6-seg tires +
  alloy rim disc, headlights/taillights/grille/mirrors, ~260 verts; registers `CarTireDE`, `CarRimDE`,
  `CarGlassDarkDE`, `CarPaint_*`). `add_parked_cars_strip` validates footprint + collision-box samples against FSB
  asphalt (`has_asphalt`, `has_asphalt_pad(0.03)`), paved material band, wheel slope <= 0.045 m, trees/lamps/verts,
  seats wheel bottoms at min wheel ground - 0.012 m, registers interior-safe collision box (L-0.70, W-0.34) and car
  prop anchor. 22 cars total (3/3/3/4/5/4). Vehicles use `yaw=-yaw_p` (Blender Z-up convention) and local coords via
  `P(u,v,y)=(wx+u*cu-v*su, y0+y, wz+u*su+v*cu)`.
- **Budget**: `add_shelter_lite` (~180 verts, drops `block_warm_de` 42.9 KiB), dropped rough maps on `brick_red_de`,
  `roof_clay_de`, `granite_de`; `emit_trim_band` single front quad; balcony balusters 4; span-wire horizontal ribbon
  removed; chimney pots only tier>=3. Sizes 1.76–2.05 MiB, 78q/512px all strips.
- **Hard gates**: PASS. road_hits/levitation/wheel_sink/curb_wavy = 0; 210 entries; 6/6 THA; 40,393 global entries.

## Cycle 6 Changes (2026-12-20)
- **s5 retail streets**: `side_streets` extended with Pfleifferstrasse x-segments 4227/4219/4212, Goethestrasse z=-6931, Franz-Treller-Strasse z=-6422, Herkulesstrasse hi 4135->4255; `best_sd < 19.0`. s5: shops=11 (8 fallback + 3 OSM). Build log now prints `underplanting shrubs=N` and `shops=`/`side_shops=`.
- **Car C6**: chamfer collar caps on both ends (ux_b = ux - sgn*0.13, ring scaled 0.84-0.86, zb/zm/zt inset), 4-seg `plinth_dark_de` wheel-arch trims (8..172 deg), rim fan + 5-seg dark hub cap + GalvSteel center, 2-quad mirrors, grille/valance/diffuser/license plate (`ReflectBandDE`). Collision box unchanged (L-0.70, W-0.34).
- **Underplanting**: after placed_trees loop in `add_props_and_trees`, up to 16 trees with clear ground get 6-seg mound (r 0.36, h 0.42, buried 0.10) + 5-seg cap (r 0.23, h 0.26) + 3 crossed `BotanicalLeafDarkDE` cards.
- **SW landing**: `sw_ground()` returns per-cell max corner + 0.055; bench_at(-12.15, 14.85, a+90 deg), 2 urns at (-13.45, 13.85/16.35), bollards (-11.4, 13.3), (-11.4, 16.1), (-12.9, 16.15).
- **Campanile**: deep louver backing at t_hw-0.34 with jamb returns, 10 staggered slats, concrete sill/lintel quad bands, 2-step mid collar (m_hw+0.16 then +0.07), 4 copper gablets (tri + 2 tri side returns).
- **Hard gates (C6)**: 100% PASS. Sizes: s0 2.0131, s1 2.0527, s2 2.1009, s3 2.0422, s4 1.8515, s5 1.8825 MiB (all 78q/512px). 210 entries; 41,274 global entries; masks 20,453; overlaps 0; THA 6/6.
- Renders: `renders/cycle_06/` (5 diag + 10 SV + 10 sheets); closeups in `.../c6_closeups` and corrected QA cams in `.../c6_closeups2`.

## Cycle 7 Changes (2026-12-20)
- **Underplanting**: mound radius 0.30-0.44, height 0.38-0.58, +-0.08 m offset between two tiers; 3 crossed cards + 1 tilted horizontal skirt card (`BotanicalLeafDarkDE` 0.62x0.50) per tree. 16 trees/strip (96 total).
- **s5 retail**: `min_tier=2, min_h=8.5, min_area=80` on strip 5 only; side_shops 9/9 -> shops 12 (9 fallback + 3 OSM).
- **Cars**: 2 `GalvSteelDE` grille slats (zf-0.015, zf+0.055, half-width 0.25, 0.022 tall, proud +0.004) + 2 `plinth_dark_de` rocker skirt quads (v = +-(W*0.5*0.86+0.012), y 0.22..0.34, u from r0+0.30 to rN-0.30).
- **Hard gates (C7)**: 100% PASS. Sizes s0 2.0179, s1 2.0565, s2 2.1046, s3 2.0465, s4 1.8563, s5 1.8884 MiB; all 78q/512px; 0 road_hits/lev/wheel/curb_wavy; 41,281 global entries; THA 6/6.
- Renders: `renders/cycle_07/` (5 diag + 10 SV + 10 sheets).

## Cycle 8 Changes (2026-12-20)
- **Headroom**: secondary facades emit eave trim band only for tier>=4; tier-4 primary `n_str = 1` (was 2). Verts down 300-600 per strip; s2 2.1046 -> 2.0796 MiB.
- **s5 shops**: `min_area = 60.0`, `sd_lim = 22.5` on strip 5 (`side_streets` unchanged). Build log s5 `side_shops=10/10 shops=13`.
- **Car interior**: dashboard quads (`plinth_dark_de`, u rt-0.72..rt-0.10, v +-gw_b*0.86, y gy_b+0.10, lip +0.16) + 2 headrests (`DarkDoorDE`, u up-0.47..up-0.24, v +-gw_b*0.34..0.62, y gy_b..+0.27). `up = 0.5*(rb+rt)` moved before the block.
- **Church**: `bench_at(5.45, 13.15, deg(a)+270)` on east apron; SW landing granite parapet for `va_ >= 13.0`: top coping (w_us[0]-0.18..w_us[0]+0.02), inner/outer faces and end returns, top = cell max ground + 0.055 + 0.46, material ForecourtGraniteDE (curb_wavy=0).
- **Hard gates (C8)**: 100% PASS. Sizes s0 2.0083, s1 2.0411, s2 2.0796, s3 2.0354, s4 1.8473, s5 1.8854 MiB; all 78q/512px; 41,370 global entries; THA 6/6; masks 20,453.
- Renders: `renders/cycle_08/` (5 diag + 10 SV + 10 sheets).

## Cycle 9 Changes (2026-12-20)
- **Parapet**: SW landing parapet loop condition `va_ < -8.5` -> covers all 12 west-walk cells (v -9..16.2); top = cell max ground + 0.055 + 0.46.
- **s5 shops**: `min_area=45`, `sd_lim=25.5`, `house_n` cap 12 for strip 5 -> `side_shops=12/12`, shops=15 (s5). Sector fallback shops 62.
- **Cars**: override `mb._solid_specs[paint]` to (rgb, 0.18, 0.52, 0.55); register `CarChromeTrimDE` (0.82,0.84,0.86; rough 0.14, metal 0.92); beltline quad at v = +-(gw_b+0.018), y gy_b-0.045..gy_b+0.005 from rb to rt on both sides.
- **Catenary**: per span at both mast ends: two stacked 5-seg PorcelainInsulatorDE bells (6.40-6.66, 6.66-6.90), GalvSteel turnbuckle bar 0.46 m at 6.78, clevis cylinder r=0.075 at 6.70-6.88; mid-span dropper insulator (ymid-0.26..-0.06) + steel weight stack (ymid-0.70..-0.42).
- **Hard gates (C9)**: 100% PASS. Sizes s0 2.0545, s1 2.0652, s2 2.0979, s3 2.0543, s4 1.8607, s5 1.9091 MiB; all 78q/512px; 41,418 global entries; THA 6/6; masks 20,453.
- Renders: `renders/cycle_09/` (5 diag + 10 SV + 10 sheets).


## Cycle 10 Changes (2026-12-20)
- **Headroom / geometry trim**: courtyard back-face windows only tier>=3; roof skylights tier-4 only; single chimney pot on tier>=3 first chimney; shopfront mullion cap 5->4; second underplanting cap cylinder dropped. s2 2.0979 -> 2.0809 MiB; all six strips 1.8503-2.0809 MiB.
- **West-walk handrail**: after west-walk kerb loop, for cells `vb_ <= 13.21` galvanized handrail (`GalvSteelDE`): `rail_x_off = w_us[0] + 0.02 - 0.08`, `hr_y_off = 0.055 + 0.46 + 0.92`, top rail `add_bar_lite`, mid-rail ribbon quad, low-v end post.
- **Car C10**: inside rim fan, 5-point dark wheel-arch liner crescent (`CarTireDE`, `arch2_in = wr+0.004`, `arch2_out = wr+0.040`, angles 10..170 deg); rear-window wiper arm quad (`plinth_dark_de`); twin-sided roof shark-fin antenna stub quads to `gy_t+0.11`.
- **Catenary feeder**: in `add_tram_stop_furniture`, consecutive mast pairs get a high-level feeder wire at `gy+7.78` with `-0.14` mid-span sag (2 vertical ribbon quads/pair) and a `SteelMastDarkDE` cross-arm `add_bar_lite(..., gy2 + 8.35, mz2, 0.0, 0.95, 0.07, 0.07, ...)` on the first pair.
- **Hard gates (C10)**: 100% PASS. Sizes s0 2.0303, s1 2.0338, s2 2.0809, s3 2.0478, s4 1.8503, s5 1.9006 MiB; all 78q/512px; 210 entries; 41,544 global entries; masks 20,453; overlaps 0; THA 6/6; baked trees 0.
- Renders: `renders/cycle_10/` (5 diag + 10 SV + 10 sheets); reviewed 3 key renders via `c10_review/`.


## Cycle 11 Changes (2026-12-20)
- **West-walk handrail**: removed `vb_ > 13.21` skip in west-walk rail loop (full v -9..16.2) + two newel posts (`add_bar_lite` 1.04 m + `ForecourtGraniteDE` cap) at `w_vs[0]` and `w_vs[-1]`.
- **Kirchweg totem**: at (4185.0,-6875.6), 2 steel posts + 2 brass finials, dark frame box, twin sign panels `MUTTERHAUSKIRCHE`/`KIRCHWEG` (new cached sign keys), copper base band, granite footing; corner bench (4182.0,-6873.4), bin (4186.8,-6873.9), 2 bike racks (4181.4,-6875.8 / 4180.9,-6875.0) on strip 5.
- **Diakonissenhaus entrance**: `emit_kirchweg_entrance(scene, bh, fr, sign_key)` invoked in `build_wing` when `w_i==3 and named_text=='DIAKONISSENHAUS' and 20<=L_main<=34 and fr_main['nz']>0.85`; granite landing pad, glazed portal + side lights, steel canopy (3.45 m half-width, 2.35 m projection, 3.10 m soffit) on 2 front posts + diagonal tie rods + 3 soffit downlights + `DIAKONISSENHAUS` fascia.
- **Catenary**: per span twin feeders (gy+7.78 + gy+7.36 lateral 0.42 m, sag 0.10 m); per-mast (deduped) top cross-arm at gy+8.35, side cross-arm at gy+7.52, porcelain pin insulator gy+8.00-8.24.
- **Cars**: corrected convex bumper collars (`ux_b = ux + sgn*0.075`, ring scale 0.84/0.88/0.84, outward normals), lamps/grille/slats/license on `uf/ur = secs[-1][0]+0.079` / `secs[0][0]-0.079`, 6-quad boxed mirrors (`ReflectBandDE` glass) + stalk, chrome fuel-filler cap.
- **Hard gates (C11)**: 100% PASS. Sizes s0 2.0668, s1 2.0545, s2 2.1012, s3 2.0635, s4 1.8688, s5 1.9488 MiB; all 78q/512px; 210 entries; 41,841 global entries; masks 20,577; overlaps 0; THA 6/6; baked trees 0.
- Renders: `renders/cycle_11/` (5 diag + 10 SV + 10 sheets); closeups in `.../c11_closeups/`.


## Cycle 12 Changes (2026-12-20)
- **s2 headroom**: `nf_sec = 2 if is_back else min(nf, 3)`; tier-3 pilasters `if tier >= 4 or idx % 2 == 0`; first-bay lintel `if tier == 3 and b == 0 and idx % 2 == 1`. s2 2.1012 -> 2.0760 MiB; all strips 1.8505-2.0760 MiB.
- **Handrail**: in west-walk rail loop (full v -9..16.2), added step post at high-v cell edge whenever `abs(y_hr - y_hr_b) > 0.10` (drops onto next lower coping) and mid post at cell centre when cell length >= 3.0 m (`add_bar_lite` 0.040).
- **Cars**: chrome exhaust tip quad (`CarChromeTrimDE`, u=ur-0.006, v 0.26..0.44, y 0.33..0.41) + dark bore; third brake-light strip (`RedSteelDE`) at 0.93 up rear glass slope.
- **Totem**: for both sides `us_ = +-1`, brass corner stiles (`BrassAccentDE`), recessed copper band (`CopperSpireDE`) and light stone base (`StoneCorniceLightDE`) wrapping the totem edge (u=+-0.812..0.816, depth +-0.062..0.068).
- **Hard gates (C12)**: 100% PASS. 210 entries; 41,865 global entries; masks 20,620; overlaps 0; THA 6/6; baked trees 0.
- Renders: `renders/cycle_12/` (5 diag + 10 SV + 10 sheets); closeups `.../c12_closeups/`.


## Cycle 13 Changes (2026-12-20)
- **Handrail**: fixed `add_bar_lite` call order for top rail (`dx=abs(vb-va)`, `dz=0.055`, `dy=0.055`); step post spans from lower cell parapet top to higher rail top; newels per adjacent cell; added SW landing corner return rail (`ret_len=0.95` along `+ex` at v=16.2) with end post and granite cap.
- **Kirchweg gate piers**: at `u=+-1.8, v=19.05` on south apron edge: `add_oriented_box` plinth/shaft/stringcourse/cap, recessed `StoneCorniceLightDE` panels, 4-tri pyramidal cap, `BrassAccentDE` orb+cross finial, `MUTTERHAUSKIRCHE` plaques (cached sign key) on S/N faces.
- **Allee info stele (s5)**: at `(4204.0,-6717.2)`: `ForecourtGraniteDE` footing, `DarkMetalFrameDE` frame, `WILHELMSHOEHER ALLEE` + `LINIEN 1 3 4 7  |  KVG` signs, `NoticeBoardDE` map plate, `GalvSteelDE` divider, `LampLightDE` top strip, `BrassAccentDE` cap.
- **Cars**: dark rear plate recess frame (4 strips), `CarChromeTrimDE` trunk badge above plate, front chrome emblem.
- **Hard gates (C13)**: 100% PASS. Sizes s0 2.0560, s1 2.0340, s2 2.0787, s3 2.0457, s4 1.8544, s5 1.9701 MiB; all 78q/512px; 210 entries; 41,989 global entries; masks 20,620; overlaps 0; THA 6/6; baked trees 0.
- Renders: `renders/cycle_13/` (5 diag + 10 SV + 10 sheets); closeups `.../c13_closeups/`.

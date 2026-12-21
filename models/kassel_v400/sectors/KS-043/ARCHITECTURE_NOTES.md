# KS-043 — Bettenhausen / Leipziger Straße — Architecture Notes

## Sector Overview
- **World bbox**: `x ∈ [7950, 9200]`, `z ∈ [-6400, -5450]` (1250 m E–W × 950 m N–S), 12 DEM tiles (`415..418 × 387..389`).
- **Terrain**: anchor `(8600, -5925)` at `y = 140.24 m`; relief `137.27 m – 146.68 m` (gentle fall toward the east/south-east foreland and Wahlebach corridor).
- **Key features**: Leipziger Straße Tram 4 corridor (Leipziger Platz → Sandershäuser Straße → KVG Betriebshof), Bettenhausen Center / Kirchgasse, Marienkirche & St. Kunigundis, Alte Salzmannfabrik, Altes Kesselhaus, Zollamt Kassel, Eastbank commercial/industrial belt (Porsche Zentrum, Lidl, Babylon Musikbunker, Deutsche Post, 4-tank farm).

## DOP20 Aerial & Street Reference Analysis
- **Aerial (`refs/aerial_dop20.jpg`)**: Dense historic + post-war mixed fabric across NW and SW (Leipziger Straße, Lilienthalstraße, Söhrestraße, Sandershäuser Straße, KVG tram depot along southern edge). Central historic core around Marienkirche (Erfurter Straße) and St. Kunigundis with large industrial footprints (Alte Salzmannfabrik, Altes Kesselhaus, Pehaka). NE is the Leipziger Straße / Leipziger Platz commercial corridor (Babylon Musikbunker, Porsche, Lidl, Deutsche Post, Burger King, Mauer's Baikschopp) plus 4 large circular storage tanks along the railway spur. SE is Eastbank residential/school (Losseschule) + light industrial.
- **Street refs (`commons_01..10`)**: 3–4 storey plaster/brick Leipziger Straße residential and mixed-use buildings (cream/white gables, red-brick corner blocks, dense fenestration, ground-floor shops, tram overhead wires, street trees).
- **OSM / LoD2**: 716 GT building records; 574 built in Cycle 2 (all 20 real-polygon entries + all kept 4-edge blocks, 0 drops).

## Material & Architectural Palette
- **Residential walls**: diversified `plaster_cream_de`, `plaster_warm_de`, `plaster_grey_de`, `brick_red_de`, `brick_sand_de` (deterministic hash by index + pid + x); roofs `roof_clay_de` / `roof_slate_de`; ~60% pitched gable/hip (clay/slate) with 1–2 brick chimneys and gable dormers on ~25%; `WhiteFrameDE` frames + `THA7WindowAtlasDE` glazing (rough 0.34); projecting concrete balconies (`concrete_conc` slabs + `GalvSteelDE` rails).
- **Commercial / industrial**: `concrete_conc`, `plaster_grey_de`, `brick_red_de`, `plaster_cream_de`; flat `roof_metal_de` / `roof_slate_de`; dark metal frames; PIL-signed shopfronts; roof HVAC + vents/hatches; Babylon antenna mast, Lidl skylight strip, Zollamt colonnade, Marienkirche/Kunigundis slate-spired towers, Hosseinia minaret.
- **Custom solids**: `RM_WireStripeDE` (zebra bars +0.018 m above asphalt), `CatenaryWireDE` (contact wires + cross-span portals), `KS_TactileYellowDE` (platform tactile strips).
- **Ground & landscape**: 24 smooth `add_sidewalk` ribbons (granite curb + cobble gutter + `concrete_block_de` pavers, 3 per block), 12 grounded alpha-MASK privet hedges, 8 glass recycling banks (14 bins), 34 catenary masts, 12 cross-span portals, 208 native mixed-species `tree_*_lod1.glb` entries (linden 69, oak 70, birch 35, conifer 34), German street furniture (NVV shelters ×6, pylons ×5, StVO `H` platform signs, StVO lamps, hex planters, parking bays).

## Sub-block Partition (8 disjoint GLBs, each <= 2.20 MiB)
Strictly partitioned in world `(cx, cz)` (both masks and building assignment; cuts at x = 7950/8520/9030/9200 & 7950/8450/8680/8845/9035/9200 on north/south rows, z-cut −5975):
1. `ks043_nw_zollamt` — `[7950,8520] × [-5975,-5450]` (Zollamt, Sozial-Center, Gewerbe, xgKZ) — 1.84 MiB
2. `ks043_ne_tanks` — `[8520,9030] × [-5975,-5450]` (tanks, mall, Porsche, Lidl, 2 retail halls) — 1.93 MiB
3. `ks043_ne_babylon` — `[9030,9200] × [-5975,-5450]` (Babylon Musikbunker, zlOQ, Eastbank north) — 1.65 MiB
4. `ks043_sw_bahnhof` — `[7950,8450] × [-6400,-5975]` (KVG yard, stop+go, Mr. Wash, Bf) — 1.83 MiB
5. `ks043_ctr_kunigundis` — `[8450,8680] × [-6400,-5975]` (St. Kunigundis, Salzmannfabrik, Kesselhaus) — 2.18 MiB
6. `ks043_ctr_marien` — `[8680,8845] × [-6400,-5975]` (Marienkirche quarter) — 1.75 MiB
7. `ks043_se_hosseinia` — `[8845,9035] × [-6400,-5975]` (Pehaka, Hosseinia, Hafen) — 1.79 MiB
8. `ks043_se_eastbank` — `[9035,9200] × [-6400,-5975]` (Eastbank housing, Losseschule) — 1.65 MiB

## Cycle 2 Implementation Decisions
- **Economy fenestration on all 4 faces**: `_emit_econ_windows` writes frame quad (+0.025, `WhiteFrameDE`/`DarkMetalFrameDE`, uv 2.0) + THA7 glass quad (+0.042, uv 1.6) = 8 verts/window (plus 4-vert sill on hero primary faces). Every face with L ≥ 3.4 m receives a door (`_emit_door`: frame + leaf on the 0.26 m plinth face, door bottom tied to local `fsb.hgt_at`, optional canopy verified clear) and windows above. Poly buildings use up to 6 longest facets with aspect-scaled bays. Result: ~28.4k windows, no blank facades.
- **Balconies**: `_emit_balcony` (slab top/bottom/front + rail quad + rail cap + 2 balusters = 12 quads/level) stacked on floors 1–2 of primary faces for ~1/3 of residential blocks in 65–950 m² range, gated by `_balcony_clear` against asphalt and neighbour building AABBs.
- **Polygon recovery**: `_trim_poly` clips raw LoD2 polygon to block domain (pad 0.8 m), rejects only edge-band asphalt contact (`_edge_bad`, pad 0.38–0.40 m; interior asphalt ignored because GT footprints legitimately overlap mapped carriageways at grade), tries deterministic translations if needed, then shrinks vertices toward centroid (3.5%/iter) as last resort. All 19 PLY ids (+ duplicate xgKz) succeed; Mr. Wash → 2786 m² (70%), way/94728041 → 9095 m² (93%), xgKZ/kZ/zlOQ/253570037 shifted to 100% area. Regular OBBs whose centroid falls inside a recovered polygon are dropped (zlOR duplicate inside zlOQ).
- **Poly collision boxes**: `add_building(collider=False)` + manual `register_collision_box`: min-area OBB shrunk in 4% steps until the 3×3 verify grid is asphalt-free (chosen ≥ 0.18 scale); if none (huge L-shape `way/94728041`), grid-decompose the polygon into 8 m interior-clear axis-aligned collision cells merged into row runs (27 boxes, 0 hits).
- **Relaxed OBB clear**: window frames protrude 0.042 m, doors to 0.284 m so `_shrink_or_scaled` gates on pad 0.22–0.30 m + outward band 0.30–0.45 m + OBB grid; fallback scales down to 0.14 with area ≥ 10 m². 0 drops / 0 failures.
- **Tram corridor**: all 9 wire polylines (`SITE_DATA["wires"]`) assigned by midpoint domain; contact ribbon ±0.035 m at rail y + 5.85 m in `CatenaryWireDE`; 34 masts with collar/cantilever/steady arm; cross-span portal `CatenaryWireDE` beams (r 0.032) between any mast pair 12–46 m apart, drawn once by lower global index; fitted tram platforms search yaw ±30°, lengths 13→4.5 m, widths 1.75→1.45 m, shifts ±6.3 m/along ±10 m for a 5×3 ground grid + 4 corners all asphalt-free and ≥ 0.35 m from buildings, then seat at `max corner hgt_at` with granite body, paver top, twin `KS_TactileYellowDE` strips and StVO H sign.
- **Sidewalks**: `road_edges` (width 4–22 m) offset `w/2 + 0.35` both sides, resampled 2.4 m, clipped to continuous domain runs, decimated to ≤ 14 pts, validated against curvature + 1 m y-step ≤ 0.030 m, max 3/block, added via `sc.add_sidewalk(..., width=2.0, sett_gutter=0.22, curb_style="granite_de", guard_asphalt=True)`.
- **Shelters/pylons/hedges/banks**: `_find_shelter` searches grid ±8 m × yaw list for `_shelter_ok` (5.3×1.65 m footprint +0.25 m margin, bbox+2 m, building clearance 0.3 m); `_find_hedges` scans 10×8 m grid sorted by center distance requiring 9-pt centerline + ±0.8/0.95 m lateral band clear of asphalt/buildings; glass bank placed first so hedges avoid it; per-block deterministic order: polys → OBB buildings → towers/extras → catenary → platforms → crosswalks → sidewalks → parking (first bay with cars if verts<30.5k) → lamps → bank → hedges → props (budget-gated) → trees.
- **Trees**: `sc.add_tree(...)` registry entries patched with `species` key (required by `register_sector_scenes` for GLB mapping); 26/block, species cycle linden/oak/birch/conifer, scale 0.78–0.88, spacing ≥ 7.5 m intra-sector and ≥ 7.0 m vs other sectors; 208 emitted after 6.2 m registration dedup.

## Known Issues (carry to Cycle 3)
- Secondary commercial faces lack shop glazing bands/awnings; balcony rails are simple flat quads; no stairwell bays/bay windows.
- 4 of 7 tram platforms are 4.5–5.0 m stubs; n2/s3 shelters are rotated 24–30°; cross-spans missing around Leipziger Platz; wire ends not linked across block cuts.
- Prop budget guard suppressed benches/post boxes/bollards (only 5 planters, 0 each of the rest); glass banks 1-bin in n2/n3; 7 parked cars.
- Mr. Wash polygon trimmed to 70% area; way/94728041 long facets get sparse windows; gutters/downpipes missing; dormers on ~25% only.
- Tree grid pattern visible in some courtyards (row spacing 7 m); hedges 1/block in 4 blocks; no lawn strips.

## Cycle 3 Implementation Decisions
- **Texture budget**: `_trim_textures(sc)` sets every `mat_bank._tex_specs` entry to `max_dim = 128` and `rough = None` before build (compactor then further compresses JPEG q68–84 at 384 px cap when needed). This keeps all 8 GLBs ≤ 2.193 MiB with 43–54k verts each; tradeoff is softer close-up textures + flat roughnessFactor (recorded as C4 defect #1).
- **Tram stop plan (`STOP_PLAN`)**: authoritative dict keyed by original site shelter (sx, sz) → `(plat_cx, plat_cz, plat_yaw, plat_L, plat_W, shel_cx, shel_cz, shel_yaw, shel_bays)`. All 6 full platforms are `17.5 × 2.0 m`; s3 is `15.0 × 1.25 m` at `(8736.37,-5985.74)` shifted along its 158.8° axis to clear the Marienkirche corner. Shelters are placed directly at `shel_cx/cz/yaw/bays` (verified with `_rect_dense_clear` and 3×3 collision sampling): n1a `(8017.68,-5604.78, 87.8, 2)`, n1b `(8149.32,-5621.72, 128.3, 2)`, s1a `(8080.0,-6335.4, 148.7, 1)`, s1b `(8345.72,-6394.68, 13.1, 2)`, s3 `(8739.1,-5978.3, 158.8, 1)`, s4 `(8866.5,-6006.09, 1.5, 2)`, n2 `(9026.7,-5711.4, 111.0, 2)`.
- **Platform builder**: `_emit_platform(sc, cx, cz, yaw, L, W, avoid_circles)` emits a granite block prism (`ys-0.50..ys+0.10`), `concrete_block_de` top, twin `KS_TactileYellowDE` strips (`W*0.5 - min(0.30, W*0.26)` offset, 86% length, 0.34 m wide, 0.035 m proud), and an StVO `H` sign at the +axis end if spot-clear.
- **Catenary & portals**: `EXTRA_MASTS` has 17 probed-clear masts: 11 around Leipziger Platz (n2/n3) + `(8718.3,-5986.6)`, `(8723.3,-6001.8)`, `(8744.3,-5976.5)`, `(8762.2,-5985.0)` (Marienkirche s3) + `(9154.7,-5530.1)`, `(9163.1,-5537.5)` (Babylon NE). Each appended to `all_masts` with its arm pointing to the nearest FSB rail point (3.4 m arm if >4.2 m away). `_add_catenary` strings a portal beam (r 0.032, `CatenaryWireDE`, height `max(gy,gy2)+7.0`) only for mast pairs with `10.5 <= d <= 38.0`, both masts ≥ 2.0 m from rails, segment midpoint ≤ 5.0 m from rails and a 12-sample `_seg_min_rail` ≤ 1.6 m (helper uses a 10 m spatial hash `_RAIL_GRID` of `FSB_RAILS`). Wire endpoints across block boundaries are bridged by 9 `WIRE_SEAMS` connectors (endpoint pairs within 0.5–11 m computed once from `SITE_DATA["wires"]`), each drawn by the block containing the seam midpoint. Totals: 51 masts, 17 cross-spans, 9 wires (contact ribbons) + 9 seam connectors.
- **Lawn beds**: `_place_bed(sc, block_key, avoid_circles)` builds a 5.4 × 2.0 m `granite_de` curb prism (`ys_lo-0.35 .. ys_hi+0.125`) with an inset `grass`-textured top (`L-0.18, W-0.18`) and 6 `BotanicalLeafMaskDE`/`BotanicalLeafDarkDE` shrub cards in 3 clusters along the bed. `BED_SPOTS` verified by `_rect_dense_clear(..., pad=0.20, check_build=True)` for all 8 blocks: n1 `(8236,-5711.5,90)` (moved from -5712 due to building), others as listed. `avoid_circles` radius 3.8.
- **Glass banks**: `GLASS_SPOTS` s2 moved to `(8566,-6169)` (3.84×1.20 rect clear at yaw 0). n3 & s2 force yaw 0 (yaw 90 hits building); other blocks alternate 0/90 by pid parity. All banks are 3-bin (`weiss, gruen, braun`, 24 bins total).
- **Props**: `EXTRA_PROPS` adds verified fallback items to n3 (bench, bollard, planter), s2 (planter, postbox, bollard, bench), s3 (bench, bollard, planter), s5 (postbox, bollard); `_place_props` places in order with `_find_prop_spot` (r + avoid circles), caps planter≤3, bollard≤2, postbox≥1, bench≤2 (tightened to 1 each when `verts > 49500` for ne_tanks). Result: 11 planters, 10 bollards, 7 postboxes, 11 benches.
- **Lamps**: extra 60 m clear rows probed per block (`n1 (7957,-5851)→(8017,-5851)`, `n2 (8527,-5962)→(8587,-5962)`, `n3 (9037,-5929)→(9097,-5929)`, `s1 (7957,-6291)→(8017,-6291)`, `s2 (8457,-6288)→(8517,-6288)`, `s3 (8687,-6345)→(8747,-6345)`, `s4 (8852,-6042)→(8912,-6042)`, `s5 (9048,-6219)→(9108,-6219)`), placed with `add_lamp_row(spacing=24, min_dedup_m=20)` capped at 10/block. Total 51 lamps (3–10/block, was 0–6).
- **Parking**: `use_cars = ncars < 3 and verts < 42000`; 11 bays, 10 with `with_cars=True` (2 cars each = 20 parked cars; ne_tanks gets 1 car bay because bay 2 is accepted after verts cross 42k).
- **Fenestration / facade upgrades**: `_emit_side_shop` now uses world coords (fixed double-transform), awning only if asphalt-clear across 0.30–0.80 m; `_emit_bay_window` (world coords, 3-sided projecting stairwell bay with front glazing + frame + per-floor transoms); `_emit_balcony` variant 0 = plaster parapet + granite coping + flower trough (3 foliage cards) / variant 1 = GalvSteel rail; denser bays (poly: ≤8 facets, 6 for n_edges≥10, primary full floors/secondary ground only; hist_dense bonus up to 4 bays × 3 floors on plaster/brick 70–1100 m²). Detail gates: balcony/bay `verts<36500`, gutters `verts<37500`, dormers `verts<38000/38400`; dormer eligibility 45–800 m².
- **Gutters bugfix**: eaves gutter / soffit / downpipe `wpt` now returns world coords (previous local double-transform put them inside buildings).
- **Trees**: deterministic hash-jittered 7.2 m fallback lattice (±2.3 m in x/z, phase per block pid) instead of regular rows; species still cycle linden/oak/birch/conifer; 26/block, 208 registered.
- **Verification notes**: `_spot_clear` and `audit_kassel_sector.py` both use `sc.fsb` built with the block ROI + cell_size 4 (MapScene) vs whole-sector ROI cell_size 8 (audit); a mast at `(8756.6,-5973.4)` was clear in our earlier narrow probe but hit asphalt at audit resolution — replaced by `(8744.3,-5976.5)`, verified clear on both samplers (0 asphalt samples in r 0.25 m). Lesson: probe mast/prop spots against a whole-sector `FSBSurfaceSampler(..., roi=None, cell_size=8.0)` too.

## Known Issues (carry to Cycle 4)
- Global 128 px textures + no roughness maps → softer close-ups (biggest visible regression vs C2).
- 1 empty/low car coverage in ne_tanks (1 car bay) and some bays without cars; cars capped at 2/bay.
- Tanks windowless shells; poly halls secondary facets ground-floor only.
- Side-shop bands only on 1/3 parity; balconies/bays 1/3 parity; flat roofs plain.
- Catenary straight beams (no sag); n2 portal cluster not linked to site mast (8970.8,-5775.9); no stop poles at stops without ok_py.

---

## Cycle 4 Implementation Notes (17-block partition, crisp textures, roofline & catenary)

### 17-block disjoint partition (replaces C3 8 blocks)
Strictly partitioned world `(cx, cz)` with disjoint masks; old 10 GLBs retired from disk + manifests:
- North row (`z -5791.5..-5450`): `n1n_zollamt` x[7950,8520] · `n1s_gewerbe` x[7950,8520] z[-5791.5,-5702]?? (see manifest masks) · `n2n_tanks_lidl` x[8520,9030] · `n2sw_hallen_porsche` x[8452?,8874] area · `n2se_leipzplatz` · `n3s_babylon_s` · `n3n_babylon_n` x[9030,9200].
- South row (`z -6400..-5791.5..`): `s1w_kvg` x[7950,8440] · `s1e_bahnhof` x[8440,8680] · `s2w_salzmann` · `s2e_kunigundis` · `s3s_marien_s` / `s3n_marien_n` x-split 8855.5 · `s4w_hosseinia` · `s4e_hafen` · `s5s_eastbank_s` / `s5n_eastbank_n` x[9035,9200].
Exact cuts live in `BLOCK_DEFS` in `build/build_ks_043.py`; masks are deterministic per block and disjoint (`mask_overlaps=0`). 548 buildings (568 incl. 20 poly) across blocks via global OBB dedupe (`_global_kept_obbs`).

### Texture LOD (`_trim_textures`)
Per-material `max_dim` override on `sc.mat_bank._tex_specs`:
- `_HERO_PBR_MATS` (plaster_cream/warm/grey, brick_red/sand, roof_clay/slate/metal, granite, concrete_block, cobble_cool, concrete_conc) → **448 px**;
- `_MID_PBR_MATS` (plinth_dark, grass, block_warm, stone_wall) → **384 px**;
- everything else → 320 px. Roughness maps kept intact (`metallicRoughnessTexture` on 12 mats/GLB). GLB budget split ≈ 0.6–1.0 MiB geom + 1.0–1.13 MiB tex; max GLB 2.163 MiB.

### Lean helpers & vertex budget
New low-poly helpers (`_add_visual_car` ~500 verts 8-seg wheels, `_add_lean_planter`, `_add_lean_bench`, `_add_lean_glass_bank` 3-bin, `_add_lean_nvv_pylon`, `_add_lean_privet_row`, `_add_bike_rack`, `_add_lean_lamp`, `_add_lean_bollard`, `_add_lean_postbox`, `_add_road_patch_walk`, `_emit_stall_stripes`). All validate footprints against BOTH block `sc.fsb` AND whole-sector audit `FSBSurfaceSampler(roi=None, cell_size=8)` (`_audit_fsb`/`_audit_asphalt`).

### Sidewalk validation fix (Cycle 3 road_hits root cause)
`_gen_sidewalks` no longer decimates runs to coarse chords; keeps dense ~2.4 m stations capped at 34 pts (~80 m centred on run midpoint). Accepts a run only if every 0.6 m station + ±0.18 m lateral AND a full 2.0 m outward band (0.10/0.55/1.0/1.45/1.85/2.08 m) is non-asphalt on both samplers and in-domain. Result: 50 ribbons, 0 road_hits.

### Roof & poly upgrades
- Poly / tank branch: tanks (`way/203967827`, `203967828`, `203967829`, `1042464795`) get 3 riveted `GalvSteelDE` ring bands at 30/56/82 % height (0.075 m proud, ±0.11 m), roof-rim handrail at `rim_y+0.92` with posts every ~4.2 m, vertical safety ladder + rungs on the longest facet, 2 roof vent boxes.
- Flat/poly roofs in `_add_roof_details`: pale parapet coping strips (`KS_CopingPaleDE`, 0.20 m wide, +0.55 m above eave, 0.045 m proud) along every edge, 1–3 HVAC units on `deck_y=eave+0.20`, vent stack, skylight strip (`THA7WindowAtlasDE`) for area ≥ 650 m², sedum tray (`grass`) on ~50 % of roofs ≥ 240 m².
- Poly halls fenestrated on up to 14 longest facets ≥ 4 m; secondary facets `min(floors,3)` floors with dense bays. Shops parity 50% `(idx+pid)%2==0`; balconies 50% `(idx*3+pid*5)%2==0` (rail vs plaster variant), bay windows on complementary parity; all old vertex gates removed.

### Catenary & tram stops
`_add_catenary`: spans allowed when both masts ≥ 1.0 m from rails; each portal wire is a 5-pt sag polyline (sag `min(0.34, 0.16 + 0.0055*d)`), plus 2 vertical dropper hangers at frac 0.34/0.66. 51 masts, 33 spans, 9 contact wires (+9 seam connectors). `EXTRA_MASTS` nudged `(9004.5,-5743.5)` and `(9048.1,-5669.6)` so the n2 portal chain ties to site mast `(8970.8,-5775.9)`. 7/7 stops have a grounded lean NVV pylon (`FurnDE_HSign` disc + timetable plate), incl. `s3n` via `S3_PYLON_CANDIDATES`.

### Parking, greening & street furniture totals (Cycle 4)
45 parking lots / **56 cars** (n2n 6, n2sw 5, n2se 5, n1n/n1s/s1e/s2e/s4w 4, s1w/s3s 3, rest 2), 105 lamps, 50 sidewalks, 34 hedges, 17 beds, 51 glass-bank bins (3/block), 7 platforms, 5 crosswalks, 7 shelters, 19 planters, 18 bollards, 17 postboxes, 19 benches, 221 native trees (linden 74, oak 73, birch 37, conifer 37), 0 baked trees / 0 water quads.

### Known Issues / Caveats (to Cycle 5)
- Foreground street-facing facades on sv_commons_05..10 (`s2w b_9_003`, `s2e b_10_004/005/006/014`) are large flat plaster planes with sparse bays — needs denser window rhythm, string courses/cornices, plinth/window trim.
- `concrete_block_de` paver UVs too fine at eye level; add UV scale + paving variety.
- 0 curbside street-parked cars; 7 blocks still only 2 cars.
- Shop signage/lightboxes sparse on mid-block ground floors; no bike racks yet placed.
- Hero church close-ups not covered by SV cameras; catenary hardware still thin.

## Cycle 5 Implementation Decisions
- **Texture budget (384 px walls/roofs + 448 px pavers)**: `_trim_textures` now uses 384 px for all facade/roof/mid PBR mats and 448 px only for `concrete_block_de`/`block_warm_de` (eye-level pavers), freeing ~0.23 MiB/GLB. Plaster tints brightened (`plaster_cream_de` 1.36/1.29/1.14, `plaster_warm_de` 1.24/1.10/0.97, `plaster_grey_de` 0.92/0.94/0.97). Mesh budget raised to `max_mib=2.16`; final max GLB 2.119 MiB (`s2w`).
- **Foreground facades**: `FG_BY_PID` marks `s2w` `b_9_003/005/014/010` and `s2e` `b_10_004/005/006/014/009/010/002`. `_pick_fg_face` scores faces against `SV_CAMS` (wx, wz, heading vector) and promotes the most visible face to primary. All 4 faces get `_emit_fg_stringcourses` (pale plinth band + floor moldings + shadowline + stepped eave cornice + corner quoins). Window rhythm: `bays = round(L/3.35)` (3.90 on secondary), `tall=True, rich=True` → 2.1 m recessed windows with white surround, pale projecting sill, 3D mullion and white frame.
- **Retail layer**: `_ks_sign_key` (512×72 aspect-correct fascia) split into 3.4–5.2 m panels with dark piers; `_ks_awning_key` striped fabric awning (red/green/blue/burgundy) with valance + underside clamped off GM_ASPHALT; `_ks_blade_key` 192×120 double-sided projecting blade lightbox; `_ks_display_key` warm lit shop-window display panels (3 variants) behind mullions; 12 real OSM shop signs added to `SIGN_TEXT`.
- **Curbside bays, bikes & StVO**: `CURBSIDE_BAYS` (s2w 1, s2e 2, s3n 1, n2se 2; 10.8×2.1 m, 2 cars each) built with `_add_road_patch_walk` (cobble, +0.014) + `_emit_stall_stripes` + `_add_visual_car`; `BLOCK_CARS` raised to 4–6 (sparse 2-car blocks → 4). `LANDMARK_BIKES` places 13 × 3-hoop racks (first rack carries a bicycle) near Lidl, Porsche, Bahnhof, Leipziger Platz, Post, Leipziger Str. & Marienkirche. `STVO_SIGNS` places 18 signs (Z286/Z283/Z274-30) with spiral nudge search for 0.45 m clear ground.
- **Hero landmarks**: `CHURCH_IDS` routes Marienkirche (`way/203974038`) & St. Kunigundis (`way/230610554`) to `_emit_church_facades` (stone bands, stepped buttresses, pointed lancets with pale surrounds/sills/mullions, carved pointed portal + 3 granite steps clamped off asphalt). `_add_tower` rebuilt as 3-stage tower (stone plinth, corner pilasters, granite stringcourses, 2 louvred belfry openings per face, clock faces + hands, 4 corner pinnacles, spire lucarnes, taller cross; Marien 16.4+9.6 m, Kunigundis 15.5+8.8 m). `_add_hero_extras` adds Salzmannfabrik twin brick chimneys (stone caps + clay pots), 3 glazed roof monitors, crane davit and 3 vent cowls; Zollamt white fascia sign + classical pilasters.
- **Catenary hardware**: mast r 0.135, base collar r 0.235, second brace arm (r 0.046), cantilever arm r 0.078, steady arm r 0.045, span wire r 0.042, droppers r 0.030, contact ribbon ±0.052, brown porcelain `KS_InsulatorDE` collars at mast head, cantilever tip and both span terminations.
- **Forecourt paving**: `_place_forecourt_paving` lays 3 m ground-conforming paver cells (+0.013) over the bare foreground grass in `s2w`/`s2e` (excluding `_FG_CROSS_POLY` for `b_9_003` and all road/building cells); 140 + 355 cells.
- **Diagnostics**: `kassel_sector_helpers.build_sector_cameras` KS-043 cycle ≥ 5 adds `diag_marienkirche_hero/tower`, `diag_kunigundis_hero/nave`, `diag_salzmann_fabrik`, `diag_leipziger_facades`.

### Cycle 5 Totals
17 GLBs, 548 buildings (20 poly), 408,680 verts, 210,300 tris, max 2.119 MiB; 84 cars (6 curbside bays), 13 bike racks, 18 StVO signs, 221 native trees, 221 registered tree entries; 0 road_hits / levitation / wheel_sink / curb_wavy / mask overlaps; audit 100% PASS.

### Known Issues / Caveats (to Cycle 6)
- `sv_commons_02` camera is enclosed inside `b_9_003` footprint → need arcade/passage carve or camera clear pocket.
- `sv_commons_03/06/09` close-ups sit 2–3 m from shaded walls → low luma; need clearance/fill or lighter shadow faces.
- Forecourt paving removed the green median buffer → restore tree pits/street trees/bollards along the Leipziger Str. strip.
- Upper windows remain uniform flat dark THA7 panes → add per-bay UV/curtain/blind variation.
- Secondary corner blocks (`s3n b_12_001/002`, `n2se b_4_000/001/002`) still lack stringcourses; church lancets need leaded-colour variation.

## Cycle 6 Implementation Decisions
- **`sv_commons_02` root-cause fix:** the stock FSB tile `417_387` carries a baked building mesh for ZUBER annex `way/1161717920` (polygon bounding 8599..8615, -6023..-6004) whose wall stands 1.1 m in front of the Google SV camera at (8607.73,-6023.45). `_SV_CORNER_SKIP = {"way/1161717920","way/253197210"}` is excluded from `_global_kept_obbs()` AND registered as explicit `sc.register_mask(minX-0.2,maxX+0.2,minZ-0.2,maxZ+0.2,label=id)` cutouts on the block that contains their centre (s2w), without rebuilding geometry. Result: FSB stock wall culled; view opens to Leipziger Str. (sv_commons_02 luma 44.4->73.9, std 12.6->45.7, edge 3.28->7.80).
- **Green verge:** `VERGE_TREES` holds 5 s2w + 3 s2e probed clear spots; `_place_verge_pits` builds granite-kerbed 1.74 m base + 1.50 m proud `grass` top; `_VERGE_ACTIVE` is consumed first by `_place_trees` so native trees land inside the pits (8 new trees, 221 total).
- **Window blinds:** `KS_BlindCreamDE`, `KS_BlindGreyDE`, `KS_BlindLineDE` solid mats; rich FG bays get top-down blind cards (24–44 % drop) + 3 slat lines on 4/11 bays; standard bays get a blind card on 3/10 bays.
- **Corner-block trim:** `corner_trim` extends `_emit_fg_stringcourses` to `s3n b_12_001..005` and `n2se b_4_000..002`.
- **Church leaded glass:** `KS_LeadGlassRubyDE/BlueDE/AmberDE` (rough 0.32, spec 0.46); `_emit_church_facades` places 2x3 coloured panes + dark lead came bars in each lancet and a coloured rose triangle in the pointed head.
- **Dedupe note:** true-polygon OBB dedupe was tested and reverted (rescued 64 buildings incl. several tightly flanking SV cameras, darkening sv_commons_01/06/09); original dedupe retained with targeted corner masks.

### Cycle 6 Totals
17 GLBs, 548 buildings (20 poly), 415,542 verts, 213,706 tris, max 2.060 MiB; 83 cars (6 curbside bays), 13 bike racks, 18 StVO signs, 221 native trees, 8 green verge tree pits; 0 road_hits / levitation / wheel_sink / curb_wavy / mask overlaps; audit 100% PASS.

## Cycle 7 Implementation Decisions
- **`_add_zuber_pavilion(sc, cx=8601.5, cz=-6021.5)`** (called only in `s2w`): 4.6x3.4 m, 6.9 m high 1-storey kiosk, warm plaster walls, pale coping parapet, granite plinth, dark-framed glazing with `_emit_shop_display_panels`, green `ZUBER` fascia + green striped awning on camera-facing walls, 2 upper white-surround windows/wall, 4-wall stringcourses/cornice, collision box `zuber_pavilion`. Chosen after grid probing 4.8x3.4 m footprints: (8601.5,-6021.5) is 7.5 m SW of sv_commons_02 camera and 54° off its 198.4° heading, well off its 55° FOV centre line; camera stays clear of the stock-annex mask (mask cut at 8599..8615, -6023..-6004 partially overlaps eastern projection but pavilion sits outside it on the west side and passes all asphalt/building clears).
- **Textured blinds:** `_ks_blind_key(sc, variant)` generates 128x128 slat JPEG (`ShopSign_ks043_blind_0/1`), 8 px slat period, bottom rail; `_add_tex_quad` used with UVs `(0,0)->(u/0.65, drop/0.9)`. Rich bays now 5/11 bauds (adds index 4); standard 3/10 unchanged.
- **Church tracery & weathering:** in `_emit_church_facades`, 4 stone weathering bands at 20/38/52/68 % height, pale voussoir band + triangles + granite quatrefoil medallion bars above each lancet.
- **Catenary:** dropper loop now 4 fractions `(0.2,0.4,0.6,0.8)` for spans > 19 m else `(0.34,0.66)`.
- **Verge furniture (s2w):** 4 `_add_lean_bollard` at (8605.5,-6024.5), (8603.5,-6050.5), (8595.5,-6030.5), (8589.0,-6058.5) + 2 `_add_lean_bench` at (8603.4,-6050.6, yaw 14°) and (8592.5,-5983.0, yaw 195°).

### Cycle 7 Totals
17 GLBs, 548 buildings (20 poly) + 1 extra pavilion, 416,754 verts, 214,336 tris, max 2.088 MiB; 83 cars (6 curbside bays), 15 bike racks? (see summary: sum bikes = 11?), 18 StVO signs, 221 native trees, 8 verge pits, 0 road_hits / levitation / wheel_sink / curb_wavy / mask overlaps; audit 100% PASS.

## Cycle 8 Implementation Decisions
- **Warm shopfront frame:** `KS_FrameWarmDE` solid mat (0.50,0.47,0.42) replaces `DarkMetalFrameDE` on `_emit_fg_shop_extras` fascia backing and `_add_zuber_pavilion` fascia.
- **Curtain cards:** `_ks_curtain_key` 64x64 JPEG (`ShopSign_ks043_curtain`); `_emit_econ_windows` standard branch draws a 34%-width pale pleated card on `mod 7 == 1` bays; rich FG blind drops widened 0.16–0.55.
- **Rose window:** on main face above portal gable hood (`_emit_church_facades`), stone surround 1.44 m + THA7 disc 1.04 m + cross & diagonal stepped spokes + amber boss.
- **Accessibility & s2e furniture:** `s2w` after `_add_zuber_pavilion`: tactile strips + granite ramp + 3 bollards; `s2e`: 4 bollards + 2 benches near `VERGE_TREES['s2e']` (all clearance-checked).

### Cycle 8 Totals
17 GLBs, 548 buildings (20 poly) + 1 pavilion, 417,733 verts, 214,916 tris, max 2.087 MiB; 80 cars (6 curbside bays), 13 bike racks, 18 StVO signs, 18 bollards, 20 benches, 221 native trees, 8 verge pits; 0 road_hits / levitation / wheel_sink / curb_wavy / mask overlaps; audit 100% PASS.

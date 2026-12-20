# KS-077 — Jungfernkopf Ost / Rothenberg South (Tier 3)

**BBox:** `[5200, 5800, -10100, -9400]` · **Anchor:** `[5500, -9750]` · **District:** Jungfernkopf  
**Key features:** Rothenberg South, Jungfernkopf East, Steinäcker · **Tiles:** 6 (`410/411 × 379–381`)

## Ground Truth & Dedupe
- Raw `kbk.load_sector_gt("KS-077")`: 252 matched LoD2/OSM buildings (174 LoD2 + 78 OSM).
- Deduped by descending footprint area: drop smaller polygon when ≥72 % of its sampled interior lies inside a larger polygon (merging `name`, `shop_name`, `building_type`, roof/colour metadata); filter `area_m2 >= 16.0`.
- **Result: 149 real buildings** — NW 50, NE 73, SW 11, SE 15. 147 built in Cycle 1 (2 tight infill footprints skipped).
- Named anchors: **Bauhaus** (12,643 m², h 12.3 m), **JYSK** (1,517 m², h 4.5 m), **Netto Marken-Discount** (1,458 m², h 3.9 m), **Fressnapf** (684 m², h 4.5 m, chartreuse), **TOP-Auto Service Center** (1,995 m²), **Spiegel-Shop Kassel**, **M81**, **Zweirad Schira**, **DT Automobile Kassel**, **Cafe**; industrial works **Alstom** (25,797 m², h 10.65 m), **M100** (20,651 m²), **M10** (13,178 m²), **M30** (6,134 m², brick), **M101** (4,340 m²), **M72** (2,595 m²), **M58**, **M16**, **M17**, **M14**, **Einfahrt Nord**.

## 4-Block Partition (disjoint, clipped strictly inside sector bbox)
| Block GLB | Bounds (xmin,xmax,zmin,zmax) | Anchor (h) | Radius | Blds | Tris | Size (MiB) | Trees | Masks |
|---|---|---|---|---|---|---|---|---|
| `ks077_nw_retail` | 5200.25–5499.75, -10099.75–-9752.25 | (5350.00, -9926.00) 168.880 | 380 | 49/50 | 21,684 | 2.0694 | 13 | 67 |
| `ks077_ne_industrial` | 5500.25–5799.75, -10099.75–-9752.25 | (5590.10, -9908.62) 165.771 | 380 | 72/73 | 23,435 | 2.1370 | 13 | 91 |
| `ks077_sw_works` | 5200.25–5454.75, -9751.75–-9400.25 | (5289.32, -9699.02) 172.668 | 360 | 11/11 | 8,953 | 1.6253 | 13 | 11 |
| `ks077_se_alstom_tram` | 5455.25–5799.75, -9751.75–-9400.25 | (5627.50, -9576.00) 169.884 | 390 | 15/15 | 17,321 | 1.7297 | 13 | 20 |

Total: **56 registered entries** = 4 sub-block GLBs + 52 native `tree_*_lod1.glb` instances (NO masks on trees, ≥8.5 m spacing, 0 cross-sector close pairs).

## Streets & Tram Stop
- Arterial diagonal **Holländische Straße** (tram + primary) with **Schenkebier Stanne**, **Bunsenstraße** (secondary), **Niedervellmarer Straße**, **Töniesweg**, **Paul-Pfetzing-Straße**.
- Island platform polygon `[[5480.9,-9747.2] … [5527.1,-9744.1] …]` on Holländische Straße — sidewalk/curb ribbon on platform edge (`[(5483.4,-9750.6),(5526.8,-9744.1)]`), 2 glass NVV shelters at `(5490.5,-9747.4)` and `(5519.5,-9743.4)` yaw -8°, NVV stop pylons, park benches, hex concrete planters with shrubs, drop-post bollards, StVO signs `H` / `Z205`.
- Catenary masts + contact wires (`CatenaryWireDE`, wire clearance ≥5.5 m over asphalt): 6 masts in NW along Holländische Straße diagonal (x5356→5484), and 6 masts in SE/NE around the tram stop loop (x5467→5587).
- **7 RM zebra crossings** using `RM_ZebraStripeDE` (flush +0.022 m, tiled ≤0.70 m, strictly on asphalt): 2 NW, 4 NE (Bunsenstr./Holländische), 1 SE.
- **14 sidewalk/curb stretches** (pre-verified off-asphalt bands, smooth_road_edge_y curvature ≤0.015): 4 NW, 3 NE, 4 SW, 5 SE (incl. platform).
- **11 `privet_trimmed` hedges** (`alphaMode=MASK` leaf cards): 4 NW, 2 NE, 3 SW, 4 SE.
- Terrain-conforming grass lawn patches in vacant verges; furniture: park benches, hex planters, post box, glass recycling banks (NW moved to `(5438,-9860)` for clearance), lamps (`de_galv_led`).

## Architectural Implementation
- **Buildings** use exact LoD2/OSM footprints, clipped inside block bounds, shrunk only as far as needed to clear `GM_ASPHALT` (Bauhaus 10-vertex fidelity; M101/Alstom hull-like 10-pt; M30/M72/Einfahrt Nord slight shrink).
- **Retail landmarks:** flattish boxes with glazed shopfront + PIL fascia sign + red awning (Bauhaus, JYSK, Netto, Fressnapf, TOP-Auto, Spiegel-Shop, DT Automobile, Zweirad Schira) and rooftop sign panels (Bauhaus/Netto/JYSK) + skylights/HVAC/solar.
- **Industrial halls (Alstom/M100/M10/M30/M101/M72/M58/M16/M17/M14):** flat roofs with 2–4 floor ribbon glazing bands on all long faces (bay 16–21 m), rolling steel doors (`GarageDoorSteelDE`, frame + concrete apron), skylight strips + HVAC boxes + solar arrays. M30 uses `brick_red_de`; M101/M14 include rolling doors.
- **Small residential / works sheds:** gable/hip roofs whenever footprint or OBB-rect upgrade allows (pitched roof only on 4-edge footprints; non-quad fallback is flat), 3D windows on all 4 sides, entrance doors + canopies, 2 chimneys, balconies on 19.4 m apartments.
- All geometry verified in `mapkit.verify_scene`: `max_mib=2.20` (audit tier limit shows 2.50), 0 SOF2/WebP/Draco, THA7WindowAtlasDE roughness 0.34, SpandrelPanelDE/GarageDoorSteelDE emissive 0, no Cyrillic, no baked trees, botanical MASK material present in every GLB.

## Cycle 1 Audit Result (PASS)
- 4 GLBs all ≤ 2.20 MiB; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` for all 4.
- Global: `mask_overlaps_count=0`, `baunatal_redzone_overlaps_count=0`, `sacred_tha_intact=true` (6/6), `cyrillic=false`, `dup_ids=[]`, `tree_close_pairs_outside_baunatal=[]`.
- Known fixes applied during cycle: `add_stvo_sign` clamp levitation → lean custom `_emit_stvo_sign` without detached hardware; glass recycling bank on NW was near a slanted asphalt edge → moved to clearance-verified `(5438,-9860)`; `add_stvo_sign` positional-arg bug fixed in `_safe_prop` (bound method); `Z274-50` not in atlas → `Z274-30`; NE compacted 2.31→2.14 MiB by trimming roof clutter/hedge length.

## Cycle 2 Priorities
1. Replace plain large flat roofs on Alstom/M100/M10/M30 with roof plant rows, ridge monitors, more skylights, gutters; add red Bauhaus fascia/parapet brand band + glazing on long Holländische façade.
2. Add tram track rails/cobble bed accent strips using `FS_DRIVABLE_*` materials where safe; expand catenary coverage along full Holländische diagonal.
3. Add more native trees (currently capped at 13/block) and longer continuous hedges / parking-lot planters around retail forecourts; add lawn/perimeter verges.
4. Improve pitched roof share: upgrade more small footprints via OBB rectangle conversion (M72/Einfahrt Nord/M30 still shrunk/flat) and add dormers/chimneys.
5. Increase zebra crossings to all signalized OSM junctions (12 crossings) and extend curbs/sidewalks along Bunsenstraße & retail frontage; add NVV tram-line diagram/stop signage details.


---

## Cycle 2 Additions (PASS, score 7.4/10)
- **Industrial & retail roofs**: dense multi-element roofscape on Alstom, M100, M10, M30, M101, M72 and Bauhaus — roof monitors with GalvSteel skylight crowns, flanking sawtooth/ridge strips, HVAC rows with VentDuct stacks, multi-array SolarPanelDE fields, roof hatches; smaller flat roofs gained IndustrialTrimDE parapet bands.
- **Bauhaus**: `BauhausRedDE` continuous red fascia/parapet wrap on all long faces, repeated `BAUHAUS` PIL panels (main 107 m + west 108.9 m faces), ribbon glazing wrap on secondary long faces + extra showroom bays, 3 high-mast forecourt lights. Other retail PIL fascias: JYSK, Netto, Fressnapf, TOP-Auto.
- **Tram corridor**: 1,924 `RM_TramRailSteel` twin-rail quads (±0.7175 m gauge, +0.031 m) inside 962 `RM_TramCobbleBed` strips (+0.027 m), per-corner terrain-snapped along all FSB tram tracks in NW/NE/SE; 28 auto-placed catenary masts + arms + wires (full Holländische diagonal + east curve).
- **Tram stop (SE)**: yellow `PlatformTactileYellowDE` edge strips on both platform edges, north-edge sidewalk/curb (1.35 m), NVV timetable vitrine, 3 lighting columns, extra NVV pylon/benches/planters/bollards/StVo signs.
- **Markings**: 12 RM zebra crossings (`RM_ZebraStripeDE` +0.022 m; 7→12), 5 `RM_WhiteStripeDE` stop bars, 6 lane direction arrows near Holländische/Bunsenstraße.
- **Sidewalks & curbs**: 15 verified continuous chains stored in `build/ks077_sidewalk_spec.json` (3,465 quads; NW 4, NE 7, SW 3, SE 2 chains; audit `curb_wavy=0`, `levitation=0`).
- **Pitched roofs & dormers**: OBB upgrade tolerance 1.36 and extended to small `yes/shed` houses; pitched buildings NW 28, NE 49, SE 9; chimneys w/ concrete caps, ridge caps, skylights, gabled front-facing dormers with 3D windows.
- **Vegetation & furniture**: **183 native trees** across sector (linden 100, oak 43, conifer 22, birch 18; ≥9 m spacing; 0 cross-sector close pairs), 15 privet hedges (up to 13 m), more lawns, benches, hex planters, lamps and NVV pylons.
- **Texture budget**: PBR cache downsized to `pbr_dim=192` (Solid/ShopSign textures unchanged) to keep all 4 GLBs ≤ 2.20 MiB (`nw 2.195`, `ne 2.096`, `sw 1.305`, `se 1.999 MiB`); 0 SOF2/WebP/Draco.

## Cycle 2 Audit Result (PASS, 0 errors)
- 4 GLBs all ≤ 2.20 MiB; `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0` for all 4.
- Registration: **187 entries** = 4 GLBs + 183 native trees; 189 masks; global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `tree_close_outside=0`.

## Cycle 3 Priorities
1. Form Bauhaus lettering as raised 3D channel letters/box panels; extend roof monitor/sawtooth grids to outer roof corners of Alstom/M100.
2. Survey & place SE east-curve catenary masts (x 5616–5759) and close remaining NE sidewalk gaps at corner transitions.
3. Add raised concrete island deck/ramps for the tram platform (currently FSB ground + sidewalk strips).
4. Reduce NE minor-face window culling while staying ≤ 2.20 MiB by using per-material instance reduction or fewer solid trim boxes.
5. Add rear-facade gutters/downspouts and dual dormers on larger pitched houses; add sidewalk bike racks / street furniture variety in NE.

---

## Cycle 3 Additions (PASS, score 8.6/10)
### 6-Block Partition (strictly disjoint, all <= 2.10 MiB)
| Block GLB | Bounds (xmin,xmax,zmin,zmax) | Anchor | Radius | PBR | Blds | Tris | Size (MiB) | Trees | Masks | Cars |
|---|---|---|---|---|---|---|---|---|---|---|
| `ks077_nw_west_bauhaus` | 5200.25–5340.00, -10099.75–-9752.25 | (5265.00, -9905.00) | 300 | 512 | 14/14 | 14,780 | 2.0948 | 10 | 16 | 5 |
| `ks077_nw_east_retail` | 5340.00–5499.75, -10099.75–-9752.25 | (5420.00, -9920.00) | 280 | 384 | 36/36 | 20,846 | 2.0748 | 22 | 52 | 3 |
| `ks077_ne_south_works` | 5500.25–5799.75, -10099.75–-9885.00 (fp to -9878) | (5620.00, -9970.00) | 300 | 384 | 37/37 | 19,605 | 1.9870 | 21 | 48 | 6 |
| `ks077_ne_north_houses` | 5500.25–5799.75, -9885.00–-9752.25 (fp to -9892) | (5680.00, -9862.00) | 260 | 384 | 36/36 | 17,364 | 2.0406 | 10 | 47 | 2 |
| `ks077_sw_works` | 5200.25–5454.75, -9751.75–-9400.25 | (5289.32, -9699.02) | 360 | 448 | 11/11 | 18,917 | 2.0503 | 22 | 11 | 2 |
| `ks077_se_alstom_tram` | 5455.25–5799.75, -9751.75–-9400.25 | (5627.50, -9576.00) | 390 | 256 | 15/15 | 23,104 | 2.0874 | 34 | 20 | 0 |

Total: **125 registered entries** = 6 sub-block GLBs + **119 native trees** (linden 74, oak 19, birch 19, conifer 7), **194 masks**, 0 overlaps. Stale Cycle 2 GLBs (`ks077_nw_retail.glb`, `ks077_ne_industrial.glb`) removed from `docs/game_assets/landmarks/` after superseding.

### New in Cycle 3
- **Footprints 149/149**: `_safe_footprints` shifted-centroid fallback (`dx/dz -12..12`, `fac 0.85..0.48`) recovers `way/227693140` (379.7 m² NE structure intersected by road 35745); `min_area=13.0` recovers `DEHE06180000xkOO` (15.3 m² shed).
- **Raised tram island platform (SE)**: `_add_raised_platform()` builds the true 3D slab along `PLAT_POLY` — 24 longitudinal stations with cross-section interpolation, granite-de coping ring (0.34 m), buried vertical skirt (−0.85 m), concrete-block paver deck, sloped end ramps (+0.055→+0.16 m), tapered east tip (full-coping end zone), two recessed yellow tactile strips on the flat deck (−17.6..+24.2 m). Platform furniture & light columns use `_slab_top_y()` via `base_y_fn` / `base_y`.
- **Catenary & rails**: `_clip_polyline_bounds` is exact parametric (Liang-Barsky); `_seam_bounds()` expands rails/wires/spec-sidewalks across interior seams so adjacent blocks meet with zero gap; catenary mast search widened to 13.0 m with `mast_bounds` kept inside the true block bounds → 40 auto masts (NW-W 2, NW-E 13, NE-N 4, SE 13 + manual/NE others), full SE east-curve coverage.
- **Bauhaus 3D**: `_fascia_box()` projecting red parapet boxes + raised BAUHAUS PIL lettering boxes; glazed entrance vestibule (10 m × 3.55 m) with mullions, side glass, roof cap; cantilever glazed canopy on 2 slim steel columns; 2 `_add_cart_corral()` steel corrals with red end panels; high-mast lights relocated to verified off-asphalt forecourt spots.
- **Roofscape**: `_roof_pts_margin(max_pts=256)` + `_spread_pts()` spread roof monitors (18 huge), sawtooth strips (10), HVAC (10), solar arrays (12) to outer hull corners; `_add_roof_box_fit()` validates all box corners inside the roof polygon (margin 0.8 m) with auto-shrink/rotation.
- **Windows**: all `district=="ne"` minor-face window culling removed; every NE building has 3D windows on 4 facades.
- **Parked vehicles**: 18 sculpted cars/vans via `_safe_parked_car()` (footprint + 0.9 m ring off-asphalt, building ≥2.8 m, platform ≥3.2 m, tram ≥3.6 m, footprint ground-sink check ≤ 0.030 m).
- **NE corner curb closure**: 2 validated sidewalk/curb stubs + 4.4 m zebra across road 35766 mouth (`curb_wavy=0`).
- **Tree species fix**: `add_tree` omits `species` in `tree_instances`; `_safe_tree` now stamps `sc.tree_instances[-1]["species"] = species` so `register_sector_scenes` emits mixed species GLBs.
- **Audit**: 6/6 GLBs PASS; `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; global `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`, `cyrillic=false`, `dup_ids=[]`.
- **Cycle 3 diagnostic renders** (17 total in `renders/cycle_03/`): 5 pipeline (overview 45°, corridors 01–03, junction curb) + 12 extra via `qa/diag_extra_cycle_03.json` (Bauhaus fascia/aerial/corral, tram platform west/aerial/east, SE catenary curve, Alstom/M100 roofs, Alstom roof, NE corner curb, NW-east retail, NE-south yard).

### Cycle 4 — 12-Block 512 px PBR Partition, Bauhaus Hero & Street-Life Upgrade
- **12-block partition (all `<= 2.18 MiB`, all 512 px PBR)** replacing the Cycle 3 6-block scheme (SE was 256 px). Zero building crossings verified at every cut:
  `nw_w_s`/`nw_w_n` at `z=-9955.75`; `nw_e_s`/`nw_e_n` at `z=-9924.75`; `ne_s_w`/`ne_s_e` at `x=5555.25`; `ne_n_w`/`ne_n_e` at `x=5670.25`; `sw_w`/`sw_e` at `x=5320.25`; `se_t`/`se_w` at `z=-9651.75`.
  `_seam_bounds()` rewritten for 12 keys; `EXTRA_WALK_LINES`, `PLACED_LAMPS`, `PLACED_CARS`, `PLACED_TRUCKS` maintained globally in `build_all()`.
- **Bauhaus hero**: `_ensure_custom_tex()` generates/registers `ShopSign_ks077_bh_interior` (768×320), `_bh_showroom` (512×256), `_bh_logo` (768×132) as baseline SOF0 JPEGs; `_emit_bh_letters()` builds 3D extruded white `BauhausLetterDE` channel letters (stroke boxes) on red relief panels; stepped red parapet fascia (dark drip trim + red band + raised red cap); 11-bay warm-lit main-face showroom storefront behind `BusShelterGlassDE` + dark mullions/transoms + projecting red steel canopy with white-on-red logo strips; interior-lit vestibule (backing wall, cream side returns, paver floor, plaster ceiling, 3 recessed `BauhausInteriorLightDE` strips). `add_shopfront` skipped for Bauhaus so the generic dark band is gone.
- **Tram platform regrade**: `_PLAT_POLY5` degree-5 ground-fit polynomial + cosine-eased ramps (`_PLAT_END_LIFT=0.050`, `_PLAT_DECK_LIFT=0.160`, ramps `[-21.30,-18.2]` and `[24.8,28.45]`), stations trimmed to `s<=28.45`, tactile strips `-18.2..24.6`, `_slab_top_fn()` base-y adapter; dense margin `>= +0.05 m` verified.
- **NE corner apron**: `_add_granite_apron()` continuous 2.2 m beveled `BordsteinGranitDE` dropped-curb strip from `(5643.20,-9848.13)` to `(5637.80,-9845.89)` with smooth grade, inner 2 cm lip, outer cheek within curb exemption; old stubs & fake 4.4 m zebra removed.
- **Street life**: `_add_safe_truck()` compact 7.5 t box trucks (15 placed), `_add_bike_rack()`, `_add_wheelie_bin()` (green/blue/grey 240 L pairs), `_add_pallet_stack()`, extra StVO signs (`Z283/Z286`) & bollards, extra lamps, `_flat_spot_ok()` slope guard; 54 parked cars/vans total (`build/ks077_street_spots_c4.json` candidate list).
- **Rear facades**: terrain-aware `_emit_garage_door` / `_emit_door` (`y0 >= ground_y+0.08`), rear rolling steel loading doors with rubber dock bumpers (`DockBumperDE`) + steel dock bollards, `_add_rear_drainage()` roof gutters + galvanized downspouts on secondary/rear faces of halls & flat retails.
- **Audit**: 12/12 GLBs PASS; `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; 180 registered entries (12 GLBs + 168 native trees), 194 masks, `mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`. Stale Cycle 3 GLBs removed.
- **Cycle 4 diagnostic renders** (`renders/cycle_04/`, 22 images): 5 pipeline (overview 45°, corridors 01–03, junction curb) + 3 comparison sheets + 17 extra via `qa/diag_extra_cycle_04.json` (Bauhaus fascia/vestibule/corral/aerial/rear, tram platform west/aerial/east, SE catenary curve, Alstom/M100 roofs & rear loading bay, SW works yard, NE corner curb & tight apron, NW-east retail, NE-south yard).

### Cycle 5 — NE-W Cars, Bauhaus Canopy Soffit & Bold Letters, Budget Headroom, Pitched Gutters, Truck & Platform Polish
- **New non-emissive solid mats**: `BauhausSoffitLightDE (0.95,0.92,0.83)` and `PlatformJointBandDE (0.52,0.52,0.50)` registered in `_register_custom_mats`.
- **Bauhaus hero**:
  - Parapet relief panel fronts changed from `logo_key` (PIL logo) to plain `BauhausRedDE` (removed the doubled/ghosted flat "BAUHAUS" behind the 3D letters). Panel width `pw = min(12.2, Lf / npan * 0.54)`, `npan = max(1, int(Lf // 33.0))`.
  - `_emit_bh_letters()` enlarged: `W=0.84`, stroke `st=0.25`, `gap=0.20`, height `1.12`, `d_front=0.97`; stroke rect tables updated for the new width/stroke.
  - Canopy soffit per non-vestibule bay: downward `BauhausSoffitLightDE` quad at `aw_y - 0.5*aw_drop - 0.035` (`z 0.18 .. 0.10+aw_d-0.12`) + `BauhausInteriorLightDE` center troffer strip (`d_mid ± 0.16`, `y -0.012`, `bu0+0.55 .. bu1-0.55`).
- **Pitched-row gutters**: `_add_pitched_gutters(sc, bld_h, n_edges, main_edge, area, roof, idx)` called from `_build_one_wing` for `roof in ("gable","hip") and n_edges==4 and area>=42.0`. Galvanized `_fascia_box` gutter (`eave_y-0.16 .. eave_y-0.02`, `d 0.06..0.30`) on gable eave faces (0,2 or 1,3 by long side) or hip faces (2 opposite faces for `<260 m²`, all 4 for larger); galvanized cylinder downspouts (`r=0.045, segs=5`, offset `0.13 m`, buried skirt) at `frac in (0.16, 0.84)` for `Lf>=9` else `(0.20,)`.
- **Truck polish** (`_add_safe_truck`): dark `plinth_dark_de` wheel-arch trim cheeks at each wheel (`z wr+0.03..wr+0.16`, `1.02 x 0.09`); side mirrors (arm + housing at `cab_x1-0.24`/`-0.28`, `z 1.62..2.02`); 2-step cab roof air deflector (`paint`, boxes at `cab_x0+0.72 z 2.44..2.70` and `cab_x0+0.24 z 2.44..2.92`); front grille strip (`plinth_dark_de` `1.08..1.38`) + paired headlight boxes (`GalvSteelDE` `1.02..1.20`).
- **Tram platform deck bands** (`_add_raised_platform`): stations trimmed to 19 `[-21.30,-20.6,-19.5,-18.4,-17.0,-14.0,-9.5,-4.5,0.5,5.5,10.5,15.5,19.8,22.8,24.8,25.8,26.8,27.9,28.45]`, tactile `nseg=10`; 9 transverse `PlatformJointBandDE` strips (11 cm wide, `t0+0.34..t1-0.34`, lift `+0.006`) at `s=-15,-10.5,-6,-1.5,3,7.5,12,16.5,21`; 4 longitudinal center inlay strips (`(-18,-10.5),(-10.5,3),(3,16.5),(16.5,24)`, half-width `0.045`, lift `+0.005`). Platform quads 143 -> 140.
- **Street-life budget tuning**: `extra_cap = {"nw_w_s":1,"nw_w_n":4,"nw_e_s":4,"nw_e_n":3,"ne_s_w":4,"ne_s_e":4,"ne_n_w":2,"ne_n_e":3,"sw_w":3,"sw_e":4,"se_t":0,"se_w":4}`. Trimmed non-hero props: `nw_w_s` bike rack #2, bin #2, pallet stack, StVO `5208/-9778`, 1 bollard; `ne_n_w` bike rack #2, bin #2, StVO `5646/-9840`; `se_t` bike rack #1, bin #1. Net registered vehicles: 51 parked cars + 15 box trucks (NE-W 0 -> 2 cars; NW-W forecourt 6 -> 4).
- **Audit**: 12/12 GLBs PASS, **0 errors / 0 warnings**; `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`; 180 registered entries (12 GLBs + 168 native trees), 194 masks, `mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`; all sizes 1.580–2.163 MiB at 512 px.
- **Cycle 5 diagnostic renders** (`renders/cycle_05/`, 28 images + 3 sheets): 5 pipeline (overview 45°, corridors 01–03, junction curb) + 3 comparison sheets + 20 extra via `qa/diag_extra_cycle_05.json` (17 refreshed C4 cameras + new `diag_platform_deck_joints.jpg`, `diag_pitched_gutters_ne.jpg`, `diag_truck_loading_bay.jpg`; truck camera relocated to `(5503,-9508) hdg 135°` after the first placement landed inside Alstom hall 74).

### Cycle 6 — Bauhaus Reveals & Interior Silhouettes, Truck Detailing, Gutter Extension, Rail RDP, SE-T Van, Deck Paving
- **Mats**: `PlatformJointBandDE` darkened to `(0.24,0.24,0.23)`; new `PlatformBenchPavingDE (0.42,0.32,0.24)`, `TruckRibDE (0.60,0.62,0.65)`, `TruckStripeDE (0.72,0.15,0.10)`.
- **Bauhaus**: `_ensure_custom_tex` keys bumped to `ks077_bh_interior_v6` / `ks077_bh_showroom_v6` with gondola shelf silhouettes, lit shelf edges, hanging banners/pendant lamps, aisle signs and door portal. Main-face bays: backdrop at `d=0.22`, reveal side walls, glass at `d=0.27`, projecting dark portal jambs/lintel to `d=0.34`, interior display plinths (`bi % 2 == 0`). Secondary faces backdrop `d=0.16`, glass `0.21`, frames `0.25`. Vestibule interior wall moved to `idp=0.62`; interior glass door frame (`d=0.46`) with 3 mullions, lintel and twin galvanized handles. Letter stroke `st=0.27`.
- **Trucks**: `_add_safe_truck` adds hub caps (`GalvSteelDE` 0.17×0.05) at each outer wheel face, mudflaps behind all 6 wheels, 4 vertical `TruckRibDE` ribs per cargo side and a contrasting livery stripe (`TruckStripeDE` on white boxes, `GalvSteelDE` on blue, `TruckBoxWhiteDE` on red).
- **Gutters**: `_gutter_lean_detail()` emits 2–3 hanger straps per eave, elbow discharge shoe (front + underside lean quads) and pipe collars using 2-4-tri quads; `_gutter_elbow_lean()` shared with `_add_rear_drainage(small_shed=True)`. Call condition: pitched houses `area >= 24.0` (not halls); flat roofs `small_shed` covers 5–8 edge sheds `<= 420 m²` and 4-edge sheds `<= 70 m²`.
- **Rails**: `_rdp_simplify(eps=0.12)` + `_resample_run(max_seg=8.0)` applied in `_add_tram_rails_and_bed` after `_clip_polyline_bounds`.
- **SE-T / NE**: glass recycling bank relocated to `(5720,-9840)` in `ne_n_e`; `_safe_parked_car(..., allow_nudge)` + `_registered_box_hits_asphalt()` (5×5 grid at ±0.42/±0.48 L,W with `yaw+90` box yaw) validate collision boxes against asphalt. One van placed at `(5653.4,-9679.5)` yaw 65.3° in `se_t`; `se_t` benches/planters/hedges trimmed (2 platform benches -> 1, 3 platform planters -> 2, SE hedge row 7 -> 6).
- **Platform**: stations unchanged (19); added 5 `PlatformBenchPavingDE` strips on south waiting side (`s -15.5..21.0`), 8 dark granite border strips flanking yellow tactile segments (`k % 2 == 0`), darker joint/inlay bands. Platform quads 140 -> 165.
- **Audit**: 12/12 GLBs PASS, 0 errors / 0 warnings; sizes 1.596–2.178 MiB at 512 px; 180 entries, 194 masks, `road=lev=sink=curb=0`, `mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`.
- **Cycle 6 renders** (`renders/cycle_06/`): 5 pipeline + 3 sheets + 23 extra via `qa/diag_extra_cycle_06.json` (20 refreshed + new `diag_bauhaus_storefront_24m.jpg`, `diag_ne_ne_recycling.jpg`, `diag_se_t_vans.jpg`).

### Cycle 7 — Tight-Block Trims, SE-T Van Bay, 3D Bauhaus Shelves, Planked Strips, Truck Livery
- **Mats**: `PlatformBenchPavingBDE (0.50,0.39,0.28)`, `BauhausShelfSteelDE (0.20,0.19,0.18)`.
- **Rails**: `_rdp_simplify(run0, 0.22)` + `_resample_run(..., 10.0)`; `se_t` 456->392 rails / 228->196 bed, `nw_e_n` 114->106, `nw_e_s` 246->230, `ne_n_w` 36->30, `se_w` 72->52.
- **Gutters**: `_gutter_lean_detail` uses 1 hanger strap on small/<8 m faces (2 otherwise), elbow underside only on >=42 m² houses; `_add_rear_drainage(small_shed=True)` `max_faces=1`. `extra_cap["nw_e_n"]=2`; SE hedge list 6 -> 5.
- **SE-T van bay**: `_add_vant_bay_pad(sc, cx, cz, yaw, L=7.4, W=3.1)` 4×2 grid of `concrete_block_de` quads snapped to `ground_y+0.035`, 4 yellow outline strips via `PlatformTactileYellowDE` at `ground_y+0.047`. Called in `_details_se` se_t before the platform zebra.
- **Bauhaus shelves**: `_add_bh_shelf_bay(sc, fr, u0, u1, y0, y1, d_back, d_front)` called for `bi in (1, 4, 9)` after the plinth logic; `_ensure_custom_tex` adds `ks077_truck_livery`.
- **Platform**: bench-back strips subdivided into `npl = max(2, round(Ls / 1.7))` planks alternating `PlatformBenchPavingDE` / `PlatformBenchPavingBDE` with 3 cm `PlatformJointBandDE` joints. Quads 165 -> 195.
- **Trucks**: `_add_safe_truck` adds livery decal quads (`ShopSign_ks077_truck_livery`, 2.1×0.78 m, `ly=±(W/2+0.036)` with explicit outward winding) and cab interior hint boxes (dashboard, 2 seat backs, steering column).
- **Audit**: 12/12 GLBs PASS, 0 errors / 0 warnings; sizes 1.606–2.166 MiB at 512 px; 180 entries, 194 masks, `road=lev=sink=curb=0`, `mask_overlaps=0`, `baunatal=0`, `sacred_THA=6/6`; 50 cars + 15 trucks.
- **Cycle 7 renders** (`renders/cycle_07/`): 5 pipeline + 3 sheets + 23 extra via `qa/diag_extra_cycle_07.json`.

### Cycle 8 — Connected SE-T Van Lay-by, Restored 5th NW-E Car, Full-Bay Bauhaus Shelving, Wood-Grain Bevel Planks, Tinted Truck Glass
- **Mats / textures**:
  - `_ensure_custom_tex` adds two baseline SOF0 JPEG wood-grain maps (`ks077_plank_light` base `(176,134,90)`, `ks077_plank_dark` `(138,102,66)`, 256×64, longitudinal streaks, knots, edge shading, quality 78).
  - `_ensure_cab_glass_mat(sc)` registers `FurnDE_CabGlassTint` onto `furniture_de._TEX_MAT_DEFS` (RGBA PNG `mk_cab_glass_tint_de.png`, 64×64, alpha ~0.58–0.72, diagonal sky reflection bands) and binds it once per scene; exports as `alphaMode=BLEND`, `doubleSided=True`, `baseColorTexture` PNG (992 B). Added `_wquad_uv()` for explicit per-corner UVs on plank tops/bevels.
- **SE-T van bay connector (`_add_vant_bay_pad`)**:
  - Added terrain-snapped `concrete_block_de` connector apron from the pad road edge (`lz -1.55`) across the flat verge (`-2.20`), up the embankment (`-2.74..-3.34`), across the `GM_ASPHALT_OLD` plateau to `-4.28` (2 lengthwise × 9 lateral cells, `max_ground+lift`).
  - Dropped granite kerb: `road_edge_lz(lx)` scans for first `GM_ASPHALT` cell; top stone at `max(gy_plateau+0.024, road_y+0.118)` with a vertical `BordsteinGranitDE` riser down to `road_y+0.022` (curb material exempt; strictly off-asphalt vertices).
  - Unified yellow bay outline (`PlatformTactileYellowDE`, `ground_y+0.035+0.006`) reshaped to extend both side lines to `lz=-4.14` plus a kerb-end crossbar; dead loop removed.
  - `se_t` trimmed to make room: removed hedge seed 763 `(5560..5576,-9710)` (kept 4 MASK hedges); platform quads 195 -> 275 from plank bevels. Final `se_t` 2.166 -> **2.1288 MiB**.
- **NW-East works 5th car**: `extra_cap["nw_e_n"] = 3` (NW-E works 4 -> 5 cars; total 50 -> 51); hedge seed 707 `(5420..5438,-9960)` `max_len` 11.0 -> 6.0 to hold budget; `nw_e_n` 2.105 -> **2.1677 MiB**.
- **Bauhaus shelves**: `_add_bh_shelf_bay(..., ncartons=4)` now called for every non-vestibule show bay: `bi in (1,4,9)` with 4 cartons/shelf and 7 remaining bays with 3 cartons/shelf (interior plinth boxes removed inside shelf bays); total 10 shelf bays. `nw_w_s` 2.121 -> **2.1405 MiB**.
- **Platform planks**: 5 bench-back strips split into ~1.7 m planks alternating `ShopSign_ks077_plank_light` / `_dark`; each plank has a top face (`+0.010`, explicit longitudinal UVs `du = len/1.30`) + 4 chamfer bevel quads dropping 3.5 cm inset to a rim (`+0.003`), with shared-elevation dark joints (`+0.0025`). Raised platform quads 195 -> 275.
- **Truck cabs**: `_add_safe_truck` replaces the solid cab box with a greenhouse shell — lower body (`z 0.86..1.44`), roof header (`2.22..2.44`), rear bulkhead, A-pillars — dark rubber floor liner + dark rear liner, tinted `FurnDE_CabGlassTint` windshield + side panes (`z 1.435..2.225`), and upgraded interior (dashboard top + binnacle, twin seat backs, steering wheel + column). All 15 trucks across 10 blocks.
- **Audit**: 12/12 GLBs PASS, **0 errors / 0 warnings**; sizes **1.6152–2.1677 MiB** (all 512 px PBR, all images <= 512 px); 149/149 buildings, 180 entries, 194 masks, 51 cars + 15 trucks, 168 native trees; `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.
- **Cycle 8 renders** (`renders/cycle_08/`): 5 pipeline + 3 comparison sheets + 24 extra via `qa/diag_extra_cycle_08.json` (diag_se_t_van_bay_aerial corrected to `(5638,-9693) hdg 131.2° pitch -36° y 184`).

### Cycle 9 — Headroom Trims, Restored SE-T Hedge, Flared Apron, End-Grain Planks, Cab Wipers & Badge
- **Budget headroom (all 12 GLBs <= 2.15 MiB; builder `build_and_verify(..., max_mib=2.15)`)**:
  - Gated decorative `_add_lawn_patch()` calls in `nw_e_n`, `ne_n_w`, `se_t`, `se_w` (FSB terrain already renders grass there; removes the 107 KB `grass` PBR set from those blocks).
  - `nw_e_n`: removed bike rack `(5458,-10036)` and waste bin cluster `(5452,-10014)`, pallet entry emptied. `ne_n_w`: removed bike rack `(5586,-9828)`, waste bin `(5574,-9862)`, pallet entry emptied; catenary spacing 27 -> 34 m.
  - `se_t`: catenary spacing 27 -> 34 m (auto masts 11 -> 8; wires still continuous to seams).
  - Result: `nw_e_n` 2.1677 -> **2.0584 MiB**, `ne_n_w` 2.1468 -> **2.0387 MiB**, `se_t` 2.1288 -> **2.0708 MiB**, `se_w` 1.9498 -> **1.8451 MiB** (no grass PBR). Global max is now `nw_west_bauhaus` 2.1405 MiB.
- **SE-T hedge restored**: re-added seed 763 hedge `(5560,-9710)..(5576,-9710)` `max_len=11.0` (present in GLB as 860/848 leaf verts); `se_t` still holds 4 MASK hedges.
- **Connector apron refinement (`_add_vant_bay_pad`)**: connector rows now follow a trapezoidal half-width `hw_at(lz) = c_lx + 0.52*t` (6.8 m at pad -> ~8.3 m at kerb), 2×9 paver cells; flush 15 cm `granite_de` flank border strips along both flared edges; dropped kerb & yellow bay outline follow the flared half-width (outline flare kept 0.32 m inboard; lift 0.008).
- **Plank end-grain shading**: plank textures bumped to `ks077_plank_light_g2` / `ks077_plank_dark_g2` (256×64 SOF0 JPEG, quality 80) with darker cross-cut end-grain rings in the outer 5.5% U bands. Top faces use U 0.065..0.935 (alternating V flip per plank for variation); transverse end bevels sample U 0.010..0.038 / 0.962..0.990 (end-grain), long-edge bevels sample V 0.02..0.12 / 0.88..0.98.
- **Truck cab polish (`_add_safe_truck`)**: twin slanted black `plinth_dark_de` wiper blades on the windshield plane (`z 1.46..1.75`, thickness 0.024) with cowl pivot bosses; chrome `GalvSteelDE` grille badge (`z 1.15..1.27`, 0.36 m wide) with inset dark emblem. Applied to all 15 trucks.
- **Audit**: 12/12 GLBs PASS, **0 errors / 0 warnings**; sizes **1.6187–2.1405 MiB** (all 512 px PBR, 0 progressive JPEG, 0 WebP, 0 Draco); 149/149 buildings, 180 entries, 194 masks, 51 cars + 15 trucks, 168 native trees; `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`, `mask_overlaps=0`, `baunatal_overlaps=0`, `sacred_THA=6/6`.
- **Cycle 9 renders** (`renders/cycle_09/`): 5 pipeline + 3 comparison sheets + 25 extra via `qa/diag_extra_cycle_09.json` (new `diag_truck_cab_front.jpg` at `(5518.2,-9507) hdg -128.9° vfov 46°`).

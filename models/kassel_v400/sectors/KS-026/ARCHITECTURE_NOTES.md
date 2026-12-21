# ARCHITECTURE_NOTES — KS-026 Karlsaue Fuchsbau / Fuldaufer (Tier 2, Mitte)

## Sector Overview
- `bbox_world`: `[6900, 7250, -6910, -6520]`, `anchor_xz`: `[7100, -6700]`, `tiles`: `[[413, 386], [414, 386]]`
- `terrain_y`: anchor `136.36 m`, range `136.24 .. 151.07 m` (relief ~14.8 m).
- Topography:
  - **NW/West upper terrace (`148–151 m`)**: Fuchsbau promontory, Am Alten Stadtschloss, Regierungspräsidium Kassel (`0xaD9`, h=31.1 m, 1746 m²) with slate hip roof, dormers and cupola; riverside palace wing (`0xaDj`), Fuchsbau pavilion (`0xaDi`), terrace pavilions, Steinweg / Graben edge houses.
  - **Fulda river corridor (`~136.3 m`)**: flows north-to-south along x≈7060..7180 with planted embankments; live Sierra Water surface (no opaque water mesh).
  - **East riverfront & Schlagd (`137–139 m`)**: large commercial/event block `0xaA6` (h=22.1 m, "Mit Stiel" florist), low Schlagd terraces `18vSk`, "Biergarten auf dem Rondell" (7163, -6864).
  - **SE & South Karlsaue / Sternstraße / Blücherstraße (`137–139.5 m`)**: dense townhouse rows along Sternstraße, Blücherstraße, Maulbeerplantage, Kurbad Jungborn / Bademuseum, Auedamm park entrance cottages, Karlsaue grandstand edge (`17219`).

## Cycle 3 Geometry Changes (current build_ks_026.py)
- **Drahtbrücke on exact OSM axis**: `BR_PW=(7079.80,-6680.60)` → `BR_PE=(7159.70,-6657.80)`, `L=83.09 m`; cosine-interpolated deck profile `BR_DECK_KEYS` from u=-12 (139.44) to u=89.8 (140.26), midspan sag ~137.82; sandstone portal towers at `u=9.8` and `u=73.6` via `_build_sandstone_portal_tower` (piers buried, semicircular voussoir arch ring, stepped cornice, relief tablet, cable saddles); cables, 34 hangers/side, twin handrails; flush low sandstone aprons on east/west banks (east top_y ≈ deck-0.16, <=0.7 m above bank).
- **Kulturzelt Biergarten**: marquee at `(7072.5, -6702.5)` 8.4×5.2 m (shifted ~14 m south of `commons_01` camera `(7070.8,-6717.3)`); 13 parasol/table sets (red/green parasols `KS026ParasolRed/Green`, `KS026TentYellow`), string lights, validated dry/off-asphalt.
- **Buildings**: 4 sub-block GLBs; 8 duplicate LoD2 ancestor ids dropped (`DROP_DUPLICATE_IDS`); all retained 4-corner cleaned footprints get pitched hip/gable roofs; `0xaD9` Regierungspräsidium gets slate hip roof + dormers + two turrets + cupola; lightweight single-plate window frames (`emit_fast_window`, ~0.6 MiB saved).
- **Streetscape**: `_safe_curb_and_walk` resamples ~1.5 m, low-pass smooths (deviation clamp ±0.22 m, 40-pass step cap 0.028 m) and emits riser/bevel/granite curb/cobble walk/buried skirt; verified `add_curb_ribbon` routes densified to 1.0 m. `_place_lamp_row_safe` adds lamp rows along promenades/streets. StVO `Z286`/`Z205` signs near Drahtbrücke approaches, Deutsche Post box in block D, 68 native trees (`tree_*_lod1.glb`).
- **Block split / budget**: A `ks026_a_fuchsbau_ufer` (1.759 MiB, 21,996 v), B `ks026_b_fulda_schlagd` (1.468 MiB, 9,655 v), C `ks026_c_karlsaue_draht` (1.860 MiB, 39,309 v), D `ks026_d_sternstr_karlsaue` (2.114 MiB, 26,960 v); all <= 2.20 MiB self-cap and 2.50 MiB audit cap.

## Visual Reference Analysis (DOP20 + Street Refs)
- `aerial_dop20.jpg`: Heavy tree canopy on west ridge, Karlsaue and both Fulda banks; buildings cluster at NW Schloss terrace, NE Schlagd edge and dense SE street grid.
- `commons_01.jpg`: Kulturzelt Biergarten at west bridge approach — yellow/cream marquee, crowded wooden tables/parasols under trees.
- `commons_02–06, 08–09.jpg`: Drahtbrücke — weathered sandstone arched portal towers at west and east river edge with narrow suspension footbridge deck, cables and slim railings.
- `commons_07.jpg`: Bridge over Kleine Fulda in NW park.
- `commons_10.jpg`: Fulda river corridor looking south along green floodplain banks and stone embankments.

## Verified Gates (Cycle 3 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[].
- All 4 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0, no legacy Drahtbrücke/water entries overlapping KS-026 bbox.

## Remaining Risks / Cycle 4 Candidates
- Bridge cables/hangers thin/pale; consider clustered darker main cables and slightly thicker hangers.
- Schlagd & SE secondary facades could use more cornice/balcony relief.
- Renders darker than refs (lighting).
- Tent partially occluded by foreground parasols/trees in commons_01.
- Tree canopy density below DOP20 along west bank/Schlagd.


## Cycle 4 Geometry Changes (current build_ks_026.py)
- **Drahtbrücke suspension harp**: 3-strand clustered main cables per side (`STRAND_OFFS=(-0.16,0,0.16)`, radii 0.048/0.066/0.048, 52 stations, welded 4-sided tubes in `SharedMesh`), 32 hangers/side at 0.075 m, single top handrail + slender posts (welded); dark weathered steel `KS026BridgeCable` (0.070,0.080,0.095) + cast-iron saddles widened in `_build_sandstone_portal_tower`.
- **Facade enrichment (`_embellish_building`)**: projecting 3-face sandstone sills on every window + lintels/mullions/transoms on casement & raffstore windows (`emit_fast_window`); projecting all-around eave cornice rings + floor stringcourses; wrought-iron balconies (`_emit_wrought_iron_balcony`) on palace/Schlagd/SE townhouses (asphalt-clearanc checked via `face_lane_clear`); glazed steel shopfront canopies (`_emit_glass_canopy`) on shops; `KS026ChimneyBrick` chimney stacks; `MAT_OVERRIDES` & Block D flat plaster palette (`SandstoneBuffDE`, `PlasterOchreDE`, `PlasterRoseDE`, `PlasterSageDE`, `ConcreteLightDE`).
- **Kulturzelt / commons_01**: string-light poles moved to terrace flanks `(cx±8, cz-1.8/-6.8/-11.4)`; removed 7 rear parasols leaving 6 front-flank sets for a clearer sightline to the tent peak/yellow portal.
- **Native trees**: `is_water_xz(x,z,margin)` reads FSB `413_386`/`414_386` `cov` section (COVER_WATER==17) and rejects any tree within 2.2 m of water in `add_tree_safe`. Explicit validated candidate lists added per block → 136 native trees total (A=42, B=12, C=59, D=23), **0 wet**.
- **Riverside heritage detail**: `_add_promenade_railing` compact welded cast-iron railings (3 rectangular-tube rails + posts with cap finials + 0.78 m pickets, auto-gapped at bridge/stairs/quay stair landings) along both dry embankment crests RAIL_W / RAIL_E; `_add_riverside_bench` 8 cast-iron/timber benches; `_add_mooring_bollard` 8 cast-iron bollards near waterline (with collision boxes); 2 new quay staircases at `(7095.9,-6738)` & `(7182.8,-6736)`; extended embankment walls south to z=-6528; `_add_fulda_ship` bespoke 16×4.3 m white/navy passenger vessel at `(7215.4,-6892.4)` yaw -54° with glazed saloon cabin (`THA7WindowAtlasDE`), wheelhouse, mast, funnel, deck rails; `DROP_DUPLICATE_IDS` includes OSM boat polygon `1112226989`.
- **Budget**: Block C capped at 2.200/2.20 MiB via welded cables, 0.78 m picket spacing, `_safe_curb_and_walk` step 2.2 m, lean heritage benches replacing mapkit benches in C, dropped redundant crest curb ribbon; Block A 1.860 MiB, B 1.311 MiB, C 2.200 MiB, D 1.998 MiB.

## Verified Gates (Cycle 4 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 140 entries (4 GLBs + 136 native trees).
- All 4 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0; 0 trees in COVER_WATER cells.
- Score: 8.1/10 (up from 7.3). Remaining Cycle 5 targets: commons_01 foreground parasol alignment, C budget headroom, closer railing pickets, ship placement downstream, SE ground-floor portals, exposure.


## Cycle 5 Geometry Changes (current build_ks_026.py)
- **Drahtbrücke rebuild**: `_build_sandstone_portal_tower` rewritten with true oriented boxes (`_sm_obox_uv`) in bridge (s,v,y) coordinates: outer half-width 2.82 m, pier thickness 2.50 m, true open semicircular arch (`inner_r=1.80 m` -> 3.60 m clear width, spring `dy+3.42`, crown `dy+5.22 m`, total height ~9.5-10 m) built from two rusticated piers + 12-segment pitched voussoir ring + radial spandrels + attic + 3-tier overhanging cornice + parapet/pedestals + coat-of-arms shield tablet/keystone + cast-iron saddles aligned at `v=±1.66`. Textured warm brown sandstone PBR `KS026SandstoneAshlar`/`KS026SandstoneAshlarDark` (`sandstone_blocks_05` tinted (0.76,0.60,0.43)/(0.56,0.44,0.32)).
- **Drahtbrücke approaches & cables**: smooth cosine deck `BR_DECK_KEYS` u=-24..94; unified terrain-hugging fanned cobble aprons on both banks (lateral cross-slope + buried 1.35 m skirts, half-width 3.30 m W / 3.15 m E tapering to 1.36 m) replacing split plank/cobble edge; stray west curb ribbon rerouted along north flank; cables (3-strand, `n_c=36`, radii 0.026/0.038/0.026), vertical hangers (`n_h=26`, 0.048 m, skipping tower masonry & `commons_10` viewpoint) and railings confined strictly to river span `u=3.65..80.85` with carved sandstone cable-anchor blocks at span ends.
- **Global Z-up local axis fix**: `_world_to_local_w(scene,wx,wy,wz) = (wx-ax, -(wz-az), wy-ay)` used in `sm_oriented_bar` (adds height to local `p[2]`) and all bridge/tower/ship/tent/terrace primitives, restoring upright vertical elements across sector.
- **Kulturzelt / Biergarten**: `_add_gravel_terrace` 30x33 m compacted-gravel terrace (`x=7056.5..7086.5, z=-6727..-6694`) terrain-conforming (4 m grid) with buried perimeter skirt & stone edge curb; `_add_kulturzelt` at `(7072.6,-6702.6)` 10.4x6.4 m, eave 3.25 m / peak 5.55 m: curved 3-tier white/cream membrane roof + mast finial, vertical golden-slat walls (`KS026TentSlatGold` over `KS026TentWarm`), bright yellow portal frame with glazed double doors/transom/push bars/banner, flank string-light poles; 13 parasol sets strictly at flanks (`x<=7063.8` / `x>=7080.0`) + 6 foreground picnic tables without parasols.
- **Block split & railings**: Block C split into `ks026_c1_draht_kulturzelt` (anchor 7070,-6675) + `ks026_c2_karlsaue_south` (anchor 7035,-6585); retired `ks026_c_karlsaue_draht.glb` deleted; promenade railing pickets tightened to 0.48 m (C1) / 0.40 m (C2).
- **Fulda ship**: `_add_fulda_ship` moved to `(7200.0,-6886.0)` yaw -42° (L=17.2, B=4.4), all hull points verified inside COVER_WATER==17; keel 135.70/deck 138.55; 3 catenary mooring lines to shore bollards `(7191,-6885.5)`, `(7194.2,-6888.2)`, `(7196.8,-6889.8)` + boarded timber gangway from dry quay `(7190.8,-6886.2)`.
- **Block D portals**: `_emit_shop_portal` for buildings area >= 60 m²: projecting sandstone pilasters/capitals/lintel hood, recessed dark door leaves + glass/transom, kick plates/handles, granite threshold step, shop fascia sign and striped awning.
- **Anchor height**: `_align_anchor_height` set to no-op (0.0 shift) since vertices are already relative to `sc.anchor_y` matching registered `groundAnchor`.

## Verified Gates (Cycle 5 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 135 entries (5 GLBs + 130 native `tree_*_lod1.glb`).
- GLB sizes: A 1.844 MiB (29,592 v), B 1.424 MiB (18,392 v), C1 2.072 MiB (44,558 v), C2 0.819 MiB (16,979 v), D 1.945 MiB (48,254 v) — all <= 2.20 MiB.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees in COVER_WATER==17 cells.
- Score: 8.8/10 (up from 8.1). Cycle 6 targets: warm/brighten sandstone & vault reveal; thicken cable strands slightly for midspan readability; brighten Kulturzelt slat wall color; add tower flank relief; enrich SE rear facades.


## Cycle 6 Geometry Changes (current build_ks_026.py)
- **Drahtbrücke sandstone & vault reveal**: warm/brightened solid sandstone palette — `KS026Sandstone` (0.84,0.67,0.45), `KS026SandstoneDark` (0.64,0.49,0.34), `KS026TabletStone` (0.90,0.77,0.54), new `KS026VaultReveal` (0.82,0.66,0.44) for arch intrados and flank panel fields; textured ashlar tints raised to (1.18,1.04,0.80) / (0.95,0.80,0.60).
- **Drahtbrücke cables**: `STRAND_RAD=(0.040,0.054,0.040)`, `STRAND_OFFS=(-0.085,0,0.085)`; hanger bars 0.064 m; cable saddle shoes widened (`vv=-0.085,0,0.085`); `n_c=36`, `n_h=26`.
- **Drahtbrücke tower flanks**: for both `v=±outer_hw` faces added 3 projecting pilasters (`s=-1.08,0,1.08`, proud 0.14 m) with capitals (cornice_y-0.36..-0.10) and bases (dy+0.35..0.62), recessed blind-arch panelled frame (`s=-0.80..0.80`, `dy+0.55..cornice_y-0.46`) with warm `KS026VaultReveal` field, keystone tablet (`KS026TabletStone`), two horizontal stringcourses, and attic plaque tablet (dy+8.08..8.52).
- **Kulturzelt**: `KS026TentSlatGold` (0.99,0.82,0.27), `KS026TentWarm` (0.99,0.84,0.36), `KS026TentYellow` (1.00,0.85,0.16); denser/wider vertical slats (N face 0.22 m pitch / 0.145 m slat; E/W walls 0.24 m / 0.145 m); south back wall rebuilt as golden-slat drum with cream header, green plinth, timber base & 4 posts.
- **Warm emissive lift**: `_inject_warm_emissive(glb_path, WARM_EMISSIVE_FACTORS)` patches final compacted GLB JSON after `build_and_verify`, adding subtle `emissiveFactor` to `KS026TentSlatGold` (0.92,0.74,0.20), `KS026TentWarm` (0.95,0.78,0.28), `KS026TentYellow` (0.98,0.80,0.14), `KS026Sandstone` (0.26,0.18,0.08), `KS026VaultReveal` (0.30,0.22,0.11), `KS026TabletStone` (0.26,0.20,0.10). Engine `landmarks.cpp` scales static emissive to 10% in daylight and full at dusk; audit only forbids emissive on SpandrelPanelDE/GarageDoorSteelDE.
- **Block ID bug fix & Block D enrichment**: `build_fast_lod2_building` now maps full eid (`ks026_d_sternstr_karlsaue`, etc.) to short block key (`D`, `A/B/C`) before all block-conditional logic! This activated the Cycle 5 D overrides/portals and Cycle 6 additions: D portals on main/secondary faces with pilasters/capitals/lintels/glazed doors/transoms/thresholds/fascia signs/awnings, rear third-face door surrounds, and 4 corner pilaster strips per building (`area>=90`). `_emit_shop_portal` also gained `with_awning`/`with_sign` flags and W() tuple bug fixed.

## Verified Gates (Cycle 6 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 135 entries (5 GLBs + 130 native trees).
- GLB sizes: A 1.871 MiB (30,408 v, 15,116 tris), B 1.436 MiB (18,728 v, 9,504 tris), C1 2.130 MiB (46,670 v, 23,726 tris), C2 0.824 MiB (17,123 v, 8,684 tris), D 2.007 MiB (50,584 v, 25,420 tris) — all <= 2.20 MiB.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees verified in COVER_WATER==17 cells.
- Score: 9.1/10 (up from 8.8). Cycle 7 targets: richer brown-sandstone diffuse; possible 4-strand cable thickness; further Kulturzelt sunlit gold tuning; engine exposure.


## Cycle 7 Geometry Changes (current build_ks_026.py)
- **Drahtbrücke sandstone**: `KS026SandstoneAshlar` tint (1.28,0.94,0.56), `KS026SandstoneAshlarDark` tint (1.02,0.76,0.46); solid palette `KS026Sandstone` (0.88,0.64,0.38), `KS026SandstoneDark` (0.66,0.46,0.28), `KS026TabletStone` (0.93,0.74,0.46), `KS026VaultReveal` (0.85,0.64,0.38); `KS026Sandstone`/`KS026VaultReveal`/`KS026TabletStone` emissiveFactor raised to (0.44,0.29,0.10)/(0.46,0.32,0.13)/(0.42,0.30,0.13).
- **Drahtbrücke cables**: 4-strand cluster `STRAND_OFFS=(-0.12,-0.04,0.04,0.12)`, `STRAND_RAD=(0.034,0.045,0.045,0.034)`; outer strands drop 0.045 m below center strands; saddle shoes updated to 4 per side (`vv=-0.12,-0.04,0.04,0.12`).
- **Kulturzelt**: `KS026TentSlatGold` (1.00,0.84,0.18); slat widths widened to 0.165 m (N face) / 0.160 m (side walls); `WARM_EMISSIVE_FACTORS` raised for tent mats (0.98,0.86,0.22 / 0.99,0.86,0.28 / 1.00,0.86,0.16).
- **Palace & NW wings**: `SandstoneBuffDE` (0.88,0.72,0.50) + emissiveFactor (0.24,0.17,0.08); added `MAT_OVERRIDES` for ancillary NW buildings `0xaDn` (SandstoneBuffDE), `0xaDh` (PlasterOchreDE), `0xaDg` (PlasterRoseDE).
- **Riverbank detail**: embankment walls retraced along dry crest (west 7096.8..7082.6, east 7184.6..7158.2, z=-6742..-6643) with 0.8 m water clearance, added slip-quay wall `(7081.0,-6649)-(7078.8,-6634)` and 3 extra cast-iron mooring bollards `(7092.2,-6704),(7087.0,-6684),(7082.4,-6654)`.

## Verified Gates (Cycle 7 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 135 entries (5 GLBs + 130 native trees).
- GLB sizes: A 1.871 MiB (30,408 v), B 1.436 MiB (18,728 v), C1 2.197 MiB (48,677 v), C2 0.824 MiB (17,123 v), D 2.007 MiB (50,584 v) — all <= 2.20 MiB.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees verified in COVER_WATER==17 cells.
- Score: 9.3/10 (up from 9.1). Cycle 8 targets: C1 budget trim if more detail desired; further Kulturzelt gold tuning; engine exposure; Block D rear facade polish.


## Cycle 8 Geometry Changes (current build_ks_026.py)
- **C1 budget trim**: Drahtbrücke suspension cable stations `n_c: 36 -> 28`, hangers `n_h: 26 -> 22`; `_add_mooring_bollard` reduced from 5 seg-10 cylinders to 4 seg-8 cylinders (base flare, stem, head, cap). C1 dropped 2.197 -> 2.104 MiB (45,916 v, 23,274 tris; BridgeCable tris 4,838 -> 3,942; CastIronDark 2,778 -> 2,244).
- **Kulturzelt gold**: `KS026TentWarm` (1.00,0.82,0.20), `KS026TentYellow` (1.00,0.88,0.14), `KS026TentSlatGold` (1.00,0.86,0.16); `WARM_EMISSIVE_FACTORS` raised: SlatGold (1.00,0.90,0.22), Warm (1.00,0.88,0.26), Yellow (1.00,0.90,0.16).
- **Engine exposure palette**: `PlasterOchreDE` (0.90,0.76,0.46), `PlasterSageDE` (0.76,0.80,0.70), `PlasterRoseDE` (0.86,0.70,0.64), `PlasterSlateBlueDE` (0.64,0.72,0.78), `ConcreteLightDE` (0.80,0.80,0.77).
- **Block D rear/secondary facades**: `_embellish_building` D branch now adds recessed door surrounds to rear 3rd & 4th faces (`area >= 45`), corner pilasters `area >= 80`, and for `floors >= 3 and area >= 110` mid-floor stringcourse bands at 2nd/4th floor lines plus louvered timber shutter boxes (`KS026TentGreen`/`KS026TentWood`) flanking rear windows on floors 1..4. D 2.007 -> 2.126 MiB (44,798 v).

## Verified Gates (Cycle 8 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 135 entries (5 GLBs + 130 native trees).
- GLB sizes: A 1.871 MiB (30,408 v), B 1.425 MiB (18,437 v), C1 2.104 MiB (45,916 v), C2 0.824 MiB (17,123 v), D 2.126 MiB (44,798 v) — all <= 2.20 MiB.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees verified in COVER_WATER==17 cells.
- Score: 9.4/10 (up from 9.3). Cycle 9 targets: stronger Kulturzelt sunlit gold (C1 headroom 0.096 MiB), warmer brown-sandstone Drahtbrücke tower diffuse/emissive, optional cable legibility restoration, residual Block D rear polish.


## Cycle 9 Geometry Changes (current build_ks_026.py)
- **Kulturzelt gold**: `KS026TentSlatGold` (1.00,0.74,0.05), `KS026TentWarm` (1.00,0.78,0.10), `KS026TentYellow` (1.00,0.82,0.06); `WARM_EMISSIVE_FACTORS` raised (SlatGold 2.20,1.56,0.24; Warm 2.30,1.66,0.26; Yellow 2.20,1.58,0.18). Door glass panes changed from `THA7WindowAtlasDE` to reflective `KS026CanopyGlass`.
- **Drahtbrücke sandstone**: `KS026Sandstone` (0.82,0.52,0.24), `KS026SandstoneDark` (0.52,0.31,0.13), `KS026TabletStone` (0.88,0.62,0.30), `KS026VaultReveal` (0.80,0.52,0.25); ashlar tints (1.26,0.88,0.52)/(1.00,0.70,0.40); emissiveFactor added for `KS026SandstoneAshlar` (1.34,0.82,0.34), `KS026SandstoneAshlarDark` (0.98,0.58,0.22), solid stone factors raised.
- **Cables**: n_c=32, n_h=24, STRAND_OFFS=(-0.125,-0.042,0.042,0.125), STRAND_RAD=(0.040,0.050,0.050,0.040), hangers 0.072 m, saddles aligned.
- **Block D**: rear secondary narrow door surrounds (rear L>=12 m), wrought-iron Juliet balconies (clearance-checked) floors 1-3, stringcourses at 2/3/4 floor lines (area>=85), +1 chimney on large D roofs, flat-roof penthouses on D >=90 m2. D 2.126 -> 2.013 MiB (50,788 v, 24 trees).

## Verified Gates (Cycle 9 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 136 entries (5 GLBs + 131 native trees).
- GLB sizes: A 1.871 MiB (30,408 v), B 1.425 MiB (18,437 v), C1 2.135 MiB (46,860 v), C2 0.824 MiB (17,123 v), D 2.013 MiB (50,788 v) — all <= 2.20 MiB.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0, bad_emissive=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees.
- Score: 9.5/10 (up from 9.4). Cycle 10 targets: warm glowing glazing behind Kulturzelt doors; C1 budget check; mild D rear polish if room; preserve all gates.


## Cycle 10 Geometry Changes (current build_ks_026.py)
- **Kulturzelt warm door glazing**: added `KS026DoorGlowGlass` (0.96, 0.66, 0.08; rough 0.14, metal 0.18, spec 0.55) with `WARM_EMISSIVE_FACTORS` entry `(1.52, 1.02, 0.14)`; replaced cool sky-grey `KS026CanopyGlass` on both double-door leaves and added a warm yellow `KS026TentYellow` interior vestibule backing panel (`wall_v + 0.30..0.40`) in front of the existing `KS026TentWarm` backing. Doors now read as warm illuminated golden interior glazing consistent with the sunlit golden-slat walls.
- **Drahtbrücke sharp within C1 budget**: preserved Cycle 9 warm brown-sandstone ashlar portals/vault reveals and 4-strand cables (`n_c=32`, `n_h=24`, thicker outer/inner strands, 0.072 m hangers); C1 = 2.1359 MiB (46,884 v, 50 mats), 0.064 MiB below the 2.20 MiB self-cap.
- **Block D rear facade polish**: Cycle 9 improvements (Juliet balconies, flanking rear door surrounds, 2nd/3rd/4th stringcourses, chimneys, flat-roof penthouses) verified intact at 2.0125 MiB (50,788 v, 1,276 comps, 24 trees), 0 road hits, 0 levitation, 0 warnings.

## Verified Gates (Cycle 10 audit)
- `audit_kassel_sector.py` PASS, errors=[], warnings=[]. 136 entries (5 GLBs + 131 native trees).
- GLB sizes: A 1.871 MiB (30,408 v), B 1.385 MiB (17,223 v), C1 2.136 MiB (46,884 v), C2 0.824 MiB (17,123 v), D 2.013 MiB (50,788 v) — all <= 2.20 MiB self-cap.
- All 5 GLBs: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, baked_trees=0, progressive_jpeg=0, webp=0, draco=0, bad_emissive=0.
- Global: mask_overlaps=0, baunatal_redzone_overlaps=0, sacred_THA=6/6 intact, tree_close_outside=0, dup_ids=[], 0 wet trees.
- Score: 9.6/10. Ready for QA graduation sign-off (`READY_FOR_QA_GRADUATION`).

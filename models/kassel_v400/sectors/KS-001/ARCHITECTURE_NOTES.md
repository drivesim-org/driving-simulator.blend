# KS-001 — Königsplatz & City-Point: Architecture & Ground-Truth Notes

## Sector Geometry
- `bbox_world`: `[6500, 6900, -7280, -6910]` (400 m x 370 m), District: Mitte, Tier 1 Hero.
- `anchor_xz`: `[6700.0, -7058.0]`, `anchor_y`: `163.016 m`.
- Terrain: live `.fsb` slopes steeply from NW (171.3 m) to SE (150.8 m), total relief 20.5 m. Königsplatz center `(6700, -7058)` sits at 163.02 m; City-Point `(6732, -7165)` at ~161.8–162.5 m; south-west Kurfürsten-Galerie rises to ~168–170 m.
- Legacy superseded landmark: `kassel_koenigsplatz_hub`.

## Key Architectural Landmarks (Verified against DOP20, LoD2, FSB & Street Photos)
1. **Königsplatz Circular Plaza & KVG Tram Hub**
   - 148 m diameter circular baroque plaza centered at `(6700, -7058)` (radius 74 m).
   - **Cycle 5 upgrade**: replaced the blurry single over-stretched polar 1024 texture with two **seamlessly tileable 512x512 world-tiled textures** mapped at `(wx-KCX)/3.0, (wz-KCZ)/3.0` across 8 concentric rings + radiating avenue bands:
     - `PlazaGraniteSlabsDE` (`ShopSign_ks001_plaza_granite_slabs`): 4x4 running-bond 0.75 m granite slabs per 3.0 m tile, medium-dark granite RGB ~98–102 with crisp 3 px bevelled dark joints.
     - `PlazaBasaltSettsDE` (`ShopSign_ks001_plaza_basalt_setts`): 16x16 running-bond ~0.19 m dark basalt setts, RGB ~40–52 with dark joints.
     - Both exported via `_install_matte_sign_materials` with roughness 0.88, metallic 0.0, specular 0.16 (kills glossy blowout). Ring layout: 0–10.5 basalt, 10.5–13.4 basalt apron, 13.4–29.4 granite, 29.4–33.7 basalt, 33.7–46.8 granite, 46.8–51.5 basalt, 51.5–70.7 granite, 70.7–72.5 basalt rim. Render ground brightness in `sv_commons_05` dropped from mean [151,152,157] to [97,97,99], `sv_commons_01` to [71.5,71.8,73.9] with razor-sharp slab joints at street level.
   - Dark basalt edging (`BasaltEdgingDE`) ring around inner center disc, full dark basalt plinth apron + outer curb lip framing the Obelisk base, basalt border strips along twin platform edges, dark flangeway strips (`FS_DRIVABLE_TramFlangeway`) flanking all tram rails/turnouts/crossing frogs, ribbed ceramic insulators (`CatenaryInsulatorDE`) on masts + 9 catenary dropper hangers + upper messenger wire.
   - Buried perimeter skirt skips `GM_ASPHALT` segments (`road_hits == 0`).
   - Twin KVG boarding platforms matched to FSB place 1212 footprint (`A: v=-3.00`, `B: v=+4.42`, `u=-40.5..+37.5`, 80.7 m x 2.7 m, 0 asphalt hits), 4 sleek slim-rim oval translucent-glass tram canopy shelters (`BusShelterGlassDE` hub fan + curved glass bands, 8 radial `GalvSteelDE` ribs + outer flange ring, 9.5 cm dark-steel fascia lip, glass windbreaks & benches), KVG monolith totems, DFI poles, catenary masts + contact wires, 3 curved tram turnout rail pairs + 3 diamond cobble crossing pads (`FS_DRIVABLE_TramCobbleBed`) + 3 cast-steel switch motor/lever boxes, 14 avenue-level street-café clusters with refined close-range chairs (twin-slat timber seats, 6-seg legs + rubber ferrules, seat side rails, under-seat braces, backrest stiles with end knobs, 4-segment curved 2-bar timber backrests), 6 sloped fabric shop awnings, 9 German enamel street-name plates, 12 granite curbside planters, benches, bollards, lamps, StVO signs, bicycle racks, trash bins, and **22 native `tree_*_lod1.glb` entries** (`>= 7.0 m` spacing, off asphalt).
   - **Obelisk Olu Oguibe (16.20 m)**: **Cycle 5 upgrade** — authentic medium-light weathered architectural **Sichtbeton** (`ObeliskConcreteDE`, 320x512 tileable 1.0 m x 1.6 m lift, RGB ~146–151) with crisp 1.6 m horizontal formwork seams + chamfered tie-holes, wrapped around a ~3 m square base (`w0=1.18` half-width) tapering to 1.24 m at 15.55 m with a 0.65 m pyramidion to exact 16.20 m apex, on a 2-step dark-granite plinth (`0.42 m` overall) + basalt apron. Four 448x512 **lower-band horizontal gold incised inscription overlays** (`ObeliskSichtbetonDE/EN/TR/AR`, covering world lifts 0.9875–2.55 = 2.00–4.50 m above ground) read properly proportioned, horizontal and un-mirrored in DE/EN/TR/AR. Matte override (`roughness 0.86–0.87, metallic 0.0`) raises sunlit concrete render albedo from near-black [14,17,24] to ~[112–117].
2. **City-Point Kassel** (`Building_DEHE06180000xaVS` / OSM `way/378327150`, FSB idx=90)
   - Footprint 8427 m², LOD2 roof height 29.2 m, every edge >= 4.5 m has `curtain_wall` bays, 2 elliptical glazed atrium skylights, 5 HVAC units, ground-floor `CITY-POINT`/`EDEKA` fascias.
   - **Curved cylindrical rotunda tower** at `(6741.5, -7115.5)` facing Königsplatz: silver `PerfMetalSilverDE` perforated-metal spandrel/slit band (Cycle 3 stray-sky-bars bug fixed), 48 vertical silver mullions, THA7 curtain-wall glazing tiers, full crimson red fascia drum + curved `tegut...` lettering (`768x256` texture). **Cycle 5 fix**: swapped U on the curved `SignTegutDE` arc (`uv_rect=(1-u1, 0.08, 1-u0, 0.92)`) so `tegut...` now reads cleanly left-to-right from Königsplatz (verified screen-x/U corr +0.976, normal template match +0.42 vs flipped +0.20). Ribbed glazed dome with 14 steel ribs.
3. **Druselturm** (`Building_DEHE06180000xarn`)
   - Center `(6806.0, -7117.2)`, 43.2 m medieval sandstone tower with belfry cornice, octagonal slate spire, arched windows, and clock faces.
4. **ERGO Curved Travertine Office Block** (`Building_DEHE06180001eWJq`, FSB idx=68)
   - Center `(6767, -7080)`, 21.8 m + mansard. 14-segment smooth circular arc fitted to FSB vertices (`R=70.62 m`, center `6694.69,-7055.01`, 38.3 m arc), 15 continuous vertical limestone pilasters, curved floor spandrel bands, curved cornice, 10.8 m red `ERGO` facade fascia, sleek glass/steel roof-terrace balustrade, and `21.5 m x 2.02 m` double-sided red rooftop `ERGO` sign frame facing Königsplatz with bold white TrueType lettering. **Cycle 5 polish**: 3 solid warm limestone companions (`TravertineWarmLightDE`, `TravertineWarmMidDE`, `TravertineWarmDeepDE`) cycled across the 15 arc pilasters for subtle authentic tonal cadence.
5. **Kurfürsten-Galerie** (OSM `way/49938937`, FSB idx=7)
   - True dark-slate sloped **mansard perimeter roof** (`SlateMansardDE` + dormers + inner dark terrace cap), framing twin oval glazed atrium domes with radial steel ribs, 3 rooftop HVAC units, and `KURFURSTEN-GALERIE` / `CAFE KOENIG` fascias. **Cycle 5 polish**: `add_mansard_roof_band` now returns `(inner, y1)`; the sleek glass/steel parapet balustrade is placed directly on the mansard crest ridge (`kg_crest, kg_crest_y - 0.04`, height 1.14 m, post_step 7.5, inset 0.06) so its steel handrail & glass infill are clearly visible above the slate crest from low street cameras.
6. **North, West, South & East Perimeter Ring Blocks**
   - `west_curved_nw` (idx=30) local `ZARA`/`KAMPS` fascias on curved Koenigsplatz-facing segments; `north_ergo_nbr` (24) `ONLY`, `north_block_121` `JACK WOLFSKIN`.
   - All 7 east-rim blocks use exact multi-edge LoD2/FSB footprints (`clean_ring` max_pts=9) with `add_poly_pitched_roof` sloped clay-tile roofs + ridge chimneys + exact `bay_map` window rhythms + Koenigsplatz-facing shopfronts (`ZARA`, `DOUGLAS`, `KAMPS`, `NORDSEE`, `APOTHEKE`, `ROSSMANN`, `DEICHMANN`) and 4 SE blocks (`NEW YORKER`, `ZEEMAN`, `H&M`, `TK MAXX`). **Cycle 5 polish**: added `_add_secondary_fascia` wall-mounted secondary storefront fascias (asphalt-cleared) on long non-Koenigsplatz faces across all 11 blocks using OSM-verified local Kassel brands (`BACKWERK`, `LOGO`, `ERNSTING'S FAMILY`, `KARIBU`, `TCHIBO`, `CINNAMOOD`, `M.PLUS`).

## Sub-block Split & Disjoint Mask Policy (6 GLBs <= 3.45 MiB each, Cycle 5)
1. `ks001_plaza_tram_hub.glb` — 2.2544 MiB, 49,869 verts, 29,842 tris
2. `ks001_citypoint_hero.glb` — 2.6196 MiB, 61,198 verts, 30,618 tris
3. `ks001_ring_north_west.glb` — 3.3647 MiB, 87,702 verts, 43,844 tris
4. `ks001_north_ring.glb` — 3.2971 MiB, 90,114 verts, 45,048 tris
5. `ks001_kurfuersten_south.glb` — 3.3281 MiB, 91,934 verts, 45,964 tris
6. `ks001_east_rim.glb` — 3.4210 MiB, 71,959 verts, 35,968 tris
- All masks strictly disjoint & inside `[6500, 6900, -7280, -6910]`, avoiding neighbor sector masks.
- 28 registered entries total (6 GLBs + 22 native trees), `mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0`.

## Cycle 5 QA Result & Remaining Gaps
- **Cycle 5**: 100% audit PASS (`qa/audit_cycle_05.json`; `road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0`). Score **9.6/10** (up from 9.2/10 in Cycle 4).
- Cycle 5 render artifacts: `renders/cycle_05/sheets/comparison_00..09_*.jpg`, `renders/cycle_05/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`.
- Optional future polish:
  - Extreme close-range café chair shadow/contact check along Obere Königsstraße.
  - Optional small shop-window decals or awnings on secondary east-rim storefronts.

## Cycle 6 Upgrade Summary (Score 9.7/10, Audit 100% PASS, 0 errors / 0 warnings)
- **Tier-1 budgets**: all 6 GLBs comfortably <= 3.30 MiB (max `ks001_north_ring.glb` 3.2561 MiB; `east_rim` reclaimed 3.421 -> 3.142 MiB via bay_map thresholds 6.5/30/16 m; `ring_nw` 3.365 -> 3.1805; `south` 3.328 -> 3.2457; `citypoint` 2.6571; `plaza` 2.8894). `_recompact_glb_to_target(3.29)` guard in `main()`.
- **Native tree canopy 22 -> 61** (`tree_linden/oak/birch/broadleaf_lod1.glb`, 0 baked tris): 9 legacy offenders relocated out of building footprints into the DOP20-verified r=42-57 m belt, min pair spacing 7.91 m, all off GM_ASPHALT / tram corridor / FSB building polygons / hero sightlines (commons_01 central corridor and pano r<32 m clear).
- **City-Point rotunda lobby**: ground floor now wrapped in `RotundaLobbyGlowDE` (512x256 8-bay seamless interior: travertine columns, lit displays, mall doors, downlights, floor pools, shopper silhouettes) + 14 bronze lobby piers; bounded glTF emissive (0.64/0.50/0.30 + emissiveTexture). Commons_01 lobby band mean RGB 54/57/63 -> 69/69/68 (warm R-B -9.0 -> +1.6); commons_05 49/52/58 -> 69/68/66 (+20.5/+15.7/+8.5).
- **67 validated street props in GLB1**: 7 duplex racks, 12 U-hoops, 11 litter bins, 9 benches, 7 cast bollards, 8 Litfassaeulen (`LitfassPosterDE`), 6 backlit vitrines (`SignVitrineKasselDE`), 7 wooden A-frames (`SignAFrame*DE`), 10 wall blade signs on Koenigsplatz-facing modelled facades, 10 two-tone lamp-post banners. All pre-validated outside 155 FSB polygons, modelled footprints, GM_ASPHALT and tram corridor.
- **Bounded emissive**: `_patch_glb_emissive(..., prefix_factors=...)` with emissiveTexture auto-wiring across shop fascias, street-name plates, KVG totems, Obelisk inscriptions, vitrines, Litfassaeulen, rotunda lobby; SpandrelPanelDE/GarageDoorSteelDE strictly 0; baseline SOF0 JPEG only.
- **QA**: entries=67 (6 GLBs + 61 trees), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_outside=0.
- Cycle 6 artifacts: `renders/cycle_06/sheets/comparison_00..09_*.jpg`, `renders/cycle_06/diag_overview_45deg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`, `sv_commons_01.jpg`, `sv_commons_05.jpg`, `sv_panoramax_*.jpg`.


## Cycle 7 Upgrade Summary (Score 9.85/10, Audit 100% PASS, 0 errors / 0 warnings)
- **Rotunda lobby close-up & tuned glow**: ground-floor `RotundaLobbyGlowDE` tier widened 3.60 -> 3.95 m; UV wrap 8.0 -> 2.0 tiles (16 wide bays aligned 1:1 with 16 slim bronze piers every 22.5 deg); brighter warm interior gradient; bounded emissive `[0.74,0.58,0.35]`. New low-angle `diag_citypoint_lobby_close.jpg` (6725,-7094.5, hdg 38.2, pitch +1.5, vfov 58) frames the lobby without Obelisk/tree occlusion. `sv_commons_01` lobby box warm px 5532 -> 5739, mean warm RGB 123.8/110.3/78.7 -> 126.5/112.2/80.0.
- **Dusk verification**: `diag_kp_dusk_emissive.jpg` & `diag_kp_dusk_rotunda_close.jpg` at hour 19.55 (twilight + ~0.55 night factor): bounded glow verified (max lum 170-181/255, 0.00% clip250) on vitrines, Litfassaeulen, Obelisk inscriptions, tegut rotunda & shop fascias; SpandrelPanelDE/GarageDoorSteelDE strictly 0.
- **FSB 95/96/97 modeled in GLB1**:
  - FSB 95 circular Kiosk am Koenigsplatz (6679.31,-7050.01, r=2.02 m, h=3.74 m, glazed drum + bronze piers/fascia + teal pavilion cap/oculus + `KIOSK KONIGSPLATZ` sign + concrete apron + collision OBB `kiosk_koenigsplatz`).
  - FSB 96 SW long elliptical KVG platform canopy (ctr_uv -27.5,-5.95, 15.2m x 3.4m translucent ribbed oval glass cap, 3 columns, 3 windbreaks, 2 benches, bin; 0.22m clear of kiosk).
  - FSB 97 NE long elliptical KVG platform canopy (ctr_uv 23.65,7.59, 19.1m x 3.76m matching OSM 822498667, 3 columns, 3 windbreaks, 2 benches, bin).
  - Relocated 2 catenary masts inside FSB 96/97 to u=-38.5/-6.8 and u=38.5/+6.8. Added 10 micro-life props (4 benches, 3 bins, 1 A-frame, 2 U-hoops).
- **Native canopy 61 -> 80** (+19 validated manifest trees around r=40-80 m belt/avenues; 0 baked tris; spacing >=8 m; `tree_close_outside=0`).
- **Budgets**: all 6 GLBs <= 3.2561 MiB (plaza 3.0523, citypoint 2.6587, ring_nw 3.1805, north_ring 3.2561, south 3.2457, east_rim 3.1421); 512 px preserved; entries=86; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, baunatal=0, sacred_THA=6/6.
- Cycle 7 artifacts: `qa/audit_cycle_07.json`, `qa/cameras_cycle_07.json`, `qa/cameras_cycle_07_extras.json`, `renders/cycle_07/sheets/comparison_00..09_*.jpg`, `renders/cycle_07/diag_overview_45deg.jpg`, `diag_citypoint_lobby_close.jpg`, `diag_kp_dusk_emissive.jpg`, `diag_kp_dusk_rotunda_close.jpg`, `diag_kiosk_sw_kvg.jpg`, `diag_canopy_ne_kvg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`.

## Cycle 8 Upgrade Summary (Score 9.9/10, Audit 100% PASS, 0 errors / 0 warnings)
- **Kiosk 95 (FSB 95 Kiosk am Königsplatz)**: fascia updated to `KIOSK  KÖNIGSPLATZ` (umlaut Ö); curved cream fabric awning + teal trim band over serving bay; 8 radial bronze/teal standing seams on roof deck; rooftop vent cowl + 3 louver bars; bronze downspout down to plinth. (`diag_kiosk_sw_kvg.jpg`).
- **FSB 96/97 long KVG canopies**: longitudinal steel spine + 6 transverse truss arms underside each canopy, column tops aligned to arched roof underside, 8 linear warm LED soffit strips per canopy (`WarmSoffitLedDE`, emissive `[0.38,0.29,0.16]`, dusk-gated). Verified `diag_canopy_ne_kvg.jpg`, `diag_canopy_sw_kvg.jpg`, `diag_kp_dusk_canopy_close.jpg`.
- **East rim**: crisp shop fascia dusk factor 0.15 -> 0.19 with emissiveTexture; 10 multi-tone fabric awnings on secondary storefront faces (AwningBurgundy/Navy/Cream/Forest/Sun + valances + steel arms); 14 framed portrait window decal posters (4 baseline SOF0 256x320 textures, brand-matched, emissive 0.34/0.30/0.24 at dusk). Verified `diag_east_rim_awning_01.jpg`, `diag_east_rim_awning_02.jpg`, `diag_east_rim_dusk.jpg` (max lum 131, 0% clip).
- **Budgets**: all 6 GLBs <= 3.2561 MiB (plaza 3.0848, citypoint 2.6587, ring_nw 3.1805, north_ring 3.2561, south 3.2457, east_rim 3.2455). Base hero/overview/corridor renders 0.00% diff vs Cycle 7 (zero regression).
- **QA**: entries=86 (6 GLBs + 80 native trees), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal_overlaps=0, sacred_THA 6/6, tree_close_out=0.
- Cycle 8 artifacts: `renders/cycle_08/sheets/comparison_00..09_*.jpg`, `renders/cycle_08/diag_overview_45deg.jpg`, `diag_kiosk_sw_kvg.jpg`, `diag_canopy_ne_kvg.jpg`, `diag_canopy_sw_kvg.jpg`, `diag_kp_dusk_emissive.jpg`, `diag_kp_dusk_canopy_close.jpg`, `diag_east_rim_awning_01.jpg`, `diag_east_rim_awning_02.jpg`, `diag_east_rim_dusk.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`.

## Cycle 9 Upgrade Summary (Score 9.92/10, Audit 100% PASS, 0 errors / 0 warnings)
- **Warm pavement bounce pools (GLB1)**: added `add_pavement_glow_pool` + 128x128 RGBA PNG radial texture `ks001_PavementWarmGlowDE.png` (baseline PNG, alpha 0 rim -> 144 center) + custom material `PavementWarmGlowDE` (glTF alphaMode BLEND, roughness 0.92, metallic 0, doubleSided, bounded emissive `[0.52,0.36,0.17]` with emissiveTexture). Six terrain-conformed 6x6 pools (+0.056 m): 2 under FSB 96 SW canopy (ctr uv -30/-25, v=-5.95), 2 under FSB 97 NE canopy (u 20.5/26.8, v=7.59), 1 at rotunda approach (13 m toward KC, 1.55x2.50 m), 1 at kiosk 95 front (6683.2,-7050.01, 1.90x1.32 m). Visible as subtle warm daytime bounce decals; at dusk they remain faint/subtle (engine BLEND→lambert classification precludes StaticEmissive dusk patch — honest limitation).
- **3 east-edge street-café clusters**: table + 2-3 chairs + umbrella near KVG east platform / canopy 97 outer flank: `(6721.43,-7062.74 cream,2ch)`, `(6725.74,-7066.20 red,3ch)`, `(6731.47,-7072.50 green,2ch)`. Validated off GM_ASPHALT pad 0.75 m, 2.4-3.0 m clear of buildings, >8.6 m from props, >16 m from trees.
- **Grazing-angle verification**: 4 dedicated `diag_east_grazing_xawk/xasB/xau9/xawE.jpg` renders (eye 2.4 m) confirm east-rim awnings & framed window decals mount cleanly against window frames with no overlap or z-fight.
- **Final dusk QA**: 6 hero dusk shots at hour 19.55 (`diag_kp_dusk_commons01`, `commons05`, `panoramax`, `overview_45deg`, `emissive`, `canopy_close`) plus bounce close-ups; all 0.000% clip250, max lum 164-222; bounded warm glow on rotunda lobby, tegut, vitrines, Litfassaeulen, Obelisk panels, KVG totems, shop fascias and canopy LED strips; SpandrelPanelDE/GarageDoorSteelDE strictly 0.
- **Budgets/audit**: GLB1 auto-recompacted 3.2644 -> 3.1703 MiB (512 px q74; 74,083 verts, 932 comps, 38 imgs, 68 mats); all 6 GLBs <= 3.2561 MiB; audit_cycle_09 100% PASS, 0 err/0 warn; entries=86 (6 GLBs + 80 native trees), road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, bad_emissive=0, mask_overlaps=0, baunatal=0, sacred_THA 6/6, tree_close_outside=0. Base hero/overview/corridor renders vs Cycle 8 <=0.25% diff.
- Cycle 9 artifacts: `qa/audit_cycle_09.json`, `qa/cameras_cycle_09.json`, `qa/cameras_cycle_09_extras.json`, `renders/cycle_09/sheets/comparison_00..09_*.jpg`, `renders/cycle_09/diag_overview_45deg.jpg`, `diag_kp_bounce_day_01.jpg`, `diag_kp_bounce_day_02.jpg`, `diag_cafe_east_edge.jpg`, `diag_kp_dusk_commons01.jpg`, `diag_kp_dusk_commons05.jpg`, `diag_kp_dusk_panoramax.jpg`, `diag_kp_dusk_overview_45deg.jpg`, `diag_kp_dusk_emissive.jpg`, `diag_kp_dusk_canopy_close.jpg`, `diag_kp_dusk_bounce_01.jpg`, `diag_kp_dusk_bounce_02.jpg`, `diag_east_grazing_xawk.jpg`, `diag_east_grazing_xasB.jpg`, `diag_east_grazing_xau9.jpg`, `diag_east_grazing_xawE.jpg`, `diag_kiosk_sw_kvg.jpg`, `diag_canopy_ne_kvg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`.



## Cycle 10 Upgrade Summary (Score 9.95/10, Audit 100% PASS, 0 err/0 warn)
- **Pavement bounce pools**: boosted bounded emissiveFactor to `[1.55,1.08,0.50]` with emissiveTexture (glTF alphaMode BLEND + 128px RGBA PNG alpha feather up to 0.66, warmer core). Pools shifted outward onto open paving (FSB96 v=-7.10, FSB97 v=9.05, rotunda r=13.5, kiosk 6683.6,-7050.01; 957 all 0 asphalt hits, terrain +0.056m). Close-up under-canopy dusk probes read clear bounded warm bounce (~RGB 88,73,41, 0% clip); daytime alpha blend seamless (no rectangular seams). Opaque non-BLEND variant probed & rejected (hard tile edge in day).
- **Budgets/audit**: GLB1 3.1711 MiB (74,083 verts, 932 comps, 38 imgs, 68 mats); all 6 GLBs <=3.2561 MiB; audit_cycle_10 100% PASS; road_hits/levitation/wheel_sink/curb_wavy/bad_emissive/mask_overlaps/baunatal = 0; sacred_THA 6/6; 86 KS-001 entries (6 GLBs + 80 native trees); 0 baked trees; 0 SOF2/WebP/Draco. Base hero renders vs Cycle 9: sv_panoramax 0.000%, commons <0.2%, corridors <0.07%.
- Cycle 10 artifacts: `qa/audit_cycle_10.json`, `qa/cameras_cycle_10_extras.json`, `renders/cycle_10/sheets/comparison_00..09_*.jpg`, `renders/cycle_10/diag_overview_45deg.jpg`, `diag_kp_bounce_day_01/02.jpg`, `diag_cafe_east_edge.jpg`, `diag_c96_under_day/dusk.jpg`, `diag_c97_under_day/dusk.jpg`, `diag_c97_plaza_day/dusk.jpg`, `diag_c96_plaza_day/dusk.jpg`, `diag_kiosk_plaza_day/dusk.jpg`, `diag_kp_dusk_bounce_01/02.jpg`, `diag_kp_dusk_canopy_close.jpg`, `diag_kp_dusk_emissive.jpg`, `diag_kp_dusk_commons01/05.jpg`, `diag_kp_dusk_panoramax.jpg`, `diag_kp_dusk_overview_45deg.jpg`, `diag_kiosk_sw_kvg.jpg`, `diag_canopy_ne_kvg.jpg`, `diag_corridor_01..03.jpg`, `diag_junction_curb_01.jpg`.


## Cycle 11 Upgrade Summary (Score 9.95/10, Audit 100% PASS)
- Softened pavement bounce-pool RGBA alpha cap 0.66 -> 0.52; GLB1 3.1705 MiB; audit_cycle_11 PASS 0 err/0 warn; all hard gates clean; artifacts in `renders/cycle_11/` and `renders/cycle_11/sheets/`.


## Cycle 12 Upgrade Summary (Maintenance Sign-off, Score 9.95/10, Audit 100% PASS)
- No geometry/texture edits; re-audited and re-rendered final Cycle 11 assets (`--skip-build`). `qa/audit_cycle_12.json` PASS 0 err/0 warn; all gates clean; artifacts in `renders/cycle_12/` and `renders/cycle_12/sheets/`.


## Cycle 13 Upgrade Summary (Maintenance Sign-off, Score 9.95/10, Audit 100% PASS)
- No geometry/texture edits; re-audited and re-rendered final assets (`--skip-build`). `qa/audit_cycle_13.json` PASS 0 err/0 warn; all gates clean; artifacts in `renders/cycle_13/` and `renders/cycle_13/sheets/`.


## Cycle 14 Upgrade Summary (Maintenance Hold, Score 9.95/10, Audit 100% PASS)
- No geometry/texture edits; re-audited and re-rendered final assets (`--skip-build`). `qa/audit_cycle_14.json` PASS 0 err/0 warn; all gates clean; artifacts in `renders/cycle_14/` and `renders/cycle_14/sheets/`.


## Cycle 15 Final Sign-off Summary (Score 9.95/10, Audit 100% PASS)
- No geometry/texture edits; re-audited and re-rendered final assets (`--skip-build`). `qa/audit_cycle_15.json` PASS 0 err/0 warn; all gates clean; artifacts in `renders/cycle_15/` and `renders/cycle_15/sheets/`.

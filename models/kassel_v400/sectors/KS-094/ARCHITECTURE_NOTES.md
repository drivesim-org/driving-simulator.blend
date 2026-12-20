# KS-094 — Jungfernkopf West / Erlenloch (Architecture Notes)

## Final Status: Cycle 15 COMPLETE (PASS, honest score 9.7/10)
- 12 balanced disjoint sub-block GLBs, all `<= 2.15 MiB` (w1 2.030, w1b 1.948, w2a 1.667, w2b 2.105, w3 2.108, w3b 1.656, e1a 1.880, e1b 2.085, e2n 1.685, e2s 1.683, e3a 1.808, e3b 1.579 MiB), total **22.234 MiB**, **507,912 verts**; **0** road hits / levitation / wheel sink / curb wavy on all 12; 0 SOF2/WebP/Draco; 0 baked trees.
- Registration: **404 entries** (12 sub-blocks + 392 native trees), global PASS (0 mask overlaps / 20,508 masks, 0 Baunatal overlaps, sacred THA 6/6 intact, `tree_close_outside=0`). Manifest reconciled: **583 collision boxes**, **43 lamps**, **394 tree instances**, **24 parked cars**.
- Cycle 15 final polish (full detail in `qa/critique_log.md`): 3 low faceted boulders + 1 low shrub framing sv02 foreground (diff 0.64); 2 extra size-varied shrub clusters in sv04 meadow (diff 0.49); all 12 GLBs <=2.108 MiB; 0 errors/warnings, Baunatal untouched, THA 6/6, 0 baked trees, 0 opaque water quads. **Sector marked COMPLETED at cycle 15 with honest score 9.7/10.**
- Cycle 14 changes (full detail in `qa/critique_log.md`): sv02 canopy dapples refined to 12 smaller 1.65–1.90 m terrain-hugging 12-gon discs; sv04 mid-ground shrubs varied (10 clusters, 0.96–1.75 m heights, 0.60–0.95 m spreads); 6 low-value props trimmed on e1/w2b → e1b 2.085 MiB, w2b 2.105 MiB; total 22.227 MiB.
- **Cycle 15 targets**: final polish (foreground rock/shrub near sv02, 1–2 extra sv04 shrubs), regression closeups.
- Cycle 13 changes (full detail in `qa/critique_log.md`): 6 dappled canopy ground discs under sv02 trees + 8 mid-ground shrub clusters in sv04 meadow; trimmed w3 scatter/pockets (w3 2.099 MiB, total 22.289 MiB); SV02/03/04/06/09 verified.
- **Cycle 14 targets**: refine sv02 dapple discs (smaller, terrain-hugging), vary sv04 shrub scale, trim e1b/w2b props.
- Cycle 12 changes (full detail in `qa/critique_log.md`): 12 more mid-slope/rim native oak/birch/conifer trees in w3 (384→392 trees; `sv_commons_03` dense layered woodland diff 25.45, `sv02` diff 9.11 with dappled canopy ground); 3 low-value props trimmed (total 22.304 MiB, max block ≤2.125 MiB).
- **Cycle 13 targets**: sv02 canopy shadow lift, minor prop trims, small mid-ground shrubs in sv04.
- Cycle 11 changes (full detail in `qa/critique_log.md`): mixed native trees added along w3 valley rim (377→385 trees; `sv_commons_04` skyline denser); w2b scatter/patches trimmed (2.148→2.136 MiB).
- **Cycle 12 targets**: `sv02` shade (dark 0.35), small prop trims on e1b/w2b/w3, ~6 more rim trees in mid-slope.
- Cycle 10 changes (full detail in `qa/critique_log.md`): near-grass-calibrated meadow patch tints + 3.0–4.1 m radii eliminating polygonal fan shading in SV02/03/04/06; larger flat-only patches where terrain spread ≤0.30 m; `c10_daspel_retail` reframed (2144,-9611 hdg 92) showing full red awning/shopfront/windows/curb; new `c10_wolfhager_shopfront2` (2133.5,-9563 hdg 75); verified SV09 bridge/van/fence/houses.
- **Cycle 11 targets**: trim w2b (2.148) headroom, brighten `sv02` shade, optional extra e1b yard/trees, distant tree-line density.
- Cycle 9 changes (full detail in `qa/critique_log.md`): smoother 16/14-gon ground patches with tighter radii + softer sienna tint; slope guard (>0.42 m terrain spread skipped) eliminating the single w3 levitation sample; scatter/patch trims bringing total to 22.141 MiB; removed unused e3n alt car; widened `c9_daspel_retail` (2148.2,-9608.0 hdg 72 vfov 68); verified SV09 frame (Geilebach stone bridge, white van on layby pad, timber fence, hillside houses).
- **Cycle 10 targets**: larger flat-area-only meadow patches for `sv03/04/06`, `sv02` shade, retail awning framing, extra shop-sign closeup.
- Cycle 8 changes (full detail in `qa/critique_log.md`): recalibrated ground-patch PBR tints (plaster/cobble-based sRGB fills removing near-black cutouts), smaller 12-gon patches (2.9–3.8 m), rebalanced SV frustum passes; `sv_commons_09` now frames Geilebach stone bridge, white van on paved layby, timber fence + hillside houses; re-aimed `c8_daspel_retail` (2152,-9606 hdg 72 — tan retail block, red awning, shopfront, framed windows, sidewalk, curb, dashed centreline); new `c8_wolfhager_shopfront` (2162.6,-9613.3 hdg 135); `c8_geilebach_bridge` (1860.5,-9779.5 hdg 100); e3n car relocated → 25 cars.
- **Cycle 9 targets**: flat-shaded tan polygon patches in open meadow (`sv03/04/06`), `sv02` shade dark 0.37, budget trims on e1b 2.144 / w3 2.132 / w2b 2.104, remove unused e3n alt car entry.
- Cycle 7 changes (full detail in `qa/critique_log.md`): budget trims on w1 (2.149→2.075 MiB) / e1b (2.139→2.125) / e1/w3 scatter; browner olive/deep-grass + sienna/moss tints; SV09 valley patch pass (w3); new e2n (2590.83,-9946.73) + e2s (2387.47,-9818.83) parking pockets → 24 cars; widened `c7_daspel_retail` (2183,-9594 hdg 318 — houses + parked car + curb), `c7_geilebach_bridge` (1855.5,-9778.5 hdg 75 — bench/signpost/trees/bank).
- **Cycle 8 targets**: SV09 distant hillside patches (radius 70–120 m in w3/w2a/w2b); lighten sv_commons_02 foreground; free ~0.10 MiB on w3 (2.146); retry e3n car; add low-angle wolfhager shopfront awning shot.
- Cycle 6 changes (full detail in `qa/critique_log.md`):
  - **SV meadow frusta**: added `C5MeadowSiennaDE` / `C5MeadowMossDE`, SV02/03/04/06 frustum patch passes in w3/w1b/w2b/w3b → `sv_commons_03` green 0.58→0.26 / brown 0.05→0.41; `sv_commons_04` green 0.52→0.13 / brown 0.01→0.33; `sv_commons_06` green 0.42→0.35.
  - **Facade & pad tone**: brighter `plaster_cream_de`/`plaster_warm_de`/`plaster_grey_de`/`plinth_dark_de` tints; darker `CobbleLaybyDE` (0.22,0.23,0.25) + `LaybyEdgeStoneDE` (0.47,0.46,0.42).
  - **Duplicate box fixes**: barn hero w1b→w1, Reithalle hero e3n→e3s (duplicate generic boxes removed; w1b 1.966 MiB, e3a 1.818 MiB, e3b 1.599 MiB).
  - **Cameras re-aimed**: `c6_wolfhager_retail` (2123.6,-9557.4 hdg 73 — two awning facades), `c6_daspel_retail` (2175,-9600 hdg 322 — cream window wall), `c6_reithalle_porch` (2451,-9641 hdg 223.9 — timber porch straight-on), `c6_geilebach_bridge` (1868,-9796.5 hdg 115 — creek bank shingle/rocks/brush).
  - **Cars/yards**: 22 cars (e3s Geilebachweg added; 3 skips e2n/e2s/e3n reason `?`); yard sets e2s 5 / e3s 5 / e3n 3; e1b/e3n scatter trimmed.
- **Cycle 7 targets**: 3 car skips; w1 2.149 / w3 2.135 / e1b 2.139 at cap; sv_commons_09 valley 51% green; widen `c6_daspel_retail` ~6 m; frame parapet in `c6_geilebach_bridge`.

## Cycle 5 Strategy (superseded by Cycle 6) (PASS, 8.8/10)
- **12 balanced disjoint sub-block GLBs** (Tier 3, each `<= 2.20 MiB`, total 21.67 MiB; tight disjoint rect masks; 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6):
  1. `ks094_w1_harleshausen_sw` (x 1500..1720) — 1.949 MiB, 40 blds + Erlenloch W forest
  2. `ks094_w1b_harleshausen_mid` (x 1720..1878) — 2.146 MiB, 43 blds + L-barn hero
  3. `ks094_w2a_harleshausen_west` (x 1878..1962) — 1.751 MiB, 37 blds
  4. `ks094_w2b_freibad_apt813` (x 1962..2082) — 1.712 MiB, 44/46 blds + Apt813 & Freibad Kiosk heroes, NVV stops/timetable/shelter
  5. `ks094_w3a_wolfhager_daspel` (x 2082..2230) — 1.862 MiB, 57/60 blds + Bäckerei am Daspel / Friseur Jungfernkopf / Bistro am Eck / Mfg717
  6. `ks094_w3b_firnskuppen_east` (x 2230..2350) — 1.830 MiB, 19/21 blds + Gewerbe754 / Kita Firnskuppen
  7. `ks094_e1a_erlenloch_north` (x 2350..2600, z -10700..-10420) — 1.056 MiB, 8/9 blds + Erlenloch N forest
  8. `ks094_e1b_erlenloch_orchideen_n` (x 2350..2600, z -10420..-10090) — 1.733 MiB, 59/62 blds + Tower15.3
  9. `ks094_e2a_orchideen_tower229` (x 2350..2600, z -10090..-9935) — 1.962 MiB, 41/43 blds + Tower22.9 / Block749
  10. `ks094_e2b_heilhaus_cafe` (x 2350..2600, z -9935..-9790) — 1.900 MiB, 26/29 blds + Heilhaus rotunda / Schoenes am Wald / Café Firnskuppe
  11. `ks094_e3a_reithalle_riding_hall` (x 2350..2600, z -9790..-9660) — 2.094 MiB, 52/55 blds + upgraded Reithalle
  12. `ks094_e3b_farm_orchideen_s` (x 2350..2600, z -9660..-9550) — 1.673 MiB, 17/17 blds + Farm
- **Bespoke heroes (Cycle 3 upgrades)**:
  - **Reithalle**: stepped 3-tier masonry buttresses at all bay boundaries, round-headed arched windows with red-brick surrounds + sandstone keystones/sills + glazing bars/spokes, corner gable pilasters, sandstone-ringed round oculus, projecting gabled timber entrance porch on NE side (posts, knee braces, clay slopes, bargeboards, double doors), white 3-bar stable paddock fencing with closed gates on SW side, monitor clerestory roof with ribs/trusses.
  - **Heilhaus kindergarten**: slope-true stepped rotunda plinth, 16-seg conical clay roof + oculus + finial, 6 windows with colored timber surrounds & mullions (red/blue/yellow/green), red double entrance doors with portholes, projecting gabled timber entrance canopy with deck/steps/braces, continuous low wooden play-yard fence (19 posts + laths), stepping-stone garden path, timber play-yard bench, annex.
  - **Retail / transit**: Bäckerei am Daspel + Café Harleshausen double shopfront corner (burgundy/green awnings + blade sign + menu boards), Friseur Jungfernkopf (blue awning), Bistro am Eck, Freibad Kiosk (orange awning, NVV timetable cases, bike racks), Café Firnskuppe (green awning + blade sign + menu boards), Schoenes am Wald garden shopfront.
  - **LoD2 towers / blocks (22.9 m, 15.3 m, Apt813, Block749)**: retained and redistributed into `w2b`, `e1b`, `e2a` with balconies, stairwells, rooftop penthouses/mast, and flat-roof clutter.
- **Facades & roofs**: 14-material plaster/stone palette + 7 shutter colors; every building gets 4-sided framed windows; deterministic flush Velux-style roof skylights + tilted dark-blue solar PV arrays (`FurnDE_SolarPanel` + galvanized frame) on suitable south-facing pitched roofs.
- **Street edges & greenery**: 46 terrain-draped 12–20 m compact privet hedge runs (alphaMode=MASK leaf cards + dark body), 36 wooden/picket/chain-link garden fences with gate posts, 48 short `<= 7 m` grade-following beveled granite curb chunks on steep lanes, dense guarded corridor sidewalks + cobble gutters, native `tree_*_lod1.glb` forest scatter + street trees (~320 native trees).
- **Street furniture & markings**: NVV stop pylons, bus shelter, 2 NVV timetable display cases, wooden park benches, StVO drop bollards, pole bins, standing A-frame shop signs, steel hoops bike racks, concrete planters, post boxes, parking meters, StVO signs, 48 street lamps, and 98+ conforming flush `RM_ZebraWhiteDE` crosswalk bar quads across all blocks.
- **Registration**: 324 entries (12 sub-blocks + native trees) in `landmarks.json`; Cycle 2 entries superseded; global check PASS (0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6).

## Cycle 3 Key Technical Learnings / Gotchas
- Local Blender coords from `mesh.verts` are `(x, y_north, z_up)`; world conversion is `(v[0]+ax, v[2]+ay, -v[1]+az)` (not `(lx, ly, lz)` mapped as `(x, y_up, -y)`).
- Auditor levitation check uses connected component `bottom_y - fsb_min` for components with `span_xz <= 8 m`; curb ribbon chunks on slopes must auto-deepen `skirt_depth` until this passes (`<= 0.04 m`), or skip.
- `furniture_de` hex planters on slopes need `base_y = min(ring hgt_at) - 0.14` to prevent transverse shrub cards floating above sloped ground.
- Very tight 2.20 MiB budget forces compact vertex-budget helpers (`add_box8`/`add_hexa`/`add_beam` share 8 verts) for fences, buttresses, porches, paddocks, solar arrays, and skylights.

## Cycle 5 Priorities
1. Replace flat uniform green meadow/lawn with varied grass/soil tone + dense shrub/brush understory cards along all forest edges, Geilebach corridor and yards.
2. Add facade/window relief to plain charcoal/brown boxes (trim, sills, frames, lighter plaster mixes) and ensure all 13 retail specs are visible in close-up framing.
3. Real paved parking layby pads / kerb islands for parked cars, fix 7 `vert_overlap` car skips, add Geilebach stone bridge parapet + water depth.
4. Coherent closed yards with corner posts/gates (no parallel chain-link+hedge 1.5 m apart); fill remaining flat yards on w3b/e2a/e2b/e3b.
5. Fill `e1a_erlenloch_north` headroom (1.22 -> ~2.0 MiB) with trees/brush/trail furniture; extend ribbons to remaining blocks; re-aim `c4_reithalle_porch` camera; reconcile manifest vs board asset counts.

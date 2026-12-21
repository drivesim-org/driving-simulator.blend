# KS-008 — Weinberg / Grimmwelt / Sepulkralmuseum (Suedstadt, Tier 1 Hero)

## Ground Truth & Spatial Character
- **bbox_world**: `[5760, 6350, -6520, -6100]`, anchor `[6110, -6312]`, tiles `411_386, 411_387, 412_386, 412_387`.
- **Topography**: Extreme relief (138.3 m -> 192.8 m across the sector). The **Weinberg plateau** (~180-189 m ASL) occupies the northern/eastern half, dropping steeply north/east to the **Frankfurter Strasse** valley (~147-169 m ASL) and sloping south toward Weinbergstrasse (~184-188 m).
- **Key features**:
  1. **Grimmwelt Kassel** (LoD2 `Building_DEHE06180001jtc1`, 10-vert polygon, 1947 m2 after cleanup, h=12.4 m, wheat sandstone + flat stepped roof terrace). Sits on Weinbergstrasse at the south edge of the Weinberg park. South facade (53.4 m along z~-6296) faces the city with extensive glazing; north/roof side opens onto the Weinberg terrace. Bespoke hero: pale sandstone/limestone volume, floor-to-ceiling panoramic glazing with dark mullions and non-emissive spandrel bands, limestone fins, stepped rooftop terrace with glass balustrade & skylight monitor, grand public stair descending south, iconic red GRIMMWELT monolith sign.
  2. **Museum fuer Sepulkralkultur** (LoD2 `Building_DEHE06180000xdaJ`, 23-vert U/L-shaped polygon, ~525 m2 LoD2 / complex footprint, h=16.6 m, hipped slate roof). Built as two joined hipped slate-roof museum wings (west + east) with warm sandstone/plaster walls, tall casement windows, entrance pavilion/annex (`Building_DEHE06180000xd8S`, h=7.9 m) and south sculpture garden (gravel court, grave-stone/memorial plinth monuments, low hedge). Duplicate overlapping LoD2 record `Building_DEHE06180000xd8P` is skipped to avoid buried/z-fighting mass.
  3. **Weinberg Park & Fuerstengarten**: Terraced hillside east/north-east of Grimmwelt with historic stone retaining walls (3 curved/stepped stone tiers with granite coping), gravel/pavers park paths, **Wimmel-Denkmal / Einigungsdenkmal** at `(6131.3, -6389.0)` (~5.5 m granite obelisk on stepped plinth with bronze reliefs), native `tree_*_lod1.glb` trees, organic alpha-MASK hedges, park benches, StVO bollards/planters.
  4. **Civic / Cultural landmark buildings in East & Suedstadt**:
     - **Amtsgericht Kassel** (`way/38123700`, 2218 m2, h=16.3 m) at `(6299, -6468)` — grand sandstone neoclassical/neo-renaissance courthouse, hipped slate roof, tall windows, pilasters, entry portal.
     - **Murhardsche Bibliothek** (`relation/16403375`, 1811 m2, h=10.65 m) at `(6205, -6415)` — historic sandstone library with slate roof & tall bookshelf windows.
     - **Hessisches Landesmuseum** (`way/954661626`, 2505 m2, h=10.65 m) at `(6141, -6494)` — large sandstone museum block (retained neighbor mask `kassel_rathaus_brueder_grimm_platz` overlaps its east half; mask subtraction handled automatically).
     - **Hermann-Schafft-Haus / Volkshochschule / Kreishaus Nebengebaeude** in SW Suedstadt.
     - `Building_DEHE06180001dCJk` (hospital/Clinic block ~2119 m2, h=22.1 m, `(6277, -6384)`) — footprint is diagonally clipped by the ascending Weinberg road; built as 3 clean asphalt-free bespoke wing volumes matching the L/stepped massing.
     - `way/1293637496` (large ~2972 m2 block west of Sepulkral at `(5848, -6296)`) — dense-safe shrunk footprint clears Weinbergstrasse.
     - Remaining ~180 matched LoD2/OSM buildings: all 4 facades detailed with lite 3D proud-framed windows (casement/raffstore/ribbon), varied plaster/brick/stone walls, gable/hip/flat roofs, shopfronts on OSM shops (`Valesca Layda`, `Elektro Maric`, `Matratzen Concord`, `Reparier Cafe`, `Antiquariat & Verlag Winfried Jenior`), entries, cornices, selective roof HVAC/chimneys.

## Cycle 1 Sub-Block Strategy (5 Disjoint Full-Height GLBs <= 3.45 MiB)
Vertical strips covering the full sector bbox `[5760..6350, -6520..-6100]`, masks strictly disjoint:
1. `ks008_grimmwelt_weinberg_hero` — `x[6050, 6350]` (Grimmwelt, Weinberg terraces/walls/paths, Wimmel-Denkmal, Amtsgericht, Murhard, Landesmuseum, hospital wings, East buildings, ~15 native trees).
2. `ks008_suedstadt_west_1` — `x[5760, 5853]` (Hermann-Schafft-Haus, Volkshochschule, SW blocks).
3. `ks008_suedstadt_mitte_2` — `x[5853, 5911]` (Kreishaus Nebengebaeude, Suedstadt blocks).
4. `ks008_suedstadt_mitte_3` — `x[5911, 5962]` (dense Suedstadt residential perimeter blocks).
5. `ks008_sepulkral_nord_4` — `x[5962, 6050]` (Sepulkralmuseum hero, sculpture garden, SPD-Bezirk, Weinbergstrasse & Frankfurter Nord blocks).

All GLBs keep every footprint/curb/prop strictly off `GM_ASPHALT` (dense 0.9 m edge sampling + 0.45 m pad) and bury building skirts / wall bases / hedge stems so levitation == 0.

## Cycle 2 Sub-Block Strategy (6 Disjoint Full-Height GLBs <= 3.45 MiB)
Split the eastern strip into a southern Kulturmeile block (`ks008_ost_kultur_nord_5`, `x[6050,6350] z[-6520,-6395]`) and a northern hero/infrastructure block (`ks008_grimmwelt_weinberg_hero`, `x[6050,6350] z[-6395,-6100]`) to free 0.63 MiB headroom for the sculpted Grimmwelt roof, street corridors, and Weinberg switchback stairs:
1. `ks008_grimmwelt_weinberg_hero` — `x[6050,6350] z[-6395,-6100]` (sculpted Grimmwelt with folded limestone roof crest, tilted east roof wing/skylight, glass balustrades, basalt stair/terraces; Weinberg terraces/paths/switchback stairs/Wimmel-Denkmal; Frankfurter Str NE/SE sidewalks, 10 lamps, RM zebra crossings).
2. `ks008_ost_kultur_nord_5` — `x[6050,6350] z[-6520,-6395]` (Amtsgericht, Murhardsche Bibliothek, Hessisches Landesmuseum, hospital wings, Hoelkesches Haus, south-east blocks; lite windows to keep 2.034 MiB).
3. `ks008_suedstadt_west_1` — `x[5760,5853]` (Weinbergstr south sidewalk/curbs/lamps, clean `way/1293637496` block).
4. `ks008_suedstadt_mitte_2` — `x[5853,5911]` (Weinbergstr south sidewalk/curbs/lamps + 2 RM zebra crossings).
5. `ks008_suedstadt_mitte_3` — `x[5911,5962]` (Weinbergstr south sidewalk/curbs/lamps).
6. `ks008_sepulkral_nord_4` — `x[5962,6050]` (Sepulkralmuseum + upgraded sculpture garden bronze reliefs/low stone wall/benches; Weinbergstr & Am Weinberg sidewalks/lamps/RM zebra; 2 glass bus shelters at Am Weinberg + NVV pylons; 9 native trees).

Key engineering notes for Cycle 3+:
- `MapScene.add_sidewalk` on steep Weinbergstrasse multi-point lines triggers median-bin curb steps > 0.04 m; split into 2-point segments curtailed by 0.18 m each end (`segment_m2=True`) for 0 curb_wavy.
- Steep multi-point sidewalk profiles can explode in `_clamp_curvature`; always validate `max_curv` & `road_hits` on simplified 2-point/sub-segment polylines.
- `mapkit.props.add_stvo_sign` uses `anchor_y` + `plate_cz = (gmin - anchor_y) + height - 0.40` relative to local origin, which doubles relative height away from anchor; use custom `add_simple_stvo_sign` built in absolute world coords via `scene.to_local`.
- RM zebra crosswalks use `RM_ZebraStripeDE` solid mat and sit at `road_y + 0.022` on GM_ASPHALT triangles only (passes Gate 6a & 6c cleanly). Subdivide stripes into 0.60m x 0.80m sub-quads validated on all 4 corners + center to fill the full carriageway.
- RM cycle crossing strips use `RM_CycleRedDE` solid mat + `RM_ZebraStripeDE` white edge borders at `road_y + 0.020` / `+0.022`.
- **Curb_wavy weld trap**: any solid mesh contacting the 2-pt sidewalk curb ribbon within 0.15m weld cell merges neighboring 2-pt curb components into one long component, exposing the longitudinal smoothed-endpoint step (>0.04m) to Gate 6d. Paver joint bridges must begin at lateral offset `d_in = 0.60m` (outside curb top outer edge at d<=0.38m + 0.15m weld cell).

## Cycle 3 Architectural & Engineering Updates (6 Disjoint Full-Height GLBs <= 3.45 MiB)
1. `ks008_grimmwelt_weinberg_hero` — 3.199 MiB | 26,210 tris | 45 native trees | 0 road_hits | 0 curb_wavy.
   - **Grimmwelt sculpted origami roof**: 4-facet folded limestone origami roof shell (west slope, east steep wing, cantilevered SE prow wing, NW low folded prow wing) reaching eave +3.65 m with inlaid faceted skylight glazing strip, 5 vertical fold ribs, deeper zig-zag folded limestone crest (thick 0.86m, oscillating +1.35..+3.15 m), deep limestone blade fins on west/east/north flanks (0.62 x 0.38m primary + 0.36 x 0.24m inner reveals), roof terrace slatted steel pergola, 4 organic shrub planter boxes, 3 roof benches, west glass windbreak, lift/HVAC penthouse.
   - **Frankfurter Strasse crossings**: full carriageway-aligned sub-quad RM zebra crossings (68 and 64 quads) plus brick-red RM cycle crossing strips with white border lines (38 and 36 quads), 0 road hits.
   - **Weinberg north overlook & slope**: 2 benches, 2 hex concrete planters, steel-framed orientation map board with paper/green inset, litter bin, northern gravel spur + safe switchback stair spur clear of asphalt, 18 additional native slope trees (total 45 native trees in hero strip).
2. `ks008_ost_kultur_nord_5` — 2.082 MiB | 16,061 tris | 7 trees | 0 road_hits | 0 curb_wavy.
   - **Hospital complex (`Building_DEHE06180001dCJk`)**: rebuilt as 4 plateau-hugging wings (south terraced wing, west link, north wing, and a 6-storey octagonal curved-corner tower with east semicircle drum) in warm pale cream/trim concrete, continuous horizontal ribbon glazing bands with 3D rails/mullions/spandrels on all faces, vertical stair-core recess accents, roof parapet coping, stair/lift core, twin HVAC chillers with galvanized caps and safety railings.
   - Fixed `way/399695674` collision box hit by applying its intended `shrink: 0.85` via id-keyed `special_styles`.
3. `ks008_suedstadt_west_1` — 2.819 MiB | 20,667 tris | 0 road_hits | 0 curb_wavy.
   - Applied `special_styles` by building `id` so `way/1293637496` uses its cleaned rectangular footprint, 3 paver bridge quads sealing 0.36m sidewalk joints (lateral d_in=0.60m, zero curb weld contact), StVO sign, relocated clear-zone German post box, auto shopfronts + 3D awning bands.
4. `ks008_suedstadt_mitte_2` — 2.650 MiB | 18,870 tris | 0 road_hits | 0 curb_wavy (fixed via bridge lateral separation).
5. `ks008_suedstadt_mitte_3` — 2.385 MiB | 14,835 tris | 0 road_hits | 0 curb_wavy.
   - 2 new RM zebra crossings on Weinbergstrasse (20 + 17 sub-quads), 2 side-street cobble parking bays (`5919..5929, -6244..-6241.4` and `5935..5945, -6240..-6237.4`), sidewalk joint bridges, enriched shopfronts/awnings.
6. `ks008_sepulkral_nord_4` — 3.147 MiB | 23,855 tris | 9 trees | 0 road_hits | 0 curb_wavy.
   - Full-width Am Weinberg RM zebra (56 quads) + red RM cycle strip (32 quads), 2 Weinbergstrasse RM zebras (22 + 19 quads), both Am Weinberg glass bus shelters upgraded with interior timetable vitrine, rear illuminated advertising lightbox with poster, and municipal litter bin; 2 side-street parking bays; sidewalk joint bridges; shopfront/awnings on Südstadt blocks.

### Cycle 4 Architectural & Engineering Updates (6 Disjoint Full-Height GLBs <= 3.45 MiB)
1. `ks008_grimmwelt_weinberg_hero` — 3.394 MiB | 58,890 verts | 29,342 tris | 53 imgs | 70 native trees | 9 lamps | 0 road_hits | 0 levitation | 0 wheel_sink | 0 curb_wavy.
   - **Grimmwelt origami roof seams & windbreak**: 6 dark zinc standing-seam valley flashing caps (`KS008ZincFlashingDE`) + 4 angled limestone miter ribs along fold joints; west terrace glass windbreak upgraded with 0.18 m steel posts/rails and 4 mid-bay dividers.
   - **Frankfurter Strasse avenue trees & sidewalks**: 15 street-edge linden/oak trees on NE/SE sidewalks in terrain-adaptive granite tree pits (`granite_de` frame + buried skirt; `BordsteinGranitDE` intentionally avoided to keep curb smoothness components clean). NE/SE sidewalks clipped around `Building_DEHE06180001iv47`; 9 lamps relocated off building footprint; 10 extra east-slope orchard trees + 10 organic scrub/vine-hedge clusters.
   - **North spur landing**: two-tier level granite/limestone landing at foot of north stair spur (`6148,-6235`) with continuous wrapped galvanized tubular handrail return and grounded posts; 0 levitation, 0 road hits.
2. `ks008_ost_kultur_nord_5` — 2.356 MiB | 35,806 verts | 17,887 tris | 37 imgs | 7 trees | 0 road_hits | 0 curb_wavy.
   - **Hospital complex**: curved east drum smoothed from 8-gon to 14-segment semicircle (19-gon footprint, OBB collision 0 road hits); continuous ribbon glazing wrapping all 14 drum faces; rooftop twin HVAC chillers upgraded with dark basalt plinth, 5 condenser louver slats per side and top fan-guard grilles.
3. `ks008_suedstadt_west_1` — 3.115 MiB | 48,537 verts | 24,322 tris | 58 imgs | 6 infill buildings recovered (30->36); named tenant signs + striped fabric awnings; lamp removed from inside `way/1293637496`.
4. `ks008_suedstadt_mitte_2` — 2.870 MiB | 42,782 verts | 21,458 tris | 56 imgs | 7 infill buildings recovered (30->37); named tenant signs + striped awnings.
5. `ks008_suedstadt_mitte_3` — 2.680 MiB | 37,497 verts | 18,801 tris | 53 imgs | 7 infill buildings recovered (23->30); named tenant signs + striped awnings.
6. `ks008_sepulkral_nord_4` — 3.447 MiB | 55,512 verts | 27,822 tris | 63 imgs | 9 trees | 6 infill buildings recovered (25->31); named tenant signs + striped awnings. (99.9% of 3.45 MiB budget — must be rebalanced in Cycle 5.)

### Cycle 5 Candidate Polish Notes
- Reclaim GLB budget (prune/reuse auto tenant sign textures, deduplicate per-strip sign palette) before adding new geometry.
- Close ~7 m NE / ~5 m SE sidewalk gaps around `Building_DEHE06180001iv47` (use narrow 1.2 m pavers band or wall-hugging ribbon) and consider 2–3 more SE trees.
- Add Grimmwelt forecourt furniture (bike racks, benches, bins, basalt planters) & vary south glazing bays.
- Resolve remaining 1–15 m² infill overlaps in sepulkral_nord_4 / mitte_3; add vertical accents to hospital south/west wings.
- Add catenary masts or further StVO/sidewalk detail along Frankfurter Strasse; consider low valley path link at north spur landing.


### Cycle 5 Architectural & Engineering Updates (Score 9.2/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **2.9434 MiB** | 78,645 verts | 39,020 tris | 48 imgs | 79 native trees | 0 road_hits/levitation/wheel_sink/curb_wavy.
   - Grimmwelt south glazing varied (double-width feature bays {2,5,8,11}, dark-bronze recessed bay-7 entrance, alternating limestone fin depth/width/height). Roof timber deck recessed 0.8 m over limestone foundation skirt with west/north limestone kerbs (corner lip removed).
   - Grand stair rebuilt in warm Muschelkalk (16 steps + pale cap nosings), continuous Muschelkalk cheek walls at x=6095.6/6114.4 with sloped cap copings & plinth returns, 4-tier flanking terraced landings W/E with bench blocks + low retaining walls, 3x3 terrain-following forecourt Muschelkalk cells + dark basalt stair strips. Forecourt: 2 basalt planters (7 leaf-card shrubs each), 2 museum benches, 2 hoop bike racks, 2 bins, 4 basalt bollards, 4.25 m tall red GRIMMWELT totem with anthracite plinth/limestone cap and GRIMMWELT lettering on west/south/east.
   - 15 tram catenary mast stations (~26 m apart) along Frankfurter Strasse with concrete pedestals, 8.35 m masts, cross-span arms, insulators, droppers, twin contact wires at road+5.65 m, messenger wires at +6.66 m.
   - Lower valley paved walkway (6146.2..6053, z~-6238, 2.15 m) + Muschelkalk step apron + 10 drop-post bollards + 2 park benches + 7 native trees; north-spur landing upgraded to Muschelkalk + cap.
2. `ks008_ost_kultur_nord_5` — **2.0992 MiB** | 43,746 verts | 21,856 tris | 7 trees | 6 regular buildings.
   - Hospital complex enriched: pale concrete vertical stair-lift pilasters, dark-basalt spandrel bands, projecting white concrete sunshade eyebrows, teal-green glazed stair-tower strips with concrete jambs, west entrance canopy slab + 3 galvanized posts + glazed clinic doors + anthracite apron. Curved 14-segment drum retained.
3. `ks008_suedstadt_west_1` — **2.6310 MiB** | 49,820 verts | 24,962 tris | 36 regular buildings. Shared 384x256 baseline-SOF0 tenant sign atlases (`ShopSign_Atlas_*_A/B`, 8x384x32 cells) via `sign_uv` patch; 2 Mengerstang overlaps resolved.
4. `ks008_suedstadt_mitte_2` — **2.4158 MiB** | 44,938 verts | 22,535 tris | 38 regular buildings. Shared atlases; unique tenant names.
5. `ks008_suedstadt_mitte_3` — **2.2256 MiB** | 39,160 verts | 19,630 tris | 30 regular buildings. Shared atlases; strict >0.45 m² dedup cleared remaining 2 overlaps.
6. `ks008_sepulkral_nord_4` — **2.8163 MiB** | 57,288 verts | 28,705 tris | 9 trees | 32 regular buildings. Shared atlases reclaimed ~0.63 MiB (3.447 -> 2.816); raw LoD2 footprint trimmed before prep; remaining 6 small overlaps cleared.

### Cycle 6 Polish Backlog
- Continuous sloped stair top/mid handrails linking posts at x=6100.5/6109.5.
- Break up plain shaded Muschelkalk forecourt retaining/cell side walls with ashlar course bands / stepped planter beds / basalt plinth.
- Enlarge GRIMMWELT totem lettering (top band, north face duplicate).
- Re-angle `diag_grimmwelt_hero` camera slightly to clear foreground tree; inspect shop atlas legibility close-up; consider 512x256 atlases.
- Balance any remaining plain hospital wing spans; verify catenary spans near junctions.


### Cycle 6 Architectural & Engineering Updates (Score 9.4/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **3.0899 MiB** | 82,905 verts | 41,150 tris | 48 imgs | 82 native trees | 0 road/lev/wheel/curb.
   - Continuous galvanized sloped top & mid handrails at x=6100.5/6109.5 spanning z -6295.10..-6277.55 with return bends and grounded posts every 2 steps.
   - `_course_face_bands()` ashlar belt courses, dark basalt plinth bands and proud joint piers across all 9 forecourt cells; flank tier ashlar/shadow/riser caps + outer retaining wall relief; 6 stepped planting beds (W/E x 3 tiers) with basalt kerbs, soil, 4 organic shrub leaf-card clusters each & 3 native trees.
   - Red GRIMMWELT totem enlarged to x6080.6..6084.2, z -6293.35..-6292.05, height 4.45m; high-contrast wrap-around GRIMMWELT sign band on west/south/east/north faces + dark basalt visitor fascia; parallel-x hoop bike racks with basalt anchor pads.
   - 15-station Frankfurter catenary upgraded with diagonal tubular tension stays, mast collar clamps, and ceramic insulator splices/clamps.
2. `ks008_ost_kultur_nord_5` — **2.1665 MiB** | 45,762 verts | 22,864 tris | 7 trees.
   - Curved 14-segment hospital drum adds continuous dark-basalt spandrel belts + pale concrete sunshade lips on alternate storeys and corner pilasters at tangent ends; west/south wings retain pilasters, eyebrows, teal stair glazing & canopy.
3. `ks008_suedstadt_west_1` — **2.6273 MiB** | 36 bldgs; shared 384x256 atlases intact (verified extracted SOF0 JPEGs).
4. `ks008_suedstadt_mitte_2` — **2.4122 MiB** | 38 bldgs.
5. `ks008_suedstadt_mitte_3` — **2.2219 MiB** | 30 bldgs.
6. `ks008_sepulkral_nord_4` — **2.9608 MiB** | 9 trees | 32 bldgs.

### Cycle 7 Polish Backlog
- Purpose-built GRIMMWELT totem face panel / stacked two-line text for grazing-distance legibility on narrow east/west faces.
- Verify stair bottom-landing handrail returns & add curb anchor blocks if needed.
- Add elevated 4-6m QA diagnostic showcase shot avoiding foreground canopy occlusion.
- Close-up check shared shopfront atlas fascias; inspect hospital north/rear wing spans for blank concrete.


### Cycle 7 Architectural & Engineering Updates (Score 9.5/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **3.0736 MiB** | 83,289 verts | 41,342 tris | 49 imgs | 82 native trees.
   - Fixed `_atlas_font()` to load real `/usr/share/fonts/TTF/DejaVuSans-Bold.ttf` & `/usr/share/fonts/liberation/LiberationSans-Bold.ttf` (previously silently fell back to tiny PIL bitmap font).
   - Totem: purpose-built `ShopSign_totem_narrow_256x128` (stacked GRIMM / WELT + divider/border) on west/east narrow faces and `ShopSign_totem_wide_512x128` (GRIMMWELT) on south/north broad faces, all 1 cm proud; corrected west/east quad UV order so text reads left-to-right from outside.
   - Stair rails: galvanized end posts + dark basalt curb anchor blocks with Muschelkalk cap at both top & bottom return bends; terrain-conformed Muschelkalk landing blocks under bottom rail ends (x=6100.5/6109.5, z -6277.15..-6276.45).
   - All 8 shared 384x256 shop atlases regenerated with genuine bold vector text.
2. `ks008_ost_kultur_nord_5` — **2.2105 MiB** | 47,082 verts | 23,524 tris | 7 trees.
   - North wing `ks008_klinik_north`: projecting pale concrete stair-lift tower with recessed glazed stair slots/side lights, full-height dark basalt spandrel belts + pale concrete sunshade eyebrows around north face, dark plinth water-table course and north service door.
   - South wing `ks008_klinik_south`: secondary courtyard entrance canopy on twin galvanized posts + glazed doors/mullions + anthracite apron, rooftop louvered plant screen box.
   - Non-tower enrichment threshold lowered to 4.0 m faces; teal glazed stair-tower bays extended to east faces (ei 0/1/2).
3. `ks008_suedstadt_west_1` — **2.6018 MiB** | 36 bldgs; bold refreshed signage atlas.
4. `ks008_suedstadt_mitte_2` — **2.4324 MiB** | 38 bldgs; bold refreshed signage atlas.
5. `ks008_suedstadt_mitte_3` — **2.2431 MiB** | 30 bldgs; bold refreshed signage atlas.
6. `ks008_sepulkral_nord_4` — **2.9614 MiB** | 9 trees | 32 bldgs; bold refreshed signage atlas.
- QA cameras: `qa/extra_cameras_cycle_07.json` (29 diagnostics incl. elevated hero views at 6.0 m / 4.5 m, totem oblique/north, hospital north & south canopy, shops close-ups).

### Cycle 8 Polish Backlog
- Optional tighter 384x320 atlas cells if budget allows; subtle hospital roof/pipe silhouette review; wider-vfov elevated hero framing; minor park interpretive details on Weinberg north spur.


### Cycle 8 Architectural & Engineering Updates (Score 9.6/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **3.0787 MiB** | 83,345 verts | 41,370 tris | 50 imgs | 82 native trees.
   - Totem `ShopSign_totem_entrance_256x48` dark basalt "MUSEUM" + chevron arrow stripe 1 cm proud on both narrow west/east faces between GRIMM/WELT panel and dark basalt visitor band.
   - Suedstadt cornice/string-course helper also applied to `hero` strip.
2. `ks008_ost_kultur_nord_5` — **2.2105 MiB** | 47,082 verts | 23,524 tris | 7 trees.
   - Rooftop HVAC chiller offsets moved clear of the stair/lift core cap (`(-4.1, 3.3)`, `(4.2, -3.4)`; north wing `(-4.0, 3.2)`, `(4.1, -3.3)`), removing tower/clutter silhouette overlap seen from far east.
3. `ks008_suedstadt_west_1` — **2.6465 MiB** | 51,100 verts | 25,602 tris | 36 bldgs | 30 mats.
   - New `add_roof_dormers_cornice()`: pale limestone eave cornice on long faces, floor string courses on 3+ storeys, and gable dormers (body + dark frame + glazed front + slanted roof cap) on gabled 4-edge footprints. Fixed `len(bld.faces)` -> `len(bld.footprint)` check.
4. `ks008_suedstadt_mitte_2` — **2.4768 MiB** | 46,266 verts | 23,199 tris | 38 bldgs | 28 mats.
5. `ks008_suedstadt_mitte_3` — **2.2707 MiB** | 39,928 verts | 20,014 tris | 30 bldgs | 30 mats.
6. `ks008_sepulkral_nord_4` — **2.9787 MiB** | 57,800 verts | 28,961 tris | 9 trees | 32 bldgs | 47 mats.
- QA cameras: `qa/extra_cameras_cycle_08.json` (35 diagnostics incl. `diag_grimmwelt_hero_elev_wide` 65° vfov, `diag_grimmwelt_totem_west`, `diag_hospital_far_east`/`far_east2`, `diag_sued_roofs`/`2`/`3`).

### Cycle 9 Polish Backlog
- Close-angle check of gable dormers against main roof slope; optional taller MUSEUM icon stripe; low-sun contrast check on north tower cap; sustain <=3.10 MiB budgets and 0 overlaps/levitation.


### Cycle 9 Architectural & Engineering Updates (Score 9.65/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **3.0790 MiB** | 83,345 verts | 41,370 tris | 50 imgs | 82 native trees.
   - Totem `ShopSign_totem_entrance_256x64` dark basalt MUSEUM + bold chevron arrow panel, 0.50 m tall (t_base+2.00..2.50), 1 cm proud on both narrow west/east faces.
2. `ks008_ost_kultur_nord_5` — **2.2827 MiB** | 47,738 verts | 23,852 tris | 36 imgs | 7 trees | 29 mats.
   - North tower cap upgraded to 3-tier pale limestone/Muschelkalk cap + coping + crown (eave+1.60..2.18) for far-east low-sun contrast.
   - West entrance forecourt: 2 galvanized hoop bike racks on concrete pads, 2 basalt bollards with caps, anthracite bin, timber/steel bench, blue "KLINIKUM KASSEL" info monolith with dual-face sign panels (all asphalt-free); new 3rd sign image in ost GLB.
3. `ks008_suedstadt_west_1` — **2.6477 MiB** | 51,135 verts | 25,619 tris | 36 bldgs | 30 mats — gable dormer cap join fix + fascia + sill trim.
4. `ks008_suedstadt_mitte_2` — **2.4799 MiB** | 46,301 verts | 23,216 tris | 38 bldgs | 28 mats.
5. `ks008_suedstadt_mitte_3` — **2.2707 MiB** | 39,928 verts | 20,014 tris | 30 bldgs | 30 mats.
6. `ks008_sepulkral_nord_4` — **2.9799 MiB** | 57,835 verts | 28,978 tris | 9 trees | 32 bldgs — gable dormer cap join fix.
- QA cameras: `qa/extra_cameras_cycle_09.json` (40 diagnostics + 3 `c9_dormer*` close-ups).

### Cycle 10 Polish Backlog
- Final QA sweep for budgets/overlaps/water; optional paved pad under hospital entrance bench/bin; confirm roof join at low-pitch gables.


### Cycle 10 Architectural & Engineering Updates (Score 9.7/10, Audit 100% PASS)
1. `ks008_grimmwelt_weinberg_hero` — **3.0790 MiB** | 83,345 verts | 41,370 tris | 50 imgs | 82 native trees (unchanged, all QA passing).
2. `ks008_ost_kultur_nord_5` — **2.3329 MiB** | 48,098 verts | 24,032 tris | 39 imgs | 30 mats | 7 trees.
   - 5 terrain-conformed `concrete_block_de` paved pads with dark basalt perimeter edging under hospital entrance bench, bin, bike-rack aprons and KLINIKUM KASSEL monolith (all asphalt-clear).
3. `ks008_suedstadt_west_1` — **2.6477 MiB** | 51,135 verts | 25,619 tris | 36 bldgs.
4. `ks008_suedstadt_mitte_2` — **2.4799 MiB** | 46,301 verts | 23,216 tris | 38 bldgs.
5. `ks008_suedstadt_mitte_3` — **2.2707 MiB** | 39,928 verts | 20,014 tris | 30 bldgs.
6. `ks008_sepulkral_nord_4` — **2.9799 MiB** | 57,835 verts | 28,978 tris | 9 trees | 32 bldgs.
- Dormer join math upgraded to exact mapkit gable roof plane with 0.32 m eave overhang and 3.5 cm buried back ridge + 4 cm dropped back eave corners.
- QA cameras: `qa/extra_cameras_cycle_10.json` (44 diagnostics + `c10_ent_a/b` entrance checks).

### Cycle 11 Polish Backlog
- Verify entrance pads from c10_ent_a/b; final sign-off checklist.


### Cycle 11 Architectural & Engineering Updates (Final PASS Hold; Score 9.7/10)
1. `ks008_grimmwelt_weinberg_hero` — **3.0790 MiB** | 83,345 verts | 41,370 tris | 50 imgs | 56 mats | 82 native trees (unchanged).
2. `ks008_ost_kultur_nord_5` — **2.3329 MiB** | 48,098 verts | 24,032 tris | 39 imgs | 30 mats | 7 trees (unchanged).
   - Entrance paved pads (bench, bin, 2 bike-rack aprons, KLINIKUM monolith) verified against live FSB terrain: 0.011-0.044 m height range under pads; outer basalt lip 6.2-9.5 cm proud, buried skirt 17.9-18.0 cm below terrain on all four edges, 0 asphalt perimeter hits. Visually flush in `renders/cycle_11/c11_ent_a.jpg` / `c11_ent_b.jpg`.
3. `ks008_suedstadt_west_1` — **2.6477 MiB** | 51,135 verts | 25,619 tris | 36 bldgs.
4. `ks008_suedstadt_mitte_2` — **2.4799 MiB** | 46,301 verts | 23,216 tris | 38 bldgs.
5. `ks008_suedstadt_mitte_3` — **2.2707 MiB** | 39,928 verts | 20,014 tris | 30 bldgs.
6. `ks008_sepulkral_nord_4` — **2.9799 MiB** | 57,835 verts | 28,978 tris | 9 trees | 32 bldgs.
- Final sign-off gates: 0 errors / 0 warnings; 0 road_hits / levitation / wheel_sink / curb_wavy; mask_overlaps=0; baunatal_redzone_overlaps=0; sacred_THA 6/6; 96 entries (90 native trees); 0 baked trees; 0 bad emissive; 0 progressive JPEG / WebP / Draco; 0 water images/materials.
- QA cameras: `qa/extra_cameras_cycle_11.json` (44 diagnostics + `c11_ent_a/b` entrance checks); summary `qa/extra_render_summary_cycle_11.json`; renders `renders/cycle_11/`.
- Status: Sector held at final PASS state (Cycle 11, 9.7/10) pending coordinator sign-off.


### Cycle 12 Final Sign-Off (Status: completed; Score 9.7/10, Audit 100% PASS)
- No geometry change from Cycle 11: only cycle markers bumped to 12 (`build_ks_008.py`, `exports/ks008_manifest.json`); all 6 GLBs verified MD5 byte-identical to Cycle 11 (backup `build/build_ks_008_cycle11_backup.py` retained).
- Pipeline re-run exit 0: `qa/audit_cycle_12.json` PASS (0 errors, 0 warnings), `qa/cameras_cycle_12.json`, `renders/cycle_12/` (15 pipeline shots + 10 comparison sheets).
- 10 targeted sign-off diagnostics rendered (`qa/extra_cameras_cycle_12.json`, `qa/extra_render_summary_cycle_12.json`).
- Final GLB sizes (MiB): hero 3.0790 | ost 2.3329 | west_1 2.6477 | mitte_2 2.4799 | mitte_3 2.2707 | sepulkral_nord_4 2.9799 (total 15.790 MiB, all <= 3.10).
- Final gates: 0 road_hits/levitation/wheel_sink/curb_wavy; mask_overlaps=0; baunatal=0; sacred_THA 6/6; 96 entries (6 GLBs + 90 native trees); 0 baked trees, 0 bad emissive, 0 progressive JPEG/WebP/Draco, 0 water images/materials.
- KS-008 is COMPLETE and signed off (Cycle 12, 9.7/10).

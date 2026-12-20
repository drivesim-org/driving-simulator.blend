# KS-021 — Bad Wilhelmshoehe / Kurhessen-Therme (Architecture Notes)

## Geography & Spatial Layout (`bbox_world: [1350, 1900, -7100, -6400]`, `anchor_xz: [1745, -6785]`)
- Terrain: dramatic Habichtswald hillside dropping ~57 m from NW high terrace (y ~270 m at Mulang/Seniorenheim) down to SE tram depot & Allee valley (y ~213.5 m). Anchor at Kurhessen-Therme forecourt sits at y ~230.7 m.
- **West/Lehberg ridge** (`x 1350..1620, z -6650..-6850`, y 240-270 m): steep wooded hillside above the spa.
- **Kurhessen-Therme** (`x 1667..1728, z -6716..-6835`, 4878 m2 footprint, ridge ~14.65 m): iconic 1990s Bad Wilhelmshoehe thermal spa complex — indigo-blue reflective glass curtain walls, warm red sandstone / beige stucco wings, copper/terracotta pitched roofs, a glass rotunda dome, outdoor thermal pool basin & sun terrace to the east/south-east, and a forecourt plaza on the east (x ~1728..1740) facing Wilhelmshoehe Allee.
- **Wilhelmshoehe Allee / Heinrich-Schuetz-Allee corridor**: main road passing north/east of the Therme (z ~-6880 cross-road, curving up the eastern edge), with KVG Tram 1 corridor running from the terminus at **Wilhelmshoehe (Park)** (`1514, -7016`) eastward past the Therme stop (`1787, -6960`) and looping north to **Wigandstrasse** (`1839, -6402`).
- **Wilhelmshoehe (Park) tram terminus / Besucherzentrum** (`x 1500..1575, z -6913..-7100`): 2 island platforms with shelters/pylons along the north-south curve approaching the park gate; modern **Besucherzentrum Bergpark Wilhelmshoehe** (219 m2, ~10.65 m) at `(1511, -7003)`, timber/glass/stone with deep overhanging roof.
- **Tram/rail depot** (`x 1786..1899, z -6963..-7099`, 12,082 m2, h 7.66 m): huge industrial maintenance hall with brick/concrete facade, clerestory sawtooth/skylight monitors, large sliding doors, adjacent annexes at `(1860, -7062)` and `(1861, -7087)`.
- **Klinik West** (`x 1550..1655, z -6746..-6840`, y 235-241 m): Habichtswald Psychosomatische Akut-Klinik (`way/1154119969`, 1034 m2) + interconnected clinical wings (`way/1150696109` 3270 m2, `way/1150696111` 668 m2, `way/1150696110` 429 m2); light stucco facades with teal/white clinical ribbon windows, balconies, gabled roofs.
- **Mulang / Burgfeldstrasse residential NW** (`x 1350..1625, z -6400..-6650`, y 243-270 m): steep-slope Gruenderzeit & post-war apartment blocks, the 23.1 m brick apartment tower at `(1373, -6455)`, `Seniorenheim Burgfeldstrasse` (671 m2) at `(1607, -6503)`, detached villas and trimmed privet gardens along Mulangstrasse (`commons_04`, `commons_10` kilometer stone & leafy lane).
- **Allee East / NE** (`x 1625..1900, z -6400..-6890`): **Hessischer Rundfunk Studio Kassel** (`1855, -6685`, 2442 m2, modernist broadcast/office complex h 12 m), second **Hessischer Rundfunk** office block (`1858, -6790`, 1643 m2, h 10.9 m), heritage **Restaurant Gutshof** (`1895, -6783`, 766 m2, h 14.25 m, courtyard restaurant in parkland edge), taller NE apartment houses (`17-18.8 m` at `1686,-6482` & `1678,-6498`), and the slender 43 m radio mast/tower at `(1898, -6644)` (attached to HR broadcast site).

## Architectural Character
- Hero spa = cool indigo glass/dark mullion curtain wall + warm red sandstone/beige stucco wings, shallow copper/terracotta roofs, semicircular glass rotunda on the east wing, outdoor pool terrace.
- Bad Wilhelmshoehe & Mulang = 19th-century spa-resort classicism: warm cream/ivory plaster, red/orange brick, sandstone trim, bay windows, steep clay/slate gabled & hipped roofs with dormers/chimneys, clipped hedges & mature trees.
- Modern institutions (Besucherzentrum, HR Studio, Klinik) = clean horizontal ribbon glazing, light stucco/stone, flat or low-pitch roofs with rooftop plant, canopy overhangs.
- Street furniture: KVG tram platforms (yellow tactile strips), glass shelters (`de_glass_dark`), NVV stop pylons, StVO signs, bollards, park benches, planters, catenary masts + overhead contact wires, native `tree_*_lod1.glb` trees (linden/oak/birch).

## Cycle 1 Plan (5 Sub-Block GLBs, Tier 1 Hero, <= 3.45 MiB each)
1. `ks021_therme_hero` (zone T `x[1625,1815], z[-6890,-6690]`): bespoke Kurhessen-Therme hero (validated 17-pt footprint, deep buried stepped plinth, 4-floor glass + sandstone wing architecture, glass rotunda, outdoor thermal pool basin & terrace at `(1743,-6770)`, forecourt plaza props, lamps, benches, planters, bollards, entrance signage) + Pfoertnerhaus (stone/timber gatehouse) + spa shells + adjacent LoD2 buildings.
2. `ks021_park_tram_depot` (zone A `z[-7100,-6890]`): bespoke Besucherzentrum Bergpark (modern timber/stone/glass), huge tram/rail depot hall (validated clipped polygon, brick/industrial facade, skylight monitors, sliding doors), Wilhelmshoehe (Park) tram terminus platforms with tactile strips, glass shelters, NVV pylons, catenary masts/wires, benches, parkland trees/hedges/lamps.
3. `ks021_klinik_west` (zone W `x[1350,1625], z[-6890,-6650]`): bespoke Habichtswald Klinik wings & Hotel Burgfeld + remaining LoD2 clinical/villa buildings; court trees, benches, lamps, planters, StVO signs.
4. `ks021_mulang_nw` (zone NW `x[1350,1625], z[-6650,-6400]`): dense Mulang residential (61 big + 23 small): 23 m brick apartment tower, Seniorenheim, Gruenderzeit apartments with chimneys/balconies, hedges, trees, lamps, benches, bollards, signs.
5. `ks021_allee_east_ne` (zone E `x>=1815, z[-6890,-6400]` + `x[1625,1815], z[-6690,-6400]`): bespoke Hessischer Rundfunk Studio & office, Restaurant Gutshof, 43 m broadcast mast, NE apartment blocks & villas, street trees, lamps, planters, benches, bollards, signs.

All 5 masks strictly disjoint, clipped inside sector bbox; supersedes `['kassel_bad_wilhelmshoehe_kurhessen_therme']`.

## Cycle 2 Delivered (Score 7.6 / 10, audit PASS)
- **Kurhessen-Therme stepped multi-volume complex**: 3-floor lower bath hall on 17-pt OSM footprint + curved glazed barrel-vault bath hall + clerestory spine lantern; stepped 4-floor hip-copper south thermal wing (`ugsi`); 3-floor glazed entrance/foyer wing (`ugsz`, copper overhang, east foyer portal, "KURHESSEN-THERME" sign); 3-floor hip sauna/wellness wing (`ugsw`, timber louver bays); integrated glass rotunda dome at main/entrance junction.
- **Outdoor thermal pool & forecourt**: main timber sun deck with organic chamfered pool, ladder, glass wind screens, 6 loungers, 4 parasols; south brine pool deck with 4 loungers & 2 parasols; north-east sunbathing lawn with glass/timber poolside kiosk pavilion, 3 parasols, 5 loungers, flower beds; expanded granite forecourt slabs; flat-road zebra across road `88722`.
- **Unified Wilhelmshoehe (Park) tram terminus**: continuous island platform (33 segs) + east platform (24 segs), steel-and-glass station canopy roof + stainless posts, DFI departures totem, east/west tram square paving, 3 shelters, 4 NVV pylons, 6 benches, KVG H-masts, FSB-aligned catenary wires, 2 smooth granite curb ribbons, guaranteed-flat zebra across road `80551`, park lawns + gravel paths + flower beds.
- **Depot hall & yard**: brick-reveal industrial windows, ribbed clerestory, pilaster capitals, sliding steel doors with vision lites, exterior steel gantry portal + hoist trolley (east apron), 3-track rail fan (north apron), yard crates & safety bollards.
- **HR Studio, Gutshof & 43 m mast**: HR Studio 2F low-slung broadcast ensemble with brick spandrels, 3 rooftop dipole antennae, perimeter fence & 4 parked cars; 43 m tower rebuilt as true 4-leg tapered lattice truss with X cross-bracing & antenna rings; Gutshof timber beer-garden pergola/courtyard, sandstone garden wall, parasols & 2 cars; HR zebra + curb.
- **Klinik & west blocks**: Klinik north wayfinding canopy + east lawn hedge/flower beds; Hotel Burgfeld awning; 3D Erker bay windows, roof dormers, transoms & cornices on hero residential buildings; Mulang slope hedges, flower beds, and 2 historic sandstone kilometre stones.
- **Budget notes for Cycle 3**: `ks021_mulang_nw.glb` (3.441 MiB, 41,880 tris) and `ks021_allee_east_ne.glb` (3.372 MiB, 38,980 tris) are near the 3.45 MiB Tier-1 limit — Cycle 3 additions there should be balanced by reducing low-value prop density or texture sizes.

## Cycle 3 Delivered (Score 8.5 / 10, audit PASS)
- **1898 Altes Stationsgebäude / Besucherzentrum heritage rebuild** (`ks021_park_tram_depot`):
  - `_add_besucherzentrum` rebuilt on OSM `way/36992532` as red-sandstone arched colonnade + cream/red Fachwerk upper floor + steep terracotta hipped roof + octagonal sandstone-arcade/red-Fachwerk/red-spire SE corner turret at `(1514.4,-6994.8)`.
  - `_add_altes_stationsgebaeude`: bespoke 31.7m × 13.7m historic Wartesaal / stations pavilion on DOP20 terracotta footprint `x[1545.9..1574.2], z[-7027.5..-6993.3]` beside the tram loop: sandstone arched colonnade ground floor, cream + red Fachwerk upper storey with diagonal braces, SW central cross-gable pediment, 3 gabled dormers, 3 ridge chimneys, stone entrance steps, octagonal red-spire SE corner turret, and `"WILHELMSHOEHE (PARK)"` fascia sign.
- **Wilhelmshöhe (Park) tram terminus square**: 4 blue `"Wilhelmshoehe (Park)"` station name boards (island x2, east platform, forecourt), bike-and-ride rack row (5 U-hoops + 3 bikes) on east square, 2 sandstone boundary marker obelisks, 6 RM bus-bay markings on Allee bus bay, resized east square & new cobble forecourt apron, denser southern-curve linden canopy + gravel path `n_gp3`.
- **Kurhessen-Therme refinement**: barrel-vault copper transition curbs/weathering shoulders, outer copper end spandrel rings, radial end ribs, springer blocks, crown caps, clerestory copper end-chevrons + finial; refined slim `KURHESSEN-THERME` fascia sign with copper bezel.
- **Outdoor pool boardwalk links & day-beds**: red/blue lane-rope pool floats in main thermal & south brine pools; raised timber day-bed plaza with 3 double cushioned day-beds, 2 parasols, side tables, glass windbreak; timber boardwalk links south deck -> day-bed plaza -> main thermal deck; extended north glass wind screen.
- **Audit status (Cycle 3 PASS)**: 5 GLBs `1.985 / 3.112 / 1.666 / 3.423 / 3.351 MiB` (all `<= 3.45 MiB`), 125 registered entries (5 GLB + 120 native trees), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, 0 road hits, 0 levitation, 0 wheel sink, 0 curb wavy, 0 progressive JPEGs/WebP/Draco/baked trees.


## Cycle 4 Delivered (Coordinator QA Fixes)
- **Camera truth & framing**: `refs/sv_camera_truth.json` headings manually re-aimed at the 1898 station + curved loop: commons_03 329°/2°, commons_05 323°/2°, commons_06 326°/3°, commons_08 341°/4°, commons_09 341°/4°. Backup kept at `refs/sv_camera_truth_orig_before_c4.json`.
- **Single authentic 1898 terminus**: retired duplicate `_add_altes_stationsgebaeude` (DOP orange rectangles are TSG Wilhelmshöhe clay tennis courts). `_add_besucherzentrum` (OSM `way/36992532`) is the sole historic station building.
- **TSG Wilhelmshoehe clay tennis complex** (`_add_tennis_courts`): 3 red-clay courts on the exact N (2 courts) & S (1 court) DOP rectangles, full white line kit, net posts/mesh nets, dark-green perimeter fence with windbreak band, ball shed, benches, retaining walls & steps from the elevated loop terrace.
- **Blue KVG Line 1 articulated tram** (`_add_kvg_tram`): 3 grounded articulated modules on the FSB rail-5 curve (s 34.5..61.0), blue body / white waist stripe, dark glazing with pillars + blue sliding doors, silver-grey roof + AC pods, diamond pantograph at 5.85 m wire height, front wrap windshield + amber LED `1 Wilhelmshoehe` sign + headlights, red tail lights, grounded bogies/wheelsets, 3 `vehicle` collision boxes.
- **Accurate open-air terminus** (`_add_tram_terminus`): ref-1 west platform (`rail_x - 1.80`, 1.34 m) & ref-2 east platform (`rail_x + 1.85`, 1.46 m) with granite curb + yellow tactile strip; giant steel/glass canopy removed (open sky + catenary wires), 2 one-bay dark-glass shelters, DFI amber LED board, platform clock with hands, `"1"`/`"2"` stop-ref signs, 2 blue name boards, bike racks, cobble forecourt + 3 stone steps.
- **Light flat-roof fix**: new `_add_flat_roof_cap`, `_add_roof_skylights`, `FlatRoofLightDE/WarmDE/GreenDE/ZincDE` materials; applied to all flat roofs and >4-edge pitched fallbacks across all blocks; bespoke pale/skylight roofs on Klinik main + wings, HR Studio, HR Office, Depot hall; terracotta Gutshof pyramid roof; slate Pfoertnerhaus pyramid roof.
- **Kurhessen-Therme**: brighter patinated `SpaCopperRoofDE`, new `SpaSilverRoofDE` vault crown + cross ribs and HVAC caps, zinc/silver deck membranes, brighter `SpaWaterDE`, extra skylights.
- **GLB split & street life**: 6 disjoint GLBs (`ks021_allee_east_ne` split into `ks021_allee_ne` 2.515 MiB + `ks021_hr_gutshof_east` 1.866 MiB); `_add_cafe_terrace` (7 tables, 21 chairs, parasols) on NE Allee; `_add_garden_fence`; 6 shop awnings; Mulang villa porches & downspouts; 220 native trees (+100); denser park lawns/gravel/wildflower beds/hedges; lamp-row placement hardened against floating heads.
- **Cycle 4 Audit PASS**: 6 GLBs `2.014 / 3.194 / 1.701 / 3.373 / 2.515 / 1.866 MiB` (all <= 3.45 MiB), 226 entries (6 GLB + 220 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6.
- **Cycle 4 Diagnostics**: `renders/cycle_04/diag_tram_terminus_1898.jpg`, `diag_kurhessen_therme.jpg`, `diag_tennis_courts_tsg.jpg`, `diag_terminus_loop_overview.jpg`, plus updated sheets.


## Cycle 5 Delivered (9.55 / 10, audit PASS)
- **SV camera truth polish (`refs/sv_camera_truth.json`)**: commons_03 (328.5°/5.2°/42.5°), commons_05 (323.0°/8.0°/59.0°), commons_06 (328.2°/11.5°/64.5°), commons_08 (342.5°/24.5°/83.5°), commons_09 (333.0°/25.5°/79.0°) — full octagonal 1898 turret + spire + needle unclipped across all 5 Commons station renders while keeping station left and blue KVG tram right.
- **KVG Line 1 tram (`ks021_park_tram_depot`)**: curved arched roof dome (`_add_arc_roof_shell`) on all 3 modules + cab nose, true 3D articulated diamond pantograph beams (`_add_beam_world3d`) meeting 5.86 m contact wire, `KVG 1` side livery decals on both sides, fleet number `631` on front nose, lower white accent skirt, tightened multi-axle bogies with explicit steel axles & hub caps.
- **TSG tennis complex (`ks021_park_tram_depot`)**: east chain-link fence posts every ~2.4 m + 1.82 m dark-green windbreak mesh screens (`CourtMeshGreenDE`) on all court fence runs, ball shed shifted to `(1584.2,-7034.6)` on pale gravel pad with gabled terracotta roof, white fascia & `TSG WILHELMSHOEHE` sign, pale gravel access path (`GravelPaleDE`) from tram square (1535.2,-6996.2) -> garden steps -> clubhouse/ball shed + east apron link.
- **Kurhessen-Therme (`ks021_therme_hero`)**: bold east-forecourt `KURHESSEN-THERME` entrance pylon/monument sign (`(1735.8,-6802.2)`) with sandstone/copper plinth, twin dark posts, double-sided PIL faces & copper infill bays; 4-hoop bike rack row (`1731.8,-6807.2..`); extra planters/benches; teal-glass/copper arrival canopy with `EINGANG / THERME` fascia; south brine pool expanded to 6 loungers, 4 parasols & 4 glass windbreak panels; roof mechanical plant lowered & parapet-merged with silver crown ribs, zinc louver vents & shoulder skylights.
- **1898 Besucherzentrum turret fix**: replaced flat horizontal spire ribs with true 3D sloped red beams flush along the 8 octagonal spire corners.
- **Mulang NW & Allee NE balance**: Mulang consolidated from 3.373 -> **3.152 MiB** (per-block 3.20 MiB cap, trimmed redundant hedges/porches/benches/downspouts); Allee NE enriched to **2.817 MiB** with 8 street-facing shopfronts (`BAECKEREI & CAFE`, `APOTHEKE`, `BLUMEN HAUS`, `FRISEUR STUDIO`, `BISTRO MULANG`, `BUCHHANDLUNG`, `EISCAFE VENEZIA`, `FEINKOST & WEIN`) with mullions/doors/PIL fascia/hanging blade signs, 8 apartment buildings with true 3D projecting balconies & metal railings, residential stoops/mailboxes, and +32 validated 2nd-row native trees (total 254 trees, 0 baked tris).
- **Global micro-detail**: crisp transom mullions on all windows win_h>=1.05 m; concrete entry stoops + canopies + wall mailbox banks on major residential blocks; spandrel divider & 2-floor cap on multi-story Erker bay windows.
- **Hygiene**: removed verified unreferenced orphan `ks021_allee_east_ne.glb`; all 6 GLBs <= 3.19 MiB; 260 registered entries; 0 errors/warnings/road_hits/levitation/wheel_sink/curb_wavy/mask_overlaps/baunatal_rz; sacred THA 6/6; `tree_close_outside=0`.


## Cycle 6 Delivered (9.7 / 10, audit PASS)
- **1898 station turret clock & gold crown**: `_add_clock_and_gold_crown` adds 4 cardinal porcelain/gold heritage station clocks with 10:10 dark hands, gold eave ring, 24 gold spire crockets, gold orb lantern, weathervane cross & gold spear finial; `commons_06` (13.0°/66.0°), `commons_08` (28.0°/86.0°), `commons_09` (29.0°/83.0°) pitch polished to keep full gold crown unclipped.
- **KVG Line 1 tram depth**: interior ceiling light strip & seat backrests behind side window glazing, front nose Route `1` roundel beside fleet number `631`, dark rail/wheel contact shadow strips on all bogies.
- **Kurhessen-Therme south brine deck & forecourt**: sea-green windbreak panels (`SpaGlassSeaGreenDE`) with east/west return wings, silver/copper top cap rails, stainless posts, 4 stainless towel caddies with folded towels + double cushioned day-bed; `diag_therme_forecourt` recalibrated to `(1758,-6790)` hdg 270°/4°/72° capturing pylon, bike racks, arrival canopy, foyer, rotunda and both pools.
- **Mulang NW 70/384 recovery**: transoms gated to `>=115 m²`, extra hedges/porches/benches consolidated, dedicated `(70,384)` asset tier under 3.25 MiB cap -> **3.140 MiB** (crisp 70/384 recovered).
- **NE Allee street life**: warm active interior shop-display textures + stall-riser aprons on all 8 shopfronts, 8 sidewalk A-frame timber/slate cafe chalkboard signs placed, geranium flower boxes on all 3D balconies.
- **Cycle 6 Audit PASS**: 6 GLBs `2.271 / 3.175 / 1.744 / 3.140 / 3.015 / 1.884 MiB` (all `<= 3.18 MiB`), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 7 Delivered (9.82 / 10, audit PASS)
- **1898 station turret clocks + copper gutters**: PIL-rendered ivory/gold clock dials with Roman numerals I–XII and 10:10 hands mounted proud of the octagonal gold bezel (fixing buried dial plane); patinated copper eave gutter ring, fascia troughs along all 11 roof edges, and 6 corner copper downspouts with collars & brackets.
- **KVG Line 1 tram**: front windshield divider mullion + dark privacy band + twin wipers; rear LED `1 Wilhelmshoehe` panel, center divider, Route `1` roundel with `631`, upper red markers; bogie axlebox housings & coil-spring stacks.
- **Kurhessen-Therme**: curved stainless brine-pool entry ladder + 3 submerged rungs + shallow tiled step benches with blue trim + `SOLEBAD 32 C` sign plate; warm softwash strips on pylon & arrival canopy.
- **East campus (Depot / HR / Gutshof)**: filtered two pathological ring-polygon LoD2 boxes (`ugAz` 187×144 m depot ring, `uguv` 95×28 m HR sliver) that were enclosing the yards; added 3 heavy rail buffer stops, mobile yard maintenance crane (wheels, outriggers, boom, sheave & suspended I-beam), 3 HR Studio satellite dishes + 2 HR Office relay masts + 1 dish, and 7 warm cast-iron amber lantern posts at Gutshof.
- **Mulang NW**: 41 selective east-facing solar PV arrays & flush skylights on flat & pitched roofs at 2.958 MiB (70/384 textures retained).
- **Cycle 7 Audit PASS**: 6 GLBs `2.075 / 3.113 / 1.525 / 2.958 / 2.796 / 1.841 MiB` (all ≤ 3.12 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 8 Delivered (9.88 / 10, audit PASS)
- **Clock dials**: aged-enamel patina wedges, gilt hour-marker dots, 10:10 heritage hands on turret faces.
- **KVG tram**: wheel metallic hubs + 4 radial spokes in vertical wheel plane.
- **Kurhessen-Therme**: FIXED water elevation bug on both pools (water now above tile slabs at deck_y+0.195 / sp_top+0.158); south brine mosaic tile grid + perimeter lip + stainless rinse-shower post.
- **East campus**: loaded Depot flat maintenance wagon on track 2 + 2 tool carts; Gutshof pergola festoon lantern strings (21 amber bulbs) + 6 warm paving light pools.
- **Mulang NW**: 4 varied flat-roof membrane tones + 20 ridge cowl vents & flue skylights.
- **Cycle 8 Audit PASS**: 6 GLBs `2.093 / 3.072 / 1.525 / 3.005 / 2.796 / 1.916 MiB` (all ≤ 3.07 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 9 Delivered (9.91 / 10, audit PASS)
- **Mulang NW**: cornice bands on all flat-roof Mulang blocks (>=110 m2) + paired timber/sage shutters & sandstone lintels on 10 corridor-visible apartment blocks (146 elements).
- **KVG tram**: interior floor strip (`TramFloorDE`), standing-passenger silhouettes & yellow grab-rail stubs behind glazing.
- **Gutshof**: softened lantern amber & light-pool paving discs for midday day-vs-dusk balance.
- **Cycle 9 Audit PASS**: 6 GLBs `2.093 / 3.095 / 1.525 / 3.053 / 2.796 / 1.916 MiB` (all ≤ 3.10 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 10 Delivered (9.93 / 10, audit PASS)
- **1898 turret**: sandstone spandrel brackets, pediment mouldings around dials, 16 dentil blocks (4 gilt) under eave ring.
- **KVG tram**: driver cab seat/headrest/console/lever behind windshield + subtle warm LED backing behind front destination.
- **Therme pools**: `PoolShallowDE` shallow-depth gradient bands, 3 lane-line strips in main pool, stainless ladder wall escutcheon brackets.
- **Depot yard**: 3-tier sleeper pile, steel rail jack, copper cable coil & rail offcut beside crane (platform ribbon step 3.0, depot cap 3.10 MiB).
- **Gutshof**: 6 hanging flower baskets on pergola beams & lantern posts.
- **Cycle 10 Audit PASS**: 6 GLBs `2.099 / 3.052 / 1.525 / 3.056 / 2.796 / 1.966 MiB` (all ≤ 3.056 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 11 Delivered (9.95 / 10, audit PASS)
- **1898 turret**: 8 gilded console scroll brackets + sandstone dentils under drum base; 4 glazed teal corner lanterns with copper caps.
- **KVG tram**: roof AC louver fin banks (10/module) + warm interior night-glow strips behind glazing.
- **Therme main pool**: 2 corner stainless re-entry handrails + shallow bench silhouette band.
- **Depot yard**: trackside workbench + vise + tool crate + 4 safety cones.
- **Gutshof**: 2 hanging baskets on garden wall + 'GUTSHOF MENU' chalkboard A-frame easel.
- **Mulang NW**: 3 roadside twin-mailbox clusters.
- **Cycle 11 Audit PASS**: 6 GLBs `2.105 / 3.018 / 1.525 / 3.070 / 2.796 / 1.986 MiB` (all ≤ 3.07 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 12 Delivered (9.96 / 10, audit PASS)
- **1898 turret**: 4 sandstone garland friezes with gilt/ivory medallions on diagonal drum faces.
- **KVG tram**: seat-back silhouettes, stainless strips & rounded headrest caps behind side glazing.
- **Therme main pool**: 3 floating coloured pool rings, floating foam noodle & deck-side timber noodle rack with 3 noodles.
- **Depot yard**: stacked steel rail sections on dunnage + 4-tier wooden pallet stack.
- **Gutshof**: timber beer-garden menu board + 3 timber planter boxes with flower domes along garden wall.
- **Mulang NW**: 3 white picket garden gates at clear villa sidewalk spots.
- **Cycle 12 Audit PASS**: 6 GLBs `2.132 / 3.099 / 1.525 / 3.089 / 2.796 / 2.006 MiB` (all ≤ 3.099 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.


## Cycle 13 Delivered (9.97 / 10, audit PASS)
- **1898 turret**: 4 quatrefoil bosses on diagonal drum pilasters + 3 dark-slate spire banding rings.
- **KVG tram**: stainless wheel-rim highlight arcs (1/wheel, budget-tuned; spokes trimmed 4->2).
- **Therme main pool**: 4 edge skimmer grates + red/white lifebuoy ring on NW windbreak post.
- **Depot yard**: steel tool locker cabinet + pair of 200 L ribbed oil drums.
- **Gutshof**: 2 oak barrel beer tables with steel hoops & 4 round stools.
- **Mulang NW**: 4 clipped box-hedge topiaries on timber plinths.
- **Cycle 13 Audit PASS**: 6 GLBs `2.154 / 3.099 / 1.525 / 3.099 / 2.796 / 2.029 MiB` (all ≤ 3.099 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`. Note: depot GLB compacted to jq=54/256 to stay under its 3.10 MiB cap.


## Cycle 14 Delivered (9.98 / 10, audit PASS)
- **1898 Besucherzentrum**: sandstone eaves frieze brackets along longer fascia edges.
- **Therme south brine pool**: east-side stainless step handrail.
- **Depot yard**: blue/white steel yard signboard + yellow/steel ground hose reel.
- **Gutshof**: 2 more oak barrel tables + 5.3 m white picket fence segment (8 pickets, 2 rails, 3 posts).
- **Mulang NW**: varied roll-blind tints on ~55% of corridor-visible bay windows.
- **Budget**: depot geom 2.78→2.74 MiB (hedge & seat trims), 3.047 MiB (jq=54/256); Mulang 3.030 MiB (jq=66/352).
- **Cycle 14 Audit PASS**: 6 GLBs `2.159 / 3.047 / 1.525 / 3.030 / 2.796 / 2.050 MiB` (all ≤ 3.05 MiB), 260 entries (254 native trees), 0 road hits / levitation / wheel sink / curb wavy, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, `tree_close_outside=0`.

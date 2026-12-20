# KS-018 — Kongress Palais / Wehlheiden Nord: Architecture Notes (Cycle 2)

## Location & Terrain
- Sector bbox: `[3850, 4300, -7380, -6950]`, anchor `[4145, -7080]`, tiles `[407..408, 385..386]`.
- Terrain: 171.92 m – 199.84 m ASL (~28 m relief), sloping down toward Friedrich-Ebert-Straße / west.
- Key streets: Friedrich-Ebert-Straße (E-W arterial with tram tracks), Bismarckstraße, Baumbachstraße, Kattenstraße, Diakonissenstraße, Geysostraße, Aschrottstraße, Breitscheidstraße, Heinrich-Plett-Straße.

## Visual Reference Findings & Cycle 2 Implemented Geometry
1. **Kongress Palais Kassel (Stadthalle, LoD2 h=35.4 m, area 4887 m²)**:
   - Main hall (`x 4099.5..4131.5, z -7180..-7111.5`) with true sloped hipped dark-slate roof (`add_hip_roof`), overhanging eaves, copper ridge beam, raised secondary mansard crown + central copper lantern/cupola/brass finial, N/S slate dormers with arched windows, 5-floor arched window arrays (`add_true_arched_window`) with curved tops and keystones, corner/intermediate pilasters, and heavy stone entablature/cornice.
   - Grand north colonnaded portico (`x 4104.5..4126.5, z -7113.5..-7101.2`): 6 monumental columns + capitals/bases, side return columns, entablature + dark frieze, thick triangular pediment with copper slopes, medallion/brass relief, acroterion, 8 broad granite steps, and deep bronze-framed glazed portal with canopy.
   - West wing (`4076.5..4099.5, -7185..-7137`) and East wing (`4131.5..4153.5, -7186..-7137`): sloped hipped slate roofs, copper ridges, arched windows, N dormers, and east wing north colonnade portico (4 columns + entablature).
   - **Aschrottflügel** (`4155..4190, -7180.5..-7149`): stepped sandstone hall (h=12.6 m) with hip slate roof + modern glazed atrium foyer box with entablature.
   - **Kolonnadenflügel** (`4098.5..4131.5, -7222..-7180.6`): colonnaded wing with hip slate roof, east/south colonnades, and arched windows.
   - **Butter-yellow neoclassical forecourt pavilions** (`build_yellow_stadthalle_pavilion`, two elevated structures at `4105.4,-7059.6` and `4122.7,-7059.3` on `Kunsttempel` footprints): butter-yellow walls, pale corner pilasters, front 4-column colonnade portico, thick triangular pediment with medallion, pitched clay-tile roof, 3 arched north/south windows + 2 side windows each, bronze-framed central portal, 5-step front stair, buried foundation skirt & collision boxes.
2. **Bespoke Jugendstil corner palace `Friedrich-Ebert-Str. 171` (`build_fes171_hero`, NE sub-block)**:
   - Exact 16-vertex OSM/LoD2 footprint (`x 4157.6..4190.6, z -7067.5..-7045.5`, h≈24.8 m, 5 floors).
   - Warm cream/ivory stucco rusticated ground floor with 3 shopfront bays (`CAFE PALAIS`, `ATELIER`, `APOTHEKE`) + ornate main portal with bronze canopy & piers.
   - Dense 9-bay x 4-floor white-framed windows with 3D sills and classical lintels on north, plus east/south/chamfered-facade window grids and heavy cornice bands.
   - Paired curved corner bay towers (NE `4188.4,-7065.3` & NW `4160.2,-7065.5`): 10-seg dressed-stone oriels, corbel bases, 4 trim rings, vertical ribs, 4 floors x 3 wrapped windows, clay bell domes + brass finials.
   - Wrought-iron balconies on north floors 2 & 3 (slabs, rails, 9 balusters, side returns).
   - Red clay mansard roof (`add_mansard_roof`, `h_low=3.4, h_top=2.1`) + wavy Baroque/Jugendstil central gable (pilasters, stepped volute cheeks, oculus, finial), 4 north mansard dormers, 3 stone chimneys.
3. **Stadthallengarten & Forecourt**:
   - Lower forecourt + upper terrace granite slabs with buried skirts, continuous dark-granite axial promenade from FES tram stop to grand steps.
   - Twin formal grass lawn parterres + west/east side lawns.
   - Tiered circular stone fountain at `4141.5,-7122.5` (dark granite apron r=4.9 m, lower basin/water r=3.65 m, pedestal + middle bowl/water, upper bowl/water, brass finial to +4.25 m).
   - 12 organic trimmed hedge segments (`privet_trimmed`, alphaMode=MASK), 10 German park benches, 8 hex concrete planters with shrubs, 6 drop-post bollards, Deutsche Post box, glass recycling bank, and 12 native trees (`linden`/`oak`).
4. **Kongress-Palais/Stadthalle Tram Hub (Friedrich-Ebert-Straße)**:
   - Two raised granite platforms (`x 4101.4..4130.0`, north `z -7075.5..-7071.5` and south `z -7085.7..-7081.5`) with dark curb coping and yellow tactile guide strips.
   - 2 `de_glass_dark` twin-bay shelters, 2 digital KVG departure display boards, 4 NVV stop pylons, 2 benches, 4 StVO signs (H/Z205).
   - 6 catenary masts (3 north / 3 south, arms 5.8 m, insulators) + overhead contact wire spans along corridor.
   - 8-stripe zebra crosswalk + 2 flush `RM_StopBarDE` stop bars at `x 4136.2..4139.8`, plus LED lamp row along FES/Aschrottstraße.
5. **Sunday Hotel Kassel (former H4 Hotel, h=50.0 m)**:
   - Main tower (`4051.5..4075.5, -7211.2..-7148.5`, 14 floors) with full multi-bay white-framed window grids on all faces, dark ground band, 4 horizontal blue-grey glass ribbon bands with dark trim caps, 4 white vertical corner piers, east entrance canopy with columns, rooftop mechanical crown + gold `SUNDAY` rooftop sign, plus 7-floor west podium (`4029.5..4051.5, -7175.8..-7162.5`).
6. **Parkhaus Stadthalle**:
   - 4 perimeter concrete wings (`W 4164..4168`, `S 4163.5..4213.5,-7097.5..-7093`, `N 4175.5..4213.5,-7121.5..-7116.5`, `E 4209..4213.5`) carefully clear of live FSB internal service aisles; open-deck dark horizontal slot bands with concrete mullion dividers at 2 deck levels, intermediate floor slab ledges, parapet coping, and entrance sign box.
7. **Rosenkranzkirche (h=35.9 m, far east)**:
   - Gothic nave (`4254.5..4293.0, -7115.5..-7097.5`) with steep slate gable roof, rusticated dark base band, 12 buttresses (N & S) with pinnacles, 10 tall lancet windows, rose-window relief, main north portal + steps, octagonal apse (`4253.5,-7106.5`), north transept wing with gable roof + large lancet + corner pinnacles.
   - East bell tower (`4294.0..4303.5, -7112.0..-7095.5`): 4 corner buttresses with pinnacles, 4 string courses, clock/rose medallions on all 4 faces, paired belfry louvers on N/W/E, lower lancets, 4 corner pinnacles at spire base, pointed slate pyramid spire + brass cross finial.
8. **Rathaus 2**:
   - 3-wing modernist civic complex (`3922..3960,-7138.5..-7125.5`; `3909..3922,-7161..-7125.5`; `3922..3968,-7161..-7151.5`), 3 floors, ribbon windows, flat roof + rooftop mechanical penthouse.
9. **Wehlheiden Nord / Vorderer Westen Gründerzeit perimeter blocks**:
   - Deduplicated frame enumeration (`bh.n_edges`) eliminates 4x duplicate windows.
   - Full-floor multi-bay window grids (~3.7 m bay spacing primary, ~4.8 m secondary), pitched clay/slate roofs on residential blocks, `add_erker_bay` projecting polygonal bay windows on ~22% of residential primaries, lighter plinths on cream/ochre plaster, and varied shopfront awnings/signage.

## Sub-Block Partition (5 disjoint Tier-1 GLBs <= 3.45 MiB)
- `ks018_hero_palais.glb` (3.391 MiB, 85,039 verts): `[4020..4220, -7235..-7080]` — Kongress Palais complex, yellow forecourt pavilions, Stadthallengarten + fountain, tram hub, Sunday Hotel, Parkhaus, 12 native trees.
- `ks018_north_wehlheiden.glb` (1.952 MiB, 32,404 verts): `x < 4105, z >= -7080` — NW Gründerzeit blocks, street greenery/lamps/hedges/signs, 12 native trees.
- `ks018_north_east_blocks.glb` (2.094 MiB, 37,907 verts): `x >= 4105, z >= -7080` — FES 171 Jugendstil palace + NE Gründerzeit blocks & shops, street greenery, 12 native trees.
- `ks018_west_rathaus.glb` (2.107 MiB, 33,720 verts): `x < 4215, z < -7080` non-hero — Rathaus 2 + western/Aschrottstraße south blocks + Aschrottstraße tram platforms/tactile/shelter/pylons/catenary, 15 native trees.
- `ks018_south_rosenkranz.glb` (1.912 MiB, 31,718 verts): `x >= 4215, z < -7080` — Rosenkranzkirche hero + eastern/southern blocks, 12 native trees.

## Cycle 2 Audit Summary
- `audit_cycle_02.json`: PASS, 0 errors, 0 warnings, 5/5 GLBs pass, `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`.
- Registration: 65 KS-018 entries (5 GLBs + 60 native trees), 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6 intact, legacy `kassel_kongress_palais_wehlheiden` superseded.
- Visual score: **6.8 / 10.0** (up from 5.4 in Cycle 1).


---

# Cycle 3 Architecture Updates (Score 8.2/10)

## Kongress Palais Roof & Facade Integration
- Main hip `ridge_frac=0.22` (longer ridge `-7165.24..-7126.26`). Integrated slim secondary slate mansard + copper hip crown (`x 4113.35..4117.65, z -7155.5..-7136.0`, base `y_main_eave+6.35`, `h_low=2.6`, `h_top=1.65`, `inset=0.85`) starts flush within main hip slope — no stepped-box protrusion. Copper ridge vents flank crown; 2-tier copper lantern with glazed slit lights and brass finial on top (`y_main_eave+10.6..+16.2`).
- Copper half-round eave gutters on all 4 main-hall eaves + west/east wing eaves; 8 main-hall vertical copper downspouts + 6 wing downspouts; south (`S`) roof dormer arched windows added.
- Added watertight full-height `palais_sandstone_de` main-hall wall box (`gmin-1.8` to `y_main_eave`, 1.5cm proud) enclosing all 4 facades behind arched windows.
- Kolonnadenflugel south facade (`z=-7222.0`): 6 true arched windows + heavy south cornice + 3 vertical pilaster strips.

## Friedrich-Ebert-Str. 171
- Paired corner oriels upgraded to 14-segment drums with 12/14-seg corbel & trim rings; facet-aligned curved windows (white frame + THA7 glass per outward facet), slim ivory pilaster ribs, sills.
- `add_curved_gable` sculpted 13-band concave-convex Baroque volute gable with cream stucco body, pale-yellow raised curved profile trim ribbons on front & back, octagonal radial oculus (THA7 glass + frame spokes), pedestal finial, brass orb & spike.
- East facade: ivory rusticated base, 3 stone joints, 2 arched ground windows, central arched portal + dark/bronze canopy on posts, stone pilasters, 2 wrought-iron balconies (floors 2 & 3), attic dentil frieze, NE corner orange finial.
- South/chamfer/west facades: rusticated bases, string courses, arched ground windows, triangular window pediments (floors 3/4), chamfer string courses/glazing/floor-3 balcony, corner pilasters, west arched ground windows & pilasters.

## Stadthallengarten, Promenade & Fountain
- Replaced stepped boxes with `add_graded_surface` graded terrain-conforming slabs (forecourt, upper terrace, twin formal lawn parterres, side lawns) and a continuous 16-station x 2-column axial dark-granite promenade ribbon (`x 4112.6..4118.4, z -7135.5..-7090.0`) lifted +0.22m with flush vertical buried kerb skirts.
- Fountain (`4141.5,-7122.5`): central aerated jet to `fy+6.75`, crown of 4 upper-bowl jets (`fy+3.46..+4.85`), 6 middle-bowl jets (`fy+2.22..+2.95`) with double-sided arcing water-curtain spouts to lower basin (`water_jet_de`); 16-facet circular stone seating rim (`r 3.90..4.64`, top `fy+0.56`, buried base `fy-0.85`) with 4 cardinal gangway gaps + raised granite divider blocks.
- 8 compact organic hedge segments (~105m) framing lawn parterres (kept hero GLB within budget).

## Tram Hub, Rails & Markings
- Branded bright shelter ad panels facing track: `KONGRESS PALAIS` (blue/yellow), `STADTHALLE KASSEL` (red/white), `KVG KASSEL` (yellow/black), plus bright side lightbox end-caps with `ad_panel_blue/red/yellow_de` backing frames.
- `RM_TramRailSteel` high-contrast steel decals (1.44m gauge pairs, +0.020m over exact GM_ASPHALT, 0.096m wide): 138 tris in hero GLB along Friedrich-Ebert-Strasse (including curved junction), 98 tris in west_rathaus GLB along Aschrottstrasse.
- Zebra crosswalk widened to 9 bars (0.92m x 5.2m, `x 4135.4..4140.6`, `z -7069.8..-7087.4`); stop bars widened to 0.8m x 7.2m.

## Rosenkranzkirche Apse & South Transept
- Apse octagonal rebuild: 8-facet sandstone body, dark rusticated base ring, pale eave cornice, 8 corner buttress-pilasters with gable caps, 5 outward lancet windows (west/north/south), true 8-facet slate cone roof (R=4.12 at `gmean+15.27` to apex `gmean+19.75`), eave fascia rims, hip ribs, apex boss + brass cross.
- New south transept wing (`x 4272.5..4285.5, z -7120.4..-7115.5`, eave +14.8, ridge +18.2m): sandstone walls, rusticated base, heavy cornice, pitched slate gable roof, E/W/S gable triangles, south gable oculus louvre, central south lancet + 2 flanking lancets, E/W side lancets, 2 corner buttress-pinnacles, ridge beam; nave south buttresses skipped inside transept span.

## Sunday Hotel Street Signage
- North face `SUNDAY HOTEL` gold-on-dark fascia at floor 3-4 (`10.4x1.96m`) + floor-7 strip; 2 double-sided east projecting marquee blade signs (`4.0x0.96m`); 4 vertical `SUNDAY` gold lightbox plates near NE corner; north street-level glazed lobby portal + dark canopy on columns + portal `SUNDAY HOTEL` fascia (`7.0x1.32m`).

## Cycle 3 Audit Summary
- `audit_cycle_03.json`: PASS, 0 errors, 0 warnings, 5/5 GLBs pass (`hero` 3.344 MiB, `NW` 1.948 MiB, `NE` 2.222 MiB, `SW` 2.101 MiB, `SE` 1.965 MiB), all `road_hits=0`, `levitation=0`, `wheel_sink=0`, `curb_wavy=0`.
- Registration & Global PASS: 65 KS-018 entries, 0 mask overlaps, 0 Baunatal overlaps, sacred THA 6/6, legacy superseded.
- Honest Visual Score: **8.2 / 10.0** (Cycle 2: 6.8).


# KS-018 Architecture Updates — Cycle 4 (Score 8.8/10)

## Global Typography & StVO Atlas Fix
- Host lacks DejaVu/Liberation fonts, so `mapkit.core._load_font()` fell back to 10 px bitmap font (blank shop signs & missing "30"/"H" glyphs). Installed `_install_crisp_fonts()` in `build_ks_018.py` overriding `mapkit.core._load_font` + `MaterialBank.make_shop_sign_tex` with NotoSans-Black/Bold/Regular scalable fonts before building, deleted stale cached atlases, and regenerated.
- `make_wide_sign_tex()` now writes baseline SOF0 JPEG via `_save_baseline_jpeg` (1024x96 / 1024x160 / 768x128) and always regenerates from Pillow, guaranteeing fresh glyphs embedded in hero GLB (`KONGRESS PALAIS`, `SUNDAY`, `SUNDAY HOTEL`, `PARKHAUS`).

## Sunday Hotel Kassel — Full U-Shaped OSM Rewrite (Section 10)
- Tower: `x 4052..4076, z -7211.6..-7183.4`, 14 floors x 3.05 m, eave ~241.3 m; THA7 window grids on all 4 faces (6/7 bays), dark sill/cornice bands, 4 blue-grey glass ribbon belts, ivory corner piers, roof plant boxes, roof crown `SUNDAY` signs (S + E), high `SUNDAY HOTEL` fascia (S), east mid strip, red LED beacon fins.
- Shoulder (3 fl, z -7183.5..-7179.0), mid wing (8 fl, z -7179.4..-7169.8) with glass bands and visible S `SUNDAY HOTEL` sign east of SW wing, SW wing (7 fl, z -7169.9..-7162.0) with west-half glazed lobby + canopy, neck (6 fl, z -7162.2..-7157.2) with south glazed lobby/portal + bright `SUNDAY HOTEL` fascia (proud of wall plane z -7156.75) + upper `SUNDAY` blade at floor 3/4 groove, plus windows on all upper faces.
- Open porte-cochere canopy (z -7157.25..-7150.45, y 197.45..198.05) on 4 grounded bronze/stone columns + east drop-off canopy (x 4062.8..4076.6, z -7154.05..-7150.45) on 6 columns with low glazed bar pavilion underneath (camera `sv_commons_01` now has open sightline to courtyard & Palais; previously enclosed in solid box/blank wall/orphan balcony).
- Conservatory annex (`woXI`, x 4043.4..4050.8, z -7162.2..-7157.4) glass box + mullions + roof cornice + collision box. Removed duplicate compact boxes for `woXL/woXK/woXI`; bespoke hero skip list includes `woXF/woXL/woXK/woXI`.

## Kongress Palais Portico Terrain Fix & Enrichment
- Terrain-anchored portico (`port_ground = ground_y(4115.5,-7105)` ~190.6 m, `p_floor_y ≈ 193.1 m`): 12 alternating `plaza_granite_de`/`plaza_dark_granite_de` steps descending to live FSB slope with buried base `st_gmin-1.6`, grounded sandstone cheek walls + caps, deck buried podium, 6 columns + side returns, entablature + dark frieze, gilded `KONGRESS PALAIS` frieze quad, deep recessed pediment tympanum with 12-gon laurel wreath + brass rays + flanking reliefs + raking cornice + apex/end acroteria, bronze/glowing entrance lanterns at top & bottom landings.
- Slate roof material kept blue-grey `(0.25,0.28,0.31)` (warm-brown test reverted).

## Friedrich-Ebert-Str. 171
- `add_curved_gable` natural cubic-spline resampled to 23 bands + octagonal raised spiral volute scroll bosses on both cheeks; attic stone balustrade with handrail/base/balusters & copper-ball end piers; outer-bay relieving ground arches on Diakonissenstrasse; gilded roof crest + 7-ray sunburst above finial; copper-bud corner roof finials.

## Parkhaus Stadthalle
- Central stair/lift core (x 4190.1..4194.9, z -7108.6..-7104.7) topped 0.42 m above deck (buried p_base), cap + glazed slots + floor bands; 10 court support columns; N/S/E/W roof parapet guardrails + posts; 2 inner-court deck guardrails per level; ramp lane guardrails at x 4207.45..4207.70; 10 terrain-conforming stall dividers + cross-aisle stripe via `RM_CrosswalkStripeDE`; blue `PARKHAUS` sign (crisp atlas).

## Stadthallengarten, Tram Hub & Furniture
- 20-sector 16-segment granite fountain seating rim with 4 cardinal gangways, radial granite walkways framing fountain terrace, hedge gaps opened toward promenade.
- Compact low-poly helpers: `add_compact_park_bench` (concrete feet, GalvSteelDE frames, FurnDE_Timber slats, ~150 verts) and `add_compact_nvv_pylon` (H StVO plate, timetable vitrine aligned with facing via `yaw_box = -yaw - 90`, mini bin). 8 + 4 fountain benches, 4 platform NVV pylons, 2 platform benches. Fixed `add_safe_stvo_sign` front/back winding + per-cell atlas UVs.

## Perimeter Gründerzeit Blocks & Tree Canopy
- `add_compact_building`: palette rotation (ochre/rose/sage/sand/sienna/ivory/cream), frame/shutter/header variety, projecting floor string courses + double eave cornice, pitched-roof dormers (both slopes) + ridge brick chimneys, 5-colour fabric awnings overlaying shopfronts, expanded FES-row shopfronts.
- `EXTRA_TREES`: +162 validated native trees (linden/oak/birch/conifer) across hero 53, NW 80, NE 4, SW 21, SE 4 -> **222 total** (min sep ≥ 6.65 m, 0 asphalt, 0 building overlaps). `add_extra_trees_for_zone()` called per sub-block.

## Cycle 4 Audit Summary
- `audit_cycle_04.json`: PASS, 0 errors, 0 warnings; 5/5 GLBs: hero 3.039 MiB / 75,260 verts / 4,862 comps, NW 2.878 MiB, NE 3.026 MiB, SW 2.946 MiB, SE 2.749 MiB; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive JPEG/WebP/Draco/baked trees/FS_COLLIDER/emissive pads.
- Registration: 227 KS-018 entries (5 GLBs + 222 trees); global PASS: 40,382 entries, 20,447 masks, mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.
- Honest Visual Score: **8.8 / 10.0** (Cycle 3: 8.2).


## Cycle 5 Upgrades
- **Sunday Hotel**: 1024x320 gilded `SUNDAY HOTEL` fascia band on mid-wing south wall (195.6..199.2); lowered neck fascia + warm cove strip; ivory soffits + recessed yellow LED strips on both canopies; `add_graded_surface` granite forecourt (4051.3..4076.2, -7157.1..-7147.8); 8-pier warm ivory balustrade with 3 balusters/bay, buried bases & brass ball finials along z=-7152.15; double-sided vertical `SUNDAY` blade (`make_vertical_sign_tex` stacked NotoSans, 160x800) hanging from east canopy edge with twin hanger straps, brass caps & LED under-strip.
- **Garden & fountain**: 20-seg light-granite apron + pale marble kerb, pale limestone basin with dark band, ivory bowls & rim tops, bolder brighter `water_jet_de` jets/cascades; 4 flower-bed strips (`flower_red/yellow/purple/rose_de`) in lawn parterres; 2 hero trees relocated to open sv04 sightline; Palais main-hall inner courtyard E/W walls + north rear wall given arched sandstone window rows.
- **FES 171**: `add_curved_gable` n_pts 23->29, 16-seg double volute scroll rings + brass stud bosses, 12-gon oculus; crest thickened (5 bars 0.40 m spacing, twin crossbars, brass end knobs, central spear + orb + weathervane, 9-ray sunburst R=1.04 m, flanking brass finials).
- **Perimeter roofscape**: `roof_clay_brown_de` / `roof_clay_ochre_de` Poly Haven tinted variants (256px, perimeter GLBs only) + slate mix; flat-roof deck overlays (`roof_zinc_de`/`plaster_grey_de`/`roof_slate_de`) + twin rooftop vent stacks; pitched-roof galvanized ridge vent cowls.
- **Parkhaus**: dark steel + yellow top/mid rail court guardrails, roof parapet rails, ramp barriers, black/yellow court column wraps, 0.20 m stall stripes + north cross-aisle stripe, hazard-yellow core roof crown & entry frames, blue `PARKHAUS` signs (west fascia + core N/S), yellow `P 1` / `P 2` markers.
- **StVO & Rosenkranzkirche**: all 8 tram-stop StVO plates oriented across FES (verified normals); 4 peripheral sign yaw units fixed. Church: corrected N/S lancet faces (were buried), added `add_rose_window` radial rose windows on 4 tower faces + SW nave wall, apse mullion/transoms/hood ribs/trefoils, recessed south portal + pointed pediment, south belfry louvers, S/E tower lancets.
- **SW canopy**: +52 validated native trees (EXTRA_TREES['sw'] -> 274 total, 55 in SW target box).

## Cycle 5 Audit Summary
- `audit_cycle_05.json`: PASS, 0 errors, 0 warnings; 5/5 GLBs <= 3.42 MiB: hero 3.2233 MiB / 81,571 verts, NW 2.9499 MiB, NE 3.1718 MiB, SW 3.0464 MiB, SE 2.9085 MiB; road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0; 0 progressive JPEG/WebP/Draco/baked trees/FS_COLLIDER/emissive pads.
- Registration: 279 KS-018 entries (5 GLBs + 274 native trees); global PASS: mask_overlaps=0, baunatal_overlaps=0, sacred_THA=6/6, tree_close_outside=0.
- Honest Visual Score: **9.1 / 10.0** (Cycle 4: 8.8).

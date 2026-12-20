# KS-079 — Wolfsanger / Fulda & Ortskern — Architecture Notes

## Sector Profile
- Bbox: `[8350, 10400, -9100, -8000]` (2050 m E-W × 1100 m N-S), anchor `[9375, -8550]` (y=162 m).
- Terrain relief: 132.9 m to 193.3 m (~60 m climb from the Fulda floodplain SW/NW to the Osterberg / eastern hills NE).
- **Cycle 2 layout: 8 disjoint sub-block GLBs** (`<= 2.20 MiB` each, all verified 100% PASS in `qa/audit_cycle_02.json`):
  1. `ks079_s1_sw_fulda` `[8350, 9150, -8600, -8000]`: Fasanenhof 53.5 m Y-plan high-rise, waterworks digester tank + open aeration basin rim, Edeka Getränkemarkt, Fuldatalstraße SW, riparian floodplain belt.
  2. `ks079_s2_ortskern_w` `[9150, 9380, -8600, -8000]`: Baroque **St. Johannis Kirche** (nave + polygonal choir + eingestellter Westturm with welsche Haube/spire + gold cross, buttresses, arched windows) + exact 16-pt Gemeindehaus + Kirchplatz cobbles/low wall/benches/planters + picket fences + privet hedge.
  3. `ks079_s3_ortskern_mitte` `[9380, 9660, -8600, -8000]`: Zeppelinstraße south/central Ortskern houses, shops with awnings, garages, stop furniture.
  4. `ks079_s4_ortskern_ost` `[9660, 10400, -8600, -8000]`: Ortskern east, Wolfsanger stop plaza, Fulda floodplain riparian tree belt + gravel footpath.
  5. `ks079_n1_osterberg_w` `[8350, 8835, -9100, -8600]`: Osterberg western hillside residential.
  6. `ks079_n2_osterberg_m` `[8835, 9292, -9100, -8600]`: Osterberg middle hillside + Hörnebachweg.
  7. `ks079_n3_schule_friedhof` `[9292, 9695, -9100, -8600]`: **Alexander-Schmorell-Schule** multi-wing red-brick campus (east/north/west/south wings, inner courtyard paving, entrance canopy/glazed doors, flat-roof skylights/HVAC) + L-plan Turnhalle sRR3 + **Friedhofskapelle** with bell turret, gravel path and headstone rows.
  8. `ks079_n4_osterberg_ost_garten` `[9695, 10400, -9100, -8600]`: Gärtnerei Malkomes (6 translucent glasshouses with mullions/ridges/glass gables, timber & brick barn with hayloft doors, Hofladen shopfront/awning) + Osterberg east.

## Building Coverage & Budget Strategy (Cycle 2)
- 1,312 real LoD2/OSM buildings (excluding garages/sheds/roofs/digesters/greenhouses/huts < 20 m²). Lean 4-sided emitter (~95–160 verts/bldg): warm plaster/brick palette, gable/hip/flat roofs with dormers & chimneys on medium/large houses, framed THA7WindowAtlasDE windows (4–12/bldg), doors & shopfront awnings.
- **~1,290 / 1,312 real buildings emitted (~98%)** + ~170 lean garages; 8 hero customs; 178 native `tree_*_lod1.glb` trees; ~56 lamp positions; 69 sidewalk+curb runs.
- Strict curb-wave gating: sidewalk runs use 0.85 m dense knots and are rolled back if 1 m-bin median curb-top step > 0.032 m or curvature > 0.055 1/m (guarantees `curb_wavy == 0`).

## Visual Reference Findings (DOP20 + Commons Street Refs)
- DOP20 aerial: Fulda green floodplain along west/southwest edge; waterworks circular digesters SW; dense village center SE along Fuldatalstraße/Wolfsangerstraße/Zeppelinstraße; red-brick school campus on high plateau NE; long parallel glasshouses + nursery barns far NE.
- **St. Johannis Kirche**: 1725 baroque Saalbau, eingestellter Westturm ~25 m with welsche Haube, polygonal choir; warm sandstone/plaster.
- **commons_01 (Zeppelinstraße)**: concrete curb, narrow paved sidewalk, NVV H-stop pole, hedges, 2-storey plaster houses with red clay gable roofs.
- **commons_03 (DOP20 tile)**: school campus and red roofs in Ortskern East.
- **commons_04/05 (Friedhof Wolfsanger)**: sidewalk, NVV pole, mature linden/oak trees, chapel & headstones.
- **commons_06–09 (Meierstraße)**: sloped residential street, curbside sidewalks, linden street trees, warm plaster/brick multi-family houses.
- **commons_10 (Schule Wolfsanger)**: hillside road with red-brick Alexander-Schmorell-Schule and houses.

- **Cycle 3 update (8 disjoint sub-block GLBs, all <= 2.20 MiB, `audit_cycle_03.json` 100% PASS):**
  - School campus (`n3`) rebuilt to **exact LoD2 sub-polygons**: 13 orthogonal wings (west upper/bar/mid/lower/SW-ext/link, east main/top-bar/low, SE connector, north connector) + rotated **SE diagonal arts wing** (-68°, 31×12 m) + 2-block L-plan Turnhalle + courtyard lawns/sports court/paving/bike shelter/benches/8 trees + glazed entrance canopy + "ALEXANDER-SCHMORELL-SCHULE" fascia. All 14 hero colliders registered.
  - `emit_building` gained `deep=True` corridor mode (multi-bay framed THA7 windows, projecting stone sills/lintels, mullion crosses, louvered shutters, gable attic windows, extra dormers) applied to 152 street-near corridor houses across all blocks, plus `sign_specs` (27 crisp Liberation/DejaVu TrueType baseline JPEG fascia signs across OSM POIs + village generic signs) and small-shift fallback rescuing irregular buildings (Wirtshaus Patte `way/235022878`).
  - Sidewalks 69 -> **81 runs** (s1 13, s2 11, s3 13, s4 13, n1 7, n2 7, n3 7, n4 8) with 16-knot (~13 m) chunks and block street priority.
  - **4 glass NVV bus shelters** at OSM `shelter=yes` platforms (s1 Am Fasanenhof + Wolfsgraben, s2 Kirche Wolfsanger, s4 Wolfsanger), each with unique collider id + NVV H-pylon + slim bench.
  - **Fulda embankment** (`add_fulda_embankment`): dressed-stone retaining wall (~0.85 m above shelf, buried footing), stone cap, iron railing (2 rails + posts every ~11 m) and riverside timber benches along dry shelf — s3 466.3 m/86 posts/6 benches, s4 534.9 m/102 posts/8 benches; plus 2 wild-reed hedges (s4) and 392.7 m dressed-stone rim around SW floodplain pond (s1). ZERO opaque water quads (live Sierra Water fully uncovered).
  - **396 native trees** (up from 178): linden 183, oak 128, birch 62, conifer 23, planted across floodplain belt, Osterberg gardens, Friedhof avenue, school courtyard & street edges; `tree_close_outside=0`.
  - Final sizes: s1 2.143, s2 1.782, s3 1.673, s4 2.196, n1 1.749, n2 2.029, n3 2.077, n4 1.962 MiB; 404 registered entries total.

## Realistic Street Elements (Cycle 3)
- 4 glass NVV shelters + NVV H-pylons & slim benches at OSM transit stops; 27 crisp TrueType fascia signs (EDEKA, SPARKASSE, APOTHEKE, WIRTSHAUS PATTE, LANDHAUS MEISTER, ZUM GOLDENEN LAUCH, WOLF APOTHEKE, COIFFEUR VOLLMER, TIERARZTPRAXIS, BÄCKEREI, CAFÉ ZEPPELIN, GÄRTNEREI & HOFLADEN, ALEXANDER-SCHMORELL-SCHULE, etc.); projecting window sills/lintels, mullions, louvered shutters, gable attic windows, shopfront awnings, dormers, chimneys; dressed-stone Fulda embankment wall + iron railing + promenade benches; SW pond stone rim; `add_hex_concrete_planter` planters; StVO bollards; Deutsche Post boxes; lean custom Z205 signs; wooden picket fences; trimmed privet & wild-reed hedges (`add_hedge` alpha MASK); zebra crossings (`RM_ZebraStripeDE` decals); `de_galv_led` lamp rows; dense native mixed tree canopy (396 trees).
- Deliberately NO opaque water quads — live Sierra Water only.

- **Cycle 4 update (8 disjoint sub-block GLBs, all <= 2.20 MiB, ALL 512 px PBR, `audit_cycle_04.json` 100% PASS):**
  - **1,300 / 1,301 real buildings emitted** (all 8 blocks 100% of real non-hero footprints): added 2-box split + polygon-exact irregular emitter with asphalt-safe oriented colliders rescuing `way/279130553` (488 m2, s3/n3 seam), `way/277558067` (s2), `way/279428248` (s2), `way/1423642043` (s3), `way/373986141` (n4) — `road_hits=0`.
  - **Shared signage atlas**: 27 per-sign TrueType textures replaced by 1 shelf-packed PIL baseline-SOF0 `ShopSign_KS079_Atlas` per block (512-wide; 512x40 wide fascia cells + 256x64 2-line menu/notice/park boards) + 256x256 `ShopSign_KS079_Transit` (NVV H disc, timetable, route sub-plate, Deutsche Post horn/Leerung). Image counts fell 64->29 (s1), 56->34 (s4), 58->37 (s2).
  - **Muted Hessian palette**: weathered slate-green / charcoal / burgundy / wood shutters, sandstone-grey sills & stone trim, dulled awnings (red/blue/green/burgundy paired with cream), weathered ivory window frames (overriding pure-white default), darker timber/steel/barn/tower materials.
  - **Shopfronts deepened**: recessed glass entrance portals with dark steel frames, glazing mullion dividers, 3–9 panel alternating striped fabric awnings with fold valances, wall-mounted `TAGESKARTE / MENÜ` and `GEÖFFNET` boards; `b_shop` now also triggered by `sign_specs`.
  - **Flat-roof articulation**: continuous parapet coping walls + stone caps on all flat roofs >= 140 m2 plus rooftop HVAC units + skylight monitors on >= 170 m2; school west/north wings get 0.44 m raised parapets, pale coping, clerestory skylight monitors every ~18 m, HVAC boxes, and denser ribbon bays.
  - **School courtyard**: translucent `BusShelterGlassDE` sloped entrance canopy over 5 steel bays, layered red/green/white schoolyard sports court, 3 galvanized flagpoles, timber/steel playground climbing frame + slide, 5 benches, 8 courtyard trees (moved two off the camera chord), full school name fascia (`11.2 x 0.78 m`).
  - **Fulda promenade**: embankment wall + stone cap + iron two-rail railing (s3 466.3 m/43 posts/6 benches, s4 534.9 m/51 posts/8 benches) + new `FULDAUFER WOLFSANGER` info board and 2 extra benches on the s4 landward shelf; s1 392.7 m dressed-stone rim around SW pond; ZERO opaque water quads (live C++ Sierra Water fully uncovered).
  - **Transit**: 5 glass NVV shelters (s1 3, s2 1, s4 1) at verified OSM `shelter=yes` platforms; s2 shelter yaw corrected 17.5 -> -28.1 deg (road-face alignment 1.00); shelter and lean NVV pylon colliders now share identical `-yaw` (-180,180] convention; 12 lean NVV H-stop pylons with shared transit atlas replacing heavy `furniture_de` props.
  - **686 native trees registered** (up from 396, +73%): linden 240, oak 193, birch 150, conifer 103 — fixed tree `species` propagation from `MapScene.add_tree` ids; Osterberg N1–N3 heavily wooded; `tree_close_outside=0`.
  - **Budget/tooling**: texture set dedup (`granite_de`/`block_warm_de`/`stone_wall_de`/`roof_slate_de` aliases per block), lean custom hedge/planter/postbox/bollard/pylon/bench props, 1-post/10 m railing, lean picket fence — s1 2.143->2.041 MiB, s4 2.196->2.108 MiB, all 8 blocks at 512 px PBR; final sizes s1 2.041, s2 2.083, s3 1.958, s4 2.108, n1 2.070, n2 2.048, n3 2.174, n4 2.109 MiB; 694 registered entries (8 GLBs + 686 trees).
  - **QA cameras**: added `diag_fulda_promenade.jpg`, `diag_school_courtyard.jpg`, `diag_nvv_shelter.jpg` in `kassel_sector_helpers.py` (18 total cameras, 8 diagnostics).

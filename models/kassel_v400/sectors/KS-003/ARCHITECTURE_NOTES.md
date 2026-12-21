# KS-003 — Kulturbahnhof / Hauptbahnhof (Tier 1 Hero)

## Ground Truth Summary (Cycle 1)

### Sector Frame
- `bbox_world`: `[5600, 6340, -7480, -7280]` (x East 740 m, z South 200 m; top/north = z -7480, bottom/south = z -7280)
- `anchor_xz`: `[5970, -7380]`; terrain ~181-183 m ASL across station/plaza (slopes down to ~166-175 m at SE corner Polizei/Reuter area).
- FSB asphalt in KS-003 is sparse (road ribbons along Franz-Ulrich-Str, Werner-Hilpert-Str, Grüner Weg, Rainer-Dierichs-Platz); platforms/station are non-asphalt. All modeled opaque geometry must stay off FSB `GM_ASPHALT` triangles below +5.2 m.
- Existing superseded entry: `kassel_kulturbahnhof_treppenstrasse` (legacy v2 raw bmesh builder in `models/kassel_kulturbahnhof_v2`).

### Aerial DOP20 / LoD2 / OSM Findings
- **Main 1950s modernist reception hall / Kulturbahnhof front** (LoD2 `xdJz`, h 19.7 m near north wing; OSM `relation/6464441` 10,709 m^2 h=7 m): white/travertine vertical piers, recessed glazed entrance foyer facing ESE to Rainer-Dierichs-Platz / Bahnhofsplatz, continuous white slab canopy at ~4.6 m, 2-story ribbon glazing with alternating Venetian blinds, rooftop 3-part sign (white "HAUPTBAHNHOF", red DB box, red script "KulturBahnhof"), round skeleton station clocks.
- **Nordfluegel / Caricatura** (legacy footprint transforms to x~6172..6202, z~-7366..-7322, H~19.2 m): 5-story white concrete building, iconic dark-grey 16x4 waffle-grid facade on east face, recessed ground colonnade with 11 round white pillars, red CARICATURA wall sign + exhibition poster strips, giant circular black skeleton clock on south gable, white fabric awnings.
- **Suedfluegel / Bali-Kino wing** (legacy span x~5987..6138, z~-7313..-7253; clipped to z<=-7281 -> x~6000..6138 inside KS-003): 152 m long 2-story cream cultural wing with continuous terracotta clay-tile pitched roof (ridge ~12.6 m). South corner pavilion taller (~16.2 m) with 2nd skeleton clock, Bali-Kino marquee, lightning rod spire.
- **West Retail Annex** (x~5963..5992, z~-7320..-7296): 2-story grey waffle-grey flat-roofed block.
- **RegioTram vaulted arch canopy** (OSM `way/242082358`, LoD2 `xdKT` h 8.8 m; legacy U=-164..-75, V=-18..+3 -> world x~6007..6099, z~-7355..-7309): sweeping curved silver standing-seam steel arch roof with warm honey-cedar slatted timber vault underside, diamond skylights, white structural arch ribs, blue platform section signs (6A / A 5.2 / 5.1 A / 4 A), hanging DFI displays, round DB clocks, benches, glazed platform elevators, ballast bed & sloped island platforms with white tactile strips (Gleis 3/4, 5.1, 5.2/6).
- **Bahnhofsplatz / Rainer-Dierichs-Platz forecourt** (legacy OX=6170,OZ=-7305; plaza extends ESE to ~6225,-7300): distinctive mint/teal resin-aggregate paving with granite border bands, **Jonathan Borofsky "Man Walking to the Sky" (Himmelsstuermer) 25 m tilted stainless-steel pole with painted striding figure** at OSM `(6188.0, -7303.1)`, royal-blue terracotta planter pots, charcoal/wood benches, slender light masts (dark base/glow mid/silver top), blue street sign "Rainer-Dierichs-Platz", bus/tram stop Platform A at south edge (6228,-7279), RegioTram tracks curving off.
- **Rail platforms & tracks (north half)**: LoD2 `xdKB` (13,255 m^2, h 7.4 m, x 5913..6124, z -7453..-7334) covers the platform/track yard; DB tracks run WSW-ENE along z~-7380..-7450 descending slightly westward; catenary masts + contact wires; platform signs, benches; Ehemalige Eilguthalle (`xdKv` x5959..6076 z-7460..-7416 h7.9) and annex halls (`xdxq` h11.2, `xdKE` h6.0) along Grüner Weg.
- **Surrounding Bahnhofsviertel**:
  - West (x<5900): KVB office `xdxF/xdJF` (h 17.0, plaster/stone 5-story), `xnKN` DB Regio Werkstatt (x5583..5686, z-7432..-7367, 3762 m^2, h12.7 warehouse), `xnKY`, `xnKZ`, `xdxB` (970 m^2 h5.7), `xdxC`, `xnKW`, `xnKV`, `xnKQ` and small Kölnische Str edge row buildings.
  - East / Hotel quarter (x>6230): Hotel Reiss `xdDD` (1995 m^2 h27.6), `xdFE` high-rise 40.3 m, `xdFJ` 28.1 m, `xdFM`, `xdxy` (18.7 m along Grüner Weg), `xdKz`, `xdKL`, `xdvO`, `xdJo`, `8Ujl` (21.5 m), `xdJf` 24.6 m (TRYP hotel), `xdJl`, `xdDY`, `xdE6`, `xdE3`, `xdBN`, `xdBk` etc along Werner-Hilpert-Str / Erzbergerstrasse.
  - North-east Polizeipraesidium `xdIx` (h30.8) & `xdD0` (h16.0) clipped to z>=-7480.

### Street Photos (Wikimedia Commons, KS-003 refs/street_refs)
- `commons_01/03/04/05/06/07`: platform interior looking west — arched honey-wood slat vault, gleaming white/silver arch ribs, sloped concrete platforms with tactile white edge strips, blue platform signs, DB clocks, green/white RegioTram local trains, train shed beyond.
- `commons_02`: station hall & roof gable light box.
- `commons_08/09/10`: station approach & facade views — clean white modernist 1950s station block, round skeleton clock, tall waffle-grid building, Bahnhofsviertel plaster/brick perimeter blocks.

### Sub-Block GLB Split (<= 3.45 MiB each, disjoint masks inside bbox)
1. `ks003_kulturbahnhof_hero.glb` — Main hall, Nordfluegel, Suedfluegel, corner pavilion, west annex.
2. `ks003_bahnhofsplatz_tram.glb` — Forecourt plaza paving, Himmelsstuermer sculpture, planters/benches/masts/platform A shelter, signs, trees.
3. `ks003_rail_platforms.glb` — RegioTram vaulted arch canopy, 3 island platforms, ballast, hanging/section signs, clocks, benches, elevators, catenary masts & wires.
4. `ks003_blocks_west.glb` — West Bahnhofsviertel LoD2 buildings (KVB, Regio Werkstatt, perimeter houses) + hedges/trees/lamps.
5. `ks003_blocks_east.glb` — East hotel/office quarter LoD2 buildings (Reiss, xdFE tower, TRYP/Tiffany, Polizei clip) + hedges/trees/lamps.

## Cycle 2 Update (2026-12-17)

### GLB Split & Masks (6 GLBs)
| GLB | MiB | Vertices | Contents |
|---|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.662 | 34,130 | Main hall (recessed 2.5 m foyer, 5.4 m forecourt canopy, rooftop 3-part sign, blinds/balconies), Nordfluegel (round colonnade, waffle grid, awnings, Caricatura), Suedfluegel (deep windows, dormers, skylights, `kb_sign_bali`), west annex, connector |
| `ks003_bahnhofsplatz_tram.glb` | 1.577 | 26,387 | Two-tone mint resin + granite banding, Himmelsstürmer (two-tier plinth, tapered pole, 15 rings, 1.28x figure, 3 uplights), shelter, benches, planters, bollards, NVV pylon, post box, 8 light masts + 5 lamps, 4 StVO signs, 5 trees, 3 MASK hedges, 3 zebras |
| `ks003_rail_platforms.glb` | 2.419 | 64,471 | 24-bay RegioTram arch (u -266..-73.5, v -22.8..44.2, springline 4.25 m, rise 2.45 m), wood slat ceiling east of `ROOF_START_U=-208`, open rib skeleton west; 7 raised +0.76 m platforms; 11 dual-rail tracks; butterfly canopies; 3 DB trains; blue DB signs, DFIs, clocks, lifts, catenary masts/wires; large disjoint `kb_masks` hide baked FSB core/yard slab |
| `ks003_blocks_west.glb` | 3.378 | 62,439 | 14 LoD2 west Bahnhofsviertel blocks + shopfronts/roofs + 20 lamps, 8 StVO signs, 2 zebras, 4 MASK hedges, trees |
| `ks003_blocks_east.glb` | 3.125 | 59,019 | 12 LoD2 east hotel blocks incl. Hotel Reiss `xdDD` (`kb_sign_reis`), WH22 `kb_sign_viertel` + 22 lamps, 6 signs, 4 zebras, 2 MASK hedges |
| `ks003_blocks_east_south.glb` | 2.389 | 32,863 | 15 LoD2 south-east blocks filling x>6230 south edge + 6 lamps, 3 StVO signs; no hedges/zebras yet |

- LoD2 building threshold: 55 m² footprint (min clipped 38 m²).
- `ks003_rail_platforms.glb` mask boxes now also cover the unmasked FSB station-core hull `xdKB` and yard triangles (`x 5906..6126, z -7478..-7315.6` and `x 5906..6090, z -7315.6..-7306.8`) partitioned to <=55 m cells so engine `coverOf` hides baked slabs reliably.
- Emissive post-process `patch_glb_emissive()` edits GLB material `emissiveFactor` (engine classifies as StaticEmissive, daylight `0.10` multiplier) for `kb_wood_glow` (4.6, 2.85, 1.18), `KB_RibBrightDE` (2.4, 2.42, 2.55), `KB_WarmLightDE` (3.2–3.4, 2.3–2.55, 1.05–1.15), `KB_WarmCeilingDE` (2.6, 2.05, 1.05), `KB_CanopyUnderGlowDE` (1.15, 1.20, 1.32), `KB_SilverSteelDE` (0.9, 0.93, 0.98). No `SpandrelPanelDE`/`GarageDoorSteelDE` emissive.
- `_full_fsb()` uses whole-sector `FSBSurfaceSampler(TILES, anchor_x=5970, anchor_z=-7380, roi=None, cell_size=8.0)` to fix false asphalt/height tests outside ±130 m.
- Registered via `build/register_ks_003.py` -> 27 entries (6 GLBs + 21 trees), `supersedes=["kassel_kulturbahnhof_treppenstrasse"]`.
- Remaining Cycle 3 issues: `commons_01` left-side uniform grey mass / open west skeleton bays, daylight wood/sky contrast, east_south hedges/zebras absent, Himmelsstürmer figure still schematic, far yard/block silhouettes.


## Cycle 3 Update (2026-12-18)

### GLB Split & Masks (6 GLBs, all <= 3.45 MiB, audit PASS 0 errors)
| GLB | MiB | Vertices | Contents |
|---|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.774 | 35,009 | Main hall w/ rooftop dark-steel-backed 3-part sign, bright Nordflügel colonnade (13 mullions + stallriser + bright glazing + warm gallery panels + Caricatura banner/parapet), 3 BALI KINO signs + rooftop ridge sign, warm ceiling emissive boost |
| `ks003_bahnhofsplatz_tram.glb` | 2.416 | 46,125 | Mint plaza + granite banding; refined Himmelsstürmer (violet shirt/yellow pants, 1.34x, sculpted head/hands/shoes); 5 café tables w/ chairs + parasols; 5 bike racks; parking bay + 4 parked cars; 2 yellow TAXI cabs + roof TAXI signs; 5 tram catenary masts + full contact/messenger wires; shelter, benches, planters, bollards, NVV pylons, post box, light masts, zebras |
| `ks003_rail_platforms.glb` | 3.095 | 81,749 | Extended honey-wood RegioTram arch vault (`ROOF_START_U=-234`, full slat ceiling u -234..-73.5, bright wood emissive 18/12.6/4.4 + silver ribs 6.4/6.5/6.7); butterfly canopies removed over P78/P910/P34 (now under arch); silver column pairs; 14 track corridors with sleepers at 0.82 m pitch + 3 diagonal S-curve crossovers/switches; 2 Kassel NVV RegioTram (silver/green/yellow 3-car articulated, pantographs, doors, NVV signs) on `v=2.20` and `v=0.90`; 2 upgraded red/white DB Desiro on `v=-7.45` and `v=59.70`; 12-tick bold-hand clocks, crisp DFIs, 15 platform signs; 7 raised platforms, lifts, catenary masts/wires; disjoint `kb_masks` hide baked FSB core/yard |
| `ks003_blocks_west.glb` | 3.437 | 62,826 | 14 LoD2 west blocks + dormers/double chimneys on gables, 3rd-edge shopfronts, 20 lamps, 8 signs, 4 zebras, 4 MASK hedges, 9 trees |
| `ks003_blocks_east.glb` | 3.325 | 84,056 | 17 LoD2 east blocks (recovered `xdFE` 40.3 m tower w/ dark glass curtain wall + silver mullions/spandrels, `xdFC`, `xdFJ`, `xdFM`), Hotel Reiss `xdDD`, WH22 `xdDT`, dormers/chimneys, 22 lamps, 6 signs, 7 zebras, 2 MASK hedges, 3 trees |
| `ks003_blocks_east_south.glb` | 3.319 | 58,295 | 23 LoD2 SE blocks (recovered `xdDR`, `xdCl`, `xdE6`, `xdBb`, `xdBf`, `xdBk`, `xdBj`, `xdBe`, `xdE1`), dormers/double chimneys, 14 lamps, 8 signs, 6 zebras, 6 MASK hedges, 4 trees |

- **Font fix**: `_patch_font_loader()` overrides `mk_core._load_font` & `furn_de._load_font/_font` to verified `/usr/share/fonts/TTF/DejaVuSans-Bold.ttf`; all sign textures regenerated with bold high-contrast borders.
- **LoD2 OBB asphalt fallback**: `_add_lod2_building()` tries OBB rectangle first (for clean gables) then falls back to hull polygon if OBB fails `_asphalt_free`, recovering 13 previously skipped SE/East buildings (`41 -> 54` built blocks).
- **Emissive patch**: `hero` (`KB_WarmCeilingDE` 3.4/2.75/1.35, `KB_WarmLightDE` 3.8/2.8/1.3, `KB_ShopGlassBrightDE` 1.15/1.35/1.55); `plaza` (`KB_WarmLightDE` 4.6/3.4/1.55, `KB_ParasolCreamDE` 0.95/0.86/0.62); `rail` (11 mats incl. `kb_wood_glow` 18/12.6/4.4, `KB_RibBrightDE` 6.4/6.5/6.7, `KB_RegioSilverDE` 1.5/1.55/1.62, `KB_RegioGreenDE` 0.35/1.15/0.42, `KB_RegioYellowDE` 1.35/1.12/0.12).
- **Audit**: 6/6 GLBs PASS, `road_hits=0 | levitation=0 | wheel_sink=0 | curb_wavy=0`, 0 SOF2/WebP/Draco/bad emissive, 0 Cyrillic; registration 27 entries (6 GLBs + 21 trees), `mask_overlaps=0`, global 32,739 entries / 20,016 masks / 0 overlaps / Baunatal 0 / sacred THA 6/6.

## Cycle 4 Update (2026-12-19)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.807 | 35,021 | 31 | 32 | 7-entry staggered blinds; `DEUTSCHE BAHN` + `BAHNHOFSPLATZ` forecourt canopy signs, `S-BAHN NVV` colonnade sign; emissive limited to warm ceiling/lights/shop glazing |
| `ks003_bahnhofsplatz_tram.glb` | 2.332 | 46,125 | 35 | 55 | unchanged layout, only `KB_WarmLightDE` emissive |
| `ks003_rail_platforms.glb` | 3.115 | 78,317 | 22 | 42 | ALL architectural materials strictly non-emissive PBR; open skylight bays with dark-steel transoms; 4-line LED fixtures (`KB_WarmLightDE` only); textured honey timber/paver/ballast; sculpted BR642 Desiro w/ amber RB4 display; forward-reading NVV signs (separate ±V faces) |
| `ks003_blocks_west.glb` | 3.062 | 53,276 | 62 | 56 | 3.437 → 3.062 MiB (388 KiB headroom), all build ok=True |
| `ks003_blocks_east.glb` | 2.720 | 66,047 | 60 | 59 | `xdFE` collision yaw fixed ok=True |
| `ks003_blocks_east_south.glb` | 3.020 | 51,448 | 67 | 61 | trees 4→15, MASK hedges 6→10 |

- **Shading contract**: `emissiveFactor=[0,0,0]` confirmed in GLB JSON for `kb_wood_glow`, `KB_RibBrightDE`, `KB_PlatformDeckDE`, `KB_PlatformDeck`/`kb_plat_surface_de`, `KB_TactileWhiteDE`, `KB_SafetyYellowDE`, all train/steel/window materials. Emissive only on real luminaires (`KB_WarmLightDE`) and hero interior shop glazing/ceiling.
- **Textures**: `mk_kb_wood_vault_512.jpg` (12-slat honey timber, grain/knots/seams, mean RGB ~[230,190,112]); `mk_kb_platform_paver_512.jpg` (8×8 concrete blocks + joints/scuffs/exposed as `kb_plat_surface_de`); `mk_kb_ballast_512.jpg` (3,400 angular stones, mean lum 182); `mk_kb_sign_nvv_512.jpg` normal orientation verified embedded identical; new `mk_kb_sign_rb642_512.jpg` amber LED strip.
- **Signs**: `emit_tex_quad_w` world-space upright/unmirrored mapping; double-sided signs emitted as two ±offset faces (`kb_sign_nvv` ±30 mm, `kb_sign_hbfblue` ±22 mm, `kb_sign_street` ±12 mm). Render-vs-template correlation for NVV = 0.680 normal vs 0.258 mirrored.
- **Diagnostic cameras** (cycle>=4): `diag_bahnhofsplatz_hero`, `diag_vault_pbr_01`, `diag_regiotram_sign_01`, `diag_br642_01`, `diag_br642_side_01`.
- **Audit**: road_hits=0, levitation=0, wheel_sink=0, curb_wavy=0, mask_overlaps=0, global 38,862 entries / 20,556 masks, Baunatal 0, sacred THA 6/6. Score Cycle 4 = 8.1/10.

## Cycle 5 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged geometry + shadowed crisp sign textures |
| `ks003_bahnhofsplatz_tram.glb` | 2.377 | 47,429 | 35 | 55 | Himmelsstürmer: 8 base gussets, fscl 1.40, bent arm gripping pipe w/ knuckles, cuffs/belt/buckle/laces/ears, 23,068 tris |
| `ks003_rail_platforms.glb` | 2.953 | 81,333 | 22 | 42 | saturated amber-honey vault (255/196/76) from west portal (`ROOF_START_U=-266`), 4-seg skylight bays odd only, 7-section smooth normal-blended BR642 nose + 1.92 m amber LED header (`kb_sign_rb642` emissive 7.5/5.6/1.4 + emissiveTexture), brighter silver/steel/train materials |
| `ks003_blocks_west.glb` | 3.095 | 56,796 | 62 | 56 | rear/side facades: centre mullions, lintels, 3D sills, floor string-courses, corner pilasters, occasional iron rails; 768×128 shop signs |
| `ks003_blocks_east.glb` | 2.943 | 71,607 | 60 | 59 | same facade enrichment |
| `ks003_blocks_east_south.glb` | 3.027 | 53,584 | 67 | 61 | same facade enrichment |
- **Non-emissive architecture preserved**: only `KB_WarmLightDE` fixtures, hero interior glazing/ceiling, and the BR642 amber LED destination strip (`kb_sign_rb642`, emissiveTexture=baseTex) emit.
- **Signs verified**: NVV render-vs-template correlation 0.709 normal vs 0.271 mirrored; sign_tex gets thick borders + drop shadow; shop signs 768×128 via `make_shop_sign_tex` monkeypatch.
- **Textures**: `mk_kb_wood_vault_512.jpg` mean ~[243,183,71]; `mk_kb_platform_paver_512.jpg` mean ~[152,146,134]; `mk_kb_ballast_512.jpg` mean ~[172,170,163]; `mk_kb_sign_rb642_512.jpg` 512×104 amber 0.80 font.
- **Metrics**: c01 85.1 / c03 89.5 / c05 90.0 / c04 60.4 / c07 57.4 / c08 77.9 / c09 101.5; `diag_vault_pbr_01` 101.6; `diag_br642_01` 89.0. Score Cycle 5 = 8.5/10.

## Cycle 6 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged geometry |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | Himmelsstürmer: joint cross-collar blends (knees/pelvis/elbows/shoulders), 2-tier bolted gusset ribs (8 hex bolts) |
| `ks003_rail_platforms.glb` | 3.050 | 84,003 | 22 | 42 | West-portal wide skylight bays: bays 0–3 + odd bays × 6 arc segs (ai 5..10) with slim transoms; red Verkehrsrot BR642 cab_len 3.4 + full smooth 7-section loft, bogies/wheelsets on 2 near trains + grey underframe on all 4, enlarged amber `RB4 Korbach Hbf` header (emissive 7.5/5.6/1.4 + emissiveTexture); 512×320 platform signs; warmer paver (184/171/148) & ballast albedo |
| `ks003_blocks_west.glb` | 3.135 | 56,892 | 62 | 56 | gable-end attic louvers (non-modern area>110 m²), 768×128 bold shop signs |
| `ks003_blocks_east.glb` | 2.957 | 71,671 | 60 | 59 | same |
| `ks003_blocks_east_south.glb` | 3.079 | 53,712 | 67 | 62 | same |
- **Non-emissive architecture preserved**: only `KB_WarmLightDE` fixtures, hero interior glazing/ceiling, and the BR642 amber LED destination strip (`kb_sign_rb642`, emissiveTexture=baseTex) emit.
- **sv_commons_08/10 framing**: Cycle 6 vfov override 6.5° → 16.0° in `kassel_sector_helpers.py` (wider arch/hero context).
- **Metrics Cycle 6**: c01 95.5 / c02 55.6 / c03 101.2 / c04 71.4 / c05–06 101.2 / c07 62.1 / c08 111.5 / c09 116.1; diag_vault 109.9; diag_br642 107.6; diag_hero 102.4; overview 134.3.
- **Verification**: all 6 GLBs build `ok=true`; audit `passed=true, errors=[], warnings=[]`; registered 38 entries (6 GLBs + 32 native trees); global 41,449 entries / 20,543 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 6 = 8.6/10.

## Cycle 7 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings, Tier-1 ≤3.45 MiB)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.410 | 86,390 | 19 | 40 | skylights bays 0–2 × ai5..10, bays 3+ × ai4..13 (odd); BR642 rail-aligned roof HVAC pods + louvre caps + cable trough, white waist band on cab flanks; 1.12×0.70 m hanging platform signs, 2.00×0.78 m DFIs; mid concrete paver (169/157/137), ballast track bed, 4:1 concrete sleepers |
| `ks003_blocks_west.glb` | 3.302 | 56,940 | 62 | 56 | gable louvres now for non-modern area > 55 m²; bolder HOTEL REISS roof band (font 0.82) |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | same gable louver threshold |
| `ks003_blocks_east_south.glb` | 3.255 | 53,824 | 67 | 62 | same |
- **Non-emissive architecture preserved**: only `KB_WarmLightDE` fixtures, hero interior glazing/ceiling, and `kb_sign_rb642` LED strip emit.
- **Builder cap**: rail/blocks build_and_verify max_mib raised to 3.44 for Tier-1 ≤3.45 gate.
- **Metrics Cycle 7**: c01 96.0 / c02 52.6 / c03 101.1 / c04 80.9 / c05–06 102.1 / c07 83.3 / c08 88.2 / c09 103.9; diag_vault 108.9; diag_br642 110.7; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,780 entries / 20,577 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 7 = 8.7/10.

## Cycle 8 Update (2026-12-20)

### GLB Table (final clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.078 | 85,544 | 19 | 40 | odd bays 0–2 × 6 segs, odd bays 3+ × 9 segs, even bays ≥12 × 4 segs (ai 7..10); secondary ribs every 4th rib, wheelset segs 8; paver 173/160/139, ballast 136–222/127–210/107–185; canopy under/grey & dark steel lightened; BR642 windshield upper-cab only, LED strip 640×176 (0.66 font) |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | cap 3.22 MiB (headroom freed) |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | cap 3.22 MiB (headroom freed) |
- **Builder cap**: rail 3.26 MiB, west/east_south 3.22 MiB, east 3.44 MiB.
- **Metrics Cycle 8**: c01 96.7 / c02 53.0 / c03 110.7 / c04 80.7 / c05–06 130.2 / c07 87.0 / c08 89.1 / c09 104.4; diag_vault 109.5; diag_br642 110.5; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,787 / 20,577 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 8 = 8.7/10.

## Cycle 9 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.060 | 85,000 | 19 | 40 | blunt upright BR642 cab loft + layered flat face (black bezel, white surround, dark windshield, divider, wipers, amber RB4 Korbach Hbf panel low in red face, twin LED headlights); white waist stripe 1.50–1.74 & wider white surround 1.98–3.00; brighter red/glazing; skylights odd bays 0–2 ×6 segs, ≥3 ×10 segs, even bays 12 & 16 ×4 segs |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | unchanged |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | unchanged |
- **Metrics Cycle 9**: c01 96.5 / c02 59.6 / c03 110.7 / c04 79.2 / c05–06 130.3 / c07 84.3 / c08 89.5 / c09 104.7; diag_vault 109.5; diag_br642 110.0; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,789 / 20,577 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 9 = 8.8/10.

## Cycle 10 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.059 | 84,960 | 19 | 41 | KB_PlatformSideDE mid-tone platform sides/caps; paver 154/142/124 (blocks 162/150/128); skylights odd bays 0–2 ×5 segs (ai 5..9), odd ≥3 ×10 segs (ai 4..13), even bays 12 & 16 ×4 segs; brighter Verkehrsrot 0.92/0.105/0.105 |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | unchanged |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | unchanged |
- **Metrics Cycle 10**: c01 96.6 / c02 66.4 / c03 111.3 / c04 87.5 / c05–06 132.4 / c07 87.2 / c08 90.1 / c09 106.4; diag_vault 106.7; diag_br642 109.8; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,839 / 20,589 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 10 = 8.9/10.

## Cycle 11 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.105 | 86,376 | 19 | 41 | even-bay rooflights bays 14 & 16 ×6 segs (ai 6..11), bays 12 & 18 ×4 segs; paver 146/135/118; brighter rails/sleepers/platform sides/HVAC; ballast +6; BR642 wide mullions ±0.10, white door header, cab roof HVAC pod + louvre cap + antenna |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | unchanged |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | unchanged |
- **Metrics Cycle 11**: c01 96.7 / c02 67.5 / c03 111.7 / c04 88.9 / c05–06 133.6 / c07 95.0 / c08 91.2 / c09 107.0; diag_vault 105.5; diag_br642 109.6; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,918 / 20,620 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 11 = 9.0/10.

## Cycle 12 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.174 | 88,456 | 19 | 41 | glossier lighter smoked glazing (0.16/0.22/0.30, rough 0.20, metal 0.24); platform sides 0.73/0.71/0.66; sleepers 0.66/0.55/0.40; ballast 144–230/135–218/114–193; paver 140/129/113; high-contrast BR642 roof HVAC pods (grey body, light cap, 3 dark louvre slats/flank, dark end grilles) + cab roof pod grilles; skylight layout C11 |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | unchanged |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | unchanged |
- **Metrics Cycle 12**: c01 96.2 / c02 69.4 / c03 111.3 / c04 89.6 / c05–06 133.6 / c07 94.8 / c08 91.3 / c09 107.1; diag_vault 104.4; diag_br642 109.1; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 41,930 / 20,620 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 12 = 9.0/10.

## Cycle 13 Update (2026-12-20)

### GLB Table (clean pipeline run, 100% audit PASS, 0 errors / 0 warnings)
| GLB | MiB | Verts | Imgs | Mats | Notes |
|---|---:|---:|---:|---:|---|
| `ks003_kulturbahnhof_hero.glb` | 1.813 | 35,021 | 31 | 32 | unchanged |
| `ks003_bahnhofsplatz_tram.glb` | 2.475 | 50,373 | 35 | 55 | unchanged |
| `ks003_rail_platforms.glb` | 3.221 | 89,874 | 19 | 41 | brighter red livery `KB_TrainRedDE` (1.00/0.15/0.14), glossier smoked glazing `KB_RegioWindowDE` (0.27/0.34/0.45, rough 0.13, metal 0.36), wider white window surround + waist stripe 1.44–1.72; west-portal skylights bays 0–2 widened to 6 arc segs (ai 5..10); new raised single-arm silver pantograph (base, 2 ceramic insulators, Z-arm, push-rod, double-strip collector head, wire stub) on BR642 car 2 roof |
| `ks003_blocks_west.glb` | 3.136 | 56,940 | 62 | 56 | unchanged |
| `ks003_blocks_east.glb` | 2.958 | 71,687 | 60 | 59 | unchanged |
| `ks003_blocks_east_south.glb` | 3.083 | 53,824 | 67 | 62 | unchanged |
- **Metrics Cycle 13**: c01 96.5 / c02 74.3 / c03 111.5 / c04 90.4 / c05–06 133.9 / c07 95.1 / c08 93.9 / c09 108.4; diag_vault 104.7; diag_br642 109.7; diag_hero 102.4; overview 134.3.
- **Verification**: audit `passed=true, errors=[], warnings=[]`; 38 entries (32 native trees); global 42,018 / 20,619 masks, 0 overlaps, Baunatal 0, sacred THA 6/6. Score Cycle 13 = 9.0/10.

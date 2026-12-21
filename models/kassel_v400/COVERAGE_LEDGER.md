# Kassel 100-Sector Master Coverage Ledger (DriveSim 3.0.0 / kassel_v400)

Generated deterministically by `models/kassel_v400/generate_100_sectors.py`.

## Validation Summary

| Check | Result |
|---|---|
| Total sectors | **100** (`KS-001` .. `KS-100`) |
| Tier split | **T1=25** (Hero Core 300–950m), **T2=40** (Dense Urban 350–1450m), **T3=35** (Outer/Industrial/Parks/Villages) |
| Pairwise sector overlaps | **0** |
| Baunatal Red-Zone `[-460..1260, -820..345]` overlaps | **0** |
| Baunatal Red-Zone tiles `ix 399..402, iz 398..400` overlaps | **0** |
| Baunatal landmark masks/dots overlaps (`baunatal_*`, `bz_*`, `z1..z7`, `zob_*`, `park_*`, `mz*`, `uf*`, `vw_werk*`, `theodor_*`, `rudolf_*`) | **0** |
| Neighboring town landmark mask overlaps | **0** |
| Kassel Stadtteile covered | **23 / 23** |
| Total partitioned area | **86.79 km²** |
| Existing `kassel_*` landmarks anchored in sectors | **91 / 92** in-city (+ `kassel_calden_airport_ksf` excluded in Calden) |

### Kassel landmarks not anchored inside any sector bbox

- `kassel_fuldatalbruecke_a44` at `(6800.0, -870.0)` (radius 2200.0m)

## Exact Baunatal Exclusion Boundary

- **Baunatal Red-Zone bbox**: `x ∈ [-460, 1260]`, `z ∈ [-820, 345]`
- **Baunatal Red-Zone tiles**: `ix ∈ [399..402]`, `iz ∈ [398..400]` → world `x ∈ [-500, 1500]`, `z ∈ [-1000, 500]`
- **Northernmost Baunatal landmark mask edge**: `kassel`-side border at `z = -1558.2` (`baunatal_altenbauna_north_corridor` mask `[1341, 1677] × [-1558.2, -1212]`, anchor `(1510, -1355)`)
- **Northernmost Baunatal transit stops**: `Buchenweg (1308.2, -1619.1)`, `Lindenallee (1551.9, -1608.7)`, `Birkenallee (1724.9, -1567.2)`, `Finkenstraße (-105.3, -1826.6)`, `Am Brand (-123.1, -2479.9)`
- **Kassel southernmost Mattenberg/Oberzwehren stops**: `Hannoversche Straße (5030.6, -1670.6)`, `Mattenberg Siedlung (2403.2, -1739.4)`, `Im Füllchen (2123.7, -1854.2)`, `Unter dem Riedweg (2510.4, -1909.1)`
- **Stepped Kassel southern exclusion limit (`zmax`)**:
  - `x ∈ [1800, 6600]`: `zmax = -1650` (72m north of Altenbauna North mask `-1558.2`; includes `Hannoversche Str -1670.6` and Mattenberg `-1739.4`)
  - `x ∈ [6600, 9300]`: `zmax = -2200` (avoids Fuldabrück `Daimlerstraße -2046`, `Röthestraße -2177`, Crumbach `-2155`; includes `GVZ -2440` & `Dieselstraße -2311`)
  - `x ∈ [9300, 11100]`: `zmax = -3650` (avoids Lohfelden `-2875..-2565`; includes Forstfeld/Lindenberg `-3909..-4540`)
  - `x ∈ [400, 1800]`: `zmax = -2500` (avoids Baunatal `Am Brand -2479.9` / Schauenburg `Elgershausen -2245`; covers Nordshausen `-3110`)

## Summary Table by District

| District (Stadtteil) | Sectors | IDs | Area (km²) | Landmarks |
|---|---:|---|---:|---:|
| Bad Wilhelmshöhe | 10 | KS-019, KS-020, KS-021, KS-022, KS-023, KS-024, KS-062, KS-066, KS-067, KS-093 | 9.94 | 6 |
| Bettenhausen | 5 | KS-013, KS-043, KS-044, KS-088, KS-099 | 5.28 | 5 |
| Brasselsberg | 2 | KS-068, KS-069 | 3.87 | 2 |
| Fasanenhof | 4 | KS-054, KS-060, KS-078, KS-096 | 2.55 | 3 |
| Forstfeld | 1 | KS-089 | 2.81 | 2 |
| Harleshausen | 5 | KS-071, KS-072, KS-090, KS-091, KS-092 | 8.79 | 3 |
| Jungfernkopf | 4 | KS-073, KS-074, KS-077, KS-094 | 5.04 | 1 |
| Kirchditmold | 3 | KS-063, KS-064, KS-065 | 2.78 | 1 |
| Mitte | 8 | KS-001, KS-002, KS-003, KS-004, KS-005, KS-006, KS-007, KS-026 | 1.21 | 14 |
| Niederzwehren | 7 | KS-037, KS-046, KS-047, KS-048, KS-083, KS-084, KS-085 | 5.83 | 7 |
| Nord-Holland | 6 | KS-025, KS-053, KS-055, KS-058, KS-059, KS-081 | 3.36 | 4 |
| Nordshausen | 1 | KS-070 | 2.20 | 1 |
| Oberzwehren | 5 | KS-049, KS-050, KS-051, KS-086, KS-087 | 3.72 | 4 |
| Philippinenhof-Warteberg | 3 | KS-075, KS-076, KS-095 | 4.90 | 1 |
| Rothenditmold | 2 | KS-056, KS-057 | 1.04 | 3 |
| Südstadt | 8 | KS-008, KS-009, KS-010, KS-028, KS-033, KS-034, KS-036, KS-039 | 2.89 | 7 |
| Süsterfeld-Helleböhn | 1 | KS-061 | 1.89 | 1 |
| Unterneustadt | 2 | KS-011, KS-045 | 0.61 | 3 |
| Vorderer Westen | 6 | KS-014, KS-015, KS-016, KS-017, KS-027, KS-029 | 1.62 | 5 |
| Waldau | 6 | KS-038, KS-040, KS-041, KS-042, KS-082, KS-100 | 6.30 | 13 |
| Wehlheiden | 5 | KS-018, KS-030, KS-031, KS-032, KS-035 | 1.88 | 2 |
| Wesertor | 2 | KS-012, KS-052 | 0.43 | 2 |
| Wolfsanger-Hasenhecke | 4 | KS-079, KS-080, KS-097, KS-098 | 7.87 | 1 |

## Summary by Tier

| Tier | Sectors | Avg Cell Size | Min/Max Width | Min/Max Height | Landmarks |
|---|---:|---:|---:|---:|---:|
| Tier 1 | 25 | 0.297 km² | 320–960 m | 200–950 m | 36 |
| Tier 2 | 40 | 0.653 km² | 350–1500 m | 360–1350 m | 42 |
| Tier 3 | 35 | 1.521 km² | 600–2320 m | 420–2100 m | 13 |

## All 100 Sectors (KS-001 .. KS-100)

| ID | Tier | District | Name | World bbox `[xmin,xmax]×[zmin,zmax]` | Center (m) | Size (m) | Tiles | Existing Landmarks | Existing Model Dirs |
|---|---:|---|---|---|---|---|---:|---|---|
| KS-001 | T1 | Mitte | Königsplatz & City-Point | `[6500,6900]×[-7280,-6910]` | (6700, -7058) | 400×370 | 2 | kassel_koenigsplatz_hub | kassel_city_center_v300 |
| KS-002 | T1 | Mitte | Scheidemannplatz / Treppenstraße / Lutherplatz | `[6180,6500]×[-7280,-6910]` | (6312, -7118) | 320×370 | 2 | kassel_lutherplatz_staendeplatz, kassel_scheidemannplatz_hub, kassel_treppenstrasse | kassel_center_gaps_v300, kassel_inner_ring_v300 |
| KS-003 | T1 | Mitte | Kulturbahnhof / Hauptbahnhof | `[5600,6340]×[-7480,-7280]` | (6100, -7330) | 740×200 | 2 | kassel_kulturbahnhof_treppenstrasse | kassel_inner_ring_v300, kassel_kulturbahnhof_v2 |
| KS-004 | T1 | Mitte | Am Stern & Druselturm | `[6340,7300]×[-7480,-7280]` | (6868, -7316) | 960×200 | 3 | kassel_am_stern_tram_hub | kassel_center_gaps_v300 |
| KS-005 | T1 | Mitte | Altmarkt / Brüderkirche / Martinskirche | `[6900,7300]×[-7280,-6910]` | (7160, -7030) | 400×370 | 4 | kassel_markthalle_bruederkirche, kassel_martinskirche_druselturm | kassel_inner_ring_v300 |
| KS-006 | T1 | Mitte | Friedrichsplatz / Fridericianum / Staatstheater | `[6500,6900]×[-6910,-6520]` | (6610, -6800) | 400×390 | 1 | kassel_friedrichsplatz_fridericianum, kassel_staatstheater_documentahalle | kassel_city_center_v300 |
| KS-007 | T1 | Mitte | Rathaus / Obere Königsstraße / Brüder-Grimm-Platz | `[6080,6500]×[-6910,-6520]` | (6338, -6659) | 420×390 | 1 | kassel_rathaus_brueder_grimm_platz, kassel_rathaus_main, kassel_rathaus_plaza_junction, kassel_rathaus_surroundings | kassel_center_gaps_v300, kassel_inner_ring_v300, kassel_rathaus_v300 |
| KS-008 | T1 | Südstadt | Weinberg / Grimmwelt / Sepulkralmuseum | `[5760,6350]×[-6520,-6100]` | (6110, -6312) | 590×420 | 4 | kassel_grimmwelt_weinberg, kassel_suedstadt_weinberg_sepulkral | kassel_center_gaps_v300, kassel_wave49_v300 |
| KS-009 | T1 | Südstadt | Karlsaue West & Hessenkampfbahn | `[6350,6800]×[-6520,-6100]` | (6575, -6310) | 450×420 | 4 | — | — |
| KS-010 | T1 | Südstadt | Orangerie / Karlsaue East | `[6800,7250]×[-6520,-6100]` | (6906, -6448) | 450×420 | 4 | kassel_orangerie_karlsaue | kassel_auestadion_karlsaue_v300 |
| KS-011 | T1 | Unterneustadt | Unterneustadt / Schillstraße & Fulda Riverfront | `[7300,7850]×[-7150,-6700]` | (7445, -6850) | 550×450 | 4 | kassel_fulda_riverfront_unterneustadt, kassel_unterneustadt_schillstrasse | kassel_wave47_v300 |
| KS-012 | T1 | Wesertor | Wesertor Hafen & Fulda Quay | `[7850,8350]×[-7480,-7150]` | (7960, -7310) | 500×330 | 2 | kassel_barge_ms_fulda, kassel_wesertor_hafen | kassel_wave15_v300 |
| KS-013 | T1 | Bettenhausen | Altmarkt Leipziger Gateway / Platz der Einheit | `[7850,8500]×[-7150,-6400]` | (7860, -6520) | 650×750 | 6 | kassel_altmarkt_leipziger_gateway, kassel_platz_einheit_salzmann | kassel_dez_schoenfeld_v300 |
| KS-014 | T1 | Vorderer Westen | Bebelplatz / Vorderer Westen | `[4300,4950]×[-7380,-6950]` | (4655, -7065) | 650×430 | 4 | kassel_vorderer_westen_bebelplatz | kassel_vorderer_westen_v300 |
| KS-015 | T1 | Vorderer Westen | Friedrich-Ebert / Vorderer Westen & Goethestern | `[4950,5600]×[-7480,-6840]` | (5530, -6975) | 650×640 | 6 | kassel_friedrich_ebert_vorderer_westen, kassel_wehlheiden_goethestern | kassel_autobahn_wave12_v300, kassel_inner_courtyards_v300, kassel_suedstadt_auefeld_v300, kassel_vorderer_westen_v300, kassel_wehlheiden_v300 |
| KS-016 | T1 | Vorderer Westen | Wilhelmshöher Allee Mid-East | `[5600,6080]×[-6840,-6520]` | (5810, -6620) | 480×320 | 2 | kassel_wilhelmshoeher_allee_mid_east | kassel_inner_courtyards_v300, kassel_suedstadt_auefeld_v300, kassel_wehlheiden_v300, kassel_wilhelmshoehe_v300 |
| KS-017 | T1 | Vorderer Westen | Wilhelmshöher Allee Mid-West | `[4250,4950]×[-6950,-6480]` | (4540, -6660) | 700×470 | 4 | kassel_wilhelmshoeher_allee_mid_west | kassel_inner_courtyards_v300, kassel_suedstadt_auefeld_v300, kassel_wehlheiden_v300, kassel_wilhelmshoehe_v300 |
| KS-018 | T1 | Wehlheiden | Kongress Palais / Wehlheiden Nord | `[3850,4300]×[-7380,-6950]` | (4145, -7080) | 450×430 | 4 | kassel_kongress_palais_wehlheiden | kassel_vorderer_westen_v300, kassel_wehlheiden_v300 |
| KS-019 | T1 | Bad Wilhelmshöhe | ICE-Bahnhof Wilhelmshöhe | `[2750,3350]×[-7100,-6480]` | (3140, -6720) | 600×620 | 6 | kassel_bahnhof_wilhelmshoehe | kassel_vorderer_westen_v300, kassel_wilhelmshoehe_v300 |
| KS-020 | T1 | Bad Wilhelmshöhe | Wilhelmshöher Allee West / Wahlershausen | `[1900,2750]×[-7100,-6480]` | (2390, -6830) | 850×620 | 9 | kassel_wilhelmshoeher_allee_west | kassel_vorderer_westen_v300, kassel_wilhelmshoehe_v300 |
| KS-021 | T1 | Bad Wilhelmshöhe | Bad Wilhelmshöhe / Kurhessen-Therme | `[1350,1900]×[-7100,-6400]` | (1745, -6785) | 550×700 | 6 | kassel_bad_wilhelmshoehe_kurhessen_therme | kassel_wave47_v300, kassel_wilhelmshoehe_v300 |
| KS-022 | T1 | Bad Wilhelmshöhe | Schloss Wilhelmshöhe / Bergpark Core | `[600,1350]×[-7100,-6400]` | (1015, -6935) | 750×700 | 6 | kassel_schloss_wilhelmshoehe | kassel_vorderer_westen_v300, kassel_wilhelmshoehe_v300 |
| KS-023 | T1 | Bad Wilhelmshöhe | Löwenburg & Bergpark West | `[0,600]×[-7100,-6400]` | (488, -6540) | 600×700 | 6 | kassel_loewenburg_bergpark | kassel_vorderer_westen_v300 |
| KS-024 | T1 | Bad Wilhelmshöhe | Herkules / Oktogon / Kaskaden | `[-820,0]×[-7350,-6400]` | (-598, -7050) | 820×950 | 6 | kassel_herkules_oktogon_kaskaden | kassel_vorderer_westen_v300, kassel_wilhelmshoehe_v300 |
| KS-025 | T1 | Nord-Holland | Universität Kassel / Holländischer Platz | `[6700,7450]×[-8060,-7480]` | (7130, -7750) | 750×580 | 6 | kassel_uni_hollaendischer_platz | — |
| KS-026 | T2 | Mitte | Karlsaue Fuchsbau / Fuldaufer | `[6900,7250]×[-6910,-6520]` | (7100, -6700) | 350×390 | 2 | — | — |
| KS-027 | T2 | Vorderer Westen | Schillerviertel / Kurt-Schumacher-Straße | `[5600,6080]×[-7280,-6840]` | (5840, -7060) | 480×440 | 4 | — | — |
| KS-028 | T2 | Südstadt | Südstadt Nord / Weinbergstraße | `[5100,5760]×[-6480,-6000]` | (5430, -6240) | 660×480 | 2 | — | — |
| KS-029 | T2 | Vorderer Westen | Park Schönfeld Nord / Teichwiesen | `[4950,5600]×[-6840,-6480]` | (5275, -6660) | 650×360 | 6 | — | — |
| KS-030 | T2 | Wehlheiden | Wehlheiden Nord / Kirchweg | `[3500,4250]×[-6950,-6400]` | (3875, -6675) | 750×550 | 4 | — | — |
| KS-031 | T2 | Wehlheiden | Wehlheiden Zentrum / Schönfelder Straße | `[3500,4450]×[-6400,-5850]` | (3975, -6125) | 950×550 | 4 | — | — |
| KS-032 | T2 | Wehlheiden | Wehlheiden Süd / Wehlheider Kreuz | `[4450,5100]×[-6400,-5850]` | (4775, -6125) | 650×550 | 6 | — | — |
| KS-033 | T2 | Südstadt | Frankfurter Straße Nord | `[5100,5800]×[-6000,-5450]` | (5450, -5725) | 700×550 | 4 | kassel_frankfurter_str_suedstadt | kassel_inner_courtyards_v300, kassel_suedstadt_auefeld_v300, kassel_wehlheiden_v300 |
| KS-034 | T2 | Südstadt | Auestadion / Eissporthalle / Damaschke | `[5300,6000]×[-5450,-4850]` | (5650, -5150) | 700×600 | 4 | kassel_auestadion_tram_hub, kassel_eissporthalle_damaschke | kassel_auestadion_karlsaue_v300 |
| KS-035 | T2 | Wehlheiden | Schloss Schönfeld / Botanischer Garten | `[4650,5300]×[-5450,-4850]` | (5135, -5010) | 650×600 | 4 | kassel_schloss_schoenfeld_botanischer | kassel_dez_schoenfeld_v300 |
| KS-036 | T2 | Südstadt | TÜV Hessen / Auefeld | `[4700,5400]×[-4850,-4250]` | (5050, -4550) | 700×600 | 4 | kassel_tuev_hessen_pruefstelle | kassel_tuev_v300 |
| KS-037 | T2 | Niederzwehren | DEZ Einkaufszentrum / Niederzwehren Nord | `[4400,5350]×[-4250,-3700]` | (4950, -3975) | 950×550 | 6 | kassel_dez_einkaufszentrum, kassel_niederzwehren_north_frankfurter | kassel_dez_schoenfeld_v300, kassel_niederzwehren_v300 |
| KS-038 | T2 | Waldau | Bugasee / Fuldaaue | `[6600,7500]×[-4850,-4250]` | (7215, -4475) | 900×600 | 4 | kassel_bugasee_fuldaaue | kassel_wave43_v300 |
| KS-039 | T2 | Südstadt | Damaschkestraße / A49 Corridor | `[5400,6600]×[-4850,-4250]` | (6000, -4550) | 1200×600 | 8 | — | — |
| KS-040 | T2 | Waldau | Messe Kassel / Hallen & Haupteingang | `[5400,6800]×[-4250,-3500]` | (6430, -3960) | 1400×750 | 8 | kassel_messe_hall12, kassel_messe_halls_east, kassel_messe_haupteingang, kassel_messe_north_fuldaaue, kassel_messe_parkplatz_verge, kassel_messe_railway_viaduct, kassel_messe_road_junction, kassel_messe_west_corridor | kassel_messe_v300 |
| KS-041 | T2 | Waldau | Damaschkestraße / Messe Südost | `[6800,7600]×[-4250,-3500]` | (6920, -3840) | 800×750 | 6 | kassel_damaschkestr_messe_surroundings | kassel_inner_courtyards_v300, kassel_messe_v300, kassel_suedstadt_auefeld_v300, kassel_wehlheiden_v300 |
| KS-042 | T2 | Waldau | Waldau Dorf / Wahlebach | `[7600,9100]×[-4550,-3600]` | (8100, -4080) | 1500×950 | 12 | kassel_eastbank_waldau_village_park, kassel_waldau_historic_village | kassel_eastbank_bettenhausen_v300, kassel_wave14_v300 |
| KS-043 | T2 | Bettenhausen | Bettenhausen / Leipziger Straße | `[7950,9200]×[-6400,-5450]` | (8600, -5925) | 1250×950 | 12 | kassel_bettenhausen_leipziger_tram4, kassel_eastbank_bettenhausen_leipziger | kassel_eastbank_bettenhausen_v300, kassel_wave40_v300 |
| KS-044 | T2 | Bettenhausen | Bettenhausen Nord / Sandershausen Corridor | `[8500,9600]×[-7150,-6400]` | (9000, -6750) | 1100×750 | 9 | kassel_eastbank_sandershausen_corridor | kassel_eastbank_bettenhausen_v300 |
| KS-045 | T2 | Unterneustadt | Unterneustadt Ost / Fuldainsel | `[7250,7850]×[-6700,-6100]` | (7550, -6400) | 600×600 | 4 | kassel_eastbank_unterneustadt_fulda | kassel_eastbank_bettenhausen_v300 |
| KS-046 | T2 | Niederzwehren | Brückenhof / Heinrich-Plett-Straße | `[2600,3600]×[-3450,-2850]` | (3100, -3150) | 1000×600 | 6 | kassel_brueckenhof_crossing, kassel_brueckenhof_surroundings | kassel_niederzwehren_v300 |
| KS-047 | T2 | Niederzwehren | Niederzwehren Nordwest / Korbacher Straße | `[3600,4400]×[-4300,-3450]` | (4100, -3875) | 800×850 | 6 | — | — |
| KS-048 | T2 | Niederzwehren | Niederzwehren Zentrum / Märchenviertel | `[4400,5400]×[-3700,-3050]` | (4760, -3380) | 1000×650 | 6 | kassel_niederzwehren_center, kassel_niederzwehren_dennhaeuser, kassel_niederzwehren_south_b3 | kassel_niederzwehren_v300 |
| KS-049 | T2 | Oberzwehren | Oberzwehren West / Zentrum & Tram Hub | `[2950,3550]×[-2850,-1650]` | (3270, -2350) | 600×1200 | 9 | kassel_oberzwehren_tram_hub | — |
| KS-050 | T2 | Oberzwehren | Oberzwehren Ost / Keilsberg | `[3550,4450]×[-2850,-2150]` | (3920, -2650) | 900×700 | 4 | kassel_oberzwehren_east_keilsberg | — |
| KS-051 | T2 | Oberzwehren | Mattenberg / Kronenacker | `[1800,2950]×[-2500,-1650]` | (2500, -2150) | 1150×850 | 6 | kassel_mattenberg_kronenacker, kassel_mattenberg_tram3 | kassel_wave22_v300 |
| KS-052 | T2 | Wesertor | Wesertor / Josephplatz | `[7450,7900]×[-8060,-7480]` | (7600, -7815) | 450×580 | 6 | — | — |
| KS-053 | T2 | Nord-Holland | Universität Nord / Nord-Holland | `[6700,7450]×[-8600,-8060]` | (7075, -8330) | 750×540 | 4 | kassel_north_uni_hollaendischer_platz | kassel_north_vellmar_v300 |
| KS-054 | T2 | Fasanenhof | Klinikum Möncheberg / Fasanenhof Süd | `[7450,8350]×[-8600,-8060]` | (7750, -8330) | 900×540 | 6 | kassel_klinikum_moencheberg | — |
| KS-055 | T2 | Nord-Holland | Nord-Holland / Schillerstraße | `[6000,6700]×[-8400,-7480]` | (6350, -7940) | 700×920 | 6 | — | — |
| KS-056 | T2 | Rothenditmold | Rothenditmold / Henschel & St. Joseph | `[5200,5800]×[-8700,-7900]` | (5500, -8300) | 600×800 | 6 | kassel_rothenditmold_henschel, kassel_rothenditmold_st_joseph | kassel_wave13_v300, kassel_wave49_v300 |
| KS-057 | T2 | Rothenditmold | Rothenditmold West / Wolfhager Straße | `[4400,5200]×[-8600,-7900]` | (4805, -8210) | 800×700 | 9 | kassel_north_rothenditmold_wolfhager | kassel_north_vellmar_v300 |
| KS-058 | T2 | Nord-Holland | Nord-Holland Nord / Holländische Straße | `[5800,6700]×[-9400,-8400]` | (6250, -8900) | 900×1000 | 9 | kassel_nord_hollaendische_vellmar | kassel_wave13_v300 |
| KS-059 | T2 | Nord-Holland | Nordstadt / Nordstadt-Höfe | `[6700,7500]×[-9350,-8600]` | (7050, -8975) | 800×750 | 4 | kassel_north_nordstadt_hoefe | kassel_north_vellmar_v300 |
| KS-060 | T2 | Fasanenhof | Fasanenhof / Erlöserkirche | `[7500,8350]×[-9350,-8600]` | (7800, -8955) | 850×750 | 4 | kassel_fasanenhof_erloeserkirche | kassel_wave49_v300 |
| KS-061 | T2 | Süsterfeld-Helleböhn | Süsterfeld / documenta urbana | `[2200,3600]×[-5650,-4300]` | (3000, -4900) | 1400×1350 | 16 | kassel_suesterfeld_hellboehn | — |
| KS-062 | T2 | Bad Wilhelmshöhe | Wahlershausen / Bad Wilhelmshöhe Süd | `[1900,3350]×[-6480,-5650]` | (2600, -6060) | 1450×830 | 8 | — | — |
| KS-063 | T2 | Kirchditmold | Kirchditmold / Tram 4 & Zentrum | `[2400,3350]×[-8250,-7100]` | (2950, -7750) | 950×1150 | 9 | kassel_kirchditmold_tram4 | — |
| KS-064 | T2 | Kirchditmold | Kirchditmold Ost / Rothenditmold Süd | `[3350,3850]×[-8250,-6950]` | (3600, -7600) | 500×1300 | 8 | — | — |
| KS-065 | T2 | Kirchditmold | Kirchditmold West / Wahlershausen Nord | `[1500,2400]×[-8250,-7100]` | (1950, -7675) | 900×1150 | 6 | — | — |
| KS-066 | T3 | Bad Wilhelmshöhe | Mulang / Druseltal Nord | `[400,1900]×[-6400,-5650]` | (1150, -6025) | 1500×750 | 8 | — | — |
| KS-067 | T3 | Bad Wilhelmshöhe | Habichtswald / Dörnberg Foothills | `[-820,400]×[-6400,-4300]` | (-210, -5350) | 1220×2100 | 15 | — | — |
| KS-068 | T3 | Brasselsberg | Brasselsberg Druseltal | `[400,2200]×[-5650,-4350]` | (1200, -5000) | 1800×1300 | 20 | kassel_brasselsberg_druseltal | kassel_wave15_v300 |
| KS-069 | T3 | Brasselsberg | Brasselsberg Dorf & Emmauskirche | `[400,2200]×[-4350,-3500]` | (1300, -3925) | 1800×850 | 10 | kassel_brasselsberg_emmauskirche | kassel_wave15_v300 |
| KS-070 | T3 | Nordshausen | Nordshausen / Klosterkirche | `[400,2600]×[-3500,-2500]` | (1500, -3000) | 2200×1000 | 12 | kassel_nordshausen_klosterkirche | kassel_nordshausen_v300, kassel_wave43_v300 |
| KS-071 | T3 | Harleshausen | Harleshausen / Erlöserkirche | `[1500,3600]×[-9050,-8250]` | (2550, -8650) | 2100×800 | 15 | kassel_harleshausen_erloeserkirche | kassel_wave14_v300 |
| KS-072 | T3 | Harleshausen | Harleshausen Nord / Höfe & Jungfernkopf West | `[1500,3600]×[-9550,-9050]` | (2550, -9300) | 2100×500 | 10 | kassel_harleshausen_west_jungfernkopf, kassel_north_harleshausen_hoefe | kassel_north_vellmar_v300, kassel_wave38_v300 |
| KS-073 | T3 | Jungfernkopf | Jungfernkopf / Zentrum & Rothenberg | `[3600,5200]×[-10100,-8600]` | (4100, -9550) | 1600×1500 | 16 | kassel_philippinenhof_jungfernkopf | kassel_wave22_v300 |
| KS-074 | T3 | Jungfernkopf | Jungfernkopf Nord / Am Kirschrain | `[2600,4200]×[-10700,-10100]` | (3400, -10400) | 1600×600 | 8 | — | — |
| KS-075 | T3 | Philippinenhof-Warteberg | Philippinenhof West / Berliner Straße | `[4200,5700]×[-10700,-10100]` | (4950, -10400) | 1500×600 | 8 | — | — |
| KS-076 | T3 | Philippinenhof-Warteberg | Philippinenhof-Warteberg / Warteberg | `[5800,7400]×[-10850,-9400]` | (6550, -10125) | 1600×1450 | 16 | kassel_philippinenhof_warteberg | kassel_wave22_v300 |
| KS-077 | T3 | Jungfernkopf | Jungfernkopf Ost / Rothenberg South | `[5200,5800]×[-10100,-9400]` | (5500, -9750) | 600×700 | 6 | — | — |
| KS-078 | T3 | Fasanenhof | Fasanenhof Nord / Ihringshausen Edge | `[7400,8350]×[-10050,-9350]` | (7900, -9700) | 950×700 | 9 | kassel_fasanenhof_ihringshausen | kassel_wave17_v300 |
| KS-079 | T3 | Wolfsanger-Hasenhecke | Wolfsanger / Fulda & Ortskern | `[8350,10400]×[-9100,-8000]` | (9375, -8550) | 2050×1100 | 15 | kassel_wolfsanger_fulda | kassel_wave15_v300 |
| KS-080 | T3 | Wolfsanger-Hasenhecke | Wolfsanger-Hasenhecke / Hasenhecke | `[8350,10400]×[-10200,-9100]` | (9375, -9650) | 2050×1100 | 15 | — | — |
| KS-081 | T3 | Nord-Holland | Nordstadt West / Wolfhager Straße Süd | `[5100,6000]×[-7900,-7480]` | (5550, -7690) | 900×420 | 4 | — | — |
| KS-082 | T3 | Waldau | Waldau Gewerbe / GVZ & IKEA | `[7800,9100]×[-3600,-2200]` | (8450, -2900) | 1300×1400 | 16 | kassel_lohfeldener_ruessel_a7 | kassel_autobahn_wave12_v300 |
| KS-083 | T3 | Niederzwehren | Industriepark West / Kraftwerk & Neue Mühle | `[5400,6800]×[-3500,-2350]` | (6150, -3025) | 1400×1150 | 12 | — | — |
| KS-084 | T3 | Niederzwehren | Industriepark Ost / Linde & Briefpostzentrum | `[6800,7800]×[-3500,-2400]` | (7350, -2975) | 1000×1100 | 9 | — | — |
| KS-085 | T3 | Niederzwehren | Niederzwehren Ost / Gleisachse | `[4450,5400]×[-3050,-2350]` | (4925, -2700) | 950×700 | 9 | — | — |
| KS-086 | T3 | Oberzwehren | Oberzwehren Gewerbe Süd / Hügelweg | `[3550,4450]×[-2150,-1650]` | (4000, -1900) | 900×500 | 4 | — | — |
| KS-087 | T3 | Oberzwehren | Oberzwehren Süd / Hannoversche Straße | `[4450,5800]×[-2350,-1650]` | (5125, -2000) | 1350×700 | 8 | — | — |
| KS-088 | T3 | Bettenhausen | Bettenhausen Ost / Gartenstadt Eichwald | `[9600,11100]×[-6700,-5300]` | (10150, -6000) | 1500×1400 | 16 | — | — |
| KS-089 | T3 | Forstfeld | Forstfeld / Lindenberg & Fuldaauen | `[9100,10800]×[-5300,-3650]` | (9950, -4475) | 1700×1650 | 16 | kassel_eastbank_forstfeld_lindenberg, kassel_forstfeld_lindenberg | kassel_eastbank_bettenhausen_v300 |
| KS-090 | T3 | Harleshausen | Habichtswald Ost / Dörnberg Foothills | `[200,1500]×[-8250,-7100]` | (850, -7675) | 1300×1150 | 9 | — | — |
| KS-091 | T3 | Harleshausen | Harleshausen West / Daspel | `[200,1500]×[-9350,-8250]` | (850, -8800) | 1300×1100 | 9 | — | — |
| KS-092 | T3 | Harleshausen | Daspel / Ahnatal Forest Edge | `[-820,1500]×[-10700,-9350]` | (340, -10025) | 2320×1350 | 20 | — | — |
| KS-093 | T3 | Bad Wilhelmshöhe | Bergpark / Habichtswald West Forest Edge | `[-820,200]×[-9350,-7350]` | (-310, -8350) | 1020×2000 | 15 | — | — |
| KS-094 | T3 | Jungfernkopf | Jungfernkopf West / Erlenloch | `[1500,2600]×[-10700,-9550]` | (2050, -10125) | 1100×1150 | 9 | — | — |
| KS-095 | T3 | Philippinenhof-Warteberg | Warteberg Nord / Rothwesten Edge | `[5800,7400]×[-11900,-10850]` | (6600, -11375) | 1600×1050 | 12 | — | — |
| KS-096 | T3 | Fasanenhof | Fasanenhof Nord / Ihringshausen Outer | `[7400,8350]×[-10850,-10050]` | (7875, -10450) | 950×800 | 6 | — | — |
| KS-097 | T3 | Wolfsanger-Hasenhecke | Wolfsanger Ost / Fulda Valley | `[10400,11800]×[-10200,-8800]` | (11100, -9500) | 1400×1400 | 16 | — | — |
| KS-098 | T3 | Wolfsanger-Hasenhecke | Wolfsanger Süd / Sandershausen Edge | `[10400,11800]×[-8800,-7800]` | (11100, -8300) | 1400×1000 | 12 | — | — |
| KS-099 | T3 | Bettenhausen | Bettenhausen Ost / Eichwald Nord | `[9600,11100]×[-7150,-6700]` | (10350, -6925) | 1500×450 | 8 | — | — |
| KS-100 | T3 | Waldau | Waldau Ost / Wahlebach Logistics Strip | `[9100,9715]×[-3600,-2200]` | (9407, -2900) | 615×1400 | 8 | — | — |

## Existing Kassel Model Directory Audit (84 dirs in `models/kassel_*`)

| Model Dir | Referenced Landmark IDs |
|---|---|
| `kassel_auestadion_karlsaue_v300` | kassel_auestadion_tram_hub, kassel_eissporthalle_damaschke, kassel_orangerie_karlsaue |
| `kassel_autobahn_wave12_v300` | kassel_fuldatalbruecke_a44, kassel_lohfeldener_ruessel_a7, kassel_wehlheiden_goethestern |
| `kassel_brasselsberg_west_v300` | kassel_west_, kassel_west_bad_wilhelmshoehe_sued, kassel_west_brasselsberg_villas, kassel_west_druseltal_corridor, kassel_west_marbachshoehe_hoefe, kassel_west_suesterfeld_helleboehn |
| `kassel_center_gaps_v300` | kassel_am_stern_tram_hub, kassel_grimmwelt_weinberg, kassel_lutherplatz_staendeplatz, kassel_rathaus_brueder_grimm_platz, kassel_scheidemannplatz_hub |
| `kassel_city_center_v300` | kassel_friedrichsplatz_fridericianum, kassel_koenigsplatz_hub, kassel_staatstheater_documentahalle |
| `kassel_dez_schoenfeld_v300` | kassel_dez_einkaufszentrum, kassel_platz_einheit_salzmann, kassel_schloss_schoenfeld_botanischer |
| `kassel_eastbank_bettenhausen_v300` | kassel_eastbank_, kassel_eastbank_bettenhausen_leipziger, kassel_eastbank_forstfeld_lindenberg, kassel_eastbank_sandershausen_corridor, kassel_eastbank_unterneustadt_fulda, kassel_eastbank_waldau_village_park, kassel_messe_ |
| `kassel_inner_courtyards_v300` | kassel_damaschkestr_messe_surroundings, kassel_frankfurter_str_suedstadt, kassel_friedrich_ebert_vorderer_westen, kassel_messe_, kassel_wilhelmshoeher_allee_mid_east, kassel_wilhelmshoeher_allee_mid_west |
| `kassel_inner_ring_v300` | kassel_kulturbahnhof_treppenstrasse, kassel_markthalle_bruederkirche, kassel_martinskirche_druselturm, kassel_rathaus_brueder_grimm_platz, kassel_treppenstrasse |
| `kassel_kulturbahnhof_v2` | kassel_banner |
| `kassel_messe_v300` | kassel_messe_hall12, kassel_messe_halls_east, kassel_messe_haupteingang, kassel_messe_north_fuldaaue, kassel_messe_parkplatz_verge, kassel_messe_railway_viaduct, kassel_messe_road_junction, kassel_messe_west_corridor |
| `kassel_niederzwehren_v300` | kassel_brueckenhof_crossing, kassel_niederzwehren_center, kassel_niederzwehren_north_frankfurter |
| `kassel_nordshausen_v300` | — |
| `kassel_north_vellmar_v300` | kassel_north_, kassel_north_harleshausen_hoefe, kassel_north_nordstadt_hoefe, kassel_north_rothenditmold_wolfhager, kassel_north_uni_hollaendischer_platz |
| `kassel_northeast_niestetal_v300` | — |
| `kassel_rathaus_v300` | kassel_rathaus_brueder_grimm_platz, kassel_rathaus_main, kassel_rathaus_plaza_junction, kassel_rathaus_surroundings |
| `kassel_suedstadt_auefeld_v300` | kassel_damaschkestr_messe_surroundings, kassel_frankfurter_str_suedstadt, kassel_friedrich_ebert_vorderer_westen, kassel_messe_, kassel_wilhelmshoeher_allee_mid_east, kassel_wilhelmshoeher_allee_mid_west |
| `kassel_tuev_v300` | kassel_tuev_hessen_pruefstelle |
| `kassel_vorderer_westen_v300` | kassel_bahnhof_wilhelmshoehe, kassel_herkules_oktogon_kaskaden, kassel_kongress_palais_wehlheiden, kassel_loewenburg_bergpark, kassel_schloss_wilhelmshoehe, kassel_vorderer_westen_bebelplatz, kassel_wilhelmshoeher_allee_west |
| `kassel_wave100_v300` | — |
| `kassel_wave102_v300` | — |
| `kassel_wave104_v300` | — |
| `kassel_wave105_v300` | — |
| `kassel_wave107_v300` | — |
| `kassel_wave109_v300` | — |
| `kassel_wave13_v300` | baunatal_kirchbauna_historic, kassel_nord_hollaendische_vellmar, kassel_rothenditmold_henschel |
| `kassel_wave14_v300` | kassel_harleshausen_erloeserkirche, kassel_waldau_historic_village |
| `kassel_wave15_v300` | kassel_brasselsberg_druseltal, kassel_brasselsberg_emmauskirche, kassel_wesertor_hafen, kassel_wolfsanger_fulda |
| `kassel_wave17_v300` | kassel_fasanenhof_ihringshausen |
| `kassel_wave19_v300` | — |
| `kassel_wave21_v300` | — |
| `kassel_wave22_v300` | kassel_mattenberg_tram3, kassel_philippinenhof_jungfernkopf, kassel_philippinenhof_warteberg |
| `kassel_wave23_v300` | — |
| `kassel_wave24_v300` | — |
| `kassel_wave26_v300` | — |
| `kassel_wave27_v300` | — |
| `kassel_wave29_v300` | — |
| `kassel_wave31_v300` | — |
| `kassel_wave32_v300` | — |
| `kassel_wave33_v300` | baunatal_hertingshausen_village_core |
| `kassel_wave35_v300` | — |
| `kassel_wave36_v300` | — |
| `kassel_wave38_v300` | kassel_harleshausen_west_jungfernkopf, kassel_nw |
| `kassel_wave40_v300` | kassel_bettenhausen_leipziger_tram4 |
| `kassel_wave41_v300` | — |
| `kassel_wave43_v300` | kassel_bugasee_fuldaaue, kassel_nordshausen_klosterkirche |
| `kassel_wave44_v300` | — |
| `kassel_wave46_v300` | — |
| `kassel_wave47_v300` | kassel_bad_wilhelmshoehe_kurhessen_therme, kassel_unterneustadt_schillstrasse |
| `kassel_wave49_v300` | kassel_fasanenhof_erloeserkirche, kassel_rothenditmold_st_joseph, kassel_suedstadt_weinberg_sepulkral |
| `kassel_wave50_v300` | — |
| `kassel_wave53_v300` | — |
| `kassel_wave54_v300` | — |
| `kassel_wave56_v300` | — |
| `kassel_wave57_v300` | — |
| `kassel_wave59_v300` | — |
| `kassel_wave61_v300` | — |
| `kassel_wave62_v300` | — |
| `kassel_wave64_v300` | — |
| `kassel_wave65_v300` | — |
| `kassel_wave66_v300` | — |
| `kassel_wave69_v300` | — |
| `kassel_wave70_v300` | — |
| `kassel_wave71_v300` | — |
| `kassel_wave72_v300` | — |
| `kassel_wave74_v300` | — |
| `kassel_wave75_v300` | — |
| `kassel_wave77_v300` | — |
| `kassel_wave78_v300` | — |
| `kassel_wave80_v300` | — |
| `kassel_wave81_v300` | — |
| `kassel_wave83_v300` | — |
| `kassel_wave85_v300` | — |
| `kassel_wave86_v300` | — |
| `kassel_wave87_v300` | — |
| `kassel_wave89_v300` | — |
| `kassel_wave90_v300` | — |
| `kassel_wave92_v300` | — |
| `kassel_wave93_v300` | — |
| `kassel_wave96_v300` | — |
| `kassel_wave97_v300` | — |
| `kassel_wave99_v300` | — |
| `kassel_wehlheiden_v300` | kassel_damaschkestr_messe_surroundings, kassel_frankfurter_str_suedstadt, kassel_friedrich_ebert_vorderer_westen, kassel_messe_, kassel_wilhelmshoeher_allee_mid_east, kassel_wilhelmshoeher_allee_mid_west |
| `kassel_wilhelmshoehe_v300` | kassel_bahnhof_wilhelmshoehe, kassel_herkules_oktogon_kaskaden, kassel_schloss_wilhelmshoehe, kassel_wilhelmshoeher_allee_west |

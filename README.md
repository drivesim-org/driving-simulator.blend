# driving-simulator.blend

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Fleet: 31 Vehicles](https://img.shields.io/badge/Fleet-31_Vehicles_%C2%B7_527_Renders-22c55e.svg)](https://drivesim-org.github.io/driving-simulator.blend/)
[![Interactive Showcase](https://img.shields.io/badge/GitHub_Pages-Interactive_Showcase-2563eb.svg)](https://drivesim-org.github.io/driving-simulator.blend/)
[![Legal Notice](https://img.shields.io/badge/Legal-NOTICE.md-64748b.svg)](NOTICE.md)
[![Simulator Engine](https://img.shields.io/badge/For-driving--simulator.cpp-ef4444.svg)](https://github.com/drivesim-org/driving-simulator.cpp)

Open-source library of **31 procedurally sculpted Blender 3D vehicle models** (`40,408` total verified meshes, `0` floating parts) built for [**`drivesim-org/driving-simulator.cpp`**](https://github.com/drivesim-org/driving-simulator.cpp) and interactive automotive & transport mechanics education.

> **Interactive Multilingual Showcase (GitHub Pages):**  
> **[https://drivesim-org.github.io/driving-simulator.blend/](https://drivesim-org.github.io/driving-simulator.blend/)**  
> Automatically adapts to the viewer's browser language with manual switching between **English · Deutsch · Русский · Español · Français** (default: English), featuring brand/category filters across all **31 vehicles**, **527 studio & cutaway renders**, and interactive **Passat B5 (`3B` vs `3BG`)** and **Polo III (`6N` vs `6N2`)** comparison sliders.

> **Legal Scope & Trademark Attribution:** All historical vehicle prototypes depict pre-2001 European designs (*DesignG § 27 Abs. 2*) referenced strictly descriptively (*Vorbild*, *§ 23 MarkenG*), while all transit, heavy, utility, motorcycle, and aircraft assets use neutral fictional **DriveSim** liveries. See [**`NOTICE.md`**](NOTICE.md) for full legal notices.

---

## Core Engineering Specification

Every model is generated deterministically from clean Python scripts in **Blender 5.3+**, exported to **`.blend`**, **`.glb` (glTF 2.0)**, and **`.fbx`**, and verified with a world-space **BVH floating-part audit (`0` floating meshes)**:

- **Glass-free direct cabin view**: unobstructed visibility into every driver cockpit, passenger salon, instrument cluster, steering wheel/yoke, pedal assembly, and door card.
- **Animated openable panels & working mechanisms**: 6 openable panels on cars (4 doors, hood, trunk/tailgate), sliding doors on VW T4, folding bus doors & wheelchair ramp, 52° tilting Actros cab, articulated tram doors & pantograph, 38° tipping trailer, duplex forklift mast, deploying 50t crane outriggers & telescopic boom, hinged motorcycle tank/seat, and aircraft doors/cowling/flaps/control surfaces.
- **Educational mechanical cutaways & full underbodies**: inline-3/4/5/6, V6, V8, Flat-4 Boxer, DC/AC tram traction, and hydrostatic drivetrains with crankshafts, pistons, connecting rods, valvetrains, clutches, gearboxes, axles, suspension, and exhausts.
- **Consistent DriveSim.org training liveries**: driving-school markings on passenger cars and neutral synthetic operator liveries (`DriveSim Transit`, `DriveSim Regional`, `DriveSim Logistics`, `DriveSim Agri`, `DriveSim Heavy`, `DriveSim Moto`, `DriveSim Air`) with zero third-party operator logos.

---

## Complete 31-Vehicle Fleet

### Volkswagen (9 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline](https://drivesim-org.github.io/driving-simulator.blend/?model=passat_3bg)** | 3B3 Sedan · PL45 (4703 × 1746 × 1462 mm) | 1.9 TDI PD (AVF, 130 PS) · 6-sp. 01E (Longitudinal) | `WOB BG 301` | `1,511` (`0` floating) | [`.blend`](models/vw_passat_b5_gp_3bg/VW_Passat_B5_GP_3BG_19TDI_Highline.blend) · [`.glb`](models/vw_passat_b5_gp_3bg/export/VW_Passat_B5_GP_3BG_19TDI_Highline.glb) · [`.fbx`](models/vw_passat_b5_gp_3bg/export/VW_Passat_B5_GP_3BG_19TDI_Highline.fbx) |
| **[VW Passat B5 (3B, 1998) 1.9 TDI Comfortline](https://drivesim-org.github.io/driving-simulator.blend/?model=passat_3b)** | 3B2 Sedan · PL45 (4703 × 1746 × 1462 mm) | 1.9 TDI (AFN, 110 PS, red 'I') · Longitudinal | `WOB B5 198` | `1,388` (`0` floating) | [`.blend`](models/vw_passat_b5_3b/VW_Passat_B5_3B_1998_19TDI.blend) · [`.glb`](models/vw_passat_b5_3b/export/VW_Passat_B5_3B_1998_19TDI.glb) · [`.fbx`](models/vw_passat_b5_3b/export/VW_Passat_B5_3B_1998_19TDI.fbx) |
| **[VW Bora (1J2, 1999) 1.9 TDI Sedan](https://drivesim-org.github.io/driving-simulator.blend/?model=bora_1j2)** | 1J2 Sedan · PQ34 (4376 × 1735 × 1460 mm) | 1.9 TDI (AHF, 110 PS) · 5-sp. 02J (Transverse) | `WOB BO 199` | `1,102` (`0` floating) | [`.blend`](models/vw_bora_1j2/VW_Bora_1J2_1999_19TDI.blend) · [`.glb`](models/vw_bora_1j2/export/VW_Bora_1J2_1999_19TDI.glb) · [`.fbx`](models/vw_bora_1j2/export/VW_Bora_1J2_1999_19TDI.fbx) |
| **[VW Golf IV (1J5) Variant (1999) 1.9 TDI](https://drivesim-org.github.io/driving-simulator.blend/?model=golf4_variant)** | 1J5 Variant Wagon · PQ34 (4397 × 1735 × 1485 mm) | 1.9 TDI (AHF, 110 PS) · 5-sp. 02J (Transverse) | `WOB G4 199` | `1,175` (`0` floating) | [`.blend`](models/vw_golf_iv_variant_1j5/VW_Golf_IV_Variant_1999_19TDI.blend) · [`.glb`](models/vw_golf_iv_variant_1j5/export/VW_Golf_IV_Variant_1999_19TDI.glb) · [`.fbx`](models/vw_golf_iv_variant_1j5/export/VW_Golf_IV_Variant_1999_19TDI.fbx) |
| **[VW Polo III GP (6N2, 2000) 1.4 TDI PD](https://drivesim-org.github.io/driving-simulator.blend/?model=polo_6n2)** | 6N2 5-Door Hatch · A03 (3743 × 1655 × 1420 mm) | 1.4 TDI PD (AMF, 75 PS, 3-cyl. + Balance Shaft) | `WOB P2 200` | `1,012` (`0` floating) | [`.blend`](models/vw_polo_iii_6n2/VW_Polo_III_6N2_2000_14TDI.blend) · [`.glb`](models/vw_polo_iii_6n2/export/VW_Polo_III_6N2_2000_14TDI.glb) · [`.fbx`](models/vw_polo_iii_6n2/export/VW_Polo_III_6N2_2000_14TDI.fbx) |
| **[VW Polo III (6N, 1998) 1.9 SDI](https://drivesim-org.github.io/driving-simulator.blend/?model=polo_6n)** | 6N 5-Door Hatch · A03 (3715 × 1655 × 1420 mm) | 1.9 SDI (AGD, 64 PS, 4-cyl. NA + VP37) | `WOB P6 198` | `1,008` (`0` floating) | [`.blend`](models/vw_polo_iii_6n/VW_Polo_III_6N_1998_19SDI.blend) · [`.glb`](models/vw_polo_iii_6n/export/VW_Polo_III_6N_1998_19SDI.glb) · [`.fbx`](models/vw_polo_iii_6n/export/VW_Polo_III_6N_1998_19SDI.fbx) |
| **[VW Lupo (6X, 1998) 1.4 TDI PD](https://drivesim-org.github.io/driving-simulator.blend/?model=lupo_6x)** | 6X 3-Door Hatch · A00 (3527 × 1639 × 1459 mm) | 1.4 TDI PD (AMF, 75 PS, 3-cyl.) · 5-sp. FWD | `WOB LU 198` | `938` (`0` floating) | [`.blend`](models/vw_lupo_6x/VW_Lupo_6X_1998_14TDI.blend) · [`.glb`](models/vw_lupo_6x/export/VW_Lupo_6X_1998_14TDI.glb) · [`.fbx`](models/vw_lupo_6x/export/VW_Lupo_6X_1998_14TDI.fbx) |
| **[VW Transporter T4 (70X, 1995) Multivan 2.5 TDI](https://drivesim-org.github.io/driving-simulator.blend/?model=vw_t4_1995)** | 70X Multivan · Sliding Door (4789 × 1840 × 1940 mm) | 2.5 TDI (ACV, 102 PS, 5-cyl.) · 5-sp. 02G FWD | `WOB T4 196` | `1,069` (`0` floating) | [`.blend`](models/vw_t4_1995/VW_T4_1995_Multivan_25TDI.blend) · [`.glb`](models/vw_t4_1995/export/VW_T4_1995_Multivan_25TDI.glb) · [`.fbx`](models/vw_t4_1995/export/VW_T4_1995_Multivan_25TDI.fbx) |
| **[VW Sharan I (7M, 1997) 1.9 TDI 7-Seat MPV](https://drivesim-org.github.io/driving-simulator.blend/?model=vw_sharan_7m)** | 7M 7-Seat MPV (4620 × 1810 × 1760 mm) | 1.9 TDI (AFN, 110 PS) · 5-sp. Transverse FWD | `WOB SH 197` | `1,220` (`0` floating) | [`.blend`](models/vw_sharan_7m/VW_Sharan_I_7M_1997_19TDI.blend) · [`.glb`](models/vw_sharan_7m/export/VW_Sharan_I_7M_1997_19TDI.glb) · [`.fbx`](models/vw_sharan_7m/export/VW_Sharan_I_7M_1997_19TDI.fbx) |

### Audi (2 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[Audi A3 (8L, 1999) 1.9 TDI 5-Door](https://drivesim-org.github.io/driving-simulator.blend/?model=audi_a3_8l)** | 8L 5-Door Hatch · PQ34 (4152 × 1735 × 1427 mm) | 1.9 TDI (AHF, 110 PS) · 5-sp. 02J (Transverse) | `IN A3 199` | `1,160` (`0` floating) | [`.blend`](models/audi_a3_8l/Audi_A3_8L_1999_19TDI.blend) · [`.glb`](models/audi_a3_8l/export/Audi_A3_8L_1999_19TDI.glb) · [`.fbx`](models/audi_a3_8l/export/Audi_A3_8L_1999_19TDI.fbx) |
| **[Audi A4 B5 (8D5, 1999) Avant 1.9 TDI](https://drivesim-org.github.io/driving-simulator.blend/?model=audi_a4_b5_avant)** | 8D5 Avant Wagon · PL45 (4488 × 1733 × 1417 mm) | 1.9 TDI (AFN/AJM, 115 PS) · 5-sp. Longitudinal | `IN A4 199` | `1,414` (`0` floating) | [`.blend`](models/audi_a4_b5_avant/Audi_A4_B5_Avant_1999_19TDI.blend) · [`.glb`](models/audi_a4_b5_avant/export/Audi_A4_B5_Avant_1999_19TDI.glb) · [`.fbx`](models/audi_a4_b5_avant/export/Audi_A4_B5_Avant_1999_19TDI.fbx) |

### BMW RWD (2 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[BMW 5 Series E39 Touring (2000) 530d](https://drivesim-org.github.io/driving-simulator.blend/?model=bmw_e39_touring)** | E39 Touring Wagon · RWD (4805 × 1800 × 1445 mm) | 3.0L R6 Common-Rail (M57D30, 193 PS) · 5-sp. ZF RWD | `M E3 900` | `1,447` (`0` floating) | [`.blend`](models/bmw_e39_touring/BMW_E39_Touring_2000_530d.blend) · [`.glb`](models/bmw_e39_touring/export/BMW_E39_Touring_2000_530d.glb) · [`.fbx`](models/bmw_e39_touring/export/BMW_E39_Touring_2000_530d.fbx) |
| **[BMW 7 Series E38 (1998) 740i V8](https://drivesim-org.github.io/driving-simulator.blend/?model=bmw_e38)** | E38 Executive Sedan · RWD (4984 × 1862 × 1435 mm) | 4.4L 90° V8 (M62B44, 286 PS) · 6-sp. Getrag 420G RWD | `M E3 898` | `1,603` (`0` floating) | [`.blend`](models/bmw_e38/BMW_E38_1998_740i.blend) · [`.glb`](models/bmw_e38/export/BMW_E38_1998_740i.glb) · [`.fbx`](models/bmw_e38/export/BMW_E38_1998_740i.fbx) |

### Mercedes-Benz Passenger Cars RWD (3 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[Mercedes-Benz C-Class W202 (1997) C 220 CDI](https://drivesim-org.github.io/driving-simulator.blend/?model=mb_w202)** | W202 Sedan · RWD (4516 × 1723 × 1427 mm) | 2.2L I4 CDI (OM 611, 125 PS) · 5-sp. RWD | `S C2 097` | `1,399` (`0` floating) | [`.blend`](models/mb_w202/MB_W202_1997_C220CDI.blend) · [`.glb`](models/mb_w202/export/MB_W202_1997_C220CDI.glb) · [`.fbx`](models/mb_w202/export/MB_W202_1997_C220CDI.fbx) |
| **[Mercedes-Benz E-Class W210 (1999) E 270 CDI](https://drivesim-org.github.io/driving-simulator.blend/?model=mb_w210)** | W210 Sedan · RWD (4818 × 1799 × 1440 mm) | 2.7L I5 CDI (OM 612, 170 PS) · 6-sp. RWD | `S E2 199` | `1,313` (`0` floating) | [`.blend`](models/mb_w210/MB_W210_1999_E270CDI.blend) · [`.glb`](models/mb_w210/export/MB_W210_1999_E270CDI.glb) · [`.fbx`](models/mb_w210/export/MB_W210_1999_E270CDI.fbx) |
| **[Mercedes-Benz S-Class W140 (1998) S 500 V8](https://drivesim-org.github.io/driving-simulator.blend/?model=mb_w140)** | W140 Luxury Sedan · RWD (5113 × 1886 × 1486 mm) | 5.0L 90° V8 (M119, 320 PS) · 5-sp. 722.6 Auto RWD | `S W1 498` | `1,536` (`0` floating) | [`.blend`](models/mb_w140/MB_W140_1998_S500.blend) · [`.glb`](models/mb_w140/export/MB_W140_1998_S500.glb) · [`.fbx`](models/mb_w140/export/MB_W140_1998_S500.fbx) |

### Opel (5 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[Opel Astra G Caravan (1998) 2.0 DTI 16V](https://drivesim-org.github.io/driving-simulator.blend/?model=opel_astra_g_caravan)** | T98 Caravan Wagon (4288 × 1709 × 1510 mm) | 2.0 DTI 16V (X20DTL, 100 PS) · 5-sp. F23 FWD | `GG AG 198` | `1,132` (`0` floating) | [`.blend`](models/opel_astra_g_caravan/Opel_Astra_G_Caravan_1998_20DTI.blend) · [`.glb`](models/opel_astra_g_caravan/export/Opel_Astra_G_Caravan_1998_20DTI.glb) · [`.fbx`](models/opel_astra_g_caravan/export/Opel_Astra_G_Caravan_1998_20DTI.fbx) |
| **[Opel Zafira A (1999) 2.0 DTI 16V Flex7](https://drivesim-org.github.io/driving-simulator.blend/?model=opel_zafira_a)** | T98 Flex7 7-Seat MPV (4317 × 1742 × 1684 mm) | 2.0 DTI 16V (Y20DTH, 100 PS) · 5-sp. F23 FWD | `GG ZA 199` | `1,195` (`0` floating) | [`.blend`](models/opel_zafira_a/Opel_Zafira_A_1999_20DTI.blend) · [`.glb`](models/opel_zafira_a/export/Opel_Zafira_A_1999_20DTI.glb) · [`.fbx`](models/opel_zafira_a/export/Opel_Zafira_A_1999_20DTI.fbx) |
| **[Opel Vectra B (1999) Caravan 2.0 DTI 16V](https://drivesim-org.github.io/driving-simulator.blend/?model=opel_vectra_b)** | J96 Caravan · GM2900 (4490 × 1707 × 1490 mm) | 2.0 DTI 16V (X20DTH, 100 PS) · 5-sp. F23 FWD | `GG VB 199` | `1,188` (`0` floating) | [`.blend`](models/opel_vectra_b/Opel_Vectra_B_1999_20DTI.blend) · [`.glb`](models/opel_vectra_b/export/Opel_Vectra_B_1999_20DTI.glb) · [`.fbx`](models/opel_vectra_b/export/Opel_Vectra_B_1999_20DTI.fbx) |
| **[Opel Corsa B (1997) 1.5 TD 5-Door](https://drivesim-org.github.io/driving-simulator.blend/?model=opel_corsa_b)** | S93 5-Door Hatch (3741 × 1608 × 1420 mm) | 1.5 TD Isuzu (X15DT, 67 PS) · 5-sp. F13 FWD | `GG CB 197` | `1,026` (`0` floating) | [`.blend`](models/opel_corsa_b/Opel_Corsa_B_1997_15TD.blend) · [`.glb`](models/opel_corsa_b/export/Opel_Corsa_B_1997_15TD.glb) · [`.fbx`](models/opel_corsa_b/export/Opel_Corsa_B_1997_15TD.fbx) |
| **[Opel Omega B (1999) 2.5 V6 Executive](https://drivesim-org.github.io/driving-simulator.blend/?model=opel_omega_b)** | V94 Business Sedan · RWD (4898 × 1776 × 1455 mm) | 2.5L 54° V6 (X25XE, 170 PS) · 5-sp. R25 RWD | `GG OB 199` | `1,432` (`0` floating) | [`.blend`](models/opel_omega_b/Opel_Omega_B_1999_25V6.blend) · [`.glb`](models/opel_omega_b/export/Opel_Omega_B_1999_25V6.glb) · [`.fbx`](models/opel_omega_b/export/Opel_Omega_B_1999_25V6.fbx) |

### Public Transit Buses & Light Rail Trams (4 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[Mercedes-Benz Citaro O 530 (1998) 12m City Bus](https://drivesim-org.github.io/driving-simulator.blend/?model=mb_citaro_o530)** | O 530 Low-Floor · 3 Doors (11950 × 2550 × 3080 mm) | 6.4L I6 Horizontal (OM 906 hLA, 279 PS) · ZF Ecomat | `S MB 530` | `1,424` (`0` floating) | [`.blend`](models/mb_citaro_o530/MB_Citaro_O530_1998.blend) · [`.glb`](models/mb_citaro_o530/export/MB_Citaro_O530_1998.glb) · [`.fbx`](models/mb_citaro_o530/export/MB_Citaro_O530_1998.fbx) |
| **[Setra S 315 NF (1996) 12m Regional Bus](https://drivesim-org.github.io/driving-simulator.blend/?model=setra_s315nf)** | S 315 NF Low-Entry · 2 Doors (12000 × 2500 × 3100 mm) | 12.0L I6 Horizontal (OM 457 hLA, 299 PS) · ZF Auto | `UL S 315` | `1,582` (`0` floating) | [`.blend`](models/setra_s315nf/Setra_S315NF_1996.blend) · [`.glb`](models/setra_s315nf/export/Setra_S315NF_1996.glb) · [`.fbx`](models/setra_s315nf/export/Setra_S315NF_1996.fbx) |
| **[DUEWAG N8C (1986) 3-Section Articulated Tram](https://drivesim-org.github.io/driving-simulator.blend/?model=duewag_n8c)** | N8C 3-Section · 8 Axles (26640 × 2300 × 3300 mm) | 2× 150 kW DC Chopper Traction Motors · 600V DC | `TW 401` | `2,785` (`0` floating) | [`.blend`](models/duewag_n8c/DUEWAG_N8C_1986_Tram.blend) · [`.glb`](models/duewag_n8c/export/DUEWAG_N8C_1986_Tram.glb) · [`.fbx`](models/duewag_n8c/export/DUEWAG_N8C_1986_Tram.fbx) |
| **[DUEWAG NGT 6C (1996) Low-Floor Articulated Tram](https://drivesim-org.github.io/driving-simulator.blend/?model=duewag_ngt6c)** | NGT 6C 3-Section · 70% Low-Floor (28750 × 2300 × 3300 mm) | 2× 180 kW 3-Phase AC + Roof IGBT Inverter · 600V DC | `TW 451` | `2,488` (`0` floating) | [`.blend`](models/duewag_ngt6c/DUEWAG_NGT6C_1996_Tram.blend) · [`.glb`](models/duewag_ngt6c/export/DUEWAG_NGT6C_1996_Tram.glb) · [`.fbx`](models/duewag_ngt6c/export/DUEWAG_NGT6C_1996_Tram.fbx) |

### Heavy Commercial, Agricultural, Industrial, Motorcycle & Light Aircraft (6 Models)

| Vehicle | Dimensions / Spec | Powertrain / Drive | Plate / ID | Meshes (BVH) | Downloads |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **[Mercedes-Benz Actros MP1 (1996) 1843 4×2 Tractor](https://drivesim-org.github.io/driving-simulator.blend/?model=mb_actros_mp1)** | Actros 1843 4×2 · Tilting Cab (5980 × 2500 × 3650 mm) | 11.9L 90° V6 (OM 501 LA, 428 PS) · 16-sp. Telligent | `S MB 184` | `1,040` (`0` floating) | [`.blend`](models/mb_actros_mp1/MB_Actros_MP1_1996_1843.blend) · [`.glb`](models/mb_actros_mp1/export/MB_Actros_MP1_1996_1843.glb) · [`.fbx`](models/mb_actros_mp1/export/MB_Actros_MP1_1996_1843.fbx) |
| **[4WD Agricultural Tractor + 2-Axle Tipping Trailer](https://drivesim-org.github.io/driving-simulator.blend/?model=generic_tractor_trailer)** | Tractor + 2-Axle Tipper (9840 × 2350 × 2880 mm) | 4.5L I4 Turbodiesel (110 hp) · 4WD Powershift + PTO | `DS AG 400` | `1,146` (`0` floating) | [`.blend`](models/generic_tractor_trailer/Generic_Tractor_Trailer.blend) · [`.glb`](models/generic_tractor_trailer/export/Generic_Tractor_Trailer.glb) · [`.fbx`](models/generic_tractor_trailer/export/Generic_Tractor_Trailer.fbx) |
| **[2.5t Diesel Counterbalance Forklift (DS-FL25)](https://drivesim-org.github.io/driving-simulator.blend/?model=generic_forklift)** | DS-FL25 Counterbalance (3650 × 1180 × 2150 mm) | 2.2L I4 Industrial Diesel · Hydrostatic Drive | `DS-FL25` | `793` (`0` floating) | [`.blend`](models/generic_forklift/Generic_Forklift_25t.blend) · [`.glb`](models/generic_forklift/export/Generic_Forklift_25t.glb) · [`.fbx`](models/generic_forklift/export/Generic_Forklift_25t.fbx) |
| **[50t 3-Axle 6×6 All-Terrain Mobile Crane (DriveSim Heavy)](https://drivesim-org.github.io/driving-simulator.blend/?model=generic_mobile_crane)** | AT-50 6×6 Carrier + Telescopic Boom (11100 × 2550 × 3650 mm) | 10.5L I6 Turbodiesel · 6×6 Transfer Case + Crane PTO | `DS CR 500` | `1,437` (`0` floating) | [`.blend`](models/generic_mobile_crane/Generic_Mobile_Crane_50t.blend) · [`.glb`](models/generic_mobile_crane/export/Generic_Mobile_Crane_50t.glb) · [`.fbx`](models/generic_mobile_crane/export/Generic_Mobile_Crane_50t.fbx) |
| **[650cc Road Driving-School Motorcycle (DriveSim Moto DS-650)](https://drivesim-org.github.io/driving-simulator.blend/?model=generic_motorcycle)** | DS-650 Naked · Cradle Frame (2104 × 787 × 1161 mm) | 650cc Parallel Twin DOHC · Wet Clutch + 6-sp. Sequential | `DS M 650` | `674` (`0` floating) | [`.blend`](models/generic_motorcycle/Generic_Road_Motorcycle_650.blend) · [`.glb`](models/generic_motorcycle/export/Generic_Road_Motorcycle_650.glb) · [`.fbx`](models/generic_motorcycle/export/Generic_Road_Motorcycle_650.fbx) |
| **[Single-Engine High-Wing Light Aircraft (DriveSim Air D-EDSM)](https://drivesim-org.github.io/driving-simulator.blend/?model=generic_aircraft)** | High-Wing NACA 2412 · Span 10.60 m (7900 × 10600 × 2650 mm) | Flat-4 Air-Cooled Boxer (160 hp, O-320) · 2-Blade Prop | `D-EDSM` | `771` (`0` floating) | [`.blend`](models/generic_aircraft/Generic_Light_Aircraft.blend) · [`.glb`](models/generic_aircraft/export/Generic_Light_Aircraft.glb) · [`.fbx`](models/generic_aircraft/export/Generic_Light_Aircraft.fbx) |

---

## Facelift Design Comparisons

### VW Passat B5 (`3B`, 1998) vs Passat B5 GP (`3BG`, 2000)

![Front Comparison — VW Passat B5 (3B, 1998) vs VW Passat B5 GP (3BG, 2000)](docs/assets/compare/compare_front_3b_vs_3bg.jpg)

![Rear Comparison — VW Passat B5 (3B, 1998) vs VW Passat B5 GP (3BG, 2000)](docs/assets/compare/compare_rear_3b_vs_3bg.jpg)

### VW Polo III (`6N`, 1998) vs Polo III GP (`6N2`, 2000)

![Front Comparison — VW Polo III (6N, 1998) vs VW Polo III GP (6N2, 2000)](docs/assets/compare/compare_front_6n_vs_6n2.jpg)

![Rear Comparison — VW Polo III (6N, 1998) vs VW Polo III GP (6N2, 2000)](docs/assets/compare/compare_rear_6n_vs_6n2.jpg)

---

## Fleet Visual Gallery (All 31 Models)

Click any vehicle title in the tables above or open the **[interactive GitHub Pages showcase](https://drivesim-org.github.io/driving-simulator.blend/)** to inspect all **17 studio, cockpit, cutaway, and underbody renders** per vehicle (**527 renders total**).

### Volkswagen (9 Models)

| VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline | VW Passat B5 (3B, 1998) 1.9 TDI Comfortline |
| :---: | :---: |
| ![Passat B5 GP (3BG, 2000)](docs/assets/passat_3bg/01_front34.jpg) | ![Passat B5 (3B, 1998)](docs/assets/passat_3b/01_front34.jpg) |

| VW Bora (1J2, 1999) 1.9 TDI Sedan | VW Golf IV (1J5) Variant (1999) 1.9 TDI |
| :---: | :---: |
| ![Bora (1J2, 1999)](docs/assets/bora_1j2/01_front34.jpg) | ![Golf IV Variant (1J5, 1999)](docs/assets/golf4_variant/01_front34.jpg) |

| VW Polo III GP (6N2, 2000) 1.4 TDI PD | VW Polo III (6N, 1998) 1.9 SDI |
| :---: | :---: |
| ![Polo III GP (6N2, 2000)](docs/assets/polo_6n2/01_front34.jpg) | ![Polo III (6N, 1998)](docs/assets/polo_6n/01_front34.jpg) |

| VW Lupo (6X, 1998) 1.4 TDI PD | VW Transporter T4 (70X, 1995) Multivan 2.5 TDI |
| :---: | :---: |
| ![Lupo (6X, 1998)](docs/assets/lupo_6x/01_front34.jpg) | ![T4 Multivan (1995)](docs/assets/vw_t4_1995/01_front34.jpg) |

| VW Sharan I (7M, 1997) 1.9 TDI 7-Seat MPV | Open / Working Mode & Internals |
| :---: | :---: |
| ![Sharan I (7M, 1997)](docs/assets/vw_sharan_7m/01_front34.jpg) | ![Sharan I (7M, 1997) Open](docs/assets/vw_sharan_7m/04_all_6_open.jpg) |

### Audi (2 Models)

| Audi A3 (8L, 1999) 1.9 TDI 5-Door | Audi A4 B5 (8D5, 1999) Avant 1.9 TDI |
| :---: | :---: |
| ![Audi A3 (8L, 1999)](docs/assets/audi_a3_8l/01_front34.jpg) | ![Audi A4 B5 Avant (1999)](docs/assets/audi_a4_b5_avant/01_front34.jpg) |

### BMW RWD (2 Models)

| BMW 5 Series E39 Touring (2000) 530d | BMW 7 Series E38 (1998) 740i V8 |
| :---: | :---: |
| ![BMW 5 E39 Touring (2000)](docs/assets/bmw_e39_touring/01_front34.jpg) | ![BMW 7 E38 (1998)](docs/assets/bmw_e38/01_front34.jpg) |

### Mercedes-Benz Passenger Cars RWD (3 Models)

| Mercedes-Benz C-Class W202 (1997) C 220 CDI | Mercedes-Benz E-Class W210 (1999) E 270 CDI |
| :---: | :---: |
| ![MB C-Class W202 (1997)](docs/assets/mb_w202/01_front34.jpg) | ![MB E-Class W210 (1999)](docs/assets/mb_w210/01_front34.jpg) |

| Mercedes-Benz S-Class W140 (1998) S 500 V8 | Open / Working Mode & Internals |
| :---: | :---: |
| ![MB S-Class W140 (1998)](docs/assets/mb_w140/01_front34.jpg) | ![MB S-Class W140 (1998) Open](docs/assets/mb_w140/04_all_6_open.jpg) |

### Opel (5 Models)

| Opel Astra G Caravan (1998) 2.0 DTI 16V | Opel Zafira A (1999) 2.0 DTI 16V Flex7 |
| :---: | :---: |
| ![Opel Astra G Caravan (1998)](docs/assets/opel_astra_g_caravan/01_front34.jpg) | ![Opel Zafira A (1999)](docs/assets/opel_zafira_a/01_front34.jpg) |

| Opel Vectra B (1999) Caravan 2.0 DTI 16V | Opel Corsa B (1997) 1.5 TD 5-Door |
| :---: | :---: |
| ![Opel Vectra B Caravan (1999)](docs/assets/opel_vectra_b/01_front34.jpg) | ![Opel Corsa B (1997)](docs/assets/opel_corsa_b/01_front34.jpg) |

| Opel Omega B (1999) 2.5 V6 Executive | Open / Working Mode & Internals |
| :---: | :---: |
| ![Opel Omega B (1999)](docs/assets/opel_omega_b/01_front34.jpg) | ![Opel Omega B (1999) Open](docs/assets/opel_omega_b/04_all_6_open.jpg) |

### Public Transit Buses & Light Rail Trams (4 Models)

| Mercedes-Benz Citaro O 530 (1998) 12m City Bus | Setra S 315 NF (1996) 12m Regional Bus |
| :---: | :---: |
| ![MB Citaro O 530 (1998)](docs/assets/mb_citaro_o530/01_front34.jpg) | ![Setra S 315 NF (1996)](docs/assets/setra_s315nf/01_front34.jpg) |

| DUEWAG N8C (1986) 3-Section Articulated Tram | DUEWAG NGT 6C (1996) Low-Floor Articulated Tram |
| :---: | :---: |
| ![DUEWAG N8C Tram (1986)](docs/assets/duewag_n8c/01_front34.jpg) | ![DUEWAG NGT 6C Tram (1996)](docs/assets/duewag_ngt6c/01_front34.jpg) |

### Heavy Commercial, Agricultural, Industrial, Motorcycle & Light Aircraft (6 Models)

| Mercedes-Benz Actros MP1 (1996) 1843 4×2 Tractor | 4WD Agricultural Tractor + 2-Axle Tipping Trailer |
| :---: | :---: |
| ![MB Actros MP1 1843 (1996)](docs/assets/mb_actros_mp1/01_front34.jpg) | ![Tractor + Trailer (Agri)](docs/assets/generic_tractor_trailer/01_front34.jpg) |

| 2.5t Diesel Counterbalance Forklift (DS-FL25) | 50t 3-Axle 6×6 All-Terrain Mobile Crane (DriveSim Heavy) |
| :---: | :---: |
| ![Forklift 2.5t (DS-FL25)](docs/assets/generic_forklift/01_front34.jpg) | ![Mobile Crane 50t (6×6)](docs/assets/generic_mobile_crane/01_front34.jpg) |

| 650cc Road Driving-School Motorcycle (DriveSim Moto DS-650) | Single-Engine High-Wing Light Aircraft (DriveSim Air D-EDSM) |
| :---: | :---: |
| ![Motorcycle 650cc (DS-650)](docs/assets/generic_motorcycle/01_front34.jpg) | ![Light Aircraft (D-EDSM)](docs/assets/generic_aircraft/01_front34.jpg) |

---

## Interactive Rig & Custom Properties

Each `.blend` file opens directly in **Studio Rendered Viewport (EEVEE + AgX)** with 9 standardized live **Custom Properties** on the vehicle Root Empty:

```text
open_door_FL      : 0.0 .. 1.0    # Front-Left Door / Cab Door / Side Stand
open_door_FR      : 0.0 .. 1.0    # Front-Right Door / Sliding Door / Mast Lift
open_door_RL      : 0.0 .. 1.0    # Rear-Left Door / Crane Outriggers / Flaps
open_door_RR      : 0.0 .. 1.0    # Rear-Right Door / Crane Boom / Ailerons
open_hood         : 0.0 .. 1.0    # Engine Hood / Tilting Cab / Tank / Cowling
open_trunk        : 0.0 .. 1.0    # Trunk / Tailgate / Trailer Tip / Ramp / Seat
steer_angle_deg   : -35 .. +35    # Steered Wheels / Fork / Rudder & Nose Gear
wheel_spin_deg    : -3600 .. 3600 # Wheels, Rotors, Sprockets & Tram Bogies
engine_crank_deg  : -3600 .. 3600 # Crankshaft, Propeller / Traction Motor
```

---

## Reproducible Headless Build

All 31 `.blend`, `.glb`, `.fbx`, procedural textures, and BVH audits can be rebuilt deterministically from source using **Blender 5.3+** and Python (`Pillow`, `numpy`):

```bash
# Example: rebuild any model in models/<vehicle_dir>
cd models/vw_passat_b5_gp_3bg   # or bmw_e38, duewag_n8c, generic_mobile_crane, generic_aircraft, ...
python3 generate_textures.py
blender --background --python assemble.py

# Verify 0 floating parts (world-space BVH) & render studio suite
blender --background --python audit_bvh_and_macro.py
blender --background --python render_full_suite.py
```

---

## Repository Layout

```text
driving-simulator.blend/
├── LICENSE                         # GNU Affero General Public License v3.0
├── NOTICE.md                       # Pre-2001 design scope, Vorbild attributions & § 7(e) notice
├── README.md                       # Complete 31-vehicle catalog & visual gallery
├── docs/                           # Multilingual GitHub Pages site (EN/DE/RU/ES/FR)
│   ├── index.html
│   ├── style.css
│   ├── i18n.js
│   ├── app.js
│   └── assets/                     # Web-optimized showcase renders (527 vehicle + 4 compare JPEGs)
└── models/                         # 31 reproducible procedural Blender vehicle builders
    ├── vw_passat_b5_gp_3bg/        # VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline
    ├── vw_passat_b5_3b/            # VW Passat B5 (3B, 1998) 1.9 TDI Comfortline
    ├── vw_bora_1j2/                # VW Bora (1J2, 1999) 1.9 TDI Sedan
    ├── vw_golf_iv_variant_1j5/     # VW Golf IV (1J5) Variant (1999) 1.9 TDI
    ├── vw_polo_iii_6n2/            # VW Polo III GP (6N2, 2000) 1.4 TDI PD
    ├── vw_polo_iii_6n/             # VW Polo III (6N, 1998) 1.9 SDI
    ├── vw_lupo_6x/                 # VW Lupo (6X, 1998) 1.4 TDI PD
    ├── vw_t4_1995/                 # VW Transporter T4 (70X, 1995) Multivan 2.5 TDI
    ├── vw_sharan_7m/               # VW Sharan I (7M, 1997) 1.9 TDI 7-Seat MPV
    ├── audi_a3_8l/                 # Audi A3 (8L, 1999) 1.9 TDI 5-Door
    ├── audi_a4_b5_avant/           # Audi A4 B5 (8D5, 1999) Avant 1.9 TDI
    ├── bmw_e39_touring/            # BMW 5 Series E39 Touring (2000) 530d
    ├── bmw_e38/                    # BMW 7 Series E38 (1998) 740i V8
    ├── mb_w202/                    # Mercedes-Benz C-Class W202 (1997) C 220 CDI
    ├── mb_w210/                    # Mercedes-Benz E-Class W210 (1999) E 270 CDI
    ├── mb_w140/                    # Mercedes-Benz S-Class W140 (1998) S 500 V8
    ├── opel_astra_g_caravan/       # Opel Astra G Caravan (1998) 2.0 DTI 16V
    ├── opel_zafira_a/              # Opel Zafira A (1999) 2.0 DTI 16V Flex7
    ├── opel_vectra_b/              # Opel Vectra B (1999) Caravan 2.0 DTI 16V
    ├── opel_corsa_b/               # Opel Corsa B (1997) 1.5 TD 5-Door
    ├── opel_omega_b/               # Opel Omega B (1999) 2.5 V6 Executive
    ├── mb_citaro_o530/             # Mercedes-Benz Citaro O 530 (1998) 12m City Bus
    ├── setra_s315nf/               # Setra S 315 NF (1996) 12m Regional Bus
    ├── duewag_n8c/                 # DUEWAG N8C (1986) 3-Section Articulated Tram
    ├── duewag_ngt6c/               # DUEWAG NGT 6C (1996) Low-Floor Articulated Tram
    ├── mb_actros_mp1/              # Mercedes-Benz Actros MP1 (1996) 1843 4×2 Tractor
    ├── generic_tractor_trailer/    # 4WD Agricultural Tractor + 2-Axle Tipping Trailer
    ├── generic_forklift/           # 2.5t Diesel Counterbalance Forklift (DS-FL25)
    ├── generic_mobile_crane/       # 50t 3-Axle 6×6 All-Terrain Mobile Crane (DriveSim Heavy)
    ├── generic_motorcycle/         # 650cc Road Driving-School Motorcycle (DriveSim Moto DS-650)
    └── generic_aircraft/           # Single-Engine High-Wing Light Aircraft (DriveSim Air D-EDSM)
```

---

## License & Legal Notice

This repository and all procedural Blender build scripts, textures, and exported 3D vehicle models are licensed under the **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)**. See [**`LICENSE`**](LICENSE) for license terms and [**`NOTICE.md`**](NOTICE.md) for historical design scope and trademark attributions.

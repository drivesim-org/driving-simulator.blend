# driving-simulator.blend

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Interactive Showcase](https://img.shields.io/badge/GitHub_Pages-Interactive_Showcase-2563eb.svg)](https://drivesim-org.github.io/driving-simulator.blend/)
[![Simulator Engine](https://img.shields.io/badge/For-driving--simulator.cpp-ef4444.svg)](https://github.com/drivesim-org/driving-simulator.cpp)

Open-source, procedurally sculpted **Blender 3D vehicle models** built for [**`drivesim-org/driving-simulator.cpp`**](https://github.com/drivesim-org/driving-simulator.cpp) and interactive automotive mechanics education.

> **Interactive Multilingual Showcase (GitHub Pages):**  
> **[https://drivesim-org.github.io/driving-simulator.blend/](https://drivesim-org.github.io/driving-simulator.blend/)**  
> Automatically adapts to the viewer's browser language with manual switching between **English · Deutsch · Русский · Español · Français** (default: English), featuring interactive **Passat B5 (`3B`) vs Passat B5 GP (`3BG`)** and **Polo III (`6N`) vs Polo III GP (`6N2`)** comparison sliders plus 17 studio & macro renders per vehicle.

---

## Included Vehicle Fleet

Every vehicle is built from clean, reproducible Python scripts in **Blender 5.3+**, exported to **`.blend`**, **`.glb` (glTF 2.0)**, and **`.fbx`**, and verified with a world-space **BVH floating-part audit (`0` floating meshes)**.

All models share the core **DriveSim.org** specification:
- **Glass-free direct cabin view** (no window panes, so the driver's cockpit, pedals, seats, and door cards are unobstructed).
- **6 individually openable panels** (4 doors, hood, trunk/tailgate) with hinges, jambs, check straps, door cards, and weatherstripping.
- **Complete mechanical internals** for mechanics training: animated 1.9 TDI crankshaft/pistons/rods/camshaft/turbo cutaway, clutch + gearbox cutaway, and full underbody with subframe, suspension, exhaust, fuel tank, and heat shields.
- **DriveSim.org livery**: decals on the hood, both front doors, rear bumper, license plate holders, and a full-width **`Driving School`** roof lightbox mounted between the sunroof and roof antenna.

| Model | Generation / Year | Engine & Gearbox | Interior & Wheels | Plate | Meshes (BVH) | Files |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VW Passat B5 GP (`3BG`) Highline** | Facelift `3B3` Sedan (10/2000) | 1.9 TDI PD (`AVF`, 130 PS) · 6-sp. `01E` | Sonnenbeige Leather/Alcantara + Vavona Wood · 16" `Road America` | `WOB BG 301` | `1,511` (`0` floating) | [`.blend`](models/vw_passat_b5_gp_3bg/VW_Passat_B5_GP_3BG_19TDI_Highline.blend) · [`.glb`](models/vw_passat_b5_gp_3bg/export/VW_Passat_B5_GP_3BG_19TDI_Highline.glb) · [`.fbx`](models/vw_passat_b5_gp_3bg/export/VW_Passat_B5_GP_3BG_19TDI_Highline.fbx) |
| **VW Passat B5 (`3B`) Comfortline** | Pre-facelift `3B2` Sedan (1998) | 1.9 TDI (`AFN`, 110 PS, red `I`) · Longitudinal | Anthracite Cloth + Satin Graphite + `VW Gamma` · 16" `Wellington` | `WOB B5 198` | `1,388` (`0` floating) | [`.blend`](models/vw_passat_b5_3b/VW_Passat_B5_3B_1998_19TDI.blend) · [`.glb`](models/vw_passat_b5_3b/export/VW_Passat_B5_3B_1998_19TDI.glb) · [`.fbx`](models/vw_passat_b5_3b/export/VW_Passat_B5_3B_1998_19TDI.fbx) |
| **VW Bora (`1J2`) Sedan** | `PQ34` 4-Door Sedan (1999) | 1.9 TDI (`AHF`, 110 PS, red `I`) · 5-sp. `02J` (Transverse) | Anthracite Velour + Blue/Red Cluster · 16" `Avus II` | `WOB BO 199` | `1,102` (`0` floating) | [`.blend`](models/vw_bora_1j2/VW_Bora_1J2_1999_19TDI.blend) · [`.glb`](models/vw_bora_1j2/export/VW_Bora_1J2_1999_19TDI.glb) · [`.fbx`](models/vw_bora_1j2/export/VW_Bora_1J2_1999_19TDI.fbx) |
| **VW Golf IV (`1J5`) Variant** | `PQ34` Station Wagon (1999) | 1.9 TDI (`AHF`, 110 PS) · 5-sp. `02J` (Transverse) | Anthracite Velour + Blue/Red Cluster · 16" `Montreal II` | `WOB G4 199` | `1,175` (`0` floating) | [`.blend`](models/vw_golf_iv_variant_1j5/VW_Golf_IV_Variant_1999_19TDI.blend) · [`.glb`](models/vw_golf_iv_variant_1j5/export/VW_Golf_IV_Variant_1999_19TDI.glb) · [`.fbx`](models/vw_golf_iv_variant_1j5/export/VW_Golf_IV_Variant_1999_19TDI.fbx) |
| **VW Polo III GP (`6N2`) 5-Door** | Facelift `A03` Hatchback (2000) | 1.4 TDI PD (`AMF`, 75 PS, 3-cyl. Turbo + SMIC) · Transverse | Anthracite Cloth + Dual-Pod Blue/Red Cluster + `Climatronic` · 14" `6N2` 8-Petal | `WOB P2 200` | `1,012` (`0` floating) | [`.blend`](models/vw_polo_iii_6n2/VW_Polo_III_6N2_2000_14TDI.blend) · [`.glb`](models/vw_polo_iii_6n2/export/VW_Polo_III_6N2_2000_14TDI.glb) · [`.fbx`](models/vw_polo_iii_6n2/export/VW_Polo_III_6N2_2000_14TDI.fbx) |
| **VW Polo III (`6N`) 5-Door** | Pre-facelift `A03` Hatchback (1998) | 1.9 SDI (`AGD`, 64 PS, 4-cyl. NA + VP37) · Transverse | Anthracite Cloth + Green Cluster + `VW Beta IV` · 14" `6N` 7-Window | `WOB P6 198` | `1,008` (`0` floating) | [`.blend`](models/vw_polo_iii_6n/VW_Polo_III_6N_1998_19SDI.blend) · [`.glb`](models/vw_polo_iii_6n/export/VW_Polo_III_6N_1998_19SDI.glb) · [`.fbx`](models/vw_polo_iii_6n/export/VW_Polo_III_6N_1998_19SDI.fbx) |

---

## Passat B5 (`3B`, 1998) vs Passat B5 GP (`3BG`, 2000) Design Comparison

Both Passat generations share the sculpted PL45 sedan body and arched roofline, while faithfully reproducing every visual difference between the pre-facelift **`3B`** and facelift **`3BG`** (verified against Wikipedia reference photography):

![Front Comparison — VW Passat B5 (3B, 1998) vs VW Passat B5 GP (3BG, 2000)](docs/assets/compare/compare_front_3b_vs_3bg.jpg)

![Rear Comparison — VW Passat B5 (3B, 1998) vs VW Passat B5 GP (3BG, 2000)](docs/assets/compare/compare_rear_3b_vs_3bg.jpg)

---

## Polo III (`6N`, 1998) vs Polo III GP (`6N2`, 2000) Design Comparison

Both 5-door hatchbacks share the compact **VW A03 (PQ23)** chassis (`2,407 mm` wheelbase, torsion-beam rear axle, `4×100` hubs), while capturing every authentic facelift difference verified against Wikipedia reference photography — including the hood VW emblem cutout, crystal vs fluted/amber headlights, painted vs black trim, license plate relocation from tailgate to rear bumper, all-red vs amber/ruby/clear taillights, 3-cyl. `1.4 TDI PD (AMF)` vs 4-cyl. `1.9 SDI (AGD)`, and Lupo-style blue/red dual-pod cluster vs classic green `6N` cluster:

![Front Comparison — VW Polo III (6N, 1998) vs VW Polo III GP (6N2, 2000)](docs/assets/compare/compare_front_6n_vs_6n2.jpg)

![Rear Comparison — VW Polo III (6N, 1998) vs VW Polo III GP (6N2, 2000)](docs/assets/compare/compare_rear_6n_vs_6n2.jpg)

---

## Visual Showcase Previews

### 1. VW Passat B5 GP (`3BG`, 10/2000) · 1.9 TDI Highline

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Passat 3BG Front 3/4](docs/assets/passat_3bg/01_front34.jpg) | ![Passat 3BG Rear 3/4](docs/assets/passat_3bg/02_rear34.jpg) |

| All 6 Panels Open | Highline Sonnenbeige Cockpit |
| :---: | :---: |
| ![Passat 3BG All 6 Open](docs/assets/passat_3bg/04_all_6_open.jpg) | ![Passat 3BG Cockpit](docs/assets/passat_3bg/10_cockpit.jpg) |

| 1.9 TDI Engine Cutaway | Complete Underbody |
| :---: | :---: |
| ![Passat 3BG Engine Cutaway](docs/assets/passat_3bg/15_engine_cutaway.jpg) | ![Passat 3BG Underbody](docs/assets/passat_3bg/17_underbody.jpg) |

### 2. VW Passat B5 (`3B`, 1998) · 1.9 TDI Comfortline

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Passat 3B Front 3/4](docs/assets/passat_3b/01_front34.jpg) | ![Passat 3B Rear 3/4](docs/assets/passat_3b/02_rear34.jpg) |

| Split Headlight & Black Grille | Classic 3B Ruby Taillight |
| :---: | :---: |
| ![Passat 3B Headlight](docs/assets/passat_3b/07_headlight.jpg) | ![Passat 3B Taillight](docs/assets/passat_3b/08_taillight.jpg) |

| Anthracite Cockpit (`VW Gamma` + `6-CD`) | 16" `VW Wellington` Alloy & Brake |
| :---: | :---: |
| ![Passat 3B Cockpit](docs/assets/passat_3b/10_cockpit.jpg) | ![Passat 3B Wheel](docs/assets/passat_3b/09_wheel_brake.jpg) |

### 3. VW Bora (`1J2`, 1999) · 1.9 TDI Sedan

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Bora 1J2 Front 3/4](docs/assets/bora_1j2/01_front34.jpg) | ![Bora 1J2 Rear 3/4](docs/assets/bora_1j2/02_rear34.jpg) |

| All 6 Panels Open | Open Sedan Trunk (`Avus II` 16" Spare) |
| :---: | :---: |
| ![Bora 1J2 All 6 Open](docs/assets/bora_1j2/04_all_6_open.jpg) | ![Bora 1J2 Open Trunk](docs/assets/bora_1j2/13_trunk_open.jpg) |

| Bora Crystal Headlight & 3-Slat Grille | 16" `VW Avus II` Alloy & Brake |
| :---: | :---: |
| ![Bora 1J2 Headlight](docs/assets/bora_1j2/07_headlight.jpg) | ![Bora 1J2 Wheel](docs/assets/bora_1j2/09_wheel_brake.jpg) |

### 4. VW Golf IV (`1J5`) Variant (1999) · 1.9 TDI

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Golf IV Front 3/4](docs/assets/golf4_variant/01_front34.jpg) | ![Golf IV Rear 3/4](docs/assets/golf4_variant/02_rear34.jpg) |

| All 6 Panels Open | Golf IV Blue/Red Cockpit |
| :---: | :---: |
| ![Golf IV All 6 Open](docs/assets/golf4_variant/04_all_6_open.jpg) | ![Golf IV Cockpit](docs/assets/golf4_variant/10_cockpit.jpg) |

| Transverse 1.9 TDI (`AHF`) Cutaway | PQ34 Complete Underbody |
| :---: | :---: |
| ![Golf IV Engine Cutaway](docs/assets/golf4_variant/15_engine_cutaway.jpg) | ![Golf IV Underbody](docs/assets/golf4_variant/17_underbody.jpg) |

### 5. VW Polo III GP (`6N2`, 2000) · 1.4 TDI PD (3-Cylinder)

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Polo 6N2 Front 3/4](docs/assets/polo_6n2/01_front34.jpg) | ![Polo 6N2 Rear 3/4](docs/assets/polo_6n2/02_rear34.jpg) |

| Dual-Pod Blue/Red Cockpit (`Climatronic`) | Transverse 3-Cyl. 1.4 TDI PD (`AMF`) + Turbo/SMIC |
| :---: | :---: |
| ![Polo 6N2 Cockpit](docs/assets/polo_6n2/10_cockpit.jpg) | ![Polo 6N2 Engine Bay](docs/assets/polo_6n2/14_engine_bay.jpg) |

| Crystal Headlight & Hood Cutout Grille | 14" `VW Polo 6N2` 8-Petal Wheel (`4×100`) |
| :---: | :---: |
| ![Polo 6N2 Headlight](docs/assets/polo_6n2/07_headlight.jpg) | ![Polo 6N2 Wheel](docs/assets/polo_6n2/09_wheel_brake.jpg) |

### 6. VW Polo III (`6N`, 1998) · 1.9 SDI

| Exterior Front 3/4 | Exterior Rear 3/4 |
| :---: | :---: |
| ![Polo 6N Front 3/4](docs/assets/polo_6n/01_front34.jpg) | ![Polo 6N Rear 3/4](docs/assets/polo_6n/02_rear34.jpg) |

| All 6 Panels Open | Classic Green 6N Cockpit (`VW Beta IV`) |
| :---: | :---: |
| ![Polo 6N All 6 Open](docs/assets/polo_6n/04_all_6_open.jpg) | ![Polo 6N Cockpit](docs/assets/polo_6n/10_cockpit.jpg) |

| Transverse 1.9 SDI (`AGD`) Engine Bay | A03 Complete Underbody |
| :---: | :---: |
| ![Polo 6N Engine Bay](docs/assets/polo_6n/14_engine_bay.jpg) | ![Polo 6N Underbody](docs/assets/polo_6n/17_underbody.jpg) |

See all **102 high-resolution renders** (including door cards, open trunks, engine & gearbox cutaways, and wheel/brake close-ups) on the **[interactive GitHub Pages showcase](https://drivesim-org.github.io/driving-simulator.blend/)**.

---

## Interactive Rig & Custom Properties

Each `.blend` file opens directly in **Studio Rendered Viewport (EEVEE + AgX)** with live **Custom Properties** on the vehicle Root Empty (`VW_Passat_B5_GP_Root`, `VW_Passat_B5_3B_Root`, `VW_Bora_1J2_Root`, `VW_Golf_IV_Variant_Root`, `VW_Polo_III_6N_Root`, or `VW_Polo_III_6N2_Root`):

```text
open_door_FL      : 0.0 .. 1.0    # Front-Left Door hinge
open_door_FR      : 0.0 .. 1.0    # Front-Right Door hinge
open_door_RL      : 0.0 .. 1.0    # Rear-Left Door hinge
open_door_RR      : 0.0 .. 1.0    # Rear-Right Door hinge
open_hood         : 0.0 .. 1.0    # Engine Hood hinge
open_trunk        : 0.0 .. 1.0    # Trunk Lid / Variant Liftgate hinge
steer_angle_deg   : -35 .. +35    # Front wheel knuckles + Steering Wheel (15:1)
wheel_spin_deg    : -3600 .. 3600 # All 4 wheels + brake rotors
engine_crank_deg  : -3600 .. 3600 # Crankshaft, DMF/Clutch (1:1), Camshaft (1:2)
```

---

## Reproducible Headless Build

All `.blend`, `.glb`, `.fbx`, and procedural textures can be rebuilt deterministically from source using **Blender 5.3+** and Python (`Pillow`, `numpy`):

```bash
# Example: rebuild VW Passat B5 (3B, 1998)
cd models/vw_passat_b5_3b
python3 generate_textures.py
blender --background --python assemble.py

# Optional: render studio showcase & macro audit suites
blender --background --python render_full_suite.py
blender --background --python audit_render_macro.py
```

The same three commands work inside `models/vw_passat_b5_gp_3bg`, `models/vw_bora_1j2`, `models/vw_golf_iv_variant_1j5`, `models/vw_polo_iii_6n`, and `models/vw_polo_iii_6n2`.

---

## Repository Layout

```text
driving-simulator.blend/
├── LICENSE                         # GNU Affero General Public License v3.0
├── README.md                       # Overview & showcase previews
├── docs/                           # Multilingual GitHub Pages site (EN/DE/RU/ES/FR)
│   ├── index.html
│   ├── style.css
│   ├── i18n.js
│   ├── app.js
│   └── assets/                     # Web-optimized showcase renders (106 JPEGs)
└── models/
    ├── vw_passat_b5_3b/            # Pre-facelift VW Passat B5 (3B, 1998) 1.9 TDI
    ├── vw_passat_b5_gp_3bg/        # Facelift VW Passat B5 GP (3BG, 2000) 1.9 TDI Highline
    ├── vw_bora_1j2/                # VW Bora (1J2, 1999) 1.9 TDI Sedan (PQ34)
    ├── vw_golf_iv_variant_1j5/     # VW Golf IV (1J5) Variant (1999) 1.9 TDI
    ├── vw_polo_iii_6n/             # Pre-facelift VW Polo III (6N, 1998) 1.9 SDI 5-Door (A03)
    └── vw_polo_iii_6n2/            # Facelift VW Polo III GP (6N2, 2000) 1.4 TDI PD 3-Cyl. (A03)
```

---

## License

This repository and all procedural Blender build scripts, textures, and exported 3D vehicle models are licensed under the **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)**. See [LICENSE](LICENSE) for full terms.

# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Build all 7 anatomically realistic dressed European human characters,
export clean game-ready articulated `.glb` files into `export/`, and save
individual `.blend` files plus a combined showcase `humans_european.blend`.

Archetypes:
  1. human_male_jacket  (1.78 m) - Tailored bomber/field jacket, slim jeans, leather sneakers
  2. human_male_casual  (1.78 m) - Short-sleeve polo (exposed forearms), chinos, trainers
  3. human_female_coat  (1.66 m) - Knee-length European wool trench coat, scarf, tights, ankle boots
  4. human_female_dress (1.66 m) - Pleated midi dress, light cardigan, bare calves, flats, ponytail
  5. human_senior_coat  (1.70 m) - Classic European wool overcoat, scarf, flat cap, wool trousers
  6. human_child_hoodie (1.28 m) - Pullover hoodie with draped hood & kangaroo pocket, jeans, sneakers
  7. human_worker_hivis (1.78 m) - EN ISO 20471 hi-vis vest w/ 3D reflective bands, cargo trousers, boots
"""

import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import anatomy as A
import clothing as CL


ARCHETYPES = [
    {
        "name": "human_male_jacket",
        "body": "adult_male",
        "hair": "short_parted",
        "lower": "slim_jeans",
        "shoes": "sneaker",
        "palette": {
            "Skin": "#DFB497",
            "Hair": "#4A3121",
            "Top": "#3B4F45",        # European olive-slate bomber jacket
            "Bottom": "#2D3D54",     # Indigo slim jeans
            "Shoes": "#6E462C",      # Cognac leather sneakers
            "Accessory": "#D8CEBC",  # Warm off-white inner crew shirt & trim
            "EyeIris": "#4B7090",
            "Lips": "#CC8F80",
            "ShoeSole": "#EAE6DE",   # Crisp off-white sneaker cupsole
            "MetalTrim": "#C4CCD4",
        },
    },
    {
        "name": "human_male_casual",
        "body": "adult_male",
        "hair": "short_wavy",
        "lower": "chinos",
        "shoes": "trainer",
        "palette": {
            "Skin": "#E5BBA0",
            "Hair": "#7B5B37",       # Warm dark European blonde
            "Top": "#2F6684",        # Mediterranean slate-blue polo
            "Bottom": "#A89478",     # Warm sand European chinos
            "Shoes": "#334257",      # Navy athletic trainers
            "Accessory": "#5B4331",  # Leather belt & polo placket trim
            "EyeIris": "#5A7050",
            "Lips": "#CE9284",
            "ShoeSole": "#E5E6E4",
            "MetalTrim": "#C6CDD4",
        },
    },
    {
        "name": "human_female_coat",
        "body": "adult_female",
        "hair": "shoulder_flowing",
        "lower": "tights",
        "shoes": "ankle_boot",
        "palette": {
            "Skin": "#E7BFA7",
            "Hair": "#633220",       # Warm European chestnut-auburn
            "Top": "#BA8E62",        # Tailored camel wool trench coat
            "Bottom": "#2B2E36",     # Dark opaque tights
            "Shoes": "#3B2820",      # Dark espresso leather ankle boots
            "Accessory": "#7E2432",  # Cozy burgundy knitted scarf & belt
            "EyeIris": "#4E785E",
            "Lips": "#C67B78",
            "ShoeSole": "#222428",
            "MetalTrim": "#C7B28A",  # Brushed warm brass buttons/buckle
        },
    },
    {
        "name": "human_female_dress",
        "body": "adult_female",
        "hair": "ponytail_chic",
        "lower": "bare_legs",
        "shoes": "dress_flat",
        "palette": {
            "Skin": "#E3B89E",
            "Hair": "#6D4B2C",       # Golden brown European hair
            "Top": "#688270",        # Soft European sage cropped cardigan
            "Bottom": "#924252",     # Dusty berry-rose pleated midi dress
            "Shoes": "#5C3A26",      # Warm leather ballet flats
            "Accessory": "#8C6545",  # Slim tan waist belt & hair tie
            "EyeIris": "#4A7599",
            "Lips": "#C9807B",
            "ShoeSole": "#2B2420",
            "MetalTrim": "#D4BC88",  # Delicate warm gold loafer bar & buckle
        },
    },
    {
        "name": "human_senior_coat",
        "body": "senior",
        "hair": "senior_flat_cap",
        "lower": "wool_trousers",
        "shoes": "derby",
        "palette": {
            "Skin": "#DFB59C",
            "Hair": "#B6BAC0",       # Natural European silver-grey hair
            "Top": "#3A4450",        # Charcoal-navy European wool overcoat
            "Bottom": "#575D65",     # Tailored medium-grey wool trousers
            "Shoes": "#3D2B20",      # Classic brown leather derby shoes
            "Accessory": "#7A6D5E",  # Tweed flat cap & folded wool scarf
            "EyeIris": "#5A7082",
            "Lips": "#C98D82",
            "ShoeSole": "#232528",
            "MetalTrim": "#8E949C",
        },
    },
    {
        "name": "human_child_hoodie",
        "body": "child",
        "hair": "child_tousled",
        "lower": "slim_jeans",
        "shoes": "sneaker",
        "palette": {
            "Skin": "#E8C1A8",
            "Hair": "#6E4E30",       # Tousled European light brown
            "Top": "#2C62B0",        # Bright European cobalt pullover hoodie
            "Bottom": "#344C70",     # Classic youth denim jeans
            "Shoes": "#C2322B",      # Bright red sporty kids' sneakers
            "Accessory": "#CED3DA",  # Heather-grey hood strings & ribbed cuffs
            "EyeIris": "#6B4E34",
            "Lips": "#D2968A",
            "ShoeSole": "#EFECE6",
            "MetalTrim": "#C8CFD6",
        },
    },
    {
        "name": "human_worker_hivis",
        "body": "adult_male",
        "hair": "worker_cap",
        "lower": "cargo_work",
        "shoes": "work_boot",
        "palette": {
            "Skin": "#DDB194",
            "Hair": "#3C2B20",
            "Top": "#DEE818",        # EN ISO 20471 neon hi-vis safety yellow vest
            "Top_rough": 0.65,
            "Bottom": "#28303B",     # Heavy-duty dark navy/slate cargo work trousers
            "Shoes": "#5C3C24",      # Sturdy leather steel-toe work boots
            "Accessory": "#2B3544",  # Dark work jacket under-layer, cap & knee pads
            "EyeIris": "#4B6A82",
            "Lips": "#C88C7E",
            "ShoeSole": "#1E2024",
            "MetalTrim": "#E2E8EE",  # Bright retroreflective silver EN ISO 20471 stripes
            "MetalTrim_rough": 0.18,
            "MetalTrim_metal": 0.72,
        },
    },
]


def build_character(spec, col, prefix="", palette_override=None):
    """
    Build one complete articulated European human character in `col`.
    Returns (rig_dict, all_objects_list, profile, mats_dict).
    """
    prof = A.get_body_profile(spec["body"])
    pal = dict(spec["palette"])
    if palette_override:
        pal.update(palette_override)

    # When building multiple characters in a single scene (prefix != ''),
    # create uniquely named materials per character so their showcase colors stay distinct;
    # when exporting standalone GLBs (prefix == ''), use exact canonical tagged material names!
    if prefix:
        mats = {}
        base_mats = {
            "Skin": (pal.get("Skin", "#DFB396"), 0.58, 0.0, 0.0, 0.12, 0.08, 0.14, None),
            "Hair": (pal.get("Hair", "#4B3423"), 0.46, 0.0, 0.06, 0.35, 0.22, 0.0, None),
            "Top": (pal.get("Top", "#3C556E"), pal.get("Top_rough", 0.78), 0.0, 0.0, 0.12, 0.28, 0.0, None),
            "Bottom": (pal.get("Bottom", "#2F3D50"), pal.get("Bottom_rough", 0.80), 0.0, 0.0, 0.12, 0.22, 0.0, None),
            "Shoes": (pal.get("Shoes", "#3B2C24"), pal.get("Shoes_rough", 0.42), 0.0, 0.18, 0.22, 0.0, 0.0, None),
            "Accessory": (pal.get("Accessory", "#B8A996"), pal.get("Accessory_rough", 0.72), 0.0, 0.0, 0.12, 0.25, 0.0, None),
            "EyeWhite": ("#F0ECE6", 0.14, 0.0, 0.65, 0.05, 0.0, 0.0, None),
            "EyeIris": (pal.get("EyeIris", "#466B8A"), 0.08, 0.0, 0.90, 0.03, 0.0, 0.0, pal.get("EyeIris", "#466B8A")),
            "Lips": (pal.get("Lips", "#BE7B6F"), 0.42, 0.0, 0.14, 0.26, 0.0, 0.10, None),
            "ShoeSole": (pal.get("ShoeSole", "#24262A"), 0.68, 0.0, 0.0, 0.12, 0.0, 0.0, None),
            "MetalTrim": (pal.get("MetalTrim", "#C8CFD6"), pal.get("MetalTrim_rough", 0.24),
                          pal.get("MetalTrim_metal", 0.86), 0.20, 0.08, 0.0, 0.0, None),
        }
        for k, (hx, rg, mt, ct, cr, sh, ss, ir) in base_mats.items():
            mats[k] = A.make_pbr_material(
                f"{prefix}{k}", hx, roughness=rg, metallic=mt,
                coat=ct, coat_rough=cr, sheen=sh, subsurface=ss, iris_tex_hex=ir
            )
    else:
        mats = A.create_human_materials(pal)

    rig = A.create_rig_hierarchy(prof, col, prefix=prefix)
    anat = A.build_base_anatomy(prof, mats, col, rig, prefix=prefix, include_bare_feet=False)
    head_meta = anat["head_meta"]

    created = list(rig.values()) + [v for k, v in anat.items() if k != "head_meta"]
    created.extend(CL.build_hair_and_hat(spec["hair"], prof, head_meta, mats, col, rig["Head"], prefix=prefix))
    created.extend(CL.build_upper_garment(spec["name"], prof, rig, mats, col, prefix=prefix))
    created.extend(CL.build_lower_garment(spec["lower"], prof, rig, mats, col, prefix=prefix))
    created.extend(CL.build_shoes(spec["shoes"], prof, rig, mats, col, prefix=prefix))

    return rig, created, prof, mats


def main():
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    # 1. Build, verify, export standalone GLB & save standalone .blend for each of the 7 archetypes
    for spec in ARCHETYPES:
        name = spec["name"]
        if only is not None and name not in only:
            continue
        A.reset_scene()
        col = A.get_or_create_collection(name)
        rig, objs, prof, _ = build_character(spec, col, prefix="")

        # Export clean game-ready GLB (only character hierarchy + exact tagged materials)
        A.export_clean_glb(f"{name}.glb")

        # Quick build-time stats report
        floating, comps, stats = A.run_world_space_bvh_audit(name)
        print(
            f"[BUILD] {name:20s} | H={stats['bbox_max'].z:.3f}m | Z_min={stats['bbox_min'].z:+.4f}m | "
            f"meshes={stats['meshes']:2d} | tris={stats['tris']:6,d} | "
            f"floating={len(floating)} | islands={len(comps)}"
        )

        # Save clean standalone .blend (no studio clutter inside individual assets)
        blend_path = os.path.join(BASE_DIR, f"{name}.blend")
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # 2. Build combined master showcase `humans_european.blend` with all 7 archetypes side-by-side
    if only is None:
        A.reset_scene()
        x_spacing = 0.86
        start_x = -x_spacing * (len(ARCHETYPES) - 1) * 0.5
        for idx, spec in enumerate(ARCHETYPES):
            name = spec["name"]
            col = A.get_or_create_collection(f"{idx + 1:02d}_{name}")
            rig, _, _, _ = build_character(spec, col, prefix=f"{name}_")
            rig["Pelvis"].location.x = start_x + idx * x_spacing

        A.setup_studio(cam_loc=(0.0, 5.4, 1.48), cam_tgt=(0.0, 0.0, 0.92), lens=44.0)
        master_blend = os.path.join(BASE_DIR, "humans_european.blend")
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=master_blend)
        print(f"[SAVED] Master lineup: {master_blend}")


if __name__ == "__main__":
    main()

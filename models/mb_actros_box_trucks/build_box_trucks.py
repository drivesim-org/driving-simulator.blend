# SPDX-License-Identifier: AGPL-3.0-only
"""
Headless Blender generator for 3 German rigid box trucks derived from the sculpted
Mercedes-Benz Actros MP1 tractor (MB_Actros_MP1_1996_1843.blend):

  1. box_truck_7t5 : Class C1 7.5 t 4x2 light distribution box truck (7.40 x 2.40 x 3.35 m)
  2. box_truck_12t : Class CE 12 t 4x2 distribution box truck with rear Rockinger drawbar hitch (8.20 x 2.50 x 3.65 m)
  3. box_truck_26t : Class C  26 t 6x2 3-axle heavy rigid box truck (8.70 x 2.50 x 3.85 m)

Coordinate convention (Blender, metres):
  +Y = forward, -X = left (LHD), +X = right, +Z = up, Z = 0 = ground.
  (Exports cleanly to glTF: -Z = forward, +X = right, +Y = up, Y = 0 = ground.)

Usage:
  blender --background --python build_box_trucks.py
  blender --background --python build_box_trucks.py -- --only 7t5,12t
  python3 build_box_trucks.py --gen-textures
"""

import math
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "export")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
SOURCE_BLEND = os.path.abspath(
    os.path.join(BASE_DIR, "..", "mb_actros_mp1", "MB_Actros_MP1_1996_1843.blend")
)

# Source Actros MP1 reference coordinates (metres)
SRC_Y_BUMPER = 2.990
SRC_Y_FRONT_AXLE = 1.550
SRC_Y_DOOR_REAR = 1.420
SRC_Y_CAB_REAR = 0.690
SRC_R_WHEEL = 0.535
SRC_FRAME_X_OUT = 0.430
SRC_FRAME_X_IN = 0.340
SRC_FRAME_Z_BOT = 0.740
SRC_FRAME_Z_TOP = 1.020


# Exact game-physics specifications matching src/render/truck.cpp, src/render/semitruck.cpp,
# src/game/vehicles.cpp, and LoadingScene.
TRUCK_SPECS = {
    "7t5": {
        "id": "box_truck_7t5",
        "root_name": "BoxTruck_7t5_Root",
        "badge_model": "818",
        "plate_city": "S",
        "plate_code": "MB 750",
        "livery_sub": "LOGISTICS  ·  7.5 t",
        "livery_accent_rgb": (24, 78, 152),
        "livery_stripe_rgb": (205, 42, 42),
        # Default Paint material (clean Polar White, recolorable by ExpVehicleRig)
        "paint_rgba": (0.86, 0.88, 0.90, 1.0),
        "paint_metallic": 0.06,
        "paint_roughness": 0.22,
        # Exact body envelope
        "y_front": 3.35,
        "y_rear": -4.05,
        "half_w": 1.20,
        "roof_z": 3.35,
        # Exact cargo box
        "box_y_front": 1.25,
        "box_y_rear": -4.05,
        "box_floor_z": 1.05,
        "box_roof_z": 3.35,
        "box_wall_t": 0.055,
        # Exact rear door hinges
        "rear_door_hinge_x": 1.19,
        "rear_door_hinge_y": -4.05,
        # Exact axles & wheels
        "y_front_axle": 1.95,
        "rear_axles": [
            {"y": -1.95, "dual": True, "pivot_l": "Wheel_RL_Spin", "pivot_r": "Wheel_RR_Spin"},
        ],
        "track": 1.90,
        "wheel_r": 0.42,
        "tire_width_scale": 0.76,  # 215/75 R17.5 profile
        "front_half_track": 0.95,
        "rear_outer_x": 1.055,
        "rear_inner_x": 0.805,
        # Cab adaptation (scaled ~0.88x for light C1 Atego/Actros-light look)
        "cab_sx": 0.88,
        "cab_sz": 0.86,
        "cab_dz": 0.00,
        "cab_rear_y": 1.41,
        "has_roof_deflector": False,
        "has_rockinger_hitch": False,
        "has_side_pallet_box": False,
        "fuel_tank_len": 1.05,
        "rear_air_susp": False,  # Parabolic leaf springs on 7.5 t
    },
    "12t": {
        "id": "box_truck_12t",
        "root_name": "BoxTruck_12t_Root",
        "badge_model": "1224",
        "plate_city": "S",
        "plate_code": "MB 1224",
        "livery_sub": "LOGISTICS  ·  12 t",
        "livery_accent_rgb": (24, 78, 152),
        "livery_stripe_rgb": (205, 42, 42),
        # Classic German Gentian Fleet Blue matching src/render/truck.cpp (recolorable via Paint)
        "paint_rgba": (0.018, 0.118, 0.385, 1.0),
        "paint_metallic": 0.24,
        "paint_roughness": 0.20,
        # Exact body envelope
        "y_front": 3.75,
        "y_rear": -4.45,
        "half_w": 1.25,
        "roof_z": 3.65,
        # Exact cargo box
        "box_y_front": 1.55,
        "box_y_rear": -4.45,
        "box_floor_z": 1.18,
        "box_roof_z": 3.65,
        "box_wall_t": 0.055,
        # Exact rear door hinges
        "rear_door_hinge_x": 1.24,
        "rear_door_hinge_y": -4.45,
        # Exact axles & wheels
        "y_front_axle": 2.35,
        "rear_axles": [
            {"y": -2.35, "dual": True, "pivot_l": "Wheel_RL_Spin", "pivot_r": "Wheel_RR_Spin"},
        ],
        "track": 2.20,
        "wheel_r": 0.48,
        "tire_width_scale": 0.92,  # 275/70 R22.5 profile
        "front_half_track": 1.10,
        "rear_outer_x": 1.095,
        "rear_inner_x": 0.775,
        # Full-size Actros MP1 M-Cab
        "cab_sx": 1.00,
        "cab_sz": 0.95,
        "cab_dz": 0.00,
        "cab_rear_y": 1.71,
        "has_roof_deflector": True,
        "has_rockinger_hitch": True,
        "hitch_y": -4.50,
        "hitch_z": 0.72,
        "has_side_pallet_box": False,
        "fuel_tank_len": 1.45,
        "rear_air_susp": True,
    },
    "26t": {
        "id": "box_truck_26t",
        "root_name": "BoxTruck_26t_Root",
        "badge_model": "2636",
        "plate_city": "S",
        "plate_code": "MB 2636",
        "livery_sub": "HEAVY LOGISTICS  ·  26 t",
        "livery_accent_rgb": (28, 92, 54),
        "livery_stripe_rgb": (205, 42, 42),
        # Classic German Heavy Logistics Green matching src/render/semitruck.cpp (recolorable via Paint)
        "paint_rgba": (0.024, 0.138, 0.052, 1.0),
        "paint_metallic": 0.24,
        "paint_roughness": 0.20,
        # Exact body envelope
        "y_front": 4.00,
        "y_rear": -4.70,
        "half_w": 1.25,
        "roof_z": 3.85,
        # Exact cargo box
        "box_y_front": 1.70,
        "box_y_rear": -4.70,
        "box_floor_z": 1.25,
        "box_roof_z": 3.85,
        "box_wall_t": 0.055,
        # Exact rear door hinges
        "rear_door_hinge_x": 1.24,
        "rear_door_hinge_y": -4.70,
        # Exact 6x2 3-axle layout
        "y_front_axle": 2.60,
        "rear_axles": [
            {"y": -1.92, "dual": True, "pivot_l": "Wheel_RL1_Spin", "pivot_r": "Wheel_RR1_Spin"},
            {"y": -3.28, "dual": False, "pivot_l": "Wheel_RL2_Spin", "pivot_r": "Wheel_RR2_Spin"},
        ],
        "track": 2.20,
        "wheel_r": 0.48,
        "tire_width_scale": 0.94,
        "front_half_track": 1.10,
        "rear_outer_x": 1.095,
        "rear_inner_x": 0.775,
        "tag_single_x": 1.080,
        # Full-size Actros MP1 high-roof L-Cab
        "cab_sx": 1.00,
        "cab_sz": 0.985,
        "cab_dz": -0.045,
        "cab_rear_y": 1.86,
        "has_roof_deflector": True,
        "has_rockinger_hitch": False,
        "has_side_pallet_box": True,
        "fuel_tank_len": 1.55,
        "rear_air_susp": True,
    },
}


# =============================================================================
# PART 1: PROCEDURAL TEXTURE GENERATION (RUNS UNDER SYSTEM PYTHON3 WITH PILLOW)
# =============================================================================

def _find_font(size, bold=True):
    from PIL import ImageFont

    if bold:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        ]
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_all_textures():
    """Generate crisp fleet livery, phenolic plywood deck, ECE R70, and German EU plates."""
    import numpy as np
    from PIL import Image, ImageDraw

    os.makedirs(TEX_DIR, exist_ok=True)

    # 1. Phenolic birch anti-slip plywood cargo deck (Siebdruckplatte)
    w, h = 1024, 1024
    rng = np.random.default_rng(42)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 64.0
    base[:, :, 1] = 44.0
    base[:, :, 2] = 32.0
    # Subtle longitudinal wood grain + plank tonal bands
    for p in range(6):
        x0 = int(p * w / 6)
        x1 = int((p + 1) * w / 6)
        tint = rng.uniform(-6.0, 6.0)
        base[:, x0:x1, 0] += tint
        base[:, x0:x1, 1] += tint * 0.7
        base[:, x0:x1, 2] += tint * 0.5
    yy, xx = np.mgrid[0:h, 0:w]
    grain = np.sin(xx * 0.14 + np.sin(yy * 0.018) * 3.0) * 4.5
    # Anti-slip wire-mesh diamond grid typical of German truck phenolic decks
    mesh = (((xx + yy) % 16) < 2) | (((xx - yy) % 16) < 2)
    for c in range(3):
        base[:, :, c] += grain
        base[mesh, c] -= 8.0
    # Dark panel joints every 256 px (transverse) and 170 px (longitudinal)
    for yj in (256, 512, 768):
        base[yj - 2:yj + 2, :, :] *= 0.42
    for xj in range(170, w, 170):
        base[:, xj - 1:xj + 2, :] *= 0.52
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB")
    img.save(os.path.join(TEX_DIR, "cargo_floor_plywood.png"))

    # Plywood normal/bump heightmap
    bump = np.full((h, w), 148, dtype=np.float32)
    bump[mesh] = 95.0
    for yj in (256, 512, 768):
        bump[yj - 2:yj + 2, :] = 35.0
    Image.fromarray(np.clip(bump, 0, 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "cargo_floor_plywood_bump.png")
    )

    # 2. German ECE R70 heavy-vehicle rear reflective warning plate
    ew, eh = 512, 128
    eimg = Image.new("RGB", (ew, eh), (235, 195, 16))
    ed = ImageDraw.Draw(eimg)
    # Fluorescent red-orange outer frame (standard 40 mm border on 565x130 mm plate)
    border = 24
    ed.rectangle([0, 0, ew - 1, eh - 1], fill=(218, 34, 24))
    ed.rectangle([border, border, ew - 1 - border, eh - 1 - border], fill=(246, 206, 20))
    # Subtle micro-prismatic retro-reflective diamond hatching
    for ix in range(border + 6, ew - border, 14):
        ed.line([(ix, border), (ix + 12, eh - border)], fill=(235, 192, 14), width=1)
        ed.line([(ix + 12, border), (ix, eh - border)], fill=(235, 192, 14), width=1)
    ed.rectangle([0, 0, ew - 1, eh - 1], outline=(28, 28, 30), width=4)
    eimg.save(os.path.join(TEX_DIR, "ece_r70_marker.png"))

    # 3. Fleet side livery & rear/front header + EU license plates for each truck
    for key, spec in TRUCK_SPECS.items():
        accent = spec["livery_accent_rgb"]
        stripe = spec["livery_stripe_rgb"]

        # Side wall livery (2048 x 768) — clean insulated white-silver panel with subtle seams
        sw, sh = 2048, 768
        simg = Image.new("RGB", (sw, sh), (236, 239, 242))
        sd = ImageDraw.Draw(simg)

        # Subtle vertical insulated sandwich-panel joints
        for vx in range(256, sw, 256):
            sd.line([(vx, 0), (vx, sh)], fill=(214, 219, 224), width=3)
            sd.line([(vx + 2, 0), (vx + 2, sh)], fill=(246, 248, 250), width=1)

        # Lower accent fleet stripe (clean horizontal German logistics band)
        sd.rectangle([0, int(sh * 0.78), sw, int(sh * 0.875)], fill=accent)
        sd.rectangle([0, int(sh * 0.875), sw, int(sh * 0.895)], fill=stripe)

        # Subtle top hairline pinstripe
        sd.rectangle([0, int(sh * 0.065), sw, int(sh * 0.082)], fill=accent)

        # Centered DriveSim.org typography (matching mb_actros_mp1 brand language)
        f_main = _find_font(148, bold=True)
        f_sub = _find_font(54, bold=True)
        left_txt = "DriveSim"
        right_txt = ".org"
        lb = sd.textbbox((0, 0), left_txt, font=f_main)
        rb = sd.textbbox((0, 0), right_txt, font=f_main)
        tot_w = (lb[2] - lb[0]) + (rb[2] - rb[0])
        tx = (sw - tot_w) // 2
        ty = int(sh * 0.30)
        sd.text((tx, ty), left_txt, font=f_main, fill=accent)
        sd.text((tx + (lb[2] - lb[0]), ty), right_txt, font=f_main, fill=stripe)

        # Crisp underline rule + sub-caption
        uy = ty + (lb[3] - lb[1]) + 28
        sd.rectangle([tx, uy, tx + int(tot_w * 0.72), uy + 8], fill=accent)
        sd.rectangle([tx + int(tot_w * 0.72), uy, tx + tot_w, uy + 8], fill=stripe)

        sub_txt = spec["livery_sub"]
        sb = sd.textbbox((0, 0), sub_txt, font=f_sub)
        sx = (sw - (sb[2] - sb[0])) // 2
        sd.text((sx, uy + 28), sub_txt, font=f_sub, fill=(68, 76, 86))

        simg.save(os.path.join(TEX_DIR, f"box_livery_{key}.png"))

        # Front box header panel livery (1024 x 256)
        fw, fh = 1024, 256
        fimg = Image.new("RGB", (fw, fh), (236, 239, 242))
        fd = ImageDraw.Draw(fimg)
        fd.rectangle([0, fh - 26, fw, fh - 10], fill=accent)
        fd.rectangle([0, fh - 10, fw, fh], fill=stripe)
        f_hdr = _find_font(104, bold=True)
        lb2 = fd.textbbox((0, 0), left_txt, font=f_hdr)
        rb2 = fd.textbbox((0, 0), right_txt, font=f_hdr)
        tw2 = (lb2[2] - lb2[0]) + (rb2[2] - rb2[0])
        hx = (fw - tw2) // 2
        hy = 52
        fd.text((hx, hy), left_txt, font=f_hdr, fill=accent)
        fd.text((hx + (lb2[2] - lb2[0]), hy), right_txt, font=f_hdr, fill=stripe)
        fimg.save(os.path.join(TEX_DIR, f"box_front_header_{key}.png"))

        # German EU license plate (1024 x 220)
        pw, ph = 1024, 220
        pimg = Image.new("RGB", (pw, ph), (244, 246, 248))
        pd = ImageDraw.Draw(pimg)
        # Black outer border
        pd.rectangle([0, 0, pw - 1, ph - 1], outline=(16, 18, 20), width=10)
        # Blue EU band on left
        pd.rectangle([10, 10, 118, ph - 11], fill=(16, 56, 152))
        # Circle of 12 gold EU stars
        cx, cy, rad = 64, 72, 30
        for si in range(12):
            ang = si * math.tau / 12.0
            sx_p = cx + rad * math.cos(ang)
            sy_p = cy + rad * math.sin(ang)
            pd.ellipse([sx_p - 4, sy_p - 4, sx_p + 4, sy_p + 4], fill=(248, 212, 32))
        f_eu = _find_font(66, bold=True)
        pd.text((38, 126), "D", font=f_eu, fill=(246, 248, 250))

        # City code, TÜV/Land seals, registration code
        f_pl = _find_font(132, bold=True)
        city = spec["plate_city"]
        code = spec["plate_code"]
        pd.text((152, 34), city, font=f_pl, fill=(14, 16, 18))
        # TÜV (top) & Baden-Württemberg state seal (bottom)
        pd.ellipse([268, 44, 318, 94], fill=(230, 178, 30), outline=(45, 45, 45), width=3)
        pd.ellipse([268, 116, 318, 166], fill=(215, 195, 40), outline=(45, 45, 45), width=3)
        pd.rectangle([282, 126, 304, 154], fill=(25, 25, 25))
        pd.text((346, 34), code, font=f_pl, fill=(14, 16, 18))
        pimg.save(os.path.join(TEX_DIR, f"license_plate_{key}.png"))

    print(f"[TEXTURES] Generated fleet, plywood, ECE R70 & plate textures in {TEX_DIR}")


# =============================================================================
# PART 2: HEADLESS BLENDER BUILDER
# =============================================================================

def _ensure_textures():
    expected = [
        "cargo_floor_plywood.png",
        "cargo_floor_plywood_bump.png",
        "ece_r70_marker.png",
        "box_livery_7t5.png",
        "box_livery_12t.png",
        "box_livery_26t.png",
        "license_plate_7t5.png",
        "license_plate_12t.png",
        "license_plate_26t.png",
    ]
    if all(os.path.isfile(os.path.join(TEX_DIR, fn)) for fn in expected):
        return
    try:
        generate_all_textures()
    except ImportError:
        subprocess.run(
            ["python3", os.path.abspath(__file__), "--gen-textures"],
            check=True,
        )


def _run_blender_build(only_keys=None):
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    _ensure_textures()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    os.makedirs(RENDER_DIR, exist_ok=True)

    # -------------------------------------------------------------------------
    # Utility helpers
    # -------------------------------------------------------------------------
    def get_col(name, parent_col=None):
        col = bpy.data.collections.get(name)
        if col is None:
            col = bpy.data.collections.new(name)
            (parent_col or bpy.context.scene.collection).children.link(col)
        return col

    def link_only(obj, col):
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)

    def make_empty(name, location, col, parent=None, size=0.12, rotation=(0.0, 0.0, 0.0)):
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = size
        col.objects.link(emp)
        if parent is not None:
            emp.parent = parent
            p_inv = parent.matrix_world.inverted()
            emp.location = p_inv @ Vector(location)
        else:
            emp.location = Vector(location)
        emp.rotation_euler = Euler(rotation, "XYZ")
        emp.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()
        return emp

    def load_image(fname, colorspace="sRGB"):
        path = os.path.join(TEX_DIR, fname)
        img = bpy.data.images.load(path, check_existing=True)
        try:
            img.colorspace_settings.name = colorspace
        except Exception:
            pass
        return img

    def make_pbr_mat(
        name,
        color=(0.8, 0.8, 0.8, 1.0),
        metallic=0.0,
        roughness=0.5,
        coat=0.0,
        coat_rough=0.1,
        alpha=1.0,
        emission=None,
        emission_strength=0.0,
        tex_color=None,
        tex_bump=None,
        bump_strength=0.15,
        uv_scale=(1.0, 1.0),
    ):
        mat = bpy.data.materials.get(name)
        if mat is not None:
            bpy.data.materials.remove(mat, do_unlink=True)
        mat = bpy.data.materials.new(name)
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emission is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength

        if tex_color or tex_bump:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            if tex_color:
                ti = nt.nodes.new("ShaderNodeTexImage")
                ti.image = load_image(tex_color, "sRGB")
                ti.extension = "CLIP" if "livery" in tex_color or "plate" in tex_color or "ece_" in tex_color or "header" in tex_color else "REPEAT"
                nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
                nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
            if tex_bump:
                tb = nt.nodes.new("ShaderNodeTexImage")
                tb.image = load_image(tex_bump, "Non-Color")
                bmp = nt.nodes.new("ShaderNodeBump")
                bmp.inputs["Strength"].default_value = bump_strength
                bmp.inputs["Distance"].default_value = 0.008
                nt.links.new(mp.outputs["Vector"], tb.inputs["Vector"])
                nt.links.new(tb.outputs["Color"], bmp.inputs["Height"])
                nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

        return mat

    def create_mesh_obj(name, bm, mat, col, parent=None, smooth=False, local_to_parent=True):
        """Create a mesh object from world-space bmesh vertices, cleanly parented with scale=(1,1,1)."""
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if parent is not None and local_to_parent:
            p_inv = parent.matrix_world.inverted()
            bmesh.ops.transform(bm, matrix=p_inv, verts=bm.verts)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        if smooth and len(me.polygons) > 0:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        obj = bpy.data.objects.new(name, me)
        col.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        if mat is not None:
            obj.data.materials.append(mat)
        return obj

    def add_box(name, x0, x1, y0, y1, z0, z1, mat, col, parent=None, bevel=0.0, smooth=False, uv_box=False):
        bm = bmesh.new()
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=min(bevel, 0.35 * min(sx, sy, sz)),
                segments=2,
                affect="EDGES",
                clamp_overlap=True,
            )
        if uv_box:
            uv_layer = bm.loops.layers.uv.verify()
            for f in bm.faces:
                n = f.normal
                for loop in f.loops:
                    co = loop.vert.co
                    if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
                        u = (co.x - x0) / max(1e-5, sx)
                        v = (co.y - y0) / max(1e-5, sy)
                    elif abs(n.x) >= abs(n.y):
                        u = (co.y - y0) / max(1e-5, sy)
                        v = (co.z - z0) / max(1e-5, sz)
                    else:
                        u = (co.x - x0) / max(1e-5, sx)
                        v = (co.z - z0) / max(1e-5, sz)
                    loop[uv_layer].uv = (u, v)
        return create_mesh_obj(name, bm, mat, col, parent=parent, smooth=smooth)

    def add_textured_quad(name, corners, mat, col, parent=None, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
        """Create a single oriented UV-mapped quad from 4 world-space 3D corners."""
        bm = bmesh.new()
        verts = [bm.verts.new(Vector(p)) for p in corners]
        f = bm.faces.new(verts)
        uv_layer = bm.loops.layers.uv.verify()
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        if parent is not None:
            p_inv = parent.matrix_world.inverted()
            bmesh.ops.transform(bm, matrix=p_inv, verts=bm.verts)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.update()
        obj = bpy.data.objects.new(name, me)
        col.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        obj.data.materials.append(mat)
        return obj

    def add_cylinder(name, center, radius, depth, axis, mat, col, parent=None, segs=20, smooth=True):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=radius,
            radius2=radius,
            depth=depth,
        )
        if axis == "X":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
        elif axis == "Y":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
        return create_mesh_obj(name, bm, mat, col, parent=parent, smooth=smooth)

    def add_tube(name, p0, p1, r0, r1, mat, col, parent=None, segs=16, smooth=True):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-5:
            return None
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r0,
            radius2=r1,
            depth=length,
        )
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=0.5 * (v0 + v1), verts=bm.verts)
        return create_mesh_obj(name, bm, mat, col, parent=parent, smooth=smooth)

    def add_c_rail(name, x_in, x_out, y0, y1, z0, z1, mat, col, parent=None, flange=0.018):
        """Build a real C-channel steel frame rail (web on outer face, top & bottom inward flanges)."""
        # Left rail has x_out < x_in (negative X); right rail has x_out > x_in (positive X)
        x_lo, x_hi = min(x_in, x_out), max(x_in, x_out)
        web_lo = x_lo if x_out < x_in else x_hi - flange
        web_hi = x_lo + flange if x_out < x_in else x_hi
        bm = bmesh.new()
        parts = [
            (web_lo, web_hi, y0, y1, z0, z1),               # outer vertical web
            (x_lo, x_hi, y0, y1, z1 - flange, z1),          # top flange
            (x_lo, x_hi, y0, y1, z0, z0 + flange),          # bottom flange
        ]
        for ax0, ax1, ay0, ay1, az0, az1 in parts:
            res = bmesh.ops.create_cube(bm, size=1.0)
            vs = res["verts"]
            bmesh.ops.scale(bm, vec=(ax1 - ax0, ay1 - ay0, az1 - az0), verts=vs)
            bmesh.ops.translate(bm, vec=(0.5 * (ax0 + ax1), 0.5 * (ay0 + ay1), 0.5 * (az0 + az1)), verts=vs)
        return create_mesh_obj(name, bm, mat, col, parent=parent, smooth=False)

    def add_arch_shell(name, x0, x1, y_center, z_center, r_in, r_out, a_start_deg, a_end_deg, mat, col, parent=None, segs=24):
        """Extruded circular wheel arch mudguard spanning X in [x0, x1] around (y_center, z_center)."""
        bm = bmesh.new()
        rings_in_l, rings_out_l = [], []
        rings_in_r, rings_out_r = [], []
        for i in range(segs + 1):
            t = i / segs
            ang = math.radians(a_start_deg + t * (a_end_deg - a_start_deg))
            cy = y_center + math.cos(ang) * r_in
            cz = z_center + math.sin(ang) * r_in
            oy = y_center + math.cos(ang) * r_out
            oz = z_center + math.sin(ang) * r_out
            rings_in_l.append(bm.verts.new((x0, cy, cz)))
            rings_out_l.append(bm.verts.new((x0, oy, oz)))
            rings_in_r.append(bm.verts.new((x1, cy, cz)))
            rings_out_r.append(bm.verts.new((x1, oy, oz)))
        for i in range(segs):
            bm.faces.new((rings_out_l[i], rings_out_l[i + 1], rings_out_r[i + 1], rings_out_r[i]))
            bm.faces.new((rings_in_r[i], rings_in_r[i + 1], rings_in_l[i + 1], rings_in_l[i]))
            bm.faces.new((rings_in_l[i], rings_in_l[i + 1], rings_out_l[i + 1], rings_out_l[i]))
            bm.faces.new((rings_out_r[i], rings_out_r[i + 1], rings_in_r[i + 1], rings_in_r[i]))
        bm.faces.new((rings_in_l[0], rings_out_l[0], rings_out_r[0], rings_in_r[0]))
        bm.faces.new((rings_out_l[-1], rings_in_l[-1], rings_in_r[-1], rings_out_r[-1]))
        return create_mesh_obj(name, bm, mat, col, parent=parent, smooth=True)

    def add_badge_text(name, text, size, extrude, location, rot_euler, mat, col, parent):
        """Create a crisp low-poly 3D mesh badge converted from a curve with minimal bevel/resolution."""
        bpy.ops.object.text_add(location=location, rotation=rot_euler)
        tobj = bpy.context.active_object
        tobj.name = name
        tobj.data.body = text
        tobj.data.size = size
        tobj.data.extrude = extrude
        tobj.data.bevel_depth = 0.0005
        tobj.data.bevel_resolution = 0
        tobj.data.resolution_u = 2
        tobj.data.align_x = "CENTER"
        tobj.data.align_y = "CENTER"
        bpy.ops.object.select_all(action="DESELECT")
        tobj.select_set(True)
        bpy.context.view_layer.objects.active = tobj
        bpy.ops.object.convert(target="MESH")
        mobj = bpy.context.active_object
        mobj.name = name
        link_only(mobj, col)
        if mobj.data.materials:
            mobj.data.materials[0] = mat
        else:
            mobj.data.materials.append(mat)
        # Bake into parent local coordinates with scale=(1,1,1)
        bm = bmesh.new()
        bm.from_mesh(mobj.data)
        bm.transform(mobj.matrix_world)
        p_inv = parent.matrix_world.inverted()
        bm.transform(p_inv)
        bm.to_mesh(mobj.data)
        bm.free()
        mobj.parent = parent
        mobj.location = (0.0, 0.0, 0.0)
        mobj.rotation_euler = (0.0, 0.0, 0.0)
        mobj.scale = (1.0, 1.0, 1.0)
        mobj.data.update()
        return mobj

    # -------------------------------------------------------------------------
    # Main per-truck builder
    # -------------------------------------------------------------------------
    def build_one_truck(spec_key):
        S = TRUCK_SPECS[spec_key]
        print(f"\n==================== BUILDING {S['id']} ====================")

        # 1. Open source Mercedes-Benz Actros MP1 tractor .blend
        bpy.ops.wm.open_mainfile(filepath=SOURCE_BLEND)

        # Zero all tractor animation drivers before extracting world geometry
        src_root = bpy.data.objects["MB_Actros_MP1_Root"]
        for prop in ("open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR",
                     "open_hood", "open_trunk", "steer_angle_deg", "wheel_spin_deg", "engine_crank_deg"):
            if prop in src_root:
                src_root[prop] = 0.0
        bpy.context.view_layer.update()

        # Remove all existing drivers so nothing fires unexpectedly during rebuild
        for obj in list(bpy.data.objects):
            if obj.animation_data:
                obj.animation_data_clear()

        # 2. Remove studio objects, tractor-only rear parts, heavy badges, & internal engine gears
        remove_col_names = {"00_Studio_Lighting_Cameras"}
        for cname in remove_col_names:
            c = bpy.data.collections.get(cname)
            if c is not None:
                for o in list(c.objects):
                    bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.collections.remove(c)

        remove_prefixes = (
            # Tractor rear coupling / catwalk / suzie lines / rear chassis
            "FifthWheel_",
            "Catwalk_",
            "AirLineRack_",
            "AirHose_",
            "ElectricCable_24V_",
            "RearAxle_",
            "RearAirSusp_",
            "AirSpring_",
            "RearShock_",
            "Rear_AntiRollBar",
            "RearMudguard_",
            "RearMudflap_",
            "Mudguard_",
            "RearUnderrun_",
            "RearLight_Bracket_",
            "Frame_MainRail_",
            "Crossmember_4_",
            "Crossmember_5_",
            "Crossmember_6_",
            "FuelTank_",
            "Battery",
            "AirBrake_Tank_",
            "AirTank_Mount_",
            "AirDryer_",
            "Exhaust_",
            "Driveshaft_",
            # Tractor rear lights & rear plate
            "Taillight_",
            "LicensePlate_Rear_",
            "PlateFrame_Rear",
            "PlateHolderStrip_Rear",
            "PlateMount_RearTie",
            # Tractor roof driving-school sign & tall CB antenna
            "RoofSign_",
            "Roof_CB_Antenna",
            # Cab decals (we want clean cab Paint + DriveSim.org fleet livery on cargo box)
            "Decal_Door_",
            "Decal_FrontPanel_",
            "Decal_RearCab_",
            # Over-dense tractor 1843 badges (90k tris) — replaced by crisp model-specific badges
            "Badge_Door_",
            "Badge_Grille_",
            # Front wheel arch liners & rear walls (rebuilt circular & exact per truck wheel radius)
            "FrontWheelArch_Liner_",
            "FrontArch_RearWall_",
            "FrontArch_Mudflap_",
            "FrontArch_FrameTie_",
            "Cab_UpperFenderFlare_",
            # Hidden internal moving engine & gearbox internals (keep external block/heads/covers/cases!)
            "Crank_Main",
            "Crank_Pin_",
            "Crank_Web_",
            "Crank_TimingGear",
            "Engine_CamTimingGear",
            "Engine_Flywheel_RingGear",
            "Engine_Crankshaft_Pivot",
            "Gbx_CntGear_",
            "Gbx_MainGear_",
            "Gbx_Planet_",
            "Gbx_Shift",
            "Gbx_Synchro",
            "Gbx_MainShaft",
            "Gbx_CounterShaft",
            "Clutch_",
        )
        # Remove hidden internal cylinder subparts (keep IndivHead, ValveCover, ValvePlaque, HeadGasket)
        remove_cyl_tokens = (
            "_Piston", "_Ring", "_ConRod", "_Valve_", "_ValveHead", "_ValveSpring",
            "_Rocker", "_Liner", "_PLD_", "_WristPin",
        )
        # For the compact 7.5t day cab, remove the sleeper bunk & side locker doors cleanly
        # (we close the side locker opening flush in the side panel for all 3 or keep locker panel fixed)
        if spec_key == "7t5":
            remove_prefixes += ("SleeperBunk_",)

        for o in list(bpy.data.objects):
            n = o.name
            kill = False
            for pfx in remove_prefixes:
                if n.startswith(pfx):
                    kill = True
                    break
            if not kill and n.startswith("Cyl"):
                for tok in remove_cyl_tokens:
                    if tok in n:
                        kill = True
                        break
            if kill:
                bpy.data.objects.remove(o, do_unlink=True)

        # Also remove unused Door_RL_Pivot / Door_RR_Pivot by reparenting their meshes to Cab_Tilt_Pivot
        cab_tilt = bpy.data.objects["Cab_Tilt_Pivot"]
        for lp_name in ("Door_RL_Pivot", "Door_RR_Pivot"):
            lp = bpy.data.objects.get(lp_name)
            if lp is not None:
                for ch in list(lp.children):
                    mw = ch.matrix_world.copy()
                    ch.parent = cab_tilt
                    ch.matrix_world = mw
                bpy.data.objects.remove(lp, do_unlink=True)

        # Purge orphan mesh datablocks early so newly created chassis/tank/tag meshes get clean names without .001
        for me_db in list(bpy.data.meshes):
            if me_db.users == 0:
                bpy.data.meshes.remove(me_db)

        # 3. Cleanly rename/configure materials from source Actros MP1
        # Rename cab exterior white paint to "Paint" so ExpVehicleRig recolors cab cleanly
        paint_mat = bpy.data.materials.get("paint_polar_white")
        if paint_mat is not None:
            paint_mat.name = "Paint"
            bsdf = paint_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None:
                bsdf.inputs["Base Color"].default_value = S["paint_rgba"]
                bsdf.inputs["Metallic"].default_value = S["paint_metallic"]
                bsdf.inputs["Roughness"].default_value = max(0.25, S["paint_roughness"])
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.42
                if "Coat Roughness" in bsdf.inputs:
                    bsdf.inputs["Coat Roughness"].default_value = 0.18
        else:
            paint_mat = make_pbr_mat(
                "Paint", color=S["paint_rgba"], metallic=S["paint_metallic"],
                roughness=S["paint_roughness"], coat=0.85, coat_rough=0.08
            )

        # Rename paint_white_inner so ExpVehicleRig does not recolor interior cab white trim
        inner_white = bpy.data.materials.get("paint_white_inner")
        if inner_white is not None:
            inner_white.name = "CabInner_White"

        # Update front license plate material texture to truck-specific plate
        plate_mat = bpy.data.materials.get("license_plate")
        if plate_mat is not None and plate_mat.node_tree is not None:
            new_plate_img = load_image(f"license_plate_{spec_key}.png", "sRGB")
            for nd in plate_mat.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image and "bump" not in nd.image.name.lower():
                    nd.image = new_plate_img

        # Create exact game-compatible lamp materials (ExpVehicleRig::bindPivots)
        mat_tail = make_pbr_mat(
            "TailLight", color=(0.55, 0.03, 0.02, 1.0), roughness=0.14, coat=0.9,
            emission=(0.70, 0.04, 0.03, 1.0), emission_strength=0.35
        )
        mat_brake = make_pbr_mat(
            "BrakeLight", color=(0.68, 0.03, 0.02, 1.0), roughness=0.12, coat=0.9,
            emission=(0.90, 0.05, 0.03, 1.0), emission_strength=0.25
        )
        mat_blink_l = make_pbr_mat(
            "Blinker_L", color=(0.82, 0.36, 0.02, 1.0), roughness=0.14, coat=0.9,
            emission=(1.0, 0.48, 0.02, 1.0), emission_strength=0.15
        )
        mat_blink_r = make_pbr_mat(
            "Blinker_R", color=(0.82, 0.36, 0.02, 1.0), roughness=0.14, coat=0.9,
            emission=(1.0, 0.48, 0.02, 1.0), emission_strength=0.15
        )
        mat_reverse = make_pbr_mat(
            "ReverseLight", color=(0.86, 0.88, 0.90, 1.0), roughness=0.12, coat=0.85,
            emission=(1.0, 1.0, 1.0, 1.0), emission_strength=0.10
        )
        mat_marker_amber = make_pbr_mat(
            "MarkerLamp_Amber", color=(0.92, 0.42, 0.02, 1.0), roughness=0.18, coat=0.8,
            emission=(1.0, 0.50, 0.03, 1.0), emission_strength=0.35
        )
        mat_marker_red = make_pbr_mat(
            "MarkerLamp_Red", color=(0.72, 0.03, 0.02, 1.0), roughness=0.18, coat=0.8,
            emission=(0.90, 0.05, 0.03, 1.0), emission_strength=0.45
        )
        mat_marker_white = make_pbr_mat(
            "MarkerLamp_White", color=(0.92, 0.94, 0.96, 1.0), roughness=0.15, coat=0.8,
            emission=(1.0, 0.98, 0.94, 1.0), emission_strength=0.40
        )

        # Assign Blinker_L / Blinker_R to existing Actros front turn lenses & side repeaters
        for obj_name, bmat in (
            ("UpperTurn_AmberLens_L", mat_blink_l),
            ("SideRepeater_Amber_L", mat_blink_l),
            ("UpperTurn_AmberLens_R", mat_blink_r),
            ("SideRepeater_Amber_R", mat_blink_r),
        ):
            o = bpy.data.objects.get(obj_name)
            if o and o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(bmat)

        # Create crisp materials for the rigid box body, interior, chassis, hitch & accessories
        mat_box_white = make_pbr_mat(
            "BoxPanel_White", color=(0.88, 0.90, 0.92, 1.0), metallic=0.04, roughness=0.28, coat=0.45
        )
        mat_box_livery = make_pbr_mat(
            f"BoxLivery_{spec_key}", color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.30, coat=0.35,
            tex_color=f"box_livery_{spec_key}.png"
        )
        mat_box_header = make_pbr_mat(
            f"BoxHeader_{spec_key}", color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.30, coat=0.35,
            tex_color=f"box_front_header_{spec_key}.png"
        )
        mat_box_inner = make_pbr_mat(
            "BoxInterior_Liner", color=(0.76, 0.77, 0.75, 1.0), metallic=0.0, roughness=0.68
        )
        mat_plywood = make_pbr_mat(
            "CargoDeck_Plywood", color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.72,
            tex_color="cargo_floor_plywood.png", tex_bump="cargo_floor_plywood_bump.png",
            bump_strength=0.22, uv_scale=(2.2, 4.4)
        )
        mat_wood_slat = make_pbr_mat(
            "CargoInterior_WoodSlat", color=(0.54, 0.34, 0.16, 1.0), metallic=0.0, roughness=0.62
        )
        mat_skylight = make_pbr_mat(
            "CargoRoof_Skylight", color=(0.94, 0.96, 0.98, 1.0), metallic=0.0, roughness=0.38,
            alpha=0.84, emission=(0.95, 0.97, 1.0, 1.0), emission_strength=0.28
        )
        mat_alu_trim = make_pbr_mat(
            "Aluminum_Extrusion", color=(0.72, 0.75, 0.78, 1.0), metallic=0.85, roughness=0.28
        )
        mat_stainless = make_pbr_mat(
            "Stainless_Portal", color=(0.78, 0.80, 0.83, 1.0), metallic=0.92, roughness=0.20
        )
        mat_galv_steel = make_pbr_mat(
            "Galvanized_Steel", color=(0.48, 0.51, 0.54, 1.0), metallic=0.78, roughness=0.38
        )
        mat_ece_r70 = make_pbr_mat(
            "ECE_R70_Marker", color=(1.0, 1.0, 1.0, 1.0), metallic=0.05, roughness=0.24, coat=0.6,
            tex_color="ece_r70_marker.png"
        )
        mat_chassis = bpy.data.materials.get("chassis_black") or make_pbr_mat(
            "chassis_black", color=(0.06, 0.065, 0.075, 1.0), metallic=0.35, roughness=0.52
        )
        mat_rubber = bpy.data.materials.get("rubber_black") or make_pbr_mat(
            "rubber_black", color=(0.035, 0.038, 0.042, 1.0), metallic=0.0, roughness=0.82
        )
        mat_trim_black = bpy.data.materials.get("trim_black_matte") or make_pbr_mat(
            "trim_black_matte", color=(0.05, 0.055, 0.06, 1.0), metallic=0.05, roughness=0.65
        )
        mat_chrome = bpy.data.materials.get("chrome") or make_pbr_mat(
            "chrome", color=(0.90, 0.92, 0.94, 1.0), metallic=0.98, roughness=0.08
        )
        mat_alu_tank = bpy.data.materials.get("aluminum_tank") or make_pbr_mat(
            "aluminum_tank", color=(0.68, 0.71, 0.75, 1.0), metallic=0.88, roughness=0.26
        )
        mat_air_blue = bpy.data.materials.get("air_tank_blue") or make_pbr_mat(
            "air_tank_blue", color=(0.04, 0.14, 0.42, 1.0), metallic=0.25, roughness=0.35
        )
        mat_cap_blue = bpy.data.materials.get("cap_blue") or make_pbr_mat(
            "cap_blue", color=(0.03, 0.25, 0.85, 1.0), metallic=0.0, roughness=0.32
        )
        mat_shock_yellow = bpy.data.materials.get("shock_yellow") or make_pbr_mat(
            "shock_yellow", color=(0.86, 0.62, 0.02, 1.0), metallic=0.1, roughness=0.34
        )
        mat_cast_iron = bpy.data.materials.get("cast_iron_block") or make_pbr_mat(
            "cast_iron_block", color=(0.11, 0.115, 0.125, 1.0), metallic=0.65, roughness=0.55
        )
        mat_exhaust = bpy.data.materials.get("exhaust_steel") or make_pbr_mat(
            "exhaust_steel", color=(0.45, 0.43, 0.40, 1.0), metallic=0.82, roughness=0.40
        )
        mat_hitch_red = make_pbr_mat(
            "Hitch_SafetyRed", color=(0.75, 0.06, 0.05, 1.0), metallic=0.1, roughness=0.32
        )
        mat_hitch_yellow = make_pbr_mat(
            "Hitch_AirYellow", color=(0.92, 0.72, 0.04, 1.0), metallic=0.05, roughness=0.35
        )

        # 4. Separate source wheels BEFORE transforming the cab so we can scale wheels purely concentrically
        wheel_col = bpy.data.collections.get("03_Wheels_Brakes_225") or get_col("03_Wheels_Brakes")
        wheel_pivot_names = (
            "Wheel_FL_Steer_Pivot", "Wheel_FL_Spin_Pivot",
            "Wheel_FR_Steer_Pivot", "Wheel_FR_Spin_Pivot",
            "Wheel_RL_Static_Pivot", "Wheel_RL_Spin_Pivot",
            "Wheel_RR_Static_Pivot", "Wheel_RR_Spin_Pivot",
        )
        wheel_obj_set = set()
        for wp_name in wheel_pivot_names:
            wp = bpy.data.objects.get(wp_name)
            if wp is not None:
                wheel_obj_set.add(wp)
                for ch in wp.children_recursive:
                    wheel_obj_set.add(ch)

        # 5. Piecewise-Y exact coordinate map for cab + front chassis + engine + interior
        sx = S["cab_sx"]
        sz = S["cab_sz"]
        dz = S["cab_dz"]
        y_front_axle = S["y_front_axle"]
        y_front = S["y_front"]
        y_cab_rear = S["cab_rear_y"]

        sy_front = (y_front - y_front_axle) / (SRC_Y_BUMPER - SRC_Y_FRONT_AXLE)  # 1.40 / 1.44 = 0.97222
        y_split_new = y_front_axle + (SRC_Y_DOOR_REAR - SRC_Y_FRONT_AXLE) * sy_front
        sy_rear = (y_split_new - y_cab_rear) / (SRC_Y_DOOR_REAR - SRC_Y_CAB_REAR)

        def map_pt(v):
            nx = v.x * sx
            if v.y >= SRC_Y_DOOR_REAR:
                ny = y_front_axle + (v.y - SRC_Y_FRONT_AXLE) * sy_front
            else:
                ny = y_split_new + (v.y - SRC_Y_DOOR_REAR) * sy_rear
            nz = v.z * sz + dz
            return Vector((nx, ny, nz))

        # Rename root & key cab pivots cleanly
        root = src_root
        root.name = S["root_name"]
        root.location = (0.0, 0.0, 0.0)
        root.rotation_euler = (0.0, 0.0, 0.0)
        root.scale = (1.0, 1.0, 1.0)
        if bpy.data.collections.get("MB_Actros_MP1_1996_1843"):
            bpy.data.collections["MB_Actros_MP1_1996_1843"].name = S["id"]

        door_fl = bpy.data.objects["Door_FL_Pivot"]
        door_fr = bpy.data.objects["Door_FR_Pivot"]
        sw_tilt = bpy.data.objects["SteeringWheel_TiltMount"]
        sw_piv = bpy.data.objects["SteeringWheel_Pivot"]
        grille_piv = bpy.data.objects["Front_Grille_Pivot"]

        door_fl.name = "Door_FL"
        door_fr.name = "Door_FR"
        sw_piv.name = "SteeringWheel"

        # Record world geometry for every non-wheel mesh object and mapped positions for pivots
        sw_meshes = set(sw_piv.children_recursive)
        sw_center_src = sw_tilt.matrix_world.translation.copy()
        sw_center_new = map_pt(sw_center_src)
        sw_scale_uni = 0.5 * (sx + sz)

        cab_pivots_list = [cab_tilt, door_fl, door_fr, grille_piv, sw_tilt, sw_piv]
        pivot_target_world = {}
        for piv in cab_pivots_list:
            pivot_target_world[piv] = map_pt(piv.matrix_world.translation.copy())

        # Collect world-space mapped vertices for every non-wheel mesh BEFORE moving pivots
        mesh_records = []
        for obj in list(bpy.data.objects):
            if obj in wheel_obj_set or obj.type != "MESH":
                continue
            mw = obj.matrix_world.copy()
            par = obj.parent
            is_sw = obj in sw_meshes
            pts = []
            for v in obj.data.vertices:
                wco = mw @ v.co
                if is_sw:
                    # Keep SteeringWheel a perfect circle perpendicular to the tilted steering column!
                    pts.append(sw_center_new + (wco - sw_center_src) * sw_scale_uni)
                else:
                    pts.append(map_pt(wco))
            mesh_records.append((obj, par, pts))

        # Place all cab pivots cleanly with scale = (1, 1, 1)
        cab_tilt.parent = root
        cab_tilt.location = pivot_target_world[cab_tilt]
        cab_tilt.rotation_euler = (0.0, 0.0, 0.0)
        cab_tilt.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        for piv in (door_fl, door_fr, grille_piv):
            piv.parent = cab_tilt
            piv.location = cab_tilt.matrix_world.inverted() @ pivot_target_world[piv]
            piv.rotation_euler = (0.0, 0.0, 0.0)
            piv.scale = (1.0, 1.0, 1.0)

        sw_tilt.parent = cab_tilt
        sw_tilt.location = cab_tilt.matrix_world.inverted() @ sw_center_new
        sw_tilt.rotation_euler = Euler((math.radians(-36.0), 0.0, 0.0), "XYZ")
        sw_tilt.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        sw_piv.parent = sw_tilt
        sw_piv.location = (0.0, 0.0, 0.0)
        sw_piv.rotation_euler = (0.0, 0.0, 0.0)
        sw_piv.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        # Re-bake every non-wheel mesh cleanly into its parent's local frame (scale = 1, 1, 1)
        for obj, par, world_pts in mesh_records:
            if par is None or par.name not in bpy.data.objects:
                par = root
            obj.parent = par
            obj.location = (0.0, 0.0, 0.0)
            obj.rotation_euler = (0.0, 0.0, 0.0)
            obj.scale = (1.0, 1.0, 1.0)
            p_inv = par.matrix_world.inverted()
            for v, wp in zip(obj.data.vertices, world_pts):
                v.co = p_inv @ wp
            obj.data.update()
        bpy.context.view_layer.update()

        # 6. Rebuild wheel assemblies from sculpted Actros MP1 wheels with EXACT radius, track & Z_min = 0!
        r_scale = S["wheel_r"] / SRC_R_WHEEL
        w_scale = S["tire_width_scale"]

        def transform_wheel_group(src_pivot, new_pivot, src_center, dst_center, sx_w, sr, shift_x=0.0, duplicate=False, suffix=""):
            """Scale & bake all child meshes of src_pivot cleanly into new_pivot with exact Z_min = 0."""
            created = []
            for ch in list(src_pivot.children):
                if ch.type != "MESH":
                    continue
                if duplicate:
                    me = ch.data.copy()
                    me.name = ch.name + suffix
                    obj = bpy.data.objects.new(ch.name + suffix, me)
                    wheel_col.objects.link(obj)
                else:
                    obj = ch
                mw = ch.matrix_world.copy()
                pts = []
                for v in obj.data.vertices:
                    wco = mw @ v.co
                    rel = wco - src_center
                    # Scale radius uniformly in Y/Z and tire width in X (perpendicular to spin axis X!)
                    nrel = Vector((rel.x * sx_w + shift_x, rel.y * sr, rel.z * sr))
                    pts.append(dst_center + nrel)
                obj.parent = new_pivot
                obj.location = (0.0, 0.0, 0.0)
                obj.rotation_euler = (0.0, 0.0, 0.0)
                obj.scale = (1.0, 1.0, 1.0)
                p_inv = new_pivot.matrix_world.inverted()
                for v, wp in zip(obj.data.vertices, pts):
                    v.co = p_inv @ wp
                obj.data.update()
                created.append(obj)
            return created

        # Grab source pivots before modifying
        src_fl_steer = bpy.data.objects["Wheel_FL_Steer_Pivot"]
        src_fl_spin = bpy.data.objects["Wheel_FL_Spin_Pivot"]
        src_fr_steer = bpy.data.objects["Wheel_FR_Steer_Pivot"]
        src_fr_spin = bpy.data.objects["Wheel_FR_Spin_Pivot"]
        src_rl_stat = bpy.data.objects["Wheel_RL_Static_Pivot"]
        src_rl_spin = bpy.data.objects["Wheel_RL_Spin_Pivot"]
        src_rr_stat = bpy.data.objects["Wheel_RR_Static_Pivot"]
        src_rr_spin = bpy.data.objects["Wheel_RR_Spin_Pivot"]

        src_c_fl = src_fl_steer.matrix_world.translation.copy()
        src_c_fr = src_fr_steer.matrix_world.translation.copy()
        src_c_rl = src_rl_spin.matrix_world.translation.copy()
        src_c_rr = src_rr_spin.matrix_world.translation.copy()

        # Build clean new wheel pivots with exact prompt names
        col_wheels_new = get_col("03_Wheels_Brakes")
        wheel_pivots = {}

        # Front steered wheels (L & R)
        for side_tag, sign, src_st, src_sp, src_c in (
            ("FL", -1, src_fl_steer, src_fl_spin, src_c_fl),
            ("FR", +1, src_fr_steer, src_fr_spin, src_c_fr),
        ):
            dst_c = Vector((sign * S["front_half_track"], S["y_front_axle"], S["wheel_r"]))
            p_steer = make_empty(f"Wheel_{side_tag}_Steer", dst_c, col_wheels_new, parent=root, size=0.14)
            p_spin = make_empty(f"Wheel_{side_tag}_Spin", dst_c, col_wheels_new, parent=p_steer, size=0.12)
            wheel_pivots[f"Wheel_{side_tag}_Steer"] = p_steer
            wheel_pivots[f"Wheel_{side_tag}_Spin"] = p_spin

            # Move non-spinning brake caliper/air-chamber/backing shield under Wheel_XX_Steer
            cal_objs = transform_wheel_group(src_st, p_steer, src_c, dst_c, w_scale, r_scale)
            # Move spinning tire/rim/lugs/hub/rotor under Wheel_XX_Spin
            spin_objs = transform_wheel_group(src_sp, p_spin, src_c, dst_c, w_scale, r_scale)
            for o in cal_objs + spin_objs:
                link_only(o, col_wheels_new)

        # Rear axle(s): 1 dual-tire axle on 7.5t & 12t; dual drive + single tag axle on 26t
        for ax_idx, ax in enumerate(S["rear_axles"]):
            ay = ax["y"]
            is_dual = ax["dual"]
            piv_l_name = ax["pivot_l"]
            piv_r_name = ax["pivot_r"]

            if is_dual:
                # Dual rear tires from Actros HL6 rear assemblies
                for side_tag, sign, piv_name, src_st, src_sp, src_c in (
                    ("L", -1, piv_l_name, src_rl_stat, src_rl_spin, src_c_rl),
                    ("R", +1, piv_r_name, src_rr_stat, src_rr_spin, src_c_rr),
                ):
                    dst_piv = Vector((sign * (S["track"] * 0.5), ay, S["wheel_r"]))
                    # Align outer dual tire to rear_outer_x
                    shift_x = sign * (S["rear_outer_x"] - S["track"] * 0.5)
                    p_spin = make_empty(piv_name, dst_piv, col_wheels_new, parent=root, size=0.14)
                    wheel_pivots[piv_name] = p_spin

                    # Static rear caliper/chamber attached to root (chassis)
                    cal_objs = transform_wheel_group(src_st, root, src_c, dst_piv, w_scale, r_scale, shift_x=shift_x)
                    spin_objs = transform_wheel_group(src_sp, p_spin, src_c, dst_piv, w_scale, r_scale, shift_x=shift_x)
                    for o in cal_objs + spin_objs:
                        link_only(o, col_wheels_new)
            else:
                # Single wide-base tag axle (26t 6x2 rear 3rd axle) — duplicate scaled front single wheel
                tag_x = S["tag_single_x"]
                for side_tag, sign, piv_name, ref_st, ref_sp in (
                    ("L", -1, piv_l_name, wheel_pivots["Wheel_FL_Steer"], wheel_pivots["Wheel_FL_Spin"]),
                    ("R", +1, piv_r_name, wheel_pivots["Wheel_FR_Steer"], wheel_pivots["Wheel_FR_Spin"]),
                ):
                    dst_piv = Vector((sign * (S["track"] * 0.5), ay, S["wheel_r"]))
                    shift_x = sign * (tag_x - S["track"] * 0.5)
                    p_spin = make_empty(piv_name, dst_piv, col_wheels_new, parent=root, size=0.14)
                    wheel_pivots[piv_name] = p_spin

                    ref_c = ref_sp.matrix_world.translation.copy()
                    # Duplicate spinning single wheel slightly wider (1.06x) for authentic super-single tag tire
                    cal_objs = transform_wheel_group(
                        ref_st, root, ref_c, dst_piv, 1.0, 1.0, shift_x=shift_x, duplicate=True, suffix="_Tag"
                    )
                    spin_objs = transform_wheel_group(
                        ref_sp, p_spin, ref_c, dst_piv, 1.06, 1.0, shift_x=shift_x, duplicate=True, suffix="_Tag"
                    )
                    for o in cal_objs + spin_objs:
                        link_only(o, col_wheels_new)

        # Remove old source wheel pivots & empty old collection
        for wp_name in wheel_pivot_names:
            wp = bpy.data.objects.get(wp_name)
            if wp is not None:
                bpy.data.objects.remove(wp, do_unlink=True)
        old_wcol = bpy.data.collections.get("03_Wheels_Brakes_225")
        if old_wcol is not None and len(old_wcol.objects) == 0:
            bpy.data.collections.remove(old_wcol)

        bpy.context.view_layer.update()

        # Ground-snap every wheel spin group so EVERY tire touches Z = 0.0000 cleanly!
        for wname, wpiv in wheel_pivots.items():
            if not wname.endswith("_Spin"):
                continue
            tire_z_min = 999.0
            for ch in wpiv.children:
                if ch.type == "MESH" and "Tire_" in ch.name:
                    for v in ch.data.vertices:
                        wz = (ch.matrix_world @ v.co).z
                        if wz < tire_z_min:
                            tire_z_min = wz
            if tire_z_min < 900.0 and abs(tire_z_min) > 1e-5:
                for ch in wpiv.children:
                    if ch.type == "MESH":
                        for v in ch.data.vertices:
                            v.co.z -= tire_z_min
                        ch.data.update()
        bpy.context.view_layer.update()

        # 7. Crisp low-poly model badges on front grille and doors (ACTROS + 818 / 1224 / 2636)
        col_cab = bpy.data.collections.get("01_Body_Cab_ActrosMP1") or get_col("01_Body_Cab")
        grille_y = y_front_axle + (2.940 - SRC_Y_FRONT_AXLE) * sy_front
        grille_z = 1.748 * sz + dz
        # Facing +Y (rot_z = pi): viewer's left is +X (ACTROS), viewer's right is -X (model number)
        add_badge_text(
            "Badge_Grille_ACTROS", "ACTROS", 0.044 * sx, 0.005,
            (0.55 * sx, grille_y, grille_z), (math.pi * 0.5, 0.0, math.pi),
            mat_chrome, col_cab, grille_piv
        )
        add_badge_text(
            f"Badge_Grille_{S['badge_model']}", S["badge_model"], 0.044 * sx, 0.005,
            (-0.57 * sx, grille_y, grille_z), (math.pi * 0.5, 0.0, math.pi),
            mat_chrome, col_cab, grille_piv
        )
        # Door model badges
        door_x = 1.246 * sx
        door_y = y_front_axle + (2.340 - SRC_Y_FRONT_AXLE) * sy_front
        door_z = 1.725 * sz + dz
        add_badge_text(
            f"Badge_Door_FL_{S['badge_model']}", S["badge_model"], 0.036 * sx, 0.004,
            (-door_x, door_y, door_z), (math.pi * 0.5, 0.0, -math.pi * 0.5),
            mat_chrome, col_cab, door_fl
        )
        add_badge_text(
            f"Badge_Door_FR_{S['badge_model']}", S["badge_model"], 0.036 * sx, 0.004,
            (door_x, door_y, door_z), (math.pi * 0.5, 0.0, math.pi * 0.5),
            mat_chrome, col_cab, door_fr
        )

        # 8. Extended C-channel steel ladder frame, crossmembers & front axle joiners
        col_chassis = bpy.data.collections.get("02_Chassis_Frame_Suspension") or get_col("02_Chassis_Frame")
        fx_out = SRC_FRAME_X_OUT * sx
        fx_in = SRC_FRAME_X_IN * sx
        fz_bot = SRC_FRAME_Z_BOT * sz + dz
        fz_top = SRC_FRAME_Z_TOP * sz + dz
        y_frame_front = y_front_axle + (2.860 - SRC_Y_FRONT_AXLE) * sy_front
        y_frame_rear = S["box_y_rear"] + 0.08

        add_c_rail("Frame_MainRail_L", -fx_in, -fx_out, y_frame_rear, y_frame_front, fz_bot, fz_top, mat_chassis, col_chassis, root)
        add_c_rail("Frame_MainRail_R", fx_in, fx_out, y_frame_rear, y_frame_front, fz_bot, fz_top, mat_chassis, col_chassis, root)

        # Steel crossmembers along the extended rigid frame
        cm_ys = []
        y_cur = y_cab_rear - 0.35
        while y_cur > y_frame_rear + 0.45:
            cm_ys.append(y_cur)
            y_cur -= 1.05
        cm_ys.append(y_frame_rear + 0.06)
        for ci, cy in enumerate(cm_ys):
            add_box(
                f"Frame_Crossmember_Ext_{ci + 1}",
                -fx_out + 0.01, fx_out - 0.01, cy - 0.07, cy + 0.07, fz_bot + 0.03, fz_top - 0.03,
                mat_chassis, col_chassis, root, bevel=0.005
            )

        # Front axle spindle bridges ensuring rock-solid connection to front brake hubs (0 gap!)
        for side, sign in (("L", -1), ("R", +1)):
            x_a = sign * (0.72 * sx)
            x_b = sign * (S["front_half_track"] - 0.12)
            add_cylinder(
                f"FrontAxle_SpindleBridge_{side}",
                (0.5 * (x_a + x_b), S["y_front_axle"], S["wheel_r"]),
                0.048, abs(x_b - x_a) + 0.14, "X", mat_cast_iron, col_chassis, root, segs=14
            )

        # Clean circular front wheel-arch liners, upper fender flares, rear walls & mudflaps
        arch_r_in = S["wheel_r"] + 0.075
        arch_r_out = arch_r_in + 0.032
        arch_x_out = 1.235 * sx
        arch_x_in = 0.78 * sx
        for side, sign in (("L", -1), ("R", +1)):
            xa0 = min(sign * arch_x_in, sign * arch_x_out)
            xa1 = max(sign * arch_x_in, sign * arch_x_out)
            add_arch_shell(
                f"FrontWheelArch_Liner_{side}", xa0, xa1,
                S["y_front_axle"], S["wheel_r"], arch_r_in, arch_r_out,
                16.0, 168.0, mat_trim_black, col_cab, root, segs=22
            )
            # Rear vertical closing wall behind front wheel (clears box front cleanly)
            yw_front = S["y_front_axle"] - arch_r_in + 0.02
            yw_rear = max(S["box_y_front"] + 0.08, yw_front - 0.12)
            add_box(
                f"FrontArch_RearWall_{side}",
                xa0, xa1, yw_rear, yw_front, S["wheel_r"] - 0.04, fz_top + 0.16,
                paint_mat, col_cab, root, bevel=0.012
            )
            # Solid tie from front arch rear wall to main frame rail
            xt0 = min(sign * fx_out, sign * (arch_x_in + 0.06))
            xt1 = max(sign * fx_out, sign * (arch_x_in + 0.06))
            add_box(
                f"FrontArch_FrameTie_{side}",
                xt0, xt1, yw_rear + 0.01, yw_front - 0.01, fz_bot + 0.02, fz_top - 0.02,
                mat_chassis, col_cab, root
            )
            # Front mudflap hanging from rear wall down toward road (Z_min = 0.14 m)
            add_box(
                f"FrontArch_Mudflap_{side}",
                xa0 + 0.01, xa1 - 0.01, yw_rear + 0.01, yw_rear + 0.035, 0.14, S["wheel_r"] + 0.02,
                mat_rubber, col_cab, root
            )

        # 9. Rear drive axle(s), suspension (leaf or 4-bellow air), tag axle, & multi-piece driveshaft
        drive_y = S["rear_axles"][0]["y"]
        r_w = S["wheel_r"]

        # Drive axle differential housing, axle tube & spindles connecting both rear dual wheel hubs
        add_cylinder("RearAxle_DiffPumpkin", (0.0, drive_y, r_w), r_w * 0.40, 0.34, "Y", mat_cast_iron, col_chassis, root, segs=20)
        add_cylinder("RearAxle_PinionNose", (0.0, drive_y + 0.22, r_w + 0.05), 0.085, 0.22, "Y", mat_cast_iron, col_chassis, root, segs=16)
        add_cylinder("RearAxle_MainTube", (0.0, drive_y, r_w), 0.072, S["rear_inner_x"] * 2.0 + 0.18, "X", mat_cast_iron, col_chassis, root, segs=18)
        add_cylinder("RearAxle_Spindles", (0.0, drive_y, r_w), 0.052, S["rear_outer_x"] * 2.0, "X", mat_cast_iron, col_chassis, root, segs=16)

        # Multi-piece driveshaft from gearbox output flange back to rear drive axle pinion
        gbx_flange = bpy.data.objects.get("Gbx_OutputFlange")
        if gbx_flange is not None:
            pts_f = [gbx_flange.matrix_world @ v.co for v in gbx_flange.data.vertices]
            p_gbx = Vector((0.0, min(p.y for p in pts_f) + 0.01, 0.5 * (min(p.z for p in pts_f) + max(p.z for p in pts_f))))
        else:
            p_gbx = Vector((0.0, y_cab_rear - 0.10, fz_bot + 0.08))
        p_pinion = Vector((0.0, drive_y + 0.30, r_w + 0.05))
        p_mid = Vector((0.0, 0.5 * (p_gbx.y + p_pinion.y), 0.5 * (p_gbx.z + p_pinion.z) + 0.06))
        col_drive = bpy.data.collections.get("08_Drivetrain_Gearbox_Telligent") or get_col("08_Drivetrain")
        add_tube("Driveshaft_FrontSection", p_gbx, p_mid, 0.046, 0.046, mat_chassis, col_drive, root, segs=16)
        add_tube("Driveshaft_RearSection", p_mid, p_pinion, 0.048, 0.048, mat_chassis, col_drive, root, segs=16)
        # Center carrier bearing + crossmember hanger
        add_cylinder("Driveshaft_CenterBearing", p_mid, 0.082, 0.10, "Y", mat_cast_iron, col_drive, root, segs=16)
        add_box(
            "Driveshaft_CenterCrossmember",
            -fx_out + 0.01, fx_out - 0.01, p_mid.y - 0.05, p_mid.y + 0.05, p_mid.z + 0.03, fz_top - 0.04,
            mat_chassis, col_drive, root
        )

        # Rear suspension for every rear axle
        for ax_i, ax in enumerate(S["rear_axles"]):
            ay = ax["y"]
            tag_s = f"Ax{ax_i + 1}"
            if ax_i > 0:
                # 26t Tag axle solid forged beam & spindles
                add_cylinder(
                    f"TagAxle_Beam_{tag_s}", (0.0, ay, r_w), 0.062,
                    S["tag_single_x"] * 2.0 - 0.04, "X", mat_cast_iron, col_chassis, root, segs=18
                )
            for side, sign in (("L", -1), ("R", +1)):
                rx = sign * (fx_out - 0.03)
                if S["rear_air_susp"]:
                    # Authentic German ECAS air suspension: trailing arm, front hanger, dual air bellows, shock
                    add_box(
                        f"RearSusp_Hanger_{tag_s}_{side}",
                        rx - 0.055, rx + 0.055, ay + 0.42, ay + 0.56, r_w + 0.06, fz_bot + 0.08,
                        mat_chassis, col_chassis, root
                    )
                    add_box(
                        f"RearSusp_TrailingArm_{tag_s}_{side}",
                        rx - 0.045, rx + 0.045, ay - 0.44, ay + 0.50, r_w - 0.07, r_w + 0.08,
                        mat_chassis, col_chassis, root, bevel=0.008
                    )
                    for b_off, b_lbl in ((+0.34, "F"), (-0.34, "R")):
                        add_cylinder(
                            f"RearAirBellow_{tag_s}_{side}_{b_lbl}",
                            (rx, ay + b_off, 0.5 * (r_w + 0.06 + fz_bot + 0.03)),
                            0.125, max(0.14, (fz_bot + 0.04) - (r_w + 0.04)), "Z",
                            mat_rubber, col_chassis, root, segs=18
                        )
                        add_cylinder(
                            f"RearAirTopCap_{tag_s}_{side}_{b_lbl}",
                            (rx, ay + b_off, fz_bot + 0.02), 0.13, 0.05, "Z",
                            mat_chassis, col_chassis, root, segs=16
                        )
                else:
                    # Heavy parabolic leaf spring pack for 7.5t C1 truck
                    for h_off, h_lbl in ((+0.62, "F"), (-0.62, "R")):
                        add_box(
                            f"RearLeaf_Hanger_{tag_s}_{side}_{h_lbl}",
                            rx - 0.05, rx + 0.05, ay + h_off - 0.06, ay + h_off + 0.06, r_w + 0.05, fz_bot + 0.06,
                            mat_chassis, col_chassis, root
                        )
                    add_box(
                        f"RearLeaf_Pack_{tag_s}_{side}",
                        rx - 0.042, rx + 0.042, ay - 0.64, ay + 0.64, r_w + 0.03, r_w + 0.12,
                        mat_chassis, col_chassis, root, bevel=0.006
                    )
                    add_box(
                        f"RearLeaf_UClamp_{tag_s}_{side}",
                        rx - 0.065, rx + 0.065, ay - 0.09, ay + 0.09, r_w - 0.08, r_w + 0.14,
                        mat_cast_iron, col_chassis, root
                    )
                # Yellow heavy-duty shock absorber angled from axle to frame rail
                add_tube(
                    f"RearShock_{tag_s}_{side}",
                    (rx + sign * 0.08, ay - 0.10, r_w - 0.02),
                    (rx + sign * 0.04, ay - 0.14, fz_top - 0.04),
                    0.032, 0.036, mat_shock_yellow, col_chassis, root, segs=12
                )
                add_box(
                    f"RearShock_Bracket_{tag_s}_{side}",
                    min(rx, rx + sign * 0.08) - 0.02, max(rx, rx + sign * 0.08) + 0.02,
                    ay - 0.19, ay - 0.09, fz_bot + 0.08, fz_top - 0.01,
                    mat_chassis, col_chassis, root
                )

        # Rear wheel mudguards / fenders + anti-spray mudflaps
        hw = S["half_w"]
        rear_ax_ys = [a["y"] for a in S["rear_axles"]]
        fg_r_in = r_w + 0.065
        fg_r_out = fg_r_in + 0.025
        fg_x_in = S["rear_inner_x"] - 0.16
        fg_x_out = hw - 0.015
        for ax_i, ax in enumerate(S["rear_axles"]):
            ay = ax["y"]
            for side, sign in (("L", -1), ("R", +1)):
                fx0 = min(sign * fg_x_in, sign * fg_x_out)
                fx1 = max(sign * fg_x_in, sign * fg_x_out)
                add_arch_shell(
                    f"RearMudguard_Ax{ax_i + 1}_{side}", fx0, fx1, ay, r_w, fg_r_in, fg_r_out,
                    12.0, 168.0, mat_trim_black, col_chassis, root, segs=24
                )
                # Steel mounting tubes bolting fender arch solidly to main frame rail
                for dy_t, t_lbl in ((+0.44, "F"), (-0.44, "R")):
                    ty = ay + dy_t
                    tx0 = min(sign * (fx_out - 0.02), sign * (fg_x_out - 0.05))
                    tx1 = max(sign * (fx_out - 0.02), sign * (fg_x_out - 0.05))
                    add_cylinder(
                        f"RearMudguard_Tube_Ax{ax_i + 1}_{side}_{t_lbl}",
                        (0.5 * (tx0 + tx1), ty, fz_bot + 0.06), 0.022, abs(tx1 - tx0), "X",
                        mat_chassis, col_chassis, root, segs=10
                    )
                    # Vertical stay from tube to arch
                    add_box(
                        f"RearMudguard_Stay_Ax{ax_i + 1}_{side}_{t_lbl}",
                        sign * (fg_x_in + 0.06) - 0.02, sign * (fg_x_in + 0.06) + 0.02,
                        ty - 0.025, ty + 0.025, fz_bot + 0.04, r_w + math.sin(math.radians(32)) * fg_r_in + 0.04,
                        mat_chassis, col_chassis, root
                    )
            # Anti-spray rear mudflap behind the rearmost axle
            if ax_i == len(S["rear_axles"]) - 1:
                for side, sign in (("L", -1), ("R", +1)):
                    fx0 = min(sign * fg_x_in, sign * fg_x_out)
                    fx1 = max(sign * fg_x_in, sign * fg_x_out)
                    mf_y = ay - fg_r_out + 0.02
                    add_box(
                        f"RearMudflap_{side}",
                        fx0 + 0.01, fx1 - 0.01, mf_y - 0.022, mf_y + 0.015, 0.12, r_w + 0.14,
                        mat_rubber, col_chassis, root
                    )

        # 10. Wheelbase underbody equipment: fuel tank, AdBlue, exhaust, batteries, air tanks, toolboxes, side guards!
        wb_y_front = S["y_front_axle"] - r_w - 0.34
        wb_y_rear = max(rear_ax_ys) + fg_r_out + 0.14
        wb_mid = 0.5 * (wb_y_front + wb_y_rear)

        # RIGHT SIDE (+X): Exhaust muffler + AdBlue tank + Aluminum Fuel Tank
        ex_y1 = wb_y_front
        ex_y0 = ex_y1 - 0.48
        add_box("Exhaust_MufflerBox", fx_out + 0.03, hw - 0.24, ex_y0, ex_y1, fz_bot - 0.20, fz_top - 0.05, mat_exhaust, col_chassis, root, bevel=0.02)
        add_box("Exhaust_MountBracket", fx_out - 0.04, fx_out + 0.12, ex_y0 + 0.08, ex_y1 - 0.08, fz_bot - 0.04, fz_top - 0.04, mat_chassis, col_chassis, root)
        add_tube("Exhaust_Tailpipe", (fx_out + 0.24, ex_y0 + 0.12, fz_bot - 0.16), (fx_out + 0.18, ex_y0 - 0.18, fz_bot - 0.30), 0.045, 0.045, mat_exhaust, col_chassis, root, segs=12)

        # AdBlue tank with signature blue cap right behind exhaust
        ad_y1 = ex_y0 - 0.06
        ad_y0 = ad_y1 - 0.34
        add_box("AdBlue_Tank", fx_out + 0.04, hw - 0.24, ad_y0, ad_y1, fz_bot - 0.22, fz_top - 0.06, mat_trim_black, col_chassis, root, bevel=0.025)
        add_box("AdBlue_Bracket", fx_out - 0.03, fx_out + 0.14, ad_y0 + 0.06, ad_y1 - 0.06, fz_bot - 0.06, fz_top - 0.06, mat_chassis, col_chassis, root)
        add_cylinder("AdBlue_Cap", (hw - 0.32, 0.5 * (ad_y0 + ad_y1), fz_top - 0.04), 0.038, 0.06, "Z", mat_cap_blue, col_chassis, root, segs=14)

        # Brushed aluminum rectangular diesel fuel tank
        ft_y1 = ad_y0 - 0.08
        ft_y0 = max(wb_y_rear + 0.08, ft_y1 - S["fuel_tank_len"])
        if ft_y1 - ft_y0 > 0.45:
            add_box("FuelTank_Main", fx_out + 0.04, hw - 0.18, ft_y0, ft_y1, fz_bot - 0.26, fz_top - 0.03, mat_alu_tank, col_chassis, root, bevel=0.035)
            add_cylinder("FuelTank_FillerCap", (hw - 0.30, ft_y1 - 0.18, fz_top - 0.01), 0.048, 0.06, "Z", mat_trim_black, col_chassis, root, segs=16)
            for s_frac in (0.22, 0.78):
                sy_b = ft_y0 + s_frac * (ft_y1 - ft_y0)
                add_box(f"FuelTank_Strap_{s_frac:.2f}", fx_out + 0.02, hw - 0.165, sy_b - 0.028, sy_b + 0.028, fz_bot - 0.275, fz_top - 0.015, mat_chassis, col_chassis, root)
                add_box(f"FuelTank_Bracket_{s_frac:.2f}", fx_out - 0.04, fx_out + 0.18, sy_b - 0.045, sy_b + 0.045, fz_bot - 0.12, fz_top - 0.02, mat_chassis, col_chassis, root)

        # LEFT SIDE (-X): 24V Battery Box + Air Dryer + Compressed Air Tanks + Lockable Tool/Strap Box
        bt_y1 = wb_y_front
        bt_y0 = bt_y1 - 0.54
        add_box("BatteryBox_24V", -(hw - 0.22), -(fx_out + 0.04), bt_y0, bt_y1, fz_bot - 0.22, fz_top - 0.08, mat_trim_black, col_chassis, root, bevel=0.018)
        add_box("BatteryBox_Bracket", -(fx_out + 0.18), -(fx_out - 0.04), bt_y0 + 0.08, bt_y1 - 0.08, fz_bot - 0.12, fz_top - 0.06, mat_chassis, col_chassis, root)

        # WABCO white air dryer cartridge + dual stacked air brake reservoirs
        air_y1 = bt_y0 - 0.08
        air_y0 = air_y1 - 0.72
        for ai, (az, amat) in enumerate(((fz_top - 0.12, mat_air_blue), (fz_bot - 0.08, mat_chassis))):
            add_cylinder(f"AirBrake_Tank_{ai + 1}", (-(fx_out + 0.22), 0.5 * (air_y0 + air_y1), az), 0.105, air_y1 - air_y0, "Y", amat, col_chassis, root, segs=18)
            for m_off in (-0.20, +0.20):
                add_box(
                    f"AirBrake_Mount_{ai + 1}_{m_off:+.2f}",
                    -(fx_out + 0.26), -(fx_out - 0.04), 0.5 * (air_y0 + air_y1) + m_off - 0.03,
                    0.5 * (air_y0 + air_y1) + m_off + 0.03, az - 0.04, az + 0.12, mat_chassis, col_chassis, root
                )
        add_cylinder("AirDryer_Cartridge", (-(fx_out + 0.14), bt_y0 - 0.04, fz_top - 0.06), 0.055, 0.18, "Z", mat_box_white, col_chassis, root, segs=16)
        add_box("AirDryer_Mount", -(fx_out + 0.18), -(fx_out - 0.03), bt_y0 - 0.10, bt_y0 + 0.02, fz_bot + 0.02, fz_top - 0.12, mat_galv_steel, col_chassis, root)

        # Underbody lockable storage/tool box on left side (and heavy pallet/tool box on 26t!)
        tb_y1 = air_y0 - 0.10
        tb_y0 = max(wb_y_rear + 0.10, tb_y1 - (1.25 if S["has_side_pallet_box"] else 0.72))
        if tb_y1 - tb_y0 > 0.42:
            add_box("SideToolBox_L", -(hw - 0.16), -(fx_out + 0.05), tb_y0, tb_y1, fz_bot - 0.24, fz_top - 0.02, mat_trim_black, col_chassis, root, bevel=0.015)
            add_box("SideToolBox_Handle_L", -(hw - 0.14), -(hw - 0.17), 0.5 * (tb_y0 + tb_y1) - 0.08, 0.5 * (tb_y0 + tb_y1) + 0.08, fz_bot - 0.06, fz_bot + 0.02, mat_stainless, col_chassis, root)
            for s_frac in (0.20, 0.80):
                sy_t = tb_y0 + s_frac * (tb_y1 - tb_y0)
                add_box(f"SideToolBox_Mount_{s_frac:.2f}", -(fx_out + 0.18), -(fx_out - 0.04), sy_t - 0.04, sy_t + 0.04, fz_bot - 0.08, fz_top - 0.01, mat_chassis, col_chassis, root)

        # Extra rear-overhang lockable strap/tool box on 26t right side (or 12t rear overhang)
        if S["has_side_pallet_box"]:
            ro_y1 = min(rear_ax_ys) - fg_r_out - 0.12
            ro_y0 = S["box_y_rear"] + 0.26
            if ro_y1 - ro_y0 > 0.35:
                for side, sign in (("L", -1), ("R", +1)):
                    bx0 = min(sign * (fx_out + 0.05), sign * (hw - 0.16))
                    bx1 = max(sign * (fx_out + 0.05), sign * (hw - 0.16))
                    add_box(f"RearOverhang_ToolBox_{side}", bx0, bx1, ro_y0, ro_y1, fz_bot - 0.22, fz_top - 0.02, mat_trim_black, col_chassis, root, bevel=0.015)
                    mx0 = min(sign * (fx_out - 0.04), sign * (fx_out + 0.14))
                    mx1 = max(sign * (fx_out - 0.04), sign * (fx_out + 0.14))
                    add_box(f"RearOverhang_ToolBoxMount_{side}", mx0, mx1, ro_y0 + 0.08, ro_y1 - 0.08, fz_bot - 0.06, fz_top - 0.01, mat_chassis, col_chassis, root)

        # Aluminum ECE R73 Cyclist Lateral Underrun Guards (BOTH sides!)
        sg_y1 = wb_y_front - 0.04
        sg_y0 = wb_y_rear + 0.04
        if sg_y1 - sg_y0 > 0.60:
            rail_zs = [0.42, 0.56, 0.70] if spec_key == "7t5" else [0.46, 0.62, 0.78]
            n_posts = max(2, int((sg_y1 - sg_y0) / 1.15) + 1)
            for side, sign in (("L", -1), ("R", +1)):
                gx_out = sign * (hw - 0.045)
                gx_in = sign * (hw - 0.080)
                rx0, rx1 = min(gx_in, gx_out), max(gx_in, gx_out)
                for ri, rz in enumerate(rail_zs):
                    add_box(
                        f"SideGuard_Rail_{side}_{ri + 1}",
                        rx0, rx1, sg_y0, sg_y1, rz - 0.038, rz + 0.038,
                        mat_alu_trim, col_chassis, root, bevel=0.004
                    )
                for pi in range(n_posts):
                    frac = 0.12 + 0.76 * (pi / max(1, n_posts - 1))
                    py = sg_y0 + frac * (sg_y1 - sg_y0)
                    # Vertical stanchion + horizontal strut straight into main frame rail
                    sx0 = min(sign * (hw - 0.105), sign * (hw - 0.065))
                    sx1 = max(sign * (hw - 0.105), sign * (hw - 0.065))
                    add_box(f"SideGuard_Post_{side}_{pi + 1}", sx0, sx1, py - 0.025, py + 0.025, rail_zs[0] - 0.03, fz_top - 0.02, mat_chassis, col_chassis, root)
                    bx0 = min(sign * (fx_out - 0.03), sign * (hw - 0.07))
                    bx1 = max(sign * (fx_out - 0.03), sign * (hw - 0.07))
                    add_box(f"SideGuard_Arm_{side}_{pi + 1}", bx0, bx1, py - 0.028, py + 0.028, fz_bot + 0.04, fz_top - 0.03, mat_chassis, col_chassis, root)

        # 11. Galvanized Cargo Subframe (Hilfsrahmen) connecting chassis rails directly to hollow cargo box
        col_box = get_col("05_CargoBox_Superstructure")
        by0 = S["box_y_rear"]
        by1 = S["box_y_front"]
        z_fl = S["box_floor_z"]
        z_rf = S["box_roof_z"]
        wt = S["box_wall_t"]
        sub_z0 = fz_top - 0.015
        sub_z1 = z_fl - 0.055

        for side, sign in (("L", -1), ("R", +1)):
            lx0 = min(sign * fx_out, sign * fx_in)
            lx1 = max(sign * fx_out, sign * fx_in)
            add_box(f"Subframe_Rail_{side}", lx0, lx1, by0 + 0.06, by1 - 0.04, sub_z0, sub_z1 + 0.02, mat_galv_steel, col_box, root)
            # Bolted mounting shear plates tying subframe to chassis frame
            n_mounts = 7
            for mi in range(n_mounts):
                my = by0 + 0.25 + mi * ((by1 - by0 - 0.50) / (n_mounts - 1))
                px0 = min(sign * (fx_out - 0.01), sign * (fx_out + 0.025))
                px1 = max(sign * (fx_out - 0.01), sign * (fx_out + 0.025))
                add_box(f"Subframe_MountPlate_{side}_{mi + 1}", px0, px1, my - 0.055, my + 0.055, fz_top - 0.12, sub_z1 + 0.01, mat_galv_steel, col_box, root)

        # Transverse steel cross-bearers supporting the full width of the cargo deck
        n_bearers = max(7, int((by1 - by0) / 0.68) + 1)
        for bi in range(n_bearers):
            y_b = by0 + 0.12 + bi * ((by1 - by0 - 0.24) / (n_bearers - 1))
            add_box(
                f"Subframe_CrossBearer_{bi + 1}",
                -(hw - 0.03), (hw - 0.03), y_b - 0.035, y_b + 0.035, sub_z1 - 0.06, z_fl - 0.01,
                mat_galv_steel, col_box, root
            )

        # 12. HOLLOW INSULATED CARGO BOX (exact dimensions, ready for LoadingScene pallets!)
        # Deck assembly: bottom galvanized sub-floor + top phenolic plywood floor at exact Z = box_floor_z
        add_box("CargoBox_UnderDeck", -hw, hw, by0 + 0.04, by1, z_fl - 0.065, z_fl - 0.022, mat_galv_steel, col_box, root)
        add_box("CargoDeck_PlywoodFloor", -(hw - wt + 0.01), (hw - wt + 0.01), by0 + 0.06, by1 - wt + 0.01, z_fl - 0.026, z_fl, mat_plywood, col_box, root, uv_box=True)
        # Rear stainless threshold sill flush with cargo deck
        add_box("CargoBox_RearThreshold", -hw, hw, by0 + 0.002, by0 + 0.11, z_fl - 0.08, z_fl + 0.002, mat_stainless, col_box, root, bevel=0.005)

        # Outer insulated walls & inner lining walls (hollow interior cavity!)
        # Left & Right side walls (split into structural core + textured outer livery panel + inner lining)
        z_wall_bot = z_fl - 0.055
        z_wall_top = z_rf - 0.055
        for side, sign in (("L", -1), ("R", +1)):
            x_out = sign * hw
            x_in = sign * (hw - wt)
            x_lo, x_hi = min(x_out, x_in), max(x_out, x_in)
            # Solid wall structural core (slightly inset 2 mm on outer face for crisp UV livery skin)
            core_lo = x_lo + (0.002 if sign < 0 else 0.0)
            core_hi = x_hi - (0.002 if sign > 0 else 0.0)
            add_box(f"CargoBox_SideCore_{side}", core_lo, core_hi, by0 + 0.07, by1 - 0.02, z_wall_bot, z_wall_top, mat_box_white, col_box, root)
            # Inner FRP/plywood lining face
            in_lo = x_hi - 0.008 if sign < 0 else x_lo
            in_hi = x_hi if sign < 0 else x_lo + 0.008
            add_box(f"CargoBox_SideInner_{side}", in_lo, in_hi, by0 + 0.08, by1 - wt, z_fl, z_rf - 0.055, mat_box_inner, col_box, root)

            # High-res UV-mapped DriveSim.org fleet livery exterior skin
            # Left side (-X, viewed from -X): viewer's left is FRONT (+Y = y_liv1), right is REAR (-Y = y_liv0)
            # Right side (+X, viewed from +X): viewer's left is REAR (-Y = y_liv0), right is FRONT (+Y = y_liv1)
            lx = sign * (hw - 0.0005)
            z_liv0 = z_fl + 0.02
            z_liv1 = z_rf - 0.06
            y_liv0 = by0 + 0.10
            y_liv1 = by1 - 0.08
            if sign < 0:
                corners = [
                    (lx, y_liv1, z_liv0),
                    (lx, y_liv0, z_liv0),
                    (lx, y_liv0, z_liv1),
                    (lx, y_liv1, z_liv1),
                ]
            else:
                corners = [
                    (lx, y_liv0, z_liv0),
                    (lx, y_liv1, z_liv0),
                    (lx, y_liv1, z_liv1),
                    (lx, y_liv0, z_liv1),
                ]
            add_textured_quad(f"CargoBox_LiverySkin_{side}", corners, mat_box_livery, col_box, root)

        # Front bulkhead wall (solid outer + inner lining + subtle upper DriveSim.org header on non-deflector cab!)
        add_box("CargoBox_FrontBulkhead", -hw, hw, by1 - wt, by1, z_wall_bot, z_rf - 0.04, mat_box_white, col_box, root)
        add_box("CargoBox_FrontInner", -(hw - wt), (hw - wt), by1 - wt - 0.005, by1 - wt + 0.005, z_fl, z_rf - 0.055, mat_box_inner, col_box, root)
        if not S["has_roof_deflector"]:
            hdr_z0 = max(z_rf - 0.44, z_fl + 1.50)
            hdr_z1 = z_rf - 0.06
            add_textured_quad(
                "CargoBox_FrontHeaderLivery",
                [
                    (hw - 0.12, by1 + 0.002, hdr_z0),
                    (-(hw - 0.12), by1 + 0.002, hdr_z0),
                    (-(hw - 0.12), by1 + 0.002, hdr_z1),
                    (hw - 0.12, by1 + 0.002, hdr_z1),
                ],
                mat_box_header, col_box, root
            )

        # Roof assembly: side solid roof strips + center TRANSLUCENT SKYLIGHT ROOF + transverse aluminum roof bows!
        sky_hw = min(0.68, hw - 0.46)
        add_box("CargoBox_RoofSide_L", -hw, -sky_hw + 0.02, by0 + 0.06, by1, z_rf - 0.055, z_rf, mat_box_white, col_box, root)
        add_box("CargoBox_RoofSide_R", sky_hw - 0.02, hw, by0 + 0.06, by1, z_rf - 0.055, z_rf, mat_box_white, col_box, root)
        add_box("CargoBox_RoofFrontStrip", -sky_hw, sky_hw, by1 - 0.35, by1, z_rf - 0.055, z_rf, mat_box_white, col_box, root)
        add_box("CargoBox_RoofRearStrip", -sky_hw, sky_hw, by0 + 0.06, by0 + 0.32, z_rf - 0.055, z_rf, mat_box_white, col_box, root)
        # Center translucent fiberglass skylight sheet
        add_box(
            "CargoBox_RoofSkylight",
            -sky_hw, sky_hw, by0 + 0.30, by1 - 0.33, z_rf - 0.036, z_rf - 0.008,
            mat_skylight, col_box, root
        )
        # Transverse interior aluminum roof bows framing the skylight (visible when rear doors open!)
        n_bows = max(6, int((by1 - by0) / 0.85))
        for ri in range(n_bows):
            ry = by0 + 0.40 + ri * ((by1 - by0 - 0.80) / max(1, n_bows - 1))
            add_box(
                f"CargoBox_RoofBow_{ri + 1}",
                -(hw - wt + 0.01), (hw - wt + 0.01), ry - 0.022, ry + 0.022, z_rf - 0.065, z_rf - 0.030,
                mat_alu_trim, col_box, root
            )

        # Anodized aluminum perimeter extrusions / cant-rails / corner profiles & lower rub-rails!
        for side, sign in (("L", -1), ("R", +1)):
            ex0 = min(sign * (hw - 0.055), sign * (hw + 0.003))
            ex1 = max(sign * (hw - 0.055), sign * (hw + 0.003))
            # Top longitudinal cant-rail
            add_box(f"CargoBox_TopCantRail_{side}", ex0, ex1, by0, by1 + 0.002, z_rf - 0.062, z_rf + 0.001, mat_alu_trim, col_box, root, bevel=0.008)
            # Bottom heavy rub-rail / skirt
            add_box(f"CargoBox_BotRubRail_{side}", ex0, ex1, by0, by1 + 0.002, z_fl - 0.085, z_fl + 0.025, mat_alu_trim, col_box, root, bevel=0.006)
            # Front vertical rounded corner post
            add_box(f"CargoBox_FrontCornerPost_{side}", ex0, ex1, by1 - 0.065, by1 + 0.004, z_fl - 0.085, z_rf + 0.001, mat_alu_trim, col_box, root, bevel=0.016)

            # Amber side marker lights along the lower rub-rail
            n_sm = 4 if spec_key == "7t5" else 5
            for smi in range(n_sm):
                smy = by0 + 0.42 + smi * ((by1 - by0 - 0.84) / (n_sm - 1))
                lx0 = min(sign * (hw - 0.005), sign * (hw + 0.012))
                lx1 = max(sign * (hw - 0.005), sign * (hw + 0.012))
                add_box(f"SideMarker_Base_{side}_{smi + 1}", lx0, lx1, smy - 0.048, smy + 0.048, z_fl - 0.065, z_fl - 0.018, mat_trim_black, col_box, root)
                mx0 = min(sign * (hw + 0.002), sign * (hw + 0.016))
                mx1 = max(sign * (hw + 0.002), sign * (hw + 0.016))
                add_box(f"SideMarker_Lens_{side}_{smi + 1}", mx0, mx1, smy - 0.036, smy + 0.036, z_fl - 0.056, z_fl - 0.026, mat_marker_amber, col_box, root)

            # Upper outline marker lamps (front white + rear red)
            ox0 = min(sign * (hw - 0.08), sign * (hw - 0.01))
            ox1 = max(sign * (hw - 0.08), sign * (hw - 0.01))
            add_box(f"FrontOutlineLamp_{side}", ox0, ox1, by1 - 0.01, by1 + 0.022, z_rf - 0.052, z_rf - 0.012, mat_marker_white, col_box, root)
            add_box(f"RearOutlineLamp_{side}", ox0, ox1, by0 - 0.018, by0 + 0.01, z_rf - 0.052, z_rf - 0.012, mat_marker_red, col_box, root)

        # Front top header trim bar
        add_box("CargoBox_FrontTopTrim", -hw, hw, by1 - 0.055, by1 + 0.004, z_rf - 0.062, z_rf + 0.001, mat_alu_trim, col_box, root, bevel=0.008)

        # 13. CARGO BOX INTERIOR DETAILS (kick-rails, wooden tie-down slats, steel lashing tracks, lashing rings!)
        in_hw = hw - wt
        # Brushed aluminum 26 cm kick-rails (scuff plates) along bottom of left, right & front interior walls
        for side, sign in (("L", -1), ("R", +1)):
            kx0 = min(sign * in_hw, sign * (in_hw - 0.014))
            kx1 = max(sign * in_hw, sign * (in_hw - 0.014))
            add_box(f"Interior_KickRail_{side}", kx0, kx1, by0 + 0.09, by1 - wt + 0.005, z_fl - 0.002, z_fl + 0.26, mat_alu_trim, col_box, root)
            # 3 horizontal wooden tie-down slat rails along both side walls
            for si, sz_off in enumerate((0.52, 1.38, 1.82)):
                if z_fl + sz_off < z_rf - 0.22:
                    sx0 = min(sign * in_hw, sign * (in_hw - 0.022))
                    sx1 = max(sign * in_hw, sign * (in_hw - 0.022))
                    add_box(f"Interior_WoodSlat_{side}_{si + 1}", sx0, sx1, by0 + 0.12, by1 - wt + 0.005, z_fl + sz_off - 0.055, z_fl + sz_off + 0.055, mat_wood_slat, col_box, root, bevel=0.004)
            # Mid-height galvanized steel combi lashing track (Zurrschiene)
            tx0 = min(sign * in_hw, sign * (in_hw - 0.018))
            tx1 = max(sign * in_hw, sign * (in_hw - 0.018))
            add_box(f"Interior_LashingTrack_{side}", tx0, tx1, by0 + 0.12, by1 - wt + 0.005, z_fl + 0.94, z_fl + 1.08, mat_galv_steel, col_box, root)
            # Recessed floor tie-down D-ring plates along deck edge
            for li in range(5):
                ly = by0 + 0.55 + li * ((by1 - by0 - 1.10) / 4.0)
                dx0 = min(sign * (in_hw - 0.03), sign * (in_hw - 0.11))
                dx1 = max(sign * (in_hw - 0.03), sign * (in_hw - 0.11))
                add_box(f"Interior_FloorRing_{side}_{li + 1}", dx0, dx1, ly - 0.045, ly + 0.045, z_fl - 0.004, z_fl + 0.008, mat_galv_steel, col_box, root)

        # Front bulkhead kick-rail & wooden buffer slats
        add_box("Interior_KickRail_Front", -in_hw, in_hw, by1 - wt - 0.014, by1 - wt + 0.005, z_fl - 0.002, z_fl + 0.26, mat_alu_trim, col_box, root)
        for si, sz_off in enumerate((0.52, 1.00, 1.48)):
            add_box(f"Interior_WoodSlat_Front_{si + 1}", -in_hw + 0.01, in_hw - 0.01, by1 - wt - 0.022, by1 - wt + 0.005, z_fl + sz_off - 0.055, z_fl + sz_off + 0.055, mat_wood_slat, col_box, root, bevel=0.004)

        # 14. STAINLESS REAR PORTAL FRAME & 270-DEGREE DOUBLE SWING DOORS (RearDoor_L, RearDoor_R)
        # Portal frame spans Y in [by0, by0 + 0.085] — recessed door leaves sit cleanly inside so
        # rotating ±266..270° around (hinge_x, by0) clears the box side walls with ZERO clipping!
        add_box("RearPortal_Post_L", -hw, -(hw - 0.068), by0, by0 + 0.09, z_fl - 0.085, z_rf, mat_stainless, col_box, root, bevel=0.005)
        add_box("RearPortal_Post_R", (hw - 0.068), hw, by0, by0 + 0.09, z_fl - 0.085, z_rf, mat_stainless, col_box, root, bevel=0.005)
        add_box("RearPortal_Header", -hw, hw, by0, by0 + 0.09, z_rf - 0.085, z_rf, mat_stainless, col_box, root, bevel=0.005)

        door_z0 = z_fl + 0.004
        door_z1 = z_rf - 0.086
        door_z_mid = 0.5 * (door_z0 + door_z1)
        hx = S["rear_door_hinge_x"]
        hy = S["rear_door_hinge_y"]

        rear_door_pivots = {}
        for side, sign in (("L", -1), ("R", +1)):
            pname = f"RearDoor_{side}"
            piv = make_empty(pname, (sign * hx, hy, door_z_mid), col_box, parent=root, size=0.14)
            rear_door_pivots[pname] = piv

            # Door panel sits at Y in [hy + 0.024, hy + 0.068] -> strictly positive local_y (+24..+68 mm)!
            # When swung 270° around (sign*hx, hy), local_y maps outward beyond ±hw by +14..+58 mm (ZERO clipping!).
            if sign < 0:
                dx0, dx1 = -(hw - 0.066), -0.004
            else:
                dx0, dx1 = 0.004, (hw - 0.066)

            add_box(f"{pname}_PanelOuter", dx0, dx1, hy + 0.024, hy + 0.068, door_z0, door_z1, mat_box_white, col_box, piv, bevel=0.005)
            add_box(f"{pname}_InnerLiner", dx0 + 0.024, dx1 - 0.024, hy + 0.064, hy + 0.072, door_z0 + 0.024, door_z1 - 0.024, mat_box_inner, col_box, piv)
            # Crisp interior anodized frame border & bottom kick-scuff plate (visible when doors fold 266 deg!)
            add_box(f"{pname}_InnerKickPlate", dx0 + 0.022, dx1 - 0.022, hy + 0.066, hy + 0.075, door_z0 + 0.015, door_z0 + 0.25, mat_alu_trim, col_box, piv)
            for rib_f in (0.35, 0.68):
                rz_in = door_z0 + rib_f * (door_z1 - door_z0)
                add_box(f"{pname}_InnerRib_{rib_f:.2f}", dx0 + 0.03, dx1 - 0.03, hy + 0.066, hy + 0.075, rz_in - 0.028, rz_in + 0.028, mat_alu_trim, col_box, piv)
            # Black rubber door perimeter seal
            add_box(f"{pname}_CenterSeal", (-0.014 if sign < 0 else -0.001), (0.001 if sign < 0 else 0.014), hy + 0.026, hy + 0.066, door_z0, door_z1, mat_rubber, col_box, piv)

            # 4 heavy stainless 270° strap hinges per door spanning from hinge pin onto outer door skin
            for hi, hf in enumerate((0.10, 0.36, 0.64, 0.90)):
                hz = door_z0 + hf * (door_z1 - door_z0)
                # Hinge barrel right on exact pivot axis (sign * hx, hy)
                add_cylinder(f"{pname}_HingePin_{hi + 1}", (sign * hx, hy + 0.006, hz), 0.014, 0.075, "Z", mat_stainless, col_box, piv, segs=12)
                # Horizontal strap arm from pin onto door leaf
                sx0 = min(sign * hx, sign * (hw - 0.24))
                sx1 = max(sign * hx, sign * (hw - 0.24))
                add_box(f"{pname}_HingeStrap_{hi + 1}", sx0, sx1, hy + 0.006, hy + 0.032, hz - 0.022, hz + 0.022, mat_stainless, col_box, piv, bevel=0.003)

            # 2 external vertical stainless cam locking bars per door (at local_y = +0.013 -> ZERO wall clip at 270°!)
            bar_xs = [sign * 0.28, sign * 0.66]
            for bi, bx in enumerate(bar_xs):
                add_cylinder(f"{pname}_LockBar_{bi + 1}", (bx, hy + 0.014, door_z_mid), 0.011, (door_z1 - door_z0) - 0.06, "Z", mat_stainless, col_box, piv, segs=12)
                # Top, middle & bottom cam guides gripping bar to door outer skin
                for gz_f in (0.04, 0.50, 0.96):
                    gz = door_z0 + gz_f * (door_z1 - door_z0)
                    add_box(f"{pname}_LockGuide_{bi + 1}_{gz_f:.2f}", bx - 0.026, bx + 0.026, hy + 0.009, hy + 0.032, gz - 0.022, gz + 0.022, mat_stainless, col_box, piv)
                # Hinged cam lock handle lever at ergonomic operator height (~Z_floor + 0.48 m)
                lh_z = door_z0 + 0.44
                hx_end = bx - sign * 0.20
                add_box(f"{pname}_LockHandle_{bi + 1}", min(bx, hx_end), max(bx, hx_end), hy + 0.009, hy + 0.026, lh_z - 0.016, lh_z + 0.016, mat_stainless, col_box, piv, bevel=0.003)
                add_box(f"{pname}_LockGrip_{bi + 1}", min(hx_end, hx_end + sign * 0.08), max(hx_end, hx_end + sign * 0.08), hy + 0.007, hy + 0.028, lh_z - 0.020, lh_z + 0.020, mat_rubber, col_box, piv)

            # Rear door white reflective striping & subtle lower accent stripe matching box sides
            add_box(f"{pname}_AccentBand", dx0 + 0.01, dx1 - 0.01, hy + 0.021, hy + 0.026, door_z0 + 0.14, door_z0 + 0.28, mat_ece_r70 if False else mat_alu_trim, col_box, piv)

            # Door hold-back rubber stop bumper on side rub-rail (prevents open door rattling)
            sb_y = by0 + (hw - 0.25)
            bx0 = min(sign * hw, sign * (hw + 0.024))
            bx1 = max(sign * hw, sign * (hw + 0.024))
            add_box(f"CargoBox_DoorStopBuffer_{side}", bx0, bx1, sb_y - 0.03, sb_y + 0.03, z_fl - 0.055, z_fl - 0.005, mat_rubber, col_box, root)

        # 15. REAR UNDERRUN BUMPER, DOCK BUMPERS, MULTI-CHAMBER LAMP CLUSTERS, ECE R70 & LICENSE PLATE
        col_rear = get_col("04_Exterior_Lighting_Details")

        # Heavy rubber dock bumpers under rear portal corners
        for side, sign in (("L", -1), ("R", +1)):
            dx0 = min(sign * (hw - 0.04), sign * (hw - 0.20))
            dx1 = max(sign * (hw - 0.04), sign * (hw - 0.20))
            add_box(f"RearDockBumper_{side}", dx0, dx1, by0 - 0.005, by0 + 0.095, z_fl - 0.17, z_fl - 0.03, mat_rubber, col_box, root, bevel=0.012)

        # ECE R58 steel rear underrun protection bumper + gusset struts up to chassis rails
        ur_z0, ur_z1 = 0.44, 0.56
        ur_y0, ur_y1 = by0 + 0.02, by0 + 0.12
        add_box("RearUnderrun_Bar", -(hw - 0.06), (hw - 0.06), ur_y0, ur_y1, ur_z0, ur_z1, mat_chassis, col_chassis, root, bevel=0.008)
        for side, sign in (("L", -1), ("R", +1)):
            sx0 = min(sign * (fx_out - 0.01), sign * (fx_in + 0.01))
            sx1 = max(sign * (fx_out - 0.01), sign * (fx_in + 0.01))
            add_box(f"RearUnderrun_Strut_{side}", sx0, sx1, ur_y0 + 0.02, ur_y1 + 0.14, ur_z0 + 0.02, fz_bot + 0.10, mat_chassis, col_chassis, root)

        # Rear lamp carrier beam & protective steel lamp trays (Z ~ 0.72..0.88)
        lamp_z_c = min(z_fl - 0.22, fz_bot + 0.12)
        lamp_z0, lamp_z1 = lamp_z_c - 0.075, lamp_z_c + 0.075
        lamp_y = by0 + 0.04
        add_box("RearLamp_CarrierBeam", -(hw - 0.07), (hw - 0.07), lamp_y + 0.03, lamp_y + 0.12, lamp_z0 - 0.015, lamp_z1 + 0.015, mat_chassis, col_chassis, root)
        # Ties from lamp carrier beam up to subframe/chassis rails
        for side, sign in (("L", -1), ("R", +1)):
            tx0 = min(sign * fx_out, sign * fx_in)
            tx1 = max(sign * fx_out, sign * fx_in)
            add_box(f"RearLamp_BeamTie_{side}", tx0, tx1, lamp_y + 0.04, lamp_y + 0.16, min(lamp_z0, fz_bot), max(lamp_z1, fz_top), mat_chassis, col_chassis, root)

        # Multi-chamber European truck rear lamps (Blinker_L/R, BrakeLight, TailLight, ReverseLight!)
        for side, sign, blink_mat in (("L", -1, mat_blink_l), ("R", +1, mat_blink_r)):
            lx_out = sign * (hw - 0.10)
            lx_in = sign * (hw - 0.58)
            x0, x1 = min(lx_out, lx_in), max(lx_out, lx_in)
            add_box(f"RearLamp_Housing_{side}", x0, x1, lamp_y - 0.025, lamp_y + 0.045, lamp_z0, lamp_z1, mat_trim_black, col_rear, root, bevel=0.006)
            # 4 chambers ordered from outer to inner: Blinker | BrakeLight | TailLight | ReverseLight
            chambers = [
                (f"RearLamp_Blinker_{side}", 0.02, 0.25, blink_mat),
                (f"RearLamp_Brake_{side}", 0.27, 0.50, mat_brake),
                (f"RearLamp_Tail_{side}", 0.52, 0.76, mat_tail),
                (f"RearLamp_Reverse_{side}", 0.78, 0.98, mat_reverse),
            ]
            span = abs(lx_out - lx_in)
            for cname, f0, f1, cmat in chambers:
                ca = lx_out - sign * (f0 * span)
                cb = lx_out - sign * (f1 * span)
                add_box(cname, min(ca, cb), max(ca, cb), lamp_y - 0.036, lamp_y - 0.015, lamp_z0 + 0.012, lamp_z1 - 0.012, cmat, col_rear, root, bevel=0.003)

            # Rubber stalk rear outline marker lamp sticking gently to outer edge
            mx0 = min(sign * (hw - 0.11), sign * (hw - 0.015))
            mx1 = max(sign * (hw - 0.11), sign * (hw - 0.015))
            add_box(f"RearLamp_SideStalk_{side}", mx0, mx1, lamp_y - 0.01, lamp_y + 0.02, lamp_z_c - 0.015, lamp_z_c + 0.015, mat_rubber, col_rear, root)
            add_box(f"RearLamp_SideBulb_{side}", sign * (hw - 0.03) - 0.018, sign * (hw - 0.03) + 0.018, lamp_y - 0.02, lamp_y + 0.02, lamp_z_c - 0.022, lamp_z_c + 0.022, mat_marker_red, col_rear, root)

        # ECE R70 rear heavy-vehicle reflective marker plates (left & right on lower rear sill / doors)
        ece_z0 = z_fl - 0.075
        ece_z1 = z_fl + 0.000
        # Place ECE R70 markers cleanly on left & right of rear sill (below door swing, always visible!)
        ece_y = by0 - 0.003
        for side, sign in (("L", -1), ("R", +1)):
            ex_a = sign * (hw - 0.24)
            ex_b = sign * (hw - 0.78)
            x_lo, x_hi = min(ex_a, ex_b), max(ex_a, ex_b)
            add_box(f"ECE_R70_Back_{side}", x_lo, x_hi, ece_y + 0.001, by0 + 0.015, ece_z0, ece_z1, mat_galv_steel, col_rear, root)
            add_textured_quad(
                f"ECE_R70_Plate_{side}",
                [
                    (x_lo, ece_y, ece_z0),
                    (x_hi, ece_y, ece_z0),
                    (x_hi, ece_y, ece_z1),
                    (x_lo, ece_y, ece_z1),
                ],
                mat_ece_r70, col_rear, root
            )

        # Rear EU license plate (centered on 7.5t & 26t; offset left of Rockinger hitch on 12t!)
        pl_x_c = -0.44 if S["has_rockinger_hitch"] else 0.0
        pl_z_c = lamp_z_c if not S["has_rockinger_hitch"] else (z_fl - 0.14)
        pl_y = (lamp_y - 0.025) if not S["has_rockinger_hitch"] else (by0 + 0.035)
        add_box("RearLicensePlate_Frame", pl_x_c - 0.27, pl_x_c + 0.27, pl_y, pl_y + 0.045, pl_z_c - 0.062, pl_z_c + 0.062, mat_trim_black, col_rear, root)
        if S["has_rockinger_hitch"]:
            add_box("RearLicensePlate_Mount", pl_x_c - 0.20, pl_x_c + 0.20, pl_y + 0.02, pl_y + 0.12, pl_z_c - 0.04, z_fl - 0.02, mat_chassis, col_rear, root)
        mat_plate_rear = make_pbr_mat(
            f"RearLicensePlate_{spec_key}", color=(1.0, 1.0, 1.0, 1.0), roughness=0.28, coat=0.4,
            tex_color=f"license_plate_{spec_key}.png"
        )
        add_textured_quad(
            "RearLicensePlate_Face",
            [
                (pl_x_c - 0.26, pl_y - 0.002, pl_z_c - 0.055),
                (pl_x_c + 0.26, pl_y - 0.002, pl_z_c - 0.055),
                (pl_x_c + 0.26, pl_y - 0.002, pl_z_c + 0.055),
                (pl_x_c - 0.26, pl_y - 0.002, pl_z_c + 0.055),
            ],
            mat_plate_rear, col_rear, root
        )

        # Retractable rear fold-out entry ladder / step on rear-right under sill
        step_x0, step_x1 = hw - 0.44, hw - 0.14
        add_box("RearAccess_StepBracket_L", step_x0, step_x0 + 0.025, by0 + 0.04, by0 + 0.14, ur_z1 - 0.02, z_fl - 0.04, mat_galv_steel, col_box, root)
        add_box("RearAccess_StepBracket_R", step_x1 - 0.025, step_x1, by0 + 0.04, by0 + 0.14, ur_z1 - 0.02, z_fl - 0.04, mat_galv_steel, col_box, root)
        add_box("RearAccess_StepRung", step_x0, step_x1, by0 + 0.03, by0 + 0.12, 0.5 * (ur_z1 + z_fl - 0.08) - 0.015, 0.5 * (ur_z1 + z_fl - 0.08) + 0.015, mat_alu_trim, col_box, root)

        # 16. REAR ROCKINGER JAW TRAILER COUPLING + PNEUMATIC/ELECTRIC SOCKETS (12t ONLY!)
        if S["has_rockinger_hitch"]:
            hy_c = S["hitch_y"]   # -4.50
            hz_c = S["hitch_z"]   # 0.72
            # Heavy reinforced end crossmember + diagonal frame gussets
            add_box("Hitch_HeavyCrossmember", -fx_out, fx_out, by0 + 0.04, by0 + 0.18, hz_c - 0.12, fz_top - 0.01, mat_chassis, col_chassis, root, bevel=0.006)
            for side, sign in (("L", -1), ("R", +1)):
                add_tube(
                    f"Hitch_Gusset_{side}",
                    (sign * 0.16, by0 + 0.12, hz_c),
                    (sign * (fx_out - 0.02), by0 + 0.48, fz_top - 0.08),
                    0.035, 0.035, mat_chassis, col_chassis, root, segs=8
                )
            # 4-bolt mounting flange plate & coupling shank extending cleanly to Y = -4.50
            add_box("Hitch_FlangePlate", -0.14, 0.14, by0 - 0.005, by0 + 0.06, hz_c - 0.10, hz_c + 0.10, mat_cast_iron, col_chassis, root, bevel=0.006)
            add_cylinder("Hitch_ShankBody", (0.0, 0.5 * (by0 + hy_c + 0.04), hz_c), 0.068, 0.11, "Y", mat_cast_iron, col_chassis, root, segs=16)

            # Rockinger RO400 bell-mouth funnel jaw (upper & lower clevis + flared catch mouth)
            add_box("Hitch_JawUpper", -0.095, 0.095, hy_c - 0.04, by0 + 0.01, hz_c + 0.042, hz_c + 0.088, mat_cast_iron, col_chassis, root, bevel=0.008)
            add_box("Hitch_JawLower", -0.095, 0.095, hy_c - 0.04, by0 + 0.01, hz_c - 0.088, hz_c - 0.042, mat_cast_iron, col_chassis, root, bevel=0.008)
            add_box("Hitch_FunnelFlare_L", -0.115, -0.072, hy_c - 0.055, hy_c + 0.03, hz_c - 0.075, hz_c + 0.075, mat_cast_iron, col_chassis, root, bevel=0.008)
            add_box("Hitch_FunnelFlare_R", 0.072, 0.115, hy_c - 0.055, hy_c + 0.03, hz_c - 0.075, hz_c + 0.075, mat_cast_iron, col_chassis, root, bevel=0.008)
            # Vertical forged coupling pin right at exact (0, -4.50, 0.72)
            add_cylinder("Hitch_CouplingPin", (0.0, hy_c, hz_c + 0.01), 0.022, 0.21, "Z", mat_stainless, col_chassis, root, segs=16)
            add_cylinder("Hitch_PinSpringHousing", (0.0, hy_c + 0.01, hz_c + 0.135), 0.046, 0.11, "Z", mat_cast_iron, col_chassis, root, segs=16)
            # Automatic release lever handle with red indicator knob
            add_tube("Hitch_ReleaseLever", (0.03, hy_c + 0.02, hz_c + 0.12), (0.20, hy_c + 0.02, hz_c + 0.25), 0.012, 0.012, mat_stainless, col_chassis, root, segs=10)
            add_cylinder("Hitch_SafetyKnob", (0.205, hy_c + 0.02, hz_c + 0.255), 0.022, 0.038, "Z", mat_hitch_red, col_chassis, root, segs=12)

            # Pneumatic red/yellow brake coupling sockets + 24V ISO electric sockets beside hitch
            add_box("Hitch_SocketBracket", 0.13, 0.48, by0 + 0.01, by0 + 0.08, hz_c + 0.06, hz_c + 0.18, mat_chassis, col_chassis, root)
            add_cylinder("Hitch_AirSocket_Red", (0.20, by0 - 0.01, hz_c + 0.12), 0.028, 0.065, "Y", mat_hitch_red, col_chassis, root, segs=14)
            add_cylinder("Hitch_AirSocket_Yellow", (0.28, by0 - 0.01, hz_c + 0.12), 0.028, 0.065, "Y", mat_hitch_yellow, col_chassis, root, segs=14)
            add_cylinder("Hitch_ElecSocket_24V", (0.37, by0 - 0.01, hz_c + 0.12), 0.026, 0.065, "Y", mat_trim_black, col_chassis, root, segs=14)
            add_cylinder("Hitch_ElecSocket_ABS", (0.44, by0 - 0.01, hz_c + 0.12), 0.024, 0.065, "Y", mat_alu_trim, col_chassis, root, segs=14)

        # 17. AERODYNAMIC CAB ROOF WIND DEFLECTOR (12t & 26t!)
        if S["has_roof_deflector"]:
            # Determine actual mapped cab roof top & front/rear bounds
            roof_obj = bpy.data.objects.get("Cab_HighRoof_Main")
            if roof_obj is not None:
                rpts = [roof_obj.matrix_world @ v.co for v in roof_obj.data.vertices]
                cab_rz = max(p.z for p in rpts)
                cab_ry_f = max(p.y for p in rpts) - 0.08
                cab_ry_r = min(p.y for p in rpts) + 0.02
                cab_rx = max(abs(p.x) for p in rpts) - 0.02
            else:
                cab_rz = 3.45 * sz + dz
                cab_ry_f = y_front - 0.34
                cab_ry_r = y_cab_rear + 0.02
                cab_rx = 1.18 * sx

            def_z_top = S["roof_z"] - 0.015
            # Build a smooth sculpted curved aerodynamic wind fairing rising from cab front roof to box roof!
            bm = bmesh.new()
            n_u = 10  # along Y (front to rear)
            n_v = 8   # across X (left curved wing -> center -> right curved wing)
            thick = 0.032
            top_grid = []
            bot_grid = []
            for iu in range(n_u + 1):
                tu = iu / n_u  # 0 = front leading edge, 1 = rear trailing edge
                yy = cab_ry_f + tu * (cab_ry_r - cab_ry_f)
                # Smooth convex aero profile rising steeply then levelling cleanly to match box roof
                arc_h = (def_z_top - (cab_rz - 0.01)) * (1.0 - (1.0 - tu) ** 2.15)
                zz_mid = (cab_rz - 0.01) + arc_h
                row_t, row_b = [], []
                for iv in range(n_v + 1):
                    tv = (iv / n_v) * 2.0 - 1.0  # -1..+1
                    # Taper width slightly at leading edge, flare to full cab width at rear
                    w_at_u = cab_rx * (0.90 + 0.11 * tu)
                    xx = tv * w_at_u
                    # Gentle crown drop at outer curved edges
                    edge_drop = (tv ** 4) * (0.07 + 0.10 * (1.0 - tu))
                    zt = zz_mid - edge_drop
                    zb = max(cab_rz - 0.02, zt - thick)
                    row_t.append(bm.verts.new((xx, yy, zt)))
                    row_b.append(bm.verts.new((xx, yy, zb)))
                top_grid.append(row_t)
                bot_grid.append(row_b)

            for iu in range(n_u):
                for iv in range(n_v):
                    bm.faces.new((top_grid[iu][iv], top_grid[iu][iv + 1], top_grid[iu + 1][iv + 1], top_grid[iu + 1][iv]))
                    bm.faces.new((bot_grid[iu + 1][iv], bot_grid[iu + 1][iv + 1], bot_grid[iu][iv + 1], bot_grid[iu][iv]))
            # Cap perimeter edges cleanly
            for iu in range(n_u):
                bm.faces.new((bot_grid[iu][0], top_grid[iu][0], top_grid[iu + 1][0], bot_grid[iu + 1][0]))
                bm.faces.new((top_grid[iu][n_v], bot_grid[iu][n_v], bot_grid[iu + 1][n_v], top_grid[iu + 1][n_v]))
            for iv in range(n_v):
                bm.faces.new((top_grid[0][iv], bot_grid[0][iv], bot_grid[0][iv + 1], top_grid[0][iv + 1]))
                bm.faces.new((bot_grid[n_u][iv], top_grid[n_u][iv], top_grid[n_u][iv + 1], bot_grid[n_u][iv + 1]))

            create_mesh_obj("Cab_RoofWindDeflector", bm, paint_mat, col_cab, parent=cab_tilt, smooth=True)

            # Sleek tapered side fairing end-plates seamlessly matching the curved deflector profile!
            for side, sign in (("L", -1), ("R", +1)):
                bm_w = bmesh.new()
                w_out = sign * min(cab_rx + 0.008, hw - 0.022)
                w_in = w_out - sign * 0.026
                y_r = cab_ry_r
                y_f = cab_ry_f + 0.10
                z_lo = cab_rz - 0.05
                # Match outer deflector top curve at rear & middle cleanly with zero daylight gap
                z_hi_r = def_z_top - 0.045
                z_hi_m = cab_rz + (def_z_top - cab_rz) * 0.72 - 0.055
                z_hi_f = cab_rz + 0.04
                y_m = 0.5 * (y_f + y_r)
                prof = [
                    (y_r, z_lo),
                    (y_f, z_lo),
                    (y_f, z_hi_f),
                    (y_m, z_hi_m),
                    (y_r, z_hi_r),
                ]
                v_out = [bm_w.verts.new((w_out, py, pz)) for py, pz in prof]
                v_in = [bm_w.verts.new((w_in, py, pz)) for py, pz in prof]
                bm_w.faces.new(v_out)
                bm_w.faces.new(list(reversed(v_in)))
                n_p = len(prof)
                for pi in range(n_p):
                    pj = (pi + 1) % n_p
                    bm_w.faces.new((v_out[pi], v_out[pj], v_in[pj], v_in[pi]))
                create_mesh_obj(f"Cab_DeflectorSideWing_{side}", bm_w, paint_mat, col_cab, parent=cab_tilt, smooth=False)

                for sy_f, lbl in ((0.28, "F"), (0.85, "R")):
                    sy_p = cab_ry_f + sy_f * (cab_ry_r - cab_ry_f)
                    z_hi = cab_rz + (def_z_top - cab_rz) * (1.0 - (1.0 - sy_f) ** 2.15) - 0.04
                    add_box(
                        f"Cab_DeflectorStrut_{side}_{lbl}",
                        sign * 0.72 - 0.025, sign * 0.72 + 0.025,
                        sy_p - 0.025, sy_p + 0.025, cab_rz - 0.04, max(cab_rz + 0.02, z_hi),
                        mat_chassis, col_cab, cab_tilt
                    )

        # 18. Setup native non-scripted Blender drivers (SUM + linear Generator modifier)
        # Works in every Blender session without requiring --enable-autoexec!
        def add_linear_driver(obj, prop_path, index, custom_prop, scale_factor):
            fcu = obj.driver_add(prop_path, index)
            d = fcu.driver
            d.type = "SUM"
            v = d.variables.new()
            v.name = "val"
            v.type = "SINGLE_PROP"
            v.targets[0].id = root
            v.targets[0].data_path = f'["{custom_prop}"]'
            # Replace default generator if present or add linear y = 0 + scale_factor * x
            for m in list(fcu.modifiers):
                fcu.modifiers.remove(m)
            mod = fcu.modifiers.new("GENERATOR")
            mod.mode = "POLYNOMIAL"
            mod.poly_order = 1
            mod.coefficients[0] = 0.0
            mod.coefficients[1] = float(scale_factor)

        props = {
            "open_door_FL": (0.0, 0.0, 1.0),
            "open_door_FR": (0.0, 0.0, 1.0),
            "open_rear_doors": (0.0, 0.0, 1.0),
            "steer_angle_deg": (0.0, -38.0, 38.0),
            "wheel_spin_deg": (0.0, -36000.0, 36000.0),
        }
        for pname, (default, vmin, vmax) in props.items():
            root[pname] = default
            ui = root.id_properties_ui(pname)
            ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

        add_linear_driver(door_fl, "rotation_euler", 2, "open_door_FL", -1.22)
        add_linear_driver(door_fr, "rotation_euler", 2, "open_door_FR", +1.22)
        # 266 deg (4.6426 rad) matching ExpVehicleRig::setRearDoors in src/render/expvehicle.cpp!
        add_linear_driver(rear_door_pivots["RearDoor_L"], "rotation_euler", 2, "open_rear_doors", -4.6426)
        add_linear_driver(rear_door_pivots["RearDoor_R"], "rotation_euler", 2, "open_rear_doors", +4.6426)
        add_linear_driver(wheel_pivots["Wheel_FL_Steer"], "rotation_euler", 2, "steer_angle_deg", math.radians(1.0))
        add_linear_driver(wheel_pivots["Wheel_FR_Steer"], "rotation_euler", 2, "steer_angle_deg", math.radians(1.0))
        add_linear_driver(sw_piv, "rotation_euler", 1, "steer_angle_deg", math.radians(18.0))
        for wname, wpiv in wheel_pivots.items():
            if wname.endswith("_Spin"):
                add_linear_driver(wpiv, "rotation_euler", 0, "wheel_spin_deg", -math.radians(1.0))

        bpy.context.view_layer.update()

        # Clean up unused orphan datablocks before export
        for block_coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
            for db in list(block_coll):
                if db.users == 0:
                    block_coll.remove(db)

        # Print geometry summary before GLB export
        mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
        xs, ys, zs = [], [], []
        xs_body = []
        for o in mesh_objs:
            for corner in o.bound_box:
                wc = o.matrix_world @ Vector(corner)
                xs.append(wc.x)
                ys.append(wc.y)
                zs.append(wc.z)
                if "Mirror" not in o.name and "SideMarker" not in o.name:
                    xs_body.append(wc.x)
        print(
            f"[{S['id']}] Meshes: {len(mesh_objs)} | Tris: {tris:,} | "
            f"Y[{min(ys):+.3f}..{max(ys):+.3f}] (L={max(ys)-min(ys):.3f}m) | "
            f"BodyW={max(xs_body)-min(xs_body):.3f}m (FullW={max(xs)-min(xs):.3f}m) | "
            f"Z[{min(zs):+.4f}..{max(zs):+.3f}]"
        )

        # 19. Export CLEAN game-ready .glb (WITHOUT studio floor, lights, or cameras!)
        glb_path = os.path.join(EXPORT_DIR, f"{S['id']}.glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
        )
        print(f"[EXPORT] {glb_path} ({os.path.getsize(glb_path) / (1024 * 1024):.2f} MB)")

        # 20. Add clean studio lighting, floor & cameras for the saved .blend file
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.52

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        nt = world.node_tree
        nt.nodes.clear()
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.16, 0.19, 0.23, 1.0)
        ramp.color_ramp.elements[1].position = 0.45
        ramp.color_ramp.elements[1].color = (0.50, 0.54, 0.60, 1.0)
        e2 = ramp.color_ramp.elements.new(0.88)
        e2.color = (0.78, 0.82, 0.88, 1.0)
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 0.92
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        col_st = get_col("00_Studio_Lighting_Cameras")
        bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, -0.002))
        floor = bpy.context.active_object
        floor.name = "Studio_Floor"
        link_only(floor, col_st)
        fmat = make_pbr_mat("StudioFloor_Mat", color=(0.18, 0.20, 0.23, 1.0), roughness=0.36)
        floor.data.materials.append(fmat)

        def add_area(name, loc, tgt, energy, sx_l, sy_l, color=(1, 1, 1)):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.shape = "RECTANGLE"
            ld.size = sx_l
            ld.size_y = sy_l
            ld.color = color
            lo = bpy.data.objects.new(name, ld)
            lo.location = loc
            lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            col_st.objects.link(lo)
            return lo

        add_area("Studio_Overhead", (0.0, 0.0, 9.5), (0.0, -0.2, 1.8), 820, 8.0, 11.0, (0.98, 0.99, 1.0))
        add_area("Studio_KeyFrontL", (-8.5, 7.5, 5.2), (0.0, 0.2, 1.7), 1050, 6.2, 4.5, (1.0, 0.98, 0.95))
        add_area("Studio_FillFrontR", (8.5, 6.5, 4.6), (0.0, 0.2, 1.7), 620, 5.6, 4.2, (0.92, 0.96, 1.0))
        add_area("Studio_RimRearR", (7.2, -9.2, 4.8), (0.0, -1.2, 1.8), 780, 6.2, 4.0, (0.97, 0.99, 1.0))
        add_area("Studio_FillRearL", (-7.4, -8.6, 4.2), (0.0, -1.2, 1.8), 580, 5.8, 3.8, (0.95, 0.97, 1.0))

        cd = bpy.data.cameras.new("Cam_Hero_Front34")
        cd.lens = 36.0
        cd.clip_start = 0.05
        cd.clip_end = 250.0
        cam = bpy.data.objects.new("Cam_Hero_Front34", cd)
        cam.location = (-8.4, 7.6, 2.85)
        cam.rotation_euler = (Vector((0.0, -0.2, 1.65)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(cam)
        scene.camera = cam

        bpy.ops.file.pack_all()
        blend_path = os.path.join(BASE_DIR, f"{S['id']}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"[SAVED]  {blend_path} ({os.path.getsize(blend_path) / (1024 * 1024):.2f} MB)")

    keys = only_keys if only_keys else ["7t5", "12t", "26t"]
    for k in keys:
        build_one_truck(k)
    print("\n[DONE] All requested Mercedes-Benz Actros rigid box trucks built successfully!")


if __name__ == "__main__":
    if "--gen-textures" in sys.argv:
        generate_all_textures()
    else:
        only = None
        if "--only" in sys.argv:
            idx = sys.argv.index("--only")
            if idx + 1 < len(sys.argv):
                only = [k.strip() for k in sys.argv[idx + 1].split(",") if k.strip()]
        _run_blender_build(only)

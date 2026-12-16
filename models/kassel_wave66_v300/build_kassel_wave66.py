#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 66 --
Waldeck-Freienhagen, Diemelstadt-Wrexen, Borken-Singlis & Witzenhausen-Ermschwerd (1592 Schloss Ermschwerd!):
  1. waldeck_freienhagen_stadttor.glb (radius: 1900)
       (1:1 Ev. Stadtkirche Freienhagen: 39.7x16.1m Gothic dark-slate-roofed Waldeck hall church & 37m
        fortified stone west tower + Waldeck black-slate & overhanging 3D Fachwerk medieval town core!)
  2. diemelstadt_wrexen_diemel.glb (radius: 1900)
       (1:1 Ev. Kirche Wrexen sandstone/rubble tower & dark-slate spire + A 44 / B 7 Diemelstadt-Wrexen
        gateway sign + Diemel-valley 3D Fachwerk & red-brick/stone village core!)
  3. borken_singlis_see_kirche.glb (radius: 1800)
       (1:1 Ev. Kirche Singlis matching ref_singlis.jpg: rough-coursed reddish-brown quarry-stone fortified
        tower w/ dark-slate octagonal lantern & curved Baroque onion cupola, bright orange-red clay gable
        nave + Singliser See sign + grand 3-story Schwalm-Eder Fachwerk manor & farmhouses!)
  4. witzenhausen_ermschwerd_werra.glb (radius: 1900)
       (1:1 1592 Schloss Ermschwerd matching ref_schloss_ermsch.jpg: coursed-stone ground story w/ grand
        double Freitreppe staircase & arched portal, 2 overhanging black-slate 3D Fachwerk floors w/ crimson
        window frames & central 2-story projecting Erker bay oriel, steep dark-slate hip roof; PLUS 1:1
        Ev. Kirche Ermschwerd 33m choir tower + baroque slate spire & Werra cherry-valley Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave66_v300"
W56_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"
W46_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W56_TEX = os.path.join(W56_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W46_DIR, W36_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36
import build_kassel_wave46 as kw46

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
add_rich_town_house = kw36.add_rich_town_house
add_uv_cyl = kw46.add_uv_cyl
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "waldeck_freienhagen_stadttor":     (-23360.00,  -2860.00),
    "diemelstadt_wrexen_diemel":        (-28170.00, -28480.00),
    "borken_singlis_see_kirche":        ( -5665.00,  21640.00),
    "witzenhausen_ermschwerd_werra":    ( 29020.00, -11800.00),
}

# Signage Atlas UV Table (w66_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W66_UV = {
    "freienhagen_kir":    (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "wrexen_kirche":      (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":        (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "b7_a44_wrexen":      (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "singlis_kirche":     (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":        (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "schloss_ermsch":     (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "ermschwerd_kir":     (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "singliser_see_sign": (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
}


def add_w66_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W66_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def face(fd, rvec, mid, use_uv):
        c = center + fd * hd
        p0, p1 = c - rvec * hw - Z_UP * hh, c + rvec * hw - Z_UP * hh
        p2, p3 = c + rvec * hw + Z_UP * hh, c - rvec * hw + Z_UP * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mid)

    face(fn, rv, mat_atlas, True)
    face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    for sr in (-1.0, 1.0):
        ec = center + rv * (sr * hw)
        p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
        p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if sr > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for su in (-1.0, 1.0):
        ec = center + Z_UP * (su * hh)
        p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
        p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
        ab.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if su > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def export_w66_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT-W66] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w66_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("waldeck_slate", make_pbr_mat(f"{prefix}_WaldeckSlate", os.path.join(W56_TEX, "w56_waldeck_slate_wall.jpg"), rough_val=0.72, spec=0.28))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w66_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.94, 0.92), roughness=0.58, spec=0.24))
    reg("crimson", make_solid_mat(f"{prefix}_Crimson", (0.64, 0.14, 0.10), roughness=0.48, spec=0.30))
    reg("slate_beam", make_solid_mat(f"{prefix}_SlateBeam", (0.20, 0.23, 0.26), roughness=0.74, spec=0.20))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.91, 0.91, 0.89), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: waldeck_freienhagen_stadttor.glb (radius: 1900)
# ==============================================================================
def build_freienhagen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["waldeck_freienhagen_stadttor"], tg1)
    mats, M = build_w66_mats("FRH")
    ab = ArchBuilder()

    # 1:1 EV. STADTKIRCHE FREIENHAGEN @ exact HVBG (-23360.2, -2863.7, L=39.7, W=16.1, tot=36.6m, yaw_b=-176.0deg!)
    FCX, FCZ = -23360.2, -2863.7
    FY = tg1.height_at(FCX, FCZ)
    fyw = math.radians(-176.0)
    fu, fv = Vector((math.cos(fyw), math.sin(fyw), 0.0)), Vector((-math.sin(fyw), math.cos(fyw), 0.0))

    def fpt(lu, lv, lz):
        return fr.pt(FCX, FCZ, FY) + fu * lu + fv * lv + Z_UP * lz

    def fbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, fpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), fyw, mid, uv_sc)

    fbox(0.0, 0.0, -4.5, 1.0, 44.0, 24.0, M["pave"], 4.6)
    fbox(-4.0, 0.0, -4.5, 11.4, 28.0, 14.6, M["wehr_stone"], 3.2)
    add_hip_roof(ab, fpt(-4.0, 0.0, 0.0), fu, fv, 29.2, 15.8, 11.4, 19.2, M["slate"], ridge_ratio=0.68, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-16.0, -9.5, -3.0, +3.5, +9.0):
            fbox(bu, sv_s * 7.75, -4.0, 10.4, 0.98, 1.05, M["sand"], 2.4)
        for wu in (-12.8, -6.2, +0.2, +6.2):
            fbox(wu, sv_s * 7.36, 2.5, 9.6, 1.85, 0.28, M["sand"], 1.6)
            fbox(wu, sv_s * 7.44, 2.8, 9.3, 1.38, 0.18, M["glass_lt"], 1.4)
    # Fortified Waldeck Stone West Tower (+13.5m, 9.4x9.4m) + Octagonal Slate Cupola & Spire (37.2m)!
    ft = fpt(+13.5, 0.0, 0.0)
    fbox(+13.5, 0.0, -4.5, 20.2, 9.4, 9.4, M["wehr_stone"], 3.2)
    fbox(+13.5, 0.0, 20.0, 20.6, 10.0, 10.0, M["sand"], 2.6)
    for fd, off in [(fu, fu * 4.78), (-fu, -fu * 4.78), (fv, fv * 4.78), (-fv, -fv * 4.78)]:
        add_w66_sign(ab, ft + off + Z_UP * 17.4, fd, 2.2, 2.2, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, ft + Z_UP * 20.4, ft + Z_UP * 24.8, 4.7, 3.8, 8, M["waldeck_slate"], 2.6)
    add_uv_cyl(ab, ft + Z_UP * 24.7, ft + Z_UP * 37.2, 4.0, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(ft + Z_UP * 36.9, ft + Z_UP * 40.0, 0.09, 0.04, 6, M["gold"])
    add_w66_sign(ab, fpt(+0.25, -7.60, 1.85), -fv, 4.6, 1.20, "freienhagen_kir", M["atlas"], M["oak_dk"], 0.12)
    add_w66_sign(ab, fpt(+0.25, +7.60, 1.85), +fv, 4.6, 1.20, "freienhagen_kir", M["atlas"], M["oak_dk"], 0.12)

    hero_fw_fr = [
        (-23343.0, -2808.8, 19.5, 11.8,  +30.1, 9.6, 4.5, M["oak_dk"],  M["white"]),
        (-23349.4, -2756.6, 19.5, 11.8, -149.0, 9.6, 4.5, M["oak_red"], M["cream"]),
        (-23305.0, -2915.0, 19.5, 11.8, +119.0, 9.6, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-23297.4, -2827.1, 19.0, 11.6,  -65.8, 9.6, 3.8, M["oak_red"], M["white"]),
        (-23345.2, -2965.2, 19.5, 11.8, +128.1, 9.6, 4.3, M["oak_dk"],  M["ochre"]),
        (-23405.0, -2771.9, 19.0, 11.6, +116.6, 9.4, 4.6, M["oak_red"], M["waldeck_slate"]),
        (-23308.7, -2990.5, 19.5, 11.8, -148.3, 9.6, 4.4, M["oak_dk"],  M["cream"]),
        (-23268.6, -2933.8, 19.0, 11.6,  -60.6, 9.4, 3.8, M["oak_red"], M["white"]),
        (-23490.8, -2776.1, 19.0, 11.6, -155.7, 9.4, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-23489.7, -2726.4, 18.5, 11.4, +118.8, 8.6, 4.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_fr:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-23525.0 <= bcx <= -23200.0 and -3015.0 <= bcz <= -2710.0):
            continue
        if math.hypot(bcx - FCX, bcz - FCZ) < 28.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_fr):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[FRH] Built 1:1 Ev. Stadtkirche Freienhagen + 10 Waldeck Fachwerk/slate + {built} homes", flush=True)
    return export_w66_glb(ab, mats, "Waldeck_Freienhagen_Stadttor", "waldeck_freienhagen_stadttor")


# ==============================================================================
# SECTOR 2: diemelstadt_wrexen_diemel.glb (radius: 1900)
# ==============================================================================
def build_wrexen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["diemelstadt_wrexen_diemel"], tg2)
    mats, M = build_w66_mats("WRX")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE WREXEN @ exact HVBG (-28135.3, -28523.2, L=28.7, W=13.9, yaw_b=+31.3deg!)
    WCX, WCZ = -28135.3, -28523.2
    WY = tg2.height_at(WCX, WCZ)
    wyw = math.radians(+31.3)
    wu, wv = Vector((math.cos(wyw), math.sin(wyw), 0.0)), Vector((-math.sin(wyw), math.cos(wyw), 0.0))

    def wpt(lu, lv, lz):
        return fr.pt(WCX, WCZ, WY) + wu * lu + wv * lv + Z_UP * lz

    def wbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, wpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), wyw, mid, uv_sc)

    wbox(0.0, 0.0, -4.5, 1.0, 36.0, 20.0, M["pave"], 4.4)
    wbox(-2.5, 0.0, -4.5, 10.2, 22.0, 13.0, M["wehr_stone"], 3.2)
    add_gable_roof(ab, wpt(-2.5, 0.0, 0.0), wu, wv, 23.0, 14.0, 10.2, 17.0, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-11.5, -5.5, +0.5, +6.5):
            wbox(bu, sv_s * 6.95, -4.0, 9.2, 0.92, 0.95, M["sand"], 2.4)
        for wu_x in (-8.5, -2.5, +3.5):
            wbox(wu_x, sv_s * 6.56, 2.4, 8.6, 1.72, 0.26, M["sand"], 1.6)
            wbox(wu_x, sv_s * 6.64, 2.7, 8.3, 1.28, 0.18, M["glass_lt"], 1.4)
    wt = wpt(+10.5, 0.0, 0.0)
    wbox(+10.5, 0.0, -4.5, 17.8, 8.6, 8.6, M["wehr_stone"], 3.2)
    wbox(+10.5, 0.0, 17.6, 18.15, 9.2, 9.2, M["sand"], 2.6)
    for fd, off in [(wu, wu * 4.38), (-wu, -wu * 4.38), (wv, wv * 4.38), (-wv, -wv * 4.38)]:
        add_w66_sign(ab, wt + off + Z_UP * 15.0, fd, 2.0, 2.0, "clock_white", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, wt + Z_UP * 18.0, wt + Z_UP * 30.8, 4.25, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(wt + Z_UP * 30.5, wt + Z_UP * 33.6, 0.08, 0.04, 6, M["gold"])
    add_w66_sign(ab, wpt(-2.5, -6.82, 1.85), -wv, 4.2, 1.18, "wrexen_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w66_sign(ab, wpt(-2.5, +6.82, 1.85), +wv, 4.2, 1.18, "wrexen_kirche", M["atlas"], M["oak_dk"], 0.12)

    # Yellow/Blue A 44 / B 7 Diemelstadt-Wrexen Gateway Sign on clear verge (-28142, -28475)!
    a44 = fr.terrain_pt(-28142.0, -28475.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(a44 + Vector((su_s, 0.0, -1.0)), a44 + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w66_sign(ab, a44 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "b7_a44_wrexen", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_wx = [
        (-28172.0, -28490.4, 19.0, 11.6,  +36.8, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (-28110.3, -28409.5, 19.5, 11.8,  -75.5, 9.2, 4.2, M["oak_red"], M["cream"]),
        (-28057.7, -28402.7, 19.5, 11.8, +103.6, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (-28201.9, -28537.3, 19.0, 11.6, +114.1, 7.6, 4.6, M["oak_red"], M["white"]),
        (-28223.6, -28420.6, 19.0, 11.6, -138.3, 8.9, 3.8, M["oak_dk"],  M["cream"]),
        (-28197.4, -28383.8, 19.5, 11.8,  -37.2, 9.3, 3.8, M["oak_red"], M["white"]),
        (-28275.4, -28549.4, 19.0, 11.6, -165.9, 8.0, 4.6, M["oak_dk"],  M["ochre"]),
        (-28036.5, -28354.2, 18.5, 11.4,  +25.5, 8.4, 3.8, M["oak_red"], M["cream"]),
        (-28247.9, -28635.5, 18.5, 11.4, -159.0, 7.6, 4.6, M["oak_dk"],  M["white"]),
        (-28271.7, -28362.8, 18.5, 11.4,  -43.3, 7.4, 4.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wx:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"], M["bunt_sand"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-28330.0 <= bcx <= -28015.0 and -28640.0 <= bcz <= -28320.0):
            continue
        if math.hypot(bcx - WCX, bcz - WCZ) < 26.0 or math.hypot(bcx - (-28142.0), bcz - (-28475.0)) < 10.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_wx):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WRX] Built 1:1 Ev. Kirche Wrexen + A 44/B 7 sign + 10 Diemel Fachwerk + {built} homes", flush=True)
    return export_w66_glb(ab, mats, "Diemelstadt_Wrexen_Diemel", "diemelstadt_wrexen_diemel")


# ==============================================================================
# SECTOR 3: borken_singlis_see_kirche.glb (radius: 1800)
# ==============================================================================
def build_singlis(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["borken_singlis_see_kirche"], tg3)
    mats, M = build_w66_mats("SNG")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE SINGLIS @ exact HVBG (-5669.3, 21655.0, tot=21.3m, yaw_b=+12.6deg, ref_singlis.jpg!)
    # Rough-coursed reddish-brown quarry-stone fortified tower w/ octagonal dark-slate lantern + curved
    # Baroque onion cupola + bright red-clay gable nave!
    SCX, SCZ = -5669.3, 21655.0
    SY = tg3.height_at(SCX, SCZ)
    syw = math.radians(+12.6)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    sbox(0.0, 0.0, -4.5, 1.0, 30.0, 18.0, M["pave"], 4.2)
    sbox(-2.0, 0.0, -4.5, 8.8, 17.5, 11.4, M["bunt_sand"], 3.2)
    add_gable_roof(ab, spt(-2.0, 0.0, 0.0), su, sv, 18.5, 12.4, 8.8, 15.2, M["roof_red"], M["bunt_sand"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.5, -2.0, +2.5):
            sbox(wu, sv_s * 5.76, 2.2, 7.2, 1.55, 0.24, M["sand"], 1.6)
            sbox(wu, sv_s * 5.84, 2.5, 6.9, 1.15, 0.16, M["glass_lt"], 1.4)
    # Fortified Reddish Quarry-Stone Tower (+8.8m, 7.8x7.8m) -> Dark-Slate Octagonal Lantern & Onion Cupola (23.8m, ref_singlis.jpg!)
    st = spt(+8.8, 0.0, 0.0)
    sbox(+8.8, 0.0, -4.5, 14.8, 7.8, 7.8, M["bunt_sand"], 3.0)
    add_hip_roof(ab, st, su, sv, 8.6, 8.6, 14.7, 16.0, M["slate"], ridge_ratio=0.1, uv_s=2.4)
    add_uv_cyl(ab, st + Z_UP * 15.6, st + Z_UP * 19.2, 2.45, 2.35, 8, M["slate"], 2.4)
    for fd, off in [(su, su * 2.45), (-su, -su * 2.45), (sv, sv * 2.45), (-sv, -sv * 2.45)]:
        add_w66_sign(ab, st + off + Z_UP * 17.4, fd, 1.35, 1.35, "clock_black", M["atlas"], M["dark"], 0.10)
    # Iconic curved Hessian Baroque onion cupola (Zwiebelhaube -> taper -> spire!)
    add_uv_cyl(ab, st + Z_UP * 19.1, st + Z_UP * 20.5, 2.35, 3.05, 8, M["slate"], 2.4)
    add_uv_cyl(ab, st + Z_UP * 20.4, st + Z_UP * 21.7, 3.05, 1.85, 8, M["slate"], 2.4)
    add_uv_cyl(ab, st + Z_UP * 21.6, st + Z_UP * 24.4, 1.90, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(st + Z_UP * 24.2, st + Z_UP * 26.8, 0.07, 0.03, 6, M["gold"])
    add_w66_sign(ab, spt(-2.0, -5.98, 1.65), -sv, 4.2, 1.15, "singlis_kirche", M["atlas"], M["oak_dk"], 0.10)
    add_w66_sign(ab, spt(-2.0, +5.98, 1.65), +sv, 4.2, 1.15, "singlis_kirche", M["atlas"], M["oak_dk"], 0.10)

    # Blue "SINGLISER SEE * BORKEN" lakeside parkway sign on clear east verge (-5585, 21615)!
    lk = fr.terrain_pt(-5585.0, 21615.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(lk + Vector((su_s, 0.0, -1.0)), lk + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w66_sign(ab, lk + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "singliser_see_sign", M["atlas"], M["galv"], 0.08, double_sided=True)

    # Grand 3-story dark-oak white-plaster Hessian Fachwerk manor (ref_singlis.jpg foreground!) + 9 Schwalm-Eder Fachwerk!
    hero_fw_sg = [
        (-5643.6, 21670.3, 21.0, 12.2,  -79.4, 10.6, 4.8, M["oak_dk"],  M["white"]),
        (-5666.8, 21721.5, 19.5, 11.8, +134.8,  9.6, 3.8, M["oak_red"], M["cream"]),
        (-5629.2, 21588.7, 19.5, 11.8,  -79.1,  9.4, 4.6, M["oak_dk"],  M["ochre"]),
        (-5593.4, 21551.3, 19.5, 11.8, +104.1,  9.6, 4.6, M["oak_red"], M["white"]),
        (-5741.9, 21559.3, 19.0, 11.6,  +28.6,  8.8, 3.8, M["oak_dk"],  M["cream"]),
        (-5733.3, 21653.2, 19.0, 11.6,  -12.6,  8.6, 3.8, M["oak_red"], M["white"]),
        (-5676.8, 21523.1, 19.0, 11.6, +115.5,  8.8, 4.2, M["oak_dk"],  M["ochre"]),
        (-5789.6, 21549.4, 19.0, 11.6,  -69.3,  8.4, 4.2, M["oak_red"], M["cream"]),
        (-5619.7, 21757.4, 19.0, 11.6, -173.6,  8.2, 4.0, M["oak_dk"],  M["white"]),
        (-5787.9, 21600.2, 18.5, 11.4,  +27.5,  8.9, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sg:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-5815.0 <= bcx <= -5515.0 and 21495.0 <= bcz <= 21785.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 23.0 or math.hypot(bcx - (-5585.0), bcz - 21615.0) < 10.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_sg):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SNG] Built 1:1 Ev. Kirche Singlis + Singliser See sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w66_glb(ab, mats, "Borken_Singlis_See_Kirche", "borken_singlis_see_kirche")


# ==============================================================================
# SECTOR 4: witzenhausen_ermschwerd_werra.glb (radius: 1900)
# ==============================================================================
def build_ermschwerd(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["witzenhausen_ermschwerd_werra"], tg4)
    mats, M = build_w66_mats("ERM")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1592 SCHLOSS ERMSCHWERD (Rittergut @ exact HVBG 29114.2, -11731.9, yaw_b=+31.8deg!)
    #    EXACT MATCH TO ref_schloss_ermsch.jpg:
    #    - Massive coursed quarry-stone ground story w/ symmetrical double Freitreppe stone staircase & arched portal
    #    - 2 monumental overhanging floors of black/dark-slate 3D Fachwerk w/ bright white plaster & crimson window frames!
    #    - Signature central 2-story projecting Bay Oriel (Erker) crowned by hipped dark-slate rooflet!
    #    - Steep dark charcoal-slate hipped roof!
    # ------------------------------------------------------------------
    MCX, MCZ = 29114.2, -11731.9
    MY = max(tg4.height_at(MCX + dx, MCZ + dz) for dx in (-16.0, 0.0, 16.0) for dz in (-9.0, 0.0, 9.0)) + 0.20
    myw = math.radians(+31.8)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # Massive dressed quarry-stone ground story (34.0 x 14.0m, -5.8..4.8m) + stepped double Freitreppe staircase (-mv!)
    mbox(0.0, 0.0, -5.8, 4.8, 34.0, 14.0, M["wehr_stone"], 3.0)
    # Central landing platform + stepped left/right stone flights + wrought-iron balustrades (ref_schloss_ermsch.jpg!)
    mbox(0.0, -8.3, -4.5, 2.4, 5.4, 2.7, M["sand"], 2.4)         # Central stone landing
    mbox(0.0, -9.55, 2.4, 3.25, 5.4, 0.24, M["sand"], 2.0)       # Front landing parapet
    for side in (-1.0, 1.0):
        for st_i in range(6):
            sz_top = 0.40 + st_i * 0.34
            su_pos = side * (6.2 - st_i * 0.62)
            mbox(su_pos, -8.3, -4.2, sz_top, 0.66, 2.3, M["sand"], 2.0)
        # Dark wrought-iron stair handrail posts & sloped bar
        ab.add_cyl(mpt(side * 6.4, -9.35, 0.35), mpt(side * 6.4, -9.35, 1.35), 0.05, 0.05, 6, M["dark"])
        ab.add_cyl(mpt(side * 2.7, -9.35, 2.35), mpt(side * 2.7, -9.35, 3.30), 0.05, 0.05, 6, M["dark"])
        ab.add_cyl(mpt(side * 6.4, -9.35, 1.30), mpt(side * 2.7, -9.35, 3.25), 0.045, 0.045, 6, M["dark"])
    # Arched limestone surround + recessed dark-oak manor portal
    mbox(0.0, -7.06, 2.35, 4.65, 2.7, 0.34, M["sand"], 1.8)
    mbox(0.0, -7.14, 2.40, 4.45, 2.1, 0.26, M["oak_dk"], 1.4)
    # Crimson-framed paired ground-floor stone windows!
    for wu in (-12.5, -7.5, +7.5, +12.5):
        for sv_s in (-1.0, 1.0):
            mbox(wu, sv_s * 7.06, 1.9, 3.95, 2.1, 0.24, M["crimson"], 1.4)
            mbox(wu, sv_s * 7.12, 2.1, 3.75, 1.65, 0.16, M["glass_lt"], 1.4)
    # 2 Overhanging Black-Slate 3D Fachwerk Upper Stories (4.8..8.4m & 8.4..12.0m) w/ crimson window frames!
    for (z0, z1, ov) in ((4.8, 8.4, 0.30), (8.4, 12.0, 0.62)):
        dl, dw = 34.0 + ov * 2, 14.0 + ov * 2
        mbox(0.0, 0.0, z0, z1, dl, dw, M["white"], 3.4)
        mbox(0.0, 0.0, z0, z0 + 0.30, dl + 0.18, dw + 0.18, M["slate_beam"], 2.0)
        mbox(0.0, 0.0, z0 + 1.05, z0 + 1.25, dl + 0.14, dw + 0.14, M["slate_beam"], 2.0)  # Sill band
        for sv_s in (-1.0, 1.0):
            fy = sv_s * (dw * 0.5 + 0.06)
            for wu in (-13.5, -10.5, -7.5, -4.5, +4.5, +7.5, +10.5, +13.5):
                mbox(wu, fy, z0 + 1.2, z1 - 0.55, 1.65, 0.20, M["crimson"], 1.4)
                mbox(wu, fy + sv_s * 0.05, z0 + 1.35, z1 - 0.70, 1.30, 0.14, M["glass_lt"], 1.4)
                mbox(wu + 1.5, fy, z0, z1, 0.24, 0.22, M["slate_beam"], 1.6)
    # ICONIC CENTRAL 2-STORY PROJECTING BAY ORIEL (Erker @ lu=0, -mv side, ref_schloss_ermsch.jpg!)
    mbox(0.0, -8.35, 4.8, 12.4, 5.6, 2.4, M["white"], 3.0)
    for ez0, ez1 in ((4.8, 8.4), (8.4, 12.0)):
        mbox(0.0, -8.35, ez0, ez0 + 0.30, 5.8, 2.6, M["slate_beam"], 1.8)
        for eu_w in (-1.6, 0.0, +1.6):
            mbox(eu_w, -9.60, ez0 + 1.15, ez1 - 0.55, 1.15, 0.18, M["crimson"], 1.4)
            mbox(eu_w, -9.65, ez0 + 1.30, ez1 - 0.70, 0.85, 0.12, M["glass_lt"], 1.4)
    add_hip_roof(ab, mpt(0.0, -8.35, 0.0), mu, mv, 6.4, 3.2, 12.3, 14.2, M["slate"], ridge_ratio=0.5, uv_s=2.4)
    # Massive Steep Dark Charcoal-Slate Hipped Roof (12.0..21.6m) + 3 Dormer Windows (Gauben) + Twin Stone Chimneys!
    add_hip_roof(ab, mpt(0.0, 0.0, 0.0), mu, mv, 36.2, 16.4, 12.0, 21.6, M["slate"], ridge_ratio=0.72, uv_s=3.4)
    for du in (-10.0, 0.0, +10.0):
        mbox(du, -4.8, 14.0, 16.3, 2.3, 2.8, M["white"], 2.4)
        mbox(du, -6.22, 14.3, 15.9, 1.35, 0.18, M["crimson"], 1.4)
        mbox(du, -6.27, 14.45, 15.75, 1.05, 0.12, M["glass_lt"], 1.4)
        add_hip_roof(ab, mpt(du, -4.8, 0.0), mu, mv, 2.8, 3.3, 16.25, 17.4, M["slate"], ridge_ratio=0.45, uv_s=2.0)
    for cu in (-8.5, +8.5):
        mbox(cu, +0.4, 18.0, 23.0, 1.1, 1.1, M["wehr_stone"], 2.2)
    add_w66_sign(ab, mpt(0.0, -9.72, 1.35), -mv, 4.8, 1.15, "schloss_ermsch", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # 2. 1:1 EV. KIRCHE ERMSCHWERD @ exact HVBG (29025.8, -11834.9, tot=32.7m, yaw_b=+27.8deg!)
    # ------------------------------------------------------------------
    KCX, KCZ = 29025.8, -11834.9
    KY = tg4.height_at(KCX, KCZ)
    kyw = math.radians(+27.8)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -4.5, 1.0, 32.0, 20.0, M["pave"], 4.4)
    kbox(-2.5, 0.0, -4.5, 10.6, 20.0, 12.8, M["wehr_stone"], 3.2)
    add_hip_roof(ab, kpt(-2.5, 0.0, 0.0), ku, kv, 21.2, 13.8, 10.6, 17.8, M["roof_red"], ridge_ratio=0.62, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.0, -2.5, +3.0):
            kbox(wu, sv_s * 6.46, 2.4, 8.8, 1.75, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 6.54, 2.7, 8.5, 1.30, 0.18, M["glass_lt"], 1.4)
    kt = kpt(+10.0, 0.0, 0.0)
    kbox(+10.0, 0.0, -4.5, 19.8, 8.6, 8.6, M["wehr_stone"], 3.2)
    kbox(+10.0, 0.0, 19.6, 20.15, 9.2, 9.2, M["sand"], 2.6)
    for fd, off in [(ku, ku * 4.38), (-ku, -ku * 4.38), (kv, kv * 4.38), (-kv, -kv * 4.38)]:
        add_w66_sign(ab, kt + off + Z_UP * 16.8, fd, 2.0, 2.0, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, kt + Z_UP * 20.0, kt + Z_UP * 24.4, 4.5, 3.0, 8, M["slate"], 2.6)
    add_uv_cyl(ab, kt + Z_UP * 24.3, kt + Z_UP * 27.8, 2.6, 2.4, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 27.7, kt + Z_UP * 33.4, 2.8, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(kt + Z_UP * 33.1, kt + Z_UP * 36.2, 0.08, 0.04, 6, M["gold"])
    add_w66_sign(ab, kpt(-2.5, -6.72, 1.85), -kv, 4.2, 1.18, "ermschwerd_kir", M["atlas"], M["oak_dk"], 0.12)
    add_w66_sign(ab, kpt(-2.5, +6.72, 1.85), +kv, 4.2, 1.18, "ermschwerd_kir", M["atlas"], M["oak_dk"], 0.12)

    # 10 Werra Cherry-Valley Overhanging 3D Fachwerk Houses + rich HVBG Ermschwerd homes!
    hero_fw_er = [
        (29071.3, -11748.2, 19.5, 11.8,  -11.3, 9.6, 3.8, M["oak_dk"],  M["white"]),
        (29082.3, -11861.2, 19.5, 11.8,  +32.7, 9.6, 3.9, M["oak_red"], M["cream"]),
        (29012.1, -11881.3, 19.5, 11.8, -135.1, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (29008.3, -11912.2, 19.5, 11.8,  -56.9, 9.6, 4.2, M["oak_red"], M["white"]),
        (28949.9, -11789.3, 19.0, 11.6,  +28.5, 7.6, 3.8, M["oak_dk"],  M["cream"]),
        (28937.0, -11710.3, 19.5, 11.8, -136.1, 9.5, 3.8, M["oak_red"], M["white"]),
        (28901.5, -11763.8, 19.5, 11.8, +113.4, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (29102.7, -11663.3, 19.5, 11.8,  +17.1, 9.6, 3.8, M["oak_red"], M["cream"]),
        (29143.0, -11684.0, 19.0, 11.6,  +17.1, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (29053.6, -11897.5, 19.0, 11.6,  +51.2, 8.4, 3.9, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_er:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (28840.0 <= bcx <= 29185.0 and -11955.0 <= bcz <= -11650.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - MCX, bcz - MCZ) < 30.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_er):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ERM] Built 1:1 1592 Schloss Ermschwerd (Erker + double Freitreppe!) + Ev. Kirche + 10 Fachwerk + {built} homes", flush=True)
    return export_w66_glb(ab, mats, "Witzenhausen_Ermschwerd_Werra", "witzenhausen_ermschwerd_werra")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave66_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_freienhagen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wrexen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_singlis.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_ermschwerd.json"))

    results = {}
    results["waldeck_freienhagen_stadttor"]  = build_freienhagen(scene["freienhagen"], tg1)
    results["diemelstadt_wrexen_diemel"]     = build_wrexen(scene["wrexen"], tg2)
    results["borken_singlis_see_kirche"]     = build_singlis(scene["singlis"], tg3)
    results["witzenhausen_ermschwerd_werra"] = build_ermschwerd(scene["ermschwerd"], tg4)

    print("\n=== WAVE 66 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

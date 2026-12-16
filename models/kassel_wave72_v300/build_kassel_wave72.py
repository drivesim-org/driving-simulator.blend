#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 72 --
Lichtenfels-Sachsenberg, Frankenberg-Viermuenden (10th-c. Petrikirche!), Frankenau-Altenlotheim
(Nationalpark Kellerwald) & Koerle-Empfershausen (1772 Fulda Valley Church!):
  1. lichtenfels_sachsenberg_altstadt.glb (radius: 2200)
       (1:1 Ev. Stadtkirche Sachsenberg 38m Waldeck Gothic dark-slate spire w/ 4 corner turrets +
        hero 1892 Rathaus Sachsenberg + 10 Waldeck slate/Fachwerk + HVBG medieval hilltop town!)
  2. frankenberg_viermuenden_petrikirche.glb (radius: 2000)
       (1:1 10th-c. Romanesque Petrikirche Viermuenden matching ref_viermuenden_petri.jpg: windowless
        early-Romanesque sandstone tower + 1780 grey-slate octagonal belfry & Welsche Haube dome +
        1770 stone-lower / dark-reddish Fachwerk upper nave w/ twin blue-green doors + Herrenhaus + Fachwerk!)
  3. frankenau_altenlotheim_kellerwald.glb (radius: 2000)
       (1:1 1756/1850 Ev. Kirche Altenlotheim: Quernstkirche stone base + plastered timber upper nave +
        3-sided east choir + 1756 tower w/ octagonal slate Haube + Laterne + Nationalpark Kellerwald sign!)
  4. koerle_empfershausen_fuldatal.glb (radius: 1900)
       (1:1 1772 Ev. Kirche Empfershausen: sandstone plinth + overhanging 3D Fachwerk church nave +
        red-clay hipped roof + tall octagonal dark-slate Dachreiter w/ Baroque onion cupola + Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave72_v300"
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
    "lichtenfels_sachsenberg_altstadt":      (-42920.00,  14155.00),
    "frankenberg_viermuenden_petrikirche":   (-40030.00,  16835.00),
    "frankenau_altenlotheim_kellerwald":     (-33890.00,  13775.00),
    "koerle_empfershausen_fuldatal":         ( 10150.00,   8220.00),
}

# Signage Atlas UV Table (w72_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W72_UV = {
    "sachsenberg_kir": (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "sachsenberg_rat": (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":     (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "petrikirche_vier":(4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "herrenhaus_vier": (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":     (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "altenlotheim_kir":(4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "empfers_kir":     (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "kellerwald_sign": (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
}


def add_w72_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W72_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    ab.add_quad(
        center + fn * hd - rv * hw - Z_UP * hh,
        center + fn * hd + rv * hw - Z_UP * hh,
        center + fn * hd + rv * hw + Z_UP * hh,
        center + fn * hd - rv * hw + Z_UP * hh,
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas,
    )
    if double_sided:
        ab.add_quad(
            center - fn * hd + rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw + Z_UP * hh,
            center - fn * hd + rv * hw + Z_UP * hh,
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas,
        )
    else:
        ab.add_quad(
            center - fn * hd + rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw + Z_UP * hh,
            center - fn * hd + rv * hw + Z_UP * hh,
            [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back,
        )
    for p0, p1, p2, p3 in [
        (center - fn * hd - rv * hw + Z_UP * hh, center - fn * hd + rv * hw + Z_UP * hh,
         center + fn * hd + rv * hw + Z_UP * hh, center + fn * hd - rv * hw + Z_UP * hh),
        (center + fn * hd - rv * hw - Z_UP * hh, center + fn * hd + rv * hw - Z_UP * hh,
         center - fn * hd + rv * hw - Z_UP * hh, center - fn * hd - rv * hw - Z_UP * hh),
        (center - fn * hd - rv * hw - Z_UP * hh, center - fn * hd - rv * hw + Z_UP * hh,
         center + fn * hd - rv * hw + Z_UP * hh, center + fn * hd - rv * hw - Z_UP * hh),
        (center + fn * hd + rv * hw - Z_UP * hh, center + fn * hd + rv * hw + Z_UP * hh,
         center - fn * hd + rv * hw + Z_UP * hh, center - fn * hd + rv * hw - Z_UP * hh),
    ]:
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def build_w72_mats(tag="W72"):
    mats, M = [], {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    add("waldeck_slate", make_pbr_mat(f"{tag}_WaldeckSlate", os.path.join(W56_TEX, "w56_waldeck_slate_wall.jpg"), rough_val=0.72, spec=0.28))
    add("bunt_sand",     make_pbr_mat(f"{tag}_BuntSand",     os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    add("pave",          make_pbr_mat(f"{tag}_Pave",         os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    add("sand",          make_pbr_mat(f"{tag}_Sand",         os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    add("wehr_stone",    make_pbr_mat(f"{tag}_WehrStone",    os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    add("roof_red",      make_pbr_mat(f"{tag}_RoofRed",      os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    add("slate",         make_pbr_mat(f"{tag}_Slate",        os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    add("atlas",         make_pbr_mat(f"{tag}_SignAtlas",    os.path.join(TEX_DIR, "w72_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",         make_pbr_mat(f"{tag}_Cream",        os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",         make_pbr_mat(f"{tag}_Ochre",        os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",         make_pbr_mat(f"{tag}_Terra",        os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",        make_pbr_mat(f"{tag}_Plinth",       os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",         make_solid_mat(f"{tag}_White",       (0.94, 0.94, 0.92), roughness=0.58, spec=0.24))
    add("door_teal",     make_solid_mat(f"{tag}_DoorTeal",    (0.32, 0.45, 0.46), roughness=0.62, spec=0.22))
    add("slate_lt",      make_solid_mat(f"{tag}_SlateLt",     (0.38, 0.41, 0.44), roughness=0.64, spec=0.28))
    add("oak_dk",        make_solid_mat(f"{tag}_OakDk",       (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",       make_solid_mat(f"{tag}_OakRed",      (0.42, 0.15, 0.10), roughness=0.78, spec=0.16))
    add("frame_w",       make_solid_mat(f"{tag}_FrameW",      (0.92, 0.92, 0.90), roughness=0.46, spec=0.30))
    add("sill",          make_solid_mat(f"{tag}_Sill",        (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    add("gold",          make_solid_mat(f"{tag}_Gold",        (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",          make_solid_mat(f"{tag}_Galv",        (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",          make_solid_mat(f"{tag}_Dark",        (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",         make_solid_mat(f"{tag}_Glass",       (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",      make_solid_mat(f"{tag}_GlassLt",     (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    add("shutter_grn",   make_solid_mat(f"{tag}_ShutterGrn",  (0.14, 0.32, 0.18), roughness=0.62, spec=0.22))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w72_glb(ab, mats, name, stem):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_BLEND, f"{stem}.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_glb = os.path.join(OUT_GAME, f"{stem}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(out_glb) / 1024.0
    print(f"[EXPORT-W72] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: lichtenfels_sachsenberg_altstadt.glb (radius: 2200)
# ==============================================================================
def build_sachsenberg(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["lichtenfels_sachsenberg_altstadt"], tg1)
    mats, M = build_w72_mats("SAC")
    ab = ArchBuilder()

    # 1:1 EV. STADTKIRCHE SACHSENBERG @ exact HVBG (-42957.8, 14147.9, L=32.1, W=15.1, tot=37.5m, yaw_b=-8.6deg!)
    # Historic medieval Waldeck hilltop Gothic church crowning the western crest of Sachsenberg:
    # - Fortified stone hall nave w/ stepped buttresses, pointed Gothic lancets & steep Waldeck dark-slate roof
    # - Massive 38m square fortified stone west tower + Waldeck octagonal dark-slate spire w/ 4 corner turrets!
    SCX, SCZ = -42957.8, 14147.9
    SY = max(tg1.height_at(SCX + dx, SCZ + dz) for dx in (-14.0, 0.0, 14.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    syw = math.radians(-8.6)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    sbox(0.0, 0.0, -6.5, 1.1, 38.0, 22.0, M["pave"], 4.6)
    sbox(-2.5, 0.0, -6.5, 11.2, 23.4, 14.0, M["wehr_stone"], 3.2)
    add_hip_roof(ab, spt(-2.5, 0.0, 0.0), su, sv, 24.6, 15.2, 11.2, 19.2, M["slate"], ridge_ratio=0.72, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-12.8, -6.2, +0.4, +7.0):
            sbox(bu, sv_s * 7.45, -5.5, 10.2, 1.15, 1.15, M["sand"], 2.4)
        for wu in (-9.5, -2.9, +3.7):
            sbox(wu, sv_s * 7.06, 2.5, 9.6, 1.95, 0.28, M["sand"], 1.6)
            sbox(wu, sv_s * 7.14, 2.8, 9.2, 1.45, 0.18, M["glass_lt"], 1.4)
    st = spt(+11.8, 0.0, 0.0)
    sbox(+11.8, 0.0, -6.5, 22.2, 9.0, 9.0, M["wehr_stone"], 3.2)
    sbox(+11.8, 0.0, 22.0, 22.6, 9.6, 9.6, M["sand"], 2.6)
    for fd, off in [(su, su * 4.58), (-su, -su * 4.58), (sv, sv * 4.58), (-sv, -sv * 4.58)]:
        add_w72_sign(ab, st + off + Z_UP * 18.8, fd, 2.1, 2.1, "clock_black", M["atlas"], M["dark"], 0.12)
    # Waldeck Stepped Octagonal Slate Spire + 4 Corner Slate Turrets (Ecktuerme!)
    add_uv_cyl(ab, st + Z_UP * 22.4, st + Z_UP * 27.6, 4.7, 3.3, 8, M["slate"], 2.6)
    add_uv_cyl(ab, st + Z_UP * 27.5, st + Z_UP * 37.6, 3.4, 0.16, 8, M["slate"], 2.6)
    for cu in (-1.0, 1.0):
        for cv in (-1.0, 1.0):
            ct = spt(+11.8 + cu * 4.1, cv * 4.1, 0.0)
            add_uv_cyl(ab, ct + Z_UP * 22.4, ct + Z_UP * 25.0, 0.95, 0.95, 6, M["slate"], 2.0)
            add_uv_cyl(ab, ct + Z_UP * 24.9, ct + Z_UP * 28.4, 1.05, 0.08, 6, M["slate"], 2.0)
    ab.add_cyl(st + Z_UP * 37.4, st + Z_UP * 40.6, 0.08, 0.04, 6, M["gold"])
    add_w72_sign(ab, spt(-2.9, -7.28, 1.85), -sv, 4.4, 1.15, "sachsenberg_kir", M["atlas"], M["oak_dk"], 0.12)
    add_w72_sign(ab, spt(-2.9, +7.28, 1.85), +sv, 4.4, 1.15, "sachsenberg_kir", M["atlas"], M["oak_dk"], 0.12)

    # HERO 1892 RATHAUS SACHSENBERG @ (-42904.1, 14184.9, L=16.2, W=11.8, yaw_b=+1.3deg!)
    RCX, RCZ = -42904.1, 14184.9
    RY = tg1.height_at(RCX, RCZ)
    ryw = math.radians(+1.3)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RCX, RCZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    rbox(0.0, 0.0, -4.5, 2.6, 16.6, 11.4, M["bunt_sand"], 2.8)
    rbox(0.0, 0.0, 2.6, 9.2, 17.0, 11.8, M["cream"], 3.4)
    add_gable_roof(ab, rpt(0.0, 0.0, 0.0), ru, rv, 18.0, 12.8, 9.2, 15.2, M["slate"], M["cream"], uv_s=3.2)
    # Historic Rathaus slate ridge clock turret (homage to the famous 1585/1892 Sachsenberg Rathaus!)
    add_uv_cyl(ab, rpt(0.0, 0.0, 13.5), rpt(0.0, 0.0, 17.6), 1.55, 1.45, 8, M["slate"], 2.2)
    add_uv_cyl(ab, rpt(0.0, 0.0, 17.5), rpt(0.0, 0.0, 20.6), 1.70, 0.10, 8, M["slate"], 2.2)
    ab.add_cyl(rpt(0.0, 0.0, 20.4), rpt(0.0, 0.0, 22.4), 0.06, 0.03, 6, M["gold"])
    for sv_s in (-1.0, 1.0):
        for wu in (-5.5, -1.8, +1.8, +5.5):
            for wz0 in (3.2, 6.1):
                rbox(wu, sv_s * 5.95, wz0, wz0 + 1.8, 1.35, 0.22, M["frame_w"], 1.4)
                rbox(wu, sv_s * 6.02, wz0 + 0.15, wz0 + 1.65, 1.05, 0.14, M["glass_lt"], 1.4)
    add_w72_sign(ab, rpt(0.0, -6.12, 2.45), -rv, 4.0, 1.10, "sachsenberg_rat", M["atlas"], M["dark"], 0.10)
    add_w72_sign(ab, rpt(0.0, +6.12, 2.45), +rv, 4.0, 1.10, "sachsenberg_rat", M["atlas"], M["dark"], 0.10)

    # 9 Waldeck Slate-Clad & Overhanging 3D Fachwerk Houses + rich HVBG Sachsenberg Altstadt!
    hero_fw_sb = [
        (-42998.8, 14168.6, 19.5, 11.6,  +76.5, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (-42956.3, 14200.4, 15.8,  9.6,  +92.4, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-42900.8, 14153.2, 17.5,  9.8,  +87.0, 8.4, 4.4, M["oak_dk"],  M["waldeck_slate"]),
        (-42923.1, 14202.3, 17.5,  9.8,  -83.9, 9.2, 4.4, M["oak_red"], M["white"]),
        (-42890.2, 14122.7, 19.5,  9.8, -165.9, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-42983.7, 14218.4, 18.1,  9.8,   +4.0, 9.2, 3.8, M["oak_red"], M["waldeck_slate"]),
        (-42884.2, 14168.3, 18.8,  9.8, -171.5, 9.0, 3.8, M["oak_dk"],  M["cream"]),
        (-42937.8, 14068.7, 16.7,  9.8, -177.4, 9.0, 3.8, M["oak_red"], M["white"]),
        (-42959.0, 14240.5, 16.2,  9.8, +103.5, 9.2, 3.8, M["oak_dk"],  M["waldeck_slate"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sb:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-43060.0 <= bcx <= -42740.0 and 14000.0 <= bcz <= 14300.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 26.0 or math.hypot(bcx - RCX, bcz - RCZ) < 16.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_sb):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SAC] Built 1:1 Stadtkirche Sachsenberg (38m Waldeck spire) + Rathaus + 9 Fachwerk/slate + {built} homes", flush=True)
    return export_w72_glb(ab, mats, "Lichtenfels_Sachsenberg_Altstadt", "lichtenfels_sachsenberg_altstadt")


# ==============================================================================
# SECTOR 2: frankenberg_viermuenden_petrikirche.glb (radius: 2000)
# ==============================================================================
def build_viermuenden(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frankenberg_viermuenden_petrikirche"], tg2)
    mats, M = build_w72_mats("VRM")
    ab = ArchBuilder()

    # 1:1 10TH-C. ROMANESQUE PETRIKIRCHE VIERMUENDEN @ exact HVBG (-40059.8, 16828.9, yaw_b=+17.1deg!)
    # EXACT MATCH TO ref_viermuenden_petri.jpg:
    # - Massive windowless early-Romanesque warm ochre-sandstone west tower (9th/10th c.)
    # - 1780 grey-slate octagonal belfry w/ paired dark arched wooden sound louvers + curved Baroque Welsche Haube!
    # - 1770 Nave: warm rubble/ochre sandstone ground story w/ 3 red-sandstone-framed square paned windows &
    #   2 signature pale blue-green arched wooden church doors -> dark timber 1770 fascia beam -> overhanging
    #   reddish-brown 3D Fachwerk upper gallery story w/ 3 white-framed square windows & X corner braces!
    PCX, PCZ = -40059.8, 16828.9
    PY = max(tg2.height_at(PCX + dx, PCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    pyw = math.radians(+17.1)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PCX, PCZ, PY) + pu * lu + pv * lv + Z_UP * lz

    def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), pyw, mid, uv_sc)

    pbox(0.0, 0.0, -5.0, 0.85, 32.0, 18.0, M["pave"], 4.4)
    # 1770 Nave: warm ochre-sandstone lower story (-5.0..5.6m) + overhanging 1770 reddish-brown Fachwerk upper gallery (5.6..9.4m)!
    pbox(+2.8, 0.0, -5.0, 5.6, 18.6, 10.2, M["sand"], 3.0)
    pbox(+2.8, 0.0, 5.55, 5.95, 19.0, 10.6, M["oak_red"], 2.0)   # 1770 inscription fascia beam!
    pbox(+2.8, 0.0, 5.95, 9.4, 18.9, 10.5, M["ochre"], 3.4)      # Overhanging plastered Fachwerk gallery
    pbox(+2.8, 0.0, 9.15, 9.48, 19.1, 10.7, M["oak_red"], 2.0)   # Eave beam
    pbox(+2.8, 0.0, 7.55, 7.80, 19.05, 10.65, M["oak_red"], 2.0) # Mid rail
    for sv_s in (-1.0, 1.0):
        # 3 Red-sandstone framed lower square windows + 2 pale blue-green arched wooden church doors (ref_viermuenden_petri.jpg!)
        for wu in (-2.6, +2.8, +8.2):
            pbox(wu, sv_s * 5.16, 2.3, 4.6, 2.05, 0.26, M["bunt_sand"], 1.6)
            pbox(wu, sv_s * 5.22, 2.55, 4.35, 1.55, 0.18, M["glass_lt"], 1.4)
            pbox(wu, sv_s * 5.25, 2.55, 4.35, 0.10, 0.22, M["frame_w"], 1.2)
            pbox(wu, sv_s * 5.25, 3.40, 3.50, 1.55, 0.22, M["frame_w"], 1.2)
        for du in (-5.25, +10.6):
            pbox(du, sv_s * 5.16, 0.8, 3.35, 1.70, 0.28, M["bunt_sand"], 1.6)
            pbox(du, sv_s * 5.22, 0.85, 3.10, 1.20, 0.20, M["door_teal"], 1.4)
        # 1770 Reddish-brown 3D Fachwerk upper gallery posts & 3 crisp white-framed square windows!
        for post_u in (-6.4, -4.4, -2.0, +0.4, +2.8, +5.2, +7.6, +10.0, +11.9):
            pbox(post_u, sv_s * 5.32, 5.95, 9.4, 0.24, 0.22, M["oak_red"], 1.6)
        for wu in (-3.2, +2.8, +8.8):
            pbox(wu, sv_s * 5.34, 6.75, 8.85, 1.55, 0.22, M["frame_w"], 1.4)
            pbox(wu, sv_s * 5.40, 6.95, 8.65, 1.15, 0.14, M["glass_lt"], 1.4)
    add_gable_roof(ab, ppt(+2.8, 0.0, 0.0), pu, pv, 19.8, 11.4, 9.4, 14.8, M["roof_red"], M["sand"], uv_s=3.2)

    # 10TH-C. EARLY-ROMANESQUE WINDOWLESS WEST TOWER (-9.6m, 7.6 x 7.6m) + 1780 GREY-SLATE BELFRY & WELSCHE HAUBE!
    pt = ppt(-9.6, 0.0, 0.0)
    pbox(-9.6, 0.0, -5.0, 12.6, 7.6, 7.6, M["sand"], 3.0)
    pbox(-9.6, 0.0, 12.4, 12.85, 8.1, 8.1, M["bunt_sand"], 2.4)
    # 1780 Grey-slate octagonal belfry solidly seated into tower top + paired dark sound louvers + Welsche Haube dome!
    add_uv_cyl(ab, pt + Z_UP * 12.2, pt + Z_UP * 17.6, 3.75, 3.55, 8, M["slate_lt"], 2.6)
    for fd, off in [(pu, pu * 3.50), (-pu, -pu * 3.50), (pv, pv * 3.50), (-pv, -pv * 3.50)]:
        # Paired dark sound-louver shutters matching ref_viermuenden_petri.jpg!
        rv_l = Z_UP.cross(fd).normalized()
        for s_l in (-0.65, +0.65):
            add_uv_box(ab, pt + off + rv_l * s_l + Z_UP * 15.8, Vector((0.30, 0.85, 1.75)),
                       math.atan2(fd.y, fd.x), M["dark"], 1.4)
    # Curved Baroque Welsche Haube bell dome (17.5..22.8m) + iron weathervane!
    add_uv_cyl(ab, pt + Z_UP * 17.4, pt + Z_UP * 19.0, 3.70, 2.90, 8, M["slate"], 2.4)
    add_uv_cyl(ab, pt + Z_UP * 18.9, pt + Z_UP * 20.6, 2.90, 1.95, 8, M["slate"], 2.4)
    add_uv_cyl(ab, pt + Z_UP * 20.5, pt + Z_UP * 22.8, 1.95, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(pt + Z_UP * 22.6, pt + Z_UP * 25.4, 0.07, 0.03, 6, M["gold"])

    # Clean plaques on BOTH sides of nave lower stone wall
    add_w72_sign(ab, ppt(+2.8, -5.30, 1.45), -pv, 4.4, 1.05, "petrikirche_vier", M["atlas"], M["oak_dk"], 0.10)
    add_w72_sign(ab, ppt(+2.8, +5.30, 1.45), +pv, 4.4, 1.05, "petrikirche_vier", M["atlas"], M["oak_dk"], 0.10)

    # HERO HERRENHAUS VIERMUENDEN (Landgraefliches Gut @ (-40018.5, 16796.8), L=22.0, W=12.4, yaw_b=+140.3deg!)
    HCX, HCZ = -40018.5, 16796.8
    HY = tg2.height_at(HCX, HCZ)
    hyw = math.radians(+140.3)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    hbox(0.0, 0.0, -4.5, 2.4, 21.0, 12.0, M["wehr_stone"], 3.0)
    hbox(0.0, 0.0, 2.4, 9.0, 21.4, 12.4, M["cream"], 3.4)
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 22.6, 13.6, 9.0, 15.0, M["roof_red"], ridge_ratio=0.58, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-7.2, -3.6, 0.0, +3.6, +7.2):
            for wz0 in (3.0, 5.9):
                hbox(wu, sv_s * 6.26, wz0, wz0 + 1.85, 1.35, 0.22, M["frame_w"], 1.4)
                hbox(wu, sv_s * 6.32, wz0 + 0.15, wz0 + 1.70, 1.05, 0.14, M["glass_lt"], 1.4)
                hbox(wu - 0.90, sv_s * 6.26, wz0, wz0 + 1.85, 0.42, 0.18, M["shutter_grn"], 1.2)
                hbox(wu + 0.90, sv_s * 6.26, wz0, wz0 + 1.85, 0.42, 0.18, M["shutter_grn"], 1.2)
    add_w72_sign(ab, hpt(0.0, -6.42, 2.40), -hv, 4.2, 1.10, "herrenhaus_vier", M["atlas"], M["oak_dk"], 0.10)
    add_w72_sign(ab, hpt(0.0, +6.42, 2.40), +hv, 4.2, 1.10, "herrenhaus_vier", M["atlas"], M["oak_dk"], 0.10)

    # 9 Eder-Valley Overhanging 3D Fachwerk Houses + rich HVBG Viermuenden homes!
    hero_fw_vr = [
        (-40087.9, 16809.7, 19.5, 11.6,  +57.1, 9.0, 4.4, M["oak_dk"],  M["white"]),
        (-40052.2, 16864.3, 19.5, 10.4, -135.6, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-40076.0, 16863.1, 17.0,  9.8, +146.3, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-40099.2, 16830.2, 19.5,  9.8, +141.6, 7.2, 3.8, M["oak_red"], M["white"]),
        (-40013.7, 16863.2, 19.5, 11.6, +153.8, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (-39997.7, 16821.0, 15.8,  9.8,  +65.5, 8.8, 3.8, M["oak_red"], M["white"]),
        (-40079.4, 16896.3, 18.3,  9.8,  -24.3, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-40050.6, 16901.5, 15.8,  9.8,  +32.9, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-40010.2, 16774.8, 15.8, 11.6, +135.1, 9.2, 3.8, M["oak_dk"],  M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_vr:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-40180.0 <= bcx <= -39840.0 and 16680.0 <= bcz <= 16990.0):
            continue
        if math.hypot(bcx - PCX, bcz - PCZ) < 23.0 or math.hypot(bcx - HCX, bcz - HCZ) < 18.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_vr):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[VRM] Built 1:1 10th-c. Petrikirche Viermuenden (1770 Fachwerk + Welsche Haube) + Herrenhaus + 9 Fachwerk + {built} homes", flush=True)
    return export_w72_glb(ab, mats, "Frankenberg_Viermuenden_Petrikirche", "frankenberg_viermuenden_petrikirche")


# ==============================================================================
# SECTOR 3: frankenau_altenlotheim_kellerwald.glb (radius: 2000)
# ==============================================================================
def build_altenlotheim(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frankenau_altenlotheim_kellerwald"], tg3)
    mats, M = build_w72_mats("ALT")
    ab = ArchBuilder()

    # 1:1 1756 / 1850 EV. KIRCHE ALTENLOTHEIM @ exact HVBG (-33908.6, 13768.8, L=18.7, W=8.8, yaw_b=+20.9deg!)
    # Exact historic architecture:
    # - 1850/51 3-bay nave: Quernstkirche-ruin quarry-stone lower story + plastered timber upper story +
    #   3-sided polygonal east choir + steep dark-slate roof!
    # - 1756 stone west tower crowned by octagonal slate belfry + curved Baroque Haube + raised Laterne!
    ACX, ACZ = -33908.6, 13768.8
    AY = max(tg3.height_at(ACX + dx, ACZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    ayw = math.radians(+20.9)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    abox(0.0, 0.0, -5.0, 0.95, 29.0, 17.5, M["pave"], 4.4)
    # 1850/51 Nave (Quernstkirche stone lower story + plastered upper story + 3-sided east choir!)
    abox(-2.2, 0.0, -5.0, 4.6, 15.8, 9.8, M["wehr_stone"], 3.0)
    abox(-2.2, 0.0, 4.6, 8.6, 16.0, 10.0, M["cream"], 3.4)
    add_gable_roof(ab, apt(-2.2, 0.0, 0.0), au, av, 16.8, 11.0, 8.6, 14.4, M["slate"], M["cream"], uv_s=3.2)
    # 3-Sided Polygonal East Choir (-10.8m)
    add_uv_cyl(ab, apt(-10.4, 0.0, -4.5), apt(-10.4, 0.0, 8.4), 4.4, 4.4, 6, M["wehr_stone"], 2.8)
    add_uv_cyl(ab, apt(-10.4, 0.0, 8.3), apt(-10.4, 0.0, 13.0), 4.8, 0.16, 6, M["slate"], 2.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.4, -2.2, +2.0):
            abox(wu, sv_s * 5.05, 2.2, 7.6, 1.55, 0.24, M["sand"], 1.6)
            abox(wu, sv_s * 5.12, 2.5, 7.3, 1.15, 0.16, M["glass_lt"], 1.4)

    # 1756 WEST TOWER (+8.0m, 6.8 x 6.8m) -> Slate Octagonal Belfry + Baroque Haube + Raised Laterne (26.5m!)
    at = apt(+8.0, 0.0, 0.0)
    abox(+8.0, 0.0, -5.0, 12.6, 6.8, 6.8, M["wehr_stone"], 3.0)
    abox(+8.0, 0.0, 12.4, 12.85, 7.3, 7.3, M["sand"], 2.4)
    add_hip_roof(ab, at, au, av, 7.6, 7.6, 12.7, 15.6, M["slate"], ridge_ratio=0.18, uv_s=2.4)
    add_uv_cyl(ab, at + Z_UP * 14.0, at + Z_UP * 18.2, 2.55, 2.45, 8, M["slate"], 2.4)
    for fd, off in [(au, au * 2.55), (-au, -au * 2.55), (av, av * 2.55), (-av, -av * 2.55)]:
        add_w72_sign(ab, at + off + Z_UP * 16.4, fd, 1.45, 1.45, "clock_white", M["atlas"], M["dark"], 0.10)
    # Curved Haube -> Raised Octagonal Laterne -> Finial!
    add_uv_cyl(ab, at + Z_UP * 18.1, at + Z_UP * 19.6, 2.50, 3.00, 8, M["slate"], 2.4)
    add_uv_cyl(ab, at + Z_UP * 19.5, at + Z_UP * 21.0, 3.00, 1.35, 8, M["slate"], 2.4)
    add_uv_cyl(ab, at + Z_UP * 20.9, at + Z_UP * 22.8, 1.25, 1.20, 8, M["slate_lt"], 2.0)  # Raised Laterne!
    add_uv_cyl(ab, at + Z_UP * 22.7, at + Z_UP * 25.0, 1.45, 0.12, 8, M["slate"], 2.0)
    ab.add_cyl(at + Z_UP * 24.8, at + Z_UP * 27.4, 0.07, 0.03, 6, M["gold"])

    add_w72_sign(ab, apt(-2.2, -5.18, 1.65), -av, 4.2, 1.10, "altenlotheim_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w72_sign(ab, apt(-2.2, +5.18, 1.65), +av, 4.2, 1.10, "altenlotheim_kir", M["atlas"], M["oak_dk"], 0.10)

    # Forest-Green Nationalpark Kellerwald-Edersee Gateway Sign on clear verge (-33980.6, 13768.8)!
    kw = fr.terrain_pt(-33980.6, 13768.8, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(kw + Vector((su_s, 0.0, -1.0)), kw + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w72_sign(ab, kw + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "kellerwald_sign", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Kellerwald Slate & 3D Fachwerk Houses + rich HVBG Altenlotheim homes!
    hero_fw_al = [
        (-33920.1, 13741.6, 16.0,  9.6,  +21.7, 8.9, 3.8, M["oak_dk"],  M["white"]),
        (-33880.5, 13736.6, 19.5,  9.8,  +27.8, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-33852.3, 13769.2, 18.0, 11.3,  -43.4, 7.8, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-33906.5, 13710.8, 16.6, 11.6,  -49.8, 9.2, 3.8, M["oak_red"], M["white"]),
        (-33929.1, 13826.1, 16.0, 11.6, +159.5, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-33906.4, 13830.1, 19.3, 11.6, +147.1, 9.2, 4.1, M["oak_red"], M["cream"]),
        (-33855.6, 13709.6, 19.5, 11.6, -136.6, 9.2, 4.2, M["oak_dk"],  M["waldeck_slate"]),
        (-33938.7, 13688.1, 19.5, 11.6, +133.6, 8.8, 3.8, M["oak_red"], M["white"]),
        (-33871.8, 13847.8, 16.0, 10.0,  -43.1, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (-33824.9, 13793.4, 18.2, 11.6,  -40.9, 9.2, 3.8, M["oak_red"], M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_al:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-34040.0 <= bcx <= -33720.0 and 13620.0 <= bcz <= 13930.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 22.0 or math.hypot(bcx - (-33980.6), bcz - 13768.8) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_al):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ALT] Built 1:1 1756/1850 Ev. Kirche Altenlotheim + Kellerwald sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w72_glb(ab, mats, "Frankenau_Altenlotheim_Kellerwald", "frankenau_altenlotheim_kellerwald")


# ==============================================================================
# SECTOR 4: koerle_empfershausen_fuldatal.glb (radius: 1900)
# ==============================================================================
def build_empfershausen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["koerle_empfershausen_fuldatal"], tg4)
    mats, M = build_w72_mats("EMP")
    ab = ArchBuilder()

    # 1:1 1772 EV. KIRCHE EMPFERSHAUSEN @ exact HVBG (10158.4, 8219.2, L=11.7..14.8, W=8.3..9.2, yaw_b=+22.3deg!)
    # Classic 1772 North Hessian Fulda-valley Fachwerk & stone village church:
    # - Dressed sandstone plinth + overhanging dark-oak 3D Fachwerk church hall + bright red-clay hipped roof
    # - Tall octagonal dark-slate ridge bell turret (Dachreiter) w/ 4 golden clocks & Baroque onion cupola!
    ECX, ECZ = 10158.4, 8219.2
    EY = max(tg4.height_at(ECX + dx, ECZ + dz) for dx in (-8.0, 0.0, 8.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    eyw = math.radians(+22.3)
    eu, ev = Vector((math.cos(eyw), math.sin(eyw), 0.0)), Vector((-math.sin(eyw), math.cos(eyw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyw, mid, uv_sc)

    ebox(0.0, 0.0, -5.0, 0.9, 23.0, 16.0, M["pave"], 4.2)
    ebox(0.0, 0.0, -5.0, 3.2, 14.8, 9.2, M["sand"], 3.0)
    ebox(0.0, 0.0, 3.2, 8.0, 15.2, 9.6, M["white"], 3.4)
    for zb in (3.2, 5.5, 7.8):
        ebox(0.0, 0.0, zb, zb + 0.26, 15.4, 9.8, M["oak_dk"], 2.0)
    for sv_s in (-1.0, 1.0):
        for pu_x in (-7.4, -4.9, -2.45, 0.0, +2.45, +4.9, +7.4):
            ebox(pu_x, sv_s * 4.86, 3.2, 8.0, 0.24, 0.22, M["oak_dk"], 1.8)
        for wu in (-3.68, +1.22, +6.15):
            ebox(wu, sv_s * 4.88, 3.7, 7.2, 1.50, 0.22, M["oak_dk"], 1.6)
            ebox(wu, sv_s * 4.94, 3.9, 7.0, 1.10, 0.14, M["glass_lt"], 1.4)
    # West gable arched dark-oak church portal (-eu end)
    ebox(-7.48, 0.0, 0.9, 4.0, 0.30, 2.2, M["bunt_sand"], 1.6)
    ebox(-7.55, 0.0, 0.95, 3.6, 0.22, 1.55, M["oak_dk"], 1.4)
    add_hip_roof(ab, ept(0.0, 0.0, 0.0), eu, ev, 16.2, 10.6, 8.0, 13.6, M["roof_red"], ridge_ratio=0.58, uv_s=3.2)

    # ICONIC TALL SLATE RIDGE DACHREITER (+3.0m) w/ 4 GOLDEN CLOCKS & BAROQUE ONION CUPOLA (23.2m!)
    et = ept(+3.0, 0.0, 0.0)
    add_uv_cyl(ab, et + Z_UP * 10.6, et + Z_UP * 16.8, 2.20, 2.10, 8, M["slate"], 2.4)
    for fd, off in [(eu, eu * 2.18), (-eu, -eu * 2.18), (ev, ev * 2.18), (-ev, -ev * 2.18)]:
        add_w72_sign(ab, et + off + Z_UP * 15.0, fd, 1.35, 1.35, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, et + Z_UP * 16.7, et + Z_UP * 18.0, 2.15, 2.75, 8, M["slate"], 2.2)
    add_uv_cyl(ab, et + Z_UP * 17.9, et + Z_UP * 19.2, 2.75, 1.55, 8, M["slate"], 2.2)
    add_uv_cyl(ab, et + Z_UP * 19.1, et + Z_UP * 21.6, 1.60, 0.12, 8, M["slate"], 2.2)
    ab.add_cyl(et + Z_UP * 21.4, et + Z_UP * 24.0, 0.07, 0.03, 6, M["gold"])

    add_w72_sign(ab, ept(-1.2, -4.76, 1.95), -ev, 4.0, 1.10, "empfers_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w72_sign(ab, ept(-1.2, +4.76, 1.95), +ev, 4.0, 1.10, "empfers_kir", M["atlas"], M["oak_dk"], 0.10)

    # 10 Fulda-Valley Overhanging 3D Fachwerk Farmhouses + rich HVBG Empfershausen homes!
    hero_fw_em = [
        (10134.4, 8230.3, 15.8,  9.6,  +24.4, 9.0, 3.8, M["oak_dk"],  M["white"]),
        (10137.6, 8194.5, 19.5, 11.6,  +36.5, 9.2, 3.8, M["oak_red"], M["cream"]),
        (10155.6, 8172.0, 18.1, 11.6, -136.2, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (10185.4, 8178.9, 19.5, 11.6,  +68.1, 7.6, 4.4, M["oak_red"], M["white"]),
        (10170.7, 8265.9, 15.8, 10.3,  +21.0, 9.0, 3.9, M["oak_dk"],  M["cream"]),
        (10107.9, 8225.4, 15.8,  9.6, -153.5, 8.6, 3.8, M["oak_red"], M["white"]),
        (10107.4, 8248.1, 19.5,  9.6,  +29.7, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (10148.0, 8286.1, 16.0, 10.0, +153.2, 7.2, 3.8, M["oak_red"], M["cream"]),
        (10156.4, 8129.1, 15.8, 11.6,  +62.3, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (10217.1, 8297.8, 15.8, 11.2, +178.3, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_em:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (9980.0 <= bcx <= 10310.0 and 8060.0 <= bcz <= 8380.0):
            continue
        if math.hypot(bcx - ECX, bcz - ECZ) < 18.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_em):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[EMP] Built 1:1 1772 Ev. Kirche Empfershausen (Fachwerk + slate Dachreiter) + 10 Fachwerk + {built} homes", flush=True)
    return export_w72_glb(ab, mats, "Koerle_Empfershausen_Fuldatal", "koerle_empfershausen_fuldatal")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave72_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_sachsenberg.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_viermuenden.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_altenlotheim.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_empfershausen.json"))

    results = {}
    results["lichtenfels_sachsenberg_altstadt"]    = build_sachsenberg(scene["sachsenberg"], tg1)
    results["frankenberg_viermuenden_petrikirche"] = build_viermuenden(scene["viermuenden"], tg2)
    results["frankenau_altenlotheim_kellerwald"]   = build_altenlotheim(scene["altenlotheim"], tg3)
    results["koerle_empfershausen_fuldatal"]       = build_empfershausen(scene["empfershausen"], tg4)

    print("\n=== WAVE 72 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

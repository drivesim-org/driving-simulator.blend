#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 50 -- Werra-Meissner Foothills & A 4 Eastern Gateway:
  1. meissner_abterode_kirche.glb (radius: 1500 -- Meissner Foothills!)
       (1:1 Ev. Kirche Abterode matching ref_abterode_kirche.jpg: Neo-Romanesque buff sandstone church w/ red
        Buntsandstein window arches, dark-slate roof, polygonal east apse, south transept w/ stepped Romanesque
        gable & oculus, towering 43.5m sandstone west tower w/ black/gold clocks, 4 stone corner pinnacle turrets
        & soaring dark-slate octagonal needle spire; Rathaus Meissner + 10 Fachwerk + ~65 rich HVBG homes!)
  2. kloster_germerode_1145.glb (radius: 2200 -- Surgical Monastery Split Right Below 754m Hoher Meissner!)
       (1:1 1145 Kloster Germerode matching ref_germerode.jpg: monumental golden-sandstone Romanesque basilica w/
        TRIPLE SEMICIRCULAR COURSED-SANDSTONE EAST APSES & bright orange-red conical tile half-domes, red-clay
        gable roof, triple gable belfry arches, connected stone-and-red-tile Abbey Cloister Wing Moenchshaus &
        overhanging black-and-white 3D Fachwerk Abbey Gatehouse!)
  3. ringgau_netra_schloss.glb (radius: 1500 -- Historic B 7 Crossroads!)
       (1:1 1555 Schloss Netra matching ref_schloss_netra.jpg: stone-and-red-quoin Renaissance 3-story manor castle
        w/ bright red-clay hip/mansard roofs, dormers & ICONIC OCTAGONAL STONE STAIR TOWER w/ red-clay Zeltdach;
        1:1 Ev. Kirche Netra matching ref_kirche_netra.jpg: 40.8m sandstone tower w/ white clocks, 4 slender dark-slate
        Wichhaeuschen corner turrets & soaring octagonal needle spire + red-clay hipped nave; B 7 sign + 10 Fachwerk!)
  4. herleshausen_schloss_augustenau.glb (radius: 1600 -- Easternmost Hessian Gateway on Autobahn A 4!)
       (1:1 Schloss Augustenau matching ref_augustenau.jpg & sat_herleshausen.jpg: grand U-shaped sandstone & bright
        red-clay 3-wing Renaissance palace w/ stepped Treppengiebel, corner turret, Schlosspark terrace & sweeping
        L-shaped half-timbered Vorburg; 1:1 Burgkirche Herleshausen w/ dark-slate nave & iconic BULBOUS DARK-SLATE
        BAROQUE WELSCHE HAUBE ONION CUPOLA w/ white clock dial; blue A 4 gateway sign + 10 Fachwerk + ~65 HVBG!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave50_v300"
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
    "meissner_abterode_kirche":          (37430.00,  4375.00),
    "kloster_germerode_1145":            (35055.00,  6260.00),
    "ringgau_netra_schloss":             (48320.00, 17115.00),
    "herleshausen_schloss_augustenau":   (53680.00, 26865.00),
}

# Signage Atlas UV Table (w50_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W50_UV = {
    "abterode_kirche": (4/2048,    1 - 240/1024,   820/2048, 1 - 4/1024),
    "germerode":       (844/2048,  1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":     (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "schloss_netra":   (4/2048,    1 - 500/1024,   820/2048, 1 - 264/1024),
    "kirche_netra":    (844/2048,  1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":     (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "augustenau":      (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "a4_herleshausen": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "b7_netra":        (4/2048,    1 - 1016/1024,  980/2048, 1 - 784/1024),
    "rathaus_meissner":(1004/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w50_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W50_UV[key]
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


def export_w50_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W50] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w50_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w50_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.93, 0.90), roughness=0.70, spec=0.22))
    reg("timber", make_solid_mat(f"{prefix}_Timber", (0.56, 0.37, 0.20), roughness=0.76, spec=0.18))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.15, 0.10, 0.07), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.90, 0.90, 0.88), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.60, 0.63, 0.66), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: meissner_abterode_kirche.glb (radius: 1500)
# ==============================================================================
def build_abterode(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["meissner_abterode_kirche"], tg1)
    mats, M = build_w50_mats("ABT")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE ABTERODE (37408.7, 4352.0, H=43.7m, yaw_b=+0.237 rad!)
    #    EXACT MATCH TO ref_abterode_kirche.jpg:
    #    - Warm buff ashlar sandstone Neo-Romanesque nave w/ reddish Buntsandstein window arches & dark-slate roof
    #    - Polygonal east apse + projecting south transept entrance bay w/ stepped Romanesque gable & circular oculus!
    #    - Towering 43.5m square sandstone west tower w/ BLACK & GOLD CLOCKS, 4 CORNER STONE PINNACLE TURRETS
    #      (Ecktürmchen w/ slate pyramids!) flanking a soaring slender dark-slate octagonal needle spire!
    # ------------------------------------------------------------------
    ACX, ACZ = 37408.7, 4352.0
    AY = tg1.height_at(ACX, ACZ)
    ayw = +0.237  # +13.6 deg Blender orientation (-U = West tower, +U = East apse, -V = South transept!)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    # Churchyard paving pad (-4.5m skirt) & low wooden churchyard fence/stone curb
    abox(0.0, 0.0, -4.5, 0.55, 38.0, 22.0, M["pave"], 4.4)
    # Warm buff sandstone Neo-Romanesque hall nave (+2.5m east, 23.0 x 13.4m, eave 11.4m, dark-slate gable roof!)
    abox(+2.5, 0.0, -4.2, 11.4, 23.0, 13.4, M["sand"], 3.4)
    add_gable_roof(ab, apt(+2.5, 0.0, 0.0), au, av, 23.8, 14.4, 11.4, 17.6, M["slate"], M["sand"], uv_s=3.4)
    # Polygonal semicircular East Apse (+14.0m) w/ dark-slate conical roof
    ap_e = apt(+14.0, 0.0, 0.0)
    add_uv_cyl(ab, ap_e - Z_UP * 4.0, ap_e + Z_UP * 10.6, 5.2, 5.1, 8, M["sand"], 3.2)
    add_uv_cyl(ab, ap_e + Z_UP * 10.5, ap_e + Z_UP * 15.2, 5.5, 0.25, 8, M["slate"], 2.8)
    # Projecting South & North Transept Bays (+9.5m) w/ STEPPED ROMANESQUE GABLE, circular oculus & Buntsandstein portal!
    for sv_s in (-1.0, 1.0):
        abox(+8.5, sv_s * 7.6, -4.2, 12.6, 8.2, 2.4, M["sand"], 3.2)
        # Stepped Romanesque gable parapet crown (ref_abterode_kirche.jpg!)
        abox(+8.5, sv_s * 8.65, 12.6, 13.8, 6.2, 0.55, M["sand"], 2.4)
        abox(+8.5, sv_s * 8.65, 13.8, 15.0, 2.8, 0.55, M["sand"], 2.4)
        # Tall round-arched lancet + circular oculus + Buntsandstein entrance portal!
        abox(+8.5, sv_s * 8.85, 5.8, 10.6, 2.1, 0.26, M["bunt_sand"], 1.8)
        abox(+8.5, sv_s * 8.91, 6.0, 10.4, 1.65, 0.18, M["glass_lt"], 1.6)
        abox(+8.5, sv_s * 8.86, 11.4, 12.8, 1.45, 0.24, M["bunt_sand"], 1.4)
        abox(+8.5, sv_s * 8.92, 11.6, 12.6, 1.05, 0.18, M["glass_lt"], 1.4)
        if sv_s < 0:
            abox(+8.5, -8.86, 0.5, 4.4, 3.0, 0.34, M["bunt_sand"], 1.8)
            abox(+8.5, -8.94, 0.5, 3.8, 2.1, 0.22, M["oak_dk"], 1.4)
        # 4 nave bays of Buntsandstein-framed tall Romanesque arched windows + paired lower windows
        for wu in (-5.8, -2.0, +1.8):
            abox(wu, sv_s * 6.76, 5.2, 10.2, 2.0, 0.26, M["bunt_sand"], 1.8)
            abox(wu, sv_s * 6.82, 5.4, 10.0, 1.55, 0.18, M["glass_lt"], 1.6)
            abox(wu, sv_s * 6.76, 1.8, 3.8, 1.65, 0.22, M["bunt_sand"], 1.6)
            abox(wu, sv_s * 6.82, 2.0, 3.6, 1.20, 0.16, M["glass"], 1.4)

    # Towering 43.5 m Square Sandstone West Tower (-11.0m) w/ 4 CORNER PINNACLE TURRETS & SLENDER SLATE SPIRE!
    tw = apt(-11.0, 0.0, 0.0)
    abox(-11.0, 0.0, -4.2, 24.4, 8.2, 8.2, M["sand"], 3.4)
    abox(-11.0, 0.0, 24.0, 24.8, 8.8, 8.8, M["sill"], 2.4)  # Corbelled stone cornice!
    # Belfry louvers + BLACK & GOLD CIRCULAR CLOCKS on all 4 faces (ref_abterode_kirche.jpg!)
    for fd, off, ang_l in [(av, av * 4.18, ayw), (-av, -av * 4.18, ayw), (au, au * 4.18, ayw + 1.571), (-au, -au * 4.18, ayw + 1.571)]:
        add_uv_box(ab, tw + off + Z_UP * 19.6, Vector((1.6, 0.28, 3.8)), ang_l, M["oak_dk"], 1.4)
        add_w50_sign(ab, tw + off * 1.03 + Z_UP * 21.8, fd, 2.05, 2.05, "clock_black", M["atlas"], M["dark"], 0.12)
    # 4 SIGNATURE STONE CORNER PINNACLE TURRETS (Ecktürmchen!) w/ dark-slate pyramids!
    for su_c in (-3.35, +3.35):
        for sv_c in (-3.35, +3.35):
            tp_c = apt(-11.0 + su_c, sv_c, 0.0)
            abox(-11.0 + su_c, sv_c, 24.5, 28.4, 1.75, 1.75, M["sand"], 2.2)
            add_uv_cyl(ab, tp_c + Z_UP * 28.3, tp_c + Z_UP * 32.0, 1.25, 0.10, 4, M["slate"], 2.2)
    # Soaring Central Octagonal Dark-Slate Needle Spire (24.5 -> 42.8 m) + golden orb & weathercock!
    add_uv_cyl(ab, tw + Z_UP * 24.5, tw + Z_UP * 42.8, 3.85, 0.16, 8, M["slate"], 3.0)
    ab.add_cyl(tw + Z_UP * 42.5, tw + Z_UP * 45.8, 0.09, 0.04, 6, M["gold"])
    add_w50_sign(ab, apt(-3.0, -9.8, 1.7), -av, 5.0, 1.30, "abterode_kirche", M["atlas"], M["oak_dk"], 0.10)

    # 10 Overhanging 3D Hessian Fachwerk Houses around Bei der Kirche & Vorderweg (negated world yaw -> Blender yaw!)
    hero_fw_abt = [
        (37382.2, 4340.9, 21.0, 12.1,  +78.6, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (37436.3, 4360.9, 16.7, 10.4, +107.6, 8.8, 3.8, M["oak_red"], M["cream"]),
        (37429.6, 4330.1, 16.6, 10.3, +114.5, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (37392.6, 4323.0, 16.7, 12.0,  -53.1, 9.2, 3.8, M["oak_red"], M["white"]),
        (37442.5, 4337.7, 21.0, 12.0, -159.6, 8.8, 3.8, M["oak_dk"],  M["cream"]),
        (37401.5, 4314.7, 18.0,  8.2, +126.6, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (37391.5, 4390.5, 15.5, 10.1,  -74.9, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (37451.8, 4357.9, 21.0, 12.0, +101.3, 9.2, 3.8, M["oak_red"], M["cream"]),
        (37446.0, 4379.2, 21.0, 12.0, -162.6, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (37374.5, 4401.6, 16.8, 12.0, -173.5, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_abt:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Abterode homes inside tight mask [37275..37585, 4225..4525]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (37275.0 <= bcx <= 37585.0 and 4225.0 <= bcz <= 4525.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 26.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_abt):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ABT] Built 1:1 Ev. Kirche Abterode (43.5m 4-pinnacle spire!) + 10 Fachwerk + {built} rich village blocks", flush=True)
    return export_w50_glb(ab, mats, "Meissner_Abterode_Kirche", "meissner_abterode_kirche")


# ==============================================================================
# SECTOR 2 (Surgical Monastery Split!): kloster_germerode_1145.glb (radius: 2200)
# ==============================================================================
def build_germerode(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kloster_germerode_1145"], tg2)
    mats, M = build_w50_mats("GRM")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1145 KLOSTER GERMERODE (35056.6, 6259.0, ymin=306.0m, yaw_b=-0.546 rad!)
    #    EXACT MATCH TO ref_germerode.jpg:
    #    - Monumental golden-ochre coursed-sandstone Romanesque Basilica (34.0 x 16.5 m) w/ bright orange-red
    #      clay tile gable roof & triple recessed Romanesque east gable arches!
    #    - UNMISTAKABLE TRIPLE SEMICIRCULAR COURSED-SANDSTONE EAST APSES (add_uv_cyl!):
    #      tall central main apse (R=4.6m, H=13.5m) flanked by twin lower side-aisle apses (R=2.6m, H=9.6m),
    #      each capped w/ conical bright orange-red clay tile half-domes & recessed Romanesque arched windows!
    #    - Connected North stone-and-red-tile Medieval Abbey Cloister Wing (Moenchshaus) w/ timber bridge gallery!
    #    - Flanking overhanging black-and-white 3D Fachwerk Abbey Gatehouse right beside the south apse!
    # ------------------------------------------------------------------
    GCX, GCZ = 35056.6, 6259.0
    GY = tg2.height_at(GCX, GCZ)
    gyw = -0.546  # -31.3 deg Blender yaw matching HVBG Kloster Germerode (+31.3 deg world!)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))

    def gpt(lu, lv, lz):
        return fr.pt(GCX, GCZ, GY) + gu * lu + gv * lv + Z_UP * lz

    def gbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, gpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), gyw, mid, uv_sc)

    # Elevated Romanesque stone abbey precinct plinth (-5.5 m skirt on Meissner foothill slope!)
    gbox(0.0, 0.0, -5.5, 0.85, 42.0, 22.0, M["plinth"], 3.6)
    # Main Romanesque Basilica Hall Nave (34.0 x 16.4 m, golden sandstone, steep bright red-clay gable roof!)
    gbox(-2.0, 0.0, -5.0, 15.2, 34.0, 10.6, M["sand"], 3.4)
    add_gable_roof(ab, gpt(-2.0, 0.0, 0.0), gu, gv, 34.8, 11.8, 15.2, 23.6, M["roof_red"], M["sand"], uv_s=3.4)
    # Lower side-aisle Romanesque walls flanking main nave (matching ref_germerode.jpg stepped profile!)
    for sv_s in (-1.0, 1.0):
        gbox(-2.0, sv_s * 6.8, -5.0, 9.6, 33.0, 3.2, M["sand"], 3.4)
        add_uv_box(ab, gpt(-2.0, sv_s * 6.8, 10.8), Vector((33.8, 4.2, 0.34)), gyw, M["roof_red"], 3.2)
    # Triple recessed Romanesque arch windows high in East Gable (+U = +15.0m, matching ref_germerode.jpg!)
    for tv, th in ((-1.2, 18.8), (0.0, 19.8), (+1.2, 18.8)):
        gbox(+15.08, tv, 16.6, th, 0.28, 0.82, M["oak_dk"], 1.2)
    # SIGNATURE TRIPLE SEMICIRCULAR COURSED-SANDSTONE ROMANESQUE EAST APSES (+U = +15.0m)!
    # Central Tall Main Apse (R=4.6m, H=13.4m) + bright red-clay conical half-dome!
    ac = gpt(+15.0, 0.0, 0.0)
    add_uv_cyl(ab, ac - Z_UP * 5.0, ac + Z_UP * 1.4, 5.05, 4.95, 14, M["plinth"], 3.2)
    add_uv_cyl(ab, ac + Z_UP * 1.4, ac + Z_UP * 13.4, 4.65, 4.55, 14, M["sand"], 3.2)
    add_uv_cyl(ab, ac + Z_UP * 13.3, ac + Z_UP * 16.8, 4.95, 0.25, 14, M["roof_red"], 2.8)
    for ang_d in (-42.0, 0.0, +42.0):
        ar = gyw + math.radians(ang_d)
        for wz, wh in ((3.2, 1.9), (9.4, 2.6)):
            wp = ac + Vector((4.62 * math.cos(ar), 4.62 * math.sin(ar), wz))
            add_uv_box(ab, wp, Vector((0.28, 1.05, wh)), ar, M["oak_dk"], 1.2)
    # Twin Lower Side-Aisle Romanesque Apses (lv = ±6.4m, R=2.7m, H=9.4m) + bright red-clay conical caps!
    for sv_s in (-1.0, 1.0):
        as_p = gpt(+14.8, sv_s * 6.4, 0.0)
        add_uv_cyl(ab, as_p - Z_UP * 5.0, as_p + Z_UP * 1.2, 3.0, 2.9, 12, M["plinth"], 3.0)
        add_uv_cyl(ab, as_p + Z_UP * 1.2, as_p + Z_UP * 9.4, 2.75, 2.68, 12, M["sand"], 3.0)
        add_uv_cyl(ab, as_p + Z_UP * 9.3, as_p + Z_UP * 11.4, 3.05, 0.20, 12, M["roof_red"], 2.6)
        wp = as_p + gu * 2.74 + Z_UP * 6.6
        add_uv_box(ab, wp, Vector((0.26, 0.95, 2.0)), gyw, M["oak_dk"], 1.2)
    # Romanesque Westwork Bell Tower (+U = -19.0m, H=28.5m!) w/ paired Romanesque belfry arches & red-clay roof!
    gbox(-21.5, 0.0, -5.0, 22.8, 7.6, 12.2, M["sand"], 3.4)
    add_gable_roof(ab, gpt(-21.5, 0.0, 0.0), gv, -gu, 13.4, 8.6, 22.8, 28.8, M["roof_red"], M["sand"], uv_s=3.2)
    for tv in (-2.4, +2.4):
        gbox(-25.36, tv, 17.6, 21.0, 0.28, 1.45, M["oak_dk"], 1.2)

    # Connected North Medieval Abbey Cloister Wing (Moenchshaus, ref_germerode.jpg RIGHT!) w/ Romanesque windows & timber gallery!
    gbox(-6.0, +24.5, -5.5, 10.6, 46.0, 12.4, M["sand"], 3.6)
    add_gable_roof(ab, gpt(-6.0, +24.5, 0.0), gu, gv, 47.2, 13.8, 10.6, 17.6, M["roof_red"], M["sand"], uv_s=3.4)
    # Recessed Romanesque windows on East gable end (+U = +17.0) & South flank of Moenchshaus!
    for wv in (+21.0, +24.5, +28.0):
        for wz0, wz1 in ((2.4, 4.4), (6.2, 8.4)):
            gbox(+17.06, wv, wz0, wz1, 0.24, 1.35, M["bunt_sand"], 1.5)
            gbox(+17.12, wv, wz0 + 0.14, wz1 - 0.14, 0.16, 0.98, M["glass_lt"], 1.4)
    for wu in (-16.0, -8.0, 0.0, +8.0):
        gbox(wu, +18.24, 6.2, 8.4, 1.45, 0.24, M["bunt_sand"], 1.5)
        gbox(wu, +18.18, 6.34, 8.26, 1.05, 0.16, M["glass_lt"], 1.4)
    # Connector transverse cloister wing + covered timber monk's bridge (ref_germerode.jpg center-right!)
    gbox(-16.0, +13.5, -5.0, 9.8, 12.0, 14.0, M["sand"], 3.4)
    add_gable_roof(ab, gpt(-16.0, +13.5, 0.0), gv, -gu, 15.0, 13.0, 9.8, 15.4, M["roof_red"], M["sand"], uv_s=3.2)
    gbox(-8.5, +13.5, 4.2, 6.8, 5.2, 10.5, M["timber"], 2.4)

    # Classic Overhanging Black-and-White 3D Fachwerk Abbey Gatehouse right beside South Apse (ref_germerode.jpg LEFT!)
    fw_p = gpt(+14.0, -16.8, 0.0)
    # Place directly in world coords via add_3d_fachwerk_house!
    wx_fw = GCX + 14.0 * math.cos(gyw) - (-16.8) * math.sin(gyw)
    wz_fw = GCZ - (14.0 * math.sin(gyw) + (-16.8) * math.cos(gyw))
    add_3d_fachwerk_house(ab, fr, tg2, wx_fw, wz_fw, 18.5, 10.5, gyw, 7.6, 5.2, M, M["oak_dk"], M["white"], barn_door=True)
    # Monastery Plaque facing East approach road!
    add_w50_sign(ab, gpt(+20.6, -6.4, 2.2), gu, 5.8, 1.45, "germerode", M["atlas"], M["oak_dk"], 0.12)

    print("[GRM] Built 1:1 1145 Kloster Germerode (triple coursed-sandstone Romanesque apses, Moenchshaus & Fachwerk gatehouse!)", flush=True)
    return export_w50_glb(ab, mats, "Kloster_Germerode_1145", "kloster_germerode_1145")


# ==============================================================================
# SECTOR 3: ringgau_netra_schloss.glb (radius: 1500)
# ==============================================================================
def build_netra(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["ringgau_netra_schloss"], tg3)
    mats, M = build_w50_mats("NTR")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1555 SCHLOSS NETRA (Schlossstrasse 9, 48217.9, 17120.2, H=25.0m)
    #    EXACT MATCH TO ref_schloss_netra.jpg:
    #    - Massive warm grey-ochre stone 3-story Renaissance manor castle (25 x 22 m) w/ red Buntsandstein corner quoins
    #    - Projecting corner pavilions, steep bright orange-red clay tile hip/mansard roofs w/ slate dormers
    #    - Paired white-mullioned stone-framed Renaissance windows
    #    - ICONIC OCTAGONAL STONE STAIR TOWER (Treppenturm) projecting proudly from front facade w/ stepped
    #      staircase windows & bright red-clay octagonal pyramid cap (Zeltdach) + golden orb finial!
    # ------------------------------------------------------------------
    SCX, SCZ = 48217.9, 17120.2
    SY = tg3.height_at(SCX, SCZ)
    syw = -0.492  # -28.2 deg Blender yaw matching HVBG Schloss Netra (+28.2 deg world!)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Main 3-story Renaissance stone castle block (24.0 x 19.5m, -4.5m skirt!) + projecting East & West corner wings!
    sbox(0.0, 0.0, -4.5, 13.8, 24.0, 18.0, M["sand"], 3.4)
    sbox(+9.5, -9.2, -4.5, 13.6, 9.2, 6.2, M["sand"], 3.2)   # Projecting SE corner pavilion (ref_schloss_netra.jpg right!)
    sbox(-9.5, -8.5, -4.5, 13.6, 8.8, 5.4, M["sand"], 3.2)   # Projecting SW corner pavilion (ref_schloss_netra.jpg left!)
    # Red Buntsandstein corner quoins on all castle corners
    for cu in (-11.9, +11.9):
        for cv in (-8.9, +8.9):
            sbox(cu, cv, -1.0, 13.8, 0.72, 0.72, M["bunt_sand"], 2.0)
    # Steep Bright Orange-Red Clay Tile Hip Roof + pavilion hip roofs + slate dormers + brick chimney!
    add_hip_roof(ab, spt(0.0, 0.0, 0.0), su, sv, 25.4, 19.4, 13.8, 22.8, M["roof_red"], ridge_ratio=0.58, uv_s=3.4)
    add_hip_roof(ab, spt(+9.5, -9.2, 0.0), su, sv, 10.4, 7.6, 13.6, 18.2, M["roof_red"], ridge_ratio=0.45, uv_s=3.2)
    add_hip_roof(ab, spt(-9.5, -8.5, 0.0), su, sv, 10.0, 6.8, 13.6, 18.0, M["roof_red"], ridge_ratio=0.45, uv_s=3.2)
    sbox(+2.5, -2.0, 18.0, 24.8, 1.35, 1.35, M["bunt_sand"], 2.0)
    # Crisp paired white-mullioned stone-framed Renaissance windows on 3 stories!
    for wu in (-9.5, -3.5, +3.5, +9.5):
        v_f = -12.36 if abs(wu) > 6.0 else -9.06
        for wz0, wz1 in ((2.0, 4.1), (6.0, 8.3), (10.0, 12.2)):
            sbox(wu, v_f, wz0, wz1, 2.2, 0.24, M["bunt_sand"], 1.6)
            sbox(wu, v_f - 0.05, wz0 + 0.14, wz1 - 0.14, 1.80, 0.16, M["frame_w"], 1.4)
            sbox(wu, v_f - 0.09, wz0 + 0.24, wz1 - 0.24, 1.45, 0.12, M["glass_lt"], 1.4)
            sbox(wu, v_f - 0.11, wz0 + 0.14, wz1 - 0.14, 0.14, 0.10, M["frame_w"], 1.2)
    # SIGNATURE OCTAGONAL STONE STAIR TOWER (Treppenturm, lu=-2.8, lv=-10.2, H=25.4m!) matching ref_schloss_netra.jpg!
    st = spt(-2.8, -10.4, 0.0)
    add_uv_cyl(ab, st - Z_UP * 4.5, st + Z_UP * 19.6, 3.15, 3.05, 8, M["sand"], 3.2)
    add_uv_cyl(ab, st + Z_UP * 19.5, st + Z_UP * 24.6, 3.45, 0.14, 8, M["roof_red"], 2.8)
    ab.add_cyl(st + Z_UP * 24.4, st + Z_UP * 26.2, 0.10, 0.04, 6, M["gold"])
    # Stepped staircase windows climbing the octagonal Treppenturm!
    for sz in (3.0, 7.2, 11.4, 15.6, 18.0):
        add_uv_box(ab, st - sv * 3.06 + Z_UP * sz, Vector((1.05, 0.22, 1.45)), syw, M["frame_w"], 1.4)
        add_uv_box(ab, st - sv * 3.11 + Z_UP * sz, Vector((0.76, 0.16, 1.15)), syw, M["glass_lt"], 1.4)
    add_w50_sign(ab, spt(+5.0, -12.65, 2.2), -sv, 4.8, 1.25, "schloss_netra", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # 2. 1:1 EV. KIRCHE NETRA (Kirchstrasse 2, 48353.8, 17115.3, H=40.8m!)
    #    EXACT MATCH TO ref_kirche_netra.jpg:
    #    - Warm buff sandstone hall nave (20.5 x 13.5m) w/ BRIGHT ORANGE-RED CLAY TILE HIPPED ROOF!
    #    - Towering 40.8m square sandstone west tower w/ WHITE CIRCULAR CLOCK DIALS, crowned by
    #      4 SLENDER DARK-SLATE CORNER WATCH-TURRETS (Wichhaeuschen!) flanking a soaring dark-slate needle spire!
    # ------------------------------------------------------------------
    NCX, NCZ = 48353.8, 17115.3
    NY = tg3.height_at(NCX, NCZ)
    nyw = -0.311  # -17.8 deg Blender yaw matching HVBG Ev. Kirche Netra (+17.8 deg world!)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # Warm buff sandstone hall nave (-4.0m west of tower, 20.4 x 13.6m, bright red-clay hipped roof!)
    nbox(-4.2, 0.0, -4.5, 9.8, 20.4, 13.6, M["sand"], 3.4)
    add_hip_roof(ab, npt(-4.2, 0.0, 0.0), nu, nv, 21.6, 14.8, 9.8, 16.2, M["roof_red"], ridge_ratio=0.58, uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-10.2, -5.6, -1.0, +3.6):
            nbox(wu, sv_s * 6.86, 3.0, 7.6, 1.75, 0.24, M["bunt_sand"], 1.6)
            nbox(wu, sv_s * 6.92, 3.2, 7.4, 1.32, 0.18, M["glass_lt"], 1.4)
    # Towering 40.8m Square Sandstone East/West Tower (lu=+9.6m, 8.2 x 8.2m, base -> 22.8m) w/ 4 DARK-SLATE WICHHAEUSCHEN!
    ntw = npt(+9.6, 0.0, 0.0)
    nbox(+9.6, 0.0, -4.5, 22.8, 8.2, 8.2, M["sand"], 3.4)
    nbox(+9.6, 0.0, 22.4, 23.0, 8.8, 8.8, M["sill"], 2.4)
    # Crisp WHITE circular clocks on all 4 tower faces (ref_kirche_netra.jpg!)
    for fd, off in [(nv, nv * 4.22), (-nv, -nv * 4.22), (nu, nu * 4.22), (-nu, -nu * 4.22)]:
        add_w50_sign(ab, ntw + off + Z_UP * 18.6, fd, 2.0, 2.0, "clock_white", M["atlas"], M["dark"], 0.12)
    # Dark-slate cantilevered upper belfry skirt (+22.8 -> +26.4m) + 4 SLENDER DARK-SLATE CORNER WICHHAEUSCHEN!
    nbox(+9.6, 0.0, 22.8, 26.4, 8.5, 8.5, M["slate"], 2.8)
    for su_c in (-3.6, +3.6):
        for sv_c in (-3.6, +3.6):
            wt = npt(+9.6 + su_c, sv_c, 0.0)
            nbox(+9.6 + su_c, sv_c, 22.8, 27.6, 1.9, 1.9, M["slate"], 2.4)
            add_uv_cyl(ab, wt + Z_UP * 27.5, wt + Z_UP * 33.4, 1.38, 0.10, 4, M["slate"], 2.2)
    # Soaring Central Octagonal Dark-Slate Needle Spire (26.2 -> 40.8 m) + golden cross finial!
    add_uv_cyl(ab, ntw + Z_UP * 26.2, ntw + Z_UP * 40.8, 4.15, 0.16, 8, M["slate"], 3.0)
    ab.add_cyl(ntw + Z_UP * 40.5, ntw + Z_UP * 43.8, 0.09, 0.04, 6, M["gold"])
    add_w50_sign(ab, npt(-2.0, -7.2, 2.0), -nv, 4.6, 1.20, "kirche_netra", M["atlas"], M["oak_dk"], 0.10)

    # Yellow B 7 Waldkappel / Ringgau-Netra / Eisenach Highway Sign on clear verge (48395, 17055)
    b7p = fr.terrain_pt(48395.0, 17055.0, 0.0)
    for sv_s in (-0.9, +0.9):
        ab.add_cyl(b7p + Vector((sv_s, 0.0, 0.0)), b7p + Vector((sv_s, 0.0, 3.2)), 0.06, 0.06, 6, M["galv"])
    add_w50_sign(ab, b7p + Z_UP * 2.55, Vector((0.0, -1.0, 0.0)), 2.8, 1.05, "b7_netra", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses along Kirchstrasse & Schlossstrasse!
    hero_fw_ntr = [
        (48309.8, 17098.7, 20.4, 11.1,  -21.7, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (48264.4, 17094.2, 21.0, 12.0,  -38.8, 9.2, 4.2, M["oak_red"], M["cream"]),
        (48318.3, 17117.8, 13.1, 12.0,  +73.3, 8.8, 4.2, M["oak_dk"],  M["ochre"]),
        (48262.4, 17147.2, 21.0, 12.0, -138.5, 7.8, 4.2, M["oak_red"], M["white"]),
        (48312.3, 17145.7, 16.7, 12.0, +152.9, 8.3, 3.8, M["oak_dk"],  M["cream"]),
        (48292.2, 17163.1, 11.2,  8.4,  +35.3, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (48331.9, 17131.8, 11.4,  7.5, -111.2, 8.1, 3.8, M["oak_dk"],  M["white"]),
        (48333.8, 17085.7, 21.0, 12.0,  +76.6, 8.8, 3.8, M["oak_red"], M["cream"]),
        (48348.6, 17136.6, 21.0, 12.0,  -19.0, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (48270.9, 17061.4, 21.0, 12.0, -128.8, 8.8, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ntr:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Netra village homes inside tight mask [48155..48485, 16985..17245]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (48155.0 <= bcx <= 48485.0 and 16985.0 <= bcz <= 17245.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 28.0 or math.hypot(bcx - NCX, bcz - NCZ) < 25.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_ntr):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NTR] Built 1:1 1555 Schloss Netra + 40.8m Ev. Kirche Netra + B 7 sign + 10 Fachwerk + {built} rich homes", flush=True)
    return export_w50_glb(ab, mats, "Ringgau_Netra_Schloss", "ringgau_netra_schloss")


# ==============================================================================
# SECTOR 4: herleshausen_schloss_augustenau.glb (radius: 1600)
# ==============================================================================
def build_herleshausen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["herleshausen_schloss_augustenau"], tg4)
    mats, M = build_w50_mats("HRL")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 SCHLOSS AUGUSTENAU (Bahnhofstrasse 10, 53707.2, 26929.3, yaw_b=+0.166 rad!)
    #    EXACT MATCH TO ref_augustenau.jpg & sat_herleshausen.jpg:
    #    - Grand U-shaped stone & bright red-clay tile 3-wing Renaissance palace of the Landgraves
    #      of Hesse-Philippsthal-Barchfeld overlooking the formal southern Schlosspark!
    #    - Stepped crow-step gables (Treppengiebel) on East wing, round corner stair turret w/ conical red-clay cap,
    #      recessed paired Renaissance windows, plus sweeping L-shaped red-tiled half-timbered Vorburg (53658, 26892)!
    # ------------------------------------------------------------------
    ACX, ACZ = 53707.2, 26929.3
    AY = tg4.height_at(ACX, ACZ)
    ayw = +0.166  # +9.5 deg Blender yaw matching HVBG Schloss Augustenau (-9.5 deg world!)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    # Formal Southern Schlosspark stone terrace (-4.5m skirt!)
    abox(0.0, -4.0, -4.5, 0.65, 52.0, 38.0, M["pave"], 4.8)
    # Main North Renaissance Palace Corps de Logis (46.0 x 13.5 m, warm coursed sandstone + bright red-clay hip roof!)
    abox(0.0, +8.5, -4.5, 11.4, 46.0, 13.5, M["sand"], 3.6)
    add_hip_roof(ab, apt(0.0, +8.5, 0.0), au, av, 47.4, 14.8, 11.4, 19.2, M["roof_red"], ridge_ratio=0.66, uv_s=3.4)
    # West & East Projecting U-Wings flanking the open southern courtyard (ref_augustenau.jpg!)
    for su_w in (-17.5, +17.5):
        abox(su_w, -6.5, -4.5, 10.6, 12.0, 22.0, M["sand"], 3.4)
        add_gable_roof(ab, apt(su_w, -6.5, 0.0), av, -au, 23.2, 13.2, 10.6, 17.8, M["roof_red"], M["sand"], uv_s=3.4)
    # Signature Stepped Crow-Step Gables (Treppengiebel!) on East Wing South Gable (+17.5, -17.5)
    for sw, sz0, sz1 in [(12.2, 10.6, 12.2), (9.8, 12.2, 13.8), (7.4, 13.8, 15.4), (5.0, 15.4, 16.9), (2.4, 16.9, 18.4)]:
        abox(+17.5, -17.7, sz0, sz1, sw, 0.65, M["sand"], 2.4)
        abox(+17.5, -17.7, sz1 - 0.1, sz1 + 0.08, sw + 0.14, 0.78, M["bunt_sand"], 2.0)
    # Round Corner Stair Turret at NE corner (+23.2, +14.2) w/ conical red-clay roof!
    tu_p = apt(+23.2, +14.2, 0.0)
    add_uv_cyl(ab, tu_p - Z_UP * 4.0, tu_p + Z_UP * 14.5, 3.2, 3.1, 12, M["sand"], 3.2)
    add_uv_cyl(ab, tu_p + Z_UP * 14.4, tu_p + Z_UP * 20.6, 3.5, 0.16, 12, M["roof_red"], 2.8)
    # Recessed 3-story Renaissance windows along the courtyard, park AND both South U-wing gable facades!
    for wu in (-12.0, -6.0, 0.0, +6.0, +12.0):
        for wz0, wz1 in ((2.0, 4.2), (5.4, 7.6), (8.6, 10.6)):
            abox(wu, +1.68, wz0, wz1, 1.85, 0.22, M["bunt_sand"], 1.5)
            abox(wu, +1.63, wz0 + 0.16, wz1 - 0.16, 1.45, 0.16, M["glass_lt"], 1.4)
            abox(wu, +15.32, wz0, wz1, 1.85, 0.22, M["bunt_sand"], 1.5)
            abox(wu, +15.37, wz0 + 0.16, wz1 - 0.16, 1.45, 0.16, M["glass_lt"], 1.4)
    for su_w in (-17.5, +17.5):
        for du_w in (-3.2, 0.0, +3.2):
            for wz0, wz1 in ((2.0, 4.1), (5.3, 7.4), (8.4, 10.2)):
                abox(su_w + du_w, -17.58, wz0, wz1, 1.75, 0.24, M["bunt_sand"], 1.5)
                abox(su_w + du_w, -17.64, wz0 + 0.15, wz1 - 0.15, 1.35, 0.16, M["glass_lt"], 1.4)
    add_w50_sign(ab, apt(0.0, -18.5, 2.0), -av, 6.2, 1.55, "augustenau", M["atlas"], M["oak_dk"], 0.12)

    # Sweeping L-shaped Red-Clay Half-Timbered Vorburg Carriage Wing NW of palace (53658.4, 26892.2, ref_augustenau.jpg!)
    vp1 = fr.terrain_pt(53658.4, 26892.2, 0.0)
    vy1 = math.radians(-145.6)
    vu1, vv1 = Vector((math.cos(vy1), math.sin(vy1), 0.0)), Vector((-math.sin(vy1), math.cos(vy1), 0.0))
    add_uv_box(ab, vp1 + Z_UP * 1.0, Vector((42.0, 11.5, 11.5)), vy1, M["sand"], 3.6)
    add_uv_box(ab, vp1 + Z_UP * 8.2, Vector((42.4, 11.9, 3.2)), vy1, M["white"], 3.2)  # Half-timbered upper story!
    for fi in range(13):
        fu = -20.4 + fi * 3.4
        for sv_s in (-6.0, +6.0):
            add_uv_box(ab, vp1 + vu1 * fu + vv1 * sv_s + Z_UP * 8.2, Vector((0.24, 0.20, 3.2)), vy1, M["oak_dk"], 1.4)
            if fi < 12 and fi % 2 == 0:
                add_uv_box(ab, vp1 + vu1 * (fu + 1.7) + vv1 * (sv_s * 1.01) + Z_UP * 8.2, Vector((1.35, 0.16, 1.55)), vy1, M["glass_lt"], 1.4)
    add_hip_roof(ab, vp1, vu1, vv1, 43.6, 13.2, 9.8, 16.4, M["roof_red"], ridge_ratio=0.72, uv_s=3.4)

    # ------------------------------------------------------------------
    # 2. 1:1 BURGKIRCHE HERLESHAUSEN (53710.8, 26873.3, just 56m N of Schloss Augustenau!)
    #    EXACT MATCH TO ref_augustenau.jpg & sat_herleshausen.jpg:
    #    - Medieval stone hall nave w/ dark-slate steep roof & transverse gabled entrance wing
    #    - Massive buff-sandstone square tower crowned by ICONIC BULBOUS DARK-SLATE BAROQUE WELSCHE HAUBE
    #      (ONION CUPOLA) displaying crisp WHITE circular clock dials & slender lantern finial (H=33.5m!)
    # ------------------------------------------------------------------
    KCX, KCZ = 53710.8, 26873.3
    KY = tg4.height_at(KCX, KCZ)
    kyw = +0.12
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Stone hall nave (-3.5m west of tower, 18.5 x 11.5m, dark-slate gable roof!)
    kbox(-3.5, 0.0, -4.5, 9.2, 18.5, 11.5, M["wehr_stone"], 3.4)
    add_gable_roof(ab, kpt(-3.5, 0.0, 0.0), ku, kv, 19.6, 12.6, 9.2, 15.8, M["slate"], M["wehr_stone"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.5, -3.5, +1.5):
            kbox(wu, sv_s * 5.82, 2.8, 6.8, 1.65, 0.22, M["sand"], 1.5)
            kbox(wu, sv_s * 5.88, 3.0, 6.6, 1.25, 0.16, M["glass_lt"], 1.4)
    # Massive Buff-Sandstone Square Tower (lu=+8.2m, 8.4 x 8.4m) + BULBOUS DARK-SLATE BAROQUE WELSCHE HAUBE!
    ktw = kpt(+8.2, 0.0, 0.0)
    kbox(+8.2, 0.0, -4.5, 16.8, 8.4, 8.4, M["sand"], 3.4)
    # Flared dark-slate baroque bell-dome skirt -> bulbous Welsche Haube onion cupola -> open lantern -> finial!
    add_uv_cyl(ab, ktw + Z_UP * 16.6, ktw + Z_UP * 20.6, 4.95, 4.65, 8, M["slate"], 2.8)
    # Crisp WHITE circular clock dials directly on the lower dark-slate Welsche Haube drum (ref_augustenau.jpg!)
    for fd, ang_c in [(kv, 90.0), (-kv, -90.0), (ku, 0.0), (-ku, 180.0)]:
        ca = kyw + math.radians(ang_c)
        cp = ktw + Vector((4.86 * math.cos(ca), 4.86 * math.sin(ca), 18.8))
        add_w50_sign(ab, cp, fd, 1.95, 1.95, "clock_white", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, ktw + Z_UP * 20.5, ktw + Z_UP * 24.4, 4.75, 2.25, 8, M["slate"], 2.8)   # Bulbous dome!
    add_uv_cyl(ab, ktw + Z_UP * 24.3, ktw + Z_UP * 27.2, 2.15, 2.05, 8, M["slate"], 2.4)   # Octagonal lantern!
    add_uv_cyl(ab, ktw + Z_UP * 27.1, ktw + Z_UP * 30.8, 2.35, 0.14, 8, M["slate"], 2.4)   # Onion spire cap!
    ab.add_cyl(ktw + Z_UP * 30.5, ktw + Z_UP * 34.2, 0.09, 0.04, 6, M["gold"])

    # Blue Autobahn A 4 Herleshausen / Eisenach Gateway Sign on clear verge (53746, 26854)
    a4p = fr.terrain_pt(53746.0, 26854.0, 0.0)
    for sv_s in (-0.9, +0.9):
        ab.add_cyl(a4p + Vector((sv_s, 0.0, 0.0)), a4p + Vector((sv_s, 0.0, 3.2)), 0.06, 0.06, 6, M["galv"])
    add_w50_sign(ab, a4p + Z_UP * 2.55, Vector((0.0, -1.0, 0.0)), 2.8, 1.05, "a4_herleshausen", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses along Bahnhofstrasse & Borngasse!
    hero_fw_hrl = [
        (53689.3, 26859.2, 21.0,  7.5, -170.4, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (53765.4, 26885.0, 15.4,  9.1,   -8.5, 9.2, 3.8, M["oak_red"], M["cream"]),
        (53782.9, 26913.7, 17.0, 12.0, +109.2, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (53623.9, 26921.7, 18.6, 12.0,  +89.6, 8.8, 3.8, M["oak_red"], M["white"]),
        (53629.8, 26888.1, 21.0, 12.0,  +95.9, 9.2, 4.4, M["oak_dk"],  M["cream"]),
        (53759.8, 26855.7, 21.0, 12.0,  +39.1, 9.2, 4.0, M["oak_red"], M["ochre"]),
        (53772.3, 26860.0, 21.0,  7.0, -111.1, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (53676.7, 26837.5, 16.6, 12.0,  +94.6, 9.2, 4.4, M["oak_red"], M["cream"]),
        (53800.3, 26902.4, 15.2,  6.2,  +73.9, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (53732.5, 26830.8, 18.5, 12.0,  +88.9, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hrl:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Herleshausen blocks inside tight mask [53530..53830, 26710..27015]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (53530.0 <= bcx <= 53830.0 and 26710.0 <= bcz <= 27015.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 34.0 or math.hypot(bcx - KCX, bcz - KCZ) < 22.0:
            continue
        if math.hypot(bcx - 53658.4, bcz - 26892.2) < 25.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_hrl):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HRL] Built 1:1 Schloss Augustenau + Vorburg + Burgkirche (Welsche Haube!) + A 4 sign + 10 Fachwerk + {built} rich blocks", flush=True)
    return export_w50_glb(ab, mats, "Herleshausen_Schloss_Augustenau", "herleshausen_schloss_augustenau")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave50_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_abterode.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_germerode.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_netra.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_herleshausen.json"))

    results = {}
    results["meissner_abterode_kirche"]        = build_abterode(scene["abterode"], tg1)
    results["kloster_germerode_1145"]          = build_germerode(scene["germerode"], tg2)
    results["ringgau_netra_schloss"]           = build_netra(scene["netra"], tg3)
    results["herleshausen_schloss_augustenau"] = build_herleshausen(scene["herleshausen"], tg4)

    print("\n=== WAVE 50 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

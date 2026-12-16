#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 64 --
1686 Huguenot Heritage, Ringgau, Schwalm & Haunetal (+ 1350 Burg Hauneck!):
  1. hofgeismar_carlsdorf_1686_hugenotten.glb (radius: 1900)
       (1:1 1686 Hugenottenkirche Carlsdorf: cream-plastered Huguenot hall church w/ round-arched Baroque
        windows, hipped dark-slate roof & octagonal slate cupola Dachreiter + HUGENOTTENDORF CARLSDORF 1686
        plaque + planned straight colonist-street 3D Hessian Fachwerk farmhouses!)
  2. ringgau_datterode_kirche_b7.glb (radius: 1900)
       (1:1 Ev. Kirche Datterode: fortified sandstone choir tower, timbered/slate bell loft & 28.5m spire +
        Ringgau Fachwerk village + crisp yellow B 7 / B 400 federal highway sign!)
  3. schrecksbach_schwalm_fachwerk.glb (radius: 2000)
       (1:1 Ev. Kirche Schrecksbach: fortified stone tower, curved 2-tier dark-slate Welsche Haube cupola &
        bright red-tile nave + rich iconic Schwalm Rotkaeppchenland 3D Fachwerk + yellow B 254 highway sign!)
  4. haunetal_neukirchen_burg_hauneck.glb (radius: 2800)
       (1:1 Ev. Kirche Neukirchen matching ref_neukirchen.jpg: soaring 51.5m Fuenfknopfturm Gothic spire
        flanked by 4 corner witch-hat spirelets Ecktuerme, Konrad-Zuse-Platz plaque & Haunetal Fachwerk!)
  5. haunetal_burg_hauneck_1350.glb (radius: 3200 -- surgical standalone 525 m Stoppelsberg summit ruin!)
       (1:1 1350 Burg Hauneck matching ref_burg_hauneck.jpg & sat_burg_hauneck.jpg: pentagonal coursed-stone
        fortress Ringmauer crowning the 525 m volcanic cone, pointed Gothic sandstone entrance archway,
        weathered Palas walls & surviving medieval Bergfried keep!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave64_v300"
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
    "hofgeismar_carlsdorf_1686_hugenotten": (1820.00, -26240.00),
    "ringgau_datterode_kirche_b7":          (43740.00, 14400.00),
    "schrecksbach_schwalm_fachwerk":        (-7810.00, 46690.00),
    "haunetal_neukirchen_burg_hauneck":     (21010.00, 53395.00),
    "haunetal_burg_hauneck_1350":           (21465.80, 55558.40),
}

# Signage Atlas UV Table (w64_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W64_UV = {
    "carlsdorf_1686":    (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "datterode_kirche":  (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":       (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "b7_b400_datterode": (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "schrecksbach_kir":  (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":       (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "b254_schrecksbach": (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "neukirchen_kirche": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "burg_hauneck_1350": (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "zuse_neukirchen":   (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w64_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W64_UV[key]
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


def export_w64_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W64] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w64_mats(prefix: str):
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
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w64_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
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
# SECTOR 1: hofgeismar_carlsdorf_1686_hugenotten.glb (radius: 1900)
# ==============================================================================
def build_carlsdorf(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hofgeismar_carlsdorf_1686_hugenotten"], tg1)
    mats, M = build_w64_mats("CRD")
    ab = ArchBuilder()

    # 1:1 1686 HUGENOTTENKIRCHE CARLSDORF @ exact HVBG (1791.6, -26183.7, yaw_b=+108.0deg!)
    # Cream/limestone Huguenot Baroque hall church w/ tall round-arched windows, dark-slate hip roof &
    # distinctive octagonal dark-slate ridge cupola (Dachreiter, H=23.5m) + HUGENOTTENDORF CARLSDORF * 1686 plaque!
    HCX, HCZ = 1791.6, -26183.7
    HY = tg1.height_at(HCX, HCZ)
    hyw = math.radians(+108.0)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    hbox(0.0, 0.0, -4.0, 0.9, 24.0, 16.0, M["pave"], 4.2)
    hbox(0.0, 0.0, -4.0, 1.8, 17.4, 10.6, M["sand"], 3.0)  # Limestone ashlar base plinth!
    hbox(0.0, 0.0, 1.8, 8.6, 17.0, 10.2, M["cream"], 3.4)  # Classic Huguenot cream-plastered hall!
    # Sandstone corner quoins + cornice + steep dark-slate Baroque hipped roof!
    for su_q in (-8.35, +8.35):
        for sv_q in (-4.95, +4.95):
            hbox(su_q, sv_q, 1.8, 8.6, 0.65, 0.65, M["sand"], 2.0)
    hbox(0.0, 0.0, 8.5, 8.85, 17.6, 10.8, M["sill"], 2.6)
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 18.2, 11.4, 8.8, 15.2, M["slate"], ridge_ratio=0.58, uv_s=3.2)
    # Symmetrical Baroque arched Huguenot church windows along both flanks + portal on street end (-hu)!
    for sv_s in (-1.0, 1.0):
        for wu in (-5.2, 0.0, +5.2):
            hbox(wu, sv_s * 5.16, 2.4, 7.2, 1.85, 0.24, M["sand"], 1.6)
            hbox(wu, sv_s * 5.24, 2.7, 6.9, 1.38, 0.16, M["glass_lt"], 1.4)
    hbox(-8.58, 0.0, 0.9, 4.4, 0.34, 2.4, M["sand"], 1.6)
    hbox(-8.66, 0.0, 0.9, 4.0, 0.22, 1.75, M["oak_dk"], 1.4)
    # Central Octagonal Dark-Slate Huguenot Ridge Bell Cupola (Dachreiter, H=23.6m!)
    dr = hpt(0.0, 0.0, 0.0)
    add_uv_cyl(ab, dr + Z_UP * 14.5, dr + Z_UP * 18.4, 2.15, 2.05, 8, M["slate"], 2.4)
    for fd, off in [(hu, hu * 2.15), (-hu, -hu * 2.15), (hv, hv * 2.15), (-hv, -hv * 2.15)]:
        add_w64_sign(ab, dr + off + Z_UP * 16.6, fd, 1.35, 1.35, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, dr + Z_UP * 18.3, dr + Z_UP * 20.8, 2.45, 1.45, 8, M["slate"], 2.4)
    add_uv_cyl(ab, dr + Z_UP * 20.7, dr + Z_UP * 23.6, 1.50, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(dr + Z_UP * 23.4, dr + Z_UP * 25.8, 0.07, 0.03, 6, M["gold"])
    add_w64_sign(ab, hpt(-8.90, 0.0, 5.2), -hu, 5.6, 1.35, "carlsdorf_1686", M["atlas"], M["oak_dk"], 0.12)
    add_w64_sign(ab, hpt(0.0, -5.45, 1.8), -hv, 5.6, 1.35, "carlsdorf_1686", M["atlas"], M["oak_dk"], 0.12)

    # 10 Planned Straight-Street 1686 Huguenot Colonist 3D Fachwerk Farmhouses along Hugenottenstrasse!
    hero_fw_cd = [
        (1844.8, -26171.0, 19.5, 11.8,  +18.2,  9.4, 4.6, M["oak_dk"],  M["white"]),
        (1789.5, -26149.2, 19.5, 11.8, +111.5,  9.4, 4.4, M["oak_red"], M["cream"]),
        (1763.1, -26238.8, 19.5, 11.8,  +17.8,  9.4, 4.0, M["oak_dk"],  M["ochre"]),
        (1787.8, -26277.7, 19.5, 11.8,  +16.7,  9.4, 4.6, M["oak_red"], M["white"]),
        (1830.6, -26315.0, 19.5, 11.8,  +23.3,  9.4, 3.8, M["oak_dk"],  M["cream"]),
        (1722.2, -26283.4, 19.0, 11.6,   -6.0,  9.4, 3.8, M["oak_red"], M["ochre"]),
        (1700.3, -26123.0, 19.0, 11.6, -162.8,  8.6, 3.8, M["oak_dk"],  M["white"]),
        (1832.7, -26265.7, 15.2, 11.5,  -83.0,  7.4, 3.8, M["oak_red"], M["cream"]),
        (1775.7, -26177.7, 16.5, 11.5, -162.0,  9.2, 4.0, M["oak_dk"],  M["white"]),
        (1704.6, -26364.4, 19.0, 11.2,  +23.4,  7.6, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_cd:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (1685.0 <= bcx <= 1985.0 and -26390.0 <= bcz <= -26120.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 17.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_cd):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[CRD] Built 1:1 1686 Hugenottenkirche Carlsdorf + 10 Colonist Fachwerk + {built} homes", flush=True)
    return export_w64_glb(ab, mats, "Hofgeismar_Carlsdorf_1686", "hofgeismar_carlsdorf_1686_hugenotten")


# ==============================================================================
# SECTOR 2: ringgau_datterode_kirche_b7.glb (radius: 1900)
# ==============================================================================
def build_datterode(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["ringgau_datterode_kirche_b7"], tg2)
    mats, M = build_w64_mats("DAT")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE DATTERODE @ exact HVBG (43729.6, 14393.0, tot=28.1m, yaw_b=-5.6deg!)
    DCX, DCZ = 43729.6, 14393.0
    DY = tg2.height_at(DCX, DCZ)
    dyw = math.radians(-5.6)
    du, dv = Vector((math.cos(dyw), math.sin(dyw), 0.0)), Vector((-math.sin(dyw), math.cos(dyw), 0.0))

    def dpt(lu, lv, lz):
        return fr.pt(DCX, DCZ, DY) + du * lu + dv * lv + Z_UP * lz

    def dbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, dpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), dyw, mid, uv_sc)

    dbox(0.0, 0.0, -4.5, 1.0, 34.0, 20.0, M["pave"], 4.4)
    dbox(-2.5, 0.0, -4.5, 10.2, 20.5, 12.6, M["wehr_stone"], 3.2)
    add_gable_roof(ab, dpt(-2.5, 0.0, 0.0), du, dv, 21.6, 13.8, 10.2, 17.2, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-11.0, -5.2, +0.6, +6.2):
            dbox(bu, sv_s * 6.75, -4.0, 9.2, 0.92, 0.95, M["sand"], 2.4)
        for wu in (-8.1, -2.3, +3.4):
            dbox(wu, sv_s * 6.36, 2.4, 8.6, 1.72, 0.26, M["sand"], 1.6)
            dbox(wu, sv_s * 6.44, 2.7, 8.3, 1.28, 0.18, M["glass_lt"], 1.4)
    # Fortified Sandstone Choir Tower (+10.0m) + Overhanging Timbered/Slate Bell Loft + Octagonal Spire (29.8m)!
    dt = dpt(+10.0, 0.0, 0.0)
    dbox(+10.0, 0.0, -4.5, 14.8, 8.4, 8.4, M["wehr_stone"], 3.2)
    dbox(+10.0, 0.0, 14.8, 19.4, 9.0, 9.0, M["waldeck_slate"], 2.8)
    for fd, off in [(du, du * 4.58), (-du, -du * 4.58), (dv, dv * 4.58), (-dv, -dv * 4.58)]:
        add_w64_sign(ab, dt + off + Z_UP * 17.2, fd, 2.0, 2.0, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, dt + Z_UP * 19.3, dt + Z_UP * 29.8, 4.45, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(dt + Z_UP * 29.5, dt + Z_UP * 32.6, 0.08, 0.04, 6, M["gold"])
    add_w64_sign(ab, dpt(-2.3, -6.62, 1.85), -dv, 4.2, 1.18, "datterode_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w64_sign(ab, dpt(-2.3, +6.62, 1.85), +dv, 4.2, 1.18, "datterode_kirche", M["atlas"], M["oak_dk"], 0.12)

    # Yellow B 7 / B 400 Datterode Federal Highway Sign on clear verge (43772, 14474)!
    b7 = fr.terrain_pt(43772.0, 14474.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(b7 + Vector((su_s, 0.0, -1.0)), b7 + Vector((su_s, 0.0, 3.6)), 0.07, 0.07, 6, M["galv"])
    add_w64_sign(ab, b7 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "b7_b400_datterode", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_dt = [
        (43781.7, 14334.9, 19.5, 11.8,  -82.8, 9.6, 3.8, M["oak_dk"],  M["white"]),
        (43791.8, 14362.5, 19.0, 11.6,  +22.1, 8.9, 4.6, M["oak_red"], M["cream"]),
        (43738.0, 14430.7, 19.5, 11.8,  -17.4, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (43742.3, 14455.0, 19.5, 11.8, -107.4, 9.6, 3.8, M["oak_red"], M["white"]),
        (43661.4, 14478.0, 19.0, 11.6,  -84.3, 9.6, 3.8, M["oak_dk"],  M["cream"]),
        (43651.4, 14516.8, 19.0, 11.6,  -89.4, 9.1, 3.8, M["oak_red"], M["ochre"]),
        (43877.9, 14493.5, 19.5, 11.8,   -4.7, 9.6, 3.8, M["oak_dk"],  M["white"]),
        (43614.4, 14397.6, 19.0, 11.6,  -12.2, 9.4, 3.8, M["oak_red"], M["cream"]),
        (43813.4, 14253.0, 19.0, 11.6,  +34.2, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (43586.0, 14460.6, 18.5, 11.4,  +75.8, 7.6, 4.3, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_dt:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (43575.0 <= bcx <= 43905.0 and 14250.0 <= bcz <= 14540.0):
            continue
        if math.hypot(bcx - DCX, bcz - DCZ) < 25.0 or math.hypot(bcx - 43772.0, bcz - 14474.0) < 10.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_dt):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[DAT] Built 1:1 Ev. Kirche Datterode + B 7/B 400 sign + 10 Fachwerk + {built} Ringgau homes", flush=True)
    return export_w64_glb(ab, mats, "Ringgau_Datterode_Kirche_B7", "ringgau_datterode_kirche_b7")


# ==============================================================================
# SECTOR 3: schrecksbach_schwalm_fachwerk.glb (radius: 2000)
# ==============================================================================
def build_schrecksbach(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["schrecksbach_schwalm_fachwerk"], tg3)
    mats, M = build_w64_mats("SCH")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE SCHRECKSBACH @ exact HVBG (-7801.5, 46691.1, tot=25.3m, yaw_b=-156.9deg!)
    SCX, SCZ = -7801.5, 46691.1
    SY = tg3.height_at(SCX, SCZ)
    syw = math.radians(-156.9)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    sbox(0.0, 0.0, -4.5, 1.0, 34.0, 20.0, M["pave"], 4.4)
    sbox(-2.5, 0.0, -4.5, 10.4, 21.0, 12.8, M["bunt_sand"], 3.2)
    add_hip_roof(ab, spt(-2.5, 0.0, 0.0), su, sv, 22.0, 13.8, 10.4, 17.6, M["roof_red"], ridge_ratio=0.64, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-11.2, -5.4, +0.4, +6.2):
            sbox(bu, sv_s * 6.85, -4.0, 9.4, 0.92, 0.95, M["sand"], 2.4)
        for wu in (-8.3, -2.5, +3.3):
            sbox(wu, sv_s * 6.46, 2.4, 8.6, 1.72, 0.26, M["sand"], 1.6)
            sbox(wu, sv_s * 6.54, 2.7, 8.3, 1.28, 0.18, M["glass_lt"], 1.4)
    # Fortified Buntsandstein Tower (+10.0m) + 2-Tier Dark-Slate Baroque Welsche Haube Cupola (29.6m)!
    st = spt(+10.0, 0.0, 0.0)
    sbox(+10.0, 0.0, -4.5, 16.4, 8.6, 8.6, M["bunt_sand"], 3.2)
    sbox(+10.0, 0.0, 16.2, 16.75, 9.2, 9.2, M["sand"], 2.6)
    for fd, off in [(su, su * 4.38), (-su, -su * 4.38), (sv, sv * 4.38), (-sv, -sv * 4.38)]:
        add_w64_sign(ab, st + off + Z_UP * 13.8, fd, 2.0, 2.0, "clock_white", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, st + Z_UP * 16.6, st + Z_UP * 20.8, 4.6, 3.0, 8, M["slate"], 2.6)
    add_uv_cyl(ab, st + Z_UP * 20.7, st + Z_UP * 24.4, 2.7, 2.5, 8, M["slate"], 2.4)
    add_uv_cyl(ab, st + Z_UP * 24.3, st + Z_UP * 29.8, 2.9, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(st + Z_UP * 29.5, st + Z_UP * 32.6, 0.08, 0.04, 6, M["gold"])
    add_w64_sign(ab, spt(-2.5, -6.72, 1.85), -sv, 4.2, 1.18, "schrecksbach_kir", M["atlas"], M["oak_dk"], 0.12)
    add_w64_sign(ab, spt(-2.5, +6.72, 1.85), +sv, 4.2, 1.18, "schrecksbach_kir", M["atlas"], M["oak_dk"], 0.12)

    # Yellow B 254 Schrecksbach / Rotkaeppchenland Sign on clear verge (-7838, 46635)!
    b254 = fr.terrain_pt(-7838.0, 46635.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(b254 + Vector((su_s, 0.0, -1.0)), b254 + Vector((su_s, 0.0, 3.6)), 0.07, 0.07, 6, M["galv"])
    add_w64_sign(ab, b254 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "b254_schrecksbach", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Iconic Richly Timbered SCHWALM (Rotkaeppchenland!) Overhanging 3D Fachwerk Farmhouses!
    hero_fw_sc = [
        (-7828.1, 46663.4, 19.5, 11.8,  +38.3, 9.6, 4.2, M["oak_red"], M["white"]),
        (-7852.9, 46651.1, 19.5, 11.8,  +49.2, 9.6, 3.8, M["oak_dk"],  M["cream"]),
        (-7778.8, 46617.5, 19.5, 11.8,  -50.8, 9.4, 4.6, M["oak_red"], M["ochre"]),
        (-7757.8, 46637.1, 19.0, 11.6, -127.4, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-7757.1, 46593.1, 19.0, 11.6, +135.5, 8.8, 3.8, M["oak_red"], M["cream"]),
        (-7896.9, 46605.6, 19.5, 11.8,  +37.0, 9.6, 3.8, M["oak_dk"],  M["white"]),
        (-7870.0, 46757.2, 19.5, 11.8,  +24.9, 9.6, 4.1, M["oak_red"], M["cream"]),
        (-7891.3, 46565.5, 19.5, 11.8, +144.6, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (-7928.3, 46627.3, 19.0, 10.5, +148.5, 9.4, 3.8, M["oak_red"], M["white"]),
        (-7732.6, 46828.1, 19.0, 11.6,  +94.4, 9.4, 3.8, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sc:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-7960.0 <= bcx <= -7665.0 and 46545.0 <= bcz <= 46835.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 25.0 or math.hypot(bcx - (-7838.0), bcz - 46635.0) < 10.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_sc):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SCH] Built 1:1 Ev. Kirche Schrecksbach + B 254 sign + 10 Schwalm Fachwerk + {built} homes", flush=True)
    return export_w64_glb(ab, mats, "Schrecksbach_Schwalm_Fachwerk", "schrecksbach_schwalm_fachwerk")


# ==============================================================================
# SECTOR 4A: haunetal_neukirchen_burg_hauneck.glb (radius: 2800)
# ==============================================================================
def build_neukirchen(s4a_data, tg4a):
    clear_scene()
    fr = LocalFrame(*ANCHORS["haunetal_neukirchen_burg_hauneck"], tg4a)
    mats, M = build_w64_mats("NEU")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE NEUKIRCHEN (HAUNETAL) @ exact HVBG (21015.4, 53323.0, tot=51.5m, yaw_b=-179.3deg!)
    # EXACT MATCH TO ref_neukirchen.jpg: soaring 51.5m FUENFKNOPFTURM (tall central dark-slate needle spire
    # flanked by 4 miniature corner witch-hat spirelets Ecktuerme!) crowning cream-plastered hall nave!
    NCX, NCZ = 21015.4, 53323.0
    NY = tg4a.height_at(NCX, NCZ)
    nyw = math.radians(-179.3)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    nbox(0.0, 0.0, -4.5, 1.0, 38.0, 22.0, M["pave"], 4.4)
    # Warm cream/ochre plastered hall nave w/ sandstone quoins & steep dark-slate gable roof (ref_neukirchen.jpg!)
    nbox(-3.0, 0.0, -4.5, 11.4, 24.0, 13.6, M["cream"], 3.4)
    add_gable_roof(ab, npt(-3.0, 0.0, 0.0), nu, nv, 25.0, 14.8, 11.4, 19.2, M["slate"], M["cream"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for bu in (-13.5, -7.0, -0.5, +6.0):
            nbox(bu, sv_s * 7.20, -4.0, 10.4, 0.95, 0.95, M["sand"], 2.4)
        for wu in (-10.2, -3.8, +2.8):
            nbox(wu, sv_s * 6.86, 2.6, 9.4, 1.85, 0.26, M["sand"], 1.6)
            nbox(wu, sv_s * 6.94, 2.9, 9.1, 1.38, 0.18, M["glass_lt"], 1.4)
    # ICONIC 51.5m FUENFKNOPFTURM TOWER (+11.0m, 9.6x9.6m, 4 corner witch-hat spirelets + towering needle spire!)
    nt = npt(+11.0, 0.0, 0.0)
    nbox(+11.0, 0.0, -4.5, 21.8, 9.6, 9.6, M["wehr_stone"], 3.2)
    nbox(+11.0, 0.0, 21.6, 26.2, 10.1, 10.1, M["slate"], 2.8)
    for fd, off in [(nu, nu * 5.12), (-nu, -nu * 5.12), (nv, nv * 5.12), (-nv, -nv * 5.12)]:
        add_w64_sign(ab, nt + off + Z_UP * 23.9, fd, 2.2, 2.2, "clock_black", M["atlas"], M["dark"], 0.12)
    # 4 Signature Corner Witch-Hat Spirelets (Ecktuerme @ corners +-4.2m, z=26..35.5m, ref_neukirchen.jpg!)
    for su_c in (-4.1, +4.1):
        for sv_c in (-4.1, +4.1):
            cp = npt(+11.0 + su_c, sv_c, 0.0)
            add_uv_cyl(ab, cp + Z_UP * 25.8, cp + Z_UP * 29.2, 1.15, 1.05, 8, M["slate"], 2.0)
            add_uv_cyl(ab, cp + Z_UP * 29.1, cp + Z_UP * 35.8, 1.25, 0.08, 8, M["slate"], 2.0)
            ab.add_cyl(cp + Z_UP * 35.6, cp + Z_UP * 37.2, 0.04, 0.02, 4, M["gold"])
    # Soaring Central 8-Sided Dark-Slate Needle Spire (26.0..51.5m + golden weathercock to 54.5m!)
    add_uv_cyl(ab, nt + Z_UP * 26.0, nt + Z_UP * 51.5, 3.65, 0.18, 8, M["slate"], 2.8)
    ab.add_cyl(nt + Z_UP * 51.2, nt + Z_UP * 54.6, 0.09, 0.04, 6, M["gold"])
    add_w64_sign(ab, npt(-3.8, -7.12, 1.85), -nv, 4.4, 1.20, "neukirchen_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w64_sign(ab, npt(-3.8, +7.12, 1.85), +nv, 4.4, 1.20, "neukirchen_kirche", M["atlas"], M["oak_dk"], 0.12)

    # Konrad-Zuse-Platz Heritage Monument Plaque (21024, 53465) celebrating German computer pioneer Konrad Zuse!
    zp = fr.terrain_pt(21024.0, 53465.0, 0.0)
    for su_s in (-1.6, +1.6):
        ab.add_cyl(zp + Vector((su_s, 0.0, -1.0)), zp + Vector((su_s, 0.0, 3.4)), 0.07, 0.07, 6, M["galv"])
    add_w64_sign(ab, zp + Z_UP * 2.65, Vector((0.0, -1.0, 0.0)), 4.2, 1.15, "zuse_neukirchen", M["atlas"], M["dark"], 0.10, double_sided=True)

    hero_fw_nk = [
        (21064.1, 53367.6, 19.5, 11.8,  +63.7, 9.6, 4.5, M["oak_dk"],  M["white"]),
        (21020.1, 53412.8, 19.5, 11.8, -173.9, 9.2, 4.7, M["oak_red"], M["cream"]),
        (21014.4, 53397.3, 19.0, 11.6,   +1.1, 9.6, 3.8, M["oak_dk"],  M["ochre"]),
        (21047.7, 53408.1, 19.5, 11.8,  -89.8, 9.6, 3.8, M["oak_red"], M["white"]),
        (21058.5, 53327.1, 19.0, 11.6,  +92.3, 9.6, 3.8, M["oak_dk"],  M["cream"]),
        (21101.1, 53371.1, 19.5, 11.8, +167.9, 9.6, 3.8, M["oak_red"], M["ochre"]),
        (20900.4, 53315.6, 19.5, 11.8, -117.3, 9.6, 4.8, M["oak_dk"],  M["white"]),
        (20956.4, 53503.0, 19.0, 11.6, +176.1, 8.8, 3.8, M["oak_red"], M["cream"]),
        (20984.6, 53550.8, 19.0, 11.6,   -9.6, 9.0, 3.8, M["oak_dk"],  M["white"]),
        (20867.2, 53563.2, 18.5, 11.4,  -83.2, 8.4, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_nk:
        add_3d_fachwerk_house(ab, fr, tg4a, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4a_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (20855.0 <= bcx <= 21165.0 and 53230.0 <= bcz <= 53565.0):
            continue
        if math.hypot(bcx - NCX, bcz - NCZ) < 28.0 or math.hypot(bcx - 21024.0, bcz - 53465.0) < 10.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_nk):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4a, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NEU] Built 1:1 Ev. Kirche Neukirchen (51.5m Fuenfknopfturm!) + Konrad-Zuse-Platz + 10 Fachwerk + {built} homes", flush=True)
    return export_w64_glb(ab, mats, "Haunetal_Neukirchen_Burg_Hauneck", "haunetal_neukirchen_burg_hauneck")


# ==============================================================================
# SECTOR 4B (Surgical Standalone Split): haunetal_burg_hauneck_1350.glb (radius: 3200!!)
# ==============================================================================
def build_burg_hauneck(s4b_data, tg4b):
    clear_scene()
    BCX, BCZ = ANCHORS["haunetal_burg_hauneck_1350"]
    fr = LocalFrame(BCX, BCZ, tg4b)
    mats, M = build_w64_mats("BHK")
    ab = ArchBuilder()

    # 1:1 1350 BURG HAUNECK ON 525 m STOPPELSBERG VOLCANIC PEAK (ref_burg_hauneck.jpg & sat_burg_hauneck.jpg!)
    # Pentagonal coursed-sandstone fortress Ringmauer (-10m volcanic cliff skirts!), pointed Gothic entrance
    # gateway archway, weathered Palas ruin w/ deep window cutouts & surviving medieval Bergfried keep!
    BY = tg4b.height_at(BCX, BCZ)
    byw = math.radians(+143.2)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # Castle courtyard stone terrace (-10m steep Stoppelsberg cone skirt!)
    bbox(0.0, 0.0, -10.0, 0.8, 28.0, 24.0, M["pave"], 4.4)
    # Surviving Medieval Square Sandstone Bergfried / Lookout Keep (exact HVBG 7.6x6.7m, H=16.5m w/ battlements!)
    bbox(0.0, +2.0, -10.0, 15.2, 8.2, 7.6, M["wehr_stone"], 3.0)
    bbox(0.0, +2.0, 15.0, 15.6, 8.8, 8.2, M["sand"], 2.4)
    for su_m in (-3.6, -1.2, +1.2, +3.6):
        bbox(su_m, -1.7, 15.6, 16.9, 1.2, 0.85, M["wehr_stone"], 2.0)
        bbox(su_m, +5.7, 15.6, 16.9, 1.2, 0.85, M["wehr_stone"], 2.0)
    # Weathered Palas Ruin Walls w/ deep recessed window cutouts (ref_burg_hauneck.jpg left!)
    bbox(-11.5, 0.0, -10.0, 9.8, 3.2, 22.0, M["wehr_stone"], 3.0)
    for wv, wz in ((-5.5, 6.2), (+4.5, 5.8), (-2.0, 2.8)):
        bbox(-13.15, wv, wz, wz + 2.4, 0.45, 1.45, M["dark"], 1.4)
    # Flanking Curtain Walls (Ringmauer: north +11.5, east +13.5!)
    bbox(+1.0, +11.4, -10.0, 7.8, 26.0, 2.2, M["wehr_stone"], 3.0)
    bbox(+13.2, +2.5, -10.0, 7.4, 2.2, 18.0, M["wehr_stone"], 3.0)
    # ICONIC POINTED GOTHIC CASTLE GATEWAY ARCHWAY on south approach (-11.2m, ref_burg_hauneck.jpg!)
    bbox(-5.5, -11.2, -10.0, 8.6, 12.0, 2.4, M["wehr_stone"], 3.0)
    bbox(+8.8, -11.2, -10.0, 7.4, 9.6, 2.4, M["wehr_stone"], 3.0)
    bbox(+2.2, -11.2, 5.2, 7.6, 4.6, 2.35, M["sand"], 2.4)  # Arch lintel leaving 3.8m wide x 5.2m tall open gate!
    for su_h in (+0.6, +3.8):
        bbox(su_h, -11.2, 4.2, 5.4, 0.95, 2.25, M["sand"], 1.8)
    # Stone plaque beside gateway: "BURGRUINE HAUNECK * 1350 | STOPPELSBERG 525 m"
    add_w64_sign(ab, bpt(-5.5, -12.50, 3.4), -bv, 5.4, 1.35, "burg_hauneck_1350", M["atlas"], M["oak_dk"], 0.12)

    print("[BHK] Built standalone surgical 1:1 1350 Burg Hauneck (Stoppelsberg 525m!) w/ Gothic gate arch & Bergfried!", flush=True)
    return export_w64_glb(ab, mats, "Haunetal_Burg_Hauneck_1350", "haunetal_burg_hauneck_1350")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave64_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_carlsdorf.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_datterode.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_schrecksbach.json"))
    tg4a = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_neukirchen.json"))
    tg4b = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_burg_hauneck.json"))

    results = {}
    results["hofgeismar_carlsdorf_1686_hugenotten"] = build_carlsdorf(scene["carlsdorf"], tg1)
    results["ringgau_datterode_kirche_b7"]          = build_datterode(scene["datterode"], tg2)
    results["schrecksbach_schwalm_fachwerk"]        = build_schrecksbach(scene["schrecksbach"], tg3)
    results["haunetal_neukirchen_burg_hauneck"]     = build_neukirchen(scene["neukirchen"], tg4a)
    results["haunetal_burg_hauneck_1350"]           = build_burg_hauneck(scene["burg_hauneck"], tg4b)

    print("\n=== WAVE 64 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

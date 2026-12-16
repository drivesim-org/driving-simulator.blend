#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 97 --
4 Uncovered North Hesse Heritage Mega-Tiles (3.0-4.4 km clear of all 448 landmarks!):
  1. bebra_asmushausen_kirche.glb (radius: 2000)
       (1:1 15th-c. Late-Gothic Ev. Pfarrkirche Asmushausen matching ref_asmushausen_0.jpg:
        towerless medieval hall church w/ 3/8 polygonal east apse, rough ochre stucco-over-rubble
        walls, red/yellow Buntsandstein corner quoins, weathered brown-terracotta clay tile hipped
        roof, tall Gothic lancets, miniature arched niche w/ carved medieval stone cross (Steinkreuz)
        & twin 2-light Gothic tracery apse windows + B 27 sign + 10 Fachwerk + HVBG village!)
  2. philippsthal_heimboldshausen_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Heimboldshausen matching ref_heimboldshausen_0.jpg & tower_0/1.jpg:
        rough-hewn red Buntsandstein nave crowned by THREE side-by-side steep white-plaster
        dark-timber FACHWERK CROSS-GABLES w/ crimson-painted beam ends, projecting entrance transept
        w/ curved copper-green ogival door canopy & stone steps, massive medieval square red-sandstone
        east tower -> octagonal dark-slate belfry w/ crimson trim & white square clocks -> octagonal
        dome, slate lantern & spire cross + hipped sandstone porch + B 62 sign + 10 Fachwerk!)
  3. knuellwald_appenfeld_efzetal.glb (radius: 2000)
       (1:1 Knuellwald-Appenfeld Efzetal historic village core matching ref_appenfeld_0.jpg:
        Alte Dorfschule / Dorfgemeinschaftshaus Appenfeld w/ 3D dark-oak Fachwerk upper floor,
        stone plinth, hipped terracotta roof & octagonal slate bell-clock Dachreiter cupola,
        historic white Hessian Trafoturm beside L 3152 + L 3152 Efzetal sign + 10 Fachwerk!)
  4. fuldatal_wahnhausen_kirche.glb (radius: 2000)
       (1:1 1778/1899 Ev. Kirche Wahnhausen matching ref_wahnhausen_0.jpg & denkmalpflege-hessen.de:
        rough-coursed warm rubble-stone 1778 west nave, hipped slate entrance Vordach over 4 stone
        steps & arched planked oak door, blue-grey scalloped slate west gable w/ tiny arched brown
        attic window, sturdy square blue-grey slate Dachreiter belfry tower w/ arched louvers, deep
        eaves, bell-curved pyramid cap & golden globe/cross, plus 1899 Neo-Gothic red-tile cross
        transept & 3/8 polygonal east apse + B 3 Fuldatal sign + 10 Fachwerk + HVBG village!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave97_v300"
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
    "bebra_asmushausen_kirche":            (29550.50,  26584.90),
    "philippsthal_heimboldshausen_kirche": (39136.40,  43871.00),
    "knuellwald_appenfeld_efzetal":        ( 5813.70,  34654.00),
    "fuldatal_wahnhausen_kirche":          (11545.20, -12533.20),
}

# Signage Atlas UV Table (w97_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W97_UV = {
    "asmus_kir":            (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "heimb_kir":            (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":          (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "appen_dgh":            (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "wahn_kir":             (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":          (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "sign_asmushausen":     (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sign_heimboldshausen": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "sign_appenfeld":       (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "sign_wahnhausen":      (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w97_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W97_UV[key]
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


def add_verge_sign(ab, fr, wx, wz, key, mat_atlas, mat_galv, face_vec=Vector((0.0, -1.0, 0.0)), w=3.8, h=1.15):
    pt = fr.terrain_pt(wx, wz, 0.0)
    fn = face_vec.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    for su_s in (-w * 0.34, +w * 0.34):
        ab.add_cyl(pt + rv * su_s - Z_UP * 1.0, pt + rv * su_s + Z_UP * 2.28, 0.07, 0.07, 6, mat_galv)
    add_w97_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_diag_beam(ab, p0: Vector, p1: Vector, thick: float, mat: int):
    d = p1 - p0
    L = d.length
    if L < 1e-4:
        return
    u = d / L
    up = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    v = u.cross(up).normalized()
    w = v.cross(u).normalized()
    ht = thick * 0.5
    c0 = [p0 - v * ht - w * ht, p0 + v * ht - w * ht, p0 + v * ht + w * ht, p0 - v * ht + w * ht]
    c1 = [p1 - v * ht - w * ht, p1 + v * ht - w * ht, p1 + v * ht + w * ht, p1 - v * ht + w * ht]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
    ab.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
    ab.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)


def build_w97_mats(tag="W97"):
    mats, M = [], {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    add("bunt_sand",   make_pbr_mat(f"{tag}_BuntSand",   os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    add("pave",        make_pbr_mat(f"{tag}_Pave",       os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    add("sand",        make_pbr_mat(f"{tag}_Sand",       os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    add("wehr_stone",  make_pbr_mat(f"{tag}_WehrStone",  os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    add("roof_red",    make_pbr_mat(f"{tag}_RoofRed",    os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    add("slate",       make_pbr_mat(f"{tag}_Slate",      os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w97_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.95, 0.95, 0.92), roughness=0.58, spec=0.24))
    add("copper",      make_solid_mat(f"{tag}_Copper",     (0.26, 0.50, 0.44), roughness=0.46, metallic=0.52, spec=0.44))
    add("crimson",     make_solid_mat(f"{tag}_Crimson",    (0.58, 0.14, 0.14), roughness=0.58, spec=0.22))
    add("wood_dk",     make_solid_mat(f"{tag}_WoodDk",     (0.24, 0.16, 0.10), roughness=0.82, spec=0.14))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.52, 0.12, 0.10), roughness=0.74, spec=0.18))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.95, 0.95, 0.93), roughness=0.42, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.70, 0.64), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.13, 0.15, 0.18), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.11, 0.16), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.32, 0.48, 0.60), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w97_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W97] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: bebra_asmushausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_asmushausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_asmushausen_kirche"], tg1)
    mats, M = build_w97_mats("ASM")
    ab = ArchBuilder()

    # 1:1 15TH-C. LATE-GOTHIC EV. PFARRKIRCHE ASMUSHAUSEN @ exact HVBG (29550.5, 26584.9, L=18.9, W=9.4, yaw_b=+25.4deg)
    # Matches ref_asmushausen_0.jpg 1:1:
    #   - Towerless Late-Gothic Saalkirche w/ 3/8 polygonal east apse (+u), rough warm ochre stucco-over-rubble
    #     masonry, alternating red & yellow Buntsandstein corner quoins, stone base plinth, steep clay-tile hipped roof
    #   - South flank (-v): 2 tall slender pointed Gothic lancet windows w/ dressed sandstone jambs, miniature arched
    #     Gothic stone portal niche housing a CARVED 3D MEDIEVAL STONE CROSS (Steinkreuz!), & Gothic 2-light tracery
    #     choir/apse windows + brick garden footpath + wooden notice board on west corner!
    ACX, ACZ = 29550.5, 26584.9
    AY = max(tg1.height_at(ACX + dx, ACZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    ayw = math.radians(+25.4)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    # Low stone foundation terrace hugging the church cleanly (no blocky protruding ramp!)
    abox(0.0, 0.0, -5.0, 0.45, 21.8, 11.4, M["plinth"], 4.0)

    # Medieval Late-Gothic Nave (-1.5m, 14.6 x 9.2m, z=-5..7.0m) + 3/8 Polygonal East Apse (+5.6m)
    abox(-1.5, 0.0, -5.0, 1.35, 14.9, 9.5, M["wehr_stone"], 2.6)
    abox(-1.5, 0.0, 1.30, 7.0, 14.6, 9.2, M["ochre"], 3.0)
    add_uv_cyl(ab, apt(+5.6, 0.0, -5.0), apt(+5.6, 0.0, 1.35), 4.72, 4.72, 6, M["wehr_stone"], 2.6)
    add_uv_cyl(ab, apt(+5.6, 0.0, 1.30), apt(+5.6, 0.0, 7.0), 4.60, 4.60, 6, M["ochre"], 3.0)
    # Alternating red & yellow Buntsandstein corner quoins on west corners (ref_asmushausen_0.jpg!)
    for idx_q, qz in enumerate([1.3, 2.2, 3.1, 4.0, 4.9, 5.8]):
        qmat = M["bunt_sand"] if idx_q % 2 == 0 else M["sand"]
        for sv_s in (-1.0, 1.0):
            abox(-8.75, sv_s * 4.55, qz, qz + 0.85, 0.72, 0.72, qmat, 1.6)
    # Steep clay-tile hipped roof continuing seamlessly over the 3/8 polygonal east apse!
    add_hip_roof(ab, apt(+0.2, 0.0, 0.0), au, av, 20.6, 10.2, 7.0, 13.0, M["roof_red"], ridge_ratio=0.72, uv_s=2.4)
    # Rainwater gutters & corner downspouts + notice board at SW corner
    for sv_s in (-1.0, 1.0):
        abox(-1.5, sv_s * 5.05, 6.82, 7.02, 15.0, 0.16, M["dark"], 1.4)
        ab.add_cyl(apt(-7.8, sv_s * 4.70, 0.3), apt(-7.8, sv_s * 4.70, 6.9), 0.07, 0.07, 6, M["dark"])
        ab.add_cyl(apt(+5.2, sv_s * 4.70, 0.3), apt(+5.2, sv_s * 4.70, 6.9), 0.07, 0.07, 6, M["dark"])
    abox(-8.2, -4.72, 1.25, 2.35, 0.95, 0.14, M["frame_w"], 1.0)  # White churchyard notice case!

    # SOUTH WALL (-v, ref_asmushausen_0.jpg!):
    # 2 tall slender Gothic lancet windows + miniature arched Gothic portal niche w/ 3D CARVED STONE CROSS!
    for wu in (-4.8, -0.4):
        abox(wu, -4.64, 1.85, 5.75, 1.42, 0.24, M["sand"], 1.4)
        abox(wu, -4.70, 2.02, 5.55, 0.96, 0.16, M["glass"], 1.4)
        for gh in (2.8, 3.7, 4.6):
            abox(wu, -4.79, gh - 0.03, gh + 0.03, 0.98, 0.05, M["frame_w"], 1.0)
    # Iconic miniature arched Gothic stone niche & 3D carved medieval Steinkreuz right between the two lancets!
    abox(-2.6, -4.68, 0.45, 2.35, 1.65, 0.34, M["sand"], 1.4)
    abox(-2.6, -4.76, 0.50, 2.05, 1.15, 0.22, M["bunt_sand"], 1.4)
    abox(-2.6, -4.88, 0.55, 1.85, 0.26, 0.22, M["sill"], 1.0)  # Vertical stem of medieval stone cross
    abox(-2.6, -4.88, 1.28, 1.54, 0.88, 0.22, M["sill"], 1.0)  # Horizontal arms of medieval stone cross!
    # Gothic 2-light tracery windows on East Choir & 3/8 Polygonal Apse!
    for (wu, wv, wy_add) in [(+4.2, -4.64, 0.0), (+4.2, +4.64, 0.0), (+8.1, -2.25, math.radians(30)), (+8.1, +2.25, math.radians(-30))]:
        wpt = apt(wu, wv, 4.25)
        add_uv_box(ab, wpt, Vector((1.75, 0.26, 2.55)), ayw + wy_add, M["bunt_sand"], 1.4)
        add_uv_box(ab, wpt, Vector((1.28, 0.32, 2.15)), ayw + wy_add, M["glass"], 1.4)
        add_uv_box(ab, wpt, Vector((0.12, 0.36, 2.15)), ayw + wy_add, M["sand"], 1.0)
    # West gable Gothic oak entrance doorway + north flank windows
    abox(-8.86, 0.0, 0.45, 3.65, 0.30, 2.15, M["bunt_sand"], 1.5)
    abox(-8.94, 0.0, 0.50, 3.35, 0.20, 1.55, M["oak_dk"], 1.4)
    for wu in (-4.8, -0.4):
        abox(wu, +4.64, 1.85, 5.75, 1.42, 0.24, M["sand"], 1.4)
        abox(wu, +4.70, 2.02, 5.55, 0.96, 0.16, M["glass"], 1.4)
    # Small timber-clad churchyard bell belfry (Glockenstuhl) standing gracefully to the WNW
    abox(-11.4, +3.2, -3.5, 4.6, 2.6, 2.6, M["oak_dk"], 2.0)
    add_hip_roof(ab, apt(-11.4, +3.2, 0.0), au, av, 3.2, 3.2, 4.6, 7.6, M["slate"], ridge_ratio=0.05, uv_s=2.0)

    # Plaques & verified B 27 road verge sign!
    add_w97_sign(ab, apt(+1.8, -4.82, 1.05), -av, 4.2, 1.02, "asmus_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w97_sign(ab, apt(-9.02, -2.5, 1.65), -au, 4.2, 1.02, "asmus_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 29589.5, 26622.7, "sign_asmushausen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-96.1)), math.sin(math.radians(-96.1)), 0.0)))

    # 10 Authentic 3D East Hesse Fachwerk Farmhouses around Asmushausen Kirchberg
    hero_fw_asm = [
        (29568.5, 26574.1, 10.8, 10.0,  -66.1, 7.8, 3.8, M["oak_dk"],  M["white"]),
        (29532.6, 26600.1, 15.8, 11.8,  -65.5, 7.4, 3.6, M["oak_red"], M["cream"]),
        (29531.1, 26565.3,  9.5,  8.6, +118.3, 7.6, 3.6, M["oak_dk"],  M["ochre"]),
        (29556.6, 26553.9, 12.7, 10.3, +119.9, 8.0, 3.8, M["oak_red"], M["white"]),
        (29527.4, 26547.7, 11.2, 10.0,  -62.5, 6.8, 3.4, M["oak_dk"],  M["cream"]),
        (29539.0, 26507.5, 15.7,  8.9, -141.9, 8.2, 3.8, M["oak_red"], M["white"]),
        (29510.8, 26667.1, 20.0,  8.2, -156.8, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (29446.6, 26573.3,  9.8,  7.8,  +36.0, 7.8, 3.6, M["oak_red"], M["ochre"]),
        (29616.8, 26670.8, 20.0, 12.5,  +34.8, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (29442.4, 26559.8, 15.8, 12.0, +123.1, 8.4, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_asm:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (29385.0 <= bcx <= 29695.0 and 26425.0 <= bcz <= 26755.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 18.0 or math.hypot(bcx - 29589.5, bcz - 26622.7) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_asm):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ASM] Built 1:1 15th-c. Late-Gothic Ev. Pfarrkirche Asmushausen (3/8 Apse + Steinkreuz Niche) + B 27 + 10 Fachwerk + {built} homes", flush=True)
    return export_w97_glb(ab, mats, "Bebra_Asmushausen_Kirche", "bebra_asmushausen_kirche")


# ==============================================================================
# SECTOR 2: philippsthal_heimboldshausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_heimboldshausen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["philippsthal_heimboldshausen_kirche"], tg2)
    mats, M = build_w97_mats("HMB")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE HEIMBOLDSHAUSEN @ exact HVBG (39136.4, 43871.0, L=22.5, W=15.1, tot=24.4m, yaw_b=-21.9deg)
    # Matches ref_heimboldshausen_0.jpg & ref_heimboldshausen_tower_0/1.jpg 1:1:
    #   - Rough-hewn red Buntsandstein nave crowned on the SOUTH flank (-v) by THREE iconic side-by-side
    #     steep white-plaster dark-timber FACHWERK CROSS-GABLES w/ crimson-red beam ends!
    #   - Projecting 3rd-gable red-sandstone entrance transept wing w/ CURVED COPPER-GREEN OGIVAL CANOPY,
    #     red-sandstone doorway, paneled oak door & 3 stone steps!
    #   - Massive medieval square red Buntsandstein EAST TOWER (+u, 6.8x6.8m) w/ narrow arrow slits ->
    #     dark-slate transition skirt -> OCTAGONAL DARK-SLATE BELFRY w/ crimson eave molding & proud WHITE
    #     square clocks -> octagonal slate dome -> octagonal slate lantern -> finial & spire cross!
    #   - Small red-sandstone hipped-slate entrance porch tucked against tower flank (tower_1.jpg)!
    HCX, HCZ = 39136.4, 43871.0
    HY = max(tg2.height_at(HCX + dx, HCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    hyw = math.radians(-21.9)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Low stone churchyard retaining wall (clear of tower porch door!) & paved forecourt
    hbox(-0.5, 0.0, -5.0, 0.40, 26.0, 17.4, M["pave"], 4.0)
    hbox(+12.8, -5.2, -3.0, 1.85, 5.2, 0.55, M["bunt_sand"], 2.4)

    # Main Red Buntsandstein Nave (-2.8m, L=15.6m, W=11.4m, z=-5..7.4m) + Dark Slate Main Gable Roof
    hbox(-2.8, 0.0, -5.0, 7.4, 15.6, 11.4, M["bunt_sand"], 2.6)
    add_gable_roof(ab, hpt(-2.8, 0.0, 0.0), hu, hv, 16.4, 12.2, 7.4, 13.4, M["slate"], M["white"], uv_s=2.6)
    # Crimson-red beam-end eave molding along south facade (signature detail in ref_heimboldshausen_0.jpg!)
    hbox(-2.8, -5.78, 7.22, 7.52, 16.0, 0.24, M["crimson"], 1.4)

    # THREE SIDE-BY-SIDE STEEP WHITE-PLASTER DARK-TIMBER FACHWERK CROSS-GABLES ON SOUTH FLANK (-v)!
    # Gable 1 (-7.4m) & Gable 2 (-2.2m) flush along main nave; Gable 3 (+3.0m) on projecting entrance transept!
    hbox(+3.0, -5.2, -5.0, 7.4, 5.6, 5.2, M["bunt_sand"], 2.6)
    hbox(+3.0, -7.86, 7.22, 7.52, 6.0, 0.24, M["crimson"], 1.4)
    for (gu_c, gv_face, g_len, g_span, g_top) in [
        (-7.4, -5.72, 5.1, 6.2, 12.6),
        (-2.2, -5.72, 5.1, 6.2, 12.6),
        (+3.0, -7.82, 5.5, 8.4, 12.9),
    ]:
        # Perpendicular gable roof oriented along -hv (front gable wall ends cleanly at gv_face!)
        add_gable_roof(ab, hpt(gu_c, gv_face + g_span * 0.5, 0.0), -hv, hu, g_span, g_len, 7.4, g_top, M["slate"], M["white"], uv_s=2.4)
        # 3D dark-oak Fachwerk timbers strictly PROUD in front of the white gable wall (gf = gv_face - 0.14)!
        gf = gv_face - 0.14
        gh_h = g_top - 7.4
        hbox(gu_c, gf, 7.40, 7.64, g_len * 0.96, 0.20, M["oak_dk"], 1.0)
        hbox(gu_c, gf, 9.35, 9.58, g_len * 0.58, 0.20, M["oak_dk"], 1.0)
        hbox(gu_c, gf, 11.05, 11.25, g_len * 0.26, 0.20, M["oak_dk"], 1.0)
        for dv_u in (-1.30, -0.44, +0.44, +1.30):
            frac = max(0.0, 1.0 - abs(dv_u) / (g_len * 0.49))
            zt = 7.4 + gh_h * frac
            if zt > 7.8:
                hbox(gu_c + dv_u, gf, 7.45, zt, 0.20, 0.20, M["oak_dk"], 1.0)
        add_diag_beam(ab, hpt(gu_c - g_len * 0.44, gf - 0.04, 7.55), hpt(gu_c - 0.44, gf - 0.04, 10.95), 0.18, M["oak_dk"])
        add_diag_beam(ab, hpt(gu_c + g_len * 0.44, gf - 0.04, 7.55), hpt(gu_c + 0.44, gf - 0.04, 10.95), 0.18, M["oak_dk"])
        hbox(gu_c, gf - 0.08, 9.70, 10.95, 0.72, 0.12, M["dark"], 1.0)

    # Paired & tripled square-headed leaded multi-pane windows on south red-sandstone wall (ref_heimboldshausen_0.jpg!)
    for (wu, wv, w_cnt, z0, z1) in [
        (-7.4, -5.76, 3, 4.3, 6.0), (-7.4, -5.76, 2, 1.7, 3.0),
        (-2.2, -5.76, 3, 4.3, 6.0), (-2.2, -5.76, 2, 1.7, 3.0),
        (+3.0, -7.86, 2, 5.0, 6.4),
    ]:
        for k in range(w_cnt):
            off = (k - 0.5 * (w_cnt - 1)) * 0.92
            hbox(wu + off, wv, z0, z1, 0.74, 0.22, M["sand"], 1.2)
            hbox(wu + off, wv - 0.05, z0 + 0.10, z1 - 0.10, 0.52, 0.16, M["glass"], 1.2)
    # CURVED COPPER-GREEN OGIVAL DOOR CANOPY + Recessed Paneled Wood Door + 3 Stone Steps (+3.0m, v=-7.86m!)
    hbox(+3.0, -7.86, 0.85, 3.75, 2.35, 0.34, M["sand"], 1.4)
    hbox(+3.0, -7.94, 0.90, 3.45, 1.55, 0.20, M["oak_dk"], 1.4)
    # Stepped copper-green curved canopy hood (ref_heimboldshausen_0.jpg!)
    add_hip_roof(ab, hpt(+3.0, -8.55, 0.0), hu, hv, 3.4, 1.65, 3.65, 4.55, M["copper"], ridge_ratio=0.35, uv_s=1.8)
    for k in range(3):
        hbox(+3.0, -8.25 - k * 0.35, 0.20, 0.85 - k * 0.22, 2.45, 0.40, M["sill"], 1.6)

    # MASSIVE MEDIEVAL RED BUNTSANDSTEIN EAST TOWER (+7.8m, 6.8 x 6.8m, z=-5..15.2m, ref_heimboldshausen_tower_0.jpg!)
    ht = hpt(+7.8, 0.0, 0.0)
    hbox(+7.8, 0.0, -5.0, 15.2, 6.8, 6.8, M["bunt_sand"], 2.6)
    for cu in (-3.35, +3.35):
        for cv in (-3.35, +3.35):
            hbox(+7.8 + cu, cv, 0.4, 15.2, 0.72, 0.72, M["sand"], 1.8)
    # Narrow medieval arched stone slits on tower shaft
    for sz in (5.0, 9.8, 13.0):
        hbox(+7.8, -3.45, sz, sz + 1.05, 0.34, 0.18, M["dark"], 1.0)
        hbox(+7.8, +3.45, sz, sz + 1.05, 0.34, 0.18, M["dark"], 1.0)
        hbox(+11.25, 0.0, sz, sz + 1.15, 0.18, 0.36, M["dark"], 1.0)
    # Small red-sandstone hipped-slate entrance porch tucked against tower south-east flank (tower_1.jpg!)
    hbox(+7.8, -4.9, -4.5, 4.1, 4.4, 3.4, M["bunt_sand"], 2.4)
    add_hip_roof(ab, hpt(+7.8, -4.9, 0.0), hu, hv, 5.0, 4.0, 4.1, 6.5, M["slate"], ridge_ratio=0.30, uv_s=2.2)
    hbox(+10.05, -4.9, 0.45, 3.15, 0.24, 1.50, M["sand"], 1.4)
    hbox(+10.12, -4.9, 0.50, 2.95, 0.16, 1.15, M["copper"], 1.4)

    # Sloped dark-slate square transition skirt (15.0..17.4m) + OCTAGONAL SLATE BELFRY DRUM seated flush at z=15.0!
    add_hip_roof(ab, ht, hu, hv, 7.8, 7.8, 15.0, 17.6, M["slate"], ridge_ratio=0.05, uv_s=2.2)
    add_uv_cyl(ab, ht + Z_UP * 15.0, ht + Z_UP * 20.2, 3.28, 3.28, 8, M["slate"], 2.2)
    add_uv_cyl(ab, ht + Z_UP * 20.1, ht + Z_UP * 20.45, 3.55, 3.55, 8, M["crimson"], 1.4)  # Crimson trim band!
    # 4 proud WHITE square clock faces set cleanly outside radius (3.42m > 3.28m) so ZERO cylinder edge ever clips dials!
    for k in range(8):
        ang = hyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k % 2 == 0:
            add_uv_box(ab, ht + fd * 3.16 + Z_UP * 18.8, Vector((0.52, 1.56, 1.56)), ang, M["slate"], 1.4)
            add_w97_sign(ab, ht + fd * 3.44 + Z_UP * 18.8, fd, 1.48, 1.48, "clock_white", M["atlas"], M["slate"], 0.10)
        else:
            add_uv_box(ab, ht + fd * 3.18 + Z_UP * 18.3, Vector((0.28, 0.90, 1.45)), ang, M["dark"], 1.0)
    # Octagonal slate dome cap (20.3..22.6m) -> Octagonal slate lantern (22.3..25.1m) -> Bell cap & Spire Cross!
    add_uv_cyl(ab, ht + Z_UP * 20.3, ht + Z_UP * 22.6, 3.70, 1.55, 8, M["slate"], 2.2)
    add_uv_cyl(ab, ht + Z_UP * 22.3, ht + Z_UP * 25.1, 1.55, 1.55, 8, M["slate"], 2.0)
    add_uv_cyl(ab, ht + Z_UP * 25.0, ht + Z_UP * 26.9, 1.80, 0.14, 8, M["slate"], 2.0)
    ab.add_cyl(ht + Z_UP * 26.8, ht + Z_UP * 29.6, 0.07, 0.03, 6, M["dark"])
    add_uv_cyl(ab, ht + Z_UP * 27.5, ht + Z_UP * 27.95, 0.28, 0.28, 8, M["dark"], 1.0)

    # Plaques & verified B 62 road verge sign!
    add_w97_sign(ab, hpt(-4.8, -5.88, 1.05), -hv, 4.2, 1.02, "heimb_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w97_sign(ab, hpt(+11.34, 0.0, 2.25), +hu, 4.2, 1.02, "heimb_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 39166.1, 43909.5, "sign_heimboldshausen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+2.5)), math.sin(math.radians(+2.5)), 0.0)))

    # 10 Authentic 3D Werra-Valley Fachwerk Houses around Heimboldshausen
    hero_fw_hmb = [
        (39168.5, 43880.2, 14.8, 11.8,  +88.6, 7.6, 3.6, M["oak_dk"],  M["white"]),
        (39112.9, 43843.4, 22.0, 12.2, -121.5, 7.8, 3.6, M["oak_red"], M["cream"]),
        (39154.5, 43932.9, 15.9, 11.8,   -4.7, 8.8, 4.0, M["oak_dk"],  M["ochre"]),
        (39137.5, 43800.8, 15.3, 11.0,  -64.3, 9.0, 4.0, M["oak_red"], M["white"]),
        (39205.6, 43898.7, 10.6,  9.7,  +94.0, 8.2, 3.8, M["oak_dk"],  M["cream"]),
        (39208.6, 43910.9, 11.7,  7.4, -140.6, 7.8, 3.6, M["oak_red"], M["white"]),
        (39157.5, 43790.6, 21.5,  9.5,  +12.0, 7.4, 3.4, M["oak_dk"],  M["cream"]),
        (39087.9, 43802.7, 20.5, 11.6,   +6.6, 8.4, 3.8, M["oak_red"], M["ochre"]),
        (39051.9, 43857.8, 22.0, 12.0, -176.5, 6.8, 3.4, M["oak_dk"],  M["white"]),
        (39055.5, 43926.2, 14.6, 12.2,  -98.2, 8.6, 4.0, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hmb:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (38985.0 <= bcx <= 39300.0 and 43715.0 <= bcz <= 44035.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 20.0 or math.hypot(bcx - 39166.1, bcz - 43909.5) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_hmb):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HMB] Built 1:1 Ev. Kirche Heimboldshausen (3 Fachwerk Cross-Gables + Copper Canopy + Octagonal Slate Tower) + B 62 + 10 Fachwerk + {built} homes", flush=True)
    return export_w97_glb(ab, mats, "Philippsthal_Heimboldshausen_Kirche", "philippsthal_heimboldshausen_kirche")


# ==============================================================================
# SECTOR 3: knuellwald_appenfeld_efzetal.glb (radius: 2000)
# ==============================================================================
def build_appenfeld(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["knuellwald_appenfeld_efzetal"], tg3)
    mats, M = build_w97_mats("APP")
    ab = ArchBuilder()

    # 1:1 KNUELLWALD-APPENFELD HISTORIC EFZETAL CORE @ exact HVBG (5813.7, 34654.0, L=12.4, W=9.7, yaw_b=+1.5deg)
    #   - Historic Alte Dorfschule / Dorfgemeinschaftshaus Appenfeld (1988 restored):
    #     coursed sandstone lower plinth, warm plaster ground floor w/ arched sandstone doorway & stone steps,
    #     overhanging 3D dark-oak FACHWERK upper story w/ diagonal Streben & bright white-mullioned windows,
    #     steep terracotta clay tile hipped roof crowned by an iconic OCTAGONAL DARK-SLATE CLOCK/BELL DACHREITER!
    #   - Historic White Hessian Trafoturm beside the L 3152 junction (5836.3, 34621.5) matching ref_appenfeld_0.jpg!
    PCX, PCZ = 5813.7, 34654.0
    PY = max(tg3.height_at(PCX + dx, PCZ + dz) for dx in (-7.0, 0.0, 7.0) for dz in (-6.0, 0.0, 6.0)) - 0.12
    pyw = math.radians(+1.5)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PCX, PCZ, PY) + pu * lu + pv * lv + Z_UP * lz

    def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), pyw, mid, uv_sc)

    # Paved village forecourt & stone plinth
    pbox(0.0, 0.0, -5.0, 0.35, 17.5, 14.5, M["pave"], 3.6)
    pbox(0.0, 0.0, -5.0, 1.55, 13.8, 10.6, M["wehr_stone"], 2.6)
    # Ground floor warm cream masonry (1.5..4.6m) + Overhanging 3D dark-oak Fachwerk upper floor (4.6..8.2m)!
    pbox(0.0, 0.0, 1.50, 4.65, 13.4, 10.2, M["cream"], 2.8)
    pbox(0.0, 0.0, 4.60, 8.20, 13.8, 10.6, M["white"], 2.8)
    # 3D Fachwerk beams & diagonal K-Streben on upper story (all 4 facades!)
    for hz in (4.68, 6.35, 8.10):
        pbox(0.0, +5.36, hz - 0.10, hz + 0.10, 14.0, 0.16, M["oak_dk"], 1.2)
        pbox(0.0, -5.36, hz - 0.10, hz + 0.10, 14.0, 0.16, M["oak_dk"], 1.2)
        pbox(+6.96, 0.0, hz - 0.10, hz + 0.10, 0.16, 10.8, M["oak_dk"], 1.2)
        pbox(-6.96, 0.0, hz - 0.10, hz + 0.10, 0.16, 10.8, M["oak_dk"], 1.2)
    for sv_s in (-1.0, 1.0):
        for pu_x in (-6.7, -4.4, -2.2, 0.0, +2.2, +4.4, +6.7):
            pbox(pu_x, sv_s * 5.36, 4.65, 8.15, 0.20, 0.16, M["oak_dk"], 1.2)
    for su_s in (-1.0, 1.0):
        for pv_y in (-5.1, -2.5, 0.0, +2.5, +5.1):
            pbox(su_s * 6.96, pv_y, 4.65, 8.15, 0.16, 0.20, M["oak_dk"], 1.2)
    # Recessed 3D windows w/ sandstone sills & white cross-mullions on N & S facades
    for sv_s in (-1.0, 1.0):
        for wu in (-5.5, -3.3, -1.1, +1.1, +3.3, +5.5):
            for wz0, wz1 in [(2.15, 3.85), (5.35, 7.25)]:
                if sv_s > 0 and wz0 < 3.0 and abs(wu) < 1.5:
                    continue  # leave space for north main entrance portal!
                pbox(wu, sv_s * 5.28, wz0, wz1, 1.20, 0.20, M["sill"], 1.4)
                pbox(wu, sv_s * 5.34, wz0 + 0.10, wz1 - 0.10, 0.92, 0.14, M["glass_lt"], 1.4)
                pbox(wu, sv_s * 5.42, wz0 + 0.10, wz1 - 0.10, 0.07, 0.05, M["frame_w"], 1.0)
                pbox(wu, sv_s * 5.42, 0.5*(wz0+wz1) - 0.035, 0.5*(wz0+wz1) + 0.035, 0.92, 0.05, M["frame_w"], 1.0)
    # Grand arched sandstone civic entrance portal on north facade (+v facing L 3152 junction!) w/ stone steps!
    pbox(0.0, +5.22, 0.65, 4.05, 2.35, 0.34, M["sand"], 1.5)
    pbox(0.0, +5.30, 0.70, 3.70, 1.55, 0.22, M["wood_dk"], 1.4)
    add_hip_roof(ab, ppt(0.0, +5.95, 0.0), pu, pv, 3.1, 1.55, 3.95, 4.75, M["slate"], ridge_ratio=0.35, uv_s=1.8)
    for k in range(3):
        pbox(0.0, +5.65 + k * 0.35, 0.15, 0.68 - k * 0.18, 2.55, 0.42, M["sill"], 1.6)

    # Steep Terracotta Clay-Tile Hipped Roof (8.2..13.6m) + Octagonal Dark-Slate Schoolhouse Bell-Clock Dachreiter!
    add_hip_roof(ab, ppt(0.0, 0.0, 0.0), pu, pv, 15.2, 12.0, 8.2, 13.6, M["roof_red"], ridge_ratio=0.52, uv_s=2.4)
    pt_c = ppt(0.0, 0.0, 0.0)
    add_uv_cyl(ab, pt_c + Z_UP * 11.8, pt_c + Z_UP * 16.4, 1.75, 1.75, 8, M["slate"], 2.0)
    for k in (0, 2, 4, 6):
        ang = pyw + math.radians(k * 45.0 + 22.5)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_w97_sign(ab, pt_c + fd * 1.68 + Z_UP * 15.0, fd, 1.02, 1.02, "clock_black", M["atlas"], M["slate"], 0.10)
    add_uv_cyl(ab, pt_c + Z_UP * 16.3, pt_c + Z_UP * 19.6, 2.05, 0.12, 8, M["slate"], 2.0)
    ab.add_cyl(pt_c + Z_UP * 19.5, pt_c + Z_UP * 21.8, 0.06, 0.03, 6, M["gold"])
    add_uv_cyl(ab, pt_c + Z_UP * 20.2, pt_c + Z_UP * 20.6, 0.24, 0.24, 8, M["gold"], 1.0)
    add_uv_box(ab, pt_c + Z_UP * 21.2, Vector((0.85, 0.05, 0.30)), pyw, M["gold"], 1.0)

    # HISTORIC WHITE HESSIAN TRAFOTURM BESIDE L 3152 JUNCTION @ (5836.3, 34621.5) matching ref_appenfeld_0.jpg!
    TCX, TCZ = 5836.3, 34621.5
    TY = tg3.height_at(TCX, TCZ) - 0.15
    tp = fr.pt(TCX, TCZ, TY)
    tyw = math.radians(+162.6)
    tu, tv = Vector((math.cos(tyw), math.sin(tyw), 0.0)), Vector((-math.sin(tyw), math.cos(tyw), 0.0))
    add_uv_box(ab, tp + Z_UP * 0.2, Vector((3.8, 3.8, 4.4)), tyw, M["wehr_stone"], 2.0)
    add_uv_box(ab, tp + Z_UP * 5.6, Vector((3.4, 3.4, 7.2)), tyw, M["white"], 2.6)
    add_uv_box(ab, tp + Z_UP * 1.6 + tv * 1.92, Vector((1.15, 0.18, 2.15)), tyw, M["dark"], 1.2)
    add_hip_roof(ab, tp, tu, tv, 4.3, 4.3, 9.1, 12.2, M["roof_red"], ridge_ratio=0.06, uv_s=2.0)

    # Plaques & verified L 3152 Efzetal road verge sign!
    add_w97_sign(ab, ppt(+3.6, +5.44, 1.35), +pv, 4.2, 1.02, "appen_dgh", M["atlas"], M["oak_dk"], 0.08)
    add_w97_sign(ab, ppt(0.0, -5.44, 1.35), -pv, 4.2, 1.02, "appen_dgh", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 5871.8, 34634.2, "sign_appenfeld", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+12.9)), math.sin(math.radians(+12.9)), 0.0)))

    # 10 Authentic 3D Knuellwald Hessian Fachwerk Farmsteads around Appenfeld
    hero_fw_app = [
        (5792.1, 34654.2, 16.2, 12.4, +168.7, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (5834.5, 34663.9, 11.4,  6.8,  -86.1, 7.2, 3.6, M["oak_red"], M["cream"]),
        (5798.9, 34676.6, 22.5, 12.2, +159.3, 8.4, 3.8, M["oak_dk"],  M["ochre"]),
        (5845.1, 34646.4, 17.0,  9.2,  -92.2, 8.2, 3.8, M["oak_red"], M["white"]),
        (5858.2, 34645.2, 11.0, 10.2, -103.5, 8.0, 3.8, M["oak_dk"],  M["cream"]),
        (5803.6, 34702.4, 24.0,  9.4, -109.7, 8.4, 3.8, M["oak_red"], M["white"]),
        (5824.9, 34599.6, 23.0, 12.0,  +84.8, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (5767.6, 34581.8, 10.5,  9.6,   -4.3, 8.0, 3.6, M["oak_red"], M["ochre"]),
        (5855.6, 34739.6, 11.8, 11.4,  -32.5, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (5900.8, 34697.9, 23.0, 12.4, -109.7, 8.0, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_app:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (5655.0 <= bcx <= 5975.0 and 34490.0 <= bcz <= 34810.0):
            continue
        if math.hypot(bcx - PCX, bcz - PCZ) < 16.0 or math.hypot(bcx - TCX, bcz - TCZ) < 10.0 or math.hypot(bcx - 5871.8, bcz - 34634.2) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_app):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[APP] Built 1:1 Alte Dorfschule / DGH Appenfeld + Historic Trafoturm + L 3152 + 10 Fachwerk + {built} homes", flush=True)
    return export_w97_glb(ab, mats, "Knuellwald_Appenfeld_Efzetal", "knuellwald_appenfeld_efzetal")


# ==============================================================================
# SECTOR 4: fuldatal_wahnhausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_wahnhausen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["fuldatal_wahnhausen_kirche"], tg4)
    mats, M = build_w97_mats("WHN")
    ab = ArchBuilder()

    # 1:1 1778/1899 EV. KIRCHE WAHNHAUSEN @ exact HVBG (11545.2, -12533.2, L=23.4, W=13.8, tot=17.0m, yaw_b=+17.4deg)
    # Matches ref_wahnhausen_0.jpg & denkmalpflege-hessen.de 1:1:
    #   - 1778 rough-coursed golden-ochre rubble-stone west nave (-3.6m, 13.8 x 7.8m) w/ dressed sandstone corner quoins
    #   - West entrance facade (-10.5m): 4 stone steps rising to arched planked oak door under projecting hipped
    #     dark-slate rain canopy (Vordach), blue-grey SLATE-SHINGLED WEST GABLE w/ 1 tiny arched brown attic window
    #     & terracotta verge tiles!
    #   - Sturdy square BLUE-GREY SLATE-SHINGLED DACHREITER BELFRY TOWER (-8.2m, embedded deeply into roof ridge!)
    #     w/ tall arched louvered bell openings on all 4 faces, deep projecting eaves & bell-curved slate pyramid cap
    #     crowned by golden globe & slender wrought-iron cross!
    #   - 1899 Neo-Gothic east cross-transept (oestlicher Querriegel, +6.6m, 7.2 x 13.8m) + 3/8 polygonal east apse
    #     under bright terracotta clay tile roofs w/ pointed Gothic lancet windows!
    WCX, WCZ = 11545.2, -12533.2
    WY = max(tg4.height_at(WCX + dx, WCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    wyw = math.radians(+17.4)
    wu_v, wv_v = Vector((math.cos(wyw), math.sin(wyw), 0.0)), Vector((-math.sin(wyw), math.cos(wyw), 0.0))

    def wpt(lu, lv, lz):
        return fr.pt(WCX, WCZ, WY) + wu_v * lu + wv_v * lv + Z_UP * lz

    def wbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, wpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), wyw, mid, uv_sc)

    # Tight natural Bruchstein rubble-stone foundation skirt hugging hillside + 4 stone entry steps (ref_wahnhausen_0.jpg!)
    wbox(-3.6, 0.0, -5.0, 0.45, 14.8, 8.8, M["wehr_stone"], 3.0)
    wbox(+6.6, 0.0, -5.0, 0.45, 8.4, 14.8, M["wehr_stone"], 3.0)
    wbox(-10.8, -2.5, 0.35, 1.05, 1.2, 2.8, M["wehr_stone"], 2.0)  # Low stone garden curb flanking steps
    wbox(-10.8, +2.5, 0.35, 1.05, 1.2, 2.8, M["wehr_stone"], 2.0)
    wbox(-11.35, 0.0, -5.0, 0.25, 1.85, 2.35, M["wehr_stone"], 2.2)  # Natural stone foundation beneath steps
    for k in range(4):
        z_top = 0.95 - k * 0.20
        wbox(-10.75 - k * 0.36, 0.0, z_top - 0.22, z_top, 0.42, 2.25, M["sill"], 1.6)

    # 1778 Rough-Coursed Rubble-Stone West Nave (-3.6m, L=13.8m, W=7.8m, z=-5..6.4m) + Slate West Gable Roof!
    wbox(-3.6, 0.0, -5.0, 6.4, 13.8, 7.8, M["wehr_stone"], 2.6)
    for sv_s in (-1.0, 1.0):
        wbox(-10.42, sv_s * 3.82, 0.45, 6.4, 0.65, 0.65, M["sand"], 1.8)
    # Steep dark-slate west roof (over 1778 nave, w/ slate-shingled west gable matching ref_wahnhausen_0.jpg!)
    add_gable_roof(ab, wpt(-3.6, 0.0, 0.0), wu_v, wv_v, 14.4, 8.8, 6.4, 11.4, M["slate"], M["slate"], uv_s=2.2)
    # West entrance: arched dark planked oak door + projecting hipped dark-slate rain canopy (Vordach!)
    wbox(-10.56, 0.0, 0.95, 3.55, 0.28, 1.75, M["sand"], 1.4)
    wbox(-10.62, 0.0, 1.00, 3.35, 0.18, 1.32, M["wood_dk"], 1.4)
    add_hip_roof(ab, wpt(-11.25, 0.0, 0.0), wu_v, wv_v, 1.65, 3.15, 3.70, 4.60, M["slate"], ridge_ratio=0.35, uv_s=1.8)
    # Tiny arched brown-framed attic window centered in the slate-shingled west gable! (ref_wahnhausen_0.jpg!)
    wbox(-10.72, 0.0, 7.15, 8.45, 0.22, 1.05, M["wood_dk"], 1.2)
    wbox(-10.78, 0.0, 7.28, 8.30, 0.14, 0.78, M["glass_lt"], 1.2)
    wbox(-10.82, 0.0, 7.28, 8.30, 0.06, 0.06, M["wood_dk"], 1.0)
    wbox(-10.82, 0.0, 7.75, 7.82, 0.06, 0.78, M["wood_dk"], 1.0)
    # Tall arched windows on S & N flanks of 1778 rubble-stone nave
    for sv_s in (-1.0, 1.0):
        for wu in (-6.8, -2.4):
            wbox(wu, sv_s * 3.94, 1.85, 5.25, 1.42, 0.22, M["sand"], 1.4)
            wbox(wu, sv_s * 4.00, 2.00, 5.05, 1.02, 0.16, M["glass"], 1.4)

    # STURDY SQUARE BLUE-GREY SLATE-SHINGLED DACHREITER BELFRY TOWER (-8.0m, deeply embedded down to z=6.2m!)
    wt = wpt(-8.0, 0.0, 0.0)
    wbox(-8.0, 0.0, 6.2, 15.2, 4.1, 4.1, M["slate"], 2.0)
    # Tall arched dark-louvered bell openings on all 4 faces (ref_wahnhausen_0.jpg!)
    for (du, dv, dl, dw) in [(-2.10, 0.0, 0.18, 0.92), (+2.10, 0.0, 0.18, 0.92), (0.0, -2.10, 0.92, 0.18), (0.0, +2.10, 0.92, 0.18)]:
        wbox(-8.0 + du, dv, 11.4, 13.8, dl, dw, M["dark"], 1.0)
    # Deep overhanging timber/slate eave cornice + clean seamless slate pyramid cap + golden globe & cross!
    wbox(-8.0, 0.0, 15.0, 15.32, 4.9, 4.9, M["oak_dk"], 1.6)
    add_hip_roof(ab, wt, wu_v, wv_v, 5.1, 5.1, 15.25, 18.8, M["slate"], ridge_ratio=0.04, uv_s=1.8)
    ab.add_cyl(wt + Z_UP * 18.7, wt + Z_UP * 21.1, 0.06, 0.03, 6, M["dark"])
    add_uv_cyl(ab, wt + Z_UP * 18.9, wt + Z_UP * 19.35, 0.28, 0.28, 8, M["gold"], 1.0)
    add_uv_box(ab, wt + Z_UP * 20.4, Vector((0.08, 0.95, 0.08)), wyw, M["dark"], 1.0)

    # 1899 NEO-GOTHIC EAST CROSS-TRANSEPT (oestlicher Querriegel, +6.6m, 7.4 x 13.8m) + 3/8 POLYGONAL EAST APSE!
    # Bright terracotta clay tile roof clearly visible behind the nave in ref_wahnhausen_0.jpg & sat_zoom4.jpg!
    wbox(+6.6, 0.0, -5.0, 6.8, 7.4, 13.8, M["sand"], 2.8)
    add_gable_roof(ab, wpt(+6.6, 0.0, 0.0), wv_v, -wu_v, 14.6, 8.2, 6.8, 12.2, M["roof_red"], M["sand"], uv_s=2.4)
    # 3/8 polygonal east apse (+10.3m) w/ bright terracotta hip roof
    add_uv_cyl(ab, wpt(+10.3, 0.0, -5.0), wpt(+10.3, 0.0, 6.4), 3.6, 3.6, 6, M["sand"], 2.6)
    add_uv_cyl(ab, wpt(+10.3, 0.0, 6.3), wpt(+10.3, 0.0, 10.6), 4.0, 0.16, 6, M["roof_red"], 2.4)
    # Neo-Gothic pointed windows on S & N transept gables & west transept shoulders
    for sv_s in (-1.0, 1.0):
        wbox(+6.6, sv_s * 6.96, 2.2, 5.8, 2.1, 0.24, M["sill"], 1.4)
        wbox(+6.6, sv_s * 7.02, 2.4, 5.6, 1.55, 0.16, M["glass_lt"], 1.4)
        wbox(+6.6, sv_s * 7.08, 2.4, 5.6, 0.09, 0.06, M["frame_w"], 1.0)
        wbox(+2.84, sv_s * 5.2, 2.2, 5.2, 0.22, 1.35, M["sill"], 1.4)
        wbox(+2.78, sv_s * 5.2, 2.4, 5.0, 0.16, 0.98, M["glass_lt"], 1.4)

    # Clean south wall plaque (west rubble facade kept uncluttered 1:1 to ref_wahnhausen_0.jpg!) + verified B 3 sign!
    add_w97_sign(ab, wpt(-4.6, -4.08, 1.05), -wv_v, 4.2, 1.02, "wahn_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 11490.7, -12521.2, "sign_wahnhausen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+175.2)), math.sin(math.radians(+175.2)), 0.0)))

    # 10 Authentic 3D Fuldatal Hessian Fachwerk Houses below Kirchberg
    hero_fw_whn = [
        (11583.2, -12574.4, 11.2,  6.4,  +36.5, 6.8, 3.4, M["oak_dk"],  M["white"]),
        (11488.3, -12552.5, 14.6, 11.8, +100.1, 7.2, 3.6, M["oak_red"], M["cream"]),
        (11497.1, -12482.6, 13.9, 11.4,  -66.9, 7.6, 3.6, M["oak_dk"],  M["ochre"]),
        (11475.7, -12580.5, 13.1, 11.2, -171.5, 7.6, 3.6, M["oak_red"], M["white"]),
        (11597.6, -12465.6, 14.6,  8.8,  +35.3, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (11505.7, -12454.6, 18.5, 10.0,  -67.1, 9.2, 4.2, M["oak_red"], M["white"]),
        (11630.7, -12493.0, 20.0,  9.3, -137.5, 8.4, 3.8, M["oak_dk"],  M["cream"]),
        (11470.7, -12466.8, 16.7, 10.6, +118.0, 9.0, 4.2, M["oak_red"], M["ochre"]),
        (11508.0, -12439.8, 14.6,  8.2,  -64.3, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (11446.8, -12509.3, 15.4, 12.2,   +6.7, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_whn:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (11355.0 <= bcx <= 11685.0 and -12645.0 <= bcz <= -12355.0):
            continue
        if math.hypot(bcx - WCX, bcz - WCZ) < 20.0 or math.hypot(bcx - 11490.7, bcz + 12521.2) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_whn):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WHN] Built 1:1 1778/1899 Ev. Kirche Wahnhausen (Slate Dachreiter + Neo-Gothic Red-Tile Apse) + B 3 + 10 Fachwerk + {built} homes", flush=True)
    return export_w97_glb(ab, mats, "Fuldatal_Wahnhausen_Kirche", "fuldatal_wahnhausen_kirche")


def main():
    with open(os.path.join(SCRIPT_DIR, "wave97_scene_data.json"), "r", encoding="utf-8") as f:
        scene = json.load(f)

    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_asmushausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_heimboldshausen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_appenfeld.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wahnhausen.json"))

    results = {}
    for key, fn, sdata, tg in [
        ("bebra_asmushausen_kirche",            build_asmushausen,     scene["asmushausen"],     tg1),
        ("philippsthal_heimboldshausen_kirche", build_heimboldshausen, scene["heimboldshausen"], tg2),
        ("knuellwald_appenfeld_efzetal",        build_appenfeld,       scene["appenfeld"],       tg3),
        ("fuldatal_wahnhausen_kirche",          build_wahnhausen,      scene["wahnhausen"],      tg4),
    ]:
        tris, kb = fn(sdata, tg)
        results[key] = {"tris": tris, "kb": round(kb, 1), "mb": round(kb / 1024.0, 2)}

    print("\n=== WAVE 97 BUILD SUMMARY ===")
    for k, v in results.items():
        print(f"  {k:42s}: {v['tris']:6d} tris | {v['mb']:.2f} MB")
    print("[DONE] Wave 97 built successfully.")


if __name__ == "__main__":
    main()

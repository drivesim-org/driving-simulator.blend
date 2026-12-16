#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 90 --
4 Uncovered North Hesse Heritage Mega-Tiles (4.0-4.9 km clear of all 420 landmarks!):
  1. waldkappel_bischhausen_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Bischhausen matching ref_bischhausen_wp.jpg & ref_bischhausen_c1.jpg:
        massive red Buntsandstein fortified tower w/ 4 hipped corner-eave gables, dark weathered
        vertical-timbered octagonal belfry drum, ICONIC BRIGHT TERRACOTTA-TILED BAROQUE DOME
        (ziegelgedeckte Welsche Haube!), dark-timber octagonal lantern & terracotta conical cap,
        plus Gothic 3-sided polygonal east choir w/ pointed lancet windows + B 7 sign + 10 Fachwerk!)
  2. bad_wildungen_hundsdorf_kirche.glb (radius: 2000)
       (1:1 1900-1902 Neo-Gothic Ev. Kirche Hundsdorf by Baurat Wilhelm Mueller (Arolsen):
        buttressed red-sandstone & brick Neo-Gothic hall church w/ pointed Gothic lancets,
        sandstone rose/tracery gable window & tall 28m Neo-Gothic bell tower w/ dark-slate spire
        and 4 corner spirelets + B 253 Kellerwald sign + 10 Fachwerk + HVBG village!)
  3. knuellwald_berndshausen_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Berndshausen matching ref_berndshausen_c2.jpg:
        tall rough-hewn stone Kirchhofmauer retaining wall, cream-plastered Baroque hall church w/
        dressed sandstone corner quoins & segmental white-grid windows, distinctive half-cream /
        half-dark-slate tower base w/ bold CRIMSON-RED eave trim band -> octagonal dark-slate
        belfry w/ crimson top band -> squat bulbous Baroque slate onion dome + A 7 sign + 10 Fachwerk!)
  4. knuellwald_rengshausen_kirche.glb (radius: 2000)
       (1:1 Mid-Century Modernist Ev. Kirche Rengshausen matching ref_rengshausen_c0.jpg:
        warm red-brick nave w/ asymmetric sloping monopitch roof (Pultdach), bold white concrete
        fascia beams framing clerestory ribbon windows, tall slim red-brick bell tower w/ slanted
        monopitch white-concrete cap & side-mounted cross, broad entry steps + Beisetal sign + 10 Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave90_v300"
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
    "waldkappel_bischhausen_kirche":  ( 37310.00,  12360.00),
    "bad_wildungen_hundsdorf_kirche": (-25210.00,  19200.00),
    "knuellwald_berndshausen_kirche": (  5690.00,  23250.00),
    "knuellwald_rengshausen_kirche":  (  9650.00,  27300.00),
}

# Signage Atlas UV Table (w90_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W90_UV = {
    "bisch_kir":      (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "hunds_kir":      (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":    (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "bernd_kir":      (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "rengs_kir":      (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":    (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "b7_bischhausen": (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "b253_hundsdorf": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "knuell_bernd":   (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "knuell_rengs":   (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w90_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W90_UV[key]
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
    add_w90_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_sloped_prism(ab, origin: Vector, u: Vector, v: Vector,
                     u0: float, u1: float, v0: float, v1: float,
                     z_bot_u0: float, z_bot_u1: float, z_top_u0: float, z_top_u1: float, mat: int, uv_s: float = 3.0):
    """Build a crisp 3D prism with independent sloped bottom & top edges."""
    def p(uc, vc, zc):
        return origin + u * uc + v * vc + Z_UP * zc

    b00, b10, b11, b01 = p(u0, v0, z_bot_u0), p(u1, v0, z_bot_u1), p(u1, v1, z_bot_u1), p(u0, v1, z_bot_u0)
    t00, t10, t11, t01 = p(u0, v0, z_top_u0), p(u1, v0, z_top_u1), p(u1, v1, z_top_u1), p(u0, v1, z_top_u0)
    du, dv = (u1 - u0) / uv_s, (v1 - v0) / uv_s
    dh0, dh1 = (z_top_u0 - z_bot_u0) / uv_s, (z_top_u1 - z_bot_u1) / uv_s
    ab.add_quad(t00, t10, t11, t01, [(0, 0), (du, 0), (du, dv), (0, dv)], mat)
    ab.add_quad(b01, b11, b10, b00, [(0, 0), (du, 0), (du, dv), (0, dv)], mat)
    ab.add_quad(b00, b10, t10, t00, [(0, 0), (du, 0), (du, dh1), (0, dh0)], mat)
    ab.add_quad(b11, b01, t01, t11, [(0, 0), (du, 0), (du, dh0), (0, dh1)], mat)
    ab.add_quad(b01, b00, t00, t01, [(0, 0), (dv, 0), (dv, dh0), (0, dh0)], mat)
    ab.add_quad(b10, b11, t11, t10, [(0, 0), (dv, 0), (dv, dh1), (0, dh1)], mat)


def build_w90_mats(tag="W90"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w90_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
    add("concrete",    make_solid_mat(f"{tag}_Concrete",   (0.80, 0.80, 0.77), roughness=0.76, spec=0.18))
    add("crimson",     make_solid_mat(f"{tag}_Crimson",    (0.56, 0.14, 0.14), roughness=0.58, spec=0.22))
    add("wood_dk",     make_solid_mat(f"{tag}_WoodDk",     (0.20, 0.15, 0.11), roughness=0.84, spec=0.14))
    add("ashlar_gr",   make_solid_mat(f"{tag}_AshlarGr",   (0.66, 0.66, 0.63), roughness=0.78, spec=0.20))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.52, 0.12, 0.10), roughness=0.74, spec=0.18))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.94, 0.94, 0.92), roughness=0.44, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.71, 0.66), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.36, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w90_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W90] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: waldkappel_bischhausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_bischhausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["waldkappel_bischhausen_kirche"], tg1)
    mats, M = build_w90_mats("BSH")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE BISCHHAUSEN (WALDKAPPEL) @ exact HVBG (37348.1, 12411.0, L=23.1, W=22.1, tot=34.3m!)
    # Matches ref_bischhausen_wp.jpg & ref_bischhausen_c1.jpg 1:1:
    #   - Massive red Buntsandstein fortified west tower (8.6 x 8.6m) w/ 4 terracotta-roofed hipped corner
    #     turret eaves (abgewalmte Ecken!), dark weathered vertical-timbered octagonal belfry drum,
    #     ICONIC BRIGHT TERRACOTTA-TILED BAROQUE DOME (ziegelgedeckte Welsche Haube!), dark-timber
    #     octagonal lantern & terracotta conical cap + weathervane!
    #   - Red Buntsandstein Gothic nave + 3-sided polygonal east choir apse w/ pointed Gothic tracery lancets!
    KCX, KCZ = 37348.1, 12411.0
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    kyw = math.radians(+0.5)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -5.0, 0.75, 31.0, 19.0, M["pave"], 4.4)
    # Red Buntsandstein Nave (+2.8m, 15.6 x 11.4m) + 3-Sided Polygonal Gothic East Choir Apse (+10.6m)!
    kbox(+2.8, 0.0, -5.0, 9.2, 15.6, 11.4, M["bunt_sand"], 2.8)
    add_uv_cyl(ab, kpt(+10.4, 0.0, -5.0), kpt(+10.4, 0.0, 9.2), 5.65, 5.65, 6, M["bunt_sand"], 2.8)
    add_uv_cyl(ab, kpt(+10.4, 0.0, 9.1), kpt(+10.4, 0.0, 15.6), 6.10, 0.20, 6, M["slate"], 3.0)
    add_hip_roof(ab, kpt(+2.8, 0.0, 0.0), ku, kv, 17.6, 12.6, 9.2, 15.8, M["slate"], ridge_ratio=0.72, uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-1.4, +3.2, +7.6):
            kbox(wu, sv_s * 5.76, 2.5, 7.6, 1.85, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 5.83, 2.75, 7.35, 1.45, 0.16, M["glass_lt"], 1.4)
            kbox(wu, sv_s * 5.89, 2.75, 7.35, 0.12, 0.08, M["oak_dk"], 1.0)

    # MASSIVE FORTIFIED RED BUNTSANDSTEIN WEST TOWER (-8.4m, 8.8 x 8.8m, 34m!) -- ref_bischhausen_wp.jpg!
    kt = kpt(-8.4, 0.0, 0.0)
    kbox(-8.4, 0.0, -5.0, 18.2, 8.8, 8.8, M["bunt_sand"], 2.8)
    for cu in (-4.35, +4.35):
        for cv in (-4.35, +4.35):
            kbox(-8.4 + cu, cv, 0.7, 18.2, 0.78, 0.78, M["sand"], 2.0)
    # Arched west doorway + sandstone wall string-course + 4 terracotta-roofed corner hip eaves!
    kbox(-12.86, 0.0, 0.75, 4.4, 0.30, 2.2, M["sand"], 1.6)
    kbox(-12.94, 0.0, 0.80, 4.1, 0.18, 1.65, M["oak_dk"], 1.4)
    add_hip_roof(ab, kt, ku, kv, 10.2, 10.2, 18.0, 21.8, M["roof_red"], ridge_ratio=0.35, uv_s=2.8)
    # Dark Weathered Timber Octagonal Belfry Drum (18.8..23.8m) w/ clocks centered on flat faces!
    add_uv_cyl(ab, kt + Z_UP * 18.8, kt + Z_UP * 23.8, 4.35, 4.35, 8, M["wood_dk"], 2.4)
    for k in range(0, 8, 2):
        ang = kyw + math.radians(k * 45.0 + 22.5)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_w90_sign(ab, kt + fd * 4.10 + Z_UP * 21.8, fd, 1.65, 1.65, "clock_black", M["atlas"], M["wood_dk"], 0.10)
    # ICONIC BRIGHT TERRACOTTA-TILED BAROQUE DOME (ziegelgedeckte Welsche Haube 23.7..29.0m!)
    add_uv_cyl(ab, kt + Z_UP * 23.6, kt + Z_UP * 25.4, 4.85, 4.15, 8, M["roof_red"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 25.3, kt + Z_UP * 27.6, 4.15, 2.85, 8, M["roof_red"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 27.5, kt + Z_UP * 29.0, 2.85, 1.85, 8, M["roof_red"], 2.4)
    # Dark-Timber Octagonal Lantern (28.8..31.4m) + Terracotta Conical Cap (31.3..34.0m) + Weathervane!
    add_uv_cyl(ab, kt + Z_UP * 28.8, kt + Z_UP * 31.4, 1.75, 1.75, 8, M["wood_dk"], 2.2)
    add_uv_cyl(ab, kt + Z_UP * 31.3, kt + Z_UP * 34.0, 2.20, 0.14, 8, M["roof_red"], 2.4)
    ab.add_cyl(kt + Z_UP * 33.8, kt + Z_UP * 36.8, 0.07, 0.03, 6, M["gold"])

    add_w90_sign(ab, kpt(-13.02, -2.8, 1.55), -ku, 4.4, 1.08, "bisch_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w90_sign(ab, kpt(+2.8, -5.94, 1.45), -kv, 4.4, 1.08, "bisch_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, 37303.0, 12399.0, "b7_bischhausen", M["atlas"], M["galv"])

    hero_fw_bs = [
        (37351.7, 12378.9, 18.2,  8.8, +125.2, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (37372.2, 12438.5, 15.7, 11.6, +129.0, 9.2, 4.1, M["oak_red"], M["cream"]),
        (37344.0, 12449.4, 15.5, 11.6,  -63.7, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (37316.8, 12367.9, 16.1, 11.6, +165.3, 9.2, 3.6, M["oak_red"], M["white"]),
        (37285.4, 12375.6, 13.5, 11.1,   -1.1, 7.1, 4.1, M["oak_dk"],  M["cream"]),
        (37443.9, 12414.4, 13.5,  9.2, +171.6, 8.8, 3.7, M["oak_red"], M["white"]),
        (37300.7, 12496.5, 13.5,  8.8,   -2.7, 8.3, 3.8, M["oak_dk"],  M["ochre"]),
        (37441.8, 12439.3, 19.5,  8.8,  -13.0, 7.7, 3.6, M["oak_red"], M["cream"]),
        (37414.2, 12483.5, 13.5,  9.0,  -54.5, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (37427.7, 12469.4, 16.9, 11.1,  -21.5, 9.2, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bs:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (37140.0 <= bcx <= 37490.0 and 12200.0 <= bcz <= 12530.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - 37303.0, bcz - 12399.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_bs):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BSH] Built 1:1 Ev. Kirche Bischhausen (Terracotta Dome + Timber Drum) + B 7 + 10 Fachwerk + {built} homes", flush=True)
    return export_w90_glb(ab, mats, "Waldkappel_Bischhausen_Kirche", "waldkappel_bischhausen_kirche")


# ==============================================================================
# SECTOR 2: bad_wildungen_hundsdorf_kirche.glb (radius: 2000)
# ==============================================================================
def build_hundsdorf(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bad_wildungen_hundsdorf_kirche"], tg2)
    mats, M = build_w90_mats("HND")
    ab = ArchBuilder()

    # 1:1 1900-1902 NEO-GOTHIC EV. KIRCHE HUNDSDORF (BAURAT WILHELM MUELLER, AROLSEN)
    # Exact HVBG (-25168.3, 19218.9, L=19.4, W=11.8, tot=27.9m, yaw_b=+120.1deg -> +30.1deg!)
    # Buttressed red-sandstone & brick Neo-Gothic hall church w/ pointed Gothic lancets,
    # gable tracery rose, tall 28.5m Neo-Gothic bell tower w/ dark-slate spire & 4 corner spirelets!
    HCX, HCZ = -25168.3, 19218.9
    HY = max(tg2.height_at(HCX + dx, HCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    hyw = math.radians(+30.1)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    hbox(0.0, 0.0, -5.0, 0.80, 27.5, 17.5, M["pave"], 4.4)
    # Neo-Gothic Buttressed Red-Sandstone Hall Nave (+2.4m, 15.6 x 11.4m, steep dark-slate roof!)
    hbox(+2.4, 0.0, -5.0, 8.8, 15.6, 11.4, M["bunt_sand"], 2.8)
    add_gable_roof(ab, hpt(+2.4, 0.0, 0.0), hu, hv, 16.6, 12.4, 8.8, 15.4, M["slate"], M["bunt_sand"], uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for bu in (-4.8, -0.4, +4.0, +8.4):
            hbox(bu, sv_s * 6.00, -4.5, 7.6, 0.85, 0.90, M["sand"], 2.0)  # Stepped Neo-Gothic buttresses!
        for wu in (-2.6, +1.8, +6.2):
            hbox(wu, sv_s * 5.76, 2.2, 7.6, 1.75, 0.24, M["sand"], 1.6)
            hbox(wu, sv_s * 5.83, 2.45, 7.35, 1.35, 0.16, M["glass_lt"], 1.4)
            hbox(wu, sv_s * 5.89, 2.45, 7.35, 0.10, 0.08, M["frame_w"], 1.0)
            hbox(wu, sv_s * 5.89, 4.9, 5.0, 1.35, 0.08, M["frame_w"], 1.0)

    # Tall 1902 Neo-Gothic West Bell Tower (-7.8m, 6.2 x 6.2m, z=-5..29.5m) w/ 4 Corner Spirelets (Ecktuerme)!
    ht = hpt(-7.8, 0.0, 0.0)
    hbox(-7.8, 0.0, -5.0, 17.6, 6.2, 6.2, M["bunt_sand"], 2.8)
    for cu in (-3.25, +3.25):
        for cv in (-3.25, +3.25):
            hbox(-7.8 + cu, cv, -4.5, 11.5, 0.95, 0.95, M["sand"], 2.0)
    hbox(-7.8, 0.0, 17.4, 17.85, 6.8, 6.8, M["sand"], 2.2)
    # Neo-Gothic west portal & belfry lancets + clocks
    hbox(-10.96, 0.0, 0.80, 4.6, 0.30, 2.1, M["sand"], 1.6)
    hbox(-11.04, 0.0, 0.85, 4.3, 0.18, 1.55, M["oak_dk"], 1.4)
    for fd in (hu, -hu, hv, -hv):
        rv_l = Z_UP.cross(fd).normalized()
        ang = math.atan2(fd.y, fd.x)
        for sl in (-0.58, +0.58):
            add_uv_box(ab, ht + fd * 3.16 + rv_l * sl + Z_UP * 14.8, Vector((0.22, 0.72, 2.35)), ang, M["dark"], 1.4)
        add_w90_sign(ab, ht + fd * 3.20 + Z_UP * 11.6, fd, 1.60, 1.60, "clock_white", M["atlas"], M["sand"], 0.10)
    # Steep 8-sided Dark-Slate Neo-Gothic Spire (17.7..28.8m) flanked by 4 Corner Spirelets!
    add_uv_cyl(ab, ht + Z_UP * 17.6, ht + Z_UP * 28.8, 3.05, 0.12, 8, M["slate"], 2.4)
    for cu in (-2.55, +2.55):
        for cv in (-2.55, +2.55):
            sp_p = hpt(-7.8 + cu, cv, 17.6)
            add_uv_cyl(ab, sp_p, sp_p + Z_UP * 4.2, 0.65, 0.06, 6, M["slate"], 2.0)
    ab.add_cyl(ht + Z_UP * 28.6, ht + Z_UP * 31.6, 0.07, 0.03, 6, M["gold"])

    add_w90_sign(ab, hpt(+2.4, -6.02, 1.35), -hv, 4.2, 1.05, "hunds_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w90_sign(ab, hpt(+2.4, +6.02, 1.35), +hv, 4.2, 1.05, "hunds_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, -25079.0, 19293.0, "b253_hundsdorf", M["atlas"], M["galv"])

    hero_fw_hn = [
        (-25177.7, 19257.1, 13.6, 10.7,  -67.0, 7.3, 3.6, M["oak_dk"],  M["white"]),
        (-25144.7, 19186.8, 13.5,  8.8, -138.4, 6.8, 3.6, M["oak_red"], M["cream"]),
        (-25132.3, 19198.8, 19.5, 10.1, +130.4, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-25091.1, 19213.6, 17.0,  8.8,  +50.3, 8.6, 3.6, M["oak_red"], M["white"]),
        (-25127.9, 19144.8, 19.5, 11.6,  +37.2, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (-25083.9, 19237.5, 18.6, 11.6,  -44.5, 9.1, 3.6, M["oak_red"], M["white"]),
        (-25119.9, 19291.9, 16.9,  8.8,  -79.3, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-25240.8, 19163.6, 17.1,  8.8,  -81.9, 8.0, 3.6, M["oak_red"], M["cream"]),
        (-25187.8, 19125.9, 14.1,  8.8,  +49.6, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (-25209.7, 19125.2, 15.1, 10.6, +138.3, 9.2, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hn:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-25380.0 <= bcx <= -25040.0 and 19040.0 <= bcz <= 19360.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 25.0 or math.hypot(bcx - (-25079.0), bcz - 19293.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_hn):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HND] Built 1:1 1902 Neo-Gothic Ev. Kirche Hundsdorf + B 253 + 10 Fachwerk + {built} homes", flush=True)
    return export_w90_glb(ab, mats, "Bad_Wildungen_Hundsdorf_Kirche", "bad_wildungen_hundsdorf_kirche")


# ==============================================================================
# SECTOR 3: knuellwald_berndshausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_berndshausen(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["knuellwald_berndshausen_kirche"], tg3)
    mats, M = build_w90_mats("BRD")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE BERNDSHAUSEN (KNUELLWALD) @ exact HVBG (5651.8, 23253.7, L=16.4, W=8.9, tot=20.0m, yaw_b=+28.1deg!)
    # Matches ref_berndshausen_c2.jpg 1:1:
    #   - Tall rough-hewn stone Kirchhofmauer retaining wall wrapping hilltop churchyard
    #   - Warm cream-plastered Baroque hall church w/ dressed sandstone corner quoins, segmental white-grid
    #     windows & dark-red hipped clay-tile roof
    #   - DISTINCTIVE SQUARE TOWER BASE w/ CREAM-PLASTERED SOUTH FACE & DARK-SLATE SHINGLED WEST/EAST FACES
    #     bordered by dark-slate corner strips & BOLD CRIMSON-RED EAVE TRIM BAND -> OCTAGONAL DARK-SLATE
    #     BELFRY w/ CRIMSON TOP BAND -> SQUAT BULBOUS BAROQUE DARK-SLATE ONION DOME + WEATHERVANE!
    BCX, BCZ = 5651.8, 23253.7
    BY = max(tg3.height_at(BCX + dx, BCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    byw = math.radians(+28.1)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # High rough-hewn stone Kirchhofmauer retaining terrace (ref_berndshausen_c2.jpg!)
    bbox(0.0, 0.0, -5.5, 1.80, 24.5, 16.5, M["wehr_stone"], 2.8)
    bbox(0.0, 0.0, 1.75, 1.90, 24.0, 16.0, M["pave"], 4.4)
    bbox(0.0, -8.15, 1.80, 2.75, 24.6, 0.65, M["wehr_stone"], 2.6)
    bbox(-12.15, 0.0, 1.80, 2.75, 0.65, 16.6, M["wehr_stone"], 2.6)

    # Cream-Plastered Baroque Hall Nave (+0.0m, 16.8 x 9.2m, sandstone corner quoins + terracotta hip roof!)
    bbox(0.0, 0.0, 1.8, 9.2, 16.8, 9.2, M["cream"], 3.4)
    for cu in (-8.35, +8.35):
        for cv in (-4.55, +4.55):
            bbox(cu, cv, 1.8, 9.2, 0.72, 0.72, M["sand"], 2.0)
    add_hip_roof(ab, bpt(0.0, 0.0, 0.0), bu, bv, 17.8, 10.2, 9.2, 14.8, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.6, +0.0, +4.6):
            bbox(wu, sv_s * 4.66, 3.6, 7.6, 1.75, 0.24, M["sand"], 1.6)
            bbox(wu, sv_s * 4.72, 3.85, 7.35, 1.35, 0.16, M["glass_lt"], 1.4)
            bbox(wu, sv_s * 4.78, 3.85, 7.35, 0.10, 0.08, M["frame_w"], 1.0)
            for zh in (4.8, 5.8, 6.8):
                bbox(wu, sv_s * 4.78, zh, zh + 0.08, 1.35, 0.08, M["frame_w"], 1.0)

    # ICONIC BERNDSHAUSEN ROOF-RIDGE TOWER (+4.8m): Half-Cream / Half-Dark-Slate Base + CRIMSON EAVES + Onion Dome!
    bt = bpt(+4.8, 0.0, 0.0)
    bbox(+4.8, 0.0, 9.0, 15.6, 5.8, 5.8, M["slate"], 2.4)            # Dark-slate West/East/North faces
    bbox(+4.8, -2.86, 9.1, 15.5, 4.7, 0.18, M["cream"], 2.8)         # Iconic cream-plastered south face w/ slate corner edges!
    bbox(+4.8, 0.0, 15.5, 15.95, 6.5, 6.5, M["crimson"], 2.0)        # BOLD CRIMSON-RED EAVE TRIM BAND (ref_berndshausen_c2.jpg!)
    # Octagonal Dark-Slate Belfry (15.9..19.8m) w/ arched louvers & SECOND CRIMSON CORNICE BAND!
    add_uv_cyl(ab, bt + Z_UP * 15.8, bt + Z_UP * 19.8, 2.75, 2.75, 8, M["slate"], 2.4)
    for k in range(0, 8, 2):
        ang = byw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, bt + fd * 2.66 + Z_UP * 18.0, Vector((0.20, 0.95, 1.65)), ang, M["dark"], 1.4)
    add_uv_cyl(ab, bt + Z_UP * 19.65, bt + Z_UP * 20.05, 3.05, 3.05, 8, M["crimson"], 2.0)
    # Squat Bulbous Dark-Slate Baroque Onion Dome (20.0..23.6m) + Weathervane!
    add_uv_cyl(ab, bt + Z_UP * 20.0, bt + Z_UP * 21.4, 2.65, 2.95, 8, M["slate"], 2.4)
    add_uv_cyl(ab, bt + Z_UP * 21.3, bt + Z_UP * 22.8, 2.95, 1.55, 8, M["slate"], 2.4)
    add_uv_cyl(ab, bt + Z_UP * 22.7, bt + Z_UP * 23.8, 1.55, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(bt + Z_UP * 23.6, bt + Z_UP * 26.4, 0.07, 0.03, 6, M["gold"])

    add_w90_sign(ab, bpt(0.0, -8.52, 1.35), -bv, 4.4, 1.08, "bernd_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w90_sign(ab, bpt(0.0, +4.82, 2.65), +bv, 4.4, 1.08, "bernd_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, 5695.0, 23379.0, "knuell_bernd", M["atlas"], M["galv"])

    hero_fw_bd = [
        (5682.8, 23277.5, 19.5, 11.5, +107.8, 9.2, 4.2, M["oak_dk"],  M["white"]),
        (5652.3, 23294.6, 13.5, 10.4, +155.5, 9.2, 3.6, M["oak_red"], M["cream"]),
        (5635.0, 23303.4, 18.6, 11.6,  -53.9, 8.4, 3.6, M["oak_dk"],  M["ochre"]),
        (5707.5, 23246.5, 18.6, 10.9, +129.9, 9.2, 3.8, M["oak_red"], M["white"]),
        (5704.3, 23282.9, 13.6, 11.6, +100.4, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (5619.0, 23311.4, 14.5, 11.6, +129.2, 8.0, 3.6, M["oak_red"], M["white"]),
        (5587.6, 23235.7, 13.5, 11.6, +126.3, 9.1, 3.9, M["oak_dk"],  M["ochre"]),
        (5615.3, 23332.6, 13.6, 11.6,  -48.8, 8.8, 3.6, M["oak_red"], M["cream"]),
        (5566.4, 23235.7, 18.7,  8.9,  +38.0, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (5705.3, 23180.9, 16.1, 11.6,  -71.5, 9.2, 4.3, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bd:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (5520.0 <= bcx <= 5860.0 and 23090.0 <= bcz <= 23410.0):
            continue
        if math.hypot(bcx - BCX, bcz - BCZ) < 24.0 or math.hypot(bcx - 5695.0, bcz - 23379.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_bd):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BRD] Built 1:1 Ev. Kirche Berndshausen (Cream/Slate + Crimson Trim + Onion Dome) + 10 Fachwerk + {built} homes", flush=True)
    return export_w90_glb(ab, mats, "Knuellwald_Berndshausen_Kirche", "knuellwald_berndshausen_kirche")


# ==============================================================================
# SECTOR 4: knuellwald_rengshausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_rengshausen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["knuellwald_rengshausen_kirche"], tg4)
    mats, M = build_w90_mats("RNG")
    ab = ArchBuilder()

    # 1:1 MID-CENTURY MODERNIST EV. KIRCHE RENGSHAUSEN @ exact HVBG (9626.5, 27298.5, L=23.4, W=19.4, tot=18.6m!)
    # Matches ref_rengshausen_c0.jpg 1:1:
    #   - Warm red-brick hall nave w/ ASYMMETRIC SLOPING MONOPITCH ROOF (Pultdach rising toward tower!)
    #   - Bold crisp WHITE-CONCRETE SLOPING FASCIA BEAMS framing continuous upper clerestory ribbon windows!
    #   - Tall slim red-brick modernist BELL TOWER w/ SLANTED MONOPITCH WHITE-CONCRETE CAP & side-mounted cross!
    #   - Broad concrete entry staircase leading up to dark-oak recessed portal & parish display cabinet!
    RCX, RCZ = 9626.5, 27298.5
    RY = max(tg4.height_at(RCX + dx, RCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-9.0, 0.0, 9.0)) - 0.15
    ryw = math.radians(+9.4)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))
    rorig = fr.pt(RCX, RCZ, RY)

    def rpt(lu, lv, lz):
        return rorig + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    # Paved terraced forecourt & broad 6-step concrete entrance staircase (ref_rengshausen_c0.jpg!)
    rbox(0.0, 0.0, -5.0, 0.90, 28.0, 21.0, M["pave"], 4.4)
    for st in range(6):
        rbox(+7.2, -10.5 - st * 0.45, -1.5, 0.95 - st * 0.16, 4.4, 0.55, M["concrete"], 2.0)

    # Main Red-Brick Sloping Monopitch Nave (-12.0..+4.2m, rising cleanly w/ parallel sloped clerestory & white concrete fascia!)
    add_sloped_prism(ab, rorig, ru, rv, -12.0, +4.2, -7.2, +7.2, -4.5, -4.5, 4.6, 10.6, M["bunt_sand"], 2.6)
    add_sloped_prism(ab, rorig, ru, rv, -12.1, +4.3, -7.30, +7.30, 4.5, 10.5, 5.5, 11.5, M["glass"], 2.0)      # Parallel sloped clerestory glass!
    add_sloped_prism(ab, rorig, ru, rv, -12.5, +4.7, -7.65, +7.65, 5.4, 11.4, 6.25, 12.25, M["concrete"], 2.2) # Crisp parallel sloped white fascia!
    add_sloped_prism(ab, rorig, ru, rv, -12.6, +4.8, -7.75, +7.75, 6.25, 12.25, 6.55, 12.55, M["slate"], 2.6)  # Slim sloped dark roof cap!
    # Dark-oak recessed main portal right beside tower base (+6.8, -6.6)
    rbox(+6.8, -6.48, 0.90, 4.1, 3.4, 0.32, M["dark"], 1.4)

    # TALL SLIM RED-BRICK MODERNIST BELL TOWER (+7.4m, 5.4 x 6.4m) w/ PARALLEL SLANTED WHITE CONCRETE CAP & SIDE CROSS!
    add_sloped_prism(ab, rorig, ru, rv, +4.4, +10.2, -6.4, +0.2, -4.5, -4.5, 17.6, 20.6, M["bunt_sand"], 2.6)
    add_sloped_prism(ab, rorig, ru, rv, +4.2, +10.4, -6.6, +0.4, 17.5, 20.5, 18.6, 21.6, M["concrete"], 2.2)   # Parallel slanted concrete crown!
    add_sloped_prism(ab, rorig, ru, rv, +4.1, +10.5, -6.7, +0.5, 18.6, 21.6, 18.9, 21.9, M["slate"], 2.6)
    # Signature Modernist Side-Mounted Cross on high right edge of tower (+10.55m, z=18.8..24.4m)!
    rbox(+10.55, -3.1, 18.6, 24.4, 0.18, 0.22, M["dark"], 1.0)
    rbox(+10.55, -3.1, 22.4, 22.65, 0.18, 2.2, M["dark"], 1.0)

    add_w90_sign(ab, rpt(+1.5, -7.85, 2.20), -rv, 4.2, 1.08, "rengs_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w90_sign(ab, rpt(+1.5, +7.85, 2.20), +rv, 4.2, 1.08, "rengs_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, 9535.0, 27321.0, "knuell_rengs", M["atlas"], M["galv"])

    hero_fw_rn = [
        (9605.8, 27332.2, 19.0, 11.6, +168.4, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (9581.5, 27304.1, 13.5,  9.2,  +14.5, 7.9, 3.6, M["oak_red"], M["cream"]),
        (9581.3, 27276.2, 13.5, 10.3, +104.8, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (9665.2, 27257.9, 14.5, 11.0, -126.3, 8.7, 4.4, M["oak_red"], M["white"]),
        (9637.9, 27363.5, 15.1,  9.1, -177.4, 6.8, 3.6, M["oak_dk"],  M["cream"]),
        (9597.0, 27359.1, 13.7,  9.3, +109.2, 9.2, 3.6, M["oak_red"], M["white"]),
        (9692.6, 27285.0, 13.6, 11.6,  +37.2, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (9679.5, 27343.7, 13.5, 11.6,  -27.2, 9.2, 4.0, M["oak_red"], M["cream"]),
        (9611.5, 27227.3, 18.0, 11.6, -110.8, 7.5, 3.6, M["oak_dk"],  M["white"]),
        (9702.6, 27252.5, 13.5,  8.8, -134.1, 9.2, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_rn:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (9480.0 <= bcx <= 9820.0 and 27140.0 <= bcz <= 27460.0):
            continue
        if math.hypot(bcx - RCX, bcz - RCZ) < 25.0 or math.hypot(bcx - 9535.0, bcz - 27321.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_rn):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[RNG] Built 1:1 Modernist Monopitch Red-Brick Ev. Kirche Rengshausen + 10 Fachwerk + {built} homes", flush=True)
    return export_w90_glb(ab, mats, "Knuellwald_Rengshausen_Kirche", "knuellwald_rengshausen_kirche")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave90_scene_data.json"), "r", encoding="utf-8"))
    results = {}
    if only is None or "bischhausen" in only:
        tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bischhausen.json"))
        results["waldkappel_bischhausen_kirche"] = build_bischhausen(scene["bischhausen"], tg1)
    if only is None or "hundsdorf" in only:
        tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hundsdorf.json"))
        results["bad_wildungen_hundsdorf_kirche"] = build_hundsdorf(scene["hundsdorf"], tg2)
    if only is None or "berndshausen" in only:
        tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_berndshausen.json"))
        results["knuellwald_berndshausen_kirche"] = build_berndshausen(scene["berndshausen"], tg3)
    if only is None or "rengshausen" in only:
        tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_rengshausen.json"))
        results["knuellwald_rengshausen_kirche"] = build_rengshausen(scene["rengshausen"], tg4)

    print("\n=== WAVE 90 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 93 --
4 Uncovered North Hesse Heritage Mega-Tiles (3.2-5.6 km clear of all 436 landmarks!):
  1. felsberg_wolfershausen_wehrkirche.glb (radius: 2000)
       (1:1 Ev. Wehrkirche Wolfershausen matching ref_wolfershausen_c0/c1.jpg:
        massive 12th-c. rubble-stone fortified west tower w/ steep slate Walmdach helm,
        4 protruding arched-gabled slate Schallluken dormers & twin ridge finials/weathervane,
        1484 Gothic rubble-stone nave + 3/8 polygonal east apse w/ bright red clay tile roof,
        tall white Sprossenfenster & Gothic lancet windows + L 3221 sign + 10 Fachwerk!)
  2. brilon_bontkirchen_st_vitus.glb (radius: 2000)
       (1:1 1896 Neo-Gothic Kath. Pfarrkirche St. Vitus matching ref_bontkirchen_c0/c2.jpg:
        high rubble-stone retaining terrace wall w/ dark timber railing & entry stairs,
        bright white plastered hall nave + stepped-down narrower east choir w/ dark charcoal
        Sauerland slate gable roofs, tall slender white west tower w/ sandstone stringcourse,
        side entrance porch, steep 4-sided slate pyramid spire & 4 white clocks + L 800 sign + 10 Fachwerk!)
  3. trendelburg_langenthal_kirche.glb (radius: 2000)
       (1:1 1556/1678 Ev. Kirche Langenthal matching ref_langenthal_c2/c3.jpg:
        rough-coursed limestone rubble-stone hall church, terracotta red tile Krueppelwalm roof
        w/ east dark-timbered Fachwerk upper gable, HUGE iconic 1812 two-tier pale wood-boarded
        west Dachreiter tower w/ slate drip cornices & flared dark-slate pyramid spire + weathervane,
        4 deep round-arched sunburst windows, oak portal & sandstone grave stelae + 10 Fachwerk!)
  4. melsungen_guensterode_kirche.glb (radius: 2000)
       (1:1 Ev. St. Andreas-Kirche Guensterode matching ref_guensterode_web_0.jpg & sat_zoom4.jpg:
        1350 massive fortified sandstone Wehrturm w/ corner quoins, narrow arrow slits, timbered
        belfry loft w/ 4 black-gold clocks & steep dark-slate pyramid helm, rubble-base & warm
        plastered nave w/ dark charcoal-slate Krueppelwalm roof, arched sandstone windows &
        Kirchhofmauer retaining terrace + L 3147 sign + 10 Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave93_v300"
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
    "felsberg_wolfershausen_wehrkirche": (  3078.90,   7840.50),
    "brilon_bontkirchen_st_vitus":       (-51857.30, -11333.40),
    "trendelburg_langenthal_kirche":     ( -2840.60, -39732.10),
    "melsungen_guensterode_kirche":      ( 18197.80,   9199.80),
}

# Signage Atlas UV Table (w93_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W93_UV = {
    "wolf_kir":           (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "bont_kir":           (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":        (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "lang_kir":           (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "guen_kir":           (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":        (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "sign_wolfershausen": (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sign_bontkirchen":   (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "sign_langenthal":    (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "sign_guensterode":   (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w93_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W93_UV[key]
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
    add_w93_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def build_w93_mats(tag="W93"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w93_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.95, 0.95, 0.92), roughness=0.58, spec=0.24))
    add("board_lt",    make_solid_mat(f"{tag}_BoardLt",    (0.84, 0.84, 0.78), roughness=0.74, spec=0.18))
    add("concrete",    make_solid_mat(f"{tag}_Concrete",   (0.76, 0.76, 0.72), roughness=0.78, spec=0.18))
    add("wood_dk",     make_solid_mat(f"{tag}_WoodDk",     (0.20, 0.15, 0.11), roughness=0.84, spec=0.14))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.52, 0.12, 0.10), roughness=0.74, spec=0.18))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.95, 0.95, 0.93), roughness=0.42, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.71, 0.66), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.13, 0.15, 0.18), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.11, 0.16), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.32, 0.48, 0.60), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w93_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W93] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: felsberg_wolfershausen_wehrkirche.glb (radius: 2000)
# ==============================================================================
def build_wolfershausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["felsberg_wolfershausen_wehrkirche"], tg1)
    mats, M = build_w93_mats("WLF")
    ab = ArchBuilder()

    # 1:1 EV. WEHRKIRCHE WOLFERSHAUSEN @ exact HVBG (3078.9, 7840.5, L=22.1, W=8.9, tot=27.0m, yaw_b=+36.9deg)
    # Matches ref_wolfershausen_c0.jpg & ref_wolfershausen_c1.jpg 1:1:
    #   - Massive 12th-c. rubble-stone fortified west tower (-u) w/ narrow arrow-slits & steep slate
    #     Walmdach pyramid roof + 4 protruding arched-gabled slate Schallluken dormers + twin ridge finials!
    #   - 1484 Gothic rubble-stone nave + 3/8 polygonal east apse (+u) w/ steep bright terracotta-red
    #     clay tile roof, tall white-grid Sprossenfenster on south wall, pointed Gothic choir lancets,
    #     pointed sandstone north portal & apse ridge finial!
    KCX, KCZ = 3078.9, 7840.5
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    kyw = math.radians(+36.9)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Low stone perimeter curb plinth under church
    kbox(+0.4, 0.0, -5.0, 0.55, 25.0, 13.0, M["plinth"], 4.0)

    # 1484 Gothic Rubble-Stone Nave (+1.8m, L=13.4m, W=8.9m, z=-5.0..7.6m) + 3/8 Polygonal East Apse (+8.6m)
    kbox(+1.8, 0.0, -5.0, 7.6, 13.4, 8.9, M["wehr_stone"], 2.8)
    kbox(+1.8, 0.0, 0.45, 0.95, 13.8, 9.3, M["sill"], 2.4)
    # 3/8 polygonal east choir apse (6-sided cylinder seamlessly extending the nave east)
    add_uv_cyl(ab, kpt(+8.4, 0.0, -5.0), kpt(+8.4, 0.0, 7.6), 4.45, 4.45, 6, M["wehr_stone"], 2.8)
    add_uv_cyl(ab, kpt(+8.4, 0.0, 0.45), kpt(+8.4, 0.0, 0.95), 4.65, 4.65, 6, M["sill"], 2.4)
    # Steep bright terracotta clay tile roof over nave + polygonal apse hip (flush against tower east wall!) + apse finial!
    add_hip_roof(ab, kpt(+4.5, 0.0, 0.0), ku, kv, 17.2, 9.8, 7.6, 14.0, M["roof_red"], ridge_ratio=0.72, uv_s=2.6)
    add_gable_roof(ab, kpt(-1.0, 0.0, 0.0), ku, kv, 6.2, 9.8, 7.6, 14.0, M["roof_red"], M["wehr_stone"], uv_s=2.6)
    ab.add_cyl(kpt(+9.6, 0.0, 13.7), kpt(+9.6, 0.0, 15.1), 0.06, 0.04, 6, M["dark"])
    add_uv_cyl(ab, kpt(+9.6, 0.0, 14.3), kpt(+9.6, 0.0, 14.75), 0.24, 0.24, 8, M["dark"], 1.0)
    # Dark roof gutters & corner downspouts
    for sv_s in (-1.0, 1.0):
        kbox(+1.8, sv_s * 4.82, 7.40, 7.62, 13.6, 0.16, M["dark"], 1.4)
        ab.add_cyl(kpt(+8.0, sv_s * 4.60, 0.4), kpt(+8.0, sv_s * 4.60, 7.45), 0.07, 0.07, 6, M["dark"])

    # SOUTH WALL (-v, ref_wolfershausen_c0.jpg): 2 tall white-grid Sprossenfenster + 1 pointed Gothic choir window!
    for wu in (-2.2, +2.2):
        kbox(wu, -4.50, 1.55, 5.15, 1.85, 0.22, M["sill"], 1.6)
        kbox(wu, -4.54, 1.72, 5.00, 1.55, 0.16, M["glass"], 1.4)
        # Crisp 3D white Sprossenfenster grid (3 verticals + 5 horizontals!)
        for gm in (-0.42, 0.0, +0.42):
            kbox(wu + gm, -4.60, 1.72, 5.00, 0.07, 0.06, M["frame_w"], 1.0)
        for gh in (1.76, 2.40, 3.04, 3.68, 4.32, 4.96):
            kbox(wu, -4.60, gh - 0.03, gh + 0.03, 1.55, 0.06, M["frame_w"], 1.0)
    # Pointed Gothic choir windows (south-east & north-east & east apse!)
    for (wu, wv, wy_add) in [(+6.5, -4.50, 0.0), (+6.5, +4.50, 0.0), (+10.9, -2.15, math.radians(30)), (+10.9, +2.15, math.radians(-30))]:
        wpt = kpt(wu, wv, 3.70)
        add_uv_box(ab, wpt, Vector((1.45, 0.24, 2.75)), kyw + wy_add, M["sill"], 1.4)
        add_uv_box(ab, wpt + Vector((0, 0, 0)), Vector((1.12, 0.30, 2.40)), kyw + wy_add, M["glass_lt"], 1.4)
        add_uv_box(ab, wpt, Vector((0.08, 0.34, 2.40)), kyw + wy_add, M["frame_w"], 1.0)
        add_uv_box(ab, wpt, Vector((1.12, 0.34, 0.08)), kyw + wy_add, M["frame_w"], 1.0)
    # NORTH WALL (+v, ref_wolfershausen_c1.jpg): Pointed-arch sandstone portal w/ oak double door near tower!
    kbox(-3.2, +4.52, 0.55, 3.65, 2.15, 0.30, M["sand"], 1.6)
    kbox(-3.2, +4.60, 0.60, 3.30, 1.50, 0.20, M["wood_dk"], 1.4)

    # MASSIVE 12TH-C. FORTIFIED RUBBLE-STONE WEST TOWER (-7.4m, 7.2 x 7.2m, z=-5..15.2m)
    kt = kpt(-7.4, 0.0, 0.0)
    kbox(-7.4, 0.0, -5.0, 15.2, 7.2, 7.2, M["wehr_stone"], 2.8)
    for cu in (-3.55, +3.55):
        for cv in (-3.55, +3.55):
            kbox(-7.4 + cu, cv, 0.5, 15.2, 0.65, 0.65, M["sand"], 2.0)
    # Narrow medieval arrow-slits (Schiessscharten) + small square ground window on south base (ref_wolfershausen_c0.jpg!)
    kbox(-8.4, -3.66, 1.15, 2.45, 1.30, 0.18, M["sill"], 1.4)
    kbox(-8.4, -3.70, 1.28, 2.32, 1.05, 0.14, M["glass"], 1.2)
    kbox(-8.4, -3.74, 1.28, 2.32, 0.07, 0.05, M["frame_w"], 1.0)
    kbox(-8.4, -3.74, 1.77, 1.83, 1.05, 0.05, M["frame_w"], 1.0)
    for sz in (4.2, 8.6, 11.8):
        kbox(-7.4, -3.66, sz, sz + 0.95, 0.32, 0.18, M["dark"], 1.0)
        kbox(-7.4, +3.66, sz, sz + 0.95, 0.32, 0.18, M["dark"], 1.0)
        kbox(-11.06, 0.0, sz, sz + 0.95, 0.18, 0.32, M["dark"], 1.0)

    # SIGNATURE STEEP SLATE WALMDACH TOWER ROOF (z=15.0..25.6m) + 4 ARCHED-GABLED SCHALLLUKEN DORMERS!
    add_hip_roof(ab, kt, ku, kv, 8.3, 8.3, 15.0, 25.6, M["slate"], ridge_ratio=0.20, uv_s=2.4)
    # 4 iconic protruding slate-clad bell dormers (one on S, N, W, E slopes, z=15.6..20.2m!)
    for (du, dv, dyaw) in [
        (0.0, -3.15, 0.0),
        (0.0, +3.15, math.pi),
        (-3.15, 0.0, -math.pi * 0.5),
        (+3.15, 0.0, +math.pi * 0.5),
    ]:
        dp = kt + ku * du + kv * dv
        da = kyw + dyaw
        du_v = Vector((math.cos(da), math.sin(da), 0.0))
        dv_v = Vector((-math.sin(da), math.cos(da), 0.0))
        # Slate dormer body protruding outward from pyramid roof
        add_uv_box(ab, dp + Z_UP * 17.5, Vector((2.15, 2.25, 3.8)), da, M["slate"], 2.0)
        # Louvered dark bell-opening on outer face
        add_uv_box(ab, dp - dv_v * 1.14 + Z_UP * 18.0, Vector((1.20, 0.18, 1.35)), da, M["dark"], 1.2)
        # Steep curved/pitched slate dormer hood + tiny finial!
        add_hip_roof(ab, dp, du_v, dv_v, 2.45, 2.65, 19.3, 21.4, M["slate"], ridge_ratio=0.15, uv_s=2.0)
        ab.add_cyl(dp - dv_v * 0.5 + Z_UP * 21.2, dp - dv_v * 0.5 + Z_UP * 22.1, 0.04, 0.02, 6, M["dark"])
    # Twin ridge ball finials + weathervane at ridge ends!
    for ru in (-0.80, +0.80):
        rp = kt + ku * ru
        ab.add_cyl(rp + Z_UP * 25.4, rp + Z_UP * 27.6, 0.06, 0.03, 6, M["dark"])
        add_uv_cyl(ab, rp + Z_UP * 26.2, rp + Z_UP * 26.6, 0.22, 0.22, 8, M["gold"], 1.0)
    add_uv_box(ab, kt - ku * 0.80 + Z_UP * 27.2, Vector((0.85, 0.05, 0.35)), kyw, M["gold"], 1.0)

    # Plaque on south lawn side + verified road verge L 3221 sign!
    add_w93_sign(ab, kpt(-2.0, -4.68, 1.05), -kv, 4.4, 1.05, "wolf_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w93_sign(ab, kpt(-11.16, 0.0, 2.10), -ku, 4.4, 1.05, "wolf_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 3021.5, 7873.9, "sign_wolfershausen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-73.8)), math.sin(math.radians(-73.8)), 0.0)))

    # 10 Authentic 3D Hessian Fachwerk Houses around Wolfershausen Kirchhof
    hero_fw_wlf = [
        (3089.8, 7812.2, 16.2, 11.2,  -66.3, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (3122.2, 7834.4, 13.3, 10.2, +176.1, 8.2, 3.8, M["oak_red"], M["cream"]),
        (3034.8, 7853.6, 12.4, 10.8,  +45.8, 8.8, 4.0, M["oak_dk"],  M["ochre"]),
        (3028.3, 7827.6, 20.0, 11.4, -156.4, 7.6, 3.6, M["oak_red"], M["white"]),
        (3113.8, 7798.3, 18.4,  7.6, -177.0, 8.2, 3.6, M["oak_dk"],  M["cream"]),
        (3128.4, 7811.4, 12.8,  8.5,  -82.2, 8.8, 4.0, M["oak_red"], M["white"]),
        (3022.0, 7850.3, 20.6, 10.5, -139.3, 8.0, 3.8, M["oak_dk"],  M["cream"]),
        (3108.3, 7895.9, 16.1, 10.2,  +15.8, 8.8, 4.0, M["oak_red"], M["ochre"]),
        (3124.2, 7887.1, 14.2,  8.0,  -88.1, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (3090.6, 7904.6, 15.6,  9.3,  +23.4, 8.0, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wlf:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (2925.0 <= bcx <= 3233.0 and 7695.0 <= bcz <= 7990.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 19.0 or math.hypot(bcx - 3021.5, bcz - 7873.9) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_wlf):
            continue
        if b["len"] * b["wid"] < 48.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WLF] Built 1:1 Ev. Wehrkirche Wolfershausen (4-Dormer Slate Walmdach + 3/8 Apse) + L 3221 + 10 Fachwerk + {built} homes", flush=True)
    return export_w93_glb(ab, mats, "Felsberg_Wolfershausen_Wehrkirche", "felsberg_wolfershausen_wehrkirche")


# ==============================================================================
# SECTOR 2: brilon_bontkirchen_st_vitus.glb (radius: 2000)
# ==============================================================================
def build_bontkirchen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["brilon_bontkirchen_st_vitus"], tg2)
    mats, M = build_w93_mats("BNT")
    ab = ArchBuilder()

    # 1:1 KATH. PFARRKIRCHE ST. VITUS BONTKIRCHEN (1896) @ exact HVBG (-51857.3, -11333.4, L=29.8, W=15.0, yaw_b=-2.0deg)
    # Matches ref_bontkirchen_c0.jpg & ref_bontkirchen_c2.jpg 1:1:
    #   - Elevated rubble-stone retaining terrace wall w/ dark timber safety fence & stone stairs
    #   - Bright white plastered Neo-Gothic nave (+0.8m) + stepped-down narrower east choir (+11.4m)
    #     both under steep dark charcoal Sauerland slate gable roofs
    #   - Tall slender white square west tower (-10.0m, 5.8x5.8m) w/ sandstone stringcourse, small
    #     slate-roofed side entrance porch, tall narrow louvered arched belfry openings & steep
    #     4-sided dark-slate pyramid spire w/ 4 WHITE circular clocks + globe & ornate iron cross!
    BCX, BCZ = -51857.3, -11333.4
    BY = max(tg2.height_at(BCX + dx, BCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-7.0, 0.0, 7.0)) - 0.10
    byw = math.radians(-2.0)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # High rubble-stone terrace podium & retaining wall (ref_bontkirchen_c0.jpg!)
    bbox(+0.5, 0.0, -6.5, 1.35, 33.5, 17.5, M["wehr_stone"], 3.4)
    bbox(+0.5, 0.0, 1.30, 1.55, 33.8, 17.8, M["sill"], 3.0)
    # Dark timber perimeter safety railing along north, east & south terrace edges
    for rx in range(-14, 17, 3):
        for sv_s in (-1.0, 1.0):
            bbox(float(rx), sv_s * 8.65, 1.50, 2.55, 0.14, 0.14, M["oak_dk"], 1.0)
    for sv_s in (-1.0, 1.0):
        bbox(+0.5, sv_s * 8.65, 2.38, 2.50, 33.2, 0.10, M["oak_dk"], 1.0)
        bbox(+0.5, sv_s * 8.65, 1.92, 2.02, 33.2, 0.09, M["oak_dk"], 1.0)
    for ry in (-7.5, -4.5, -1.5, +1.5, +4.5, +7.5):
        bbox(+17.1, ry, 1.50, 2.55, 0.14, 0.14, M["oak_dk"], 1.0)
    bbox(+17.1, 0.0, 2.38, 2.50, 0.10, 17.2, M["oak_dk"], 1.0)
    bbox(+17.1, 0.0, 1.92, 2.02, 0.09, 17.2, M["oak_dk"], 1.0)
    # Stepped entry stairway descending on east/NE terrace flank
    for k in range(6):
        bbox(+17.5 + k * 0.45, +3.8, -1.5, 1.35 - k * 0.25, 0.52, 3.2, M["pave"], 2.0)

    # Bright white plastered Neo-Gothic Nave (+0.8m, 17.4 x 11.4m, z=-4..10.4m) + Dark Slate Gable Roof
    bbox(+0.8, 0.0, -4.5, 10.4, 17.4, 11.4, M["white"], 3.2)
    bbox(+0.8, 0.0, 1.35, 1.85, 17.8, 11.8, M["sill"], 2.4)
    add_gable_roof(ab, bpt(+0.8, 0.0, 0.0), bu, bv, 18.4, 12.6, 10.4, 17.2, M["slate"], M["white"], uv_s=2.8)
    # 3 tall narrow recessed arched Neo-Gothic stained-glass windows on BOTH N & S flanks!
    for sv_s in (-1.0, 1.0):
        for wu in (-4.4, +0.8, +6.0):
            bbox(wu, sv_s * 5.75, 3.1, 8.6, 1.65, 0.22, M["sill"], 1.5)
            bbox(wu, sv_s * 5.80, 3.3, 8.35, 1.25, 0.16, M["glass"], 1.4)
            bbox(wu, sv_s * 5.85, 3.3, 8.35, 0.08, 0.06, M["oak_dk"], 1.0)
            bbox(wu, sv_s * 5.85, 5.75, 5.85, 1.25, 0.06, M["oak_dk"], 1.0)

    # Stepped-down narrower East Choir (+11.8m, 6.2 x 8.4m, z=-4..8.8m, ref_bontkirchen_c0.jpg!)
    bbox(+11.8, 0.0, -4.5, 8.8, 6.2, 8.4, M["white"], 3.0)
    add_gable_roof(ab, bpt(+11.8, 0.0, 0.0), bu, bv, 6.9, 9.2, 8.8, 14.4, M["slate"], M["white"], uv_s=2.6)
    for sv_s in (-1.0, 1.0):
        bbox(+12.0, sv_s * 4.25, 3.2, 7.6, 1.45, 0.20, M["sill"], 1.4)
        bbox(+12.0, sv_s * 4.30, 3.4, 7.35, 1.08, 0.14, M["glass"], 1.4)
    # East gable tall arched window + vertical blind niche in gable peak (ref_bontkirchen_c0.jpg!)
    bbox(+14.95, 0.0, 3.4, 7.6, 0.22, 1.65, M["sill"], 1.4)
    bbox(+15.00, 0.0, 3.6, 7.35, 0.16, 1.22, M["glass"], 1.4)
    bbox(+14.96, 0.0, 9.8, 12.6, 0.16, 0.72, M["sill"], 1.2)
    # Small low side sacristy wing on south-east choir corner
    bbox(+12.2, -5.6, -4.5, 5.4, 5.0, 3.4, M["white"], 2.8)
    add_hip_roof(ab, bpt(+12.2, -5.6, 0.0), bu, bv, 5.6, 4.0, 5.4, 7.6, M["slate"], ridge_ratio=0.50, uv_s=2.4)

    # TALL SLENDER WHITE SQUARE WEST TOWER (-10.2m, 5.8 x 5.8m, z=-4..20.2m, ref_bontkirchen_c2.jpg!)
    bt = bpt(-10.2, 0.0, 0.0)
    bbox(-10.2, 0.0, -4.5, 20.2, 5.8, 5.8, M["white"], 3.0)
    # Prominent horizontal sandstone stringcourse mid-shaft (z=11.0m) + eave cornice
    bbox(-10.2, 0.0, 10.85, 11.22, 6.22, 6.22, M["sand"], 2.0)
    bbox(-10.2, 0.0, 19.95, 20.30, 6.20, 6.20, M["sill"], 2.0)
    # Small slate-roofed side entrance porch at SW/S tower flank + low NW annex (ref_bontkirchen_c2.jpg!)
    bbox(-9.8, -4.3, -4.5, 5.2, 3.8, 3.2, M["white"], 2.6)
    add_hip_roof(ab, bpt(-9.8, -4.3, 0.0), bu, bv, 4.4, 3.8, 5.2, 7.4, M["slate"], ridge_ratio=0.40, uv_s=2.2)
    bbox(-11.75, -4.3, 1.50, 4.2, 0.22, 1.50, M["oak_dk"], 1.4)
    # West arched door + upper arched window + vertical slits + tall recessed louvered belfry openings on all 4 faces!
    bbox(-13.16, 0.0, 1.50, 4.3, 0.24, 1.75, M["sill"], 1.4)
    bbox(-13.22, 0.0, 1.55, 4.1, 0.16, 1.35, M["oak_dk"], 1.4)
    bbox(-13.16, 0.0, 6.6, 9.8, 0.22, 1.35, M["sill"], 1.4)
    bbox(-13.22, 0.0, 6.8, 9.6, 0.16, 0.95, M["glass"], 1.2)
    for (du, dv, dl, dw) in [(-2.96, 0.0, 0.22, 1.18), (+2.96, 0.0, 0.22, 1.18), (0.0, -2.96, 1.18, 0.22), (0.0, +2.96, 1.18, 0.22)]:
        bbox(-10.2 + du, dv, 16.0, 19.3, dl, dw, M["dark"], 1.2)
        bbox(-10.2 + du, dv, 12.3, 14.0, max(dl, 0.16), min(dw, 0.36) if dl < dw else dw, M["dark"], 1.0)

    # TALL STEEP 4-SIDED DARK-SLATE PYRAMID SPIRE (z=20.1..33.4m) + 4 WHITE CLOCK FACES + IRON CROSS!
    add_hip_roof(ab, bt, bu, bv, 6.9, 6.9, 20.1, 33.4, M["slate"], ridge_ratio=0.04, uv_s=2.4)
    # 4 crisp WHITE circular clock faces sitting proud on the 4 lower spire slopes under peaked slate hoods!
    for (fd, off_u, off_v) in [(bu, +3.02, 0.0), (-bu, -3.02, 0.0), (bv, 0.0, +3.02), (-bv, 0.0, -3.02)]:
        cc = bt + bu * off_u + bv * off_v + Z_UP * 21.85
        ang_c = byw + (0.0 if abs(off_v) > 0.1 else math.pi * 0.5)
        add_uv_box(ab, cc - fd * 0.52, Vector((1.72, 1.05, 1.72)), ang_c, M["slate"], 1.6)
        add_w93_sign(ab, cc + fd * 0.05, fd, 1.56, 1.56, "clock_white", M["atlas"], M["slate"], 0.16)
        add_uv_box(ab, cc + Z_UP * 0.96 - fd * 0.45, Vector((1.88, 1.18, 0.34)), ang_c, M["slate"], 1.4)
    # Spire ball + ornate wrought-iron cross!
    ab.add_cyl(bt + Z_UP * 33.2, bt + Z_UP * 36.4, 0.08, 0.04, 6, M["dark"])
    add_uv_cyl(ab, bt + Z_UP * 34.3, bt + Z_UP * 34.85, 0.32, 0.32, 8, M["dark"], 1.0)
    add_uv_box(ab, bt + Z_UP * 35.6, Vector((1.35, 0.10, 0.10)), byw, M["dark"], 1.0)
    add_uv_box(ab, bt + Z_UP * 35.6, Vector((0.10, 1.35, 0.10)), byw, M["dark"], 1.0)

    # Crisp plaques + verified road verge L 800 sign!
    add_w93_sign(ab, bpt(+0.8, +5.90, 2.35), +bv, 4.2, 1.02, "bont_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w93_sign(ab, bpt(+0.8, -5.90, 2.35), -bv, 4.2, 1.02, "bont_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, -51905.3, -11315.4, "sign_bontkirchen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-27.5)), math.sin(math.radians(-27.5)), 0.0)))

    # 10 Authentic Sauerland / Upland Slate-Roofed & Fachwerk Village Houses
    hero_fw_bnt = [
        (-51868.7, -11354.2, 12.1,  7.0,   -6.3, 7.6, 3.6, M["oak_dk"],  M["white"]),
        (-51859.5, -11291.7, 16.3, 10.2,  +73.1, 7.8, 3.6, M["oak_dk"],  M["cream"]),
        (-51885.1, -11365.9, 16.4, 10.7, +167.7, 6.8, 3.4, M["oak_red"], M["white"]),
        (-51817.7, -11312.7, 25.0, 11.4,  -16.7, 8.0, 3.8, M["oak_dk"],  M["white"]),
        (-51863.2, -11380.6, 16.3, 12.5, -150.5, 6.8, 3.4, M["oak_dk"],  M["cream"]),
        (-51891.0, -11296.9, 15.0, 12.0,  -15.2, 7.8, 3.6, M["oak_red"], M["white"]),
        (-51841.3, -11285.8, 21.0, 11.8,  +73.0, 6.8, 3.4, M["oak_dk"],  M["ochre"]),
        (-51807.5, -11344.5, 13.5,  9.9, -110.1, 6.8, 3.4, M["oak_dk"],  M["white"]),
        (-51807.6, -11362.5, 13.0,  8.1, -105.6, 6.8, 3.4, M["oak_red"], M["cream"]),
        (-51872.6, -11274.9, 16.3, 11.3,  +74.7, 6.8, 3.4, M["oak_dk"],  M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bnt:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=False)

    pal_w = [M["white"], M["cream"], M["concrete"], M["ochre"]]
    pal_r = [M["slate"], M["slate"], M["roof_red"]]  # Sauerland predominantly slate roofs!
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-52005.0 <= bcx <= -51700.0 and -11480.0 <= bcz <= -11185.0):
            continue
        if math.hypot(bcx - BCX, bcz - BCZ) < 23.0 or math.hypot(bcx + 51905.3, bcz + 11315.4) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_bnt):
            continue
        if b["len"] * b["wid"] < 42.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BNT] Built 1:1 1896 St. Vitus Bontkirchen (White Neo-Gothic + Terrace + 4-Clock Slate Spire) + L 800 + 10 Fachwerk + {built} homes", flush=True)
    return export_w93_glb(ab, mats, "Brilon_Bontkirchen_St_Vitus", "brilon_bontkirchen_st_vitus")


# ==============================================================================
# SECTOR 3: trendelburg_langenthal_kirche.glb (radius: 2000)
# ==============================================================================
def build_langenthal(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["trendelburg_langenthal_kirche"], tg3)
    mats, M = build_w93_mats("LNG")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE LANGENTHAL (1556 / 1678 / 1812) @ exact HVBG (-2840.6, -39732.1, L=21.8, W=7.7, yaw_b=+7.0deg)
    # Matches ref_langenthal_c2.jpg & ref_langenthal_c3.jpg 1:1:
    #   - Rough-coursed pale limestone rubble-stone hall nave (21.6 x 8.0m)
    #   - Terracotta-red clay pantile roof w/ East clipped half-hip (Krueppelwalm) & south snow-guard bar
    #   - Bold dark-timbered white-plaster FACHWERK EAST GABLE triangle (+10.8m) w/ attic loft shutter!
    #   - HUGE SIGNATURE 1812 TWO-TIER PALE WOOD-BOARDED WEST DACHREITER TOWER (-6.0m) deeply embedded
    #     into roof ridge, w/ vertical boarding ribs, slate drip cornices, paired horizontal louvers &
    #     flared dark-slate 4-sided pyramid spire + ball & 1888 weathervane!
    #   - 4 deep-set round-arched sunburst white windows on south wall + 3-panel dark oak door w/
    #     sandstone lintel + 3 upright weathered sandstone grave stelae standing in lawn!
    LCX, LCZ = -2840.6, -39732.1
    LY = max(tg3.height_at(LCX + dx, LCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-5.0, 0.0, 5.0)) - 0.12
    lyw = math.radians(+7.0)
    lu_v, lv_v = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(lu, lv, lz):
        return fr.pt(LCX, LCZ, LY) + lu_v * lu + lv_v * lv + Z_UP * lz

    def lbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, lpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    # Low stone walkway strip on south side (ref_langenthal_c3.jpg)
    lbox(-5.2, -5.6, -2.5, 0.14, 2.2, 3.6, M["pave"], 1.8)

    # Rough-coursed limestone rubble-stone nave (21.6 x 8.0m, z=-5.0..5.6m)
    lbox(0.0, 0.0, -5.0, 5.6, 21.6, 8.0, M["wehr_stone"], 2.6)
    # Terracotta-red clay pantile gable roof + true East dark-timbered Fachwerk gable & clipped Krueppelwalm cap!
    add_gable_roof(ab, lpt(0.0, 0.0, 0.0), lu_v, lv_v, 22.0, 9.0, 5.6, 11.4, M["roof_red"], M["white"], uv_s=2.4)
    # Clipped half-hip cap (Krueppelwalm) cleanly capping top peak of east gable (z=9.3..11.45m, ref_langenthal_c2.jpg!)
    add_hip_roof(ab, lpt(+9.6, 0.0, 0.0), lu_v, lv_v, 3.6, 3.8, 9.25, 11.45, M["roof_red"], ridge_ratio=0.10, uv_s=2.4)
    # Bold 3D dark-timber Fachwerk beams strictly flush on the vertical East gable triangle (+10.95m, z=5.6..9.3m)!
    lbox(+11.02, 0.0, 5.56, 5.82, 0.16, 8.10, M["oak_dk"], 1.2)
    lbox(+11.02, 0.0, 7.35, 7.58, 0.16, 5.45, M["oak_dk"], 1.2)
    lbox(+11.02, 0.0, 9.10, 9.32, 0.16, 2.85, M["oak_dk"], 1.2)
    for gv, gtop in [(-2.60, 7.50), (-0.90, 9.25), (+0.90, 9.25), (+2.60, 7.50)]:
        lbox(+11.02, gv, 5.60, gtop, 0.16, 0.22, M["oak_dk"], 1.2)
    lbox(+11.04, 0.0, 5.75, 7.40, 0.18, 1.55, M["wood_dk"], 1.4)  # Central dark wood loft shutter!
    # South eave gutter & pale timber/metal snow-guard rail (ref_langenthal_c2/c3.jpg!)
    lbox(0.0, -4.45, 5.45, 5.65, 22.0, 0.16, M["dark"], 1.4)
    lbox(+1.5, -4.15, 5.95, 6.18, 18.4, 0.16, M["board_lt"], 1.4)

    # 4 Deep-set round-arched white-framed sunburst windows on SOUTH wall (-v) + 1 East window + 3 North windows!
    for wu in (-6.6, -2.2, +2.4, +7.2):
        lbox(wu, -4.04, 1.85, 4.45, 1.65, 0.26, M["sill"], 1.4)
        lbox(wu, -4.09, 2.00, 4.30, 1.28, 0.16, M["glass_lt"], 1.4)
        # Proud white perimeter sash & 3D cross-mullions at -4.20 so clearly visible in front of glass!
        for gm in (-0.62, 0.0, +0.62):
            lbox(wu + gm, -4.20, 2.00, 4.30, 0.09, 0.07, M["frame_w"], 1.0)
        for gh in (2.04, 2.82, 3.60, 4.26):
            lbox(wu, -4.20, gh - 0.045, gh + 0.045, 1.32, 0.07, M["frame_w"], 1.0)
    # Small deep-set stone window near west south wall + dark 3-panel oak door w/ sandstone lintel!
    lbox(-9.2, -4.06, 2.35, 3.55, 0.72, 0.22, M["sill"], 1.2)
    lbox(-9.2, -4.10, 2.48, 3.42, 0.45, 0.16, M["glass"], 1.0)
    lbox(-5.2, -4.06, 0.10, 2.75, 1.75, 0.26, M["sand"], 1.4)
    lbox(-5.2, -4.12, 0.12, 2.42, 1.20, 0.18, M["wood_dk"], 1.4)
    # East wall round-arched window + 3 North wall windows
    lbox(+10.84, 0.0, 2.0, 4.4, 0.24, 1.55, M["sill"], 1.4)
    lbox(+10.89, 0.0, 2.15, 4.25, 0.18, 1.20, M["glass_lt"], 1.4)
    for wu in (-4.5, +0.5, +5.5):
        lbox(wu, +4.04, 1.95, 4.35, 1.55, 0.24, M["sill"], 1.4)
        lbox(wu, +4.09, 2.10, 4.20, 1.20, 0.16, M["glass_lt"], 1.4)

    # 3 Upright weathered sandstone grave stelae standing right beside south wall (ref_langenthal_c2.jpg!)
    lbox(-0.6, -4.32, 0.0, 2.55, 1.05, 0.24, M["sill"], 1.2)
    lbox(-1.5, -5.85, 0.0, 1.45, 0.68, 0.18, M["sill"], 1.2)
    lbox(-3.6, -6.40, 0.0, 1.55, 0.72, 0.18, M["concrete"], 1.2)

    # HUGE SIGNATURE 1812 TWO-TIER PALE WOOD-BOARDED WEST DACHREITER TOWER (-6.2m, embedded down to z=5.5m!)
    lt = lpt(-6.2, 0.0, 0.0)
    # Lower wood-boarded square tier (5.2 x 5.2m, z=5.5..15.0m) + vertical dark batten ribs & mid-band
    lbox(-6.2, 0.0, 5.5, 15.0, 5.2, 5.2, M["board_lt"], 2.2)
    lbox(-6.2, 0.0, 10.6, 10.95, 5.38, 5.38, M["oak_dk"], 1.4)
    for k in (-2.0, -1.0, 0.0, +1.0, +2.0):
        lbox(-6.2 + k, -2.63, 7.5, 15.0, 0.08, 0.06, M["sill"], 1.0)
        lbox(-6.2 + k, +2.63, 7.5, 15.0, 0.08, 0.06, M["sill"], 1.0)
        lbox(-8.83, k, 7.5, 15.0, 0.06, 0.08, M["sill"], 1.0)
        lbox(-3.57, k, 7.5, 15.0, 0.06, 0.08, M["sill"], 1.0)
    # Paired dark louvered bell slots on lower tier
    for (du, dv, dl, dw) in [(0.0, -2.65, 0.90, 0.12), (0.0, +2.65, 0.90, 0.12), (-2.65, 0.0, 0.12, 0.90), (+2.65, 0.0, 0.12, 0.90)]:
        lbox(-6.2 + du, dv, 12.6, 13.8, dl, dw, M["dark"], 1.0)
    # Overhanging 4-sided dark-slate stepped drip cornice wrapping all 4 sides between Tier 1 and Tier 2!
    add_hip_roof(ab, lt, lu_v, lv_v, 6.2, 6.2, 14.9, 16.5, M["slate"], ridge_ratio=0.05, uv_s=2.0)
    # Upper stepped-in pale wood-boarded belfry tier (4.3 x 4.3m, z=15.5..18.5m) w/ twin louvered slots!
    lbox(-6.2, 0.0, 15.5, 18.5, 4.3, 4.3, M["board_lt"], 2.0)
    for (du, dv, dl, dw) in [(0.0, -2.20, 1.35, 0.14), (0.0, +2.20, 1.35, 0.14), (-2.20, 0.0, 0.14, 1.35), (+2.20, 0.0, 0.14, 1.35)]:
        lbox(-6.2 + du, dv, 16.7, 17.7, dl, dw, M["dark"], 1.0)
    # Flared 4-sided dark-slate pyramid spire (flared skirt 18.4..20.5m + steep pyramid 19.6..24.4m) + weathervane!
    add_hip_roof(ab, lt, lu_v, lv_v, 5.2, 5.2, 18.4, 21.0, M["slate"], ridge_ratio=0.05, uv_s=2.0)
    add_hip_roof(ab, lt, lu_v, lv_v, 3.6, 3.6, 19.7, 24.4, M["slate"], ridge_ratio=0.04, uv_s=2.0)
    ab.add_cyl(lt + Z_UP * 24.2, lt + Z_UP * 26.8, 0.07, 0.03, 6, M["dark"])
    add_uv_cyl(ab, lt + Z_UP * 25.0, lt + Z_UP * 25.55, 0.28, 0.28, 8, M["dark"], 1.0)
    add_uv_box(ab, lt + Z_UP * 26.25, Vector((1.05, 0.06, 0.34)), lyw, M["gold"], 1.0)

    # Crisp plaques + verified road verge sign!
    add_w93_sign(ab, lpt(+2.4, -4.18, 0.95), -lv_v, 4.2, 1.02, "lang_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w93_sign(ab, lpt(+10.92, 0.0, 1.10), +lu_v, 4.2, 1.02, "lang_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, -2787.7, -39715.0, "sign_langenthal", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+156.3)), math.sin(math.radians(+156.3)), 0.0)))

    # 10 Authentic 3D Weser-Diemel Hessian Fachwerk Farmhouses around Langenthal
    hero_fw_lng = [
        (-2862.7, -39720.9, 19.5,  7.0,  -73.1, 8.2, 3.6, M["oak_dk"],  M["white"]),
        (-2820.0, -39755.1, 21.0, 11.4,  +97.2, 8.6, 3.8, M["oak_red"], M["cream"]),
        (-2863.6, -39704.9, 20.5, 12.2, +112.4, 7.8, 3.6, M["oak_dk"],  M["ochre"]),
        (-2860.3, -39765.8, 21.5, 11.2,  -85.0, 8.2, 3.8, M["oak_red"], M["white"]),
        (-2867.6, -39693.4, 11.5,  9.1,  -67.7, 8.8, 4.0, M["oak_dk"],  M["cream"]),
        (-2785.8, -39747.7, 16.9, 12.0, +100.8, 9.0, 4.2, M["oak_red"], M["white"]),
        (-2881.6, -39688.7, 19.4,  9.3, +121.7, 7.4, 3.4, M["oak_dk"],  M["cream"]),
        (-2896.2, -39703.2, 20.0,  9.6,  -62.1, 7.8, 3.6, M["oak_red"], M["ochre"]),
        (-2889.4, -39675.3, 21.5, 11.2, +126.3, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (-2840.2, -39807.4, 21.0, 10.1, -176.9, 6.8, 3.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_lng:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-2990.0 <= bcx <= -2695.0 and -39870.0 <= bcz <= -39580.0):
            continue
        if math.hypot(bcx - LCX, bcz - LCZ) < 19.5 or math.hypot(bcx + 2787.7, bcz + 39715.0) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_lng):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[LNG] Built 1:1 1556 Ev. Kirche Langenthal (2-Tier Timber Dachreiter + Fachwerk East Gable) + 10 Fachwerk + {built} homes", flush=True)
    return export_w93_glb(ab, mats, "Trendelburg_Langenthal_Kirche", "trendelburg_langenthal_kirche")


# ==============================================================================
# SECTOR 4: melsungen_guensterode_kirche.glb (radius: 2000)
# ==============================================================================
def build_guensterode(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["melsungen_guensterode_kirche"], tg4)
    mats, M = build_w93_mats("GNS")
    ab = ArchBuilder()

    # 1:1 ST. ANDREAS-KIRCHE GUENSTERODE (1350 WEHRTURM) @ exact HVBG (18197.8, 9199.8, L=19.8, W=9.7, tot=18.3m, yaw_b=+13.3deg)
    # Matches ref_guensterode_web_0.jpg & sat_zoom4.jpg Bottom-Right:
    #   - Elevated rubble-stone churchyard terrace wall (Kirchhofmauer) on village hillside
    #   - 1350 massive fortified square Buntsandstein/rubble-stone west Wehrturm (-6.4m, 6.8x6.8m)
    #     w/ sandstone corner quoins, defensive arrow-slits, overhanging timber-framed/slate belfry loft
    #     w/ 4 black-gold clock faces & steep dark charcoal-slate 4-sided pyramid spire + weathervane!
    #   - Coursed rubble-stone base + warm cream-plastered nave (+2.8m, 13.4x9.6m) under steep dark
    #     charcoal-slate half-hipped (Krueppelwalm) roof, arched sandstone-framed windows & oak portal!
    GCX, GCZ = 18197.8, 9199.8
    GY = max(tg4.height_at(GCX + dx, GCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    gyw = math.radians(+13.3)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))

    def gpt(lu, lv, lz):
        return fr.pt(GCX, GCZ, GY) + gu * lu + gv * lv + Z_UP * lz

    def gbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, gpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), gyw, mid, uv_sc)

    # Hilltop rubble-stone Kirchhofmauer retaining terrace
    gbox(0.0, 0.0, -5.5, 0.85, 25.5, 14.8, M["wehr_stone"], 3.4)
    gbox(0.0, 0.0, 0.80, 1.05, 25.9, 15.2, M["sill"], 2.8)

    # Hall Nave (+2.6m, 13.4 x 9.6m): coursed rubble-stone lower masonry + warm plastered upper walls
    gbox(+2.6, 0.0, -5.0, 2.9, 13.4, 9.6, M["wehr_stone"], 2.8)
    gbox(+2.6, 0.0, 2.85, 8.6, 13.3, 9.5, M["cream"], 3.0)
    # Dressed sandstone corner quoins on east corners of nave
    for cv in (-4.65, +4.65):
        gbox(+9.15, cv, 1.0, 8.6, 0.65, 0.65, M["sand"], 2.0)
    # Steep dark charcoal-slate roof flush against tower east wall + east Krueppelwalm!
    add_gable_roof(ab, gpt(+2.8, 0.0, 0.0), gu, gv, 13.4, 10.6, 8.6, 14.8, M["slate"], M["cream"], uv_s=2.6)
    add_hip_roof(ab, gpt(+7.8, 0.0, 0.0), gu, gv, 4.4, 5.6, 11.5, 14.85, M["slate"], ridge_ratio=0.10, uv_s=2.6)
    # 3 tall arched sandstone-framed multi-pane windows along BOTH N (+v) & S (-v) nave flanks + east window!
    for sv_s in (-1.0, 1.0):
        for wu in (-1.2, +2.6, +6.4):
            gbox(wu, sv_s * 4.82, 2.85, 7.15, 1.75, 0.24, M["sand"], 1.5)
            gbox(wu, sv_s * 4.88, 3.05, 6.95, 1.32, 0.16, M["glass_lt"], 1.4)
            gbox(wu, sv_s * 4.98, 3.05, 6.95, 0.08, 0.06, M["frame_w"], 1.0)
            for gh in (4.35, 5.65):
                gbox(wu, sv_s * 4.98, gh - 0.04, gh + 0.04, 1.32, 0.06, M["frame_w"], 1.0)
    # East wall central arched window
    gbox(+9.32, 0.0, 3.1, 7.0, 0.24, 1.65, M["sand"], 1.5)
    gbox(+9.38, 0.0, 3.3, 6.8, 0.16, 1.25, M["glass_lt"], 1.4)
    # Arched north churchyard entrance portal w/ proud dark oak paneled door & sandstone lintel cap
    gbox(-1.6, +4.86, 1.05, 4.05, 2.15, 0.30, M["sand"], 1.5)
    gbox(-1.6, +4.95, 3.85, 4.18, 2.38, 0.40, M["sand"], 1.4)
    gbox(-1.6, +4.98, 1.10, 3.72, 1.45, 0.20, M["oak_dk"], 1.4)

    # 1350 MASSIVE FORTIFIED BUNTSANDSTEIN / RUBBLE-STONE WEST WEHRTURM (-6.5m, 6.8 x 6.8m, z=-5..15.2m)
    gt = gpt(-6.5, 0.0, 0.0)
    gbox(-6.5, 0.0, -5.0, 15.2, 6.8, 6.8, M["bunt_sand"], 2.8)
    for cu in (-3.35, +3.35):
        for cv in (-3.35, +3.35):
            gbox(-6.5 + cu, cv, 1.0, 15.2, 0.72, 0.72, M["sand"], 2.0)
    # Defensive arrow slits on tower shaft
    for sz in (5.2, 9.6, 13.0):
        gbox(-6.5, +3.45, sz, sz + 1.0, 0.32, 0.18, M["dark"], 1.0)
        gbox(-6.5, -3.45, sz, sz + 1.0, 0.32, 0.18, M["dark"], 1.0)
        gbox(-9.95, 0.0, sz, sz + 1.0, 0.18, 0.32, M["dark"], 1.0)
    # Overhanging dark-timbered / slate-clad belfry story (z=15.1..18.4m) + 4 black-gold clocks!
    gbox(-6.5, 0.0, 15.1, 18.4, 7.25, 7.25, M["slate"], 2.4)
    gbox(-6.5, 0.0, 15.05, 15.35, 7.55, 7.55, M["oak_dk"], 1.4)
    gbox(-6.5, 0.0, 18.20, 18.45, 7.55, 7.55, M["oak_dk"], 1.4)
    for (fd, off_u, off_v) in [(gu, +3.72, 0.0), (-gu, -3.72, 0.0), (gv, 0.0, +3.72), (-gv, 0.0, -3.72)]:
        add_w93_sign(ab, gt + gu * off_u + gv * off_v + Z_UP * 16.8, fd, 1.65, 1.65, "clock_black", M["atlas"], M["dark"], 0.10)
    # Steep dark charcoal-slate 4-sided pyramid spire (z=18.3..25.8m) + golden ball finial & cross!
    add_hip_roof(ab, gt, gu, gv, 8.1, 8.1, 18.3, 25.8, M["slate"], ridge_ratio=0.14, uv_s=2.4)
    ab.add_cyl(gt + Z_UP * 25.6, gt + Z_UP * 28.4, 0.08, 0.04, 6, M["gold"])
    add_uv_cyl(ab, gt + Z_UP * 26.5, gt + Z_UP * 27.05, 0.30, 0.30, 8, M["gold"], 1.0)
    add_uv_box(ab, gt + Z_UP * 27.7, Vector((1.15, 0.08, 0.08)), gyw, M["gold"], 1.0)

    # Crisp plaques + verified L 3147 road verge sign!
    add_w93_sign(ab, gpt(+2.6, +4.96, 1.95), +gv, 4.2, 1.02, "guen_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w93_sign(ab, gpt(-10.02, 0.0, 2.25), -gu, 4.2, 1.02, "guen_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 18164.7, 9159.8, "sign_guensterode", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+65.1)), math.sin(math.radians(+65.1)), 0.0)))

    # 10 Authentic 3D Melsunger Bergland Fachwerk Houses
    hero_fw_gns = [
        (18224.5, 9219.6, 11.2,  9.0,  -70.1, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (18207.9, 9237.2, 24.0, 12.2, +103.6, 9.0, 4.2, M["oak_red"], M["cream"]),
        (18193.5, 9161.2, 20.5, 11.4,   -5.6, 8.8, 4.0, M["oak_dk"],  M["ochre"]),
        (18159.6, 9178.6, 18.8, 10.5, +115.3, 9.2, 4.2, M["oak_red"], M["white"]),
        (18226.1, 9161.1, 14.0,  9.1,  +13.3, 8.6, 3.8, M["oak_dk"],  M["cream"]),
        (18142.4, 9158.4, 22.0, 10.5,  +26.5, 8.8, 4.0, M["oak_red"], M["white"]),
        (18155.6, 9133.5, 17.5, 12.0,  -46.6, 8.8, 4.0, M["oak_dk"],  M["cream"]),
        (18194.1, 9116.3, 14.0,  9.6,  -62.6, 8.0, 3.6, M["oak_red"], M["ochre"]),
        (18132.1, 9143.9, 24.0, 12.4,  -70.0, 9.2, 4.2, M["oak_dk"],  M["white"]),
        (18218.3, 9112.1, 16.4, 10.4,  -81.2, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_gns:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (18050.0 <= bcx <= 18345.0 and 9050.0 <= bcz <= 9345.0):
            continue
        if math.hypot(bcx - GCX, bcz - GCZ) < 19.0 or math.hypot(bcx - 18164.7, bcz - 9159.8) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_gns):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[GNS] Built 1:1 1350 St. Andreas-Kirche Guensterode (Fortified Wehrturm + Slate Roof) + L 3147 + 10 Fachwerk + {built} homes", flush=True)
    return export_w93_glb(ab, mats, "Melsungen_Guensterode_Kirche", "melsungen_guensterode_kirche")


def main():
    with open(os.path.join(SCRIPT_DIR, "wave93_scene_data.json"), "r", encoding="utf-8") as f:
        scene = json.load(f)

    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wolfershausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bontkirchen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_langenthal.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_guensterode.json"))

    results = {}
    for key, fn, sdata, tg in [
        ("felsberg_wolfershausen_wehrkirche", build_wolfershausen, scene["wolfershausen"], tg1),
        ("brilon_bontkirchen_st_vitus",       build_bontkirchen,   scene["bontkirchen"],   tg2),
        ("trendelburg_langenthal_kirche",     build_langenthal,    scene["langenthal"],    tg3),
        ("melsungen_guensterode_kirche",      build_guensterode,   scene["guensterode"],   tg4),
    ]:
        tris, kb = fn(sdata, tg)
        results[key] = {"tris": tris, "kb": round(kb, 1), "mb": round(kb / 1024.0, 2)}

    print("\n=== WAVE 93 BUILD SUMMARY ===")
    for k, v in results.items():
        print(f"  {k:42s}: {v['tris']:6d} tris | {v['mb']:.2f} MB")
    print("[DONE] Wave 93 built successfully.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 85 --
4 Uncovered Schwalm-Eder Heritage Mega-Tiles (2.8-4.8 km clear of all 400 landmarks!):
  1. fritzlar_werkel_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Werkel matching ref_werkel_kirche.jpg:
        massive full-height quarry-stone fortified west tower w/ horizontal sandstone Kaffgesims
        string-course, paired Romanesque biforium double-arched sound windows & low Zeltdach hip roof,
        buttressed Gothic quarry-stone nave & fortified stone Kirchhofmauer w/ iconic stepped Gothic
        pointed-arch Mauerportal gate! Plus L 3590 sign + 10 Fachwerk + HVBG village!)
  2. fritzlar_lohne_wehrkirche.glb (radius: 2000)
       (1:1 1665/1794 Wehrkirche Lohne matching ref_lohne_c1.jpg:
        medieval Romanesque-Gothic quarry-stone west tower w/ arrow slits, 1665 overhanging dark-slate
        belfry w/ arched & rectangular louvers & square blue-slate/gold clock dials, iconic squat
        bulbous Baroque dark-slate onion dome (Zwiebelhaube) + 1793/94 stone nave w/ dark slate hip roof!)
  3. homberg_wernswig_jussow_kirche.glb (radius: 2000)
       (1:1 1753 Ev. Kirche Wernswig by Johann Friedrich Jussow matching ref_wernswig_c0.jpg:
        weathered quarry-stone Baroque hall church w/ 3-sided polygonal east apse, sandstone quoins &
        tall white-grid arched windows, terracotta hipped roof w/ dark-slate hip flashing, iconic
        2-stage west Dachreiter w/ grey slatted bell chamber, dark-slate clock lantern w/ gold dials
        & curved Welsche Haube bell cap + B 254 Kanonenbahn sign + 10 Fachwerk + HVBG village!)
  4. ottrau_weissenborn_fachwerkkirche.glb (radius: 1900)
       (1:1 1577/1697/1913 Ev. Kirche Weissenborn matching Landesamt fuer Denkmalpflege Hessen:
        1577 stone Chorturm w/ 1913 Fachwerk upper story & slate Baroque cupola, 1697/1913 stone-base
        nave topped by overhanging 3D Historismus Fachwerkobergeschoss w/ signature K-Streben braces
        & diamond Rautengeflecht under-window panels + Knuellgebirge 533m Kalkberg sign + 10 Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave85_v300"
W81_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave81_v300"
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

for d in (W81_DIR, W46_DIR, W36_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36
import build_kassel_wave46 as kw46
import build_kassel_wave81 as kw81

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
add_diag_beam = kw81.add_diag_beam
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "fritzlar_werkel_kirche":             ( -6290.00,  10800.00),
    "fritzlar_lohne_wehrkirche":          ( -9340.00,   8120.00),
    "homberg_wernswig_jussow_kirche":     ( -2580.00,  28620.00),
    "ottrau_weissenborn_fachwerkkirche":  (  2780.00,  47840.00),
}

# Signage Atlas UV Table (w85_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W85_UV = {
    "werkel_kir":        (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "lohne_kir":         (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":       (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "wernswig_kir":      (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "weissenborn_kir":   (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_slate":       (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "werkel_sign":       (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "lohne_sign":        (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "b254_wernswig":     (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "knuell_weissenborn":(1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w85_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W85_UV[key]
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
    add_w85_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def build_w85_mats(tag="W85"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w85_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
    add("slate_lt",    make_solid_mat(f"{tag}_SlateLt",    (0.56, 0.58, 0.60), roughness=0.74, spec=0.22))
    add("ashlar_gr",   make_solid_mat(f"{tag}_AshlarGr",   (0.66, 0.66, 0.63), roughness=0.78, spec=0.20))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.54, 0.12, 0.10), roughness=0.72, spec=0.18))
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


def export_w85_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W85] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: fritzlar_werkel_kirche.glb (radius: 2000)
# ==============================================================================
def build_werkel(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["fritzlar_werkel_kirche"], tg1)
    mats, M = build_w85_mats("WRK")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE WERKEL (FRITZLAR) @ exact HVBG (-6273.3, 10793.6, L=25.9, W=9.6, tot=26.9m, yaw_b=+1.6deg!)
    # Matches ref_werkel_kirche.jpg 1:1:
    #   - Massive full-height medieval Bruchstein fortified west tower (8.6 x 8.6m, 21.5m!) w/ crisp horizontal
    #     sandstone string-course cornice (Kaffgesims @ z=12.4m), loopholes, paired Romanesque biforium
    #     double-arched sound windows near top & LOW PYRAMIDAL HIP ROOF (Zeltdach 21.5..25.6m)!
    #   - Buttressed Gothic quarry-stone nave w/ pointed lancet windows & dark-slate pitched roof!
    #   - Fortified stone Kirchhofmauer w/ ICONIC STEPPED GOTHIC POINTED-ARCH MAUERPORTAL GATE on SW corner!
    KCX, KCZ = -6273.3, 10793.6
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    kyw = math.radians(+1.6)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Terraced Kirchhof plateau + fortified medieval quarry-stone Kirchhofmauer w/ stepped Gothic Mauerportal gate!
    kbox(0.0, 0.0, -5.0, 0.80, 32.0, 19.5, M["pave"], 4.4)
    kbox(-7.5, -9.7, -5.0, 2.35, 17.2, 0.72, M["wehr_stone"], 2.6)   # South wall west segment
    kbox(+10.5, -9.7, -5.0, 2.35, 11.2, 0.72, M["wehr_stone"], 2.6)  # South wall east segment
    kbox(-15.9, 0.0, -5.0, 2.35, 0.72, 19.8, M["wehr_stone"], 2.6)   # West wall
    kbox(+15.9, 0.0, -5.0, 2.35, 0.72, 19.8, M["wehr_stone"], 2.6)   # East wall
    # ICONIC STEPPED GOTHIC MAUERPORTAL GATE @ lu=+3.0, lv=-9.7 (ref_werkel_kirche.jpg!)
    kbox(+1.15, -9.7, -4.5, 3.65, 0.95, 0.95, M["wehr_stone"], 2.4)  # Left gate pier
    kbox(+4.85, -9.7, -4.5, 3.65, 0.95, 0.95, M["wehr_stone"], 2.4)  # Right gate pier
    kbox(+3.00, -9.7, 3.45, 4.35, 4.4, 0.92, M["wehr_stone"], 2.4)   # Stepped stone arch lintel
    kbox(+3.00, -9.7, 4.30, 4.95, 2.6, 0.96, M["sand"], 2.0)         # Stepped gable crown cap
    # Wrought-iron lattice gate bars inside Mauerportal!
    for gu_b in (1.95, 2.50, 3.00, 3.50, 4.05):
        kbox(gu_b, -9.7, 0.85, 3.45, 0.08, 0.08, M["dark"], 1.0)
    kbox(+3.00, -9.7, 2.05, 2.15, 3.0, 0.08, M["dark"], 1.0)

    # Buttressed Gothic Quarry-Stone Nave (+3.4m, 17.6 x 9.8m, dark-slate pitched roof!)
    kbox(+3.4, 0.0, -5.0, 9.4, 17.6, 9.8, M["wehr_stone"], 2.8)
    add_gable_roof(ab, kpt(+3.4, 0.0, 0.0), ku, kv, 18.6, 10.8, 9.4, 15.6, M["slate"], M["wehr_stone"], uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for bu in (-2.5, +2.8, +8.2, +11.8):
            kbox(bu, sv_s * 5.20, -4.5, 8.2, 0.95, 0.95, M["sand"], 2.2)  # Stepped Gothic wall buttresses!
        for wu in (+0.1, +5.5, +10.0):
            kbox(wu, sv_s * 4.96, 2.5, 7.6, 1.55, 0.24, M["sand"], 1.6)
            kbox(wu, sv_s * 5.02, 2.75, 7.35, 1.15, 0.16, M["glass_lt"], 1.4)

    # MASSIVE FULL-HEIGHT QUARRY-STONE FORTIFIED WEST TOWER (-9.0m, 8.6 x 8.6m, Kaffgesims + Biforia + Low Zeltdach!)
    kt = kpt(-9.0, 0.0, 0.0)
    kbox(-9.0, 0.0, -5.0, 21.5, 8.6, 8.6, M["wehr_stone"], 2.8)
    kbox(-9.0, 0.0, 12.2, 12.65, 9.1, 9.1, M["sand"], 2.2)           # Horizontal sandstone Kaffgesims string-course!
    kbox(-9.0, 0.0, 21.2, 21.65, 9.2, 9.2, M["sand"], 2.2)           # Eave cornice!
    # Lower arched lancets, mid loopholes, and upper paired Romanesque biforium sound windows (ref_werkel_kirche.jpg!)
    for fd, dist in [(-ku, 4.36), (-kv, 4.36), (+kv, 4.36), (+ku, 4.36)]:
        rv_l = Z_UP.cross(fd).normalized()
        ang = math.atan2(fd.y, fd.x)
        # Paired Romanesque biforium double-arched belfry openings @ z=18.8m!
        add_uv_box(ab, kt + fd * dist + Z_UP * 18.8, Vector((0.28, 2.15, 2.35)), ang, M["sand"], 1.6)
        for sl in (-0.48, +0.48):
            add_uv_box(ab, kt + fd * (dist + 0.06) + rv_l * sl + Z_UP * 18.8, Vector((0.18, 0.65, 1.90)), ang, M["dark"], 1.2)
        # Mid defensive loopholes @ z=15.0m & z=10.5m
        for sl in (-1.15, +1.15):
            add_uv_box(ab, kt + fd * dist + rv_l * sl + Z_UP * 15.0, Vector((0.22, 0.48, 0.92)), ang, M["dark"], 1.2)
        add_uv_box(ab, kt + fd * dist + Z_UP * 10.6, Vector((0.22, 0.45, 0.95)), ang, M["dark"], 1.2)
        # Ground-floor pointed lancet window @ z=4.5m
        if fd != ku:
            add_uv_box(ab, kt + fd * dist + Z_UP * 4.5, Vector((0.26, 1.45, 3.0)), ang, M["sand"], 1.6)
            add_uv_box(ab, kt + fd * (dist + 0.05) + Z_UP * 4.5, Vector((0.18, 1.05, 2.6)), ang, M["dark"], 1.4)
    # Authentic LOW PYRAMIDAL HIP ROOF (Zeltdach 21.5..25.8m, ref_werkel_kirche.jpg!)
    add_hip_roof(ab, kt, ku, kv, 9.6, 9.6, 21.5, 25.8, M["slate"], ridge_ratio=0.08, uv_s=2.6)
    ab.add_cyl(kt + Z_UP * 25.6, kt + Z_UP * 28.2, 0.07, 0.03, 6, M["gold"])

    add_w85_sign(ab, kpt(-8.5, -10.12, 1.45), -kv, 4.4, 1.08, "werkel_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w85_sign(ab, kpt(+3.4, +5.10, 1.65), +kv, 4.4, 1.08, "werkel_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge L 3590 Werkel sign (-6303.0, 10815.0)
    add_verge_sign(ab, fr, -6303.0, 10815.0, "werkel_sign", M["atlas"], M["galv"])

    hero_fw_wk = [
        (-6269.1, 10767.6, 16.5,  8.8,  -11.7, 9.0, 4.2, M["oak_dk"],  M["white"]),
        (-6289.9, 10771.4, 19.5, 11.6, -115.2, 8.8, 4.4, M["oak_red"], M["cream"]),
        (-6241.4, 10772.0, 19.2, 11.4,  -17.9, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-6309.5, 10758.7, 13.5,  9.3,  -20.3, 9.2, 4.4, M["oak_red"], M["white"]),
        (-6238.5, 10751.0, 13.5, 10.7, +169.6, 8.3, 3.6, M["oak_dk"],  M["cream"]),
        (-6264.0, 10848.6, 13.5, 11.1,  -94.2, 9.2, 4.1, M["oak_red"], M["white"]),
        (-6211.4, 10791.6, 19.5, 10.0,   -2.9, 8.6, 3.6, M["oak_dk"],  M["ochre"]),
        (-6214.8, 10814.3, 19.5,  8.8,  -25.1, 6.8, 3.6, M["oak_red"], M["cream"]),
        (-6214.4, 10767.2, 16.0, 11.6,   -3.8, 9.2, 4.2, M["oak_dk"],  M["white"]),
        (-6257.9, 10729.6, 14.7,  9.0,  +71.2, 8.0, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wk:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-6460.0 <= bcx <= -6120.0 and 10640.0 <= bcz <= 10960.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - (-6303.0), bcz - 10815.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_wk):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WRK] Built 1:1 Wehrkirche Werkel (Biforia + Zeltdach + Mauerportal) + L 3590 + 10 Fachwerk + {built} homes", flush=True)
    return export_w85_glb(ab, mats, "Fritzlar_Werkel_Kirche", "fritzlar_werkel_kirche")


# ==============================================================================
# SECTOR 2: fritzlar_lohne_wehrkirche.glb (radius: 2000)
# ==============================================================================
def build_lohne(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["fritzlar_lohne_wehrkirche"], tg2)
    mats, M = build_w85_mats("LHN")
    ab = ArchBuilder()

    # 1:1 1665 / 1794 WEHRKIRCHE LOHNE (FRITZLAR) @ exact HVBG (-9336.2, 8104.1, L=29.7, W=13.2, tot=31.9m, yaw_b=+7.9deg!)
    # Matches ref_lohne_c1.jpg 1:1:
    #   - Medieval Romanesque-Gothic Bruchstein square west tower w/ arrow slits
    #   - 1665 overhanging dark-slate timber belfry w/ arched + rectangular louvers & square blue-slate/gold clocks!
    #   - ICONIC SQUAT BULBOUS BAROQUE DARK-SLATE ONION CUPOLA (gedrungene Zwiebelhaube, 5-stage profile!)
    #   - 1793/94 Bruchstein hall nave w/ continuous dressed sandstone frieze cornice, segmental arched white-grid
    #     windows in sandstone surrounds & dark charcoal-slate hipped roof!
    LCX, LCZ = -9336.2, 8104.1
    LY = max(tg2.height_at(LCX + dx, LCZ + dz) for dx in (-13.0, 0.0, 13.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    lyw = math.radians(+7.9)
    lu, lv = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(u_c, v_c, z_c):
        return fr.pt(LCX, LCZ, LY) + lu * u_c + lv * v_c + Z_UP * z_c

    def lbox(u_c, v_c, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, lpt(u_c, v_c, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    lbox(0.0, 0.0, -5.0, 0.85, 34.0, 20.0, M["pave"], 4.4)
    # 1793/94 Quarry-Stone Hall Nave (+3.8m, 20.2 x 12.6m, sandstone frieze cornice + dark-slate hipped roof!)
    lbox(+3.8, 0.0, -5.0, 9.6, 20.2, 12.6, M["wehr_stone"], 2.8)
    lbox(+3.8, 0.0, 9.3, 9.85, 20.7, 13.1, M["sand"], 2.2)           # Continuous dressed sandstone frieze cornice!
    add_hip_roof(ab, lpt(+3.8, 0.0, 0.0), lu, lv, 21.4, 13.8, 9.8, 17.0, M["slate"], ridge_ratio=0.72, uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.0, +3.2, +8.4, +11.6):
            if wu > 10.0:
                continue
            lbox(wu, sv_s * 6.36, 2.8, 7.8, 2.05, 0.26, M["ashlar_gr"], 1.6)
            lbox(wu, sv_s * 6.43, 3.05, 7.55, 1.60, 0.16, M["glass_lt"], 1.4)
            lbox(wu, sv_s * 6.49, 3.05, 7.55, 0.11, 0.08, M["frame_w"], 1.0)
            for zh in (4.2, 5.4, 6.6):
                lbox(wu, sv_s * 6.49, zh, zh + 0.09, 1.60, 0.08, M["frame_w"], 1.0)

    # MEDIEVAL ROMANESQUE-GOTHIC WEHRKIRCHE WEST TOWER (-10.0m, 8.4 x 8.4m) -> 1665 SLATE BELFRY -> BULBOUS ONION DOME!
    lt = lpt(-10.0, 0.0, 0.0)
    lbox(-10.0, 0.0, -5.0, 16.4, 8.4, 8.4, M["wehr_stone"], 2.8)
    for fd, dist in [(-lu, 4.26), (-lv, 4.26), (+lv, 4.26)]:
        add_uv_box(ab, lt + fd * dist + Z_UP * 12.6, Vector((0.22, 0.44, 1.45)), math.atan2(fd.y, fd.x), M["dark"], 1.2)
    # 1665 Overhanging Dark-Slate Belfry (16.4..21.4m, 9.0 x 9.0m) w/ wide flared eave + square blue-slate clocks!
    lbox(-10.0, 0.0, 16.4, 21.4, 9.0, 9.0, M["slate"], 2.6)
    lbox(-10.0, 0.0, 21.2, 21.6, 10.0, 10.0, M["slate"], 2.4)        # Flared projecting Baroque drip eaves!
    for fd, dist in [(lu, 4.56), (-lu, 4.56), (lv, 4.56), (-lv, 4.56)]:
        rv_l = Z_UP.cross(fd).normalized()
        ang = math.atan2(fd.y, fd.x)
        add_w85_sign(ab, lt + fd * (dist + 0.04) + Z_UP * 18.6, fd, 1.85, 1.85, "clock_slate", M["atlas"], M["slate"], 0.10)
        # Upper arched sound vent above clock + flanking rectangular louver vents (ref_lohne_c1.jpg!)
        add_uv_box(ab, lt + fd * dist + Z_UP * 20.3, Vector((0.20, 1.15, 0.95)), ang, M["dark"], 1.2)
        for sl in (-2.55, +2.55):
            add_uv_box(ab, lt + fd * dist + rv_l * sl + Z_UP * 19.6, Vector((0.20, 0.65, 1.25)), ang, M["dark"], 1.2)
    # ICONIC SQUAT BULBOUS BAROQUE DARK-SLATE ONION CUPOLA (gedrungene Zwiebelhaube, 21.5..29.8m, 8-sided sculpted profile!)
    for (z0, z1, r0, r1) in [
        (21.4, 22.8, 5.20, 3.65),   # Concave lower flare from wide eaves
        (22.7, 25.0, 3.68, 4.55),   # Bulbous Baroque onion swell!
        (24.9, 27.2, 4.55, 3.40),   # Upper rounded shoulder
        (27.1, 28.8, 3.40, 1.15),   # Concave pinch to neck
        (28.7, 30.8, 1.15, 0.16),   # Slender pinnacle tip
    ]:
        add_uv_cyl(ab, lt + Z_UP * z0, lt + Z_UP * z1, r0, r1, 8, M["slate"], 2.4)
    ab.add_cyl(lt + Z_UP * 30.6, lt + Z_UP * 33.8, 0.08, 0.03, 6, M["gold"])

    add_w85_sign(ab, lpt(+3.8, -6.48, 1.60), -lv, 4.2, 1.08, "lohne_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w85_sign(ab, lpt(+3.8, +6.48, 1.60), +lv, 4.2, 1.08, "lohne_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge Fritzlar-Lohne sign (-9415.0, 8057.0)
    add_verge_sign(ab, fr, -9415.0, 8057.0, "lohne_sign", M["atlas"], M["galv"])

    hero_fw_lh = [
        (-9330.7, 8076.0, 17.3, 10.8, -166.6, 8.9, 3.6, M["oak_dk"],  M["white"]),
        (-9307.7, 8073.7, 15.2,  8.8, +120.9, 9.2, 3.6, M["oak_red"], M["cream"]),
        (-9378.0, 8108.3, 13.5, 10.1, -171.9, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-9333.7, 8154.4, 15.7,  8.8, +103.8, 9.2, 3.6, M["oak_red"], M["white"]),
        (-9306.1, 8146.4, 18.9, 10.8,  -71.5, 9.2, 4.3, M["oak_dk"],  M["cream"]),
        (-9320.7, 8049.0, 13.5,  9.4,  -60.2, 9.2, 4.3, M["oak_red"], M["white"]),
        (-9305.3, 8055.7, 13.5, 11.0,   +2.5, 9.2, 3.7, M["oak_dk"],  M["ochre"]),
        (-9270.1, 8084.4, 18.9,  9.4, -151.8, 9.2, 3.6, M["oak_red"], M["cream"]),
        (-9405.1, 8120.4, 13.9, 11.6, -173.3, 9.0, 4.2, M["oak_dk"],  M["white"]),
        (-9330.4, 8031.4, 19.5, 10.9,  -71.1, 9.2, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_lh:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-9500.0 <= bcx <= -9170.0 and 7960.0 <= bcz <= 8290.0):
            continue
        if math.hypot(bcx - LCX, bcz - LCZ) < 25.0 or math.hypot(bcx - (-9415.0), bcz - 8057.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_lh):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[LHN] Built 1:1 1665 Onion-Dome Wehrkirche Lohne + 10 Fachwerk + {built} homes", flush=True)
    return export_w85_glb(ab, mats, "Fritzlar_Lohne_Wehrkirche", "fritzlar_lohne_wehrkirche")


# ==============================================================================
# SECTOR 3: homberg_wernswig_jussow_kirche.glb (radius: 2000)
# ==============================================================================
def build_wernswig(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["homberg_wernswig_jussow_kirche"], tg3)
    mats, M = build_w85_mats("WRN")
    ab = ArchBuilder()

    # 1:1 1753 EV. KIRCHE WERNSWIG (JOHANN FRIEDRICH JUSSOW) @ exact HVBG (-2595.2, 28598.5, L=18.8, W=10.9, tot=23.6m!)
    # Matches ref_wernswig_c0.jpg 1:1:
    #   - Warm weathered quarry-stone (Bruchstein) Baroque hall church w/ dressed sandstone corner quoins
    #   - 3-sided polygonal east apse (dreiseitiger Abschluss im Osten!) + tall white-grid segmental-arched windows
    #   - Bright terracotta hipped roof (half-hipped over 3-sided east apse)
    #   - ICONIC 2-STAGE WEST DACHREITER rising straight out of the roof:
    #       * Lower square light-grey horizontal-slatted bell chamber w/ dark louver hatches & flared eave skirt
    #       * Upper narrower dark-slate clock lantern w/ golden clocks on all 4 sides & curved Welsche Haube bell cap!
    WCX, WCZ = -2595.2, 28598.5
    WY = max(tg3.height_at(WCX + dx, WCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    wyw = math.radians(+10.2)
    wu, wv = Vector((math.cos(wyw), math.sin(wyw), 0.0)), Vector((-math.sin(wyw), math.cos(wyw), 0.0))

    def wpt(u_c, v_c, z_c):
        return fr.pt(WCX, WCZ, WY) + wu * u_c + wv * v_c + Z_UP * z_c

    def wbox(u_c, v_c, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, wpt(u_c, v_c, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), wyw, mid, uv_sc)

    # Raised grassy-rimmed stone church terrace
    wbox(0.0, 0.0, -5.0, 0.70, 27.0, 16.5, M["pave"], 4.4)
    # Main Quarry-Stone Hall Nave (-1.5m, 16.6 x 10.8m) + 3-Sided Polygonal East Apse (+7.8m)!
    wbox(-1.5, 0.0, -5.0, 8.2, 16.6, 10.8, M["wehr_stone"], 2.8)
    for cu in (-9.75, +6.75):
        for cv in (-5.35, +5.35):
            wbox(cu, cv, 0.7, 8.2, 0.72, 0.72, M["sand"], 2.0)
    # 3-sided polygonal east apse (6-sided cylinder half-embedded at +6.8m -> exact 3-facet choir end!)
    add_uv_cyl(ab, wpt(+6.8, 0.0, -5.0), wpt(+6.8, 0.0, 8.2), 5.38, 5.38, 6, M["wehr_stone"], 2.8)
    add_uv_cyl(ab, wpt(+6.8, 0.0, 8.1), wpt(+6.8, 0.0, 14.0), 5.80, 0.20, 6, M["roof_red"], 3.0)
    add_hip_roof(ab, wpt(-1.0, 0.0, 0.0), wu, wv, 18.6, 11.8, 8.2, 14.2, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)

    # 3 Tall White-Grid Baroque Windows on North & South flanks + Apse diagonal flank windows (ref_wernswig_c0.jpg!)
    for sv_s in (-1.0, 1.0):
        for win_u in (-6.2, -1.2, +3.8):
            wbox(win_u, sv_s * 5.46, 2.0, 6.9, 1.90, 0.24, M["sand"], 1.6)
            wbox(win_u, sv_s * 5.52, 2.25, 6.65, 1.48, 0.16, M["glass_lt"], 1.4)
            wbox(win_u, sv_s * 5.58, 2.25, 6.65, 0.12, 0.08, M["frame_w"], 1.0)
            for zh in (3.3, 4.4, 5.5):
                wbox(win_u, sv_s * 5.58, zh, zh + 0.09, 1.48, 0.08, M["frame_w"], 1.0)
        # Diagonal east apse windows
        ang_ap = wyw + sv_s * math.radians(60.0)
        fd_ap = Vector((math.cos(ang_ap), math.sin(ang_ap), 0.0))
        p_ap = wpt(+6.8, 0.0, 4.45) + fd_ap * 4.72
        add_uv_box(ab, p_ap, Vector((0.24, 1.80, 4.8)), ang_ap, M["sand"], 1.6)
        add_uv_box(ab, p_ap + fd_ap * 0.06, Vector((0.16, 1.38, 4.3)), ang_ap, M["glass_lt"], 1.4)

    # ICONIC 2-STAGE WEST DACHREITER (-5.6m, embedded deep into terracotta gable roof @ z=11.0..24.4m, ref_wernswig_c0.jpg!)
    wt = wpt(-5.6, 0.0, 0.0)
    wbox(-5.6, 0.0, 11.0, 17.2, 4.8, 4.8, M["slate_lt"], 2.4)        # Light-grey slatted bell chamber!
    wbox(-5.6, 0.0, 17.0, 17.4, 5.5, 5.5, M["slate"], 2.2)           # Projecting cornice skirt!
    for fd, dist in [(wu, 2.45), (-wu, 2.45), (wv, 2.45), (-wv, 2.45)]:
        add_uv_box(ab, wt + fd * dist + Z_UP * 15.6, Vector((0.20, 1.05, 1.85)), math.atan2(fd.y, fd.x), M["dark"], 1.4)
    # Tapered transition roof (17.3..18.9m) -> Upper Dark-Slate Clock Lantern (18.8..21.6m) -> Curved Welsche Haube Bell Cap!
    add_uv_cyl(ab, wt + Z_UP * 17.3, wt + Z_UP * 19.0, 3.25, 1.95, 8, M["slate"], 2.4)
    wbox(-5.6, 0.0, 18.8, 21.6, 2.8, 2.8, M["slate"], 2.4)
    for fd in (wu, -wu, wv, -wv):
        add_w85_sign(ab, wt + fd * 1.46 + Z_UP * 20.2, fd, 1.55, 1.55, "clock_black", M["atlas"], M["slate"], 0.10)
    # Curved Welsche Haube Bell Cap (21.5..24.6m) + Golden Ball & Weathervane!
    add_uv_cyl(ab, wt + Z_UP * 21.4, wt + Z_UP * 22.4, 2.30, 1.55, 8, M["slate"], 2.4)
    add_uv_cyl(ab, wt + Z_UP * 22.3, wt + Z_UP * 23.6, 1.55, 0.55, 8, M["slate"], 2.4)
    add_uv_cyl(ab, wt + Z_UP * 23.5, wt + Z_UP * 24.8, 0.55, 0.10, 8, M["slate"], 2.4)
    ab.add_cyl(wt + Z_UP * 24.6, wt + Z_UP * 27.2, 0.07, 0.03, 6, M["gold"])

    add_w85_sign(ab, wpt(-1.2, +5.62, 1.35), +wv, 4.4, 1.08, "wernswig_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w85_sign(ab, wpt(-1.2, -5.62, 1.35), -wv, 4.4, 1.08, "wernswig_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge B 254 Kanonenbahn sign (-2629.0, 28753.0)
    add_verge_sign(ab, fr, -2629.0, 28753.0, "b254_wernswig", M["atlas"], M["galv"])

    hero_fw_wn = [
        (-2594.0, 28637.0, 14.0, 11.6, -159.2, 9.2, 3.6, M["oak_red"], M["white"]),
        (-2629.9, 28563.6, 14.6, 10.0,  -55.0, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (-2623.2, 28534.7, 19.5,  9.2,  +33.1, 9.2, 3.6, M["oak_red"], M["ochre"]),
        (-2533.9, 28635.0, 15.7, 11.6,   +8.8, 7.7, 3.6, M["oak_dk"],  M["white"]),
        (-2667.3, 28609.5, 13.5,  9.1,  +14.1, 9.2, 3.6, M["oak_red"], M["cream"]),
        (-2621.1, 28677.2, 17.9,  9.2,  -86.8, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (-2602.6, 28688.0, 16.8, 10.3,   +3.9, 6.8, 3.6, M["oak_red"], M["ochre"]),
        (-2497.4, 28590.0, 15.9, 10.9,  +76.7, 9.2, 3.7, M["oak_dk"],  M["cream"]),
        (-2680.0, 28651.5, 19.5, 10.6, -175.6, 9.2, 3.6, M["oak_red"], M["white"]),
        (-2631.1, 28692.9, 13.5, 11.3,   +0.4, 6.9, 3.6, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wn:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-2750.0 <= bcx <= -2410.0 and 28470.0 <= bcz <= 28790.0):
            continue
        if math.hypot(bcx - WCX, bcz - WCZ) < 25.0 or math.hypot(bcx - (-2629.0), bcz - 28753.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_wn):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WRN] Built 1:1 1753 Jussow Ev. Kirche Wernswig (Polygonal Apse + 2-Stage Dachreiter) + B 254 + 10 Fachwerk + {built} homes", flush=True)
    return export_w85_glb(ab, mats, "Homberg_Wernswig_Jussow_Kirche", "homberg_wernswig_jussow_kirche")


# ==============================================================================
# SECTOR 4: ottrau_weissenborn_fachwerkkirche.glb (radius: 1900)
# ==============================================================================
def build_weissenborn(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["ottrau_weissenborn_fachwerkkirche"], tg4)
    mats, M = build_w85_mats("WBN")
    ab = ArchBuilder()

    # 1:1 1577 / 1697 / 1913 EV. KIRCHE WEISSENBORN (OTTRAU) @ exact HVBG (2846.1, 47863.8, L=16.6, W=8.2, tot=21.2m!)
    # Matches Landesamt fuer Denkmalpflege Hessen:
    #   - 1577 massive stone Chorturm (east tower) topped in 1913 w/ overhanging Fachwerk upper story & Baroque slate cupola!
    #   - 1697 stone-base nave crowned in 1913 w/ picturesque Historismus overhanging 3D FACHWERKOBERGECHOSS
    #     featuring signature diagonal K-STREBEN braces & diamond Rautengeflecht parapets beneath the windows!
    BCX, BCZ = 2846.1, 47863.8
    BY = max(tg4.height_at(BCX + dx, BCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    byw = math.radians(+14.4)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(u_c, v_c, z_c):
        return fr.pt(BCX, BCZ, BY) + bu * u_c + bv * v_c + Z_UP * z_c

    def bbox(u_c, v_c, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, bpt(u_c, v_c, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # Hilltop Kirchhof terrace & low stone wall
    bbox(0.0, 0.0, -5.5, 0.85, 27.5, 16.5, M["pave"], 4.4)
    bbox(0.0, -8.15, -5.5, 1.75, 27.8, 0.65, M["wehr_stone"], 2.8)
    bbox(-13.65, 0.0, -5.5, 1.75, 0.65, 16.8, M["wehr_stone"], 2.8)

    # 1697 Stone-Base Nave (-2.6m, 14.2 x 8.6m) + 1913 Overhanging 3D Historismus Fachwerkobergeschoss w/ K-Streben!
    bbox(-2.6, 0.0, -5.5, 4.0, 14.2, 8.6, M["wehr_stone"], 2.8)
    bbox(-2.6, 0.0, 4.0, 8.6, 14.8, 9.2, M["white"], 3.2)            # Overhanging 1913 Fachwerk upper story!
    for zb in (4.0, 5.5, 8.35):
        bbox(-2.6, 0.0, zb, zb + 0.26, 15.1, 9.5, M["oak_red"], 2.0) # Crimson/red-oak horizontal Fachwerk rails!
    for sv_s in (-1.0, 1.0):
        # Vertical posts + signature K-Streben diagonal braces + diamond Rautengeflecht under windows!
        for pu in (-9.9, -6.3, -2.6, +1.1, +4.7):
            bbox(pu, sv_s * 4.66, 4.0, 8.6, 0.24, 0.24, M["oak_red"], 1.8)
        for (u0_b, u1_b) in [(-9.8, -8.1), (-6.2, -4.5), (-2.5, -0.8), (+1.2, +2.9), (+4.6, +2.9)]:
            # Lower + upper K-Streben diagonal timber braces meeting mid-rail!
            add_diag_beam(ab, bpt(u0_b, sv_s * 4.68, 4.2), bpt(u1_b, sv_s * 4.68, 6.2), 0.20, M["oak_red"])
            add_diag_beam(ab, bpt(u0_b, sv_s * 4.68, 8.4), bpt(u1_b, sv_s * 4.68, 6.2), 0.20, M["oak_red"])
        # 3 Tall upper-story church windows w/ diamond X-lattice Rautengeflecht breastwork below!
        for wu in (-8.1, -4.4, -0.7, +2.9):
            bbox(wu, sv_s * 4.68, 5.7, 8.0, 1.45, 0.22, M["oak_red"], 1.6)
            bbox(wu, sv_s * 4.74, 5.9, 7.8, 1.08, 0.14, M["glass_lt"], 1.4)
            # Diamond Rautengeflecht X-braces in breast panel below each window (z=4.2..5.5)!
            add_diag_beam(ab, bpt(wu - 0.65, sv_s * 4.70, 4.2), bpt(wu + 0.65, sv_s * 4.70, 5.5), 0.14, M["oak_red"])
            add_diag_beam(ab, bpt(wu + 0.65, sv_s * 4.70, 4.2), bpt(wu - 0.65, sv_s * 4.70, 5.5), 0.14, M["oak_red"])
    add_gable_roof(ab, bpt(-2.6, 0.0, 0.0), bu, bv, 15.8, 10.2, 8.6, 14.4, M["roof_red"], M["white"], uv_s=3.2)
    # 3D crimson Fachwerk beams & braces on West wall & West gable triangle (-10.02m)!
    for pv in (-4.45, -2.2, 0.0, +2.2, +4.45):
        bbox(-10.02, pv, 4.0, 8.6, 0.22, 0.22, M["oak_red"], 1.8)
    for sd in (-1.0, 1.0):
        add_diag_beam(ab, bpt(-10.04, sd * 4.35, 4.2), bpt(-10.04, sd * 2.25, 8.4), 0.20, M["oak_red"])
        add_diag_beam(ab, bpt(-10.04, sd * 2.10, 4.2), bpt(-10.04, sd * 0.10, 5.5), 0.16, M["oak_red"])
    for zb in (8.6, 10.5, 12.3):
        span_w = max(2.2, 9.2 * (1.0 - (zb - 8.6) / 6.0))
        bbox(-10.02, 0.0, zb, zb + 0.24, 0.22, span_w, M["oak_red"], 1.8)
    for pv in (-2.2, 0.0, +2.2):
        ztop = 8.6 + 5.6 * max(0.2, 1.0 - abs(pv) / 4.6)
        bbox(-10.02, pv, 8.6, ztop, 0.22, 0.22, M["oak_red"], 1.8)

    # 1577 STONE CHORTURM EAST TOWER (+7.4m, 6.8 x 6.8m) -> 1913 OVERHANGING FACHWERK BELFRY -> BAROQUE SLATE CUPOLA!
    bt = bpt(+7.4, 0.0, 0.0)
    bbox(+7.4, 0.0, -5.5, 11.4, 6.8, 6.8, M["wehr_stone"], 2.8)
    bbox(+7.4, 0.0, 11.4, 15.6, 7.5, 7.5, M["white"], 3.0)           # 1913 Overhanging Fachwerk belfry!
    for zb in (11.4, 13.4, 15.35):
        bbox(+7.4, 0.0, zb, zb + 0.26, 7.8, 7.8, M["oak_red"], 2.0)
    for fd, rv_l in [(bu, bv), (-bu, -bv), (bv, -bu), (-bv, bu)]:
        ang = math.atan2(fd.y, fd.x)
        for pu in (-3.65, -1.25, +1.25, +3.65):
            add_uv_box(ab, bt + fd * 3.82 + rv_l * pu + Z_UP * 13.5, Vector((0.24, 0.24, 4.2)), ang, M["oak_red"], 1.8)
        for sd in (-1.0, 1.0):
            add_diag_beam(ab, bt + fd * 3.84 + rv_l * (sd * 3.55) + Z_UP * 11.6,
                          bt + fd * 3.84 + rv_l * (sd * 1.35) + Z_UP * 15.3, 0.22, M["oak_red"])
        add_w85_sign(ab, bt + fd * 3.88 + Z_UP * 14.3, fd, 1.45, 1.45, "clock_black", M["atlas"], M["oak_red"], 0.10)
    # Baroque Dark-Slate Curved Haube Cupola + Lantern + Spire (15.6..25.8m)!
    add_uv_cyl(ab, bt + Z_UP * 15.5, bt + Z_UP * 17.8, 4.45, 2.25, 8, M["slate"], 2.4)
    add_uv_cyl(ab, bt + Z_UP * 17.7, bt + Z_UP * 20.0, 2.25, 2.55, 8, M["slate"], 2.4)
    add_uv_cyl(ab, bt + Z_UP * 19.9, bt + Z_UP * 22.0, 2.55, 1.35, 8, M["slate"], 2.4)
    add_uv_cyl(ab, bt + Z_UP * 21.9, bt + Z_UP * 25.4, 1.35, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(bt + Z_UP * 25.2, bt + Z_UP * 28.0, 0.07, 0.03, 6, M["gold"])

    add_w85_sign(ab, bpt(-2.6, -4.45, 2.05), -bv, 4.2, 1.08, "weissenborn_kir", M["atlas"], M["oak_red"], 0.10)
    add_w85_sign(ab, bpt(-2.6, +4.45, 2.05), +bv, 4.2, 1.08, "weissenborn_kir", M["atlas"], M["oak_red"], 0.10)

    # Verified road-verge Ottrau-Weissenborn Knuellgebirge sign (2911.0, 47963.0)
    add_verge_sign(ab, fr, 2911.0, 47963.0, "knuell_weissenborn", M["atlas"], M["galv"])

    hero_fw_wb = [
        (2843.2, 47833.8, 13.9,  8.8,  -64.2, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (2817.6, 47799.3, 18.1,  9.6, -152.0, 9.2, 3.6, M["oak_red"], M["cream"]),
        (2799.7, 47809.8, 16.5, 11.6, +127.8, 9.2, 3.9, M["oak_dk"],  M["ochre"]),
        (2816.6, 47775.3, 19.5, 11.5,  -79.9, 8.7, 4.4, M["oak_red"], M["white"]),
        (2721.8, 47945.0, 14.0, 10.1, -138.0, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (2753.6, 47982.5, 13.5, 10.7, -123.8, 7.6, 3.6, M["oak_red"], M["white"]),
        (2767.2, 47732.8, 19.5, 10.8,   +4.5, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (2694.4, 47819.3, 17.9,  8.8, +141.5, 8.2, 3.6, M["oak_red"], M["cream"]),
        (2787.1, 47708.7, 14.5,  9.9, +173.3, 7.0, 3.6, M["oak_dk"],  M["white"]),
        (2696.8, 47706.3, 13.7,  9.2,   +6.2, 9.2, 4.1, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wb:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (2610.0 <= bcx <= 2950.0 and 47680.0 <= bcz <= 48000.0):
            continue
        if math.hypot(bcx - BCX, bcz - BCZ) < 25.0 or math.hypot(bcx - 2911.0, bcz - 47963.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_wb):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WBN] Built 1:1 1577/1913 K-Streben Fachwerkkirche Weissenborn + Knuell sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w85_glb(ab, mats, "Ottrau_Weissenborn_Fachwerkkirche", "ottrau_weissenborn_fachwerkkirche")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave85_scene_data.json"), "r", encoding="utf-8"))
    results = {}
    if only is None or "werkel" in only:
        tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_werkel.json"))
        results["fritzlar_werkel_kirche"] = build_werkel(scene["werkel"], tg1)
    if only is None or "lohne" in only:
        tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_lohne.json"))
        results["fritzlar_lohne_wehrkirche"] = build_lohne(scene["lohne"], tg2)
    if only is None or "wernswig" in only:
        tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wernswig.json"))
        results["homberg_wernswig_jussow_kirche"] = build_wernswig(scene["wernswig"], tg3)
    if only is None or "weissenborn" in only:
        tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_weissenborn.json"))
        results["ottrau_weissenborn_fachwerkkirche"] = build_weissenborn(scene["weissenborn"], tg4)

    print("\n=== WAVE 85 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

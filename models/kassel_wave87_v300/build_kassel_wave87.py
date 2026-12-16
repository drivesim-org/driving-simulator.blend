#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 87 --
4 Uncovered North Hesse Heritage Mega-Tiles (3.1-4.0 km clear of all 412 landmarks!):
  1. bad_wildungen_braunau_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Braunau matching ref_braunau_c1.jpg:
        reddish-brown Bruchstein hall church & tower w/ iconic ROUND OCULUS LOUVER WINDOWS (Ochsenaugen)
        high on the stone shaft, flared dark-slate skirt, octagonal belfry w/ arched louvers & gold clocks,
        octagonal Welsche Haube dome -> slender octagonal lantern & spire, terracotta nave w/ round-arched
        windows & broad stone Freitreppe + Kellerwald sign + 10 Fachwerk + HVBG village!)
  2. calden_meimbressen_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Meimbressen matching ref_meimbressen_c1.jpg:
        distinctive PALE-LIMESTONE masonry (cream-grey) w/ bold DARK WEATHERED SANDSTONE corner quoins,
        fortified square east choir tower -> flared slate hip transition -> light-grey slate octagonal
        bell chamber -> curved bell cupola w/ copper orb & cross + compact hall nave + 10 Fachwerk + HVBG!)
  3. grossalmerode_laudenbach_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Laudenbach matching ref_laudenbach_c0.jpg:
        16-sided CIRCULAR WALLED HILLTOP KIRCHHOF (rundummauerte Anhoehe), quarry-stone hall church w/
        bright cherry-red hipped clay-tile roof, ICONIC TWO-TIER STEPPED GREY-SLATE WEST BELFRY w/
        crimson-red painted eave trim bands & gold clock, concave Baroque cupola + louvered lantern & spire
        + Frau-Holle-Land / Hoher Meissner sign + 10 Fachwerk + HVBG village!)
  4. bebra_solz_trott_kirche.glb (radius: 2000)
       (DUAL 1:1 HERO MONUMENTS:
        (A) Ev. Kirche Solz matching ref_solz_c0.jpg: tall slender honey-sandstone square tower on elevated
            stone retaining terrace w/ iron safety railing, twin arched red-shuttered belfry windows,
            octagonal dark-slate clock drum & squat bulbous Baroque dome + stone nave!
        (B) 1:1 Baroque Herrenhaus von Trott zu Solz matching ref_herrenhaus_trott.jpg: golden-yellow
            Baroque stucco manor w/ crisp white rusticated quoins & risalit pilasters, 9-bay French windows,
            two-tier terracotta/slate Mansarddach w/ 9 segmental-arched dormers & 4 upper attic eyebrow dormers,
            raised Freitreppe terrace & vine trellises! Plus L 3251 sign + 10 Fachwerk + HVBG village!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave87_v300"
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
    "bad_wildungen_braunau_kirche":     (-18960.00,  19240.00),
    "calden_meimbressen_kirche":        ( -3370.00, -16920.00),
    "grossalmerode_laudenbach_kirche":  ( 28840.00,   2040.00),
    "bebra_solz_trott_kirche":          ( 33780.00,  27170.00),
}

# Signage Atlas UV Table (w87_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W87_UV = {
    "braunau_kir":      (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "meimbressen_kir":  (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "laudenbach_kir":   (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "solz_kir":         (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_slate":      (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "braunau_sign":     (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "herrenhaus_solz":  (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "laudenbach_sign":  (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "solz_sign":        (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w87_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W87_UV[key]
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
    add_w87_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def build_w87_mats(tag="W87"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w87_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
    add("limestone",   make_solid_mat(f"{tag}_Limestone",  (0.84, 0.81, 0.72), roughness=0.88, spec=0.14))
    add("stone_dk",    make_solid_mat(f"{tag}_StoneDk",    (0.38, 0.36, 0.32), roughness=0.88, spec=0.14))
    add("baroque_ylw", make_solid_mat(f"{tag}_BaroqueYlw", (0.86, 0.74, 0.30), roughness=0.76, spec=0.18))
    add("slate_lt",    make_solid_mat(f"{tag}_SlateLt",    (0.58, 0.60, 0.63), roughness=0.74, spec=0.22))
    add("crimson",     make_solid_mat(f"{tag}_Crimson",    (0.58, 0.12, 0.12), roughness=0.58, spec=0.22))
    add("vine_grn",    make_solid_mat(f"{tag}_VineGrn",    (0.18, 0.36, 0.14), roughness=0.84, spec=0.14))
    add("ashlar_gr",   make_solid_mat(f"{tag}_AshlarGr",   (0.66, 0.66, 0.63), roughness=0.78, spec=0.20))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.52, 0.12, 0.10), roughness=0.74, spec=0.18))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.94, 0.94, 0.92), roughness=0.44, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.71, 0.66), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("copper",      make_solid_mat(f"{tag}_Copper",     (0.28, 0.56, 0.44), roughness=0.42, metallic=0.55, spec=0.48))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.36, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w87_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W87] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: bad_wildungen_braunau_kirche.glb (radius: 2000)
# ==============================================================================
def build_braunau(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bad_wildungen_braunau_kirche"], tg1)
    mats, M = build_w87_mats("BRN")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE BRAUNAU (BAD WILDUNGEN) @ exact HVBG (-18901.7, 19254.8, L=23.1, W=10.0, tot=25.9m, yaw_b=+3.0deg!)
    # Matches ref_braunau_c1.jpg 1:1:
    #   - Warm reddish-brown quarry-stone (bunt_sand/wehr_stone) hall church w/ terracotta roof & tall arched windows
    #   - West tower w/ UNMISTAKABLE ROUND OCULUS LOUVER WINDOWS (Ochsenaugen) framed in sandstone high on shaft!
    #   - Flared dark-slate transition -> octagonal belfry w/ arched dark louvers & gold clocks ->
    #     octagonal Welsche Haube dome -> slender octagonal lantern & spire + broad front stone Freitreppe steps!
    KCX, KCZ = -18901.7, 19254.8
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    kyw = math.radians(+3.0)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -5.0, 0.70, 30.0, 17.5, M["pave"], 4.4)
    # Hall Nave (+2.8m, 16.6 x 10.2m, warm reddish-brown quarry-stone + terracotta gable roof!)
    kbox(+2.8, 0.0, -5.0, 8.2, 16.6, 10.2, M["bunt_sand"], 2.8)
    for cu in (-5.45, +11.05):
        for cv in (-5.05, +5.05):
            kbox(cu, cv, 0.7, 8.2, 0.72, 0.72, M["sand"], 2.0)
    add_gable_roof(ab, kpt(+2.8, 0.0, 0.0), ku, kv, 17.6, 11.2, 8.2, 14.0, M["roof_red"], M["bunt_sand"], uv_s=3.2)
    # Tall round-arched white-grid windows + framed paneled doorway on North (+kv, facing NW camera!) & South!
    for sv_s in (-1.0, 1.0):
        for wu in (-1.2, +6.6):
            kbox(wu, sv_s * 5.16, 2.1, 6.8, 1.95, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 5.23, 2.35, 6.55, 1.50, 0.16, M["glass_lt"], 1.4)
            kbox(wu, sv_s * 5.29, 2.35, 6.55, 0.12, 0.08, M["frame_w"], 1.0)
            kbox(wu, sv_s * 5.29, 4.45, 4.55, 1.50, 0.08, M["frame_w"], 1.0)
        # Central framed side portal w/ round fanlight window above (ref_braunau_c1.jpg!)
        kbox(+2.7, sv_s * 5.16, 0.70, 4.1, 1.90, 0.28, M["sand"], 1.6)
        kbox(+2.7, sv_s * 5.24, 0.75, 3.8, 1.45, 0.16, M["ashlar_gr"], 1.4)
        kbox(+2.7, sv_s * 5.16, 4.2, 6.7, 1.85, 0.24, M["sand"], 1.6)
        kbox(+2.7, sv_s * 5.23, 4.4, 6.45, 1.40, 0.16, M["glass_lt"], 1.4)

    # WEST TOWER (-8.4m, 7.2 x 7.2m) w/ ROUND OCULUS LOUVER WINDOWS (Ochsenaugen) + OCTAGONAL CUPOLA + LANTERN!
    kt = kpt(-8.4, 0.0, 0.0)
    kbox(-8.4, 0.0, -5.0, 14.0, 7.2, 7.2, M["bunt_sand"], 2.8)
    for cu in (-3.55, +3.55):
        for cv in (-3.55, +3.55):
            kbox(-8.4 + cu, cv, 0.7, 14.0, 0.72, 0.72, M["sand"], 2.0)
    # Broad 5-step stone Freitreppe staircase & arched portal at West tower base (-ku, ref_braunau_c1.jpg!)
    for st in range(5):
        kbox(-12.3 - st * 0.45, 0.0, 0.10, 1.50 - st * 0.24, 0.55, 3.8 + st * 0.35, M["sand"], 2.0)
    kbox(-12.05, 0.0, 1.35, 5.2, 0.28, 1.85, M["sand"], 1.6)
    kbox(-12.12, 0.0, 1.45, 4.9, 0.16, 1.38, M["ashlar_gr"], 1.4)
    # ICONIC ROUND OCULUS LOUVER WINDOWS (Ochsenaugen @ z=11.4m) on North, West & South tower faces!
    for fd in (-ku, +kv, -kv):
        ang = math.atan2(fd.y, fd.x)
        # Sculpted sandstone round oculus bezel (octagonal box + dark louvered center!)
        add_uv_box(ab, kt + fd * 3.66 + Z_UP * 11.4, Vector((0.28, 1.95, 1.95)), ang, M["sand"], 1.4)
        add_uv_box(ab, kt + fd * 3.74 + Z_UP * 11.4, Vector((0.18, 1.38, 1.38)), ang, M["dark"], 1.2)
    # Flared dark-slate skirt (13.9..15.6m) -> Octagonal Belfry (15.5..19.6m) -> Welsche Haube -> Slender Lantern -> Spire!
    add_hip_roof(ab, kt, ku, kv, 8.4, 8.4, 13.9, 16.0, M["slate"], ridge_ratio=0.45, uv_s=2.6)
    add_uv_cyl(ab, kt + Z_UP * 15.2, kt + Z_UP * 19.6, 2.95, 2.95, 8, M["slate"], 2.4)
    for k in range(8):
        ang = kyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k % 2 == 0:
            add_w87_sign(ab, kt + fd * 2.86 + Z_UP * 17.8, fd, 1.45, 1.45, "clock_black", M["atlas"], M["slate"], 0.10)
        else:
            add_uv_box(ab, kt + fd * 2.82 + Z_UP * 17.6, Vector((0.22, 1.05, 2.15)), ang, M["dark"], 1.4)
    # Octagonal Welsche Haube dome (19.5..22.6m) -> Slender Octagonal Lantern (22.4..25.4m) -> Spire (25.3..28.0m)!
    add_uv_cyl(ab, kt + Z_UP * 19.5, kt + Z_UP * 21.0, 3.35, 2.85, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 20.9, kt + Z_UP * 22.6, 2.85, 1.45, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 22.4, kt + Z_UP * 25.4, 1.38, 1.38, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 25.3, kt + Z_UP * 28.0, 1.55, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(kt + Z_UP * 27.8, kt + Z_UP * 30.6, 0.07, 0.03, 6, M["gold"])

    add_w87_sign(ab, kpt(+2.8, +5.34, 1.25), +kv, 4.2, 1.05, "braunau_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w87_sign(ab, kpt(+2.8, -5.34, 1.25), -kv, 4.2, 1.05, "braunau_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, -19115.0, 19105.0, "braunau_sign", M["atlas"], M["galv"])

    hero_fw_br = [
        (-18873.8, 19257.5, 17.1, 10.6,  +69.9, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (-18878.0, 19310.4, 13.5, 11.6,  +89.9, 8.4, 3.6, M["oak_red"], M["cream"]),
        (-18947.7, 19210.2, 13.5, 11.0,   -0.5, 8.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-18958.2, 19287.7, 13.5, 11.6,  +91.1, 9.2, 3.6, M["oak_red"], M["white"]),
        (-18869.2, 19194.6, 14.6, 11.6, +175.5, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (-18832.8, 19262.6, 15.1,  8.8,  -93.7, 8.1, 4.3, M["oak_red"], M["white"]),
        (-18976.0, 19246.3, 18.3,  8.8,  +90.0, 8.8, 3.6, M["oak_dk"],  M["ochre"]),
        (-18975.4, 19285.6, 13.5,  8.8,   +2.1, 8.3, 3.6, M["oak_red"], M["cream"]),
        (-18869.4, 19167.0, 16.1, 11.6, -153.6, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (-18957.5, 19332.4, 16.9, 10.8,  -99.2, 9.1, 3.7, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_br:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-19140.0 <= bcx <= -18780.0 and 19080.0 <= bcz <= 19400.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - (-19115.0), bcz - 19105.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_br):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BRN] Built 1:1 Ev. Kirche Braunau (Round Oculi + Welsche Haube) + Kellerwald + 10 Fachwerk + {built} homes", flush=True)
    return export_w87_glb(ab, mats, "Bad_Wildungen_Braunau_Kirche", "bad_wildungen_braunau_kirche")


# ==============================================================================
# SECTOR 2: calden_meimbressen_kirche.glb (radius: 2000)
# ==============================================================================
def build_meimbressen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["calden_meimbressen_kirche"], tg2)
    mats, M = build_w87_mats("MBR")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE MEIMBRESSEN (CALDEN) @ exact HVBG (-3365.6, -16916.7, L=21.2, W=9.3, tot=29.7m, yaw_b=-4.6deg!)
    # Matches ref_meimbressen_c1.jpg 1:1:
    #   - Distinctive PALE-LIMESTONE masonry (limestone) w/ bold DARK WEATHERED SANDSTONE corner quoins (stone_dk)!
    #   - Compact pale-limestone hall nave w/ warm oak portal on West wall & slender arched windows, dark hip roof
    #   - Tall fortress-like pale-limestone EAST CHOIR TOWER w/ dark corner quoins -> flared dark-slate pyramidal
    #     hip roof -> LIGHT-GREY SLATE octagonal bell chamber w/ dark square sound hatches -> curved bell cupola + copper orb!
    MCX, MCZ = -3365.6, -16916.7
    MY = max(tg2.height_at(MCX + dx, MCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    myw = math.radians(-4.6)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    mbox(0.0, 0.0, -5.0, 0.65, 28.0, 15.5, M["pave"], 4.4)
    # Pale-Limestone Hall Nave (-3.2m, 14.4 x 9.6m) w/ bold alternating DARK stone corner quoins!
    mbox(-3.2, 0.0, -5.0, 7.6, 14.4, 9.6, M["limestone"], 2.8)
    for cu in (-10.35, +3.95):
        for cv in (-4.75, +4.75):
            for qz in (1.0, 2.4, 3.8, 5.2, 6.6):
                mbox(cu, cv, qz, qz + 0.85, 0.82, 0.82, M["stone_dk"], 1.8)
    add_hip_roof(ab, mpt(-3.2, 0.0, 0.0), mu, mv, 15.4, 10.6, 7.6, 12.6, M["slate"], ridge_ratio=0.65, uv_s=3.0)
    # Warm oak west portal (-10.45m) & slender arched south/north nave windows (ref_meimbressen_c1.jpg!)
    mbox(-10.45, 0.0, 0.65, 3.65, 0.30, 1.95, M["sand"], 1.6)
    mbox(-10.52, 0.0, 0.72, 3.35, 0.18, 1.48, M["oak_dk"], 1.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.8, -2.4, +1.6):
            mbox(wu, sv_s * 4.86, 2.0, 6.2, 1.35, 0.24, M["sand"], 1.6)
            mbox(wu, sv_s * 4.92, 2.2, 6.0, 0.98, 0.16, M["glass_lt"], 1.4)
            mbox(wu, sv_s * 4.97, 2.2, 6.0, 0.10, 0.08, M["frame_w"], 1.0)

    # TALL FORTRESS-LIKE PALE-LIMESTONE EAST CHOIR TOWER (+7.4m, 7.8 x 7.8m) w/ DARK QUOINS + LIGHT-GREY SLATE BELFRY!
    mt = mpt(+7.4, 0.0, 0.0)
    mbox(+7.4, 0.0, -5.0, 16.4, 7.8, 7.8, M["limestone"], 2.8)
    for cu in (-3.85, +3.85):
        for cv in (-3.85, +3.85):
            for qz in range(1, 16, 2):
                mbox(+7.4 + cu, cv, qz, qz + 1.05, 0.85, 0.85, M["stone_dk"], 1.8)
    # Flared dark-slate hip transition (16.3..19.8m) -> Light-Grey Slate Octagonal Belfry (19.0..23.6m) -> Curved Cupola!
    add_hip_roof(ab, mt, mu, mv, 8.8, 8.8, 16.3, 20.6, M["slate"], ridge_ratio=0.38, uv_s=2.6)
    add_uv_cyl(ab, mt + Z_UP * 18.8, mt + Z_UP * 23.6, 2.85, 2.85, 8, M["slate_lt"], 2.4)   # Light-grey slate belfry!
    for k in range(0, 8, 2):
        ang = myw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, mt + fd * 2.75 + Z_UP * 21.4, Vector((0.24, 1.35, 1.55)), ang, M["dark"], 1.4)
    # Curved Baroque bell cupola (23.5..27.4m) + Copper Orb & Golden Weathervane!
    add_uv_cyl(ab, mt + Z_UP * 23.4, mt + Z_UP * 24.8, 3.25, 2.20, 8, M["slate"], 2.4)
    add_uv_cyl(ab, mt + Z_UP * 24.7, mt + Z_UP * 26.2, 2.20, 0.90, 8, M["slate"], 2.4)
    add_uv_cyl(ab, mt + Z_UP * 26.1, mt + Z_UP * 27.6, 0.90, 0.14, 8, M["slate"], 2.4)
    add_uv_cyl(ab, mt + Z_UP * 27.4, mt + Z_UP * 28.2, 0.42, 0.42, 8, M["copper"], 1.6)
    ab.add_cyl(mt + Z_UP * 28.1, mt + Z_UP * 30.8, 0.07, 0.03, 6, M["gold"])

    add_w87_sign(ab, mpt(-3.2, -5.00, 1.25), -mv, 4.0, 1.05, "meimbressen_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w87_sign(ab, mpt(-10.54, +2.6, 1.60), -mu, 3.8, 1.00, "meimbressen_kir", M["atlas"], M["oak_dk"], 0.10)

    hero_fw_mb = [
        (-3335.7, -16903.4, 15.5, 10.9,  -82.3, 7.4, 3.6, M["oak_dk"],  M["white"]),
        (-3297.1, -16892.2, 13.5,  9.6, -172.5, 6.8, 3.6, M["oak_red"], M["cream"]),
        (-3312.5, -16967.8, 19.4, 11.1,  +84.3, 8.8, 4.4, M["oak_dk"],  M["ochre"]),
        (-3431.2, -16880.4, 18.8,  9.3,  -11.0, 9.2, 3.6, M["oak_red"], M["white"]),
        (-3373.7, -16992.8, 18.8, 11.6, -119.6, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (-3369.4, -16835.5, 13.5,  9.1,  -56.9, 9.0, 3.6, M["oak_red"], M["white"]),
        (-3308.5, -16989.9, 18.0, 11.6,  +76.0, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-3341.9, -17007.2, 19.5,  8.8,  +48.2, 9.2, 3.6, M["oak_red"], M["cream"]),
        (-3439.8, -16855.1, 17.9,  9.2, +162.6, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (-3312.3, -16833.5, 18.1, 10.4,  -59.7, 6.8, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_mb:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-3540.0 <= bcx <= -3200.0 and -17080.0 <= bcz <= -16750.0):
            continue
        if math.hypot(bcx - MCX, bcz - MCZ) < 24.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_mb):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[MBR] Built 1:1 Pale-Limestone Ev. Kirche Meimbressen + 10 Fachwerk + {built} homes", flush=True)
    return export_w87_glb(ab, mats, "Calden_Meimbressen_Kirche", "calden_meimbressen_kirche")


# ==============================================================================
# SECTOR 3: grossalmerode_laudenbach_kirche.glb (radius: 2000)
# ==============================================================================
def build_laudenbach(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["grossalmerode_laudenbach_kirche"], tg3)
    mats, M = build_w87_mats("LDB")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE LAUDENBACH (GROSSALMERODE) @ exact HVBG (28910.9, 2043.6, L=23.0, W=11.5, tot=20.4m, yaw_b=+4.2deg!)
    # Matches ref_laudenbach_c0.jpg 1:1:
    #   - 16-sided CIRCULAR WALLED HILLTOP KIRCHHOF (rundummauerte Anhoehe!) w/ stone retaining wall
    #   - Quarry-stone hall church w/ bright cherry-red hipped clay-tile roof & tall dark-pane arched windows
    #   - ICONIC TWO-TIER STEPPED GREY-SLATE WEST BELFRY w/ crimson-red eave trim bands & gold clock dial ->
    #     sweeping concave Baroque cupola -> octagonal louvered lantern w/ crimson trim -> curved cap & weathervane!
    LCX, LCZ = 28910.9, 2043.6
    LY = max(tg3.height_at(LCX + dx, LCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    lyw = math.radians(+4.2)
    lu, lv = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(u_c, v_c, z_c):
        return fr.pt(LCX, LCZ, LY) + lu * u_c + lv * v_c + Z_UP * z_c

    def lbox(u_c, v_c, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, lpt(u_c, v_c, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    # 16-Sided Circular Walled Hilltop Kirchhof (rundummauerte Anhoehe, r=19.5m!)
    add_uv_cyl(ab, lpt(0.0, 0.0, -5.5), lpt(0.0, 0.0, 0.90), 19.8, 19.8, 16, M["wehr_stone"], 3.0)
    # Stone paved top disc & low outer wall ring
    lbox(0.0, 0.0, 0.55, 0.92, 27.0, 18.0, M["pave"], 4.4)
    for k in range(16):
        ang = math.radians(k * 22.5)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, lpt(0.0, 0.0, 1.35) + fd * 19.4, Vector((0.68, 7.9, 1.45)), ang, M["wehr_stone"], 2.8)

    # Quarry-Stone Hall Nave (+2.8m, 16.4 x 11.4m, bright cherry-red hipped roof, tall dark-pane white-grid windows!)
    lbox(+2.8, 0.0, -5.0, 8.6, 16.4, 11.4, M["wehr_stone"], 2.8)
    for cu in (-5.35, +10.95):
        for cv in (-5.65, +5.65):
            lbox(cu, cv, 0.8, 8.6, 0.72, 0.72, M["ashlar_gr"], 2.0)
    add_hip_roof(ab, lpt(+2.8, 0.0, 0.0), lu, lv, 17.6, 12.6, 8.6, 14.2, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (+1.2, +7.2):
            lbox(wu, sv_s * 5.76, 2.0, 7.0, 1.85, 0.24, M["ashlar_gr"], 1.6)
            lbox(wu, sv_s * 5.83, 2.25, 6.75, 1.45, 0.16, M["glass"], 1.4)
            lbox(wu, sv_s * 5.89, 2.25, 6.75, 0.11, 0.08, M["frame_w"], 1.0)
            for zh in (3.4, 4.5, 5.6):
                lbox(wu, sv_s * 5.89, zh, zh + 0.09, 1.45, 0.08, M["frame_w"], 1.0)
        # Wooden portal & upper round-arched window on nave west bay (ref_laudenbach_c0.jpg!)
        lbox(-3.6, sv_s * 5.76, 0.90, 3.6, 1.65, 0.26, M["ashlar_gr"], 1.6)
        lbox(-3.6, sv_s * 5.84, 0.95, 3.35, 1.20, 0.16, M["oak_red"], 1.4)
        lbox(-3.6, sv_s * 5.76, 4.8, 6.6, 1.35, 0.22, M["ashlar_gr"], 1.4)
        lbox(-3.6, sv_s * 5.83, 5.0, 6.4, 1.00, 0.14, M["glass"], 1.2)

    # ICONIC TWO-TIER STEPPED GREY-SLATE WEST BELFRY (-7.6m, stone base -> lower slate tier -> upper slate tier w/ crimson eaves!)
    lt = lpt(-7.6, 0.0, 0.0)
    lbox(-7.6, 0.0, -5.0, 8.6, 7.2, 9.6, M["wehr_stone"], 2.8)
    for sv_s in (-1.0, 1.0):
        lbox(-7.6, sv_s * 4.86, 2.6, 5.4, 1.15, 0.22, M["ashlar_gr"], 1.4)
        lbox(-7.6, sv_s * 4.92, 2.8, 5.2, 0.85, 0.14, M["glass_lt"], 1.2)
    # Tier 1 light-grey slate box (8.6..12.4m) + drip skirt -> Tier 2 stepped slate box (12.4..16.2m) w/ crimson top trim & gold clock!
    lbox(-7.6, 0.0, 8.6, 12.4, 7.6, 10.0, M["slate_lt"], 2.4)
    lbox(-7.6, 0.0, 12.2, 12.55, 8.3, 10.6, M["slate"], 2.2)
    lbox(-7.6, 0.0, 12.4, 16.2, 6.8, 8.8, M["slate_lt"], 2.4)
    lbox(-7.6, 0.0, 16.05, 16.35, 7.2, 9.2, M["crimson"], 2.0)       # Signature crimson-red painted cornice band (ref_laudenbach_c0.jpg!)
    for fd, dist in [(-lv, 4.46), (+lv, 4.46)]:
        add_w87_sign(ab, lt + fd * dist + Z_UP * 14.3, fd, 1.85, 1.85, "clock_black", M["atlas"], M["slate"], 0.10)
    for fd, dist in [(lu, 3.46), (-lu, 3.46)]:
        add_uv_box(ab, lt + fd * dist + Z_UP * 14.3, Vector((0.22, 1.45, 1.65)), math.atan2(fd.y, fd.x), M["dark"], 1.4)
    # Concave Dark-Slate Baroque Cupola -> Octagonal Louvered Lantern w/ Crimson Cornice -> Curved Cap & Weathervane!
    add_uv_cyl(ab, lt + Z_UP * 16.2, lt + Z_UP * 18.8, 4.10, 1.95, 8, M["slate"], 2.4)
    add_uv_cyl(ab, lt + Z_UP * 18.6, lt + Z_UP * 21.8, 1.95, 1.95, 8, M["slate"], 2.4)
    for k in range(8):
        ang = lyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, lt + fd * 1.88 + Z_UP * 20.3, Vector((0.18, 0.72, 1.40)), ang, M["dark"], 1.2)
    add_uv_cyl(ab, lt + Z_UP * 21.65, lt + Z_UP * 21.95, 2.15, 2.15, 8, M["crimson"], 2.0)  # Upper crimson trim band!
    add_uv_cyl(ab, lt + Z_UP * 21.9, lt + Z_UP * 24.4, 2.10, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(lt + Z_UP * 24.2, lt + Z_UP * 27.2, 0.07, 0.03, 6, M["gold"])

    add_w87_sign(ab, lpt(+2.8, -5.94, 1.25), -lv, 4.4, 1.08, "laudenbach_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w87_sign(ab, lpt(+2.8, +5.94, 1.25), +lv, 4.4, 1.08, "laudenbach_kir", M["atlas"], M["oak_dk"], 0.10)
    add_verge_sign(ab, fr, 28979.0, 1905.0, "laudenbach_sign", M["atlas"], M["galv"])

    hero_fw_ld = [
        (28939.2, 2040.1, 19.5,  8.8, +116.9, 9.0, 3.6, M["oak_dk"],  M["white"]),
        (28903.8, 2003.0, 19.5, 10.2,  +10.6, 9.2, 3.9, M["oak_red"], M["cream"]),
        (28877.5, 2013.8, 14.4, 10.8, -128.4, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (28962.3, 2028.3, 19.5, 10.6, -132.1, 8.6, 3.6, M["oak_red"], M["white"]),
        (28868.2, 2077.8, 13.5, 10.2, +145.9, 9.2, 4.1, M["oak_dk"],  M["cream"]),
        (28856.6, 2028.0, 19.5, 10.0,  -51.0, 9.1, 4.4, M["oak_red"], M["white"]),
        (28946.2, 1992.6, 17.1,  8.8, -124.7, 7.3, 3.6, M["oak_dk"],  M["ochre"]),
        (28863.5, 2134.1, 17.8,  9.1, -127.6, 9.2, 3.8, M["oak_red"], M["cream"]),
        (28808.0, 2033.9, 19.5,  8.9, -135.2, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (28846.1, 2125.5, 13.5, 11.6,  -30.6, 8.4, 3.7, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ld:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (28660.0 <= bcx <= 29020.0 and 1880.0 <= bcz <= 2200.0):
            continue
        if math.hypot(bcx - LCX, bcz - LCZ) < 25.0 or math.hypot(bcx - 28979.0, bcz - 1905.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ld):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[LDB] Built 1:1 Ev. Kirche Laudenbach (Circular Ringmauer + 2-Tier Slate Belfry) + 10 Fachwerk + {built} homes", flush=True)
    return export_w87_glb(ab, mats, "Grossalmerode_Laudenbach_Kirche", "grossalmerode_laudenbach_kirche")


# ==============================================================================
# SECTOR 4: bebra_solz_trott_kirche.glb (radius: 2000) -- DUAL 1:1 HEROES!
# ==============================================================================
def build_solz(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_solz_trott_kirche"], tg4)
    mats, M = build_w87_mats("SLZ")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # HERO A: 1:1 EV. KIRCHE SOLZ @ exact HVBG (33750.6, 27188.8, yaw_b=+18.9deg!)
    # Matches ref_solz_c0.jpg 1:1:
    #   - Elevated quarry-stone retaining terrace w/ wrought-iron safety fence around perimeter
    #   - Soaring slender square honey-sandstone/rubble tower w/ round-arched base portal, stacked windows,
    #     twin arched red-shuttered belfry louvers, octagonal dark-slate clock drum & bulbous Baroque dome!
    #   - Attached stone hall nave w/ steep dark-slate roof!
    # ------------------------------------------------------------------
    KCX, KCZ = 33750.6, 27188.8
    KY = max(tg4.height_at(KCX + dx, KCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    kyw = math.radians(+18.9)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Tall quarry-stone retaining terrace + top safety rail (ref_solz_c0.jpg!)
    kbox(0.0, 0.0, -5.5, 2.2, 27.0, 16.5, M["wehr_stone"], 2.8)
    kbox(0.0, 0.0, 2.15, 2.32, 26.6, 16.1, M["pave"], 4.4)
    # Iron safety railing top rail & posts along south & east terrace edges
    kbox(0.0, -8.15, 3.25, 3.35, 26.8, 0.10, M["galv"], 1.4)
    kbox(+13.4, 0.0, 3.25, 3.35, 0.10, 16.4, M["galv"], 1.4)
    for pu in range(-12, 14, 3):
        kbox(pu, -8.15, 2.25, 3.35, 0.08, 0.08, M["galv"], 1.0)
    for pv in range(-7, 9, 3):
        kbox(+13.4, pv, 2.25, 3.35, 0.08, 0.08, M["galv"], 1.0)

    # Stone Hall Nave (-3.2m, 15.2 x 10.4m, steep dark-slate gable roof!)
    kbox(-3.2, 0.0, 2.2, 9.6, 15.2, 10.4, M["wehr_stone"], 2.8)
    add_gable_roof(ab, kpt(-3.2, 0.0, 0.0), ku, kv, 16.2, 11.4, 9.6, 16.2, M["slate"], M["wehr_stone"], uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-7.2, -3.2, +0.8):
            kbox(wu, sv_s * 5.26, 3.8, 8.2, 1.55, 0.24, M["sand"], 1.6)
            kbox(wu, sv_s * 5.32, 4.05, 7.95, 1.15, 0.16, M["glass_lt"], 1.4)

    # SOARING SLENDER SQUARE SANDSTONE/RUBBLE TOWER (+7.8m, 6.6 x 6.6m, z=2.2..19.2m) -> OCTAGONAL SLATE DRUM & BULBOUS DOME!
    kt = kpt(+7.8, 0.0, 0.0)
    kbox(+7.8, 0.0, 2.2, 19.2, 6.6, 6.6, M["wehr_stone"], 2.8)
    kbox(+7.8, 0.0, 19.0, 19.4, 7.3, 7.3, M["sand"], 2.2)
    # Round-arched tower base portal (+ku), stacked windows & twin crimson-shuttered upper belfry openings (ref_solz_c0.jpg!)
    kbox(+11.16, 0.0, 2.25, 5.2, 0.28, 1.75, M["sand"], 1.6)
    kbox(+11.24, 0.0, 2.30, 4.9, 0.18, 1.25, M["dark"], 1.4)
    for fd in (ku, -kv, +kv):
        rv_l = Z_UP.cross(fd).normalized()
        ang = math.atan2(fd.y, fd.x)
        for sl in (-0.65, +0.65):
            add_uv_box(ab, kt + fd * 3.36 + rv_l * sl + Z_UP * 16.8, Vector((0.24, 0.85, 1.95)), ang, M["sand"], 1.4)
            add_uv_box(ab, kt + fd * 3.42 + rv_l * sl + Z_UP * 16.8, Vector((0.16, 0.56, 1.62)), ang, M["crimson"], 1.2)
        for zw in (7.4, 11.0, 14.0):
            if fd != ku:
                add_uv_box(ab, kt + fd * 3.36 + Z_UP * zw, Vector((0.22, 0.90, 1.15)), ang, M["dark"], 1.2)
    # Octagonal Dark-Slate Clock Drum (19.2..23.2m) + Bulbous Baroque Slate Dome (23.1..27.0m) + Copper Orb!
    add_uv_cyl(ab, kt + Z_UP * 19.2, kt + Z_UP * 23.2, 3.05, 3.05, 8, M["slate"], 2.4)
    for k in range(8):
        ang = kyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k % 2 == 0:
            add_w87_sign(ab, kt + fd * 2.94 + Z_UP * 21.2, fd, 1.50, 1.50, "clock_slate", M["atlas"], M["slate"], 0.10)
        else:
            add_uv_box(ab, kt + fd * 2.92 + Z_UP * 21.3, Vector((0.18, 0.36, 1.15)), ang, M["dark"], 1.2)
    add_uv_cyl(ab, kt + Z_UP * 23.1, kt + Z_UP * 24.8, 3.25, 2.75, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 24.7, kt + Z_UP * 26.8, 2.75, 0.45, 8, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 26.7, kt + Z_UP * 27.4, 0.48, 0.48, 8, M["copper"], 1.6)
    ab.add_cyl(kt + Z_UP * 27.3, kt + Z_UP * 29.8, 0.07, 0.03, 6, M["gold"])

    add_w87_sign(ab, kpt(+7.8, -8.35, 1.20), -kv, 4.2, 1.05, "solz_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w87_sign(ab, kpt(-3.2, -5.42, 3.10), -kv, 4.2, 1.05, "solz_kir", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # HERO B: 1:1 BAROQUE HERRENHAUS VON TROTT ZU SOLZ @ (33792.7, 27144.9, yaw_b=-70.1deg!)
    # Matches ref_herrenhaus_trott.jpg 1:1:
    #   - Golden-yellow Baroque stucco manor (28.0 x 13.0m) w/ crisp white rusticated corner quoins & pilasters
    #   - 9-bay multi-pane white French windows + dark oak main portal w/ sandstone coat-of-arms cartouche
    #   - Raised stone Freitreppe terrace w/ white balustrade piers + green rose/vine trellis across lower facade!
    #   - Two-tier Mansarddach: steep red-terracotta lower mansard w/ 9 segmental-arched white-framed dormers +
    #     dark-slate upper hip roof w/ 4 tiny arched eyebrow attic dormers!
    # ------------------------------------------------------------------
    HCX, HCZ = 33792.7, 27144.9
    HY = max(tg4.height_at(HCX + dx, HCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-12.0, 0.0, 12.0)) - 0.15
    hyw = math.radians(-70.1)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Paved manor Ehrenhof courtyard & Freitreppe stone entry porch w/ white balustrade piers!
    hbox(0.0, -7.5, -4.5, 0.55, 34.0, 22.0, M["pave"], 4.6)
    hbox(0.0, -7.5, 0.50, 1.35, 9.2, 2.8, M["sand"], 2.4)
    for bp in (-4.2, -1.6, +1.6, +4.2):
        hbox(bp, -8.8, 1.30, 2.35, 0.55, 0.55, M["white"], 1.6)
    hbox(0.0, -9.4, 0.55, 0.95, 4.0, 1.2, M["sand"], 2.0)

    # Main Golden-Yellow Baroque Stucco Manor Body (28.0 x 13.0m, -4.5..9.0m)
    hbox(0.0, 0.0, -4.5, 1.35, 28.4, 13.4, M["wehr_stone"], 3.0)
    hbox(0.0, 0.0, 1.35, 9.0, 28.0, 13.0, M["baroque_ylw"], 3.4)
    hbox(0.0, 0.0, 8.85, 9.25, 29.0, 14.0, M["ashlar_gr"], 2.2)      # Crisp grey-white Baroque cornice!
    # White Rusticated Corner Quoins & Central Risalit Pilasters (ref_herrenhaus_trott.jpg!)
    for sv_s in (-1.0, 1.0):
        for pu in (-13.7, -4.4, +4.4, +13.7):
            hbox(pu, sv_s * 6.56, 1.35, 8.95, 0.85, 0.28, M["white"], 2.0)
        # 9-bay white multi-pane French windows on BOTH floors + central dark-oak portal w/ sandstone crest!
        for bay in range(-4, 5):
            bu_w = bay * 2.85
            # Upper floor (z=5.3..7.9m)
            hbox(bu_w, sv_s * 6.56, 5.3, 7.9, 1.48, 0.22, M["white"], 1.4)
            hbox(bu_w, sv_s * 6.62, 5.48, 7.72, 1.15, 0.14, M["glass_lt"], 1.4)
            hbox(bu_w, sv_s * 6.67, 5.48, 7.72, 0.10, 0.08, M["frame_w"], 1.0)
            hbox(bu_w, sv_s * 6.67, 6.55, 6.65, 1.15, 0.08, M["frame_w"], 1.0)
            # Ground floor (z=1.7..4.3m; bay=0 is main dark-oak portal w/ sandstone coat-of-arms!)
            if bay == 0 and sv_s < 0:
                hbox(0.0, -6.58, 1.35, 4.45, 2.05, 0.30, M["ashlar_gr"], 1.6)
                hbox(0.0, -6.66, 1.40, 4.15, 1.55, 0.18, M["oak_dk"], 1.4)
                hbox(0.0, -6.68, 4.45, 5.20, 1.85, 0.26, M["ashlar_gr"], 1.4)  # Sandstone Allianzwappen cartouche!
            else:
                hbox(bu_w, sv_s * 6.56, 1.7, 4.3, 1.48, 0.22, M["white"], 1.4)
                hbox(bu_w, sv_s * 6.62, 1.88, 4.12, 1.15, 0.14, M["glass_lt"], 1.4)
                hbox(bu_w, sv_s * 6.67, 1.88, 4.12, 0.10, 0.08, M["frame_w"], 1.0)
                hbox(bu_w, sv_s * 6.67, 2.95, 3.05, 1.15, 0.08, M["frame_w"], 1.0)
        # Delicate dark-iron horizontal vine trellis wires across sunny yellow lower wall (ref_herrenhaus_trott.jpg!)
        if sv_s < 0:
            for vu in (-9.2, +9.2):
                for zt in (2.2, 3.1, 4.0, 4.8):
                    hbox(vu, -6.62, zt, zt + 0.06, 7.6, 0.06, M["dark"], 1.2)
                for pu_t in (-3.6, -1.2, +1.2, +3.6):
                    hbox(vu + pu_t, -6.62, 1.5, 4.9, 0.06, 0.06, M["dark"], 1.2)

    # TWO-TIER MANSARDDACH: steep red-terracotta lower mansard (9.2..12.6m) + dark-slate upper hip (12.5..15.2m)!
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 29.4, 14.4, 9.2, 12.8, M["roof_red"], ridge_ratio=0.78, uv_s=3.0)
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 24.4, 9.6, 12.5, 15.2, M["slate"], ridge_ratio=0.72, uv_s=2.8)
    # 9 Segmental-Arched White-Trimmed Mansard Dormers on BOTH long faces + 4 Tiny Eyebrow Attic Dormers!
    for sv_s in (-1.0, 1.0):
        for bay in range(-4, 5):
            bu_w = bay * 2.85
            hbox(bu_w, sv_s * 5.65, 9.45, 12.1, 1.85, 2.1, M["white"], 1.8)
            hbox(bu_w, sv_s * 6.72, 9.75, 11.75, 1.25, 0.16, M["glass_lt"], 1.4)
            hbox(bu_w, sv_s * 6.76, 9.75, 11.75, 0.09, 0.08, M["frame_w"], 1.0)
            hbox(bu_w, sv_s * 5.65, 12.05, 12.40, 2.15, 2.35, M["ashlar_gr"], 1.8)
        for eu in (-8.4, -2.8, +2.8, +8.4):
            hbox(eu, sv_s * 3.15, 13.0, 14.1, 1.05, 1.35, M["slate_lt"], 1.4)
            hbox(eu, sv_s * 3.85, 13.2, 13.9, 0.65, 0.14, M["glass_lt"], 1.2)
    # Twin stone roof chimneys
    for chu in (-6.5, +6.5):
        hbox(chu, 0.0, 14.0, 16.4, 1.05, 1.05, M["ashlar_gr"], 1.8)

    add_w87_sign(ab, hpt(0.0, -9.6, 1.65), -hv, 4.4, 1.08, "herrenhaus_solz", M["atlas"], M["oak_red"], 0.10, double_sided=True)
    add_verge_sign(ab, fr, 33871.0, 27215.0, "solz_sign", M["atlas"], M["galv"])

    hero_fw_sz = [
        (33787.4, 27194.5, 13.5,  9.2,  +19.5, 9.1, 4.0, M["oak_dk"],  M["white"]),
        (33817.1, 27209.7, 13.5,  9.2,  +36.7, 6.8, 3.6, M["oak_red"], M["cream"]),
        (33707.2, 27249.3, 13.5, 11.4,  +78.6, 8.9, 3.6, M["oak_dk"],  M["ochre"]),
        (33736.6, 27098.6, 13.5,  8.8, +124.9, 8.4, 3.6, M["oak_red"], M["white"]),
        (33669.0, 27121.6, 18.7,  9.4,  +67.6, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (33853.0, 27152.8, 19.5,  9.4,  +40.6, 9.2, 3.6, M["oak_red"], M["white"]),
        (33696.5, 27092.4, 14.7,  9.7, +128.0, 9.2, 3.7, M["oak_dk"],  M["ochre"]),
        (33775.8, 27299.2, 17.3,  9.2,  -58.2, 8.7, 3.8, M["oak_red"], M["cream"]),
        (33650.6, 27112.2, 19.5, 11.6,  +49.3, 8.8, 3.7, M["oak_dk"],  M["white"]),
        (33628.2, 27139.7, 13.5, 10.7, +130.1, 8.7, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sz:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (33600.0 <= bcx <= 33960.0 and 27010.0 <= bcz <= 27340.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 23.0 or math.hypot(bcx - HCX, bcz - HCZ) < 28.0:
            continue
        if math.hypot(bcx - 33871.0, bcz - 27215.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_sz):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SLZ] Built 1:1 Ev. Kirche Solz + 1:1 Baroque Herrenhaus Trott zu Solz + L 3251 + 10 Fachwerk + {built} homes", flush=True)
    return export_w87_glb(ab, mats, "Bebra_Solz_Trott_Kirche", "bebra_solz_trott_kirche")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave87_scene_data.json"), "r", encoding="utf-8"))
    results = {}
    if only is None or "braunau" in only:
        tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_braunau.json"))
        results["bad_wildungen_braunau_kirche"] = build_braunau(scene["braunau"], tg1)
    if only is None or "meimbressen" in only:
        tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_meimbressen.json"))
        results["calden_meimbressen_kirche"] = build_meimbressen(scene["meimbressen"], tg2)
    if only is None or "laudenbach" in only:
        tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_laudenbach.json"))
        results["grossalmerode_laudenbach_kirche"] = build_laudenbach(scene["laudenbach"], tg3)
    if only is None or "solz" in only:
        tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_solz.json"))
        results["bebra_solz_trott_kirche"] = build_solz(scene["solz"], tg4)

    print("\n=== WAVE 87 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

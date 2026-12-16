#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 81 --
4 Uncovered North Hesse Heritage Mega-Tiles (3.2-6.1 km clear of all 384 landmarks!):
  1. burgwald_birkenbringhausen_kirche.glb (radius: 2000)
       (1:1 1460/1934 Ev.-Luth. Wehrkirche Birkenbringhausen matching ref_birkenbringhausen_c1.jpg:
        red-sandstone Ringmauer, fortified east choir tower w/ arrow slits & Gothic lancets,
        white/slate upper belfry w/ triple louvers, Walmdach hip roof + square Dachreiter & spire,
        1934 Karl Rumpf red-sandstone nave + B 252 sign + 10 Fachwerk + HVBG village!)
  2. frankenberg_geismar_martinskirche.glb (radius: 2000)
       (1:1 Ev. Martinskirche Geismar matching ref_geismar_c1.jpg:
        coursed red Buntsandstein hall church w/ iconic two-tier precast concrete Betonglaswand
        waffle-grid window wall, round-arched side windows, red Buntsandstein tower w/ octagonal
        dark-slate louver cupola & concave ogee spire + B 253 sign + 10 Fachwerk + HVBG village!)
  3. sontra_ulfen_johanniskirche.glb (radius: 2000)
       (1:1 Ev. St.-Johannes-Kirche Ulfen matching ref_ulfen_c0.jpg:
        fortified medieval limestone west tower w/ square white clock & iconic overhanging
        crimson-red 3D Fachwerk belfry under terracotta Krueppelwalmdach, cream Baroque nave w/
        twin crimson portal doors, 3 tall arched grid windows, war memorial & flowerbed + B 27/B 400!)
  4. soehrewald_eiterhagen_kirche.glb (radius: 1900)
       (1:1 1745 Romanesque-Baroque Ev. Kirche Eiterhagen by Giovanni Ghezzy:
        elevated hilltop Ringmauer, windowless Romanesque Wehrturm west tower w/ stepped mansard-hip
        & octagonal slate Dachreiter spire, 1745 baroque plaster/sandstone & Fachwerk-gabled nave + L 3228!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave81_v300"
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
    "burgwald_birkenbringhausen_kirche":  (-46750.00,  25700.00),
    "frankenberg_geismar_martinskirche":  (-37800.00,  19940.00),
    "sontra_ulfen_johanniskirche":        ( 43220.00,  22740.00),
    "soehrewald_eiterhagen_kirche":       ( 13325.00,   6900.00),
}

# Signage Atlas UV Table (w81_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W81_UV = {
    "birken_kir":       (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "geismar_kir":      (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "ulfen_kir":        (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "eiter_kir":        (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":      (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "b252_birken":      (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "b253_geismar":     (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "b27_ulfen":        (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "l3228_eiterhagen": (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w81_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W81_UV[key]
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
    add_w81_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_diag_beam(ab, p0: Vector, p1: Vector, thickness: float, mat: int):
    """Add a 3D diagonal Fachwerk timber brace between p0 and p1."""
    d = p1 - p0
    L = d.length
    if L < 1e-3:
        return
    u = d / L
    ref = Z_UP if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    v = u.cross(ref).normalized()
    w = u.cross(v).normalized()
    ht = thickness * 0.5
    c0 = [p0 - v*ht - w*ht, p0 + v*ht - w*ht, p0 + v*ht + w*ht, p0 - v*ht + w*ht]
    c1 = [p1 - v*ht - w*ht, p1 + v*ht - w*ht, p1 + v*ht + w*ht, p1 - v*ht + w*ht]
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(c0[i], c0[j], c1[j], c1[i], uvs, mat)
    ab.add_quad(c0[3], c0[2], c0[1], c0[0], uvs, mat)
    ab.add_quad(c1[0], c1[1], c1[2], c1[3], uvs, mat)


def build_w81_mats(tag="W81", include_waffle=False):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w81_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    if include_waffle:
        add("waffle",  make_pbr_mat(f"{tag}_Waffle",     os.path.join(TEX_DIR, "w81_geismar_waffle.png"), rough_val=0.42, spec=0.44))

    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
    add("ashlar_gr",   make_solid_mat(f"{tag}_AshlarGr",   (0.66, 0.66, 0.63), roughness=0.78, spec=0.20))
    add("hedge_grn",   make_solid_mat(f"{tag}_HedgeGrn",   (0.18, 0.36, 0.14), roughness=0.88, spec=0.12))
    add("flower_red",  make_solid_mat(f"{tag}_FlowerRed",  (0.76, 0.12, 0.12), roughness=0.78, spec=0.16))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.54, 0.12, 0.10), roughness=0.72, spec=0.18))
    add("door_red",    make_solid_mat(f"{tag}_DoorRed",    (0.62, 0.18, 0.18), roughness=0.62, spec=0.24))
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


def export_w81_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W81] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: burgwald_birkenbringhausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_birkenbringhausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["burgwald_birkenbringhausen_kirche"], tg1)
    mats, M = build_w81_mats("BKH")
    ab = ArchBuilder()

    # 1:1 1460/80 WEHRKIRCHE & 1934 KARL RUMPF EV.-LUTH. KIRCHE BIRKENBRINGHAUSEN
    # Exact HVBG (-46751.3, 25678.7, L=30.5, W=15.7, tot=30.0m, yaw_b=+6.2deg!)
    # Matches ref_birkenbringhausen_c1.jpg:
    #   - Elevated red-sandstone Ringmauer Kirchhof wall w/ iron gate & clipped hedge border
    #   - 1460/80 Gothic fortified east choir tower (bunt_sand + corner quoins + arrow slits + lancets)
    #   - 1934 white/slate clad upper belfry w/ 3 vertical dark sound louvers per face!
    #   - Steep dark-slate pyramidal hip roof (Walmdach) -> square slate Dachreiter lantern w/ louvers -> spire!
    #   - 1934 red-sandstone ashlar nave w/ 3 tall white-grid mullioned windows & dark-slate pitched roof!
    KCX, KCZ = -46751.3, 25678.7
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-14.0, 0.0, 14.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    kyw = math.radians(+6.2)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Terraced Kirchhof plateau + red Buntsandstein Ringmauer retaining wall + clipped hedge rim!
    kbox(0.0, 0.0, -5.5, 0.80, 33.0, 21.0, M["pave"], 4.4)
    kbox(0.0, 0.0, 0.72, 1.05, 29.5, 17.5, M["hedge_grn"], 3.6)
    kbox(0.0, -10.5, -5.5, 1.65, 33.4, 0.75, M["bunt_sand"], 2.8)   # South street Ringmauer
    kbox(0.0, -10.5, 1.62, 1.84, 33.6, 0.90, M["sand"], 2.2)        # Dressed stone coping
    kbox(+16.6, 0.0, -5.5, 1.65, 0.75, 21.4, M["bunt_sand"], 2.8)   # East Ringmauer
    kbox(-16.6, 0.0, -5.5, 1.65, 0.75, 21.4, M["bunt_sand"], 2.8)   # West Ringmauer
    kbox(0.0, +10.5, -5.5, 1.65, 33.4, 0.75, M["bunt_sand"], 2.8)   # North Ringmauer
    # Iron gate frame in south Ringmauer (ref_birkenbringhausen_c1.jpg!)
    kbox(-1.5, -10.92, 0.2, 1.60, 2.2, 0.16, M["dark"], 1.4)
    kbox(-1.5, -10.98, 0.35, 1.45, 1.85, 0.10, M["frame_w"], 1.2)

    # 1934 Karl Rumpf Red-Sandstone Ashlar Nave (-4.2m, 18.0 x 11.8m, dark-slate pitched roof!)
    kbox(-4.2, 0.0, -5.0, 9.2, 18.0, 11.8, M["bunt_sand"], 3.0)
    for cu in (-13.1, +4.7):
        for cv in (-5.85, +5.85):
            kbox(cu, cv, 0.8, 9.2, 0.65, 0.65, M["sand"], 2.0)
    add_gable_roof(ab, kpt(-4.2, 0.0, 0.0), ku, kv, 19.0, 12.8, 9.2, 16.0, M["slate"], M["bunt_sand"], uv_s=3.0)
    # 3 Tall White-Grid Mullioned Church Windows on South & North flanks (ref_birkenbringhausen_c1.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-9.6, -4.6, +0.4):
            kbox(wu, sv_s * 5.95, 2.2, 7.6, 1.75, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 6.02, 2.45, 7.35, 1.35, 0.16, M["glass_lt"], 1.4)
            kbox(wu, sv_s * 6.08, 2.45, 7.35, 0.12, 0.08, M["frame_w"], 1.0)
            for zh in (3.6, 4.9, 6.2):
                kbox(wu, sv_s * 6.08, zh, zh + 0.10, 1.35, 0.08, M["frame_w"], 1.0)
    # West roof chimney (visible in ref_birkenbringhausen_c1.jpg!)
    kbox(-11.2, 0.0, 13.5, 16.9, 0.95, 0.95, M["bunt_sand"], 1.8)

    # 1460/80 FORTIFIED GOTHIC CHOIR TOWER (+8.8m, 8.2 x 9.0m -> white/slate upper belfry -> Walmdach -> Dachreiter -> Spire!)
    kt = kpt(+8.8, 0.0, 0.0)
    kbox(+8.8, 0.0, -5.0, 13.8, 8.2, 9.0, M["bunt_sand"], 2.8)
    for cu in (-4.05, +4.05):
        for cv in (-4.45, +4.45):
            kbox(+8.8 + cu, cv, 0.8, 13.8, 0.72, 0.72, M["sand"], 2.0)
    # Medieval arrow slits (Schiessscharten) & pointed Gothic choir lancets
    for sv_s in (-1.0, 1.0):
        kbox(+8.8, sv_s * 4.56, 9.5, 11.2, 0.36, 0.22, M["dark"], 1.2)
        kbox(+8.8, sv_s * 4.56, 2.5, 6.8, 1.45, 0.28, M["sand"], 1.6)
        kbox(+8.8, sv_s * 4.62, 2.75, 6.55, 1.05, 0.18, M["dark"], 1.4)
    kbox(+12.96, 0.0, 9.5, 11.2, 0.22, 0.36, M["dark"], 1.2)
    kbox(+12.96, 0.0, 2.5, 6.8, 0.28, 1.45, M["sand"], 1.6)
    kbox(+13.02, 0.0, 2.75, 6.55, 0.18, 1.05, M["dark"], 1.4)

    # Distinctive 1934 Upper Belfry (13.8..18.2m): bright WHITE south/west panels & dark SLATE east/north (ref_birkenbringhausen_c1.jpg!)
    kbox(+8.8, 0.0, 13.8, 18.2, 8.5, 9.3, M["slate"], 2.6)
    kbox(+8.8, -4.62, 13.85, 18.15, 8.4, 0.22, M["white"], 2.4)     # Iconic white south belfry cladding!
    kbox(+4.58, 0.0, 13.85, 18.15, 0.22, 9.2, M["white"], 2.4)      # White west belfry cladding!
    # Triple dark vertical sound louvers on all 4 belfry faces!
    for fd, dist in [(ku, 4.32), (-ku, 4.32), (kv, 4.72), (-kv, 4.72)]:
        rv_l = Z_UP.cross(fd).normalized()
        for sl in (-0.82, 0.0, +0.82):
            add_uv_box(ab, kt + fd * dist + rv_l * sl + Z_UP * 16.0, Vector((0.22, 0.42, 1.85)),
                       math.atan2(fd.y, fd.x), M["dark"], 1.4)
    # Steep Dark-Slate Pyramidal Hip Roof (Walmdach 18.2..23.2m) -> Square Dachreiter Lantern -> Spire!
    add_hip_roof(ab, kt, ku, kv, 9.1, 9.9, 18.2, 23.4, M["slate"], ridge_ratio=0.34, uv_s=2.6)
    kbox(+8.8, 0.0, 21.0, 25.4, 3.2, 3.2, M["slate"], 2.2)          # Square dark-slate Dachreiter embedded deep in Walmdach!
    for fd in (ku, -ku, kv, -kv):
        rv_l = Z_UP.cross(fd).normalized()
        for sl in (-0.52, 0.0, +0.52):
            add_uv_box(ab, kt + fd * 1.70 + rv_l * sl + Z_UP * 24.0, Vector((0.18, 0.28, 1.15)),
                       math.atan2(fd.y, fd.x), M["dark"], 1.2)
    add_uv_cyl(ab, kt + Z_UP * 25.2, kt + Z_UP * 32.8, 2.15, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(kt + Z_UP * 32.6, kt + Z_UP * 35.8, 0.07, 0.03, 6, M["gold"])

    add_w81_sign(ab, kpt(-4.2, -10.95, 1.10), -kv, 4.4, 1.08, "birken_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w81_sign(ab, kpt(-4.2, +6.06, 1.80), +kv, 4.4, 1.08, "birken_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge B 252 sign (-46873.0, 25627.0)
    add_verge_sign(ab, fr, -46873.0, 25627.0, "b252_birken", M["atlas"], M["galv"])

    hero_fw_bk = [
        (-46719.1, 25685.7, 13.5, 11.6,   -0.0, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (-46785.0, 25676.7, 18.9,  9.3, -163.5, 8.7, 3.6, M["oak_red"], M["cream"]),
        (-46746.8, 25714.2, 19.1, 11.6,  +93.6, 7.5, 3.6, M["oak_dk"],  M["ochre"]),
        (-46715.7, 25654.1, 14.9, 11.0,  -13.3, 9.2, 3.6, M["oak_red"], M["white"]),
        (-46747.4, 25603.0, 17.4,  9.3,  +17.4, 6.8, 3.6, M["oak_dk"],  M["cream"]),
        (-46678.8, 25734.1, 15.2,  8.8, +101.1, 9.2, 3.6, M["oak_red"], M["white"]),
        (-46828.6, 25629.0, 17.5, 11.6,  -16.9, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-46849.9, 25654.2, 19.5, 11.6,  -53.3, 8.2, 3.6, M["oak_red"], M["cream"]),
        (-46653.0, 25647.8, 13.5, 10.4,   -5.1, 8.5, 3.6, M["oak_dk"],  M["white"]),
        (-46724.1, 25573.8, 14.8, 10.7,   -5.5, 9.2, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bk:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-46910.0 <= bcx <= -46580.0 and 25530.0 <= bcz <= 25860.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - (-46873.0), bcz - 25627.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_bk):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BKH] Built 1:1 1460/1934 Wehrkirche Birkenbringhausen + B 252 + 10 Fachwerk + {built} homes", flush=True)
    return export_w81_glb(ab, mats, "Burgwald_Birkenbringhausen_Kirche", "burgwald_birkenbringhausen_kirche")


# ==============================================================================
# SECTOR 2: frankenberg_geismar_martinskirche.glb (radius: 2000)
# ==============================================================================
def build_geismar(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frankenberg_geismar_martinskirche"], tg2)
    mats, M = build_w81_mats("GSM", include_waffle=True)
    ab = ArchBuilder()

    # 1:1 EV. MARTINSKIRCHE GEISMAR (FRANKENBERG) @ exact HVBG (-37816.9, 19959.6, L=22.4, W=21.1, tot=27.2m!)
    # Matches ref_geismar_c1.jpg 1:1:
    #   - Mossy sandstone Kirchhof retaining wall around perimeter
    #   - Coursed red Buntsandstein hall church w/ red sandstone corner quoins
    #   - West facade (-gu): 3 tall round-arched windows w/ pale sandstone arch heads & white cross mullions
    #   - South wide facade (-gv): ICONIC two-tier precast concrete waffle-grid stained-glass wall (Betonglaswand!)
    #     w/ 3D concrete structural divider beam, vertical pilasters & waffle-cell stained glass!
    #   - Red Buntsandstein East/NE Bell Tower -> Octagonal Dark-Slate Belfry Cupola w/ dark louvers ->
    #     graceful concave-curved ogee slate spire + golden weathervane!
    MCX, MCZ = -37816.9, 19959.6
    MY = max(tg2.height_at(MCX + dx, MCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-10.0, 0.0, 10.0)) - 0.15
    myw = math.radians(+0.5)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # Mossy dressed stone Kirchhof terrace & perimeter wall (ref_geismar_c1.jpg!)
    mbox(0.0, 0.0, -5.0, 0.85, 30.0, 26.0, M["pave"], 4.4)
    mbox(0.0, -12.9, -5.0, 1.95, 30.4, 0.72, M["wehr_stone"], 2.8)
    mbox(-14.9, 0.0, -5.0, 1.95, 0.72, 26.4, M["wehr_stone"], 2.8)
    mbox(+14.9, 0.0, -5.0, 1.95, 0.72, 26.4, M["wehr_stone"], 2.8)
    mbox(0.0, +12.9, -5.0, 1.95, 30.4, 0.72, M["wehr_stone"], 2.8)

    # Coursed Red Buntsandstein Hall Church (-1.8, 0.0, 18.4 x 16.0m, -5.0..10.2m)
    mbox(-1.8, 0.0, -5.0, 10.2, 18.4, 16.0, M["bunt_sand"], 3.0)
    for cu in (-10.95, +7.35):
        for cv in (-7.95, +7.95):
            mbox(cu, cv, 0.8, 10.2, 0.85, 0.85, M["sand"], 2.0)
    add_hip_roof(ab, mpt(-1.8, 0.0, 0.0), mu, mv, 19.6, 17.2, 10.2, 15.6, M["roof_red"], ridge_ratio=0.55, uv_s=3.2)

    # West Red-Sandstone Wall (-gu = -11.05): 3 tall round-arched windows w/ pale sandstone arch heads (ref_geismar_c1.jpg!)
    for wv in (-4.4, 0.0, +4.4):
        mbox(-11.05, wv, 2.2, 7.6, 0.26, 1.70, M["sand"], 1.6)
        mbox(-11.12, wv, 2.45, 7.25, 0.18, 1.28, M["glass_lt"], 1.4)
        mbox(-11.18, wv, 2.45, 7.25, 0.08, 0.12, M["frame_w"], 1.0)
        for zh in (3.8, 5.2, 6.5):
            mbox(-11.18, wv, zh, zh + 0.10, 0.08, 1.28, M["frame_w"], 1.0)
        # Pale semicircular stone tympanum arch head
        mbox(-11.06, wv, 7.25, 7.85, 0.24, 1.48, M["ashlar_gr"], 1.4)

    # South & North Wide Facades (-gv / +gv): ICONIC 2-TIER PRECAST CONCRETE WAFFLE-GRID BETONGLASWAND!
    for sv_s in (-1.0, 1.0):
        fy = sv_s * 8.04
        # Recessed precast concrete surround frame
        mbox(-1.8, fy, 1.2, 9.6, 15.6, 0.34, M["ashlar_gr"], 2.2)
        # Waffle-grid stained-glass quad panel (upper + lower tiers separated by concrete balcony beam!)
        fn = mv * sv_s
        rv = Z_UP.cross(fn).normalized()
        for (z0_t, z1_t, u_rep, v_rep) in [(1.5, 4.7, 3.0, 1.0), (5.3, 9.3, 3.0, 1.25)]:
            c_mid = mpt(-1.8, fy + sv_s * 0.19, 0.5 * (z0_t + z1_t))
            hw, hh = 7.45, 0.5 * (z1_t - z0_t)
            ab.add_quad(
                c_mid - rv * hw - Z_UP * hh,
                c_mid + rv * hw - Z_UP * hh,
                c_mid + rv * hw + Z_UP * hh,
                c_mid - rv * hw + Z_UP * hh,
                [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], M["waffle"],
            )
        # 3D concrete horizontal mid-transom beam + 4 vertical structural mullions across Betonglaswand!
        mbox(-1.8, fy + sv_s * 0.22, 4.7, 5.3, 15.6, 0.28, M["ashlar_gr"], 2.0)
        for pu in (-9.3, -4.3, +0.7, +5.7):
            mbox(pu, fy + sv_s * 0.22, 1.3, 9.5, 0.36, 0.28, M["ashlar_gr"], 2.0)

    # Red Buntsandstein East/NE Bell Tower (+9.2, +2.0, 6.8 x 6.8m) -> Octagonal Dark-Slate Belfry -> Concave Ogee Spire!
    mt = mpt(+9.2, +2.0, 0.0)
    mbox(+9.2, +2.0, -5.0, 18.4, 6.8, 6.8, M["bunt_sand"], 2.8)
    for cu in (-3.35, +3.35):
        for cv in (-3.35, +3.35):
            mbox(+9.2 + cu, +2.0 + cv, 0.8, 18.4, 0.70, 0.70, M["sand"], 2.0)
    mbox(+9.2, +2.0, 18.2, 18.7, 7.3, 7.3, M["sand"], 2.2)
    # Octagonal Dark-Slate Belfry Lantern (18.6..23.2m) w/ arched louvers + wide cornice + 3-stage concave ogee spire!
    add_uv_cyl(ab, mt + Z_UP * 18.6, mt + Z_UP * 23.2, 3.35, 3.35, 8, M["slate"], 2.4)
    for k in range(8):
        ang = myw + math.radians(k * 45.0 + 22.5)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, mt + fd * 3.12 + Z_UP * 21.0, Vector((0.22, 1.15, 2.15)), ang, M["dark"], 1.4)
    add_uv_cyl(ab, mt + Z_UP * 23.0, mt + Z_UP * 23.5, 3.65, 3.65, 8, M["ashlar_gr"], 2.2)
    add_uv_cyl(ab, mt + Z_UP * 23.4, mt + Z_UP * 24.9, 3.55, 1.70, 8, M["slate"], 2.4)    # Lower flaring ogee
    add_uv_cyl(ab, mt + Z_UP * 24.8, mt + Z_UP * 26.6, 1.72, 0.62, 8, M["slate"], 2.4)    # Mid concave waist
    add_uv_cyl(ab, mt + Z_UP * 26.5, mt + Z_UP * 28.4, 0.64, 0.12, 8, M["slate"], 2.4)    # Spire tip
    ab.add_cyl(mt + Z_UP * 28.2, mt + Z_UP * 31.2, 0.07, 0.03, 6, M["gold"])

    add_w81_sign(ab, mpt(-1.8, -13.30, 1.35), -mv, 4.2, 1.08, "geismar_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w81_sign(ab, mpt(-11.18, 0.0, 1.45), -mu, 4.0, 1.05, "geismar_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge B 253 sign (-37801.0, 19907.0)
    add_verge_sign(ab, fr, -37801.0, 19907.0, "b253_geismar", M["atlas"], M["galv"])

    hero_fw_gs = [
        (-37804.3, 19931.1, 15.7, 11.6,  +88.9, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (-37835.0, 19998.6, 15.9, 11.6, -159.5, 9.2, 4.4, M["oak_red"], M["cream"]),
        (-37779.7, 20010.3, 19.4, 10.4, +115.3, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (-37862.2, 20003.5, 14.7,  8.8, -126.6, 8.8, 3.6, M["oak_red"], M["white"]),
        (-37815.7, 20027.5, 19.4, 11.6,  +32.0, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (-37748.1, 19932.8, 13.5, 10.9,  +87.2, 8.1, 4.4, M["oak_red"], M["white"]),
        (-37870.3, 20027.6, 16.0,  8.8,  +16.4, 8.0, 3.6, M["oak_dk"],  M["ochre"]),
        (-37777.5, 19881.7, 16.0, 11.3, -163.2, 9.2, 3.6, M["oak_red"], M["cream"]),
        (-37735.8, 19917.8, 19.5, 11.6,   -2.8, 8.7, 4.4, M["oak_dk"],  M["white"]),
        (-37837.8, 19868.6, 14.6, 10.8,   +1.7, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_gs:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-37970.0 <= bcx <= -37630.0 and 19780.0 <= bcz <= 20100.0):
            continue
        if math.hypot(bcx - MCX, bcz - MCZ) < 25.0 or math.hypot(bcx - (-37801.0), bcz - 19907.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_gs):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[GSM] Built 1:1 Ev. Martinskirche Geismar (Betonglaswand + Ogee Spire) + B 253 + 10 Fachwerk + {built} homes", flush=True)
    return export_w81_glb(ab, mats, "Frankenberg_Geismar_Martinskirche", "frankenberg_geismar_martinskirche")


# ==============================================================================
# SECTOR 3: sontra_ulfen_johanniskirche.glb (radius: 2000)
# ==============================================================================
def build_ulfen(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["sontra_ulfen_johanniskirche"], tg3)
    mats, M = build_w81_mats("ULF")
    ab = ArchBuilder()

    # 1:1 EV. ST.-JOHANNES-KIRCHE ULFEN (SONTRA) @ exact HVBG (43224.0, 22725.3, L=24.3, W=8.3, tot=23.8m, yaw_b=-12.7deg!)
    # Matches ref_ulfen_c0.jpg 1:1:
    #   - Fortified medieval limestone/rubble west tower w/ square white clock face high on stone shaft
    #   - ICONIC overhanging CRIMSON-RED 3D FACHWERK belfry (Fachwerkobergeschoss) w/ white plaster panels,
    #     3D crimson horizontal/vertical/diagonal timber braces, paired dark sound louvers & terracotta Krueppelwalmdach!
    #   - Warm cream-plastered Baroque hall nave w/ bright orange clay-tile half-hipped roof,
    #     3 tall segmental-arched white-grid windows in sandstone frames, 2 twin crimson-red paneled portal doors,
    #     sandstone war memorial triptych & bright-red geranium flowerbed!
    UCX, UCZ = 43224.0, 22725.3
    UY = max(tg3.height_at(UCX + dx, UCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    uyw = math.radians(-12.7)
    uu, uv = Vector((math.cos(uyw), math.sin(uyw), 0.0)), Vector((-math.sin(uyw), math.cos(uyw), 0.0))

    def upt(lu, lv, lz):
        return fr.pt(UCX, UCZ, UY) + uu * lu + uv * lv + Z_UP * lz

    def ubox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, upt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), uyw, mid, uv_sc)

    # Paved Johannesberg hilltop churchyard terrace
    ubox(0.0, 0.0, -5.0, 0.80, 34.0, 19.0, M["pave"], 4.4)
    ubox(+2.5, -6.8, 0.72, 1.05, 11.5, 4.2, M["hedge_grn"], 3.0)     # South lawn strip
    ubox(+0.8, -6.2, 0.95, 1.40, 5.6, 1.8, M["flower_red"], 2.0)     # Iconic red geranium bed (ref_ulfen_c0.jpg!)
    # Sandstone war memorial triptych (Gefallenendenkmal) right behind flowerbed!
    ubox(+0.8, -5.15, 0.80, 3.30, 1.65, 0.42, M["sand"], 1.8)
    ubox(+0.8, -5.36, 1.25, 2.75, 1.20, 0.12, M["dark"], 1.4)
    for su_m in (-1.55, +1.55):
        ubox(+0.8 + su_m, -5.15, 0.80, 2.55, 1.05, 0.34, M["sand"], 1.6)
        ubox(+0.8 + su_m, -5.33, 1.05, 2.25, 0.78, 0.10, M["dark"], 1.2)

    # Cream-Plastered Baroque Hall Nave (+2.8m, 18.2 x 9.6m, -5.0..9.0m, bright terracotta Krueppelwalmdach!)
    ubox(+2.8, 0.0, -5.0, 1.25, 18.4, 9.8, M["wehr_stone"], 3.0)
    ubox(+2.8, 0.0, 1.25, 9.0, 18.2, 9.6, M["cream"], 3.4)
    add_hip_roof(ab, upt(+2.8, 0.0, 0.0), uu, uv, 19.2, 10.6, 9.0, 14.8, M["roof_red"], ridge_ratio=0.76, uv_s=3.2)
    # 3 Tall White-Grid Arched Windows & 2 Twin Crimson-Red Paneled Portal Doors on South & North (ref_ulfen_c0.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.0, +3.2, +8.4):
            ubox(wu, sv_s * 4.86, 2.1, 7.1, 1.78, 0.24, M["sand"], 1.6)
            ubox(wu, sv_s * 4.93, 2.35, 6.85, 1.38, 0.16, M["glass_lt"], 1.4)
            ubox(wu, sv_s * 4.99, 2.35, 6.85, 0.12, 0.08, M["frame_w"], 1.0)
            for zh in (3.4, 4.5, 5.6):
                ubox(wu, sv_s * 4.99, zh, zh + 0.09, 1.38, 0.08, M["frame_w"], 1.0)
        for du in (-4.4, +5.6):
            ubox(du, sv_s * 4.86, 0.80, 3.35, 1.65, 0.24, M["sand"], 1.6)
            ubox(du, sv_s * 4.94, 0.85, 3.15, 1.25, 0.16, M["door_red"], 1.4)

    # FORTIFIED MEDIEVAL STONE WEST TOWER (-9.2m, 7.8 x 7.8m) -> OVERHANGING CRIMSON 3D FACHWERK BELFRY!
    ut = upt(-9.2, 0.0, 0.0)
    ubox(-9.2, 0.0, -5.0, 13.8, 7.8, 7.8, M["wehr_stone"], 2.8)
    for cu in (-3.85, +3.85):
        for cv in (-3.85, +3.85):
            ubox(-9.2 + cu, cv, 0.8, 13.8, 0.72, 0.72, M["sand"], 2.0)
    # Crisp Square White Clock Face high on limestone shaft (south & north, ref_ulfen_c0.jpg!)
    for fd, dist in [(-uv, 3.98), (+uv, 3.98), (-uu, 3.98)]:
        add_w81_sign(ab, ut + fd * dist + Z_UP * 11.4, fd, 1.75, 1.75, "clock_white", M["atlas"], M["dark"], 0.10)

    # ICONIC OVERHANGING CRIMSON-RED 3D FACHWERK BELFRY (13.8..18.6m, 8.6 x 8.6m -> Krueppelwalmdach!)
    ubox(-9.2, 0.0, 13.8, 18.6, 8.6, 8.6, M["white"], 3.0)
    # Horizontal crimson sill, mid-rail & top wall-plate beams
    for zb in (13.8, 16.1, 18.35):
        ubox(-9.2, 0.0, zb, zb + 0.30, 8.9, 8.9, M["oak_red"], 2.0)
    # Vertical posts, diagonal crimson timber braces & recessed sound louvers on all 4 faces!
    for fd, rv_l, span in [(uu, uv, 4.38), (-uu, -uv, 4.38), (uv, -uu, 4.38), (-uv, uu, 4.38)]:
        for pu in (-4.25, -2.15, 0.0, +2.15, +4.25):
            add_uv_box(ab, ut + fd * span + rv_l * pu + Z_UP * 16.2, Vector((0.26, 0.26, 4.8)),
                       math.atan2(fd.y, fd.x), M["oak_red"], 1.8)
        # Bold diagonal crimson timber braces (Streben) matching ref_ulfen_c0.jpg!
        for s_d in (-1.0, 1.0):
            p_bot = ut + fd * (span + 0.04) + rv_l * (s_d * 4.10) + Z_UP * 14.0
            p_top = ut + fd * (span + 0.04) + rv_l * (s_d * 2.20) + Z_UP * 18.4
            add_diag_beam(ab, p_bot, p_top, 0.24, M["oak_red"])
        # Paired recessed dark louver windows on belfry upper tier
        for sl in (-1.10, +1.10):
            add_uv_box(ab, ut + fd * (span + 0.02) + rv_l * sl + Z_UP * 17.25, Vector((0.22, 0.95, 1.25)),
                       math.atan2(fd.y, fd.x), M["dark"], 1.4)
    # Terracotta Half-Hipped (Krueppelwalmdach) Belfry Roof + Golden Rooster Weathervane!
    add_hip_roof(ab, ut, uu, uv, 9.6, 9.6, 18.6, 23.6, M["roof_red"], ridge_ratio=0.52, uv_s=2.8)
    ab.add_cyl(ut + Z_UP * 23.4, ut + Z_UP * 26.8, 0.07, 0.03, 6, M["gold"])

    add_w81_sign(ab, upt(+0.8, -7.25, 1.65), -uv, 4.4, 1.08, "ulfen_kir", M["atlas"], M["oak_red"], 0.10, double_sided=True)
    add_w81_sign(ab, upt(+2.8, +5.02, 1.65), +uv, 4.4, 1.08, "ulfen_kir", M["atlas"], M["oak_red"], 0.10)

    # Verified road-verge B 27 / B 400 sign (43363.0, 22689.0)
    add_verge_sign(ab, fr, 43363.0, 22689.0, "b27_ulfen", M["atlas"], M["galv"])

    hero_fw_ul = [
        (43197.8, 22735.1, 16.1,  8.8, -136.5, 9.2, 3.6, M["oak_red"], M["white"]),
        (43241.0, 22752.4, 18.6,  8.8,  +38.7, 9.2, 3.6, M["oak_dk"],  M["cream"]),
        (43260.1, 22753.1, 18.3, 10.9,  -47.9, 7.7, 3.6, M["oak_red"], M["ochre"]),
        (43191.9, 22763.2, 14.2, 11.6, +103.3, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (43174.6, 22698.7, 13.5,  9.1, +111.8, 9.2, 3.6, M["oak_red"], M["cream"]),
        (43225.1, 22784.0, 14.6, 11.6,  -39.0, 9.2, 4.3, M["oak_dk"],  M["white"]),
        (43166.9, 22742.7, 19.5, 11.6,  +98.1, 9.2, 3.6, M["oak_red"], M["ochre"]),
        (43195.0, 22782.6, 13.5,  9.0,  -77.0, 7.5, 4.4, M["oak_dk"],  M["cream"]),
        (43194.0, 22662.2, 13.8, 10.1,  -70.6, 8.7, 3.6, M["oak_red"], M["white"]),
        (43255.5, 22794.2, 18.4,  9.0, +134.0, 8.1, 4.3, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ul:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (43050.0 <= bcx <= 43390.0 and 22580.0 <= bcz <= 22910.0):
            continue
        if math.hypot(bcx - UCX, bcz - UCZ) < 25.0 or math.hypot(bcx - 43363.0, bcz - 22689.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ul):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ULF] Built 1:1 St.-Johannes-Kirche Ulfen (Red Fachwerk Belfry) + B 27 + 10 Fachwerk + {built} homes", flush=True)
    return export_w81_glb(ab, mats, "Sontra_Ulfen_Johanniskirche", "sontra_ulfen_johanniskirche")


# ==============================================================================
# SECTOR 4: soehrewald_eiterhagen_kirche.glb (radius: 1900)
# ==============================================================================
def build_eiterhagen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["soehrewald_eiterhagen_kirche"], tg4)
    mats, M = build_w81_mats("EIT")
    ab = ArchBuilder()

    # 1:1 1745 EV. KIRCHE EITERHAGEN (GIOVANNI GHEZZY + ROMANESQUE WEHRTURM)
    # Exact HVBG (13334.7, 6927.6, L=24.7, W=8.6, tot=23.6m, yaw_b=+4.2deg!)
    # Matches Landesamt fuer Denkmalpflege Hessen (Quenteler Strasse 6):
    #   - Elevated hilltop Kirchhof terrace w/ sandstone Ringmauer & deep -5.5m hillside skirts
    #   - Windowless medieval Romanesque rectangular Wehrturm west tower (wehr_stone + sandstone quoins)
    #     crowned by stepped mansard-hip dark-slate roof + octagonal slate Dachreiter lantern & spire!
    #   - 1745 Giovanni Ghezzy Baroque hall nave (sandstone base + cream/ochre plaster + corner quoins +
    #     3D dark-oak Fachwerk east gable + 3 tall Baroque arched windows + framed north/south portals!)
    ECX, ECZ = 13334.7, 6927.6
    EY = max(tg4.height_at(ECX + dx, ECZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    eyw = math.radians(+4.2)
    eu, ev = Vector((math.cos(eyw), math.sin(eyw), 0.0)), Vector((-math.sin(eyw), math.cos(eyw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyw, mid, uv_sc)

    # Elevated hilltop Kirchhof plateau & sandstone Ringmauer wall
    ebox(0.0, 0.0, -5.5, 0.85, 31.5, 17.5, M["pave"], 4.4)
    ebox(0.0, -8.65, -5.5, 1.85, 31.8, 0.68, M["wehr_stone"], 2.8)
    ebox(+15.65, 0.0, -5.5, 1.85, 0.68, 17.8, M["wehr_stone"], 2.8)
    ebox(-15.65, 0.0, -5.5, 1.85, 0.68, 17.8, M["wehr_stone"], 2.8)

    # 1745 Giovanni Ghezzy Baroque Hall Nave (+2.8m, 17.2 x 9.4m, sandstone plinth + ochre/cream plaster + Fachwerk east gable!)
    ebox(+2.8, 0.0, -5.5, 2.1, 17.4, 9.6, M["wehr_stone"], 3.0)
    ebox(+2.8, 0.0, 2.1, 8.8, 17.2, 9.4, M["cream"], 3.4)
    for cu in (-5.75, +11.35):
        for cv in (-4.65, +4.65):
            ebox(cu, cv, 2.0, 8.8, 0.68, 0.68, M["sand"], 2.0)
    add_gable_roof(ab, ept(+2.8, 0.0, 0.0), eu, ev, 18.2, 10.4, 8.8, 14.8, M["roof_red"], M["white"], uv_s=3.2)
    # 3D dark-oak Fachwerk beams on the East gable triangle (+11.45m)!
    for zb in (8.8, 10.8, 12.6):
        span_w = max(2.2, 9.4 * (1.0 - (zb - 8.8) / 6.2))
        ebox(+11.45, 0.0, zb, zb + 0.24, 0.22, span_w, M["oak_dk"], 1.8)
    for pv in (-2.4, 0.0, +2.4):
        ztop = 8.8 + 5.8 * max(0.2, 1.0 - abs(pv) / 4.8)
        ebox(+11.45, pv, 8.8, ztop, 0.22, 0.22, M["oak_dk"], 1.8)

    # 3 Tall Baroque Windows & Framed Portal on South & North flanks
    for sv_s in (-1.0, 1.0):
        for wu in (-1.8, +2.8, +7.4):
            ebox(wu, sv_s * 4.76, 2.8, 7.4, 1.65, 0.24, M["sand"], 1.6)
            ebox(wu, sv_s * 4.82, 3.05, 7.15, 1.25, 0.16, M["glass_lt"], 1.4)
            ebox(wu, sv_s * 4.88, 3.05, 7.15, 0.11, 0.08, M["frame_w"], 1.0)
            ebox(wu, sv_s * 4.88, 5.05, 5.15, 1.25, 0.08, M["frame_w"], 1.0)
        ebox(-3.9, sv_s * 4.76, 0.85, 3.45, 1.60, 0.26, M["sand"], 1.6)
        ebox(-3.9, sv_s * 4.84, 0.90, 3.20, 1.18, 0.16, M["oak_dk"], 1.4)

    # WINDOWLESS MEDIEVAL ROMANESQUE RECTANGULAR WEHRTURM WEST TOWER (-8.8m, 7.2 x 8.6m -> Mansard-Hip -> Dachreiter -> Spire!)
    et = ept(-8.8, 0.0, 0.0)
    ebox(-8.8, 0.0, -5.5, 14.6, 7.2, 8.6, M["wehr_stone"], 2.8)
    for cu in (-3.55, +3.55):
        for cv in (-4.25, +4.25):
            ebox(-8.8 + cu, cv, 0.8, 14.6, 0.72, 0.72, M["sand"], 2.0)
    for sv_s in (-1.0, 1.0):
        ebox(-8.8, sv_s * 4.35, 9.2, 10.8, 0.34, 0.20, M["dark"], 1.2)
    ebox(-12.45, 0.0, 9.2, 10.8, 0.20, 0.34, M["dark"], 1.2)
    # Stepped Mansard-Hip Dark-Slate Roof + Octagonal Slate Dachreiter Bell Lantern w/ Gold Clocks + Spire!
    add_hip_roof(ab, et, eu, ev, 8.0, 9.4, 14.6, 18.8, M["slate"], ridge_ratio=0.45, uv_s=2.6)
    add_uv_cyl(ab, et + Z_UP * 16.4, et + Z_UP * 21.4, 2.25, 2.25, 8, M["slate"], 2.4)
    for fd in (eu, -eu, ev, -ev):
        add_w81_sign(ab, et + fd * 2.28 + Z_UP * 19.6, fd, 1.48, 1.48, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, et + Z_UP * 21.2, et + Z_UP * 27.6, 2.50, 0.12, 8, M["slate"], 2.4)
    ab.add_cyl(et + Z_UP * 27.4, et + Z_UP * 30.4, 0.07, 0.03, 6, M["gold"])

    add_w81_sign(ab, ept(+2.8, -4.94, 1.55), -ev, 4.2, 1.08, "eiter_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w81_sign(ab, ept(+2.8, +4.94, 1.55), +ev, 4.2, 1.08, "eiter_kir", M["atlas"], M["oak_dk"], 0.10)

    # Verified road-verge L 3228 Soehrewald-Eiterhagen sign (13197.0, 6843.0)
    add_verge_sign(ab, fr, 13197.0, 6843.0, "l3228_eiterhagen", M["atlas"], M["galv"])

    hero_fw_ei = [
        (13312.5, 6914.8, 17.3,  8.8, -163.8, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (13303.5, 6929.4, 19.5,  8.8,  -71.8, 9.2, 3.6, M["oak_red"], M["cream"]),
        (13387.8, 6915.0, 13.5, 11.6, +144.2, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (13280.1, 6938.6, 15.0, 11.6, +130.0, 9.2, 3.6, M["oak_red"], M["white"]),
        (13357.6, 6980.9, 13.5, 11.2, +132.8, 7.5, 3.6, M["oak_dk"],  M["cream"]),
        (13268.7, 6914.6, 13.5, 11.5,  +32.0, 9.2, 4.3, M["oak_red"], M["white"]),
        (13265.9, 6948.7, 17.2, 10.2, -137.5, 9.2, 3.6, M["oak_dk"],  M["ochre"]),
        (13281.4, 6993.5, 13.8,  9.1,  +47.8, 6.8, 3.6, M["oak_red"], M["cream"]),
        (13404.6, 6870.5, 13.5,  8.8,  +57.9, 9.2, 3.6, M["oak_dk"],  M["white"]),
        (13253.9, 6885.5, 13.5, 10.3, -128.6, 9.2, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ei:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (13160.0 <= bcx <= 13490.0 and 6740.0 <= bcz <= 7060.0):
            continue
        if math.hypot(bcx - ECX, bcz - ECZ) < 25.0 or math.hypot(bcx - 13197.0, bcz - 6843.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ei):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[EIT] Built 1:1 1745 Ev. Kirche Eiterhagen (Romanesque Wehrturm + Fachwerk Gable) + L 3228 + 10 Fachwerk + {built} homes", flush=True)
    return export_w81_glb(ab, mats, "Soehrewald_Eiterhagen_Kirche", "soehrewald_eiterhagen_kirche")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave81_scene_data.json"), "r", encoding="utf-8"))
    results = {}
    if only is None or "birkenbringhausen" in only:
        tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_birkenbringhausen.json"))
        results["burgwald_birkenbringhausen_kirche"] = build_birkenbringhausen(scene["birkenbringhausen"], tg1)
    if only is None or "geismar" in only:
        tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_geismar.json"))
        results["frankenberg_geismar_martinskirche"] = build_geismar(scene["geismar"], tg2)
    if only is None or "ulfen" in only:
        tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_ulfen.json"))
        results["sontra_ulfen_johanniskirche"] = build_ulfen(scene["ulfen"], tg3)
    if only is None or "eiterhagen" in only:
        tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_eiterhagen.json"))
        results["soehrewald_eiterhagen_kirche"] = build_eiterhagen(scene["eiterhagen"], tg4)

    print("\n=== WAVE 81 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

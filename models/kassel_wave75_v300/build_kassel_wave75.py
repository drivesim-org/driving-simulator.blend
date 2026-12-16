#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 75 --
Melsungen-Kirchhof, Wildeck-Bosserode, Frankenberg-Roeddenau (1828 Buntsandstein!) &
Hofgeismar-Hombressen (1719 Mansarddach & Slate Dachturm!):
  1. melsungen_kirchhof_kirche.glb (radius: 1900)
       (1:1 Ev. Kirche Kirchhof 25m stone tower + slate belfry/spire + 10 Pfieffe Fachwerk + HVBG village!)
  2. wildeck_bosserode_werra.glb (radius: 1900)
       (1:1 1699 Ev. Kirche Bosserode Saalkirche w/ 3-sided east choir, red-tile roof & east octagonal
        slate Dachreiter + yellow/blue A 4 Wildeck-Bosserode sign + 10 Fachwerk + HVBG village!)
  3. frankenberg_roeddenau_eder.glb (radius: 1900)
       (1:1 1828 Ev. Kirche Roeddenau matching ref_roeddenau_kir.jpg: dressed red Buntsandstein ashlar
        Neoclassical hall church w/ horizontal belt cornice, arched white-mullioned windows, arched west
        portal w/ fanlight lunette & inscription tablet, red-sandstone west tower + grey-slate octagonal
        belfry w/ dark louvers & curved Welsche Haube dome + 10 Upper Eder Fachwerk + HVBG village!)
  4. hofgeismar_hombressen_reinhardswald.glb (radius: 1900)
       (1:1 1719 Ev. Kirche Hombressen matching ref_hombressen_kir.jpg: warm quarry-stone Bruchstein hall
        church w/ polygonal east/west ends, twin rusticated sandstone gate pillars, two-tier terracotta
        Mansarddach roof w/ shed dormers, recessed west stone->slate square Dachturm -> octagonal clock
        turret & bell-shaped cupola + Reinhardswald sign + 10 Fachwerk + HVBG village!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave75_v300"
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
    "melsungen_kirchhof_kirche":             ( 13780.00,  12210.00),
    "wildeck_bosserode_werra":               ( 41685.00,  33070.00),
    "frankenberg_roeddenau_eder":            (-45225.00,  22925.00),
    "hofgeismar_hombressen_reinhardswald":   (  3645.00, -26875.00),
}

# Signage Atlas UV Table (w75_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W75_UV = {
    "kirchhof_kir":       (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "bosserode_kir":      (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":        (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "a4_bosserode":       (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "roeddenau_kir":      (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_gold_slate":   (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "hombressen_kir":     (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "reinhardswald_sign": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "roeddenau_tablet":   (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
}


def add_w75_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W75_UV[key]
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


def build_w75_mats(tag="W75"):
    mats, M = [], {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    add("bunt_sand",  make_pbr_mat(f"{tag}_BuntSand",   os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    add("pave",       make_pbr_mat(f"{tag}_Pave",       os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    add("sand",       make_pbr_mat(f"{tag}_Sand",       os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    add("wehr_stone", make_pbr_mat(f"{tag}_WehrStone",  os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    add("roof_red",   make_pbr_mat(f"{tag}_RoofRed",    os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    add("slate",      make_pbr_mat(f"{tag}_Slate",      os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    add("atlas",      make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w75_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",      make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",      make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",      make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",     make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",      make_solid_mat(f"{tag}_White",     (0.94, 0.94, 0.92), roughness=0.58, spec=0.24))
    add("slate_lt",   make_solid_mat(f"{tag}_SlateLt",   (0.36, 0.39, 0.43), roughness=0.64, spec=0.28))
    add("oak_dk",     make_solid_mat(f"{tag}_OakDk",     (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",    make_solid_mat(f"{tag}_OakRed",    (0.45, 0.14, 0.10), roughness=0.78, spec=0.16))
    add("frame_w",    make_solid_mat(f"{tag}_FrameW",    (0.93, 0.93, 0.91), roughness=0.44, spec=0.30))
    add("sill",       make_solid_mat(f"{tag}_Sill",      (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    add("gold",       make_solid_mat(f"{tag}_Gold",      (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",       make_solid_mat(f"{tag}_Galv",      (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",       make_solid_mat(f"{tag}_Dark",      (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",      make_solid_mat(f"{tag}_Glass",     (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",   make_solid_mat(f"{tag}_GlassLt",   (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w75_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W75] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: melsungen_kirchhof_kirche.glb (radius: 1900)
# ==============================================================================
def build_kirchhof(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["melsungen_kirchhof_kirche"], tg1)
    mats, M = build_w75_mats("KCH")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE KIRCHHOF (Melsungen) @ exact HVBG (13785.9, 12211.1, L=19.4, W=10.9, tot=25.0m, yaw_b=+36.8deg!)
    KCX, KCZ = 13785.9, 12211.1
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    kyw = math.radians(+36.8)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -5.0, 0.95, 29.0, 18.0, M["pave"], 4.4)
    kbox(-2.2, 0.0, -5.0, 9.2, 16.8, 10.8, M["wehr_stone"], 3.2)
    add_hip_roof(ab, kpt(-2.2, 0.0, 0.0), ku, kv, 18.0, 12.0, 9.2, 15.6, M["roof_red"], ridge_ratio=0.60, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.6, -2.2, +2.2):
            kbox(wu, sv_s * 5.46, 2.3, 7.6, 1.65, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 5.54, 2.6, 7.3, 1.25, 0.18, M["glass_lt"], 1.4)
    kt = kpt(+8.4, 0.0, 0.0)
    kbox(+8.4, 0.0, -5.0, 15.6, 7.2, 7.2, M["wehr_stone"], 3.0)
    kbox(+8.4, 0.0, 15.4, 15.9, 7.7, 7.7, M["sand"], 2.4)
    # Dark-slate square belfry -> octagonal steep slate spire (26.5m, matching ref_kirchhof.jpg!)
    kbox(+8.4, 0.0, 15.8, 19.6, 6.4, 6.4, M["slate"], 2.6)
    for fd, off in [(ku, ku * 3.28), (-ku, -ku * 3.28), (kv, kv * 3.28), (-kv, -kv * 3.28)]:
        add_w75_sign(ab, kt + off + Z_UP * 17.7, fd, 1.8, 1.8, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, kt + Z_UP * 19.5, kt + Z_UP * 26.8, 3.65, 0.14, 8, M["slate"], 2.6)
    ab.add_cyl(kt + Z_UP * 26.6, kt + Z_UP * 29.4, 0.07, 0.03, 6, M["gold"])
    add_w75_sign(ab, kpt(-2.2, -5.66, 1.75), -kv, 4.2, 1.10, "kirchhof_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w75_sign(ab, kpt(-2.2, +5.66, 1.75), +kv, 4.2, 1.10, "kirchhof_kir", M["atlas"], M["oak_dk"], 0.10)

    hero_fw_kc = [
        (13742.9, 12212.0, 15.8, 11.6,  -14.8, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (13761.2, 12174.3, 19.5, 11.6,  -53.7, 9.2, 3.8, M["oak_red"], M["cream"]),
        (13835.6, 12189.2, 16.9, 10.2, +129.2, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (13747.4, 12148.6, 16.2, 11.6, -130.4, 9.2, 4.4, M["oak_red"], M["white"]),
        (13747.5, 12279.5, 15.8, 11.6,  -49.4, 7.8, 4.4, M["oak_dk"],  M["cream"]),
        (13846.5, 12262.6, 19.5,  9.8,   +1.2, 9.2, 3.8, M["oak_red"], M["white"]),
        (13803.3, 12294.6, 19.5, 11.6, -149.9, 9.0, 4.4, M["oak_dk"],  M["ochre"]),
        (13873.0, 12191.5, 19.5,  9.8, -155.3, 8.7, 3.8, M["oak_red"], M["cream"]),
        (13845.1, 12284.6, 19.5, 11.6, +127.0, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (13819.1, 12118.7, 15.8, 11.6, +176.6, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_kc:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (13620.0 <= bcx <= 13940.0 and 12060.0 <= bcz <= 12360.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 23.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_kc):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[KCH] Built 1:1 Ev. Kirche Kirchhof (Melsungen) + 10 Fachwerk + {built} homes", flush=True)
    return export_w75_glb(ab, mats, "Melsungen_Kirchhof_Kirche", "melsungen_kirchhof_kirche")


# ==============================================================================
# SECTOR 2: wildeck_bosserode_werra.glb (radius: 1900)
# ==============================================================================
def build_bosserode(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["wildeck_bosserode_werra"], tg2)
    mats, M = build_w75_mats("BOS")
    ab = ArchBuilder()

    # 1:1 1699 EV. KIRCHE BOSSERODE @ exact HVBG (41685.2, 33067.0, L=18.1, W=9.1, tot=20.8m, yaw_b=+7.7deg!)
    # Historic 1696-1699 Saalkirche: 3-sided polygonal east choir, Krüppelwalm red-clay roof &
    # iconic EAST octagonal dark-slate Dachreiter crowned by curved Baroque Haube!
    BCX, BCZ = 41685.2, 33067.0
    BY = max(tg2.height_at(BCX + dx, BCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    byw = math.radians(+7.7)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    bbox(0.0, 0.0, -5.0, 0.9, 27.0, 16.5, M["pave"], 4.4)
    bbox(-1.2, 0.0, -5.0, 3.2, 16.6, 9.6, M["wehr_stone"], 3.0)
    bbox(-1.2, 0.0, 3.2, 8.6, 16.8, 9.8, M["cream"], 3.4)
    # 3-Sided Polygonal East Choir (+7.4m)
    add_uv_cyl(ab, bpt(+7.2, 0.0, -4.5), bpt(+7.2, 0.0, 8.5), 4.7, 4.7, 6, M["cream"], 3.0)
    add_uv_cyl(ab, bpt(+7.2, 0.0, 8.4), bpt(+7.2, 0.0, 13.8), 5.1, 0.16, 6, M["roof_red"], 2.6)
    add_hip_roof(ab, bpt(-1.2, 0.0, 0.0), bu, bv, 18.0, 10.8, 8.6, 14.8, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.2, -1.2, +3.8):
            bbox(wu, sv_s * 4.95, 2.3, 7.4, 1.55, 0.24, M["bunt_sand"], 1.6)
            bbox(wu, sv_s * 5.02, 2.6, 7.1, 1.15, 0.16, M["glass_lt"], 1.4)
    # Signature EAST Octagonal Dark-Slate Dachreiter (+5.0m) w/ Baroque Haube (23.8m!)
    bt = bpt(+5.0, 0.0, 0.0)
    add_uv_cyl(ab, bt + Z_UP * 11.4, bt + Z_UP * 17.6, 2.25, 2.15, 8, M["slate"], 2.4)
    for fd, off in [(bu, bu * 2.22), (-bu, -bu * 2.22), (bv, bv * 2.22), (-bv, -bv * 2.22)]:
        add_w75_sign(ab, bt + off + Z_UP * 15.8, fd, 1.40, 1.40, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, bt + Z_UP * 17.5, bt + Z_UP * 18.9, 2.20, 2.85, 8, M["slate"], 2.2)
    add_uv_cyl(ab, bt + Z_UP * 18.8, bt + Z_UP * 20.1, 2.85, 1.60, 8, M["slate"], 2.2)
    add_uv_cyl(ab, bt + Z_UP * 20.0, bt + Z_UP * 22.6, 1.65, 0.12, 8, M["slate"], 2.2)
    ab.add_cyl(bt + Z_UP * 22.4, bt + Z_UP * 25.0, 0.07, 0.03, 6, M["gold"])

    add_w75_sign(ab, bpt(-1.2, -5.06, 1.70), -bv, 4.0, 1.08, "bosserode_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w75_sign(ab, bpt(-1.2, +5.06, 1.70), +bv, 4.0, 1.08, "bosserode_kir", M["atlas"], M["oak_dk"], 0.10)

    # Yellow/Blue A 4 Wildeck-Bosserode sign on clear verge (41749.2, 33067.0)!
    a4 = fr.terrain_pt(41749.2, 33067.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(a4 + Vector((su_s, 0.0, -1.0)), a4 + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w75_sign(ab, a4 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "a4_bosserode", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_bo = [
        (41710.2, 33071.9, 18.0,  9.6,  -10.2, 8.9, 3.8, M["oak_dk"],  M["white"]),
        (41650.6, 33087.3, 19.5,  9.6, -170.6, 9.2, 3.8, M["oak_red"], M["cream"]),
        (41707.4, 33102.7, 19.5,  9.6,   -2.8, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (41623.4, 33074.6, 15.8, 11.6,  +85.0, 9.2, 4.2, M["oak_red"], M["white"]),
        (41754.2, 33027.4, 19.5,  9.6,  +80.6, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (41608.0, 33104.6, 19.5,  9.6,   -9.8, 9.2, 3.8, M["oak_red"], M["white"]),
        (41777.0, 33050.3, 19.5, 10.7,   -1.0, 8.2, 4.4, M["oak_dk"],  M["ochre"]),
        (41747.9, 32996.5, 16.8, 11.2,  +82.9, 9.2, 3.8, M["oak_red"], M["cream"]),
        (41589.9, 33071.0, 19.5, 11.6,  +79.1, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (41712.5, 33158.7, 19.5, 11.6,  +86.9, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bo:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"], M["bunt_sand"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (41520.0 <= bcx <= 41850.0 and 32920.0 <= bcz <= 33230.0):
            continue
        if math.hypot(bcx - BCX, bcz - BCZ) < 22.0 or math.hypot(bcx - 41749.2, bcz - 33067.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_bo):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BOS] Built 1:1 1699 Ev. Kirche Bosserode (east Dachreiter) + A 4 sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w75_glb(ab, mats, "Wildeck_Bosserode_Werra", "wildeck_bosserode_werra")


# ==============================================================================
# SECTOR 3: frankenberg_roeddenau_eder.glb (radius: 1900)
# ==============================================================================
def build_roeddenau(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frankenberg_roeddenau_eder"], tg3)
    mats, M = build_w75_mats("ROE")
    ab = ArchBuilder()

    # 1:1 1828 EV. KIRCHE ROEDDENAU @ exact HVBG (-45227.1, 22923.2, L=17.4, W=16.3, yaw_b=-84.3deg!)
    # EXACT 1:1 MATCH TO ref_roeddenau_kir.jpg:
    # - Dressed red Buntsandstein ashlar Neoclassical hall church w/ horizontal mid-belt cornice,
    #   tall round-arched white-mullioned windows & terracotta-red clay hipped roof!
    # - Protruding square red-sandstone west tower w/ arched oak portal, inscription tablet & fanlight lunette,
    #   crowned by grey-slate pyramid shoulder -> octagonal grey-slate belfry w/ dark louvers -> Welsche Haube!
    RCX, RCZ = -45227.1, 22923.2
    RY = max(tg3.height_at(RCX + dx, RCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-9.0, 0.0, 9.0)) - 0.15
    ryw = math.radians(-84.3)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RCX, RCZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    rbox(0.0, 0.0, -5.0, 0.85, 29.0, 22.0, M["pave"], 4.4)
    # Red Buntsandstein Neoclassical Hall Nave (-1.5m, 16.6 x 13.6m, -5.0..8.8m) + horizontal belt cornice!
    rbox(-1.5, 0.0, -5.0, 8.8, 16.6, 13.6, M["bunt_sand"], 2.8)
    rbox(-1.5, 0.0, 4.9, 5.25, 16.95, 13.95, M["bunt_sand"], 2.4)
    rbox(-1.5, 0.0, 8.6, 8.95, 17.1, 14.1, M["bunt_sand"], 2.4)
    add_hip_roof(ab, rpt(-1.5, 0.0, 0.0), ru, rv, 17.8, 14.8, 8.8, 14.4, M["roof_red"], ridge_ratio=0.48, uv_s=3.2)
    ab.add_cyl(rpt(-6.0, 0.0, 14.2), rpt(-6.0, 0.0, 15.6), 0.06, 0.03, 6, M["gold"])
    # Tall White-Mullioned Neoclassical Windows along sides & east facade (ref_roeddenau_kir.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.2, -1.5, +3.2):
            rbox(wu, sv_s * 6.86, 2.0, 7.6, 2.05, 0.28, M["bunt_sand"], 1.8)
            rbox(wu, sv_s * 6.92, 2.2, 7.3, 1.55, 0.20, M["glass_lt"], 1.5)
            rbox(wu, sv_s * 6.96, 2.2, 7.3, 0.12, 0.22, M["frame_w"], 1.2)
            for wz_m in (3.5, 4.8, 6.1):
                rbox(wu, sv_s * 6.96, wz_m, wz_m + 0.12, 1.55, 0.22, M["frame_w"], 1.2)

    # PROTRUDING SQUARE RED-SANDSTONE WEST TOWER (+8.6m, 6.8 x 6.8m, -5.0..12.8m, ref_roeddenau_kir.jpg!)
    rt = rpt(+8.6, 0.0, 0.0)
    rbox(+8.6, 0.0, -5.0, 12.8, 6.8, 6.8, M["bunt_sand"], 2.8)
    for zb in (4.9, 8.7, 12.5):
        rbox(+8.6, 0.0, zb, zb + 0.38, 7.25, 7.25, M["bunt_sand"], 2.4)
    # Recessed West Portal (+ru face) + 1828 Sandstone Inscription Tablet + Semicircular Fanlight Lunette!
    rbox(+12.06, 0.0, 0.9, 4.6, 0.34, 2.4, M["oak_dk"], 1.6)
    add_w75_sign(ab, rpt(+12.14, 0.0, 5.45), +ru, 2.4, 0.95, "roeddenau_tablet", M["atlas"], M["sand"], 0.10)
    rbox(+12.06, 0.0, 6.3, 7.4, 0.26, 2.0, M["glass_lt"], 1.4)
    rbox(+12.10, 0.0, 6.3, 7.4, 0.28, 0.12, M["frame_w"], 1.2)
    # Grey-Slate Pyramidal Shoulder -> Octagonal Grey-Slate Belfry w/ Dark Louvers -> Welsche Haube Dome (22.8m!)
    add_hip_roof(ab, rt, ru, rv, 7.5, 7.5, 12.7, 15.6, M["slate"], ridge_ratio=0.16, uv_s=2.4)
    add_uv_cyl(ab, rt + Z_UP * 14.2, rt + Z_UP * 18.4, 2.65, 2.55, 8, M["slate_lt"], 2.4)
    for fd, off in [(ru, ru * 2.55), (-ru, -ru * 2.55), (rv, rv * 2.55), (-rv, -rv * 2.55)]:
        add_uv_box(ab, rt + off + Z_UP * 16.4, Vector((0.28, 1.05, 1.65)), math.atan2(fd.y, fd.x), M["dark"], 1.4)
    add_uv_cyl(ab, rt + Z_UP * 18.3, rt + Z_UP * 19.7, 2.75, 2.15, 8, M["slate"], 2.4)
    add_uv_cyl(ab, rt + Z_UP * 19.6, rt + Z_UP * 21.8, 2.15, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(rt + Z_UP * 21.6, rt + Z_UP * 24.4, 0.07, 0.03, 6, M["gold"])

    add_w75_sign(ab, rpt(-1.5, -6.98, 1.55), -rv, 4.2, 1.08, "roeddenau_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w75_sign(ab, rpt(-1.5, +6.98, 1.55), +rv, 4.2, 1.08, "roeddenau_kir", M["atlas"], M["oak_dk"], 0.10)

    hero_fw_ro = [
        (-45227.0, 22897.8, 17.7, 10.3, -173.8, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (-45243.0, 22948.8, 15.8, 11.6,  +94.0, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-45199.4, 22900.0, 19.5, 11.6, +118.1, 9.2, 4.4, M["oak_dk"],  M["ochre"]),
        (-45261.2, 22903.2, 19.5, 10.7,  -93.8, 9.2, 3.8, M["oak_red"], M["white"]),
        (-45221.6, 22971.6, 19.5, 11.6,  +19.8, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (-45207.5, 22877.4, 16.4,  9.6,   +8.0, 9.2, 3.8, M["oak_red"], M["white"]),
        (-45199.2, 22969.0, 19.5, 11.6,  -60.2, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-45172.1, 22911.6, 17.6, 11.6,  +93.7, 9.2, 4.0, M["oak_red"], M["cream"]),
        (-45169.1, 22943.3, 15.8,  9.7,  +20.2, 8.4, 3.8, M["oak_dk"],  M["white"]),
        (-45268.5, 22859.2, 19.5,  9.6,  +93.2, 9.0, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ro:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"], M["bunt_sand"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-45380.0 <= bcx <= -45060.0 and 22770.0 <= bcz <= 23080.0):
            continue
        if math.hypot(bcx - RCX, bcz - RCZ) < 22.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ro):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ROE] Built 1:1 1828 Ev. Kirche Roeddenau (Buntsandstein + Welsche Haube) + 10 Fachwerk + {built} homes", flush=True)
    return export_w75_glb(ab, mats, "Frankenberg_Roeddenau_Eder", "frankenberg_roeddenau_eder")


# ==============================================================================
# SECTOR 4: hofgeismar_hombressen_reinhardswald.glb (radius: 1900)
# ==============================================================================
def build_hombressen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hofgeismar_hombressen_reinhardswald"], tg4)
    mats, M = build_w75_mats("HMB")
    ab = ArchBuilder()

    # 1:1 1719 EV. KIRCHE HOMBRESSEN @ exact HVBG (3640.2, -26879.7, L=27.2, W=14.5, tot=25.0m, yaw_b=+18.7deg!)
    # EXACT 1:1 MATCH TO ref_hombressen_kir.jpg:
    # - Warm ochre/reddish quarry-stone Bruchstein hall church w/ polygonal ends & rusticated sandstone gate pillars
    # - Signature TWO-TIER bright terracotta-orange clay MANSARDDACH roof w/ 2 shed dormers per side!
    # - Iconic recessed west Dachturm: stone base -> overhanging dark-slate square belfry w/ louver vents ->
    #   slate pyramid shoulder -> octagonal dark-slate clock turret -> bell-shaped Welsche Haube cupola (27m!)
    HCX, HCZ = 3640.2, -26879.7
    HY = max(tg4.height_at(HCX + dx, HCZ + dz) for dx in (-13.0, 0.0, 13.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    hyw = math.radians(+18.7)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Low quarry-stone churchyard retaining wall + twin rusticated red-sandstone gate pillars (ref_hombressen_kir.jpg!)
    hbox(0.0, 0.0, -5.0, 0.9, 34.0, 21.0, M["pave"], 4.4)
    hbox(-9.5, -10.4, -4.5, 2.0, 14.5, 0.65, M["sand"], 2.8)
    hbox(+9.5, -10.4, -4.5, 2.0, 14.5, 0.65, M["sand"], 2.8)
    for gp in (-1.8, +1.8):
        hbox(gp, -10.4, -4.0, 3.0, 1.15, 1.15, M["bunt_sand"], 2.2)

    # Warm Quarry-Stone Hall Nave (24.6 x 13.4m, -5.0..8.6m) + TWO-TIER TERRACOTTA MANSARDDACH ROOF!
    hbox(0.0, 0.0, -5.0, 8.6, 24.6, 13.4, M["sand"], 3.0)
    # Lower steep Mansard slope (8.6..12.6m) + Upper gentler Mansard hip slope (12.5..16.0m)!
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 25.8, 14.6, 8.6, 14.4, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 20.6, 10.6, 12.2, 16.0, M["roof_red"], ridge_ratio=0.74, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        # 2 small shed Mansard roof dormers (Schleppgauben) per side (ref_hombressen_kir.jpg!)
        for du in (-4.5, +4.5):
            hbox(du, sv_s * 5.6, 10.0, 11.7, 1.5, 1.8, M["sand"], 2.0)
            hbox(du, sv_s * 6.55, 10.2, 11.4, 1.0, 0.16, M["glass_lt"], 1.4)
        # Tall White-Mullioned Baroque Arched Nave Windows
        for wu in (-8.4, -2.8, +2.8, +8.4):
            hbox(wu, sv_s * 6.76, 2.4, 7.4, 1.65, 0.24, M["sand"], 1.6)
            hbox(wu, sv_s * 6.82, 2.6, 7.1, 1.25, 0.16, M["glass_lt"], 1.4)
            hbox(wu, sv_s * 6.86, 2.6, 7.1, 0.10, 0.18, M["frame_w"], 1.2)
        # Arched Church Entrance Door
        hbox(0.0, sv_s * 6.76, 0.9, 4.4, 1.9, 0.28, M["bunt_sand"], 1.6)
        hbox(0.0, sv_s * 6.82, 0.95, 4.1, 1.35, 0.20, M["frame_w"], 1.4)

    # ICONIC RECESSED WEST DACHTURM (-9.2m, ref_hombressen_kir.jpg!):
    # Stone shaft -> Overhanging dark-slate square belfry (11.8..17.4m) -> Slate shoulder ->
    # Octagonal dark-slate clock turret (18.2..21.4m) -> Bell-shaped Baroque Welsche Haube cupola (27m!)
    ht = hpt(-9.2, 0.0, 0.0)
    hbox(-9.2, 0.0, -5.0, 12.2, 6.4, 6.4, M["sand"], 3.0)
    hbox(-9.2, 0.0, 12.0, 17.4, 6.8, 6.8, M["slate"], 2.6)   # Overhanging dark-slate square belfry!
    for sv_s in (-1.0, 1.0):
        hbox(-9.2, sv_s * 3.44, 14.2, 15.6, 1.15, 0.20, M["dark"], 1.4)
        hbox(-9.2 + sv_s * 3.44, 0.0, 14.2, 15.6, 0.20, 1.15, M["dark"], 1.4)
    add_hip_roof(ab, ht, hu, hv, 7.4, 7.4, 17.3, 19.6, M["slate"], ridge_ratio=0.14, uv_s=2.4)
    add_uv_cyl(ab, ht + Z_UP * 18.0, ht + Z_UP * 21.6, 2.35, 2.25, 8, M["slate"], 2.4)
    for fd, off in [(hu, hu * 2.32), (-hu, -hu * 2.32), (hv, hv * 2.32), (-hv, -hv * 2.32)]:
        add_w75_sign(ab, ht + off + Z_UP * 20.0, fd, 1.40, 1.40, "clock_gold_slate", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, ht + Z_UP * 21.5, ht + Z_UP * 22.8, 2.45, 2.00, 8, M["slate_lt"], 2.2)
    add_uv_cyl(ab, ht + Z_UP * 22.7, ht + Z_UP * 24.8, 2.00, 0.14, 8, M["slate_lt"], 2.2)
    ab.add_cyl(ht + Z_UP * 24.6, ht + Z_UP * 27.4, 0.07, 0.03, 6, M["gold"])

    add_w75_sign(ab, hpt(+4.5, -6.92, 1.65), -hv, 4.2, 1.10, "hombressen_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w75_sign(ab, hpt(+4.5, +6.92, 1.65), +hv, 4.2, 1.10, "hombressen_kir", M["atlas"], M["oak_dk"], 0.10)

    # Green Reinhardswald Gateway Sign on clear verge (3632.2, -26847.7)!
    rw = fr.terrain_pt(3632.2, -26847.7, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(rw + Vector((su_s, 0.0, -1.0)), rw + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w75_sign(ab, rw + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "reinhardswald_sign", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_hm = [
        (3611.2, -26887.4, 15.8, 11.2, -105.6, 9.2, 4.4, M["oak_dk"],  M["white"]),
        (3667.0, -26907.1, 19.5, 11.6,   +8.3, 7.8, 4.4, M["oak_red"], M["cream"]),
        (3594.7, -26907.3, 16.0, 10.2,  -27.5, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (3694.1, -26869.7, 19.5,  9.6,  -71.5, 9.2, 4.1, M["oak_red"], M["white"]),
        (3674.0, -26833.0, 16.0, 11.6,  -75.0, 8.3, 3.8, M["oak_dk"],  M["cream"]),
        (3691.8, -26913.0, 15.8, 11.6, -138.1, 9.2, 3.8, M["oak_red"], M["white"]),
        (3610.6, -26821.9, 15.8, 11.6,  -16.7, 9.2, 4.4, M["oak_dk"],  M["ochre"]),
        (3605.7, -26944.1, 16.2, 11.6, -160.9, 9.2, 3.8, M["oak_red"], M["cream"]),
        (3563.2, -26907.4, 15.8, 11.6, +153.4, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (3620.5, -26974.7, 19.2, 11.6,  -74.0, 8.3, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hm:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (3490.0 <= bcx <= 3810.0 and -27020.0 <= bcz <= -26710.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 25.0 or math.hypot(bcx - 3632.2, bcz - (-26847.7)) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_hm):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HMB] Built 1:1 1719 Ev. Kirche Hombressen (Mansarddach + slate Dachturm) + Reinhardswald + 10 Fachwerk + {built} homes", flush=True)
    return export_w75_glb(ab, mats, "Hofgeismar_Hombressen_Reinhardswald", "hofgeismar_hombressen_reinhardswald")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave75_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_kirchhof.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bosserode.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_roeddenau.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hombressen.json"))

    results = {}
    results["melsungen_kirchhof_kirche"]           = build_kirchhof(scene["kirchhof"], tg1)
    results["wildeck_bosserode_werra"]             = build_bosserode(scene["bosserode"], tg2)
    results["frankenberg_roeddenau_eder"]          = build_roeddenau(scene["roeddenau"], tg3)
    results["hofgeismar_hombressen_reinhardswald"] = build_hombressen(scene["hombressen"], tg4)

    print("\n=== WAVE 75 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

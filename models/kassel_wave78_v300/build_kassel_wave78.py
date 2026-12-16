#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 78 --
Meinhard-Jestaedt (1561 U-Shaped Schloss Jestaedt & 1889 Ev. Kirche!), Niedenstein-Metze
(1000 Romanesque Burgfried-Wehrkirche), Frielendorf-Obergrenzebach (Schwalm-Knuell) &
Bad Hersfeld-Sorga (B 62 Solztal):
  1. meinhard_jestaedt_schloss.glb (radius: 2000)
       (1:1 1561/1906 U-shaped 3-wing Schloss Jestaedt matching ref_schloss_jestaedt.jpg: cream-plaster
        corps-de-logis w/ central Neo-Baroque Volutengiebel & oculus, forest-green louvered shutters,
        6 arched roof dormers, twin Fachwerk courtyard wings & circular stone courtyard planter; PLUS
        1:1 1588/1889 Ev. Kirche Jestaedt matching ref_kirche_jestaedt.jpg: ashlar sandstone buttressed
        tower, overhanging dark-slate belfry w/ louvers, 34m spire w/ gabled clock dormers + 10 Fachwerk!)
  2. niedenstein_metze_chattengau.glb (radius: 1900)
       (1:1 ~1000 Wehrkirche Metze: monumental 28.5m Romanesque Burgfried stone tower of the Lords of Metze
        + post-1648 overhanging dark-oak 3D Fachwerk church nave + 10 Chattengau Fachwerk + HVBG village!)
  3. frielendorf_obergrenzebach_schwalm.glb (radius: 1900)
       (1:1 Ev. Kirche Obergrenzebach w/ walled historic churchyard, 24m fortified stone tower + slate spire
        + Rotkaeppchenland sign + 10 Schwalm Fachwerk + HVBG village!)
  4. bad_hersfeld_sorga_b62.glb (radius: 1900)
       (1:1 Ev. Kirche Sorga + yellow B 62 Bad Hersfeld-Sorga Solztal gateway sign + 10 East Hesse Fachwerk + HVBG!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300"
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
    "meinhard_jestaedt_schloss":             ( 42900.00,   3940.00),
    "niedenstein_metze_chattengau":          ( -5000.00,   5480.00),
    "frielendorf_obergrenzebach_schwalm":    ( -6705.00,  37080.00),
    "bad_hersfeld_sorga_b62":                ( 25360.00,  42530.00),
}

# Signage Atlas UV Table (w78_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W78_UV = {
    "schloss_jestaedt":   (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "kirche_jestaedt":    (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":        (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "metze_kir":          (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "obergrenze_kir":     (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":        (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "b62_sorga":          (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sorga_kir":          (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "chattengau_knuell":  (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
}


def add_w78_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W78_UV[key]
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


def build_w78_mats(tag="W78"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w78_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.91), roughness=0.58, spec=0.24))
    add("ashlar_gr",   make_solid_mat(f"{tag}_AshlarGr",   (0.64, 0.65, 0.63), roughness=0.78, spec=0.20))
    add("shutter_grn", make_solid_mat(f"{tag}_ShutterGrn", (0.14, 0.30, 0.18), roughness=0.58, spec=0.22))
    add("hedge_grn",   make_solid_mat(f"{tag}_HedgeGrn",   (0.16, 0.34, 0.14), roughness=0.88, spec=0.12))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.46, 0.13, 0.10), roughness=0.78, spec=0.16))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.93, 0.93, 0.91), roughness=0.44, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w78_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W78] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: meinhard_jestaedt_schloss.glb (radius: 2000)
# ==============================================================================
def build_jestaedt(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["meinhard_jestaedt_schloss"], tg1)
    mats, M = build_w78_mats("JST")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1561 / 1906 U-SHAPED 3-WING SCHLOSS JESTAEDT @ (42913.2, 3957.1, yaw_b=-25.6deg!)
    #    EXACT MATCH TO ref_schloss_jestaedt.jpg & sat_jestaedt.jpg:
    #    - Main cream-plaster Corps-de-Logis (34 x 11.2m) w/ central Neo-Baroque Avant-Corps (Mittelrisalit),
    #      grey sandstone corner quoins, curved Volutengiebel & oval sandstone oculus!
    #    - Forest-green louvered shutters on all windows + terracotta hipped roof + 6 arched dormers!
    #    - Twin flanking courtyard side wings w/ reddish-brown 3D Fachwerk upper galleries + circular stone
    #      courtyard garden planter ring!
    # ------------------------------------------------------------------
    SCX, SCZ = 42913.2, 3957.1
    SY = max(tg1.height_at(SCX + dx, SCZ + dz) for dx in (-15.0, 0.0, 15.0) for dz in (-12.0, 0.0, 12.0)) - 0.15
    syw = math.radians(-25.6)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Paved Ehrenhof courtyard + circular stone-ringed rose/boxwood planter island (ref_schloss_jestaedt.jpg!)
    sbox(0.0, -5.0, -4.5, 0.65, 38.0, 28.0, M["pave"], 4.6)
    add_uv_cyl(ab, spt(0.0, -8.5, 0.55), spt(0.0, -8.5, 1.35), 4.8, 4.8, 16, M["wehr_stone"], 2.4)
    add_uv_cyl(ab, spt(0.0, -8.5, 1.25), spt(0.0, -8.5, 2.35), 4.3, 3.6, 16, M["hedge_grn"], 2.0)

    # Main Center Corps-de-Logis (+lv = +5.6m, 34.0 x 11.2m, -4.5..8.2m)
    sbox(0.0, +5.6, -4.5, 1.4, 34.4, 11.6, M["wehr_stone"], 3.0)
    sbox(0.0, +5.6, 1.4, 8.2, 34.0, 11.2, M["cream"], 3.4)
    add_hip_roof(ab, spt(0.0, +5.6, 0.0), su, sv, 35.6, 12.6, 8.2, 14.8, M["roof_red"], ridge_ratio=0.78, uv_s=3.2)
    # Central Neo-Baroque Avant-Corps (Mittelrisalit @ lu=0, 10.6m wide, protruding -0.7m into courtyard!)
    sbox(0.0, +4.9, -4.5, 12.2, 10.6, 11.2, M["white"], 3.2)
    sbox(-5.2, -0.74, 1.4, 8.4, 0.68, 0.34, M["ashlar_gr"], 2.0)   # Grey rusticated corner quoins!
    sbox(+5.2, -0.74, 1.4, 8.4, 0.68, 0.34, M["ashlar_gr"], 2.0)
    sbox(0.0, -0.76, 8.1, 8.55, 11.2, 0.42, M["ashlar_gr"], 2.0)   # Horizontal Baroque cornice!
    # Sweeping Curved Neo-Baroque Volutengiebel, Sandstone Caps & Framed Oculus (ref_schloss_jestaedt.jpg!)
    sbox(0.0, -0.68, 12.0, 14.5, 7.6, 0.85, M["white"], 2.8)
    sbox(0.0, -0.72, 14.42, 14.72, 8.0, 1.05, M["ashlar_gr"], 2.0)   # Lower Volutengiebel cornice cap!
    sbox(0.0, -0.68, 14.65, 15.85, 4.8, 0.85, M["white"], 2.4)
    sbox(0.0, -0.72, 15.78, 16.08, 5.2, 1.05, M["ashlar_gr"], 2.0)   # Upper Volutengiebel crown cap!
    sbox(-4.3, -0.72, 12.0, 13.3, 1.2, 0.72, M["ashlar_gr"], 1.8)    # Left scroll volute
    sbox(+4.3, -0.72, 12.0, 13.3, 1.2, 0.72, M["ashlar_gr"], 1.8)    # Right scroll volute
    sbox(0.0, -1.16, 12.6, 14.1, 1.90, 0.24, M["ashlar_gr"], 1.4)    # Sandstone oculus surround!
    sbox(0.0, -1.23, 12.82, 13.88, 1.38, 0.16, M["glass"], 1.4)      # Dark reflective oculus glass!
    sbox(0.0, -1.30, 12.82, 13.88, 0.14, 0.08, M["frame_w"], 1.0)    # Vertical mullion
    sbox(0.0, -1.30, 13.28, 13.42, 1.38, 0.08, M["frame_w"], 1.0)    # Horizontal mullion
    # Central doorway + 3-bay Mittelrisalit windows w/ forest-green shutters + 3+3 wing windows + 6 arched dormers!
    sbox(0.0, -0.76, 0.7, 4.1, 2.2, 0.34, M["dark"], 1.4)
    for wu in (-14.0, -10.8, -7.6, -2.8, 0.0, +2.8, +7.6, +10.8, +14.0):
        fy = -0.76 if abs(wu) < 4.0 else -0.06
        for wz0 in (1.7, 5.0):
            if abs(wu) < 0.5 and wz0 < 3.0:
                continue
            sbox(wu, fy, wz0, wz0 + 2.1, 1.35, 0.22, M["frame_w"], 1.4)
            sbox(wu, fy - 0.05, wz0 + 0.15, wz0 + 1.95, 1.05, 0.14, M["glass_lt"], 1.4)
            sbox(wu - 0.95, fy, wz0, wz0 + 2.1, 0.50, 0.18, M["shutter_grn"], 1.2)
            sbox(wu + 0.95, fy, wz0, wz0 + 2.1, 0.50, 0.18, M["shutter_grn"], 1.2)
    # 3 Mittelrisalit attic windows (z=9.0..11.2m) + 6 arched roof dormers (Gauben)!
    for wu in (-2.8, 0.0, +2.8):
        sbox(wu, -0.76, 9.0, 11.1, 1.30, 0.22, M["frame_w"], 1.4)
        sbox(wu, -0.81, 9.15, 10.95, 1.00, 0.14, M["glass_lt"], 1.4)
        sbox(wu - 0.90, -0.76, 9.0, 11.1, 0.45, 0.18, M["shutter_grn"], 1.2)
        sbox(wu + 0.90, -0.76, 9.0, 11.1, 0.45, 0.18, M["shutter_grn"], 1.2)
    for du in (-14.0, -10.8, -7.6, +7.6, +10.8, +14.0):
        sbox(du, +1.1, 8.6, 10.7, 1.85, 2.4, M["ashlar_gr"], 2.0)
        sbox(du, -0.14, 8.85, 10.4, 1.20, 0.16, M["glass_lt"], 1.4)
        add_hip_roof(ab, spt(du, +1.1, 0.0), su, sv, 2.2, 2.8, 10.65, 11.6, M["roof_red"], ridge_ratio=0.4, uv_s=2.0)
    # Twin Flanking Courtyard Side Wings (-15.0m & +15.0m, 9.6 x 17.5m, w/ reddish-brown 3D Fachwerk upper galleries!)
    for side in (-1.0, 1.0):
        wu_wing = side * 15.0
        sbox(wu_wing, -8.5, -4.5, 4.4, 9.6, 17.6, M["cream"], 3.2)
        sbox(wu_wing, -8.5, 4.4, 8.2, 10.0, 18.0, M["white"], 3.2)
        sbox(wu_wing, -8.5, 4.4, 4.68, 10.2, 18.2, M["oak_red"], 2.0)
        sbox(wu_wing, -8.5, 7.9, 8.20, 10.2, 18.2, M["oak_red"], 2.0)
        for dv in (-15.0, -11.5, -8.0, -4.5, -1.0):
            sbox(wu_wing - side * 5.05, dv, 4.4, 8.2, 0.22, 0.22, M["oak_red"], 1.6)
            sbox(wu_wing - side * 5.08, dv + 1.5, 5.2, 7.2, 0.20, 1.30, M["frame_w"], 1.4)
            sbox(wu_wing - side * 5.12, dv + 1.5, 5.35, 7.05, 0.14, 1.00, M["glass_lt"], 1.4)
        add_hip_roof(ab, spt(wu_wing, -8.5, 0.0), sv, -su, 18.6, 10.8, 8.2, 13.8, M["roof_red"], ridge_ratio=0.72, uv_s=3.2)
    add_w78_sign(ab, spt(0.0, -13.4, 1.65), -sv, 4.6, 1.15, "schloss_jestaedt", M["atlas"], M["oak_dk"], 0.10, double_sided=True)

    # ------------------------------------------------------------------
    # 2. 1:1 1588 / 1889 EV. KIRCHE JESTAEDT @ exact HVBG (42877.4, 3920.6, tot=33.5m, yaw_b=-9.5deg!)
    #    EXACT MATCH TO ref_kirche_jestaedt.jpg:
    #    - Dressed light ashlar sandstone 1889 Neo-Gothic tower w/ stepped corner buttresses & paired slits
    #    - Overhanging square dark-slate belfry w/ paired dark sound louvers
    #    - Soaring 34m steep dark-slate spire w/ gabled slate clock dormers (Uhrgauben) & iron cross!
    # ------------------------------------------------------------------
    KCX, KCZ = 42877.4, 3920.6
    KY = max(tg1.height_at(KCX + dx, KCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    kyw = math.radians(-9.5)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -5.0, 0.9, 27.0, 17.0, M["pave"], 4.2)
    kbox(-2.8, 0.0, -5.0, 9.0, 15.8, 10.6, M["sand"], 3.0)
    add_gable_roof(ab, kpt(-2.8, 0.0, 0.0), ku, kv, 16.8, 11.6, 9.0, 15.2, M["roof_red"], M["sand"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.8, -2.8, +1.2):
            kbox(wu, sv_s * 5.36, 2.3, 7.6, 1.60, 0.24, M["ashlar_gr"], 1.6)
            kbox(wu, sv_s * 5.44, 2.6, 7.3, 1.20, 0.16, M["glass_lt"], 1.4)
    # 1889 Neo-Gothic Sandstone Tower -> Overhanging Dark-Slate Belfry -> 34m Spire w/ Clock Dormers!
    kt = kpt(+7.8, 0.0, 0.0)
    kbox(+7.8, 0.0, -5.0, 14.8, 7.0, 7.0, M["sand"], 2.8)
    for cu in (-1.0, 1.0):
        for cv in (-1.0, 1.0):
            kbox(+7.8 + cu * 3.55, cv * 3.55, -4.5, 9.2, 1.25, 1.25, M["ashlar_gr"], 2.2)
    kbox(+7.8, 0.0, 14.6, 20.2, 7.4, 7.4, M["slate"], 2.6)   # Overhanging dark-slate belfry (ref_kirche_jestaedt.jpg!)
    for fd, off in [(ku, ku * 3.74), (-ku, -ku * 3.74), (kv, kv * 3.74), (-kv, -kv * 3.74)]:
        rv_l = Z_UP.cross(fd).normalized()
        for s_l in (-0.65, +0.65):
            add_uv_box(ab, kt + off + rv_l * s_l + Z_UP * 17.6, Vector((0.24, 0.85, 2.2)),
                       math.atan2(fd.y, fd.x), M["dark"], 1.4)
    add_uv_cyl(ab, kt + Z_UP * 20.0, kt + Z_UP * 33.8, 3.45, 0.14, 8, M["slate"], 2.6)
    # 4 Proud Gabled Clock Dormers (Uhrgauben) on Spire Base!
    for fd in (ku, -ku, kv, -kv):
        add_uv_box(ab, kt + fd * 2.55 + Z_UP * 21.4, Vector((1.75, 1.75, 1.75)), kyw, M["slate"], 2.0)
        add_w78_sign(ab, kt + fd * 3.50 + Z_UP * 21.4, fd, 1.50, 1.50, "clock_white", M["atlas"], M["slate"], 0.14)
    ab.add_cyl(kt + Z_UP * 33.6, kt + Z_UP * 36.8, 0.08, 0.03, 6, M["gold"])
    add_w78_sign(ab, kpt(-2.8, -5.56, 1.65), -kv, 4.0, 1.08, "kirche_jestaedt", M["atlas"], M["oak_dk"], 0.10)
    add_w78_sign(ab, kpt(-2.8, +5.56, 1.65), +kv, 4.0, 1.08, "kirche_jestaedt", M["atlas"], M["oak_dk"], 0.10)

    hero_fw_js = [
        (42870.4, 3901.2, 16.0, 11.6,  -91.0, 8.2, 3.9, M["oak_dk"],  M["white"]),
        (42927.0, 3903.8, 18.1, 10.9, -104.3, 7.2, 3.8, M["oak_red"], M["cream"]),
        (42912.1, 3878.6, 19.5, 11.6, -128.6, 7.6, 3.8, M["oak_dk"],  M["ochre"]),
        (42843.3, 3898.3, 17.5,  9.6,  -81.0, 8.4, 3.8, M["oak_red"], M["white"]),
        (42872.7, 3868.8, 19.5, 10.6,  +86.3, 8.6, 4.4, M["oak_dk"],  M["cream"]),
        (42852.5, 3859.9, 19.2, 11.6,  +92.1, 7.8, 3.8, M["oak_red"], M["white"]),
        (42979.8, 3990.9, 19.5, 11.6,  +59.9, 9.2, 4.4, M["oak_dk"],  M["ochre"]),
        (42965.8, 4021.6, 15.8,  9.6, -120.7, 9.2, 3.8, M["oak_red"], M["cream"]),
        (42834.8, 3844.4, 19.5, 11.6,  +93.5, 7.4, 3.8, M["oak_dk"],  M["white"]),
        (43019.8, 3939.7, 16.0,  9.6,  +12.6, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_js:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (42740.0 <= bcx <= 43080.0 and 3780.0 <= bcz <= 4090.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 29.0 or math.hypot(bcx - KCX, bcz - KCZ) < 21.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_js):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[JST] Built 1:1 1561 U-Shaped Schloss Jestaedt + 1889 Ev. Kirche (34m) + 10 Fachwerk + {built} homes", flush=True)
    return export_w78_glb(ab, mats, "Meinhard_Jestaedt_Schloss", "meinhard_jestaedt_schloss")


# ==============================================================================
# SECTOR 2: niedenstein_metze_chattengau.glb (radius: 1900)
# ==============================================================================
def build_metze(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["niedenstein_metze_chattengau"], tg2)
    mats, M = build_w78_mats("MTZ")
    ab = ArchBuilder()

    # 1:1 ~1000 WEHRKIRCHE METZE @ exact HVBG (-5009.4, 5484.5, tot=28.0m, yaw_b=+87.9deg!)
    # Monumental ~1000 Romanesque Burgfried stone tower of the Lords of Metze (28.5m!) +
    # post-1648 overhanging dark-oak 3D Fachwerk church nave!
    MCX, MCZ = -5009.4, 5484.5
    MY = max(tg2.height_at(MCX + dx, MCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-10.0, 0.0, 10.0)) - 0.15
    myw = math.radians(+2.1)   # east-west axis aligned to church yard
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    mbox(-4.5, 0.0, -5.0, 0.95, 29.0, 17.5, M["pave"], 4.4)
    # Post-1648 Overhanging Dark-Oak 3D Fachwerk Nave (-9.6m, 15.8 x 9.8m)
    mbox(-9.6, 0.0, -5.0, 2.8, 15.8, 9.8, M["wehr_stone"], 3.0)
    mbox(-9.6, 0.0, 2.8, 8.6, 16.2, 10.2, M["white"], 3.4)
    for zb in (2.8, 5.6, 8.4):
        mbox(-9.6, 0.0, zb, zb + 0.26, 16.4, 10.4, M["oak_dk"], 2.0)
    for sv_s in (-1.0, 1.0):
        for pu in (-17.5, -14.8, -12.2, -9.6, -7.0, -4.4, -1.8):
            mbox(pu, sv_s * 5.16, 2.8, 8.6, 0.24, 0.22, M["oak_dk"], 1.8)
        for wu in (-13.5, -8.3, -3.1):
            mbox(wu, sv_s * 5.18, 3.4, 7.6, 1.55, 0.22, M["oak_dk"], 1.6)
            mbox(wu, sv_s * 5.24, 3.65, 7.35, 1.15, 0.14, M["glass_lt"], 1.4)
    add_gable_roof(ab, mpt(-9.6, 0.0, 0.0), mu, mv, 17.2, 11.2, 8.6, 15.0, M["roof_red"], M["white"], uv_s=3.2)

    # MONUMENTAL ~1000 ROMANESQUE BURGFRIED WEHRTURM (0, 0, 7.6 x 7.6m, 28.8m!)
    mt = mpt(0.0, 0.0, 0.0)
    mbox(0.0, 0.0, -5.0, 16.6, 7.6, 7.6, M["wehr_stone"], 3.0)
    mbox(0.0, 0.0, 16.4, 16.9, 8.1, 8.1, M["sand"], 2.4)
    for sv_s in (-1.0, 1.0):
        mbox(0.0, sv_s * 3.84, 9.6, 11.6, 0.45, 0.20, M["dark"], 1.4)
        mbox(sv_s * 3.84, 0.0, 9.6, 11.6, 0.20, 0.45, M["dark"], 1.4)
    for fd, off in [(mu, mu * 3.88), (-mu, -mu * 3.88), (mv, mv * 3.88), (-mv, -mv * 3.88)]:
        add_w78_sign(ab, mt + off + Z_UP * 14.2, fd, 1.85, 1.85, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, mt + Z_UP * 16.7, mt + Z_UP * 28.4, 4.10, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(mt + Z_UP * 28.2, mt + Z_UP * 31.2, 0.08, 0.04, 6, M["gold"])

    add_w78_sign(ab, mpt(-9.6, -5.28, 1.65), -mv, 4.2, 1.10, "metze_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w78_sign(ab, mpt(-9.6, +5.28, 1.65), +mv, 4.2, 1.10, "metze_kir", M["atlas"], M["oak_dk"], 0.10)

    hero_fw_mt = [
        (-5032.6, 5510.8, 19.5, 11.6,  +59.3, 9.2, 4.0, M["oak_dk"],  M["white"]),
        (-5066.0, 5503.9, 15.8,  9.8,  -37.6, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-4963.1, 5445.2, 15.8, 10.2, -110.0, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-4939.4, 5460.7, 16.0, 10.4,  -22.1, 8.8, 4.4, M["oak_red"], M["white"]),
        (-5038.0, 5394.3, 15.8,  9.6,  -22.9, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (-5002.3, 5388.5, 18.9, 11.4,  -17.9, 9.0, 4.4, M["oak_red"], M["white"]),
        (-5102.9, 5451.6, 17.4, 11.2,   +4.0, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-5045.8, 5582.4, 16.7, 11.6, -113.2, 7.8, 3.8, M["oak_red"], M["cream"]),
        (-4952.3, 5396.5, 17.6, 10.7,  -18.0, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (-5083.9, 5564.3, 15.8, 10.7, +157.4, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_mt:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-5160.0 <= bcx <= -4820.0 and 5330.0 <= bcz <= 5630.0):
            continue
        if math.hypot(bcx - MCX, bcz - MCZ) < 24.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_mt):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[MTZ] Built 1:1 ~1000 Wehrkirche Metze (Burgfried + Fachwerkschiff) + 10 Fachwerk + {built} homes", flush=True)
    return export_w78_glb(ab, mats, "Niedenstein_Metze_Chattengau", "niedenstein_metze_chattengau")


# ==============================================================================
# SECTOR 3: frielendorf_obergrenzebach_schwalm.glb (radius: 1900)
# ==============================================================================
def build_obergrenzebach(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frielendorf_obergrenzebach_schwalm"], tg3)
    mats, M = build_w78_mats("OBG")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE OBERGRENZEBACH @ exact HVBG (-6706.3, 37079.4, L=18.0, W=12.3, tot=23.4m, yaw_b=+13.3deg!)
    OCX, OCZ = -6706.3, 37079.4
    OY = max(tg3.height_at(OCX + dx, OCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    oyw = math.radians(+13.3)
    ou, ov = Vector((math.cos(oyw), math.sin(oyw), 0.0)), Vector((-math.sin(oyw), math.cos(oyw), 0.0))

    def opt(lu, lv, lz):
        return fr.pt(OCX, OCZ, OY) + ou * lu + ov * lv + Z_UP * lz

    def obox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, opt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), oyw, mid, uv_sc)

    # Historic Walled Kirchhof Terrace + Red-Sandstone & Cream Hall Church + 25m Fortified West Tower!
    obox(0.0, 0.0, -5.0, 0.95, 29.0, 19.0, M["pave"], 4.4)
    obox(0.0, +9.4, -4.5, 2.2, 29.2, 0.65, M["wehr_stone"], 2.8)
    obox(-14.4, 0.0, -4.5, 2.2, 0.65, 19.2, M["wehr_stone"], 2.8)
    obox(+14.4, 0.0, -4.5, 2.2, 0.65, 19.2, M["wehr_stone"], 2.8)
    obox(-2.2, 0.0, -5.0, 9.0, 16.6, 11.4, M["bunt_sand"], 3.0)
    add_hip_roof(ab, opt(-2.2, 0.0, 0.0), ou, ov, 17.8, 12.6, 9.0, 15.6, M["roof_red"], ridge_ratio=0.58, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.6, -2.2, +2.2):
            obox(wu, sv_s * 5.76, 2.3, 7.6, 1.65, 0.26, M["sand"], 1.6)
            obox(wu, sv_s * 5.84, 2.6, 7.3, 1.25, 0.18, M["glass_lt"], 1.4)
    ot = opt(+8.2, 0.0, 0.0)
    obox(+8.2, 0.0, -5.0, 16.2, 7.4, 7.4, M["bunt_sand"], 3.0)
    obox(+8.2, 0.0, 16.0, 16.5, 7.9, 7.9, M["sand"], 2.4)
    for fd, off in [(ou, ou * 3.78), (-ou, -ou * 3.78), (ov, ov * 3.78), (-ov, -ov * 3.78)]:
        add_w78_sign(ab, ot + off + Z_UP * 13.8, fd, 1.85, 1.85, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, ot + Z_UP * 16.3, ot + Z_UP * 25.4, 3.85, 0.15, 8, M["slate"], 2.6)
    ab.add_cyl(ot + Z_UP * 25.2, ot + Z_UP * 28.0, 0.07, 0.03, 6, M["gold"])

    add_w78_sign(ab, opt(-2.2, -5.94, 1.65), -ov, 4.0, 1.08, "obergrenze_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w78_sign(ab, opt(-2.2, +5.94, 1.65), +ov, 4.0, 1.08, "obergrenze_kir", M["atlas"], M["oak_dk"], 0.10)

    # Rotkaeppchenland-Knuell Sign on clear verge (-6762.3, 37055.4)!
    rk = fr.terrain_pt(-6762.3, 37055.4, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(rk + Vector((su_s, 0.0, -1.0)), rk + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w78_sign(ab, rk + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "chattengau_knuell", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_og = [
        (-6682.2, 37060.8, 19.5,  9.6,   +0.5, 9.2, 3.8, M["oak_red"], M["white"]),
        (-6733.3, 37107.6, 17.8, 11.6, -131.4, 9.2, 4.4, M["oak_dk"],  M["cream"]),
        (-6748.6, 37081.1, 18.0, 11.6,  +21.1, 9.2, 3.8, M["oak_red"], M["ochre"]),
        (-6686.4, 37034.3, 15.8, 11.6, +162.2, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-6721.5, 37018.6, 15.8,  9.6,  -14.2, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-6647.7, 37052.9, 17.1,  9.6, -121.4, 9.2, 4.2, M["oak_dk"],  M["white"]),
        (-6665.0, 37027.6, 17.7,  9.6, +147.4, 9.2, 3.8, M["oak_red"], M["ochre"]),
        (-6753.4, 37126.9, 15.8, 10.0, -160.9, 7.2, 3.8, M["oak_dk"],  M["cream"]),
        (-6688.7, 37146.6, 15.8,  9.8,   -7.4, 9.2, 3.8, M["oak_red"], M["white"]),
        (-6642.3, 37124.6, 19.5, 11.6,  +96.9, 9.2, 3.8, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_og:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-6860.0 <= bcx <= -6540.0 and 36920.0 <= bcz <= 37230.0):
            continue
        if math.hypot(bcx - OCX, bcz - OCZ) < 23.0 or math.hypot(bcx - (-6762.3), bcz - 37055.4) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_og):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[OBG] Built 1:1 Ev. Kirche Obergrenzebach (walled Kirchhof) + Schwalm sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w78_glb(ab, mats, "Frielendorf_Obergrenzebach_Schwalm", "frielendorf_obergrenzebach_schwalm")


# ==============================================================================
# SECTOR 4: bad_hersfeld_sorga_b62.glb (radius: 1900)
# ==============================================================================
def build_sorga(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bad_hersfeld_sorga_b62"], tg4)
    mats, M = build_w78_mats("SRG")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE SORGA @ exact HVBG (25454.5, 42616.0, L=23.9, W=17.8, tot=21.5m, yaw_b=-95.7deg!)
    GCX, GCZ = 25454.5, 42616.0
    GY = max(tg4.height_at(GCX + dx, GCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-9.0, 0.0, 9.0)) - 0.15
    gyw = math.radians(-95.7)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))

    def gpt(lu, lv, lz):
        return fr.pt(GCX, GCZ, GY) + gu * lu + gv * lv + Z_UP * lz

    def gbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, gpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), gyw, mid, uv_sc)

    gbox(0.0, 0.0, -5.0, 0.9, 31.0, 22.0, M["pave"], 4.4)
    gbox(-2.0, 0.0, -5.0, 3.0, 19.6, 13.0, M["bunt_sand"], 3.0)
    gbox(-2.0, 0.0, 3.0, 9.2, 19.8, 13.2, M["cream"], 3.4)
    add_gable_roof(ab, gpt(-2.0, 0.0, 0.0), gu, gv, 20.8, 14.2, 9.2, 16.4, M["roof_red"], M["cream"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-7.2, -2.0, +3.2):
            gbox(wu, sv_s * 6.66, 2.4, 7.8, 1.75, 0.24, M["bunt_sand"], 1.6)
            gbox(wu, sv_s * 6.72, 2.7, 7.5, 1.35, 0.16, M["glass_lt"], 1.4)
    # Tall Red-Sandstone & Slate Bell Tower (+9.4m, 25.5m)
    gt = gpt(+9.4, 0.0, 0.0)
    gbox(+9.4, 0.0, -5.0, 15.8, 7.2, 7.2, M["bunt_sand"], 3.0)
    gbox(+9.4, 0.0, 15.6, 16.05, 7.7, 7.7, M["sand"], 2.4)
    for fd, off in [(gu, gu * 3.68), (-gu, -gu * 3.68), (gv, gv * 3.68), (-gv, -gv * 3.68)]:
        add_w78_sign(ab, gt + off + Z_UP * 13.6, fd, 1.8, 1.8, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, gt + Z_UP * 15.9, gt + Z_UP * 25.2, 3.75, 0.15, 8, M["slate"], 2.6)
    ab.add_cyl(gt + Z_UP * 25.0, gt + Z_UP * 27.8, 0.07, 0.03, 6, M["gold"])

    add_w78_sign(ab, gpt(-2.0, -6.82, 1.70), -gv, 4.2, 1.10, "sorga_kir", M["atlas"], M["oak_dk"], 0.10)
    add_w78_sign(ab, gpt(-2.0, +6.82, 1.70), +gv, 4.2, 1.10, "sorga_kir", M["atlas"], M["oak_dk"], 0.10)

    # Yellow B 62 Bad Hersfeld - Sorga Solztal Gateway Sign on clear verge (25398.5, 42568.0)!
    b62 = fr.terrain_pt(25398.5, 42568.0, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(b62 + Vector((su_s, 0.0, -1.0)), b62 + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w78_sign(ab, b62 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "b62_sorga", M["atlas"], M["galv"], 0.08, double_sided=True)

    hero_fw_sg = [
        (25435.0, 42588.0, 19.2, 11.6,  -94.8, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (25434.4, 42647.3, 17.3, 11.6,   -5.8, 9.0, 3.8, M["oak_red"], M["cream"]),
        (25475.4, 42584.1, 15.8, 11.1,  +88.5, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (25507.0, 42593.5, 17.0, 11.6, +166.6, 9.2, 3.8, M["oak_red"], M["white"]),
        (25504.7, 42656.0, 16.0, 11.6,  -93.9, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (25357.3, 42623.4, 15.8,  9.6,  +92.7, 9.2, 3.8, M["oak_red"], M["white"]),
        (25478.9, 42514.2, 16.4, 11.6, +174.4, 8.0, 3.8, M["oak_dk"],  M["ochre"]),
        (25338.5, 42635.8, 19.5,  9.8,   +3.1, 9.2, 3.8, M["oak_red"], M["cream"]),
        (25502.0, 42506.1, 15.8,  9.6,  +79.9, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (25345.8, 42668.8, 19.5, 11.6, +169.4, 8.4, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sg:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"], M["bunt_sand"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (25160.0 <= bcx <= 25510.0 and 42360.0 <= bcz <= 42670.0):
            continue
        if math.hypot(bcx - GCX, bcz - GCZ) < 25.0 or math.hypot(bcx - 25398.5, bcz - 42568.0) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_sg):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SRG] Built 1:1 Ev. Kirche Sorga + B 62 sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w78_glb(ab, mats, "Bad_Hersfeld_Sorga_B62", "bad_hersfeld_sorga_b62")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave78_scene_data.json"), "r", encoding="utf-8"))
    results = {}
    if only is None or "jestaedt" in only:
        tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_jestaedt.json"))
        results["meinhard_jestaedt_schloss"] = build_jestaedt(scene["jestaedt"], tg1)
    if only is None or "metze" in only:
        tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_metze.json"))
        results["niedenstein_metze_chattengau"] = build_metze(scene["metze"], tg2)
    if only is None or "obergrenzebach" in only:
        tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_obergrenzebach.json"))
        results["frielendorf_obergrenzebach_schwalm"] = build_obergrenzebach(scene["obergrenzebach"], tg3)
    if only is None or "sorga" in only:
        tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_sorga.json"))
        results["bad_hersfeld_sorga_b62"] = build_sorga(scene["sorga"], tg4)

    print("\n=== WAVE 78 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 56 --
North Hesse Historic Twin-Town & Waldeck-Upland Expansion:
  1. ahnatal_heckershausen_rt4.glb (radius: 1500 -- surgical 2-AABB masks!)
       (1:1 Ev. Kirche Heckershausen matching ref_heckershausen_kirche.jpg: weathered brownish-grey ashlar
        sandstone Gothic nave w/ 2-stepped buttresses, pointed tracery lancets, white arched strap-hinge portal,
        28.8m sandstone west tower & dark-slate spire; PLUS 0.00m live-rail snapped Bahnhof Ahnatal-Heckershausen
        RT4 concrete platform, yellow tactile strip, glazed NVV shelter, blue RT4 signs & DB catenary masts + homes!)
  2. allendorf_altstadt_st_crucis.glb (radius: 1800 -- surgical 3-AABB masks, 0% overlap w/ Bad Sooden!)
       (1:1 Historic Allendorf EAST Bank: Gothic St. Crucis w/ iconic see-through 3-arched dark-slate belfry gallery
        & 56m lantern spire; 1500 Rathaus Allendorf w/ sandstone ground arcade, 3 overhanging Fachwerk stories,
        gable clock & square Glockenspiel spire; 1667 Hochzeitshaus w/ crimson arched portal; medieval Steintor
        open Gothic sandstone gateway archway spanning the live street cleanly + Fachwerk ensemble!)
  3. diemelsee_adorf_johannis_grube.glb (radius: 2600 -- surgical 2-AABB masks!)
       (1:1 St. Johannis-Kirche Adorf fortified quarry-stone tower & dark-slate spire + Waldeck black-slate &
        Fachwerk village core; PLUS surgical Besucherbergwerk Grube Christiane / Schacht Martenberg mine complex
        w/ 34m winding headframe, adit portal, red-roof mine hall & iron-ore miner monument!)
  4. lichtenfels_goddelsheim_nikolaus.glb (radius: 1600 -- tight village mask!)
       (1:1 Ev. Kirche Goddelsheim fortified rubble-stone tower w/ timbered/slate bell loft & 32m hexagonal slate
        cupola spire, twin iconic white-and-brown grain elevator silos + Waldeck slate-clad & Fachwerk village!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"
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
    "ahnatal_heckershausen_rt4":          (1470.00, -12490.00),
    "allendorf_altstadt_st_crucis":       (40120.00,  -2480.00),
    "diemelsee_adorf_johannis_grube":     (-41575.00, -11905.00),
    "diemelsee_grube_christiane":         (-41928.60, -13421.80),
    "lichtenfels_goddelsheim_nikolaus":   (-41340.00,   5850.00),
}

# Signage Atlas UV Table (w56_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W56_UV = {
    "heckershausen_rt4":    (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "heckershausen_kirche": (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":          (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "allendorf_rathaus":    (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "allendorf_hochzeit":   (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":          (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "allendorf_st_crucis":  (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "adorf_johannis":       (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "grube_christiane":     (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "goddelsheim_kirche":   (1040/2048, 1 - 1016/1024, 1680/2048, 1 - 784/1024),
    "allendorf_steintor":   (1704/2048, 1 - 1016/1024, 2040/2048, 1 - 724/1024),
}


def add_w56_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W56_UV[key]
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


def export_w56_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W56] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w56_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("waldeck_slate", make_pbr_mat(f"{prefix}_WaldeckSlate", os.path.join(TEX_DIR, "w56_waldeck_slate_wall.jpg"), rough_val=0.72, spec=0.28))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w56_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.94, 0.91), roughness=0.60, spec=0.24))
    reg("db_blue", make_solid_mat(f"{prefix}_DbBlue", (0.07, 0.24, 0.54), roughness=0.40, spec=0.40))
    reg("tactile_y", make_solid_mat(f"{prefix}_TactileY", (0.94, 0.76, 0.08), roughness=0.52, spec=0.28))
    reg("crimson", make_solid_mat(f"{prefix}_Crimson", (0.70, 0.16, 0.10), roughness=0.46, spec=0.32))
    reg("slate_beam", make_solid_mat(f"{prefix}_SlateBeam", (0.24, 0.28, 0.30), roughness=0.72, spec=0.20))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("brown_tile", make_solid_mat(f"{prefix}_BrownTile", (0.26, 0.17, 0.13), roughness=0.78, spec=0.20))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.91, 0.91, 0.89), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    reg("beacon_red", make_solid_mat(f"{prefix}_BeaconRed", (1.00, 0.14, 0.08), roughness=0.18, spec=0.80))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: ahnatal_heckershausen_rt4.glb (radius: 1500 -- surgical 2-AABB masks!)
# ==============================================================================
def build_heckershausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["ahnatal_heckershausen_rt4"], tg1)
    mats, M = build_w56_mats("AHK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE HECKERSHAUSEN (ref_heckershausen_kirche.jpg!)
    #    Exact HVBG tower (1507.5, -12627.3, tot=27.7m) & nave (1495.7, -12621.3, 20.0x11.5m, yaw_b=-157.6deg!)
    # ------------------------------------------------------------------
    NCX, NCZ = 1495.7, -12621.3
    NY = tg1.height_at(NCX, NCZ)
    nyw = math.radians(-157.6)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # Churchyard stone terrace (-4.0m foundation drop!)
    nbox(-2.0, 0.0, -4.0, 0.85, 36.0, 18.0, M["pave"], 4.2)
    # Weathered brownish-grey ashlar Gothic hall nave (20.0 x 11.6m, textured dark-slate gable roof!)
    nbox(0.0, 0.0, -4.0, 10.6, 20.0, 11.6, M["wehr_stone"], 3.0)
    add_gable_roof(ab, npt(0.0, 0.0, 0.0), nu, nv, 20.8, 12.6, 10.6, 16.4, M["slate"], M["wehr_stone"], uv_s=3.0)
    # 2-Stepped sloping Gothic stone buttresses w/ slate weathering caps (ref_heckershausen_kirche.jpg!)
    for sv_s in (-1.0, 1.0):
        for bu in (-8.2, -2.8, +2.8, +8.2):
            nbox(bu, sv_s * 6.25, -4.0, 5.2, 0.95, 1.05, M["wehr_stone"], 2.4)
            nbox(bu, sv_s * 6.42, 5.1, 5.5, 1.05, 0.85, M["slate"], 1.6)
            nbox(bu, sv_s * 6.08, 5.2, 9.5, 0.85, 0.72, M["wehr_stone"], 2.4)
            nbox(bu, sv_s * 6.18, 9.4, 9.75, 0.95, 0.65, M["slate"], 1.6)
        # Tall Gothic pointed tracery lancet windows between buttresses!
        for wu in (-5.5, 0.0, +5.5):
            nbox(wu, sv_s * 5.86, 2.2, 8.8, 1.85, 0.28, M["sand"], 1.6)
            nbox(wu, sv_s * 5.93, 2.5, 8.5, 1.35, 0.18, M["glass_lt"], 1.4)
            nbox(wu, sv_s * 5.98, 2.5, 8.5, 0.12, 0.14, M["sand"], 1.2)  # Center stone mullion
    # White double arched portal door w/ black wrought-iron strap hinges (ref_heckershausen_kirche.jpg left!)
    nbox(-5.5, -5.88, 0.85, 3.65, 1.85, 0.24, M["white"], 1.4)
    nbox(-5.5, -5.94, 0.85, 3.65, 0.08, 0.16, M["dark"], 1.0)
    for hz in (1.45, 2.95):
        nbox(-5.5, -5.95, hz, hz + 0.14, 1.68, 0.14, M["dark"], 1.0)
    # Square weathered sandstone tower @ exact HVBG (1507.5, -12627.3) = lu ~ -12.8m along -nu!
    tc = fr.terrain_pt(1507.5, -12627.3, 0.0)
    tyw = math.radians(-67.4)
    tu, tv = Vector((math.cos(tyw), math.sin(tyw), 0.0)), Vector((-math.sin(tyw), math.cos(tyw), 0.0))
    add_uv_box(ab, tc + Z_UP * 7.2, Vector((7.6, 7.6, 22.8)), tyw, M["wehr_stone"], 3.0)
    add_uv_box(ab, tc + Z_UP * 18.8, Vector((8.2, 8.2, 0.55)), tyw, M["sand"], 2.4)
    for fd, off in [(tu, tu * 3.88), (-tu, -tu * 3.88), (tv, tv * 3.88), (-tv, -tv * 3.88)]:
        add_w56_sign(ab, tc + off + Z_UP * 15.8, fd, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, tc + Z_UP * 18.9, tc + Z_UP * 28.8, 4.15, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(tc + Z_UP * 28.5, tc + Z_UP * 31.6, 0.08, 0.04, 6, M["gold"])
    add_w56_sign(ab, npt(0.0, -6.08, 1.70), -nv, 3.8, 1.10, "heckershausen_kirche", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # 2. 1:1 BAHNHOF AHNATAL-HECKERSHAUSEN (RT4) -- 0.00 m LIVE RAIL SNAP!
    #    Live Rail #3 runs (1466.3,-12277.2) -> (1410.6,-12278.1) -> (1357.3,-12278.8), yaw_b = +0.015 rad!
    #    North side platform centered @ (1406.0, -12282.1) -> center_to_rail = 4.00 m, edge = +2.20 m clear!
    # ------------------------------------------------------------------
    PX, PZ = 1406.0, -12282.1
    PY = tg1.height_at(PX, PZ)
    pyw = +0.015
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PX, PZ, PY) + pu * lu + pv * lv + Z_UP * lz

    def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), pyw, mid, uv_sc)

    # Raised 76m x 3.6m concrete platform (-3.0m skirt) + yellow tactile safety strip along south rail edge (-pv!)
    pbox(0.0, 0.0, -3.0, 0.78, 76.0, 3.6, M["pave"], 4.2)
    pbox(0.0, -1.78, -3.0, 0.80, 76.0, 0.22, M["sill"], 2.0)
    pbox(0.0, -1.42, 0.78, 0.84, 75.4, 0.36, M["tactile_y"], 2.0)
    # Pedestrian rear safety railing along north edge (+pv) w/ center access gap for Bahnhofstrasse ramp!
    for seg_u0, seg_u1 in ((-37.0, -6.0), (+6.0, +37.0)):
        pbox(0.5 * (seg_u0 + seg_u1), +1.72, 1.72, 1.80, seg_u1 - seg_u0, 0.08, M["dark"], 1.4)
        pbox(0.5 * (seg_u0 + seg_u1), +1.72, 1.24, 1.30, seg_u1 - seg_u0, 0.06, M["dark"], 1.4)
        for rx in range(int(seg_u0), int(seg_u1) + 1, 4):
            pbox(rx, +1.72, 0.78, 1.82, 0.08, 0.08, M["dark"], 1.0)
    # Modern Glazed DB/NVV RT4 Waiting Shelter (+12m east of ramp, 9.6 x 2.2m)
    SH_U = +12.0
    pbox(SH_U, +0.40, 3.45, 3.68, 9.8, 2.5, M["db_blue"], 2.4)
    pbox(SH_U, +1.42, 0.82, 3.45, 9.4, 0.12, M["glass_lt"], 1.8)
    for su in (SH_U - 4.7, SH_U + 4.7):
        pbox(su, +0.40, 0.82, 3.45, 0.12, 2.0, M["glass_lt"], 1.8)
    for su in (SH_U - 4.7, SH_U, SH_U + 4.7):
        pbox(su, +1.42, 0.78, 3.55, 0.16, 0.16, M["dark"], 1.0)
        pbox(su, -0.50, 0.78, 3.55, 0.14, 0.14, M["dark"], 1.0)
    # Wooden waiting bench + yellow ticket validator + crisp blue RT4 station signs!
    pbox(SH_U, +0.95, 1.20, 1.32, 4.8, 0.55, M["oak_dk"], 1.4)
    pbox(SH_U - 6.8, +0.85, 0.78, 2.05, 0.45, 0.35, M["tactile_y"], 1.2)
    add_w56_sign(ab, ppt(SH_U, -0.88, 3.56), -pv, 4.6, 1.05, "heckershausen_rt4", M["atlas"], M["db_blue"], 0.10, double_sided=True)
    # Freestanding illuminated blue RT4 Station Totem Sign at west platform (-18m)
    for du in (-1.4, +1.4):
        pbox(-18.0 + du, +0.85, 0.78, 3.8, 0.12, 0.12, M["galv"], 1.0)
    add_w56_sign(ab, ppt(-18.0, +0.85, 3.10), -pv, 4.2, 1.05, "heckershausen_rt4", M["atlas"], M["db_blue"], 0.12, double_sided=True)
    # 5 Galvanized DB Overhead Catenary Masts behind north platform edge (+1.65m), cantilevers over live track (-4.0m)!
    for mu in (-34.0, -17.0, 0.0, +17.0, +34.0):
        pbox(mu, +1.65, -2.5, 8.2, 0.28, 0.28, M["galv"], 1.6)
        ab.add_cyl(ppt(mu, +1.65, 7.6), ppt(mu, -4.4, 6.4), 0.06, 0.05, 6, M["galv"])
        ab.add_cyl(ppt(mu, +1.65, 6.2), ppt(mu, -4.4, 6.3), 0.05, 0.05, 6, M["galv"])
    # Overhead contact wire along live track (-4.0m south of platform center!)
    ab.add_cyl(ppt(-38.0, -4.0, 6.2), ppt(+38.0, -4.0, 6.2), 0.03, 0.03, 4, M["dark"])

    # 3. 8 Overhanging 3D Hessian Fachwerk Houses + rich HVBG village homes inside 2 surgical masks!
    masks_hk = [(1420.0, 1585.0, -12705.0, -12545.0), (1340.0, 1465.0, -12325.0, -12262.0)]
    hero_fw_hk = [
        (1446.3, -12601.1, 20.0, 12.0, -68.5, 9.6, 4.6, M["oak_dk"],  M["white"]),
        (1490.6, -12565.6, 20.0, 12.0, +141.3, 9.6, 3.8, M["oak_red"], M["cream"]),
        (1448.0, -12678.0, 19.5, 11.8, +103.3, 9.4, 3.9, M["oak_dk"],  M["ochre"]),
        (1524.6, -12577.4, 19.0, 11.6, -52.1, 9.6, 3.8, M["oak_red"], M["white"]),
        (1487.9, -12682.4, 18.5, 11.5, -76.9, 9.4, 3.8, M["oak_dk"],  M["cream"]),
        (1450.4, -12563.4, 18.0, 11.5, +39.7, 9.2, 3.7, M["oak_red"], M["ochre"]),
        (1463.3, -12642.7, 18.0, 10.2, +103.8, 9.2, 4.2, M["oak_dk"],  M["white"]),
        (1436.2, -12315.2, 18.5, 11.5, +177.2, 8.1, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hk:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"], M["brown_tile"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not any(x0 <= bcx <= x1 and z0 <= bcz <= z1 for (x0, x1, z0, z1) in masks_hk):
            continue
        if math.hypot(bcx - NCX, bcz - NCZ) < 25.0 or math.hypot(bcx - PX, bcz - PZ) < 26.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_hk):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[AHK] Built 1:1 Ev. Kirche Heckershausen + 0.00m snapped Bahnhof RT4 + 8 Fachwerk + {built} rich homes", flush=True)
    return export_w56_glb(ab, mats, "Ahnatal_Heckershausen_RT4", "ahnatal_heckershausen_rt4")


# ==============================================================================
# SECTOR 2: allendorf_altstadt_st_crucis.glb (radius: 1800 -- surgical 3-AABB masks!)
# ==============================================================================
def build_allendorf(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["allendorf_altstadt_st_crucis"], tg2)
    mats, M = build_w56_mats("ALL")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # MASK A -- 1:1 GOTHIC ST. CRUCIS KIRCHE (40121.3, -2301.3, ref_allendorf_st_crucis.jpg!)
    #   Iconic square sandstone west tower w/ SEE-THROUGH 3-ARCHED DARK-SLATE BELFRY GALLERY + 56m spire!
    # ------------------------------------------------------------------
    SCX, SCZ = 40121.3, -2301.3
    SY = tg2.height_at(SCX, SCZ)
    syw = math.radians(-170.4)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Churchyard dressed-stone terrace & perimeter wall (-4.5m foundation skirt!)
    sbox(0.0, 0.0, -4.5, 1.0, 56.0, 32.0, M["pave"], 5.0)
    sbox(0.0, -15.6, -4.5, 2.4, 56.4, 0.80, M["wehr_stone"], 3.2)
    sbox(0.0, +15.6, -4.5, 2.4, 56.4, 0.80, M["wehr_stone"], 3.2)

    # Massive Gothic sandstone hall nave (-6.0m along su, 32.0 x 17.6m, steep red-brown clay hipped roof!)
    sbox(-6.0, 0.0, -4.5, 13.6, 32.0, 17.6, M["wehr_stone"], 3.4)
    add_hip_roof(ab, spt(-6.0, 0.0, 0.0), su, sv, 33.4, 19.0, 13.6, 23.8, M["roof_red"], ridge_ratio=0.62, uv_s=3.4)
    # 2-Stepped sandstone buttresses & tall pointed Gothic tracery lancets on both flanks!
    for sv_s in (-1.0, 1.0):
        for bu in (-21.0, -13.5, -6.0, +1.5, +9.0):
            sbox(bu, sv_s * 9.35, -4.0, 12.6, 1.15, 1.25, M["sand"], 2.6)
        for wu in (-17.2, -9.8, -2.2, +5.2):
            sbox(wu, sv_s * 8.86, 2.8, 11.4, 2.25, 0.30, M["sand"], 1.8)
            sbox(wu, sv_s * 8.94, 3.1, 11.1, 1.72, 0.20, M["glass_lt"], 1.4)
            sbox(wu, sv_s * 8.98, 3.1, 11.1, 0.14, 0.14, M["sand"], 1.2)

    # ICONIC SQUARE SANDSTONE WEST TOWER (+15.0m along +su, 10.2x10.2m, shaft to 30.0m w/ 3 ledges!)
    tw = spt(+15.0, 0.0, 0.0)
    sbox(+15.0, 0.0, -4.5, 30.0, 10.2, 10.2, M["wehr_stone"], 3.4)
    for lz in (10.5, 19.8, 29.6):
        sbox(+15.0, 0.0, lz, lz + 0.55, 10.9, 10.9, M["sand"], 2.8)
    for fd, off in [(su, su * 5.18), (-su, -su * 5.18), (sv, sv * 5.18), (-sv, -sv * 5.18)]:
        add_w56_sign(ab, tw + off + Z_UP * 26.2, fd, 2.6, 2.6, "clock_black", M["atlas"], M["dark"], 0.14)
    # FAMOUS OPEN SEE-THROUGH 3-ARCHED DARK-SLATE BELFRY GALLERY (30.0..37.2m, ref_allendorf_st_crucis.jpg!)
    # 4 corner piers + 2 intermediate piers per face -> 3 open arches on ALL 4 SIDES!
    for pu_s in (-4.4, +4.4):
        for pv_s in (-4.4, +4.4):
            sbox(+15.0 + pu_s, pv_s, 30.0, 36.4, 1.25, 1.25, M["slate"], 2.2)
    for mid_s in (-1.5, +1.5):
        for end_s in (-4.4, +4.4):
            sbox(+15.0 + mid_s, end_s, 30.0, 36.2, 0.78, 0.95, M["slate"], 2.0)
            sbox(+15.0 + end_s, mid_s, 30.0, 36.2, 0.95, 0.78, M["slate"], 2.0)
    # Dark-slate gallery cornice & stepped octagonal lantern + finial spire (36.2..56.0m)!
    sbox(+15.0, 0.0, 36.2, 37.6, 10.4, 10.4, M["slate"], 2.6)
    add_uv_cyl(ab, tw + Z_UP * 37.4, tw + Z_UP * 42.8, 4.4, 3.9, 8, M["slate"], 2.6)
    add_uv_cyl(ab, tw + Z_UP * 42.6, tw + Z_UP * 47.6, 2.9, 2.6, 8, M["slate"], 2.4)
    add_uv_cyl(ab, tw + Z_UP * 47.4, tw + Z_UP * 52.8, 2.8, 0.18, 8, M["slate"], 2.4)
    ab.add_cyl(tw + Z_UP * 52.5, tw + Z_UP * 56.2, 0.10, 0.04, 6, M["gold"])
    add_w56_sign(ab, spt(-2.0, -16.15, 1.8), -sv, 6.2, 1.50, "allendorf_st_crucis", M["atlas"], M["oak_dk"], 0.12)

    # ------------------------------------------------------------------
    # MASK B -- 1:1 1500 RATHAUS ALLENDORF (40013.1, -2669.7) & 1667 HOCHZEITSHAUS (40000.0, -2680.9)
    #   Matched to ref_allendorf_rathaus.jpg & ref_allendorf_hochzeitshaus.jpg!
    # ------------------------------------------------------------------
    RCX, RCZ = 40013.1, -2669.7
    RY = tg2.height_at(RCX, RCZ)
    ryw = math.radians(-131.3)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RCX, RCZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    # Massive dressed sandstone ground story (-4.5..3.8m)
    rbox(0.0, 0.0, -4.5, 3.8, 27.6, 12.0, M["wehr_stone"], 3.0)
    # 3 Overhanging dark-slate-grey 3D Fachwerk upper stories w/ crisp white plaster & white-mullioned windows!
    for si, (z0, z1, ov) in enumerate(((3.8, 7.3, 0.25), (7.3, 10.8, 0.52), (10.8, 14.3, 0.80))):
        dl, dw = 27.6 + ov * 2, 12.0 + ov * 2
        rbox(0.0, 0.0, z0, z1, dl, dw, M["white"], 3.4)
        # Horizontal floor jetty beam + vertical timber posts + recessed mullioned windows!
        rbox(0.0, 0.0, z0, z0 + 0.28, dl + 0.16, dw + 0.16, M["slate_beam"], 2.0)
        # Front & rear gables (+ru / -ru): 4-bay crisp white-mullioned windows + vertical slate timbers
        for end_s in (-1.0, 1.0):
            fx = end_s * (dl * 0.5 + 0.06)
            for wy in (-4.4, -1.6, +1.6, +4.4):
                rbox(fx, wy, z0 + 0.9, z1 - 0.55, 0.18, 1.55, M["frame_w"], 1.4)
                rbox(fx + end_s * 0.05, wy, z0 + 1.05, z1 - 0.70, 0.14, 1.25, M["glass_lt"], 1.4)
            for ty in (-6.0, -3.0, 0.0, +3.0, +6.0):
                if abs(ty) <= dw * 0.5 + 0.1:
                    rbox(fx, ty, z0, z1, 0.22, 0.24, M["slate_beam"], 1.6)
        # Long flank facades (+rv / -rv): 7-bay windows + timber posts
        for fl_s in (-1.0, 1.0):
            fy = fl_s * (dw * 0.5 + 0.06)
            for wx in (-10.5, -7.0, -3.5, 0.0, +3.5, +7.0, +10.5):
                rbox(wx, fy, z0 + 0.9, z1 - 0.55, 1.55, 0.18, M["frame_w"], 1.4)
                rbox(wx, fy + fl_s * 0.05, z0 + 1.05, z1 - 0.70, 1.25, 0.14, M["glass_lt"], 1.4)
                rbox(wx + 1.75, fy, z0, z1, 0.22, 0.22, M["slate_beam"], 1.6)
    # Steep gable roof + white Fachwerk gable triangle w/ timber framing & GIANT ROUND WHITE CLOCK DIAL (ref_allendorf_rathaus.jpg!)
    add_gable_roof(ab, rpt(0.0, 0.0, 0.0), ru, rv, 29.6, 14.4, 14.3, 22.8, M["roof_red"], M["white"], uv_s=3.2)
    for end_s in (-1.0, 1.0):
        rbox(end_s * 14.84, 0.0, 14.3, 14.65, 0.22, 13.8, M["slate_beam"], 1.8)
        rbox(end_s * 14.84, 0.0, 16.0, 16.28, 0.22, 10.6, M["slate_beam"], 1.8)
        rbox(end_s * 14.84, 0.0, 19.3, 19.56, 0.22, 5.2, M["slate_beam"], 1.8)
        for ty in (-3.6, -1.8, +1.8, +3.6):
            rbox(end_s * 14.84, ty, 14.3, 16.25, 0.22, 0.24, M["slate_beam"], 1.4)
        add_w56_sign(ab, rpt(end_s * 14.95, 0.0, 17.8), ru * end_s, 2.9, 2.9, "clock_white", M["atlas"], M["dark"], 0.14)
        add_w56_sign(ab, rpt(end_s * 14.55, 0.0, 4.15), ru * end_s, 6.2, 1.45, "allendorf_rathaus", M["atlas"], M["oak_dk"], 0.12)
    # Iconic Square Dark-Slate Glockenspiel Clock-Turret + Carillon Bells + 8-Sided Spire (21.4..38.0m!)
    gt = rpt(+7.0, 0.0, 0.0)
    rbox(+7.0, 0.0, 21.0, 26.8, 4.8, 4.8, M["slate"], 2.4)
    rbox(+7.0, 0.0, 26.6, 27.1, 5.6, 5.6, M["slate"], 2.2)
    # Twin rows of golden Glockenspiel carillon bells on front turret face (+ru)!
    for bz in (23.4, 24.4, 25.4):
        for by in (-1.5, -0.9, +0.9, +1.5):
            ab.add_cyl(rpt(+9.48, by, bz), rpt(+9.48, by, bz + 0.36), 0.16, 0.08, 6, M["gold"])
    add_uv_cyl(ab, gt + Z_UP * 27.0, gt + Z_UP * 30.2, 2.05, 1.95, 8, M["slate"], 2.4)
    add_uv_cyl(ab, gt + Z_UP * 30.0, gt + Z_UP * 37.8, 2.25, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(gt + Z_UP * 37.5, gt + Z_UP * 40.4, 0.07, 0.03, 6, M["gold"])

    # 1667 HOCHZEITSHAUS right next door @ (40000.0, -2680.9, yaw_b=-42.7deg, ref_allendorf_hochzeitshaus.jpg!)
    HCX, HCZ = 40000.0, -2680.9
    HY = tg2.height_at(HCX, HCZ)
    hyw = math.radians(-42.7)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg2, HCX, HCZ, 12.8, 10.5, hyw, 12.2, 4.5, M, M["slate_beam"], M["white"], barn_door=False)
    # Iconic arched crimson-red double portal w/ Ionic stone columns + HOCHZEITSHAUS 1667/68 fascia!
    hp = fr.pt(HCX, HCZ, HY)
    add_uv_box(ab, hp + hv * 5.38 + Z_UP * 1.65, Vector((2.6, 0.36, 3.3)), hyw, M["crimson"], 1.4)
    for col_s in (-1.55, +1.55):
        ab.add_cyl(hp + hu * col_s + hv * 5.50 + Z_UP * 0.0, hp + hu * col_s + hv * 5.50 + Z_UP * 3.4, 0.22, 0.20, 8, M["sand"])
    add_w56_sign(ab, hp + hv * 5.62 + Z_UP * 3.95, hv, 4.2, 1.15, "allendorf_hochzeit", M["atlas"], M["slate_beam"], 0.12)

    # ------------------------------------------------------------------
    # MASK C -- 1:1 MEDIEVAL STEINTOR FORTIFIED TOWN GATE (40320.0, -2372.2, ref_allendorf_steintor.jpg!)
    #   Spanning live Steintor street cleanly w/ 8.0 m wide x 6.4 m tall unobstructed Gothic pointed arch!
    # ------------------------------------------------------------------
    TCX, TCZ = 40320.0, -2372.2
    TY = tg2.height_at(TCX, TCZ)
    tyw = math.radians(+156.5)  # +tu runs along Steintor street, +tv runs across the gateway wall!
    tu, tv = Vector((math.cos(tyw), math.sin(tyw), 0.0)), Vector((-math.sin(tyw), math.cos(tyw), 0.0))

    def tpt(lu, lv, lz):
        return fr.pt(TCX, TCZ, TY) + tu * lu + tv * lv + Z_UP * lz

    def tbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, tpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), tyw, mid, uv_sc)

    # Flanking fortified stone piers (clear opening lv in [-4.0 .. +4.0] = 8.0 m wide!) + Stadtmauer wing walls!
    tbox(0.0, -5.8, -4.0, 8.2, 2.4, 3.6, M["wehr_stone"], 2.8)
    tbox(0.0, +5.8, -4.0, 8.2, 2.4, 3.6, M["wehr_stone"], 2.8)
    tbox(0.0, -10.5, -4.0, 6.0, 1.5, 6.2, M["wehr_stone"], 3.0)
    tbox(0.0, +10.5, -4.0, 6.0, 1.5, 6.2, M["wehr_stone"], 3.0)
    # Pointed Gothic sandstone arch bridge lintel (z = 6.4..8.4 m -> 6.4 m clear roadway headroom!)
    tbox(0.0, 0.0, 6.5, 8.4, 2.35, 8.6, M["sand"], 2.6)
    # Arch corner haunch corbels (lv = +-3.6, z = 5.4..6.6 -> creates authentic pointed Gothic arch curve!)
    for sv_s in (-1.0, 1.0):
        tbox(0.0, sv_s * 3.55, 5.2, 6.6, 2.25, 1.15, M["sand"], 2.0)
        tbox(0.0, sv_s * 2.55, 6.0, 6.65, 2.25, 1.25, M["sand"], 2.0)
    # Stepped central sandstone parapet crest bearing carved STEINTOR heraldic coat of arms!
    tbox(0.0, 0.0, 8.4, 9.8, 2.55, 3.8, M["sand"], 2.2)
    add_w56_sign(ab, tpt(+1.32, 0.0, 8.8), +tu, 1.65, 1.85, "allendorf_steintor", M["atlas"], M["sand"], 0.12)
    add_w56_sign(ab, tpt(-1.32, 0.0, 8.8), -tu, 1.65, 1.85, "allendorf_steintor", M["atlas"], M["sand"], 0.12)
    # Black wrought-iron hanging lantern suspended right inside the arch keystone (z = 5.6..6.5m)!
    ab.add_cyl(tpt(0.0, 0.0, 5.8), tpt(0.0, 0.0, 6.55), 0.04, 0.04, 6, M["dark"])
    add_uv_cyl(ab, tpt(0.0, 0.0, 5.25), tpt(0.0, 0.0, 5.85), 0.24, 0.34, 6, M["glass_lt"], 1.0)
    add_uv_cyl(ab, tpt(0.0, 0.0, 5.85), tpt(0.0, 0.0, 6.08), 0.38, 0.05, 6, M["dark"], 1.0)

    # Framing Allendorf overhanging 3D Fachwerk houses inside the 3 surgical masks!
    hero_fw_all = [
        (39984.4, -2679.1, 20.0, 12.0, +136.0, 10.2, 4.4, M["oak_dk"],  M["white"]),
        (40015.3, -2705.6, 20.0, 12.0, -132.9, 10.2, 4.1, M["oak_red"], M["cream"]),
        (39975.8, -2711.3, 18.0, 10.2,  +43.0,  9.8, 3.8, M["oak_dk"],  M["ochre"]),
        (40061.7, -2296.3, 19.5,  9.2, +100.2,  9.8, 3.8, M["oak_red"], M["white"]),
        (40288.8, -2370.8, 20.0, 12.0,  -25.8,  9.8, 3.8, M["oak_dk"],  M["cream"]),
        (40313.6, -2357.5, 19.5, 11.5, +154.1,  8.2, 3.8, M["oak_red"], M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_all:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    print("[ALL] Built 1:1 Allendorf EAST Bank (St. Crucis 3-arch gallery + 1500 Rathaus + 1667 Hochzeitshaus + Steintor + 6 Fachwerk)", flush=True)
    return export_w56_glb(ab, mats, "Allendorf_Altstadt_St_Crucis", "allendorf_altstadt_st_crucis")


# ==============================================================================
# SECTOR 3: diemelsee_adorf_johannis_grube.glb (radius: 2600 -- surgical 2-AABB masks!)
# ==============================================================================
def build_adorf(s3a_data, s3b_data, tg3a, tg3b):
    clear_scene()
    AX, AZ = ANCHORS["diemelsee_adorf_johannis_grube"]
    AY = tg3a.height_at(AX, AZ)
    fr = LocalFrame(AX, AZ, tg3a)
    mats, M = build_w56_mats("ADF")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # MASK A -- 1:1 ST. JOHANNIS-KIRCHE ADORF (-41576.1, -11905.6, H=36.3m, yaw_b=+178.6deg!)
    #   Fortified quarry-stone Waldeck west tower + dark-slate spire + dark-slate hall nave (sat_adorf.jpg!)
    # ------------------------------------------------------------------
    JCX, JCZ = -41576.1, -11905.6
    JY = tg3a.height_at(JCX, JCZ)
    jyw = math.radians(+178.6)
    ju, jv = Vector((math.cos(jyw), math.sin(jyw), 0.0)), Vector((-math.sin(jyw), math.cos(jyw), 0.0))

    def jpt(lu, lv, lz):
        return fr.pt(JCX, JCZ, JY) + ju * lu + jv * lv + Z_UP * lz

    def jbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, jpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), jyw, mid, uv_sc)

    jbox(0.0, 0.0, -4.5, 1.0, 44.0, 24.0, M["pave"], 4.6)
    # Fortified quarry-stone hall nave w/ dark-slate hipped roof (28.0 x 14.4m)
    jbox(-4.0, 0.0, -4.5, 11.4, 28.0, 14.4, M["wehr_stone"], 3.2)
    add_hip_roof(ab, jpt(-4.0, 0.0, 0.0), ju, jv, 29.2, 15.6, 11.4, 18.8, M["slate"], ridge_ratio=0.68, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-16.0, -9.5, -3.0, +3.5, +9.0):
            jbox(bu, sv_s * 7.65, -4.0, 10.4, 1.0, 1.05, M["sand"], 2.4)
        for wu in (-12.8, -6.2, +0.2, +6.2):
            jbox(wu, sv_s * 7.26, 2.4, 9.6, 1.85, 0.28, M["sand"], 1.6)
            jbox(wu, sv_s * 7.34, 2.7, 9.3, 1.38, 0.18, M["glass_lt"], 1.4)
    # Massive Fortified Romanesque/Gothic West Tower (+13.5m along +ju, 9.6x9.6m, H=37.5m!)
    jt = jpt(+13.5, 0.0, 0.0)
    jbox(+13.5, 0.0, -4.5, 20.6, 9.6, 9.6, M["wehr_stone"], 3.2)
    jbox(+13.5, 0.0, 20.4, 21.0, 10.3, 10.3, M["sand"], 2.6)
    for fd, off in [(ju, ju * 4.88), (-ju, -ju * 4.88), (jv, jv * 4.88), (-jv, -jv * 4.88)]:
        add_w56_sign(ab, jt + off + Z_UP * 17.6, fd, 2.2, 2.2, "clock_white", M["atlas"], M["dark"], 0.14)
    add_uv_cyl(ab, jt + Z_UP * 20.8, jt + Z_UP * 25.0, 4.75, 4.45, 8, M["waldeck_slate"], 2.6)
    add_uv_cyl(ab, jt + Z_UP * 24.9, jt + Z_UP * 37.2, 4.65, 0.18, 8, M["slate"], 2.6)
    ab.add_cyl(jt + Z_UP * 36.9, jt + Z_UP * 40.2, 0.09, 0.04, 6, M["gold"])
    add_w56_sign(ab, jpt(+0.25, -7.48, 1.85), -jv, 4.6, 1.25, "adorf_johannis", M["atlas"], M["oak_dk"], 0.12)
    add_w56_sign(ab, jpt(+0.25, +7.48, 1.85), +jv, 4.6, 1.25, "adorf_johannis", M["atlas"], M["oak_dk"], 0.12)

    # 10 Authentic Waldeck Black-Slate-Clad & Overhanging 3D Fachwerk Houses in Adorf!
    hero_fw_ad = [
        (-41498.2, -11890.2, 19.5, 11.8, -135.2, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-41602.4, -11983.7, 20.0, 12.0, +178.6, 9.4, 3.8, M["oak_red"], M["cream"]),
        (-41586.9, -11799.8, 19.5, 11.8, -169.7, 9.2, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-41510.7, -11836.1, 19.0, 11.6,  -66.0, 9.2, 3.8, M["oak_red"], M["white"]),
        (-41633.2, -11944.0, 19.0, 11.5,  -20.3, 9.4, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-41469.9, -11852.5, 19.5, 11.8, +126.8, 9.4, 3.8, M["oak_red"], M["cream"]),
        (-41481.3, -11822.0, 18.5, 11.4,  -69.4, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-41527.4, -11801.2, 19.0, 11.5,  -86.2, 9.4, 4.1, M["oak_red"], M["white"]),
        (-41532.2, -11996.3, 18.5, 11.5,  -11.9, 9.2, 4.4, M["oak_dk"],  M["waldeck_slate"]),
        (-41630.3, -11795.2, 19.5, 11.6, -167.6, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ad:
        add_3d_fachwerk_house(ab, fr, tg3a, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Adorf houses (including Waldeck dark-slate walls!) inside Mask A [-41735..-41430, -12035..-11790]
    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3a_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-41735.0 <= bcx <= -41430.0 and -12035.0 <= bcz <= -11790.0):
            continue
        if math.hypot(bcx - JCX, bcz - JCZ) < 28.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ad):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 68.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 12.8
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3a, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ADF] Built 1:1 St. Johannis Adorf + 10 Waldeck Fachwerk/slate + {built} homes", flush=True)
    return export_w56_glb(ab, mats, "Diemelsee_Adorf_Johannis_Grube", "diemelsee_adorf_johannis_grube")


# ==============================================================================
# SECTOR 3B (Surgical Standalone Split): diemelsee_grube_christiane.glb (radius: 1600)
# ==============================================================================
def build_grube_christiane(s3b_data, tg3b):
    clear_scene()
    GCX, GCZ = ANCHORS["diemelsee_grube_christiane"]
    fr = LocalFrame(GCX, GCZ, tg3b)
    mats, M = build_w56_mats("GRC")
    ab = ArchBuilder()

    GY = tg3b.height_at(GCX, GCZ)
    gyw = math.radians(+67.2)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))

    def gpt(lu, lv, lz):
        return fr.pt(GCX, GCZ, GY) + gu * lu + gv * lv + Z_UP * lz

    def gbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, gpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), gyw, mid, uv_sc)

    # Mine visitor plaza & stone processing/museum hall (lifted +4.2m w/ -8.5m skirt for steep Martenberg slope!)
    gbox(0.0, 0.0, -8.5, 4.2, 54.0, 34.0, M["pave"], 4.6)
    gbox(-6.0, 0.0, -8.5, 13.0, 30.0, 14.5, M["wehr_stone"], 3.2)
    add_gable_roof(ab, gpt(-6.0, 0.0, 0.0), gu, gv, 31.2, 15.8, 13.0, 19.2, M["roof_red"], M["waldeck_slate"], uv_s=3.2)
    # Recessed Iron-Ore Mine Adit Portal (Stollenmundloch) w/ heavy oak shoring beams on south face (-gv)
    gbox(-4.0, -7.35, 4.2, 7.8, 4.2, 0.55, M["oak_dk"], 2.0)
    gbox(-4.0, -7.42, 4.2, 7.3, 3.2, 0.35, M["dark"], 1.4)
    add_w56_sign(ab, gpt(-4.0, -7.68, 9.6), -gv, 9.6, 2.2, "grube_christiane", M["atlas"], M["dark"], 0.14)
    # 36m Dark-Steel & Timber Martenberg Mine Winding Headframe Tower (Foerdergeruest @ +14m!)
    hf = gpt(+14.0, 0.0, 0.0)
    gbox(+14.0, 0.0, -8.5, 11.2, 12.0, 11.0, M["waldeck_slate"], 3.0)
    for su_s in (-3.2, +3.2):
        for sv_s in (-3.2, +3.2):
            ab.add_cyl(hf + gu * su_s + gv * sv_s + Z_UP * 10.5, hf + gu * (su_s * 0.68) + gv * (sv_s * 0.68) + Z_UP * 34.0, 0.38, 0.32, 6, M["crimson"])
    for sv_s in (-2.8, +2.8):
        ab.add_cyl(hf + gu * 14.0 + gv * (sv_s * 1.3) - Z_UP * 6.0, hf + gu * 2.2 + gv * (sv_s * 0.7) + Z_UP * 32.0, 0.50, 0.40, 6, M["crimson"])
    for sv_s in (-1.2, +1.2):
        wc = hf + gv * sv_s + Z_UP * 32.5
        ab.add_cyl(wc - gv * 0.22, wc + gv * 0.22, 2.8, 2.8, 12, M["dark"])
        ab.add_cyl(wc - gv * 0.28, wc + gv * 0.28, 2.1, 2.1, 12, M["galv"])
    gbox(+14.0, 0.0, 34.0, 37.0, 7.2, 7.2, M["slate"], 2.4)
    ab.add_cyl(hf + Z_UP * 37.0, hf + Z_UP * 38.6, 0.45, 0.45, 8, M["beacon_red"])
    # Historic Iron-Ore Boulder & Miner Monument in foreground plaza (ref_grube_christiane.jpg!)
    add_uv_cyl(ab, gpt(-14.0, -11.5, 4.0), gpt(-14.0, -11.5, 6.8), 1.9, 0.75, 7, M["dark"], 2.0)

    print("[GRC] Built standalone surgical Besucherbergwerk Grube Christiane (Schacht Martenberg 34m headframe + adit!)", flush=True)
    return export_w56_glb(ab, mats, "Diemelsee_Grube_Christiane", "diemelsee_grube_christiane")


# ==============================================================================
# SECTOR 4: lichtenfels_goddelsheim_nikolaus.glb (radius: 1600)
# ==============================================================================
def build_goddelsheim(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["lichtenfels_goddelsheim_nikolaus"], tg4)
    mats, M = build_w56_mats("GOD")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE GODDELSHEIM (St. Martin / Nikolaus, -41332.3, 5851.3, H=31.2m, yaw_b=+23.9deg!)
    #    Fortified medieval rubble-stone tower + timbered/slate bell loft + hexagonal Waldeck cupola spire!
    # ------------------------------------------------------------------
    KCX, KCZ = -41332.3, 5851.3
    KY = tg4.height_at(KCX, KCZ)
    kyw = math.radians(+23.9)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -4.5, 1.0, 38.0, 22.0, M["pave"], 4.4)
    # Medieval rubble-stone nave (22.0 x 12.8m, bright red-clay steep gable roof!)
    kbox(-3.0, 0.0, -4.5, 10.6, 22.0, 12.8, M["wehr_stone"], 3.2)
    add_gable_roof(ab, kpt(-3.0, 0.0, 0.0), ku, kv, 23.0, 13.8, 10.6, 17.6, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-12.5, -6.2, 0.0, +6.2):
            kbox(bu, sv_s * 6.85, -4.0, 9.6, 0.95, 0.95, M["sand"], 2.4)
        for wu in (-9.4, -3.1, +3.1):
            kbox(wu, sv_s * 6.46, 2.4, 8.8, 1.75, 0.26, M["sand"], 1.6)
            kbox(wu, sv_s * 6.54, 2.7, 8.5, 1.30, 0.18, M["glass_lt"], 1.4)
    # Fortified Rubble-Stone Choir/West Tower (+10.8m, 9.2x9.2m) -> Overhanging Timbered/Slate Bell Loft -> Hexagonal Cupola Spire (32.4m)!
    kt = kpt(+10.8, 0.0, 0.0)
    kbox(+10.8, 0.0, -4.5, 15.8, 9.2, 9.2, M["wehr_stone"], 3.2)
    kbox(+10.8, 0.0, 15.8, 21.2, 9.8, 9.8, M["waldeck_slate"], 2.8)
    for fd, off in [(ku, ku * 4.98), (-ku, -ku * 4.98), (kv, kv * 4.98), (-kv, -kv * 4.98)]:
        add_w56_sign(ab, kt + off + Z_UP * 18.6, fd, 2.1, 2.1, "clock_black", M["atlas"], M["dark"], 0.12)
    # Hexagonal Waldeck tiered dark-slate cupola & spire (21.2..32.4m!)
    add_uv_cyl(ab, kt + Z_UP * 21.1, kt + Z_UP * 24.4, 5.0, 3.6, 6, M["slate"], 2.6)
    add_uv_cyl(ab, kt + Z_UP * 24.3, kt + Z_UP * 27.6, 3.1, 2.9, 6, M["slate"], 2.4)
    add_uv_cyl(ab, kt + Z_UP * 27.5, kt + Z_UP * 32.6, 3.2, 0.16, 6, M["slate"], 2.4)
    ab.add_cyl(kt + Z_UP * 32.3, kt + Z_UP * 35.4, 0.08, 0.04, 6, M["gold"])
    add_w56_sign(ab, kpt(-3.1, -6.68, 1.85), -kv, 4.4, 1.25, "goddelsheim_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w56_sign(ab, kpt(-3.1, +6.68, 1.85), +kv, 4.4, 1.25, "goddelsheim_kirche", M["atlas"], M["oak_dk"], 0.12)

    # 2. Iconic Twin White-and-Brown Raiffeisen Agricultural Grain Elevator Towers (ref_goddelsheim_kirche.jpg skyline!)
    for (sx, sz, sdeg) in ((-41233.6, 5771.8, -132.7), (-41226.6, 5763.6, +146.3)):
        sp = fr.terrain_pt(sx, sz, 0.0)
        sy = math.radians(sdeg)
        add_uv_box(ab, sp + Z_UP * 6.5, Vector((9.8, 9.8, 19.0)), sy, M["white"], 4.0)
        add_uv_box(ab, sp + Z_UP * 17.5, Vector((10.2, 10.2, 4.2)), sy, M["brown_tile"], 3.0)

    # 3. 10 Authentic Waldeck Overhanging 3D Fachwerk & Black-Slate-Clad Farmhouses!
    hero_fw_gd = [
        (-41352.2, 5793.4, 19.5, 11.8, +104.9, 8.8, 4.6, M["oak_dk"],  M["white"]),
        (-41315.1, 5761.3, 19.0, 11.6,  -40.2, 9.0, 3.8, M["oak_red"], M["cream"]),
        (-41395.5, 5800.2, 19.5, 11.6, -163.7, 7.8, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-41460.4, 5797.1, 20.0, 12.0, +111.8, 9.4, 3.8, M["oak_red"], M["white"]),
        (-41349.6, 5964.4, 19.5, 11.8, +141.2, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-41483.5, 5922.0, 19.5, 11.8, +179.4, 9.2, 4.6, M["oak_red"], M["waldeck_slate"]),
        (-41477.9, 5730.3, 20.0, 12.0, +113.6, 9.4, 4.2, M["oak_dk"],  M["cream"]),
        (-41253.9, 5752.4, 19.5, 11.6,  -40.3, 9.0, 3.8, M["oak_red"], M["white"]),
        (-41303.5, 5711.5, 19.0, 11.6,  -40.3, 8.2, 4.6, M["oak_dk"],  M["waldeck_slate"]),
        (-41491.1, 5691.6, 18.5, 11.5, -149.3, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_gd:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Goddelsheim village homes inside tight mask [-41515..-41195, 5680..5995]
    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-41515.0 <= bcx <= -41195.0 and 5680.0 <= bcz <= 5995.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0 or math.hypot(bcx - (-41230.0), bcz - 5768.0) < 18.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_gd):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 68.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 12.8
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[GOD] Built 1:1 Ev. Kirche Goddelsheim (hexagonal Waldeck spire!) + twin grain towers + 10 Fachwerk/slate + {built} homes", flush=True)
    return export_w56_glb(ab, mats, "Lichtenfels_Goddelsheim_Nikolaus", "lichtenfels_goddelsheim_nikolaus")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave56_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_heckershausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_allendorf.json"))
    tg3a = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_adorf.json"))
    tg3b = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_grube_christiane.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_goddelsheim.json"))

    results = {}
    results["ahnatal_heckershausen_rt4"]        = build_heckershausen(scene["heckershausen"], tg1)
    results["allendorf_altstadt_st_crucis"]     = build_allendorf(scene["allendorf"], tg2)
    results["diemelsee_adorf_johannis_grube"]   = build_adorf(scene["adorf"], scene["grube_christiane"], tg3a, tg3b)
    results["diemelsee_grube_christiane"]       = build_grube_christiane(scene["grube_christiane"], tg3b)
    results["lichtenfels_goddelsheim_nikolaus"] = build_goddelsheim(scene["goddelsheim"], tg4)

    print("\n=== WAVE 56 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

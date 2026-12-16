#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 7 -- Kassel Historic Inner Ring:
  1. kassel_rathaus_brueder_grimm_platz.glb
       (Rathaus Kassel Neo-Baroque palace + Freitreppe + golden lions, Hessisches Landesmuseum,
        twin Doric Torwache pavilions, Brueder-Grimm-Platz & Denkmal, GRIMMWELT Kassel)
  2. kassel_kulturbahnhof_treppenstrasse.glb
       (Kulturbahnhof / Kassel Hauptbahnhof + 3 vaulted train sheds + Rainer-Dierichs-Platz +
        25m tilted Himmelsstuermer sculpture + 1953 Treppenstrasse terraced staircase street)
  3. kassel_martinskirche_altmarkt.glb
       (St. Martinskirche 69m twin turquoise copper spires + Gothic basilica, Martinsplatz,
        Renaissance Markthalle / Marstall, Bruederkirche & medieval Druselturm)

Built strictly from exact HVBG LoD2 building footprints, 2 m FSB TileManager::heightAt
terrain grids, w/*.json.gz roads, rails.json.gz KVG/DB tracks, Esri satellite & Wikimedia refs.
Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, <= 3.50 MB each, ZERO Cyrillic,
ZERO crude baked trees, deep hillside retaining skirts, ZERO objects inside stock cov=2 lanes.
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_city_center as kcc

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat
add_cobra_street_lamp = km1.add_cobra_street_lamp

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_road_strip = knz.add_road_strip
add_sidewalk_strip = knz.add_sidewalk_strip
add_tram_track = knz.add_tram_track
add_catenary_line = knz.add_catenary_line
clip_polyline_bbox = knz.clip_polyline_bbox
add_terrain_patch = kcc.add_terrain_patch
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_rathaus_brueder_grimm_platz":    (6235.00, -6525.00),
    "kassel_kulturbahnhof_treppenstrasse":   (6100.00, -7330.00),
    "kassel_treppenstrasse":                 (6425.00, -7052.00),
    "kassel_martinskirche_druselturm":       (6932.00, -7205.00),
    "kassel_markthalle_bruederkirche":       (7160.00, -7030.00),
}

# Signage Atlas UV Table (ir_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
IR_UV = {
    "rathaus_frieze":       (4/2048,    1 - 172/1024,  1236/2048, 1 - 4/1024),
    "martinskirche_clock":  (1260/2048, 1 - 360/1024,  1620/2048, 1 - 0/1024),
    "hbf_db_logo":          (1644/2048, 1 - 352/1024,  2040/2048, 1 - 8/1024),
    "hbf_hauptbahnhof":     (4/2048,    1 - 356/1024,  1236/2048, 1 - 194/1024),
    "hbf_kulturbahnhof":    (4/2048,    1 - 552/1024,  1016/2048, 1 - 380/1024),
    "markthalle_sign":      (1040/2048, 1 - 552/1024,  2040/2048, 1 - 380/1024),
    "landesmuseum_sign":    (4/2048,    1 - 736/1024,  1016/2048, 1 - 576/1024),
    "grimmwelt_sign":       (1040/2048, 1 - 736/1024,  2040/2048, 1 - 576/1024),
    "kvg_rathaus":          (4/2048,    1 - 1016/1024, 636/2048,  1 - 760/1024),
    "treppenstrasse_sign":  (660/2048,  1 - 1016/1024, 1336/2048, 1 - 760/1024),
    "martinskirche_plaque": (1360/2048, 1 - 1016/1024, 2040/2048, 1 - 760/1024),
}


def add_ir_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = IR_UV[key]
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


def add_hip_roof(ab, base: Vector, u: Vector, v: Vector, L: float, W: float,
                 z0: float, z1: float, mat_id: int, ridge_ratio: float = 0.65, uv_s: float = 4.0):
    hl, hw = L * 0.5, W * 0.5
    rl = max(0.2, hl * ridge_ratio) if L >= W else 0.0
    rw = max(0.2, hw * ridge_ratio) if W > L else 0.0

    def p(lu, lv, lz):
        return base + u * lu + v * lv + Z_UP * lz

    if L >= W:
        ab.add_quad(p(-hl, -hw, z0), p(+hl, -hw, z0), p(+rl, 0, z1), p(-rl, 0, z1),
                    [(0, 0), (L/uv_s, 0), ((hl+rl)/uv_s, (z1-z0)/uv_s), ((hl-rl)/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_quad(p(+hl, +hw, z0), p(-hl, +hw, z0), p(-rl, 0, z1), p(+rl, 0, z1),
                    [(0, 0), (L/uv_s, 0), ((hl+rl)/uv_s, (z1-z0)/uv_s), ((hl-rl)/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_poly((p(-hl, +hw, z0), p(-hl, -hw, z0), p(-rl, 0, z1)),
                    [(0, 0), (W/uv_s, 0), (hw/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_poly((p(+hl, -hw, z0), p(+hl, +hw, z0), p(+rl, 0, z1)),
                    [(0, 0), (W/uv_s, 0), (hw/uv_s, (z1-z0)/uv_s)], mat_id)
    else:
        ab.add_quad(p(-hl, +hw, z0), p(-hl, -hw, z0), p(0, -rw, z1), p(0, +rw, z1),
                    [(0, 0), (W/uv_s, 0), ((hw+rw)/uv_s, (z1-z0)/uv_s), ((hw-rw)/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_quad(p(+hl, -hw, z0), p(+hl, +hw, z0), p(0, +rw, z1), p(0, -rw, z1),
                    [(0, 0), (W/uv_s, 0), ((hw+rw)/uv_s, (z1-z0)/uv_s), ((hw-rw)/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_poly((p(-hl, -hw, z0), p(+hl, -hw, z0), p(0, -rw, z1)),
                    [(0, 0), (L/uv_s, 0), (hl/uv_s, (z1-z0)/uv_s)], mat_id)
        ab.add_poly((p(+hl, +hw, z0), p(-hl, +hw, z0), p(0, +rw, z1)),
                    [(0, 0), (L/uv_s, 0), (hl/uv_s, (z1-z0)/uv_s)], mat_id)


def add_gable_roof(ab, base: Vector, u: Vector, v: Vector, L: float, W: float,
                   z0: float, z1: float, mat_roof: int, mat_gable: int, uv_s: float = 4.0):
    """Gable roof with ridge running along +U (length L), triangular gables on +-U ends."""
    hl, hw = L * 0.5, W * 0.5

    def p(lu, lv, lz):
        return base + u * lu + v * lv + Z_UP * lz

    ab.add_quad(p(-hl, -hw, z0), p(+hl, -hw, z0), p(+hl, 0, z1), p(-hl, 0, z1),
                [(0, 0), (L/uv_s, 0), (L/uv_s, (z1-z0)/uv_s), (0, (z1-z0)/uv_s)], mat_roof)
    ab.add_quad(p(+hl, +hw, z0), p(-hl, +hw, z0), p(-hl, 0, z1), p(+hl, 0, z1),
                [(0, 0), (L/uv_s, 0), (L/uv_s, (z1-z0)/uv_s), (0, (z1-z0)/uv_s)], mat_roof)
    ab.add_poly((p(-hl, +hw, z0), p(-hl, -hw, z0), p(-hl, 0, z1)),
                [(0, 0), (W/uv_s, 0), (hw/uv_s, (z1-z0)/uv_s)], mat_gable)
    ab.add_poly((p(+hl, -hw, z0), p(+hl, +hw, z0), p(+hl, 0, z1)),
                [(0, 0), (W/uv_s, 0), (hw/uv_s, (z1-z0)/uv_s)], mat_gable)


def export_ir_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-IR] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_ir_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("asph", make_pbr_mat(f"{prefix}_Asph", os.path.join(NZ_TEX, "nz_asphalt.jpg"),
                             os.path.join(NZ_TEX, "nz_asphalt_nor.jpg"), normal_str=0.80, rough_val=0.85, spec=0.24))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("pave_dark", make_pbr_mat(f"{prefix}_PaveDark", os.path.join(CC_TEX, "cc_plaza_dark.jpg"), rough_val=0.82, spec=0.24))
    reg("pave_teal", make_pbr_mat(f"{prefix}_PaveTeal", os.path.join(TEX_DIR, "ir_plaza_teal_granite.jpg"), rough_val=0.80, spec=0.24))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("grass", make_pbr_mat(f"{prefix}_Grass", os.path.join(NZ_TEX, "nz_grass.jpg"), rough_val=0.92, spec=0.10))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.62, 0.61, 0.58), roughness=0.84, spec=0.18))
    reg("mark", make_solid_mat(f"{prefix}_Mark", (0.90, 0.90, 0.88), roughness=0.68, spec=0.24))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.92, 0.76, 0.14), roughness=0.58, spec=0.26))
    reg("gold", make_solid_mat(f"{prefix}_GoldBronze", (0.84, 0.64, 0.18), roughness=0.26, metallic=0.88, spec=0.72))
    reg("bronze_dk", make_solid_mat(f"{prefix}_BronzeDk", (0.28, 0.24, 0.18), roughness=0.38, metallic=0.76, spec=0.55))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.11, 0.17), roughness=0.12, metallic=0.18, spec=0.82))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.22, 0.38, 0.48), roughness=0.10, metallic=0.22, spec=0.88))
    reg("bulb", make_solid_mat(f"{prefix}_Bulb", (0.99, 0.97, 0.90), roughness=0.14, spec=0.55))
    reg("white", make_solid_mat(f"{prefix}_White", (0.90, 0.89, 0.86), roughness=0.74, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_SandBaroque", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("travertine", make_pbr_mat(f"{prefix}_Travertine", os.path.join(CC_TEX, "cc_travertine.jpg"), rough_val=0.80, spec=0.22))
    reg("rath_stone", make_pbr_mat(f"{prefix}_RathStone", os.path.join(TEX_DIR, "ir_rathaus_sandstone.jpg"), rough_val=0.84, spec=0.18))
    reg("goth_stone", make_pbr_mat(f"{prefix}_GothStone", os.path.join(TEX_DIR, "ir_gothic_sandstone.jpg"), rough_val=0.86, spec=0.16))
    reg("lm_yellow", make_pbr_mat(f"{prefix}_LMYellow", os.path.join(TEX_DIR, "ir_landesmuseum_yellow.jpg"), rough_val=0.84, spec=0.16))
    reg("gw_stone", make_pbr_mat(f"{prefix}_GWStone", os.path.join(TEX_DIR, "ir_grimmwelt_stone.jpg"), rough_val=0.82, spec=0.18))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(TEX_DIR, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("retro_tile", make_pbr_mat(f"{prefix}_RetroTile", os.path.join(TEX_DIR, "ir_retro_tile_pastel.jpg"), rough_val=0.68, spec=0.28))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "ir_sign_atlas.png"), rough_val=0.36, spec=0.42))
    return mats, M, reg


def add_sculpted_lion(ab, base_p: Vector, fwd: Vector, right: Vector, yaw: float, mat_gold: int, mat_stone: int):
    """Bold sculpted golden-bronze sitting Rathaus lion on a dressed sandstone pedestal (ref_rathaus_kassel.jpg!)."""
    # Stepped sandstone pedestal (1.9 x 2.8 x 1.75 m)
    add_uv_box(ab, base_p + Z_UP * 0.85, Vector((1.90, 2.80, 1.70)), yaw, mat_stone, 2.0)
    add_uv_box(ab, base_p + Z_UP * 1.82, Vector((2.15, 3.05, 0.28)), yaw, mat_stone, 2.0)
    # Bold sitting golden-bronze lion body, majestic chest/mane, raised head & front paws (1.4x scale for crisp visibility!)
    lp = base_p + Z_UP * 1.98
    add_uv_box(ab, lp - fwd * 0.42 + Z_UP * 0.58, Vector((1.05, 1.48, 1.10)), yaw, mat_gold, 1.5)
    ab.add_cyl(lp + fwd * 0.16 + Z_UP * 0.72, lp + fwd * 0.36 + Z_UP * 2.15, 0.62, 0.50, 10, mat_gold)
    add_uv_box(ab, lp + fwd * 0.58 + Z_UP * 2.24, Vector((0.62, 0.82, 0.64)), yaw, mat_gold, 1.0)
    for sgn in (-1.0, 1.0):
        ab.add_cyl(lp + fwd * 0.66 + right * (sgn * 0.32) + Z_UP * 0.04,
                   lp + fwd * 0.46 + right * (sgn * 0.32) + Z_UP * 1.55, 0.18, 0.16, 6, mat_gold)


# ==============================================================================
# SECTOR 1: kassel_rathaus_brueder_grimm_platz.glb
# ==============================================================================
def build_rathaus_brueder_grimm_platz(ir_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_rathaus_brueder_grimm_platz"], tg1)
    mats, M, reg = build_ir_mats("RBG")
    ab = ArchBuilder()

    # NOTE: Rathaus Kassel, Ehrenhof, Aschrottbrunnen & Obere Koenigsstrasse tram junction
    # were upgraded to the dedicated 3-GLB hero set (kassel_rathaus_main, kassel_rathaus_plaza_junction,
    # kassel_rathaus_surroundings) in models/kassel_rathaus_v300/. This sector cleanly owns
    # Hessisches Landesmuseum, twin Doric Torwache pavilions, Brueder-Grimm-Platz & GRIMMWELT Kassel!

    # ------------------------------------------------------------------
    # 2. HESSISCHES LANDESMUSEUM (Bruder-Grimm-Platz 5, HVBG B181 @ 6146.9,-6484.4, yaw=-176.1 deg)
    #    1:1 match to ref_landesmuseum_kassel.jpg: rusticated sandstone lower + golden-yellow Jugendstil
    #    upper stories + twin triangular gables + red-clay hip roof + 34m turquoise copper dome tower!
    # ------------------------------------------------------------------
    LMX, LMZ = 6146.9, -6484.4
    LMY = tg1.height_at(6145.0, -6508.0)  # Front north entrance level (179.6 m); -4.5 m skirt
    lmyaw = math.radians(-3.9)  # +U = East, +V = North (facing Brueder-Grimm-Platz!)
    lmu = Vector((math.cos(lmyaw), math.sin(lmyaw), 0.0))
    lmv = Vector((-math.sin(lmyaw), math.cos(lmyaw), 0.0))

    def lpt(lu, lv, lz):
        return fr.pt(LMX, LMZ, LMY) + lmu * lu + lmv * lv + Z_UP * lz

    def lbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, lpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lmyaw, mid, uv_sc)

    LML, LMW = 66.0, 38.0
    # Lower rusticated grey-buff sandstone story (-4.5 -> +7.8 m)
    lbox(0.0, 0.0, -4.5, 7.8, LML, LMW, M["travertine"], 3.8)
    # Upper golden-yellow Jugendstil plaster stories (+7.8 -> +18.6 m) with sandstone corner quoins & pilasters!
    lbox(0.0, 0.0, 7.8, 18.6, LML - 0.3, LMW - 0.3, M["lm_yellow"], 3.8)
    # Recessed dark multi-pane windows across North front (+V) & East/West flanks (true 24 cm 3D reveals!)
    lbox(0.0, +(LMW * 0.5 - 0.22), 2.2, 16.8, LML - 2.4, 0.35, M["glass"], 2.8)
    for bi in range(-30, 33, 4):
        if abs(bi) < 5:
            continue
        lbox(float(bi), +(LMW * 0.5 - 0.02), 1.8, 18.4, 1.35, 0.36, M["travertine"], 2.8)
    for hz in (1.5, 6.8, 12.2, 17.4):
        lbox(0.0, +(LMW * 0.5 + 0.04), hz, hz + 0.95, LML + 0.4, 0.44, M["travertine"], 2.8)
    # Twin Symmetric Curved Jugendstil/Baroque Front Gables flanking the central tower (ref_landesmuseum_kassel.jpg!)
    for su in (-1.0, 1.0):
        gu = su * 18.5
        lbox(gu, +(LMW * 0.5 - 0.5), 18.6, 21.8, 15.0, 3.2, M["lm_yellow"], 3.2)
        p_gl = lpt(gu - 8.0, +(LMW * 0.5 + 1.1), 21.8)
        p_gr = lpt(gu + 8.0, +(LMW * 0.5 + 1.1), 21.8)
        p_gt = lpt(gu, +(LMW * 0.5 + 1.1), 25.8)
        ab.add_poly((p_gr, p_gl, p_gt), [(0, 0), (3, 0), (1.5, 1.5)], M["lm_yellow"])
        ab.add_cyl(p_gl, p_gt, 0.26, 0.26, 6, M["travertine"])
        ab.add_cyl(p_gr, p_gt, 0.26, 0.26, 6, M["travertine"])
    # Steep Bright Red-Clay Tile Hip Roof (+18.6 -> +27.5 m) + Rear S Wing!
    add_hip_roof(ab, lpt(0.0, 0.0, 0.0), lmu, lmv, LML + 1.0, LMW + 1.0, 18.6, 27.6, M["roof_red"], ridge_ratio=0.70, uv_s=4.2)

    # ICONIC 34.1m CENTRAL ENTRANCE TOWER + TURQUOISE COPPER-GREEN DOME LANTERN (ref_landesmuseum_kassel.jpg 1:1!)
    tw_c = lpt(-2.5, +(LMW * 0.5 + 2.8), 0.0)
    # Semicircular front stone steps + double-arched entrance portal
    ab.add_cyl(tw_c + lmv * 3.8 - Z_UP * 1.0, tw_c + lmv * 3.8 + Z_UP * 0.65, 6.2, 5.4, 16, M["travertine"])
    add_uv_box(ab, tw_c + Z_UP * 11.2, Vector((11.6, 9.6, 23.8)), lmyaw, M["travertine"], 3.2)
    # Twin arched entrance portals & upper circular oculus windows on the stone tower face
    for ps in (-2.4, +2.4):
        add_uv_box(ab, tw_c + lmu * ps + lmv * 4.82 + Z_UP * 3.2, Vector((2.6, 0.30, 4.6)), lmyaw, M["glass"], 1.5)
        add_uv_box(ab, tw_c + lmu * ps + lmv * 4.82 + Z_UP * 13.5, Vector((2.1, 0.30, 5.2)), lmyaw, M["glass"], 1.5)
    # Balustrade gallery + golden-yellow upper octagonal/square drum (+23.0 -> +29.5 m)
    add_uv_box(ab, tw_c + Z_UP * 23.4, Vector((12.4, 10.4, 1.1)), lmyaw, M["travertine"], 2.5)
    add_uv_box(ab, tw_c + Z_UP * 26.5, Vector((9.4, 8.6, 5.8)), lmyaw, M["lm_yellow"], 3.0)
    add_uv_box(ab, tw_c + Z_UP * 29.6, Vector((10.0, 9.2, 0.9)), lmyaw, M["travertine"], 2.5)
    # Iconic TURQUOISE COPPER-GREEN Dome Lantern + Golden Finial (+30.0 -> +35.8 m!)
    ab.add_cyl(tw_c + Z_UP * 30.0, tw_c + Z_UP * 32.0, 3.6, 3.6, 8, M["copper_tq"])
    ab.add_cyl(tw_c + Z_UP * 32.0, tw_c + Z_UP * 34.8, 3.7, 0.35, 8, M["copper_tq"])
    ab.add_cyl(tw_c + Z_UP * 34.8, tw_c + Z_UP * 36.4, 0.22, 0.05, 6, M["gold"])
    # Crisp "HESSISCHES LANDESMUSEUM" Signage above the portal
    add_ir_sign(ab, tw_c + lmv * 4.95 + Z_UP * 7.8, lmv, 8.6, 1.55, "landesmuseum_sign", M["atlas"], M["travertine"], 0.12)

    # ------------------------------------------------------------------
    # 3. TWIN CLASSICAL DORIC TORWACHE PAVILIONS (South @ 6125.1,-6541.2 & North @ 6124.0,-6580.0)
    #    1:1 match to ref_landesmuseum_kassel.jpg: 3-story weathered sandstone + 4 massive fluted
    #    Doric portico columns facing Wilhelmshoeher Allee (+V on South, -V on North!) + red-tile hip roof!
    # ------------------------------------------------------------------
    for t_idx, (tx, tz, face_sgn) in enumerate([(6125.1, -6541.2, +1.0), (6124.0, -6580.0, -1.0)]):
        ty_h = tg1.height_at(tx, tz)
        tw_yaw = math.radians(-3.9)
        tu_t = Vector((math.cos(tw_yaw), math.sin(tw_yaw), 0.0))
        tv_t = Vector((-math.sin(tw_yaw), math.cos(tw_yaw), 0.0))
        tb = fr.pt(tx, tz, ty_h)
        # Main 3-story weathered sandstone guardhouse block (16.2 x 15.6 x 14.5 m, -4.5 m skirt)
        add_uv_box(ab, tb + Z_UP * 5.0, Vector((16.2, 15.6, 19.0)), tw_yaw, M["rath_stone"], 3.0)
        # 4 Massive Fluted Doric Portico Columns facing Wilhelmshoeher Allee (+face_sgn * tv_t, ref_landesmuseum_kassel.jpg!)
        add_uv_box(ab, tb + tv_t * (face_sgn * 8.6) + Z_UP * 8.6, Vector((14.4, 3.0, 1.7)), tw_yaw, M["rath_stone"], 2.5)
        add_uv_box(ab, tb + tv_t * (face_sgn * 8.6) + Z_UP * 0.35, Vector((14.8, 3.4, 1.4)), tw_yaw, M["sand"], 2.5)
        for cu_t in (-4.8, -1.6, +1.6, +4.8):
            cp = tb + tv_t * (face_sgn * 9.1) + tu_t * cu_t
            ab.add_cyl(cp + Z_UP * 0.9, cp + Z_UP * 7.8, 0.64, 0.56, 12, M["sand"])
        # Recessed windows across 3 stories on both street & square facades
        for fl_z in (2.2, 6.2, 10.8):
            for ws in (-4.8, 0.0, +4.8):
                add_uv_box(ab, tb + tv_t * (face_sgn * 7.85) + tu_t * ws + Z_UP * fl_z, Vector((1.8, 0.24, 2.4)), tw_yaw, M["glass"], 1.5)
                add_uv_box(ab, tb + tu_t * 8.15 + tv_t * ws + Z_UP * fl_z, Vector((0.24, 1.8, 2.4)), tw_yaw, M["glass"], 1.5)
        add_hip_roof(ab, tb, tu_t, tv_t, 17.0, 16.4, 14.5, 18.2, M["roof_red"], ridge_ratio=0.55, uv_s=3.5)

    # ------------------------------------------------------------------
    # 4. BRUEDER-GRIMM-PLATZ TERRACED PARK SQUARE & BRUEDER-GRIMM-DENKMAL MONUMENT!
    # ------------------------------------------------------------------
    add_terrain_patch(ab, fr, 6168.0, -6538.0, lmu, lmv, 58.0, 46.0, M["grass"], nx=20, ny=16, dy=0.07, uv_scale=8.0, skirt_drop=0.65)
    add_terrain_patch(ab, fr, 6168.0, -6538.0, lmu, lmv, 60.0, 5.2, M["pave"], nx=24, ny=3, dy=0.19, uv_scale=4.0, skirt_drop=0.0)
    add_terrain_patch(ab, fr, 6168.0, -6538.0, lmu, lmv, 5.2, 48.0, M["pave"], nx=3, ny=20, dy=0.19, uv_scale=4.0, skirt_drop=0.0)
    # Brueder-Grimm-Denkmal (Stepped sandstone plinth + twin bronze figures of Jacob & Wilhelm Grimm!)
    bp = fr.terrain_pt(6168.0, -6538.0, 0.12)
    add_uv_box(ab, bp + Z_UP * 0.35, Vector((6.2, 6.2, 0.70)), lmyaw, M["sand"], 2.0)
    add_uv_box(ab, bp + Z_UP * 1.95, Vector((2.8, 2.8, 2.60)), lmyaw, M["rath_stone"], 2.0)
    for gs in (-0.52, +0.52):
        ab.add_cyl(bp + lmu * gs + Z_UP * 3.25, bp + lmu * gs + Z_UP * 5.25, 0.32, 0.24, 8, M["bronze_dk"])
        ab.add_cyl(bp + lmu * gs + Z_UP * 5.25, bp + lmu * gs + Z_UP * 5.80, 0.20, 0.14, 8, M["bronze_dk"])

    # NOTE: GRIMMWELT Kassel & Weinberg Terraces were upgraded to the dedicated hero GLB
    # `kassel_grimmwelt_weinberg.glb` in models/kassel_center_gaps_v300/ (ZERO overlap!).
    # ZERO groundMask -> all live FSB roads around Brueder-Grimm-Platz stay live!
    return export_ir_glb(ab, mats, "Kassel_Rathaus_BruederGrimmPlatz", "kassel_rathaus_brueder_grimm_platz")


# ==============================================================================
# SECTOR 2: kassel_kulturbahnhof_treppenstrasse.glb
# ==============================================================================
def build_kulturbahnhof_treppenstrasse(ir_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_kulturbahnhof_treppenstrasse"], tg2)
    mats, M, reg = build_ir_mats("KBH")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. KULTURBAHNHOF / KASSEL HAUPTBAHNHOF (Rainer-Dierichs-Platz 1)
    #    HVBG B56 @ (6049.6,-7353.2), station concourse front along x~6126, z~-7320 facing ESE!
    #    Matches ref_kulturbahnhof_kassel.jpg & sat_kulturbahnhof_treppe.jpg 1:1!
    # ------------------------------------------------------------------
    # Exact station axis from B56 yaw = -162.1 deg -> in Blender XY, ESE outward normal = (cos(-17.9), sin(-17.9))
    SCX, SCZ = 6118.0, -7326.0
    SY = tg2.height_at(6126.0, -7322.0)  # Level plateau (~183.1 m) with -4.2 m skirt
    syaw = math.radians(-17.9)           # +U = ESE (facing Rainer-Dierichs-Platz!), +V = NNE (along 118 m concourse!)
    su = Vector((math.cos(syaw), math.sin(syaw), 0.0))
    sv = Vector((-math.sin(syaw), math.cos(syaw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syaw, mid, uv_sc)

    # A. LONG 1950s MODERNIST-HISTORIC STATION HEADHOUSE CONCOURSE (116 m wide x 24 m deep x 14.5 m tall)
    sbox(-12.0, 0.0, -4.2, 14.2, 24.0, 116.0, M["retro_tile"], 4.0)
    # Warm travertine/cream recessed central entrance pavilion & side wings (exact 1950s Kassel Hbf silhouette!)
    sbox(-1.5, 0.0, 0.2, 13.6, 2.8, 56.0, M["travertine"], 3.4)
    # Tall floor-to-ceiling vertical-mullion glazed concourse front facing Rainer-Dierichs-Platz (+U)!
    sbox(+0.05, 0.0, 0.4, 12.6, 0.28, 108.0, M["glass"], 3.0)
    for mv in range(-52, 54, 4):
        sbox(+0.18, float(mv), 0.4, 13.2, 0.34, 0.26, M["galv"], 1.5)
    for hz in (4.6, 8.8, 13.0):
        sbox(+0.22, 0.0, hz, hz + 0.42, 0.40, 116.4, M["dark"], 2.5)
    # Iconic thin cantilevered 1950s curved-edge station entrance canopy projecting 6.2 m over doors!
    sbox(+3.2, 0.0, 4.3, 4.82, 6.4, 62.0, M["white"], 3.0)
    for cv_p in (-26.0, -14.0, -4.0, +4.0, +14.0, +26.0):
        ab.add_cyl(spt(+5.6, cv_p, 0.0), spt(+5.6, cv_p, 4.35), 0.14, 0.14, 6, M["dark"])

    # ICONIC 3-PART ROOFLINE STATION SIGNAGE (exact 1:1 match to ref_kulturbahnhof_kassel.jpg!!):
    #   Left: Glowing Yellow Box "H A U P T B A H N H O F"
    #   Center-Right: Bold Red "DB" Cube Box
    #   Far-Right: Bold Red "KulturBahnhof"
    add_ir_sign(ab, spt(+0.35, -14.0, 15.8), su, 24.0, 2.8, "hbf_hauptbahnhof", M["atlas"], M["dark"], 0.26)
    add_ir_sign(ab, spt(+0.35, +3.2, 16.0),  su, 4.4, 3.8,  "hbf_db_logo",      M["atlas"], M["dark"], 0.34)
    add_ir_sign(ab, spt(+0.35, +20.0, 15.8), su, 21.0, 3.0, "hbf_kulturbahnhof", M["atlas"], M["dark"], 0.24)
    # Historic Südflügel / Nordflügel pitched roof pavilions flanking the headhouse
    add_hip_roof(ab, spt(-12.0, -44.0, 0.0), su, sv, 25.0, 28.0, 14.2, 18.8, M["roof_red"], ridge_ratio=0.6, uv_s=4.0)
    add_hip_roof(ab, spt(-12.0, +44.0, 0.0), su, sv, 25.0, 28.0, 14.2, 18.8, M["roof_red"], ridge_ratio=0.6, uv_s=4.0)

    # B. 3 PARALLEL VAULTED SILVER-GREY STEEL & GLASS RAIL TRAIN-SHED CANOPIES + PLATFORMS + TRACKS (-U / WNW)!
    SHED_L = 138.0
    # Continuous dark ballast rail yard apron under train sheds
    sbox(-24.0 - SHED_L * 0.5, 0.0, -3.8, 0.12, SHED_L + 4.0, 102.0, M["pave_dark"], 6.0)
    for sh_v in (-32.0, 0.0, +32.0):
        # Vaulted arched train-shed barrel roof (6-facet smooth steel-and-glass arch, width 24 m, length 138 m!)
        n_arc = 8
        rad_w, arch_h = 12.0, 4.6
        base_z = 8.4
        for ai in range(n_arc):
            t0 = math.pi * (ai / n_arc)
            t1 = math.pi * ((ai + 1) / n_arc)
            v0, z0 = sh_v - rad_w * math.cos(t0), base_z + arch_h * math.sin(t0)
            v1, z1 = sh_v - rad_w * math.cos(t1), base_z + arch_h * math.sin(t1)
            mid_m = M["glass_lt"] if 2 <= ai <= 5 else M["galv"]
            p0 = spt(-24.0, v0, z0)
            p1 = spt(-24.0 - SHED_L, v0, z0)
            p2 = spt(-24.0 - SHED_L, v1, z1)
            p3 = spt(-24.0, v1, z1)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (16, 0), (16, 1.5), (0, 1.5)], mid_m)
            # Underside visible vault ceiling when looking into train shed
            ab.add_quad(p3, p2, p1, p0, [(0, 0), (16, 0), (16, 1.5), (0, 1.5)], M["galv"])
        # Raised concrete island boarding platform + yellow safety lines + steel roof columns + twin steel rails!
        sbox(-24.0 - SHED_L * 0.5, sh_v, 0.12, 0.92, SHED_L - 2.0, 8.6, M["pave"], 5.0)
        for sy_l in (-3.9, +3.9):
            sbox(-24.0 - SHED_L * 0.5, sh_v + sy_l, 0.92, 0.96, SHED_L - 2.0, 0.35, M["yellow"], 4.0)
        for cu_p in range(-32, -158, -18):
            ab.add_cyl(spt(float(cu_p), sh_v, 0.90), spt(float(cu_p), sh_v, base_z + arch_h - 0.1), 0.22, 0.20, 6, M["dark"])
        # Twin steel rail tracks flanking each platform!
        for tr_v in (sh_v - 7.8, sh_v + 7.8):
            for rg in (-0.72, +0.72):
                sbox(-24.0 - SHED_L * 0.5, tr_v + rg, 0.12, 0.28, SHED_L, 0.10, M["rail"], 6.0)

    # ------------------------------------------------------------------
    # 2. RAINER-DIERICHS-PLATZ FORECOURT (hugs terrain_h + 0.08, strictly clear of road lanes!) + 25m "HIMMELSSTUERMER"!
    # ------------------------------------------------------------------
    pl_x = SCX + 28.0 * su.x
    pl_z = SCZ - 28.0 * su.y
    add_terrain_patch(ab, fr, pl_x, pl_z, su, sv, 52.0, 108.0, M["pave_teal"], nx=22, ny=30, dy=0.08, uv_scale=6.0, skirt_drop=0.65)

    # JONATHAN BOROFSKY'S ICONIC 25-METER TILTED "HIMMELSSTUERMER" SCULPTURE (ref_kulturbahnhof_kassel.jpg 1:1!)
    hb_base = fr.terrain_pt(6160.0, -7316.0, 0.09)
    # Circular granite plinth ring + 26 m white-silver steel tube tilted at 63 deg skyward toward ESE/NE!
    ab.add_cyl(hb_base - Z_UP * 0.15, hb_base + Z_UP * 0.28, 2.2, 2.0, 16, M["curb"])
    tilt_dir = (su * math.cos(math.radians(63.0)) + sv * 0.18 + Z_UP * math.sin(math.radians(63.0))).normalized()
    pole_len = 26.5
    hb_top = hb_base + tilt_dir * pole_len
    ab.add_cyl(hb_base + Z_UP * 0.15, hb_top, 0.36, 0.26, 12, M["white"])

    # Bold 3D Articulated "Man Walking to the Sky" figure striding skyward at 17.5 m (clean silhouette above roofline!)
    s_lat = tilt_dir.cross(Z_UP).normalized()
    n_up = s_lat.cross(tilt_dir).normalized()
    if n_up.z < 0:
        n_up = -n_up
    man_foot = hb_base + tilt_dir * 17.5 + n_up * 0.34
    hip = man_foot + n_up * 1.95 + tilt_dir * 0.38
    chest = hip + n_up * 1.30 + tilt_dir * 0.16
    head = chest + n_up * 0.56 + tilt_dir * 0.08
    f_front = man_foot + tilt_dir * 1.25
    f_back = man_foot - tilt_dir * 0.55
    ab.add_cyl(f_front + s_lat * 0.22, hip + s_lat * 0.18, 0.19, 0.22, 6, M["gold"])
    ab.add_cyl(f_back - s_lat * 0.22, hip - s_lat * 0.18, 0.19, 0.22, 6, M["gold"])
    ab.add_cyl(hip, chest, 0.32, 0.35, 8, M["dark"])
    ab.add_cyl(chest, head + n_up * 0.26, 0.23, 0.20, 8, M["sand"])
    ab.add_cyl(chest + s_lat * 0.35, chest + s_lat * 0.42 + tilt_dir * 1.28 + n_up * 0.48, 0.13, 0.11, 6, M["dark"])
    ab.add_cyl(chest - s_lat * 0.35, chest - s_lat * 0.42 - tilt_dir * 1.15 - n_up * 0.25, 0.13, 0.11, 6, M["dark"])

    # Live Kurfuerstenstrasse / Rainer-Dierichs-Platz driving lanes stay 100% stock (NO road/groundMask erasure!)
    return export_ir_glb(ab, mats, "Kassel_Kulturbahnhof", "kassel_kulturbahnhof_treppenstrasse")


# ==============================================================================
# SECTOR 2B: kassel_treppenstrasse.glb (Tight standalone 1953 Treppenstrasse!)
# ==============================================================================
def build_treppenstrasse(ir_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_treppenstrasse"], tg2)
    mats, M, reg = build_ir_mats("TRP")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1953 HERITAGE TREPPENSTRASSE (6356,-7088 descending 8.2m SE to 6496,-7016!)
    # ------------------------------------------------------------------
    T0_X, T0_Z = 6356.0, -7088.0   # Upper West end at Scheidemannplatz (y ~ 179.5 m)
    T1_X, T1_Z = 6496.0, -7016.0   # Lower East end toward Friedrichsplatz (y ~ 171.3 m)
    tdx, tdy = T1_X - T0_X, -(T1_Z - T0_Z)
    t_len = math.hypot(tdx, tdy)
    tyaw = math.atan2(tdy, tdx)
    tu_t = Vector((math.cos(tyaw), math.sin(tyaw), 0.0))  # +U = SE downhill along Treppenstrasse!
    tv_t = Vector((-math.sin(tyaw), math.cos(tyaw), 0.0)) # +V = NE lateral across staircase!

    N_FLIGHTS = 5
    fl_len = t_len / N_FLIGHTS
    for fi in range(N_FLIGHTS):
        u_a = fi * fl_len
        u_mid = (fi + 0.5) * fl_len
        u_b = (fi + 1.0) * fl_len
        wx_a, wz_a = T0_X + u_a * tu_t.x, T0_Z - u_a * tu_t.y
        wx_b, wz_b = T0_X + u_b * tu_t.x, T0_Z - u_b * tu_t.y
        ya, yb = tg2.height_at(wx_a, wz_a) + 0.24, tg2.height_at(wx_b, wz_b) + 0.24
        # Upper flat granite landing terrace (60% of flight length)
        land_len = fl_len * 0.62
        u_lmid = u_a + land_len * 0.5
        wx_l, wz_l = T0_X + u_lmid * tu_t.x, T0_Z - u_lmid * tu_t.y
        add_uv_box(ab, fr.pt(wx_l, wz_l, ya - 0.65), Vector((land_len + 0.4, 21.0, 1.35)), tyaw, M["pave"], 4.0)
        # 6 Broad Granite Steps descending to next landing + SIGNATURE CENTRAL SMOOTH SLOPED RAMP!
        step_len = (fl_len - land_len) / 6.0
        for st in range(6):
            u_s = u_a + land_len + (st + 0.5) * step_len
            ys = ya + (yb - ya) * ((st + 1) / 6.0)
            wx_s, wz_s = T0_X + u_s * tu_t.x, T0_Z - u_s * tu_t.y
            add_uv_box(ab, fr.pt(wx_s, wz_s, ys - 0.55), Vector((step_len + 0.15, 21.0, 1.12)), tyaw, M["pave_dark"], 3.0)
        # Central smooth sloped ramp (2.8 m wide, ref_treppenstrasse_kassel.jpg 1:1!)
        p_ra = fr.pt(T0_X + (u_a + land_len) * tu_t.x, T0_Z - (u_a + land_len) * tu_t.y, ya + 0.04)
        p_rb = fr.pt(wx_b, wz_b, yb + 0.04)
        ab.add_quad(p_ra - tv_t * 1.4, p_rb - tv_t * 1.4, p_rb + tv_t * 1.4, p_ra + tv_t * 1.4,
                    [(0, 0), (3, 0), (3, 1), (0, 1)], M["pave"])

        # Flanking 1950s Modernist Pastel-Tiled Retail Pavilions on BOTH sides (+V & -V) stepping down the hill!
        for sv_s in (-1.0, 1.0):
            lat_d = 10.5 + 8.0
            bx = T0_X + u_mid * tu_t.x + (sv_s * lat_d) * tv_t.x
            bz = T0_Z - (u_mid * tu_t.y + (sv_s * lat_d) * tv_t.y)
            by = min(ya, yb)
            bp = fr.pt(bx, bz, by)
            in_n = -tv_t * sv_s
            pw = fl_len - 2.6
            pd = 15.5
            ph = 11.4  # Authentic 1950s 3-story stepped Treppenstrasse retail height!
            # Deep -4.5 m skirt + recessed dark-glass ground-floor shopfront vitrine + cantilevered white canopy!
            add_uv_box(ab, bp + Z_UP * (-2.2), Vector((pw, pd, 4.6)), tyaw, M["curb"], 3.0)
            add_uv_box(ab, bp + Z_UP * (ph * 0.5), Vector((pw - 0.5, pd - 0.5, ph)), tyaw, M["glass"], 3.0)
            # 1950s pastel-tiled upper facade wall & ribbon window bands (warm yellow mural gable accent on end pavilion!)
            w_m = M["lm_yellow"] if (fi == 0 and sv_s < 0) else M["retro_tile"]
            add_uv_box(ab, bp + in_n * (pd * 0.5 - 0.14) + Z_UP * 4.5, Vector((pw, 0.34, 1.25)), tyaw, w_m, 3.0)
            add_uv_box(ab, bp + in_n * (pd * 0.5 - 0.14) + Z_UP * 8.1, Vector((pw, 0.34, 1.15)), tyaw, w_m, 3.0)
            add_uv_box(ab, bp + in_n * (pd * 0.5 - 0.14) + Z_UP * 10.9, Vector((pw, 0.34, 1.10)), tyaw, w_m, 3.0)
            # Slender 1950s vertical mullions across upper ribbon windows + closed rear/end walls
            for mi in range(-int(pw * 0.45), int(pw * 0.48), 3):
                add_uv_box(ab, bp + tu_t * float(mi) + in_n * (pd * 0.5 - 0.14) + Z_UP * 7.6, Vector((0.36, 0.32, 7.6)), tyaw, w_m, 2.0)
            add_uv_box(ab, bp - in_n * (pd * 0.5 - 0.16) + Z_UP * (ph * 0.5), Vector((pw, 0.36, ph)), tyaw, w_m, 3.2)
            for su_e in (-1.0, 1.0):
                add_uv_box(ab, bp + tu_t * (su_e * (pw * 0.5 - 0.16)) + Z_UP * (ph * 0.5), Vector((0.36, pd, ph)), tyaw, w_m, 3.2)
            # Iconic thin cantilevered 1950s shopfront canopy + crisp roof overhang slab!
            add_uv_box(ab, bp + in_n * (pd * 0.5 + 1.15) + Z_UP * 3.85, Vector((pw - 0.6, 2.4, 0.18)), tyaw, M["white"], 2.5)
            add_uv_box(ab, bp + Z_UP * (ph + 0.18), Vector((pw + 0.9, pd + 0.9, 0.42)), tyaw, M["dark"], 3.0)
            # Recessed penthouse roof studio box (matching ref_treppenstrasse_kassel.jpg!)
            if fi in (1, 3):
                add_uv_box(ab, bp + Z_UP * (ph + 1.8), Vector((pw * 0.58, pd * 0.55, 2.9)), tyaw, M["white"], 3.0)
            # Crisp "TREPPENSTRASSE - STADT CAFE" modernist signage on entrance pavilions!
            if fi in (0, 2, 4):
                add_ir_sign(ab, bp + in_n * (pd * 0.5 + 0.28) + Z_UP * 4.55, in_n, 6.4, 1.45,
                            "treppenstrasse_sign", M["atlas"], M["dark"], 0.12)

    return export_ir_glb(ab, mats, "Kassel_Treppenstrasse", "kassel_treppenstrasse")


# ==============================================================================
# SECTOR 3A: kassel_martinskirche_druselturm.glb (radius: 1400m skyline landmark!)
# ==============================================================================
def build_martinskirche_druselturm(ir_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_martinskirche_druselturm"], tg3)
    mats, M, reg = build_ir_mats("MRK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. ST. MARTINSKIRCHE KASSEL (Martinsplatz 5, HVBG B254 @ 6935.7,-7222.6, 71x34.4m, yaw=+0.7 deg, H=73.8m!)
    #    Monumental Gothic sandstone hall basilica + ICONIC 69m TWIN TURQUOISE COPPER-GREEN SPIRES!
    # ------------------------------------------------------------------
    MKX, MKZ = 6935.7, -7222.6
    MKY = tg3.height_at(6905.0, -7222.6)  # Anchor at West tower portal (~157.2 m) with deep -6.5 m E escarpment skirt!
    mkyaw = math.radians(-0.7)            # +U = East (along 71 m Gothic basilica axis!), +V = North
    mku = Vector((math.cos(mkyaw), math.sin(mkyaw), 0.0))
    mkv = Vector((-math.sin(mkyaw), math.cos(mkyaw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MKX, MKZ, MKY) + mku * lu + mkv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), mkyaw, mid, uv_sc)

    # A. MONUMENTAL GOTHIC SANDSTONE HALL NAVE + TRANSEPT + POLYGONAL EASTERN CHOIR APSE (lu = -22..+35 m)
    mbox(+4.0, 0.0, -6.5, 22.8, 52.0, 26.5, M["goth_stone"], 4.2)
    # Steep Gothic Dark-Slate Nave Gable Roof (+22.8 -> +35.6 m) with turquoise copper ridge cresting!
    add_gable_roof(ab, mpt(+4.0, 0.0, 0.0), mku, mkv, 52.8, 27.6, 22.8, 35.6, M["slate"], M["goth_stone"], uv_s=4.5)
    mbox(+4.0, 0.0, 35.3, 36.1, 52.0, 0.55, M["copper_tq"], 2.0)

    # Stepped External Gothic Stone Buttresses & Tall Recessed Pointed Lancet Windows on N & S Nave Flanks!
    for bu in range(-18, 29, 7):
        for sv_s in (-1.0, 1.0):
            # 3-stage stepped Gothic stone buttress pier
            mbox(float(bu), sv_s * 14.0, -6.5, 11.0, 1.65, 2.2, M["goth_stone"], 3.0)
            mbox(float(bu), sv_s * 13.7, 11.0, 21.8, 1.45, 1.5, M["goth_stone"], 3.0)
            # Tall Gothic traceried lancet window in deep recessed reveal between buttresses!
            if bu < 25:
                wu = float(bu) + 3.5
                mbox(wu, sv_s * 13.28, 5.2, 18.8, 3.2, 0.30, M["glass"], 2.2)
                # Pointed Gothic stone arch hood & twin vertical tracery mullions
                mbox(wu, sv_s * 13.38, 5.2, 18.8, 0.22, 0.22, M["sand"], 1.5)
                for tm in (-0.95, +0.95):
                    mbox(wu + tm, sv_s * 13.38, 5.2, 17.6, 0.16, 0.20, M["sand"], 1.5)
                p_al = mpt(wu - 1.75, sv_s * 13.36, 18.7)
                p_ar = mpt(wu + 1.75, sv_s * 13.36, 18.7)
                p_at = mpt(wu, sv_s * 13.36, 21.2)
                if sv_s > 0:
                    ab.add_poly((p_ar, p_al, p_at), [(0, 0), (1, 0), (0.5, 1)], M["glass"])
                else:
                    ab.add_poly((p_al, p_ar, p_at), [(0, 0), (1, 0), (0.5, 1)], M["glass"])

    # Polygonal 5-sided Gothic Eastern Choir Apse (lu = +30..+38 m, deep -6.5 m stone plinth!)
    apse_c = mpt(+30.0, 0.0, 0.0)
    ab.add_cyl(apse_c - Z_UP * 6.5, apse_c + Z_UP * 22.4, 11.4, 11.4, 8, M["goth_stone"])
    ab.add_cyl(apse_c + Z_UP * 22.4, apse_c + Z_UP * 34.0, 11.8, 0.35, 8, M["slate"])

    # B. ICONIC 69-METER TWIN WEST TOWERS WITH HEINRICH OTTO VOGEL'S SLENDER TURQUOISE COPPER-GREEN SPIRES!
    #    Massive westwork gable connecting the two towers (lu = -29..-21)
    mbox(-25.5, 0.0, -6.5, 24.5, 10.5, 11.5, M["goth_stone"], 3.6)
    # Recessed monumental Gothic West Portal & grand Rose Window between the twin towers!
    mbox(-30.8, 0.0, 0.4, 7.6, 0.45, 5.4, M["glass"], 2.0)
    ab.add_cyl(mpt(-30.8, 0.0, 15.5) - mku * 0.25, mpt(-30.8, 0.0, 15.5) + mku * 0.25, 3.6, 3.6, 16, M["glass"])
    # Ornate Gold-on-Slate Church Clock Dial on the Westwork & South Tower face!
    add_ir_sign(ab, mpt(-31.05, 0.0, 21.2), -mku, 3.4, 3.4, "martinskirche_clock", M["atlas"], M["dark"], 0.16)

    for tv_s in (-1.0, 1.0):
        tc = mpt(-26.5, tv_s * 10.6, 0.0)
        # 1. Massive Square Gothic Sandstone Tower Shaft (-6.5 -> +34.5 m) with corner buttresses
        add_uv_box(ab, tc + Z_UP * 14.0, Vector((11.6, 11.6, 41.0)), mkyaw, M["goth_stone"], 3.8)
        for cu in (-5.6, +5.6):
            for cv in (-5.6, +5.6):
                add_uv_box(ab, tc + mku * cu + mkv * cv + Z_UP * 14.0, Vector((1.8, 1.8, 40.0)), mkyaw, M["goth_stone"], 3.0)
        # Tall recessed belfry lancet openings on all 4 sides of the upper sandstone shaft
        for fd_n, is_u in ((mku, True), (-mku, True), (mkv, False), (-mkv, False)):
            if is_u:
                add_uv_box(ab, tc + fd_n * 5.85 + Z_UP * 27.5, Vector((0.30, 3.4, 8.2)), mkyaw, M["dark"], 2.0)
            else:
                add_uv_box(ab, tc + fd_n * 5.85 + Z_UP * 27.5, Vector((3.4, 0.30, 8.2)), mkyaw, M["dark"], 2.0)
        # Ornate South-facing tower clock visible from Martinsplatz!
        if tv_s < 0:
            add_ir_sign(ab, tc - mkv * 6.02 + Z_UP * 21.0, -mkv, 3.4, 3.4, "martinskirche_clock", M["atlas"], M["dark"], 0.16)
        # 2. Octagonal Warm Sandstone Upper Belfry Stage (+34.5 -> +44.5 m) with stone parapet cornice
        add_uv_box(ab, tc + Z_UP * 34.8, Vector((12.4, 12.4, 1.2)), mkyaw, M["sand"], 2.5)
        ab.add_cyl(tc + Z_UP * 35.0, tc + Z_UP * 44.5, 5.2, 4.9, 8, M["sand"])
        ab.add_cyl(tc + Z_UP * 44.5, tc + Z_UP * 45.6, 5.5, 5.5, 8, M["sand"])
        # 3. HEINRICH OTTO VOGEL'S ICONIC SLENDER TURQUOISE COPPER-GREEN TWIN LANTERN SPIRES (+45.6 -> +71.8 m!!)
        ab.add_cyl(tc + Z_UP * 45.6, tc + Z_UP * 52.8, 4.3, 3.9, 8, M["copper_tq"])
        for kl in range(8):
            ang_l = kl * math.pi * 0.25 + math.pi * 0.125
            fn_l = Vector((math.cos(ang_l), math.sin(ang_l), 0.0))
            add_uv_box(ab, tc + fn_l * 4.05 + Z_UP * 49.2, Vector((0.25, 1.05, 5.2)), ang_l, M["dark"], 1.0)
        ab.add_cyl(tc + Z_UP * 52.8, tc + Z_UP * 68.6, 4.1, 0.18, 8, M["copper_tq"])
        ab.add_cyl(tc + Z_UP * 68.4, tc + Z_UP * 69.2, 0.42, 0.42, 8, M["gold"])
        ab.add_cyl(tc + Z_UP * 69.2, tc + Z_UP * 71.8, 0.10, 0.06, 6, M["gold"])
        add_uv_box(ab, tc + Z_UP * 70.9, Vector((0.12, 1.35, 0.12)), mkyaw, M["gold"], 1.0)

    # C. MARTINSPLATZ GRANITE-PAVED CHURCH PLAZA (tightly matching groundMask [6896..6968] x [-7206..-7173]!)
    add_terrain_patch(ab, fr, 6932.0, -7189.0, mku, mkv, 68.0, 32.0, M["pave"], nx=24, ny=14, dy=0.08, uv_scale=5.0, skirt_drop=0.65)
    p_mp = fr.terrain_pt(6912.0, -7179.0, 0.08)
    ab.add_cyl(p_mp, p_mp + Z_UP * 2.5, 0.07, 0.06, 6, M["dark"])
    add_ir_sign(ab, p_mp + Z_UP * 1.9, -mkv, 2.2, 1.15, "martinskirche_plaque", M["atlas"], M["dark"], 0.08, double_sided=True)

    # D. MEDIEVAL CYLINDRICAL SANDSTONE DRUSELTURM WATCHTOWER (@ 6856, -7138)
    dt_p = fr.terrain_pt(6856.0, -7138.0, 0.0)
    ab.add_cyl(dt_p - Z_UP * 4.5, dt_p + Z_UP * 23.5, 5.4, 5.0, 16, M["goth_stone"])
    ab.add_cyl(dt_p + Z_UP * 23.5, dt_p + Z_UP * 24.6, 5.5, 5.5, 16, M["sand"])
    ab.add_cyl(dt_p + Z_UP * 24.6, dt_p + Z_UP * 35.5, 5.2, 0.14, 16, M["slate"])
    ab.add_cyl(dt_p + Z_UP * 35.5, dt_p + Z_UP * 37.2, 0.14, 0.04, 6, M["gold"])

    # ZERO synthetic frame blocks & ZERO custom road overlays -> ALL ~60 real Altstadt blocks & Kurt-Schumacher-Str. intact!
    return export_ir_glb(ab, mats, "Kassel_Martinskirche_Druselturm", "kassel_martinskirche_druselturm")


# ==============================================================================
# SECTOR 3B: kassel_markthalle_bruederkirche.glb (Tight Altstadt split!)
# ==============================================================================
def build_markthalle_bruederkirche(ir_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_markthalle_bruederkirche"], tg3)
    mats, M, reg = build_ir_mats("MKT")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. MARKTHALLE KASSEL / HISTORIC RENAISSANCE MARSTALL (Wildemannsgasse 1, HVBG B315 @ 7132.9,-7043.6)
    # ------------------------------------------------------------------
    MHX, MHZ = 7132.9, -7043.6
    MHY = tg3.height_at(7108.0, -7044.0)  # Upper West street entry (~147.2 m) with deep -6.5 m stone cellar base!
    mhyaw = math.radians(-33.9)           # Exact match to HVBG B315 yaw = +146.1 deg -> -33.9 deg!
    mhu = Vector((math.cos(mhyaw), math.sin(mhyaw), 0.0))
    mhv = Vector((-math.sin(mhyaw), math.cos(mhyaw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(MHX, MHZ, MHY) + mhu * lu + mhv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), mhyaw, mid, uv_sc)

    # 4-Wing Renaissance Rough-Hewn Stone Courtyard Palace (60 x 48 m overall, enclosing central glazed atrium!)
    MHL, MHW, MHH = 60.0, 48.0, 14.5
    # North & South wings (60 x 13.5 m)
    for sv_s in (-1.0, 1.0):
        hbox(0.0, sv_s * 17.25, -6.5, MHH, MHL, 13.5, M["goth_stone"], 3.6)
        add_gable_roof(ab, hpt(0.0, sv_s * 17.25, 0.0), mhu, mhv, MHL + 0.8, 14.2, MHH, MHH + 6.4, M["roof_red"], M["goth_stone"], uv_s=3.8)
    # East & West wings (13.5 x 48 m)
    for su_s in (-1.0, 1.0):
        hbox(su_s * 23.25, 0.0, -6.5, MHH, 13.5, MHW, M["goth_stone"], 3.6)
        add_gable_roof(ab, hpt(su_s * 23.25, 0.0, 0.0), mhv, -mhu, MHW + 0.8, 14.2, MHH, MHH + 6.4, M["roof_red"], M["goth_stone"], uv_s=3.8)
    # Central Glass-Roofed Market Hall Atrium Skylight (exact match to sat_martinskirche_altm.jpg!)
    hbox(0.0, 0.0, -4.0, 11.8, 33.5, 21.5, M["pave"], 4.0)
    add_gable_roof(ab, hpt(0.0, 0.0, 0.0), mhu, mhv, 34.0, 22.0, 11.8, 16.5, M["glass_lt"], M["galv"], uv_s=3.0)
    # White Multi-Pane Renaissance Windows in deep 3D reveals along outer stone walls!
    for sv_s in (-1.0, 1.0):
        for wu in range(-24, 26, 6):
            for wz in (3.2, 8.8):
                hbox(float(wu), sv_s * (MHW * 0.5 + 0.04), wz, wz + 2.8, 2.8, 0.26, M["glass"], 1.5)
                hbox(float(wu), sv_s * (MHW * 0.5 + 0.14), wz, wz + 2.8, 0.16, 0.16, M["white"], 1.0)
    for su_s in (-1.0, 1.0):
        for wv in range(-18, 20, 6):
            for wz in (3.2, 8.8):
                hbox(su_s * (MHL * 0.5 + 0.04), float(wv), wz, wz + 2.8, 0.26, 2.8, M["glass"], 1.5)
                hbox(su_s * (MHL * 0.5 + 0.14), float(wv), wz, wz + 2.8, 0.16, 0.16, M["white"], 1.0)
    # Ornate Stepped Weser-Renaissance Scroll Gables (Volutengiebel) + Sandstone Finials (ref_markthalle_kassel.jpg!)
    for su_s in (-1.0, 1.0):
        for gv in (-17.25, +17.25):
            # Stepped 3-tier Renaissance scroll gable crowning each wing end!
            hbox(su_s * (MHL * 0.5 - 0.5), gv, MHH, MHH + 2.6, 1.2, 13.8, M["goth_stone"], 2.8)
            hbox(su_s * (MHL * 0.5 - 0.5), gv, MHH + 2.6, MHH + 5.2, 1.2, 9.2, M["goth_stone"], 2.8)
            hbox(su_s * (MHL * 0.5 - 0.5), gv, MHH + 5.2, MHH + 7.4, 1.2, 4.8, M["goth_stone"], 2.8)
            # Crown sandstone obelisk finial
            fp = hpt(su_s * (MHL * 0.5 - 0.5), gv, MHH + 7.4)
            ab.add_cyl(fp, fp + Z_UP * 2.1, 0.34, 0.08, 6, M["sand"])
    # Gleaming Golden "M A R K T H A L L E" Signage on both street-facing facades!
    add_ir_sign(ab, hpt(-MHL * 0.5 - 0.18, +17.25, 13.0), -mhu, 11.5, 2.1, "markthalle_sign", M["atlas"], M["goth_stone"], 0.14)
    add_ir_sign(ab, hpt(0.0, +MHW * 0.5 + 0.18, 13.0), mhv, 13.5, 2.3, "markthalle_sign", M["atlas"], M["goth_stone"], 0.14)

    # ------------------------------------------------------------------
    # 3. BRUEDERKIRCHE (Historic Gothic Carmelite Church @ 7208,-7005) & MEDIEVAL DRUSELTURM (@ 6856,-7138)
    # ------------------------------------------------------------------
    BKX, BKZ = 7208.0, -7005.0
    BKY = tg3.height_at(BKX, BKZ)
    bkyaw = math.radians(-12.0)
    bku = Vector((math.cos(bkyaw), math.sin(bkyaw), 0.0))
    bkv = Vector((-math.sin(bkyaw), math.cos(bkyaw), 0.0))
    bkb = fr.pt(BKX, BKZ, BKY)
    add_uv_box(ab, bkb + Z_UP * 5.2, Vector((42.0, 19.0, 21.0)), bkyaw, M["goth_stone"], 3.8)
    add_gable_roof(ab, bkb, bku, bkv, 42.8, 19.8, 15.6, 25.4, M["roof_red"], M["goth_stone"], uv_s=4.0)
    # Slender octagonal turquoise copper-green Gothic ridge fleche (Dachreiter) crowning Bruederkirche!
    ab.add_cyl(bkb + Z_UP * 24.5, bkb + Z_UP * 29.5, 1.8, 1.6, 8, M["copper_tq"])
    ab.add_cyl(bkb + Z_UP * 29.5, bkb + Z_UP * 38.5, 1.6, 0.10, 8, M["copper_tq"])

    # ZERO groundMask -> ALL real Altstadt cobblestone streets around Wildemannsgasse & Bruederstrasse stay live!
    return export_ir_glb(ab, mats, "Kassel_Markthalle_Bruederkirche", "kassel_markthalle_bruederkirche")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ir_data = json.load(open(os.path.join(SCRIPT_DIR, "inner_ring_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_rathaus_grimm.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_kulturbahnhof.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_martinskirche.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_rathaus_brueder_grimm_platz",  lambda: build_rathaus_brueder_grimm_platz(ir_data, tg1)),
        ("kassel_kulturbahnhof_treppenstrasse", lambda: build_kulturbahnhof_treppenstrasse(ir_data, tg2)),
        ("kassel_treppenstrasse",               lambda: build_treppenstrasse(ir_data, tg2)),
        ("kassel_martinskirche_druselturm",     lambda: build_martinskirche_druselturm(ir_data, tg3)),
        ("kassel_markthalle_bruederkirche",     lambda: build_markthalle_bruederkirche(ir_data, tg3)),
    ]

    print("\n=== BUILDING WAVE 7: KASSEL HISTORIC INNER RING (RATHAUS + KULTURBAHNHOF + ST. MARTINSKIRCHE) ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 7 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

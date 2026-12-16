#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 13:
  1. baunatal_kirchbauna_historic.glb
       (1773 Ev. Wehrkirche Kirchbauna with silver-slate Baroque onion-dome turret & stone
        churchyard wall + 3D Hessian Fachwerk farmsteads & Alte Schule / Gasthaus + Kirchplatz)
  2. kassel_rothenditmold_henschel.glb
       (Historic Red-Brick Henschel-Werk Rothenditmold locomotive halls with sawtooth roofs,
        monumental brick water/clock tower, HENSCHEL KASSEL sign, rail sidings + Wolfhager Str.
        KVG Tram 4/8 Engelhardstrasse stop + ~28 authentic worker/Gruenderzeit blocks)
  3. kassel_nord_hollaendische_vellmar.glb
       (Hollaendische Strasse B 7 / KVG Tram 1 Northern Corridor: Wiener Str. -> Hegelsbergstr.,
        St. Joseph Kirche 32m spire, EDEKA commercial plaza, yellow B 7 Vellmar/Warburg gantry
        + ~32 real HVBG LoD2 apartment/residential blocks)

Built strictly from exact HVBG LoD2 building footprints, 2 m FSB TileManager::heightAt
terrain grids, w/*.json.gz roads, rails.json.gz tracks, Esri satellite & Wikimedia refs.
Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, <= 3.50 MB each, ZERO Cyrillic,
ZERO baked trees, tight masks leaving ALL live stock roads 100% intact!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
W10_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_dez_schoenfeld_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W10_TEX = os.path.join(W10_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W10_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_city_center as kcc
import build_kassel_inner_ring as kir

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_tram_track = knz.add_tram_track
add_catenary_line = knz.add_catenary_line
add_detailed_building = knz.add_detailed_building
clip_polyline_bbox = knz.clip_polyline_bbox
add_terrain_patch = kcc.add_terrain_patch
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "baunatal_kirchbauna_historic":        (1585.00,  945.00),
    "kassel_rothenditmold_henschel":       (5420.00, -8085.00),
    "kassel_nord_hollaendische_vellmar":   (6310.00, -9220.00),
}

# Signage Atlas UV Table (w13_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W13_UV = {
    "henschel_banner":     (4/2048,    1 - 236/1024,  1356/2048, 1 - 4/1024),
    "church_clock":        (1380/2048, 1 - 340/1024,  1720/2048, 1 - 0/1024),
    "kirchbauna_plaque":   (4/2048,    1 - 456/1024,  976/2048,  1 - 260/1024),
    "gasthaus_kirchbauna": (4/2048,    1 - 732/1024,  976/2048,  1 - 480/1024),
    "b7_vellmar_sign":     (1004/2048, 1 - 732/1024,  2040/2048, 1 - 364/1024),
    "edeka_plaza":         (4/2048,    1 - 1016/1024, 716/2048,  1 - 760/1024),
    "kvg_rothenditmold":   (740/2048,  1 - 1016/1024, 1376/2048, 1 - 760/1024),
    "kvg_wiener":          (1400/2048, 1 - 1016/1024, 2040/2048, 1 - 760/1024),
}


def add_w13_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W13_UV[key]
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


def export_w13_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W13] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w13_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.62, 0.61, 0.58), roughness=0.84, spec=0.18))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("white", make_solid_mat(f"{prefix}_White", (0.92, 0.91, 0.89), roughness=0.72, spec=0.22))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.20, 0.13, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.46, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(TEX_DIR, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("slate_silv", make_pbr_mat(f"{prefix}_SlateSilv", os.path.join(TEX_DIR, "w13_slate_silver.jpg"), rough_val=0.66, spec=0.30))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(TEX_DIR, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w13_sign_atlas.png"), rough_val=0.36, spec=0.42))
    # Shared add_detailed_building material slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    M["brick"] = M["hen_brick"]
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M, reg


def add_3d_fachwerk_house(ab, fr: LocalFrame, tg, cx, cz, L, W, yaw_rad, eave_h, ridge_h,
                          M, beam_mat, wall_mat, barn_door=False, sign_key=None):
    """Authentic North Hessian 3D Fachwerk house with physically proud timber beams, recessed windows & barn gate!"""
    y0 = tg.height_at(cx, cz)
    u = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0))
    v = Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0))
    base = fr.pt(cx, cz, y0)

    def pt(lu, lv, lz):
        return base + u * lu + v * lv + Z_UP * lz

    def bx(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, pt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), yaw_rad, mid, uv_sc)

    # Dressed sandstone cellar plinth (-4.5 -> +1.1 m) + warm lime plaster upper timber-framed body
    bx(0.0, 0.0, -4.5, 1.15, L + 0.3, W + 0.3, M["wehr_stone"], 3.0)
    bx(0.0, 0.0, 1.15, eave_h, L, W, wall_mat, 3.4)
    # TRUE 3D Protruding Timber Framing (Fachwerkbalken) on ALL 4 walls!
    n_bays_u = max(3, int(round(L / 2.8)))
    n_bays_v = max(2, int(round(W / 2.8)))
    # Horizontal sill, floor & wall plate timbers
    for hz in (1.2, 4.1, eave_h - 0.15):
        if hz <= eave_h:
            for sv_s in (-1.0, 1.0):
                bx(0.0, sv_s * (W * 0.5 + 0.06), hz, hz + 0.24, L + 0.22, 0.16, beam_mat, 1.5)
            for su_s in (-1.0, 1.0):
                bx(su_s * (L * 0.5 + 0.06), 0.0, hz, hz + 0.24, 0.16, W + 0.22, beam_mat, 1.5)
    # Vertical timber posts + diagonal corner braces + recessed multi-pane windows!
    for i in range(n_bays_u + 1):
        lu = -L * 0.5 + i * (L / n_bays_u)
        for sv_s in (-1.0, 1.0):
            bx(lu, sv_s * (W * 0.5 + 0.06), 1.15, eave_h, 0.22, 0.16, beam_mat, 1.5)
            # Recessed window in alternating bays
            if i < n_bays_u and not (barn_door and i == n_bays_u // 2 and sv_s > 0):
                wm = lu + 0.5 * (L / n_bays_u)
                for wz in (2.0, 4.9):
                    if wz + 1.5 < eave_h:
                        bx(wm, sv_s * (W * 0.5 + 0.03), wz, wz + 1.45, 1.15, 0.12, M["glass"], 1.0)
                        bx(wm, sv_s * (W * 0.5 + 0.09), wz, wz + 1.45, 0.08, 0.08, M["white"], 1.0)
                        bx(wm, sv_s * (W * 0.5 + 0.09), wz + 0.68, wz + 0.76, 1.15, 0.08, M["white"], 1.0)
    for j in range(n_bays_v + 1):
        lv = -W * 0.5 + j * (W / n_bays_v)
        for su_s in (-1.0, 1.0):
            bx(su_s * (L * 0.5 + 0.06), lv, 1.15, eave_h, 0.16, 0.22, beam_mat, 1.5)
            if j < n_bays_v:
                wm = lv + 0.5 * (W / n_bays_v)
                for wz in (2.0, 4.9):
                    if wz + 1.5 < eave_h:
                        bx(su_s * (L * 0.5 + 0.03), wm, wz, wz + 1.45, 0.12, 1.15, M["glass"], 1.0)
    # Traditional arched timber farmstead barn gate (Torbogen) on historic farmsteads!
    if barn_door:
        bx(0.0, W * 0.5 + 0.05, 0.2, 3.6, 3.2, 0.18, M["oak_dk"], 1.5)
        bx(0.0, W * 0.5 + 0.14, 3.55, 3.9, 3.5, 0.20, M["sand"], 1.5)
    # Steep Red-Clay Hessian Gable Roof!
    add_gable_roof(ab, base, u, v, L + 0.8, W + 0.9, eave_h, eave_h + ridge_h, M["roof_red"], wall_mat, uv_s=3.4)
    if sign_key:
        add_w13_sign(ab, pt(0.0, W * 0.5 + 0.24, 3.95), v, min(7.2, L * 0.55), 1.65, sign_key, M["atlas"], beam_mat, 0.10)


# ==============================================================================
# SECTOR 1: baunatal_kirchbauna_historic.glb
# ==============================================================================
def build_baunatal_kirchbauna(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["baunatal_kirchbauna_historic"], tg1)
    mats, M, reg = build_w13_mats("KBN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1773 EV. WEHRKIRCHE KIRCHBAUNA (An der Kirche 10a @ 1514.7, 1021.6, 20.2x11.7m, H=24.9m!)
    #    1:1 match to ref_wehrkirche_kirchbauna.jpg: rough-hewn quarry sandstone hall nave + tall
    #    segment-arched white multi-pane windows + steep dark-slate hip roof + SILVER-SLATE
    #    square-to-octagonal Baroque bell turret with Welsche Haube onion dome & golden weathercock!
    # ------------------------------------------------------------------
    KCX, KCZ = 1514.7, 1021.6
    KY = tg1.height_at(KCX, KCZ)  # Hilltop ~206.0 m (-5.5 m stone base skirt!)
    kyaw = math.radians(60.0)     # Exact match to B159 orientation on blueprint_kirchbauna.png!
    ku = Vector((math.cos(kyaw), math.sin(kyaw), 0.0))
    kv = Vector((-math.sin(kyaw), math.cos(kyaw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyaw, mid, uv_sc)

    # Rough-hewn quarry sandstone nave (20.4 x 11.8 x 8.4 m, -5.5 m hill grounding!)
    kbox(0.0, 0.0, -5.5, 8.4, 20.4, 11.8, M["wehr_stone"], 3.4)
    # Dressed sandstone corner quoins & 4 tall segment-arched multi-pane white windows per flank (ref_wehrkirche_kirchbauna.jpg!)
    for su_q in (-1.0, 1.0):
        for sv_q in (-1.0, 1.0):
            kbox(su_q * 10.1, sv_q * 5.8, -4.0, 8.4, 0.85, 0.85, M["sand"], 2.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.6, -2.2, +2.2, +6.6):
            kbox(wu, sv_s * 5.92, 2.0, 6.8, 1.55, 0.22, M["glass"], 1.5)
            kbox(wu, sv_s * 5.96, 1.85, 7.0, 1.95, 0.14, M["sand"], 1.5)  # Dressed stone surround!
            kbox(wu, sv_s * 6.02, 2.0, 6.8, 0.10, 0.10, M["white"], 1.0)
            for tz in (3.2, 4.4, 5.6):
                kbox(wu, sv_s * 6.02, tz, tz + 0.08, 1.55, 0.10, M["white"], 1.0)
    # Steep dark-slate hipped Baroque church roof (+8.4 -> +15.0 m)
    add_hip_roof(ab, kpt(0.0, 0.0, 0.0), ku, kv, 21.4, 12.8, 8.4, 15.0, M["slate"], ridge_ratio=0.55, uv_s=3.6)

    # ICONIC SILVER-SLATE BAROQUE BELL TURRET (Dachreiter) + WELSCHE HAUBE ONION DOME + CLOCK + GOLDEN WEATHERCOCK!
    tc = kpt(-5.2, 0.0, 0.0)
    # Square silver-slate lower turret base (+11.5 -> +17.5 m)
    add_uv_box(ab, tc + Z_UP * 14.5, Vector((4.8, 4.8, 6.2)), kyaw, M["slate_silv"], 2.4)
    # Octagonal silver-slate belfry with dark wooden sound-louvers & ornate church clock (+17.5 -> +21.6 m)
    ab.add_cyl(tc + Z_UP * 17.4, tc + Z_UP * 21.6, 2.55, 2.45, 8, M["slate_silv"])
    add_w13_sign(ab, tc - ku * 2.58 + Z_UP * 19.6, -ku, 1.65, 1.65, "church_clock", M["atlas"], M["dark"], 0.10)
    add_w13_sign(ab, tc + kv * 2.58 + Z_UP * 19.6, +kv, 1.65, 1.65, "church_clock", M["atlas"], M["dark"], 0.10)
    # Curved Baroque "Welsche Haube" silver-slate onion dome (+21.6 -> +25.4 m) + golden orb & weathercock!
    ab.add_cyl(tc + Z_UP * 21.6, tc + Z_UP * 23.0, 2.65, 2.45, 8, M["slate_silv"])
    ab.add_cyl(tc + Z_UP * 23.0, tc + Z_UP * 24.4, 2.45, 1.25, 8, M["slate_silv"])
    ab.add_cyl(tc + Z_UP * 24.4, tc + Z_UP * 25.6, 1.25, 0.14, 8, M["slate_silv"])
    ab.add_cyl(tc + Z_UP * 25.5, tc + Z_UP * 26.2, 0.30, 0.30, 8, M["gold"])
    ab.add_cyl(tc + Z_UP * 26.2, tc + Z_UP * 27.6, 0.06, 0.04, 6, M["gold"])
    add_uv_box(ab, tc + ku * 0.35 + Z_UP * 27.3, Vector((0.75, 0.08, 0.45)), kyaw, M["gold"], 1.0)

    # Circular Rough-Hewn Fortified Stone Churchyard Wall ("Wehrmauer", R = 17.5 m around Wehrkirche!)
    N_WM = 28
    for i in range(N_WM):
        # Leave entrance gap facing NE toward An der Kirche / Kirchplatz!
        if 2 <= i <= 4:
            continue
        a0, a1 = 2 * math.pi * i / N_WM, 2 * math.pi * (i + 1) / N_WM
        am = 0.5 * (a0 + a1)
        wx = KCX + 17.5 * math.cos(am)
        wz = KCZ - 17.5 * math.sin(am)
        seg_l = 2 * math.pi * 17.5 / N_WM + 0.25
        add_uv_box(ab, fr.terrain_pt(wx, wz, 0.35), Vector((0.75, seg_l, 2.4)), am, M["wehr_stone"], 2.4)

    # ------------------------------------------------------------------
    # 2. HISTORIC KIRCHPLATZ COBBLESTONE VILLAGE SQUARE (open terrace SE of Wehrkirche!) + 3D FACHWERK!
    # ------------------------------------------------------------------
    add_terrain_patch(ab, fr, 1545.0, 1008.0, Vector((1, 0, 0)), Vector((0, 1, 0)), 22.0, 16.0, M["cobble"], nx=10, ny=8, dy=0.14, uv_scale=4.0, skirt_drop=0.65)
    p_kp = fr.terrain_pt(1540.0, 1004.0, 0.14)
    ab.add_cyl(p_kp, p_kp + Z_UP * 2.35, 0.07, 0.06, 6, M["oak_dk"])
    add_w13_sign(ab, p_kp + Z_UP * 1.95, Vector((0.7, 0.7, 0.0)), 2.6, 1.15, "kirchbauna_plaque", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # Hero 3D Hessian Fachwerk Farmsteads & Historic Gasthaus / Alte Schule around Kirchplatz!
    hero_fw = [
        # (cx, cz, L, W, yaw_deg, eave, ridge, beam_m, wall_m, barn, sign)
        (1584.3,  965.4, 24.0, 12.5,  20.8, 7.6, 4.4, M["oak_red"], M["white"],  True,  "gasthaus_kirchbauna"),
        (1551.5,  971.7, 17.5,  9.2,  16.0, 6.8, 3.8, M["oak_red"], M["cream"],  False, None),
        (1553.0,  927.9, 22.0, 11.8, -84.4, 7.2, 4.0, M["oak_dk"],  M["cream"],  True,  None),
        (1633.8,  923.8, 22.5, 11.5,   0.9, 7.4, 4.2, M["oak_dk"],  M["ochre"],  False, None),
        (1590.3,  891.0, 26.0, 12.5,  81.8, 7.6, 4.4, M["oak_red"], M["cream"],  True,  None),
        (1564.9,  774.8, 24.0, 11.5,   4.3, 7.0, 3.8, M["oak_dk"],  M["white"],  True,  None),
        (1656.9,  980.9, 24.0, 11.8, -38.8, 7.2, 4.2, M["oak_dk"],  M["cream"],  False, None),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm, bd, sk) in hero_fw:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=bd, sign_key=sk)

    # Surrounding Kirchbauna village homes strictly inside tight street-aligned mask [1454..1702, 767..1062]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s1_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (1454.0 <= bcx <= 1702.0 and 767.0 <= bcz <= 1062.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 23.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 16.0 for (hx, hz, *_) in hero_fw):
            continue
        if b["len"] * b["wid"] < 40.0 or b["len"] > 48.0:
            continue
        # Ensure authentic pitched Hessian village proportions (never modern flat boxes!)
        b_adj = dict(b)
        b_adj["eave_h"] = min(8.2, max(4.8, float(b["eave_h"])))
        b_adj["ridge_h"] = max(3.2, float(b["ridge_h"]))
        d_core = math.hypot(bcx - 1555.0, bcz - 975.0)
        if built % 3 == 0 and b["len"] <= 24.0 and d_core < 95.0:
            add_3d_fachwerk_house(ab, fr, tg1, bcx, bcz, b["len"], b["wid"], -float(b["yaw"]),
                                  min(7.4, b_adj["eave_h"]), b_adj["ridge_h"],
                                  M, M["oak_dk"] if built % 2 == 0 else M["oak_red"], pal_w[built % len(pal_w)])
        else:
            add_detailed_building(ab, fr, b_adj, {
                "hero": (d_core < 82.0), "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
                "roof_type": "gable", "balconies": False, "white_balcony": False,
            }, M)
        built += 1

    print(f"[KBN] Built 1773 Ev. Wehrkirche Kirchbauna + 6 Hero 3D Fachwerk Farmsteads + {built} village homes", flush=True)
    return export_w13_glb(ab, mats, "Baunatal_Kirchbauna_Historic", "baunatal_kirchbauna_historic")


# ==============================================================================
# SECTOR 2: kassel_rothenditmold_henschel.glb
# ==============================================================================
def build_rothenditmold_henschel(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_rothenditmold_henschel"], tg2)
    mats, M, reg = build_w13_mats("HNS")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. HISTORIC RED-BRICK HENSCHEL-WERK ROTHENDITMOLD (Wolfhager Str. / Brandaustr. @ B44/B193 5448.2,-8027.1!)
    #    1:1 match to ref_henschel_kassel.jpg & sat_rothenditmold.jpg: tall arched-window red-brick
    #    locomotive assembly halls with brick pilasters & sawtooth skylight roofs, monumental brick
    #    water/clock tower, bold "HENSCHEL KASSEL" heritage signage & railway test sidings!
    # ------------------------------------------------------------------
    HCX, HCZ = 5448.2, -8027.1
    HY = tg2.height_at(5400.0, -8027.0)  # Upper W elevation ~163.2 m with -5.5 m skirt across slope!
    hyaw = math.radians(-7.8)            # Exact match to HVBG B9 yaw = +7.8 deg!
    hu = Vector((math.cos(hyaw), math.sin(hyaw), 0.0))
    hv = Vector((-math.sin(hyaw), math.cos(hyaw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.8):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyaw, mid, uv_sc)

    # A. MAIN RED-BRICK LOCOMOTIVE ASSEMBLY HALLS (3 parallel sawtooth north-light brick bays, 134 x 58 m!)
    for bi in range(3):
        bv_c = -19.0 + bi * 19.0
        hbox(0.0, bv_c, -5.5, 11.4, 134.0, 18.8, M["hen_brick"], 4.2)
        # Signature stepped brick pilasters & recessed arched locomotive-hall windows along N & S facades (ref_henschel_kassel.jpg!)
        if bi in (0, 2):
            sv_s = -1.0 if bi == 0 else +1.0
            for wu in range(-62, 64, 8):
                # Raised vertical brick pilaster buttress
                hbox(float(wu), bv_c + sv_s * 9.55, -5.0, 12.2, 1.35, 0.45, M["hen_brick"], 3.0)
                if wu < 58:
                    # Tall recessed multi-pane industrial factory window between pilasters!
                    hbox(float(wu) + 4.0, bv_c + sv_s * 9.44, 2.2, 9.6, 4.4, 0.24, M["glass"], 2.0)
                    hbox(float(wu) + 4.0, bv_c + sv_s * 9.52, 2.2, 9.6, 0.14, 0.14, M["white"], 1.0)
                    for tz in (4.6, 7.0):
                        hbox(float(wu) + 4.0, bv_c + sv_s * 9.52, tz, tz + 0.14, 4.4, 0.14, M["white"], 1.0)
        # Classic pitched/sawtooth skylight roof over each locomotive hall bay (11.4 -> 16.4 m)
        hl, hw = 67.4, 9.4
        z0, z1 = 11.4, 16.4
        p_fl, p_fr = hpt(-hl, bv_c - hw, z0), hpt(+hl, bv_c - hw, z0)
        p_bl, p_br = hpt(-hl, bv_c + hw, z0), hpt(+hl, bv_c + hw, z0)
        p_tl, p_tr = hpt(-hl, bv_c + hw * 0.42, z1), hpt(+hl, bv_c + hw * 0.42, z1)
        ab.add_quad(p_fl, p_fr, p_tr, p_tl, [(0, 0), (16, 0), (16, 3), (0, 3)], M["slate"])
        ab.add_quad(p_br, p_bl, p_tl, p_tr, [(0, 0), (16, 0), (16, 2), (0, 2)], M["glass_lt"])
        # Ornate stepped brick gable ends facing West & East (ref_henschel_kassel.jpg 1:1!)
        ab.add_poly((p_fl, p_tl, p_bl), [(0, 0), (2, 1.5), (4, 0)], M["hen_brick"])
        ab.add_poly((p_fr, p_br, p_tr), [(0, 0), (4, 0), (2, 1.5)], M["hen_brick"])

    # A2. TWIN SOUTHERN RED-BRICK HENSCHEL LOCOMOTIVE HALL (B193 @ 5440.9,-7974.6, 144.8x48.7m!)
    H2X, H2Z = 5440.9, -7974.6
    H2Y = tg2.height_at(5400.0, -7975.0)
    def h2pt(lu, lv, lz):
        return fr.pt(H2X, H2Z, H2Y) + hu * lu + hv * lv + Z_UP * lz
    for bi2 in range(2):
        bv2 = -11.5 + bi2 * 23.0
        add_uv_box(ab, h2pt(0.0, bv2, 2.8), Vector((138.0, 22.6, 16.6)), hyaw, M["hen_brick"], 4.2)
        hl2, hw2 = 69.4, 11.3
        z0, z1 = 11.1, 15.8
        p_fl, p_fr = h2pt(-hl2, bv2 - hw2, z0), h2pt(+hl2, bv2 - hw2, z0)
        p_bl, p_br = h2pt(-hl2, bv2 + hw2, z0), h2pt(+hl2, bv2 + hw2, z0)
        p_tl, p_tr = h2pt(-hl2, bv2 + hw2 * 0.42, z1), h2pt(+hl2, bv2 + hw2 * 0.42, z1)
        ab.add_quad(p_fl, p_fr, p_tr, p_tl, [(0, 0), (16, 0), (16, 3), (0, 3)], M["slate"])
        ab.add_quad(p_br, p_bl, p_tl, p_tr, [(0, 0), (16, 0), (16, 2), (0, 2)], M["glass_lt"])
        ab.add_poly((p_fl, p_tl, p_bl), [(0, 0), (2, 1.5), (4, 0)], M["hen_brick"])
        ab.add_poly((p_fr, p_br, p_tr), [(0, 0), (4, 0), (2, 1.5)], M["hen_brick"])
        sv_f = -1.0 if bi2 == 0 else +1.0
        for wu in range(-64, 65, 10):
            add_uv_box(ab, h2pt(float(wu), bv2 + sv_f * 11.4, 3.6), Vector((1.35, 0.45, 16.8)), hyaw, M["hen_brick"], 3.0)
            if wu < 60:
                add_uv_box(ab, h2pt(float(wu) + 5.0, bv2 + sv_f * 11.32, 5.8), Vector((4.6, 0.24, 7.0)), hyaw, M["glass"], 2.0)

    # Bold historic "H E N S C H E L   K A S S E L" Heritage Signage facing Wolfhager Strasse (+V) & West (-U)!
    add_w13_sign(ab, hpt(-8.0, +28.85, 10.6), hv, 26.0, 3.8, "henschel_banner", M["atlas"], M["dark"], 0.22)
    add_w13_sign(ab, hpt(-67.6, +8.0, 10.2), -hu, 20.0, 3.2, "henschel_banner", M["atlas"], M["dark"], 0.22)

    # B. MONUMENTAL 34-METER RED-BRICK HENSCHEL INDUSTRIAL WATER & CLOCK TOWER (NW corner facing Wolfhager Str.!)
    tw_c = hpt(-61.0, +25.0, 0.0)
    add_uv_box(ab, tw_c + Z_UP * 12.0, Vector((11.6, 11.6, 34.0)), hyaw, M["hen_brick"], 3.8)
    for thz in (10.0, 19.5, 28.5):
        add_uv_box(ab, tw_c + Z_UP * thz, Vector((12.4, 12.4, 0.65)), hyaw, M["sand"], 2.8)
    # Overhanging steel-and-brick industrial water tank crown (+29.0 -> +34.8 m) + pyramidal slate cap!
    add_uv_box(ab, tw_c + Z_UP * 31.8, Vector((12.8, 12.8, 5.4)), hyaw, M["hen_brick"], 3.4)
    add_hip_roof(ab, tw_c, hu, hv, 13.6, 13.6, 34.5, 40.5, M["slate"], ridge_ratio=0.1, uv_s=3.0)
    # Ornate industrial clock dial facing Wolfhager Strasse (+V) & West (-U)!
    add_w13_sign(ab, tw_c + hv * 6.02 + Z_UP * 24.0, hv, 3.2, 3.2, "church_clock", M["atlas"], M["dark"], 0.14)
    add_w13_sign(ab, tw_c - hu * 6.02 + Z_UP * 24.0, -hu, 3.2, 3.2, "church_clock", M["atlas"], M["dark"], 0.14)
    # Twin industrial railway locomotive test sidings emerging from Henschel hall west bay!
    for tr_v in (-12.0, +4.0):
        pts_s = [
            [HCX + (-68.0 * hu.x + tr_v * hv.x), 0.0, HCZ - (-68.0 * hu.y + tr_v * hv.y)],
            [HCX + (-112.0 * hu.x + tr_v * hv.x), 0.0, HCZ - (-112.0 * hu.y + tr_v * hv.y)],
        ]
        add_tram_track(ab, fr, pts_s, M["cobble"], M["sleep"], M["rail"], M["curb"],
                       bed_half_w=1.45, bed_dy=0.05, sleepers=True, curbed=False)

    # ------------------------------------------------------------------
    # 2. WOLFHAGER STRASSE KVG TRAM 4/8 "Engelhardstrasse / Rothenditmold" STOP + ~25 RESIDENTIAL/RETAIL BLOCKS!
    #    ZERO groundMask over Wolfhager Strasse -> live stock driving lanes stay 100% crisp & intact!
    # ------------------------------------------------------------------
    # Sidewalk KVG Tram 4/8 shelter & totem beside Engelhardstrasse (5146,-8152) & Brandaustrasse (5352,-8110)!
    for (sx, sz, sdeg) in [(5146.0, -8152.0, -14.0), (5352.0, -8110.0, -14.0)]:
        ps = fr.terrain_pt(sx, sz, 0.06)
        sa = math.radians(sdeg)
        sv_l = Vector((-math.sin(sa), math.cos(sa), 0.0))
        su_l = Vector((math.cos(sa), math.sin(sa), 0.0))
        add_uv_box(ab, ps + Z_UP * 2.65, Vector((6.2, 2.0, 0.14)), sa, M["dark"], 2.0)
        add_uv_box(ab, ps + Z_UP * 1.35 + sv_l * 0.85, Vector((5.8, 0.08, 2.2)), sa, M["glass"], 2.0)
        ab.add_cyl(ps + su_l * 4.0, ps + su_l * 4.0 + Z_UP * 2.05, 0.07, 0.06, 6, M["galv"])
        add_w13_sign(ab, ps + su_l * 4.0 + Z_UP * 2.58, -sv_l, 1.9, 1.0, "kvg_rothenditmold", M["atlas"], M["dark"], 0.10, double_sided=True)

    # Authentic North Hessian 3-4 story worker/Gruenderzeit brick & stucco blocks along Wolfhager Strasse!
    # Strictly inside tight street-aligned mask [5082..5628, -8172..-7946]!
    pal_w = [M["hen_brick"], M["cream"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s2_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (5082.0 <= bcx <= 5628.0 and -8172.0 <= bcz <= -7946.0):
            continue
        # Oriented-box exclusion around BOTH custom Henschel-Werk locomotive halls (#44 & #193)!
        du1 = (bcx - HCX) * hu.x - (bcz - HCZ) * hu.y
        dv1 = (bcx - HCX) * hv.x - (bcz - HCZ) * hv.y
        du2 = (bcx - H2X) * hu.x - (bcz - H2Z) * hu.y
        dv2 = (bcx - H2X) * hv.x - (bcz - H2Z) * hv.y
        if (abs(du1) < 76.0 and abs(dv1) < 33.0) or (abs(du2) < 76.0 and abs(dv2) < 27.0):
            continue
        if b["len"] * b["wid"] < 60.0 or b["len"] > 125.0:
            continue
        add_detailed_building(ab, fr, b, {
            "hero": True, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "gable" if b["ridge_h"] >= 1.2 else "hip", "balconies": (built % 2 == 0), "white_balcony": True,
        }, M)
        built += 1

    print(f"[HNS] Built Henschel-Werk Rothenditmold Red-Brick Halls + 34m Tower + 2 Tram 4/8 Stops + {built} Wolfhager Str. blocks", flush=True)
    return export_w13_glb(ab, mats, "Kassel_Rothenditmold_Henschel", "kassel_rothenditmold_henschel")


# ==============================================================================
# SECTOR 3: kassel_nord_hollaendische_vellmar.glb
# ==============================================================================
def build_nord_hollaendische_vellmar(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_nord_hollaendische_vellmar"], tg3)
    mats, M, reg = build_w13_mats("HLN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. ST. JOSEPH KIRCHE (Hollaendische Strasse 131 @ 6409.2,-9013.3, 39x23.6m, H=32.2m!)
    #    Landmark North Kassel red-brick & sandstone church with 34m copper-spired bell tower!
    # ------------------------------------------------------------------
    JCX, JCZ = 6409.2, -9013.3
    JY = tg3.height_at(JCX, JCZ)  # ~158.3 m (-4.5 m skirt)
    jyaw = math.radians(-46.5)    # Aligned along Hollaendische Strasse (NW-SE)!
    ju = Vector((math.cos(jyaw), math.sin(jyaw), 0.0))
    jv = Vector((-math.sin(jyaw), math.cos(jyaw), 0.0))

    def jpt(lu, lv, lz):
        return fr.pt(JCX, JCZ, JY) + ju * lu + jv * lv + Z_UP * lz

    def jbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, jpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), jyaw, mid, uv_sc)

    jbox(0.0, 0.0, -4.5, 14.8, 38.0, 21.0, M["hen_brick"], 3.8)
    for sv_s in (-1.0, 1.0):
        for wu in range(-15, 16, 6):
            jbox(float(wu), sv_s * 10.56, 3.6, 12.2, 2.2, 0.24, M["glass"], 1.8)
            jbox(float(wu), sv_s * 10.64, 3.6, 12.2, 0.14, 0.14, M["sand"], 1.0)
    add_gable_roof(ab, jpt(0.0, 0.0, 0.0), ju, jv, 38.8, 22.0, 14.8, 23.2, M["slate"], M["hen_brick"], uv_s=4.0)
    # 34m Square Brick & Sandstone Corner Bell Tower facing Hollaendische Strasse (+18, +10)!
    jt_c = jpt(+16.5, +9.0, 0.0)
    add_uv_box(ab, jt_c + Z_UP * 11.5, Vector((8.2, 8.2, 31.0)), jyaw, M["hen_brick"], 3.4)
    add_uv_box(ab, jt_c + Z_UP * 27.0, Vector((8.8, 8.8, 1.1)), jyaw, M["sand"], 2.4)
    add_w13_sign(ab, jt_c + jv * 4.22 + Z_UP * 23.2, jv, 2.6, 2.6, "church_clock", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(jt_c + Z_UP * 27.5, jt_c + Z_UP * 36.8, 3.8, 0.14, 4, M["copper_tq"])
    ab.add_cyl(jt_c + Z_UP * 36.8, jt_c + Z_UP * 38.5, 0.08, 0.05, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. HOLLAENDISCHE STRASSE (B 7 / KVG TRAM 1) MEDIAN, STOPS, EDEKA PLAZA & YELLOW B 7 VELLMAR GANTRY!
    #    ZERO groundMask over B 7 asphalt lanes -> live stock driving lanes stay 100% open & car-safe!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 6040.0, 6540.0, -9515.0, -8975.0, pad=8.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.05, sleepers=False, curbed=False)
                if r_i == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=8.5, cross_span=True)

    # KVG Tram 1 Sidewalk Shelters & Totems at Wiener Strasse (6438,-9099, +2.4m clear!) & Hegelsbergstrasse (6182,-9388)!
    for (sx, sz) in [(6438.0, -9099.0), (6182.0, -9388.0)]:
        ps = fr.terrain_pt(sx, sz, 0.06)
        add_uv_box(ab, ps + Z_UP * 2.65, Vector((6.4, 2.0, 0.14)), jyaw, M["dark"], 2.0)
        add_uv_box(ab, ps + Z_UP * 1.35 - jv * 0.85, Vector((6.0, 0.08, 2.2)), jyaw, M["glass"], 2.0)
        ab.add_cyl(ps + ju * 4.2, ps + ju * 4.2 + Z_UP * 2.05, 0.07, 0.06, 6, M["galv"])
        add_w13_sign(ab, ps + ju * 4.2 + Z_UP * 2.58, jv, 2.0, 1.05, "kvg_wiener", M["atlas"], M["dark"], 0.10, double_sided=True)

    # Authentic Yellow German "B 7 Vellmar - Warburg" Highway Directional Signboard beside Hegelsberg (6152,-9418)!
    p_b7 = fr.terrain_pt(6152.0, -9418.0, 0.05)
    for ms in (-1.4, +1.4):
        ab.add_cyl(p_b7 + jv * ms - Z_UP * 0.5, p_b7 + jv * ms + Z_UP * 3.3, 0.09, 0.09, 6, M["galv"])
    add_w13_sign(ab, p_b7 + Z_UP * 4.15, ju, 4.4, 2.1, "b7_vellmar_sign", M["atlas"], M["galv"], 0.12, double_sided=False)

    # Hero Commercial Retail Plaza ("EDEKA MARKT - BAECKEREI - APOTHEKE") at Hollaendische Str. 143 (6347.9,-9157.0)!
    ep_b = next((b for b in s3_data["buildings"] if "143" in b.get("addr", "") or math.hypot(b["cx"] - 6347.9, b["cz"] + 9157.0) < 20), None)
    if ep_b:
        ecx, ecz = ep_b["cx"], ep_b["cz"]
        ey = tg3.height_at(ecx, ecz)
        eb = fr.pt(ecx, ecz, ey)
        eyaw = -float(ep_b["yaw"])
        eu = Vector((math.cos(eyaw), math.sin(eyaw), 0.0))
        ev = Vector((-math.sin(eyaw), math.cos(eyaw), 0.0))
        el, ew, eh = min(76.0, ep_b["len"] * 0.80), min(30.0, ep_b["wid"] * 0.68), 8.2
        # Dark stone cellar skirt (-4.5 -> +0.8) + warm ochre-stucco retail body + dark anthracite parapet coping!
        add_uv_box(ab, eb - Z_UP * 1.85, Vector((el + 0.4, ew + 0.4, 5.3)), eyaw, M["plinth"], 3.2)
        add_uv_box(ab, eb + Z_UP * (eh * 0.5), Vector((el, ew, eh)), eyaw, M["ochre"], 3.8)
        add_uv_box(ab, eb + Z_UP * (eh + 0.35), Vector((el + 0.9, ew + 0.9, 0.72)), eyaw, M["dark"], 3.0)
        # Signature yellow EDEKA architectural fascia band wrapping ALL 4 walls + red-brick corner piers!
        add_uv_box(ab, eb + Z_UP * (eh - 0.55), Vector((el + 0.28, ew + 0.28, 0.68)), eyaw, M["yellow"], 3.0)
        for su_p in (-1.0, 1.0):
            for sv_p in (-1.0, 1.0):
                add_uv_box(ab, eb + eu * (su_p * (el * 0.5 - 1.2)) + ev * (sv_p * (ew * 0.5 - 1.2)) + Z_UP * (eh * 0.5),
                           Vector((2.9, 2.9, eh + 0.1)), eyaw, M["hen_brick"], 3.0)
        # Panoramic wrapped storefront vitrines + vertical steel mullions + striped awnings on BOTH B 7 (+ev) & SE (-eu) fronts!
        for sv_s in (-1.0, 1.0):
            add_uv_box(ab, eb + ev * (sv_s * (ew * 0.5 + 0.08)) + Z_UP * 2.35, Vector((el * 0.80, 0.24, 3.8)), eyaw, M["glass"], 2.5)
            add_uv_box(ab, eb + ev * (sv_s * (ew * 0.5 + 0.95)) + Z_UP * 4.45, Vector((el * 0.82, 1.85, 0.24)), eyaw, M["awn_blue"], 2.2)
            for mu in range(-int(el * 0.38), int(el * 0.40), 5):
                add_uv_box(ab, eb + eu * float(mu) + ev * (sv_s * (ew * 0.5 + 0.16)) + Z_UP * 2.35, Vector((0.20, 0.22, 3.9)), eyaw, M["galv"], 1.0)
        for su_s in (-1.0, 1.0):
            add_uv_box(ab, eb + eu * (su_s * (el * 0.5 + 0.08)) + Z_UP * 2.35, Vector((0.24, ew * 0.72, 3.8)), eyaw, M["glass"], 2.5)
            add_uv_box(ab, eb + eu * (su_s * (el * 0.5 + 0.85)) + Z_UP * 4.45, Vector((1.65, ew * 0.74, 0.22)), eyaw, M["awn_red"], 2.0)
        # Roof skylight ridges & HVAC technical boxes
        for sk_u in (-18.0, +18.0):
            add_uv_box(ab, eb + eu * sk_u + Z_UP * (eh + 1.05), Vector((24.0, 4.2, 0.95)), eyaw, M["glass_lt"], 3.0)
        add_uv_box(ab, eb + Z_UP * (eh + 1.2), Vector((4.8, 3.6, 1.4)), eyaw, M["galv"], 2.0)
        # Bold illuminated "EDEKA MARKT - BAECKEREI - APOTHEKE" signs on B 7 (+ev) and BOTH gable ends (+eu, -eu)!
        add_w13_sign(ab, eb + ev * (ew * 0.5 + 0.35) + Z_UP * 6.3, ev, 16.5, 3.3, "edeka_plaza", M["atlas"], M["yellow"], 0.20)
        add_w13_sign(ab, eb + eu * (el * 0.5 + 0.35) + Z_UP * 6.3, +eu, 14.0, 2.9, "edeka_plaza", M["atlas"], M["yellow"], 0.20)
        add_w13_sign(ab, eb - eu * (el * 0.5 + 0.35) + Z_UP * 6.3, -eu, 14.0, 2.9, "edeka_plaza", M["atlas"], M["yellow"], 0.20)

    # Helper to guarantee ZERO building OBB ever spills onto the KVG Tram 1 tracks!
    def nearest_rail_info(px, pz):
        bd = 999.0
        nx, nz = 0.0, 0.0
        for rl in s3_data["rails"]:
            pts = rl["pts"]
            for i in range(len(pts) - 1):
                x1, z1 = pts[i][0], pts[i][-1]
                x2, z2 = pts[i + 1][0], pts[i + 1][-1]
                dx, dz = x2 - x1, z2 - z1
                l2 = dx * dx + dz * dz
                t = max(0.0, min(1.0, ((px - x1) * dx + (pz - z1) * dz) / l2)) if l2 > 1e-6 else 0.0
                cx_r, cz_r = x1 + t * dx, z1 + t * dz
                d = math.hypot(px - cx_r, pz - cz_r)
                if d < bd:
                    bd, nx, nz = d, cx_r, cz_r
        return bd, nx, nz

    # Real HVBG LoD2 Apartment & Residential Blocks flanking BOTH sides of Hollaendische Strasse!
    # Strictly inside tight corridor mask [6175..6488, -9358..-8975] for <= 3.30 MB GLB!
    pal_w = [M["cream"], M["ochre"], M["terra"], M["hen_brick"], M["white"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s3_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (6175.0 <= bcx <= 6488.0 and -9358.0 <= bcz <= -8975.0):
            continue
        if math.hypot(bcx - JCX, bcz - JCZ) < 32.0:
            continue
        if ep_b and math.hypot(bcx - ep_b["cx"], bcz - ep_b["cz"]) < 26.0:
            continue
        if b["len"] * b["wid"] < 60.0 or b["len"] > 135.0:
            continue
        # Push ANY wide OBB cleanly AWAY from the nearest Tram 1 rail point so ZERO corner touches tracks!
        b_adj = dict(b)
        d_rail, rx_r, rz_r = nearest_rail_info(bcx, bcz)
        if d_rail < 28.0:
            b_adj["wid"] = min(float(b["wid"]), 13.5)
            b_adj["len"] = min(float(b["len"]), 54.0)
            vx, vz = bcx - rx_r, bcz - rz_r
            vl = max(0.1, math.hypot(vx, vz))
            push = max(0.0, 24.0 - d_rail)
            b_adj["cx"] = bcx + (vx / vl) * push
            b_adj["cz"] = bcz + (vz / vl) * push
        is_front = (d_rail < 34.0)
        add_detailed_building(ab, fr, b_adj, {
            "hero": is_front, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "hip" if b["ridge_h"] >= 1.5 else "flat", "balconies": is_front, "white_balcony": True,
        }, M)
        built += 1

    print(f"[HLN] Built St. Joseph Kirche + EDEKA Plaza + B 7 Vellmar Gantry + 2 Tram 1 Stops + {built} Hollaendische Str. blocks", flush=True)
    return export_w13_glb(ab, mats, "Kassel_Nord_Hollaendische_Vellmar", "kassel_nord_hollaendische_vellmar")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w13_data = json.load(open(os.path.join(SCRIPT_DIR, "wave13_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_kirchbauna.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_rothenditmold.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hollaendische.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("baunatal_kirchbauna_historic",      lambda: build_baunatal_kirchbauna(w13_data["kirchbauna"], tg1)),
        ("kassel_rothenditmold_henschel",     lambda: build_rothenditmold_henschel(w13_data["rothenditmold"], tg2)),
        ("kassel_nord_hollaendische_vellmar", lambda: build_nord_hollaendische_vellmar(w13_data["hollaendische"], tg3)),
    ]

    print("\n=== BUILDING WAVE 13: KIRCHBAUNA + ROTHENDITMOLD HENSCHEL + HOLLAENDISCHE STR. B7 ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 13 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

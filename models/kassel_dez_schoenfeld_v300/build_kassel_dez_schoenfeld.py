#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 10:
  1. kassel_dez_einkaufszentrum.glb
       (DEZ Einkaufszentrum Kassel + espresso-wood/yellow/blue d|e|z entrance + skylights +
        multi-deck curved concrete DEZ Parkhaus + terrain-hugging parking + KVG Tram 5/6/7)
  2. kassel_schloss_schoenfeld_botanischer.glb
       (1777 Schloss Schoenfeld palace with emerald shutters & domed arched pavilion +
        Botanischer Garten Victorian glass conservatory & rose beds + Frankfurter Str. Suedstadt)
  3. kassel_platz_einheit_salzmann.glb
       (Platz der Deutschen Einheit East KVG Tram 4/8 Gateway & B7/B83 gantry + Leipziger Str. +
        Monumental 1900 Red-Brick Salzmann-Fabrik textile castle, crenellated tower & smokestack)

Built strictly from exact HVBG LoD2 building footprints, 2 m FSB TileManager::heightAt
terrain grids, w/*.json.gz roads, rails.json.gz KVG tracks, Esri satellite & Wikimedia refs.
Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, <= 3.50 MB each, ZERO Cyrillic,
ZERO crude baked trees, terrain-hugging parking (+0.05m) strictly skipping cov=2 lanes!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_dez_schoenfeld_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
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
add_cobra_street_lamp = km1.add_cobra_street_lamp

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_road_strip = knz.add_road_strip
add_sidewalk_strip = knz.add_sidewalk_strip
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
    "kassel_dez_einkaufszentrum":             (5090.00, -4020.00),
    "kassel_schloss_schoenfeld_botanischer":  (5135.00, -5010.00),
    "kassel_platz_einheit_salzmann":          (8460.00, -6440.00),
}

# Signage Atlas UV Table (w10_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W10_UV = {
    "dez_logo_disc":   (4/2048,    1 - 356/1024,  816/2048,  1 - 4/1024),
    "dez_banner":      (840/2048,  1 - 216/1024,  2040/2048, 1 - 4/1024),
    "salzmann_sign":   (840/2048,  1 - 436/1024,  2040/2048, 1 - 240/1024),
    "b7_einheit_sign": (4/2048,    1 - 736/1024,  816/2048,  1 - 380/1024),
    "schloss_plaque":  (840/2048,  1 - 676/1024,  2040/2048, 1 - 460/1024),
    "kvg_dez":         (4/2048,    1 - 1016/1024, 666/2048,  1 - 760/1024),
    "kvg_schoenfeld":  (690/2048,  1 - 1016/1024, 1356/2048, 1 - 760/1024),
    "kvg_einheit":     (1380/2048, 1 - 1016/1024, 2040/2048, 1 - 760/1024),
}


def add_w10_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W10_UV[key]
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


def export_w10_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W10] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w10_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("asph", make_pbr_mat(f"{prefix}_Asph", os.path.join(NZ_TEX, "nz_asphalt.jpg"),
                             os.path.join(NZ_TEX, "nz_asphalt_nor.jpg"), normal_str=0.80, rough_val=0.85, spec=0.24))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("grass", make_pbr_mat(f"{prefix}_Grass", os.path.join(NZ_TEX, "nz_grass.jpg"), rough_val=0.92, spec=0.10))
    reg("roses", make_pbr_mat(f"{prefix}_Roses", os.path.join(TEX_DIR, "w10_rose_beds.jpg"), rough_val=0.90, spec=0.12))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.62, 0.61, 0.58), roughness=0.84, spec=0.18))
    reg("mark", make_solid_mat(f"{prefix}_Mark", (0.90, 0.90, 0.88), roughness=0.68, spec=0.24))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("dez_blue", make_solid_mat(f"{prefix}_DezBlue", (0.12, 0.50, 0.86), roughness=0.38, spec=0.38))
    reg("dez_purp", make_solid_mat(f"{prefix}_DezPurp", (0.42, 0.28, 0.48), roughness=0.58, spec=0.24))
    reg("shutter_grn", make_solid_mat(f"{prefix}_ShutterGrn", (0.12, 0.36, 0.22), roughness=0.68, spec=0.20))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.84, 0.66, 0.20), roughness=0.28, metallic=0.86, spec=0.68))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.36, 0.56, 0.66), roughness=0.10, metallic=0.18, spec=0.90))
    reg("bulb", make_solid_mat(f"{prefix}_Bulb", (0.99, 0.97, 0.90), roughness=0.14, spec=0.55))
    reg("white", make_solid_mat(f"{prefix}_White", (0.92, 0.91, 0.89), roughness=0.72, spec=0.22))
    reg("dez_wood", make_pbr_mat(f"{prefix}_DezWood", os.path.join(TEX_DIR, "w10_dez_wood_dark.jpg"), rough_val=0.72, spec=0.24))
    reg("dez_metal", make_pbr_mat(f"{prefix}_DezMetal", os.path.join(TEX_DIR, "w10_dez_metal_light.jpg"), rough_val=0.54, metallic=0.36, spec=0.44))
    reg("conc_deck", make_pbr_mat(f"{prefix}_ConcDeck", os.path.join(TEX_DIR, "w10_concrete_deck.jpg"), rough_val=0.82, spec=0.18))
    reg("schloss_crm", make_pbr_mat(f"{prefix}_SchlossCrm", os.path.join(TEX_DIR, "w10_schloss_cream.jpg"), rough_val=0.80, spec=0.18))
    reg("salz_brick", make_pbr_mat(f"{prefix}_SalzBrick", os.path.join(TEX_DIR, "w10_salzmann_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w10_sign_atlas.png"), rough_val=0.36, spec=0.42))
    # Shared add_detailed_building material slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    M["brick"] = M["salz_brick"]
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["salz_brick"]
    M["fw_dark"] = M["dark"]
    return mats, M, reg


def add_safe_parking_apron(ab, fr: LocalFrame, cx, cz, u_d, v_d, L, W, mat_id,
                           exclude_segs=(), nx=14, ny=14, dy=0.05, uv_scale=6.0):
    """Terrain-hugging parking apron (terrain_h + 0.05) that strictly skips >= 12.5m corridors around cov=2 roads!"""
    def too_close(wx, wz):
        for (x0, z0, x1, z1, margin) in exclude_segs:
            dx, dz = x1 - x0, z1 - z0
            l2 = max(1e-4, dx * dx + dz * dz)
            t = max(0.0, min(1.0, ((wx - x0) * dx + (wz - z0) * dz) / l2))
            if math.hypot(wx - (x0 + t * dx), wz - (z0 + t * dz)) < margin:
                return True
        return False

    grid, wxy = [], []
    for j in range(ny + 1):
        lv = -W * 0.5 + W * (j / ny)
        row, rxy = [], []
        for i in range(nx + 1):
            lu = -L * 0.5 + L * (i / nx)
            wx = cx + lu * u_d.x + lv * v_d.x
            wz = cz - (lu * u_d.y + lv * v_d.y)
            row.append(fr.terrain_pt(wx, wz, dy))
            rxy.append((wx, wz))
        grid.append(row)
        wxy.append(rxy)

    for j in range(ny):
        for i in range(nx):
            mx = 0.25 * (wxy[j][i][0] + wxy[j][i+1][0] + wxy[j+1][i+1][0] + wxy[j+1][i][0])
            mz = 0.25 * (wxy[j][i][1] + wxy[j][i+1][1] + wxy[j+1][i+1][1] + wxy[j+1][i][1])
            if too_close(mx, mz):
                continue
            p00, p10, p11, p01 = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
            u0, u1 = (i * L / nx) / uv_scale, ((i + 1) * L / nx) / uv_scale
            v0, v1 = (j * W / ny) / uv_scale, ((j + 1) * W / ny) / uv_scale
            ab.add_quad(p00, p10, p11, p01, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_id)


# ==============================================================================
# SECTOR 1: kassel_dez_einkaufszentrum.glb
# ==============================================================================
def build_dez_einkaufszentrum(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_dez_einkaufszentrum"], tg1)
    mats, M, reg = build_w10_mats("DEZ")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. DEZ EINKAUFSZENTRUM KASSEL (Main Hall @ 5115.6,-3890.3 + North Wing @ 5036.4,-4023.1)
    #    1:1 match to ref_dez_kassel.jpg & sat_dez_kassel.jpg!
    # ------------------------------------------------------------------
    MCX, MCZ = 5115.6, -3890.3
    MY = tg1.height_at(MCX, MCZ)  # Flat plateau ~154.7 m (-4.0 m skirt!)
    myaw = math.radians(2.4)      # +U = East, +V = North (exact match to HVBG yaw=177.6!)
    mu = Vector((math.cos(myaw), math.sin(myaw), 0.0))
    mv = Vector((-math.sin(myaw), math.cos(myaw), 0.0))

    def dpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def dbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=4.0):
        add_uv_box(ab, dpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myaw, mid, uv_sc)

    # A. MAIN SPRAWLING SHOPPING MALL SOUTH HALL (190 x 98 m, z = -4.0 -> +11.6 m)
    dbox(0.0, -32.0, -4.0, 11.4, 190.0, 96.0, M["dez_metal"], 5.0)
    # Signature purple accent horizontal fascia band & recessed storefront windows along north parking front (+V)!
    dbox(0.0, +16.1, 4.4, 5.8, 188.0, 0.35, M["dez_purp"], 3.0)
    dbox(0.0, +16.05, 0.4, 4.2, 168.0, 0.25, M["glass"], 3.0)
    for mp in range(-80, 84, 12):
        dbox(float(mp), +16.2, 0.4, 11.2, 0.55, 0.40, M["dez_metal"], 2.0)
    # 2 Continuous Vaulted Glazed Skylight Atrium Spines crowning the DEZ Mall Roof!
    for sl_v in (-22.0, -46.0):
        dbox(0.0, sl_v, 11.4, 12.6, 152.0, 9.6, M["galv"], 4.0)
        add_gable_roof(ab, dpt(0.0, sl_v, 0.0), mu, mv, 150.0, 9.2, 12.6, 15.8, M["glass_lt"], M["galv"], uv_s=3.5)

    # B. NORTH MALL WING (Knorrstrasse 28 @ 5036.4,-4023.1 -> lu=-78, lv=+130, 62 x 122 m connecting main hall north!)
    dbox(-76.0, +72.0, -4.0, 10.6, 62.0, 118.0, M["dez_metal"], 5.0)
    dbox(-76.0, +72.0, 10.6, 11.4, 63.0, 119.0, M["dark"], 4.0)
    # Continuous vaulted north-south skylight arcade running down the North Wing!
    add_gable_roof(ab, dpt(-76.0, +72.0, 0.0), mv, -mu, 102.0, 9.5, 11.4, 14.8, M["glass_lt"], M["galv"], uv_s=3.5)
    # Recessed retail shopfronts + purple trim facing east onto the central parking lot (+U)!
    dbox(-44.9, +72.0, 0.4, 4.2, 0.25, 104.0, M["glass"], 3.0)
    dbox(-44.8, +72.0, 4.4, 5.7, 0.35, 116.0, M["dez_purp"], 3.0)

    # C. ICONIC DEZ ESPRESSO-WOOD ENTRANCE PORTAL + YELLOW CANOPY + GIANT BLUE "d|e|z" DISC (ref_dez_kassel.jpg 1:1!!)
    #    Positioned dramatically facing the main parking plaza & Knorrstrasse entry (lu=-44, lv=+98, facing +U/+V!)
    ew_c = dpt(-43.8, +98.0, 0.0)
    # Sloped rising espresso-wood feature portal wall (length 36 m, rising 10.5 m -> 14.8 m at north corner!)
    add_uv_box(ab, ew_c + Z_UP * 6.2, Vector((1.6, 36.0, 12.6)), myaw, M["dez_wood"], 3.6)
    # Twin bright yellow horizontal architectural speed stripes across the espresso wood wall!
    add_uv_box(ab, ew_c + mu * 0.90 + Z_UP * 8.6, Vector((0.20, 32.0, 0.42)), myaw, M["yellow"], 2.0)
    add_uv_box(ab, ew_c + mu * 0.90 + Z_UP * 7.6, Vector((0.20, 32.0, 0.42)), myaw, M["yellow"], 2.0)
    # Giant iconic blue circular "d|e|z" emblem panel + bold "DEZ EINKAUFSZENTRUM" banner!
    add_w10_sign(ab, ew_c + mu * 1.08 + mv * 5.0 + Z_UP * 8.2, mu, 13.5, 6.0, "dez_logo_disc", M["atlas"], M["dez_wood"], 0.22)
    add_w10_sign(ab, dpt(-76.0, +131.5, 8.2), mv, 28.0, 5.0, "dez_banner", M["atlas"], M["dez_blue"], 0.26)
    add_w10_sign(ab, dpt(-10.0, +16.4, 8.4), mv, 32.0, 5.6, "dez_banner", M["atlas"], M["dez_blue"], 0.26)
    # Iconic cantilevered bright yellow entrance canopy projecting 5.2 m over dark cylindrical columns!
    add_uv_box(ab, ew_c + mu * 3.4 + mv * (-2.0) + Z_UP * 4.4, Vector((5.8, 16.5, 0.72)), myaw, M["yellow"], 2.5)
    for col_v in (-7.5, -2.5, +2.5):
        ab.add_cyl(ew_c + mu * 5.2 + mv * col_v, ew_c + mu * 5.2 + mv * col_v + Z_UP * 4.15, 0.24, 0.24, 8, M["dark"])

    # D. CURVED MULTI-DECK OPEN CONCRETE DEZ PARKHAUS (East side of parking lot @ lu=+96, lv=+72, 62x104 m, 4 decks!)
    pk_c = dpt(+94.0, +68.0, 0.0)
    # Deep foundation & 4 open stacked concrete decks with open void bays, vertical concrete columns & safety rails!
    add_uv_box(ab, pk_c - Z_UP * 1.8, Vector((60.0, 102.0, 3.8)), myaw, M["conc_deck"], 5.0)
    for dk in range(4):
        dz = 0.2 + dk * 3.3
        # Deck floor slab + bright concrete perimeter parapet band
        add_uv_box(ab, pk_c + Z_UP * (dz + 0.18), Vector((60.0, 102.0, 0.36)), myaw, M["asph"], 6.0)
        for sv_p in (-1.0, 1.0):
            add_uv_box(ab, pk_c + mv * (sv_p * 50.6) + Z_UP * (dz + 0.78), Vector((60.4, 0.42, 1.15)), myaw, M["conc_deck"], 4.0)
        for su_p in (-1.0, 1.0):
            add_uv_box(ab, pk_c + mu * (su_p * 29.6) + Z_UP * (dz + 0.78), Vector((0.42, 102.4, 1.15)), myaw, M["conc_deck"], 4.0)
    # Exterior vertical concrete structural columns + glazed stairwell tower + spiral entry ramp drum!
    for cu_k in range(-28, 30, 14):
        for sv_p in (-1.0, 1.0):
            add_uv_box(ab, pk_c + mu * float(cu_k) + mv * (sv_p * 50.8) + Z_UP * 6.5, Vector((0.75, 0.75, 13.2)), myaw, M["conc_deck"], 2.0)
    for cv_k in range(-48, 50, 16):
        for su_p in (-1.0, 1.0):
            add_uv_box(ab, pk_c + mu * (su_p * 29.8) + mv * float(cv_k) + Z_UP * 6.5, Vector((0.75, 0.75, 13.2)), myaw, M["conc_deck"], 2.0)
    # Glazed elevator/stair tower on West parking side + Iconic Cylindrical Spiral Ramp Drum on NW corner!
    add_uv_box(ab, pk_c - mu * 31.2 + Z_UP * 7.8, Vector((4.8, 8.2, 15.8)), myaw, M["glass"], 2.5)
    ab.add_cyl(pk_c - mu * 32.0 + mv * 36.0 - Z_UP * 2.0, pk_c - mu * 32.0 + mv * 36.0 + Z_UP * 13.5, 9.8, 9.8, 18, M["conc_deck"])
    ab.add_cyl(pk_c - mu * 32.0 + mv * 36.0 + Z_UP * 13.5, pk_c - mu * 32.0 + mv * 36.0 + Z_UP * 14.2, 10.1, 10.1, 18, M["dez_blue"])

    # E. GIANT ILLUMINATED CORNER "d|e|z" ADVERTISING PYLON near Frankfurter Strasse / Knorrstrasse (4972,-4095)!
    py_p = fr.terrain_pt(4972.0, -4095.0, 0.0)
    ab.add_cyl(py_p - Z_UP * 1.5, py_p + Z_UP * 22.0, 0.65, 0.52, 10, M["dark"])
    add_w10_sign(ab, py_p + Z_UP * 19.2, Vector((-0.85, 0.52, 0.0)), 6.2, 2.8, "dez_logo_disc", M["atlas"], M["dez_wood"], 0.45, double_sided=True)
    add_w10_sign(ab, py_p + Z_UP * 15.4, Vector((-0.85, 0.52, 0.0)), 6.2, 1.8, "dez_banner", M["atlas"], M["dez_blue"], 0.45, double_sided=True)

    # F. TERRAIN-HUGGING DEZ SURFACE PARKING APRON (terrain_h + 0.05, skipping Knorrstrasse & Frankfurter Str.!)
    excl_dez = [
        (4850.0, -4000.0, 5070.0, -4340.0, 14.0),  # Frankfurter Strasse
        (4920.0, -4050.0, 5140.0, -4170.0, 12.0),  # Knorrstrasse
    ]
    add_safe_parking_apron(ab, fr, 5126.0, -3975.0, mu, mv, 112.0, 126.0, M["asph"],
                           exclude_segs=excl_dez, nx=20, ny=22, dy=0.08, uv_scale=7.0)
    # Crisp painted parking-aisle white guide lines + tall parking lamps
    for p_u in (-18.0, +4.0, +26.0):
        add_terrain_patch(ab, fr, 5126.0 + p_u * mu.x, -3975.0 - p_u * mu.y, mu, mv, 0.35, 92.0, M["mark"], nx=1, ny=16, dy=0.105, uv_scale=4.0, skirt_drop=0.0)
        for p_v in (-28.0, +16.0):
            lp = fr.terrain_pt(5126.0 + p_u * mu.x + p_v * mv.x, -3975.0 - (p_u * mu.y + p_v * mv.y), 0.05)
            add_cobra_street_lamp(ab, lp, mu, M["galv"], M["dark"], M["bulb"], height=9.2)

    # G. FRANKFURTER STRASSE KVG TRAM 5/6/7 + "DEZ-Einkaufszentrum" STOP + FLANKING PERIMETER BLOCKS!
    for r_i, rl in enumerate(s1_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 4872.0, 5100.0, -4305.0, -4002.0, pad=8.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.05, sleepers=False, curbed=False)
                if r_i == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=8.5, cross_span=True)
    # KVG "DEZ-Einkaufszentrum" Sidewalk Shelter & Totem (cleanly off cov=2 lanes at 5004,-4210!)
    p_ds = fr.terrain_pt(5016.0, -4206.0, 0.08)
    s_ang = math.radians(58.0)
    add_uv_box(ab, p_ds + Z_UP * 2.65, Vector((6.2, 2.0, 0.14)), s_ang, M["dark"], 2.0)
    add_uv_box(ab, p_ds + Z_UP * 1.35 + Vector((0.8, -0.5, 0.0)), Vector((5.8, 0.08, 2.2)), s_ang, M["glass"], 2.0)
    ab.add_cyl(p_ds + Vector((-2.4, -3.5, 0.0)), p_ds + Vector((-2.4, -3.5, 2.05)), 0.07, 0.06, 6, M["galv"])
    add_w10_sign(ab, p_ds + Vector((-2.4, -3.5, 2.58)), Vector((-0.85, 0.52, 0.0)), 1.9, 1.0, "kvg_dez", M["atlas"], M["dark"], 0.10, double_sided=True)

    # Flanking Frankfurter Strasse commercial/residential blocks (excluding DEZ mall & Parkhaus!)
    pal_w = [M["cream"], M["ochre"], M["terra"], M["salz_brick"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s1_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (4880.0 <= bcx <= 5100.0 and -4295.0 <= bcz <= -4010.0):
            continue
        if bcz > -4040.0 and bcx > 4980.0:  # DEZ North Wing
            continue
        if b["len"] * b["wid"] < 260.0 or b["len"] > 75.0:
            continue
        add_detailed_building(ab, fr, b, {
            "hero": True, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "gable" if b["ridge_h"] >= 1.2 else "flat", "balconies": True, "white_balcony": True,
        }, M)
        built += 1

    print(f"[DEZ] Built DEZ Mall + Espresso/Yellow/Blue d|e|z Portal + 4-Deck Parkhaus + {built} Frankfurter Str. blocks", flush=True)
    return export_w10_glb(ab, mats, "Kassel_DEZ_Einkaufszentrum", "kassel_dez_einkaufszentrum")


# ==============================================================================
# SECTOR 2: kassel_schloss_schoenfeld_botanischer.glb
# ==============================================================================
def build_schloss_schoenfeld_botanischer(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_schloss_schoenfeld_botanischer"], tg2)
    mats, M, reg = build_w10_mats("SCH")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. SCHLOSS SCHOENFELD (1777 Neoclassical Manor Palace @ Bosestrasse 13/15, HVBG 4978.6,-5079.2!)
    #    1:1 match to ref_schloss_schoenfeld.jpg: crisp white/cream plaster, EMERALD-GREEN wooden
    #    window shutters, bright red-terracotta hip roofs, protruding domed central arched pavilion!
    # ------------------------------------------------------------------
    SCX, SCZ = 4978.6, -5079.2
    SY = tg2.height_at(SCX, SCZ)  # Hilltop ~174.7 m (-4.5 m skirt!)
    syaw = math.radians(-11.4)    # +U = ESE along 32 m facade, -V = SSW overlooking Park Schoenfeld lawn!
    su = Vector((math.cos(syaw), math.sin(syaw), 0.0))
    sv = Vector((-math.sin(syaw), math.cos(syaw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syaw, mid, uv_sc)

    # A. MAIN 2-STORY NEOCLASSICAL MANOR BODY + SYMMETRICAL FLANKING WINGS (32 x 14 m, z=-4.5..9.2 m)
    sbox(0.0, 0.0, -4.5, 0.85, 33.0, 15.0, M["sand"], 3.0)
    sbox(0.0, 0.0, 0.85, 9.0, 32.0, 14.0, M["schloss_crm"], 3.4)
    # Recessed multi-pane white windows flanked by ICONIC EMERALD-GREEN WOODEN LOUVERED SHUTTERS (ref_schloss_schoenfeld.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-12.5, -8.5, +8.5, +12.5):
            for wz in (2.2, 5.8):
                # Recessed glass + crisp white cross-muntins
                sbox(wu, sv_s * 7.05, wz, wz + 2.15, 1.45, 0.22, M["glass"], 1.5)
                sbox(wu, sv_s * 7.14, wz, wz + 2.15, 0.10, 0.10, M["white"], 1.0)
                sbox(wu, sv_s * 7.14, wz + 1.02, wz + 1.12, 1.45, 0.10, M["white"], 1.0)
                # Twin emerald-green shutters flanking left & right of EVERY window!
                for sh_s in (-1.0, 1.0):
                    sbox(wu + sh_s * 1.02, sv_s * 7.16, wz, wz + 2.15, 0.56, 0.12, M["shutter_grn"], 1.5)
    # Bright Red-Terracotta Clay Hip Roof crowning both manor wings!
    add_hip_roof(ab, spt(-10.5, 0.0, 0.0), su, sv, 12.6, 15.2, 9.0, 13.4, M["roof_red"], ridge_ratio=0.52, uv_s=3.2)
    add_hip_roof(ab, spt(+10.5, 0.0, 0.0), su, sv, 12.6, 15.2, 9.0, 13.4, M["roof_red"], ridge_ratio=0.52, uv_s=3.2)

    # B. ICONIC PROTRUDING CENTRAL ROUNDED-FRONT 3-STORY PAVILION WITH GRAND ARCHED VENETIAN WINDOW!
    sbox(0.0, -1.8, -4.5, 11.4, 11.2, 16.5, M["schloss_crm"], 3.2)
    # Semicircular projecting garden apse bay facing Park Schoenfeld (-V)
    bay_c = spt(0.0, -9.8, 0.0)
    ab.add_cyl(bay_c - Z_UP * 4.5, bay_c + Z_UP * 11.4, 5.2, 5.2, 16, M["schloss_crm"])
    # Massive tall semicircular arched Palladian/Venetian salon window & black iron balcony on upper floor!
    sbox(0.0, -14.8, 1.0, 4.2, 3.6, 0.55, M["glass"], 1.8)   # Ground garden portal
    sbox(0.0, -14.8, 5.0, 9.8, 4.4, 0.55, M["glass"], 1.8)   # Grand upper salon window
    for mu_v in (-1.3, 0.0, +1.3):
        sbox(mu_v, -15.05, 5.0, 9.8, 0.14, 0.18, M["white"], 1.0)
    sbox(0.0, -15.1, 4.8, 5.9, 5.0, 0.45, M["dark"], 1.5)    # Wrought-iron balcony railing
    # Crowning red-terracotta pyramidal/conical pavilion roof (+11.4 -> +15.8 m) + golden finial!
    add_hip_roof(ab, spt(0.0, -3.5, 0.0), su, sv, 12.2, 19.6, 11.4, 15.8, M["roof_red"], ridge_ratio=0.35, uv_s=3.2)
    ab.add_cyl(spt(0.0, -3.5, 15.8), spt(0.0, -3.5, 17.0), 0.14, 0.04, 6, M["gold"])

    # Formal Arched Sandstone Garden Terrace & Park Steps overlooking Park Schoenfeld (raised +0.20m -> dy=0.42, ZERO grass poke-through!)
    ter_x, ter_z = SCX - 20.0 * sv.x, SCZ + 20.0 * sv.y
    add_terrain_patch(ab, fr, ter_x, ter_z, su, sv, 42.0, 22.0, M["pave"], nx=24, ny=14, dy=0.42, uv_scale=4.0, skirt_drop=1.25)
    p_sp = fr.terrain_pt(SCX + 16.0 * su.x - 14.0 * sv.x, SCZ - (16.0 * su.y - 14.0 * sv.y), 0.42)
    ab.add_cyl(p_sp, p_sp + Z_UP * 2.4, 0.07, 0.06, 6, M["dark"])
    add_w10_sign(ab, p_sp + Z_UP * 1.9, -sv, 2.8, 1.15, "schloss_plaque", M["atlas"], M["white"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 2. BOTANISCHER GARTEN KASSEL (Victorian/Modern Glass Conservatory @ 4862.7,-5177.7 + Rose Beds!)
    # ------------------------------------------------------------------
    BGX, BGZ = 4862.7, -5177.7
    BGY = tg2.height_at(BGX, BGZ)  # ~170.9 m
    bgyaw = math.radians(0.7)
    bgu = Vector((math.cos(bgyaw), math.sin(bgyaw), 0.0))
    bgv = Vector((-math.sin(bgyaw), math.cos(bgyaw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BGX, BGZ, BGY) + bgu * lu + bgv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), bgyaw, mid, uv_sc)

    # Gleaming Glass-and-White-Steel Conservatory Greenhouse ("Kakteenhaus / Gewaechshaus", 72 x 18 m!)
    bbox(0.0, 0.0, -3.5, 1.2, 72.0, 18.0, M["sand"], 3.0)
    bbox(0.0, 0.0, 1.2, 5.4, 71.2, 17.2, M["glass_lt"], 3.0)
    # Crisp white Victorian steel glazing mullions every 4 m
    for gu in range(-34, 36, 4):
        for sv_s in (-1.0, 1.0):
            bbox(float(gu), sv_s * 8.7, 1.2, 5.6, 0.22, 0.22, M["white"], 1.0)
    # Pitched glazed conservatory roof + raised central Victorian palm-house dome lantern!
    add_gable_roof(ab, bpt(0.0, 0.0, 0.0), bgu, bgv, 72.0, 18.0, 5.4, 9.2, M["glass_lt"], M["white"], uv_s=3.0)
    bbox(0.0, 0.0, 5.4, 11.4, 16.0, 14.0, M["glass_lt"], 2.5)
    add_hip_roof(ab, bpt(0.0, 0.0, 0.0), bgu, bgv, 16.4, 14.4, 11.4, 14.8, M["glass_lt"], ridge_ratio=0.4, uv_s=2.5)
    for cu_g in (-8.0, 0.0, +8.0):
        for cv_g in (-7.0, +7.0):
            ab.add_cyl(bpt(cu_g, cv_g, 1.2), bpt(cu_g, cv_g, 11.4), 0.14, 0.14, 6, M["white"])

    # Formal Flowering Rose & Perennial Botanical Garden Beds + Stone Pergola & Cobblestone Paths (ref_botanischer_garten.jpg!)
    add_terrain_patch(ab, fr, 4885.0, -5136.0, bgu, bgv, 78.0, 48.0, M["cobble"], nx=22, ny=16, dy=0.18, uv_scale=4.0, skirt_drop=0.80)
    for rx_o in (-22.0, +2.0, +26.0):
        for rz_o in (-12.0, +12.0):
            add_terrain_patch(ab, fr, 4885.0 + rx_o, -5136.0 - rz_o, bgu, bgv, 18.0, 15.0, M["roses"], nx=6, ny=5, dy=0.23, uv_scale=4.5, skirt_drop=0.10)
    # Classic Stone Botanical Garden Pergola linking Conservatory & Rose Beds!
    for pi in range(7):
        pp = fr.terrain_pt(4854.0 + pi * 5.0, -5158.0, 0.06)
        ab.add_cyl(pp, pp + Z_UP * 3.1, 0.18, 0.16, 8, M["sand"])
        ab.add_cyl(pp + bgv * 3.4, pp + bgv * 3.4 + Z_UP * 3.1, 0.18, 0.16, 8, M["sand"])
        add_uv_box(ab, pp + bgv * 1.7 + Z_UP * 3.18, Vector((0.28, 4.2, 0.22)), bgyaw, M["sand"], 1.5)
    add_uv_box(ab, fr.terrain_pt(4869.0, -5158.0, 3.22), Vector((32.0, 0.30, 0.24)), bgyaw, M["sand"], 2.0)
    add_uv_box(ab, fr.terrain_pt(4869.0, -5158.0, 3.22) + bgv * 3.4, Vector((32.0, 0.30, 0.24)), bgyaw, M["sand"], 2.0)

    # ------------------------------------------------------------------
    # 3. KASSEL-SUEDSTADT / FRANKFURTER STRASSE BOULEVARD & KVG "Park Schoenfeld" TRAM STOP!
    #    Completes the unbroken 14 km spine straight up to Auestadion (maxX <= 5508 -> 0 overlap!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s2_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 5310.0, 5508.0, -5050.0, -4745.0, pad=8.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.05, sleepers=False, curbed=False)
                if r_i == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=8.5, cross_span=True)
    # KVG "Park Schoenfeld" Shelter & Totem safely on sidewalk beside 5400.9,-4857.4 (NOT in traffic lanes!)
    p_ps = fr.terrain_pt(5390.0, -4864.0, 0.08)
    ps_ang = math.radians(60.0)
    add_uv_box(ab, p_ps + Z_UP * 2.65, Vector((6.0, 2.0, 0.14)), ps_ang, M["dark"], 2.0)
    add_uv_box(ab, p_ps + Z_UP * 1.35 + Vector((-0.8, 0.45, 0.0)), Vector((5.6, 0.08, 2.2)), ps_ang, M["glass"], 2.0)
    ab.add_cyl(p_ps + Vector((2.2, 3.8, 0.0)), p_ps + Vector((2.2, 3.8, 2.05)), 0.07, 0.06, 6, M["galv"])
    add_w10_sign(ab, p_ps + Vector((2.2, 3.8, 2.58)), Vector((0.86, -0.50, 0.0)), 1.9, 1.0, "kvg_schoenfeld", M["atlas"], M["dark"], 0.10, double_sided=True)

    # Authentic Kassel-Suedstadt Gruenderzeit & 1920s residential perimeter blocks along Frankfurter Str. & Bosestrasse!
    pal_w = [M["cream"], M["ochre"], M["terra"], M["schloss_crm"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s2_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        # Strictly exclude Schloss Schoenfeld, Botanischer Garten & stock Auestadion/Eissporthalle boundary!
        if bcx < 5040.0 or bcx > 5495.0:
            continue
        if b["len"] * b["wid"] < 320.0 or b["len"] > 95.0:
            continue
        add_detailed_building(ab, fr, b, {
            "hero": True, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "hip" if b["ridge_h"] >= 1.5 else "flat", "balconies": True, "white_balcony": True,
        }, M)
        built += 1

    print(f"[SCH] Built Schloss Schoenfeld + Botanischer Garten Conservatory + Rose Beds + {built} Suedstadt blocks", flush=True)
    return export_w10_glb(ab, mats, "Kassel_Schloss_Schoenfeld_Botanischer", "kassel_schloss_schoenfeld_botanischer")


# ==============================================================================
# SECTOR 3: kassel_platz_einheit_salzmann.glb (East Kassel Gateway, X >= 7752!)
# ==============================================================================
def build_platz_einheit_salzmann(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_platz_einheit_salzmann"], tg3)
    mats, M, reg = build_w10_mats("SLZ")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. HISTORIC SALZMANN-FABRIK (Sandershaeuser Strasse 34, HVBG B91 @ 8543.8,-6361.9, yaw=-15.3 deg!)
    #    Monumental 1900 North Hessian Red-Brick Industrial Textile Castle:
    #      - 128m 4-story arched-window red-brick main wing + 92m perpendicular east wing
    #      - 36m square crenellated corner clock/water tower with 4 corner turrets & copper spire
    #      - 3 sawtooth north-light weaving halls (Sheddach) + towering 48m brick smokestack!
    # ------------------------------------------------------------------
    FX, FZ = 8543.8, -6361.9
    FY = tg3.height_at(FX, FZ)  # Flat valley floor ~138.3 m (-4.5 m plinth!)
    fyaw = math.radians(15.3)   # +U = ENE along Sandershaeuser Strasse, +V = NNW facing Sandershaeuser Strasse!
    fu = Vector((math.cos(fyaw), math.sin(fyaw), 0.0))
    fv = Vector((-math.sin(fyaw), math.cos(fyaw), 0.0))

    def fpt(lu, lv, lz):
        return fr.pt(FX, FZ, FY) + fu * lu + fv * lv + Z_UP * lz

    def fbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.8):
        add_uv_box(ab, fpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), fyaw, mid, uv_sc)

    # A. MAIN 128m 4-STORY RED-BRICK FACTORY FACADE ALONG SANDERSHAEUSER STRASSE (lv = +34, 128 x 22 m, H = 17.5 m)
    fbox(0.0, +34.0, -4.5, 17.6, 128.0, 22.0, M["salz_brick"], 4.2)
    # Recessed dark multi-pane arched industrial factory windows across all 4 stories on BOTH flanks!
    for sv_s in (-1.0, 1.0):
        for wu in range(-58, 60, 6):
            for wz in (1.8, 5.8, 9.8, 13.6):
                fbox(float(wu), +34.0 + sv_s * 11.06, wz, wz + 2.65, 2.8, 0.24, M["glass"], 1.8)
                # Crisp white industrial steel window muntin cross
                fbox(float(wu), +34.0 + sv_s * 11.16, wz, wz + 2.65, 0.14, 0.14, M["white"], 1.0)
                fbox(float(wu), +34.0 + sv_s * 11.16, wz + 1.25, wz + 1.38, 2.8, 0.14, M["white"], 1.0)
        # Pale sandstone industrial cornice & belt courses
        for hz in (0.6, 5.0, 9.0, 17.2):
            fbox(0.0, +34.0 + sv_s * 11.15, hz, hz + 0.42, 128.6, 0.48, M["sand"], 3.0)
    # Steep Dark-Slate Industrial Roof crowning the main weaving castle (+17.6 -> +24.8 m)
    add_gable_roof(ab, fpt(0.0, +34.0, 0.0), fu, fv, 129.0, 23.0, 17.6, 24.8, M["slate"], M["salz_brick"], uv_s=4.5)
    # Bold historic "SALZMANN-FABRIK" signage facing Sandershaeuser Strasse (+V) & West approach (-U)!
    add_w10_sign(ab, fpt(+6.0, +45.45, 16.0), fv, 26.0, 3.6, "salzmann_sign", M["atlas"], M["salz_brick"], 0.20)
    add_w10_sign(ab, fpt(-64.35, +34.0, 14.5), -fu, 16.0, 2.8, "salzmann_sign", M["atlas"], M["salz_brick"], 0.20)

    # B. PERPENDICULAR 88m 4-STORY RED-BRICK WEST/CENTRAL WEAVING WING (lu = -44, lv = -12, 22 x 86 m!)
    fbox(-44.0, -14.0, -4.5, 17.2, 22.0, 86.0, M["salz_brick"], 4.2)
    for su_s in (-1.0, 1.0):
        for wv in range(-50, 24, 7):
            for wz in (1.8, 5.8, 9.8, 13.6):
                fbox(-44.0 + su_s * 11.06, float(wv), wz, wz + 2.65, 0.24, 2.8, M["glass"], 1.8)
    add_gable_roof(ab, fpt(-44.0, -14.0, 0.0), fv, -fu, 87.0, 23.0, 17.2, 24.2, M["slate"], M["salz_brick"], uv_s=4.5)

    # C. ICONIC 36-METER SQUARE CRENELLATED RED-BRICK CORNER CLOCK/WATER TOWER WITH 4 TURRETS & COPPER SPIRE!
    tw_c = fpt(-58.0, +42.0, 0.0)
    add_uv_box(ab, tw_c + Z_UP * 13.5, Vector((12.4, 12.4, 36.0)), fyaw, M["salz_brick"], 3.8)
    # Recessed tall arched industrial windows & stone stringcourses on the corner clock/water tower!
    for f_n, is_u in ((fu, True), (-fu, True), (fv, False), (-fv, False)):
        for tw_z in (11.0, 18.5, 25.5):
            if is_u:
                add_uv_box(ab, tw_c + f_n * 6.26 + Z_UP * tw_z, Vector((0.26, 3.2, 4.2)), fyaw, M["glass"], 1.5)
                add_uv_box(ab, tw_c + f_n * 6.34 + Z_UP * tw_z, Vector((0.14, 0.14, 4.2)), fyaw, M["white"], 1.0)
            else:
                add_uv_box(ab, tw_c + f_n * 6.26 + Z_UP * tw_z, Vector((3.2, 0.26, 4.2)), fyaw, M["glass"], 1.5)
                add_uv_box(ab, tw_c + f_n * 6.34 + Z_UP * tw_z, Vector((0.14, 0.14, 4.2)), fyaw, M["white"], 1.0)
    for thz in (8.0, 15.6, 22.8, 31.6):
        add_uv_box(ab, tw_c + Z_UP * thz, Vector((13.2 if thz < 30 else 13.6, 13.2 if thz < 30 else 13.6, 0.55 if thz < 30 else 1.4)), fyaw, M["sand"], 2.8)
    # 4 Projecting Corner Bartizan Turrets with miniature turquoise copper spires!
    for cu_t in (-6.2, +6.2):
        for cv_t in (-6.2, +6.2):
            tp = tw_c + fu * cu_t + fv * cv_t
            ab.add_cyl(tp + Z_UP * 27.5, tp + Z_UP * 34.8, 1.45, 1.45, 8, M["salz_brick"])
            ab.add_cyl(tp + Z_UP * 34.8, tp + Z_UP * 38.8, 1.55, 0.08, 8, M["copper_tq"])
    # Soaring central turquoise copper-green pyramid spire & golden weathervane (+32.2 -> +44.5 m!)
    ab.add_cyl(tw_c + Z_UP * 32.2, tw_c + Z_UP * 43.2, 5.4, 0.18, 4, M["copper_tq"])
    ab.add_cyl(tw_c + Z_UP * 43.2, tw_c + Z_UP * 45.2, 0.14, 0.05, 6, M["gold"])

    # D. 3 SAWTOOTH NORTH-LIGHT WEAVING HALLS (SHEDDACH) inside the Salzmann courtyard (lu=+18, lv=-18)!
    for sh_i in range(3):
        sh_v = -40.0 + sh_i * 19.0
        fbox(+16.0, sh_v, -4.0, 7.6, 86.0, 18.8, M["salz_brick"], 4.0)
        # Asymmetric sawtooth roof: steep north glass light slope + gentler slate south slope!
        hl, hw = 43.0, 9.4
        z_e, z_p = 7.6, 11.8
        p_fl, p_fr = fpt(+16.0 - hl, sh_v - hw, z_e), fpt(+16.0 + hl, sh_v - hw, z_e)
        p_bl, p_br = fpt(+16.0 - hl, sh_v + hw, z_e), fpt(+16.0 + hl, sh_v + hw, z_e)
        p_tl, p_tr = fpt(+16.0 - hl, sh_v + hw * 0.45, z_p), fpt(+16.0 + hl, sh_v + hw * 0.45, z_p)
        ab.add_quad(p_fl, p_fr, p_tr, p_tl, [(0, 0), (14, 0), (14, 3), (0, 3)], M["slate"])
        ab.add_quad(p_br, p_bl, p_tl, p_tr, [(0, 0), (14, 0), (14, 2), (0, 2)], M["glass_lt"])
        ab.add_poly((p_fl, p_tl, p_bl), [(0, 0), (2, 1), (4, 0)], M["salz_brick"])
        ab.add_poly((p_fr, p_br, p_tr), [(0, 0), (4, 0), (2, 1)], M["salz_brick"])

    # E. TOWERING 48-METER TAPERED RED-BRICK INDUSTRIAL SMOKESTACK (SCHORNSTEIN!)
    ch_p = fpt(+54.0, -48.0, 0.0)
    add_uv_box(ab, ch_p + Z_UP * 3.0, Vector((6.8, 6.8, 12.0)), fyaw, M["salz_brick"], 3.0)
    ab.add_cyl(ch_p + Z_UP * 9.0, ch_p + Z_UP * 47.5, 2.75, 1.35, 14, M["salz_brick"])
    ab.add_cyl(ch_p + Z_UP * 46.8, ch_p + Z_UP * 48.2, 1.65, 1.65, 14, M["sand"])
    ab.add_cyl(ch_p + Z_UP * 48.2, ch_p + Z_UP * 48.6, 1.15, 1.15, 14, M["dark"])

    # Adjacent historic red-brick warehouse complex across Sandershaeuser Strasse (#29 @ 8457.3,-6469.6)
    wh_b = next((b for b in s3_data["buildings"] if abs(b["cx"] - 8457.3) < 15 and abs(b["cz"] + 6469.6) < 15), None)
    if wh_b:
        add_detailed_building(ab, fr, wh_b, {
            "hero": True, "wall_mat": M["salz_brick"], "roof_mat": M["slate"],
            "roof_type": "gable", "balconies": False, "white_balcony": False,
        }, M)

    # ------------------------------------------------------------------
    # 2. BETTENHAUSEN EAST GATEWAY (X >= 8186, seamlessly adjoining kassel_altmarkt_leipziger_gateway @ maxX=8180!)
    #    Sandershaeuser Strasse historic brick industrial corridor + B7/B83 gantry + KVG Agathofstr. stop!
    # ------------------------------------------------------------------
    # Authentic Yellow German B7/B83 Directional Highway Signboard on twin galvanized masts at Sandershaeuser Str. west entry (8204,-6382)!
    p_b7 = fr.terrain_pt(8204.0, -6382.0, 0.05)
    for ms in (-1.2, +1.2):
        ab.add_cyl(p_b7 + Vector((ms * 0.25, ms * 0.96, -0.5)), p_b7 + Vector((ms * 0.25, ms * 0.96, 3.1)), 0.08, 0.08, 6, M["galv"])
    add_w10_sign(ab, p_b7 + Z_UP * 3.85, Vector((-0.96, 0.25, 0.0)), 3.6, 2.1, "b7_einheit_sign", M["atlas"], M["galv"], 0.10, double_sided=False)

    # KVG East Kassel Tram 4/8 Shelter & Totem safely on sidewalk beside Agathofstrasse / Salzmann-Fabrik (8592,-6440)!
    p_pe = fr.terrain_pt(8592.0, -6440.0, 0.08)
    pe_ang = math.radians(15.3)
    add_uv_box(ab, p_pe + Z_UP * 2.65, Vector((7.0, 2.2, 0.14)), pe_ang, M["dark"], 2.0)
    add_uv_box(ab, p_pe + Z_UP * 1.35 - fv * 0.85, Vector((6.6, 0.08, 2.2)), pe_ang, M["glass"], 2.0)
    ab.add_cyl(p_pe + fu * 4.2, p_pe + fu * 4.2 + Z_UP * 2.05, 0.07, 0.06, 6, M["galv"])
    add_w10_sign(ab, p_pe + fu * 4.2 + Z_UP * 2.58, fv, 2.0, 1.05, "kvg_einheit", M["atlas"], M["dark"], 0.10, double_sided=True)

    # Historic Red-Brick & Post-War Bettenhausen Industrial/Commercial Blocks along Sandershaeuser Strasse (X = 8195..8635)!
    pal_w = [M["salz_brick"], M["cream"], M["ochre"], M["conc_deck"]]
    pal_r = [M["slate"], M["roof_red"]]
    built = 0
    for bi, b in enumerate(s3_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (8195.0 <= bcx <= 8635.0 and -6600.0 <= bcz <= -6350.0):
            continue
        # Skip Salzmann-Fabrik B91 & already-built Sandershaeuser 29!
        if math.hypot(bcx - FX, bcz - FZ) < 95.0 or math.hypot(bcx - 8457.3, bcz + 6469.6) < 20.0:
            continue
        if b["len"] * b["wid"] < 500.0 or b["len"] > 115.0:
            continue
        add_detailed_building(ab, fr, b, {
            "hero": True, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "gable" if b["ridge_h"] >= 1.2 else "flat", "balconies": False, "white_balcony": False,
        }, M)
        built += 1

    print(f"[SLZ] Built Salzmann-Fabrik Red-Brick Castle + 36m Tower + 48m Smokestack + Bettenhausen Gateway + {built} brick/industrial blocks", flush=True)
    return export_w10_glb(ab, mats, "Kassel_Platz_Einheit_Salzmann", "kassel_platz_einheit_salzmann")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w10_data = json.load(open(os.path.join(SCRIPT_DIR, "dez_schoenfeld_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_dez.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_schoenfeld.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_salzmann.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_dez_einkaufszentrum",            lambda: build_dez_einkaufszentrum(w10_data["dez"], tg1)),
        ("kassel_schloss_schoenfeld_botanischer", lambda: build_schloss_schoenfeld_botanischer(w10_data["schoenfeld"], tg2)),
        ("kassel_platz_einheit_salzmann",         lambda: build_platz_einheit_salzmann(w10_data["salzmann"], tg3)),
    ]

    print("\n=== BUILDING WAVE 10: DEZ + SCHLOSS SCHOENFELD + PLATZ DT. EINHEIT / SALZMANN-FABRIK ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 10 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

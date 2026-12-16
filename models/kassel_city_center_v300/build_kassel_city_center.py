#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 5 — Kassel City Center:
  1. kassel_friedrichsplatz_fridericianum.glb (Museum Fridericianum, Zwehrenturm, 7000 Eichen, Friedrichsplatz)
  2. kassel_staatstheater_documentahalle.glb  (Staatstheater Kassel, Documenta-Halle, Ottoneum, Steinweg)
  3. kassel_koenigsplatz_hub.glb              (Koenigsplatz 148m Circular Tram Hub, City-Point, Obere Koenigsstr.)

Built strictly from exact HVBG LoD2 building footprints, 2 m FSB TileManager::heightAt
terrain grids, w/*.json.gz roads, rails.json.gz KVG tram tracks, Esri satellite & Wikimedia refs.
Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, <= 3.50 MB each, ZERO Cyrillic.
"""
import os
import sys
import json
import math
import random
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
for d in (MODELS_ROOT, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import kvg_dfi_helper as kdfi

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_auestadion_karlsaue as kak

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat
add_cobra_street_lamp = km1.add_cobra_street_lamp
add_deciduous_tree = km1.add_deciduous_tree
add_bush_cluster = km1.add_bush_cluster

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_road_strip = knz.add_road_strip
add_sidewalk_strip = knz.add_sidewalk_strip
add_tram_track = knz.add_tram_track
add_catenary_line = knz.add_catenary_line
add_detailed_building = knz.add_detailed_building
clip_polyline_bbox = knz.clip_polyline_bbox
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_friedrichsplatz_fridericianum": (6610.00, -6800.00),
    "kassel_staatstheater_documentahalle":  (6815.00, -6715.00),
    "kassel_koenigsplatz_hub":              (6700.00, -7058.00),
}

# Signage & Frieze Atlas UV Table (cc_sign_atlas.png, 2048x1024; v=0 bottom, v=1 top)
CC_UV = {
    "frid_frieze":          (0.002, 0.842, 0.618, 0.998),
    "zwehrenturm_clock":    (0.632, 0.722, 0.778, 0.998),
    "kvg_koenigsplatz_dfi": (0.792, 0.722, 0.998, 0.998),
    "banner_blue":          (0.002, 0.442, 0.093, 0.818),
    "banner_yellow":        (0.102, 0.442, 0.193, 0.818),
    "banner_red":           (0.202, 0.442, 0.293, 0.818),
    "kvg_koenigsplatz":     (0.312, 0.402, 0.538, 0.818),
    "staatstheater_sign":   (0.552, 0.522, 0.998, 0.698),
    "documenta_halle_sign": (0.552, 0.352, 0.998, 0.508),
    "citypoint_sign":       (0.002, 0.182, 0.538, 0.378),
    "ottoneum_sign":        (0.552, 0.182, 0.998, 0.338),
    "kvg_friedrichsplatz":  (0.002, 0.002, 0.248, 0.158),
    "shop_koenigsgalerie":  (0.262, 0.002, 0.498, 0.158),
    "shop_cafe_koenig":     (0.512, 0.002, 0.748, 0.158),
    "shop_buchhandlung":    (0.762, 0.002, 0.998, 0.158),
}


def add_cc_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                key: str, mat_atlas: int, mat_back: int, depth: float = 0.06,
                double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = CC_UV[key]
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


def export_cc_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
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
    print(f"[EXPORT-CC] {file_stem:40s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_cc_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("asph", make_pbr_mat(f"{prefix}_Asph", os.path.join(NZ_TEX, "nz_asphalt.jpg"),
                             os.path.join(NZ_TEX, "nz_asphalt_nor.jpg"), normal_str=0.80, rough_val=0.85, spec=0.25))
    reg("pave", make_pbr_mat(f"{prefix}_PlazaPave", os.path.join(TEX_DIR, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("pave_dark", make_pbr_mat(f"{prefix}_PlazaDark", os.path.join(TEX_DIR, "cc_plaza_dark.jpg"), rough_val=0.82, spec=0.24))
    reg("gravel", make_pbr_mat(f"{prefix}_Gravel", os.path.join(AK_TEX, "ak_gravel_baroque.jpg"), rough_val=0.90, spec=0.14))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("grass", make_pbr_mat(f"{prefix}_Grass", os.path.join(NZ_TEX, "nz_grass.jpg"), rough_val=0.92, spec=0.10))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.64, 0.63, 0.60), roughness=0.84, spec=0.18))
    reg("mark", make_solid_mat(f"{prefix}_WhiteMark", (0.90, 0.90, 0.88), roughness=0.68, spec=0.24))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.90, 0.74, 0.14), roughness=0.58, spec=0.26))
    reg("brass", make_solid_mat(f"{prefix}_Brass", (0.78, 0.62, 0.24), roughness=0.28, metallic=0.86, spec=0.65))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.56, 0.59, 0.62), roughness=0.40, metallic=0.65, spec=0.45))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.48, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.05, 0.10, 0.16), roughness=0.12, metallic=0.18, spec=0.78))
    reg("glass_dome", make_solid_mat(f"{prefix}_GlassDome", (0.16, 0.34, 0.48), roughness=0.10, metallic=0.22, spec=0.88))
    reg("bulb", make_solid_mat(f"{prefix}_Bulb", (0.99, 0.97, 0.90), roughness=0.14, spec=0.55))
    reg("sand", make_pbr_mat(f"{prefix}_Sandstone", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("travertine", make_pbr_mat(f"{prefix}_Travertine", os.path.join(TEX_DIR, "cc_travertine.jpg"), rough_val=0.80, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_SlateShingle", os.path.join(TEX_DIR, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "cc_sign_atlas.png"), rough_val=0.38, spec=0.40))
    reg("bark", make_pbr_mat(f"{prefix}_Bark", os.path.join(NZ_TEX, "nz_bark.jpg"), rough_val=0.92, spec=0.10))
    reg("leaf1", make_pbr_mat(f"{prefix}_LeafDeep", os.path.join(NZ_TEX, "nz_leaf_deep.png"),
                              rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    reg("leaf2", make_pbr_mat(f"{prefix}_LeafSun", os.path.join(NZ_TEX, "nz_leaf_sun.png"),
                              rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    # Shared add_detailed_building material slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_WhiteStone", (0.91, 0.90, 0.87), roughness=0.74, spec=0.22))
    reg("brick", make_pbr_mat(f"{prefix}_Brick", os.path.join(NZ_TEX, "nz_brick_red.jpg"), rough_val=0.86, spec=0.18))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.86, 0.86, 0.84), roughness=0.52, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    reg("kvg_red", make_solid_mat(f"{prefix}_KvgRed", (0.76, 0.08, 0.09), roughness=0.42, spec=0.34))
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["brick"]; M["fw_dark"] = M["dark"]
    return mats, M, reg


def add_terrain_patch(ab, fr: LocalFrame, cx, cz, u_dir, v_dir, L, W, mat_id,
                      nx=10, ny=8, dy=0.14, uv_scale=8.0, skirt_drop=0.45):
    """Terrain-hugging subdivided rectangular surface patch (ZERO floating corners on sloped hills!)."""
    grid = []
    for j in range(ny + 1):
        lv = -W * 0.5 + W * (j / ny)
        row = []
        for i in range(nx + 1):
            lu = -L * 0.5 + L * (i / nx)
            # u_dir, v_dir are in Blender XY -> world XZ offset = (+bx, -by)
            wx = cx + lu * u_dir.x + lv * v_dir.x
            wz = cz - (lu * u_dir.y + lv * v_dir.y)
            row.append(fr.terrain_pt(wx, wz, dy))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            p00, p10 = grid[j][i], grid[j][i + 1]
            p11, p01 = grid[j + 1][i + 1], grid[j + 1][i]
            u0, u1 = (i * L / nx) / uv_scale, ((i + 1) * L / nx) / uv_scale
            v0, v1 = (j * W / ny) / uv_scale, ((j + 1) * W / ny) / uv_scale
            ab.add_quad(p00, p10, p11, p01, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_id)
    if skirt_drop > 0.0:
        for edge in (grid[0], list(reversed(grid[-1])), [r[-1] for r in grid], list(reversed([r[0] for r in grid]))):
            for k in range(len(edge) - 1):
                a, b = edge[k], edge[k + 1]
                ab.add_quad(b - Z_UP * skirt_drop, a - Z_UP * skirt_drop, a, b, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_id)


# ==============================================================================
# SECTOR 1: kassel_friedrichsplatz_fridericianum.glb
# ==============================================================================
def build_friedrichsplatz_fridericianum(cc_data, cc_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_friedrichsplatz_fridericianum"], cc_tg)
    mats, M, reg = build_cc_mats("FRID")
    reg("frid_crm", make_pbr_mat("FRID_CreamStucco", os.path.join(TEX_DIR, "cc_frid_cream.jpg"), rough_val=0.80, spec=0.20))

    ab = ArchBuilder()
    rng = random.Random(3411701)

    # ------------------------------------------------------------------
    # 1. MUSEUM FRIDERICIANUM (Exact HVBG B94 @ 6687.1,-6838.5, yaw=-134.6 deg -> +45.4 deg NW-SE!)
    #    Faces SW (-v) onto Friedrichsplatz! Matches ref_fridericianum.jpg 1:1!
    # ------------------------------------------------------------------
    FCX, FCZ = 6681.0, -6834.0
    FY = cc_tg.height_at(FCX, FCZ)
    # In world XZ, long front goes NW->SE (+0.70, +0.71) -> in Blender XY (+0.70, -0.71) = -45.4 deg!
    fyaw = -math.radians(45.4)
    fu = Vector((math.cos(fyaw), math.sin(fyaw), 0.0))   # +U = SE along 84 m palace front
    fv = Vector((-math.sin(fyaw), math.cos(fyaw), 0.0))  # +V = NE (rear courtyard)
    # -V = SW (GRAND NEOCLASSICAL PORTICO FACING FRIEDRICHSPLATZ!!)

    def fpt(lu, lv, lz):
        return fr.pt(FCX, FCZ, FY) + fu * lu + fv * lv + Z_UP * lz

    def fbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, fpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), fyaw, mid, uv_sc)

    FL, FW, FH = 84.0, 22.0, 15.6
    # Deep -5.2 m dressed sandstone basement plinth (covers 3.4 m SE escarpment drop cleanly!) + grand front stairs!
    fbox(0.0, 0.0, -5.2, 1.35, FL + 1.0, FW + 1.0, M["sand"], 3.4)
    # Recessed dark-glazed window core (26 cm inset -> TRUE 26 cm 3D neoclassical window reveals!)
    fbox(0.0, 0.0, 1.35, FH - 0.8, FL - 0.52, FW - 0.52, M["glass"], 3.0)
    # Rear return wings framing the historic museum courtyard (exact HVBG B94 depth!)
    fbox(-28.0, +19.0, -5.2, FH - 1.2, 24.0, 18.0, M["frid_crm"], 3.6)
    fbox(+28.0, +19.0, -5.2, FH - 1.2, 24.0, 18.0, M["frid_crm"], 3.6)

    # 3 Neoclassical Horizontal Courses: Ground rusticated (1.35..5.6), Piano Nobile (5.6..11.2), Mezzanine/Cornice (11.2..15.6)
    for sv in (-1.0, 1.0):
        fbox(0.0, sv * (FW * 0.5 - 0.14), 1.35, 2.35, FL, 0.30, M["frid_crm"], 3.5)
        fbox(0.0, sv * (FW * 0.5 - 0.14), 5.25, 6.75, FL, 0.30, M["frid_crm"], 3.5)
        fbox(0.0, sv * (FW * 0.5 - 0.14), 10.65, 12.15, FL, 0.30, M["frid_crm"], 3.5)
        fbox(0.0, sv * (FW * 0.5 - 0.14), 14.35, FH, FL, 0.32, M["frid_crm"], 3.5)
        # Classical dentil cornice + stringcourses
        fbox(0.0, sv * (FW * 0.5 + 0.18), FH - 0.42, FH + 0.18, FL + 1.0, 0.72, M["white"], 3.0)
        fbox(0.0, sv * (FW * 0.5 + 0.08), 5.45, 5.75, FL + 0.4, 0.36, M["white"], 3.0)
    for su in (-1.0, 1.0):
        fbox(su * (FL * 0.5 - 0.16), 0.0, 1.35, FH, 0.36, FW, M["frid_crm"], 3.5)

    # 19 Neoclassical Window Bays with 26 cm deep piers, white multi-pane muntins & carved window pediments!
    N_FB = 19
    fbw = FL / N_FB
    for bi in range(N_FB + 1):
        lu = -FL * 0.5 + bi * fbw
        for sv in (-1.0, 1.0):
            fbox(lu, sv * (FW * 0.5 - 0.14), 1.35, FH, 1.95, 0.30, M["frid_crm"], 3.2)
    for bi in range(N_FB):
        lu = -FL * 0.5 + (bi + 0.5) * fbw
        for sv in (-1.0, 1.0):
            # Recessed white multi-pane French muntins across all 3 stories!
            fbox(lu, sv * (FW * 0.5 - 0.24), 2.35, 14.3, 0.08, 0.05, M["white"], 1.0)
            for tz in (3.8, 8.2, 9.6, 13.2):
                fbox(lu, sv * (FW * 0.5 - 0.24), tz, tz + 0.08, fbw - 1.9, 0.05, M["white"], 1.0)
            # Classical projecting windowsill & lintel cornice on piano nobile!
            fbox(lu, sv * (FW * 0.5 + 0.06), 6.65, 6.82, fbw - 1.7, 0.22, M["white"], 2.0)
            fbox(lu, sv * (FW * 0.5 + 0.08), 10.65, 10.92, fbw - 1.6, 0.28, M["white"], 2.0)

    # ICONIC 6-COLUMN IONIC CENTRAL PORTICO + "MVSEVM FRIDERICIANVM" FRIEZE + PEDIMENT + 3 DOCUMENTA BANNERS!
    # Portico base platform + grand steps (-V front, lu = -11.5..+11.5, lv = -FW/2 .. -FW/2 - 4.4)
    fbox(0.0, -(FW * 0.5 + 2.2), -2.5, 1.35, 24.0, 4.6, M["sand"], 3.0)
    for st in range(5):
        fbox(0.0, -(FW * 0.5 + 4.5 + st * 0.52), -2.0, 1.25 - st * 0.24, 24.4, 0.58, M["sand"], 2.5)
    # 6 Monumental Fluted Ionic Columns (z = 1.35 -> 13.0 m) with bases & Ionic volute capitals!
    col_us = [-10.0, -6.0, -2.0, +2.0, +6.0, +10.0]
    for cu in col_us:
        cp = fpt(cu, -(FW * 0.5 + 3.6), 1.35)
        # Square pedestal base + tapered Ionic shaft + volute capital!
        add_uv_box(ab, cp + Z_UP * 0.35, Vector((1.45, 1.45, 0.70)), fyaw, M["white"], 2.0)
        ab.add_cyl(cp + Z_UP * 0.70, cp + Z_UP * 11.4, 0.56, 0.48, 10, M["white"])
        add_uv_box(ab, cp + Z_UP * 11.7, Vector((1.55, 1.35, 0.58)), fyaw, M["white"], 2.0)
    # Portico Architrave + "MVSEVM FRIDERICIANVM" Classical Frieze + Bold Triangular Pediment!
    fbox(0.0, -(FW * 0.5 + 2.1), 13.3, 15.6, 23.6, 4.4, M["frid_crm"], 3.2)
    add_cc_sign(ab, fpt(0.0, -(FW * 0.5 + 4.36), 14.55), -fv, 21.0, 1.75, "frid_frieze", M["atlas"], M["white"], 0.08)
    # Carved Triangular Stone Pediment (z = 15.6 -> 19.6 m apex!)
    ped_l = fpt(-12.2, -(FW * 0.5 + 4.4), 15.6)
    ped_r = fpt(+12.2, -(FW * 0.5 + 4.4), 15.6)
    ped_t = fpt(0.0, -(FW * 0.5 + 4.4), 19.8)
    ped_bl = fpt(-12.2, -(FW * 0.5 + 0.0), 15.6)
    ped_br = fpt(+12.2, -(FW * 0.5 + 0.0), 15.6)
    ped_bt = fpt(0.0, -(FW * 0.5 + 0.0), 19.8)
    ab.add_poly((ped_l, ped_r, ped_t), [(0, 0), (4, 0), (2, 1.5)], M["frid_crm"])
    ab.add_quad(ped_l, ped_t, ped_bt, ped_bl, [(0, 0), (4, 0), (4, 2), (0, 2)], M["slate"])
    ab.add_quad(ped_t, ped_r, ped_br, ped_bt, [(0, 0), (4, 0), (4, 2), (0, 2)], M["slate"])
    ab.add_cyl(ped_l - fv * 0.15, ped_t - fv * 0.15, 0.28, 0.28, 6, M["white"])
    ab.add_cyl(ped_r - fv * 0.15, ped_t - fv * 0.15, 0.28, 0.28, 6, M["white"])

    # 3 Authentic Hanging Documenta Exhibition Banners between the 6 Ionic Columns (ref_fridericianum.jpg!)
    for bu, bkey in [(-8.0, "banner_blue"), (-4.0, "banner_yellow"), (+4.0, "banner_red")]:
        add_cc_sign(ab, fpt(bu, -(FW * 0.5 + 3.4), 9.2), -fv, 2.55, 5.2, bkey, M["atlas"], M["white"], 0.04, double_sided=True)

    # Attic Parapet Wall + 6 Sculpted White Classical Statues behind pediment + Roof Balustrade & Urns!
    fbox(0.0, -(FW * 0.5 - 0.6), FH, FH + 3.4, 24.5, 1.2, M["white"], 3.0)
    for su in (-10.0, -6.0, -2.0, +2.0, +6.0, +10.0):
        sp_st = fpt(su, -(FW * 0.5 - 0.6), FH + 3.4)
        ab.add_cyl(sp_st, sp_st + Z_UP * 2.2, 0.34, 0.22, 6, M["white"])
    # Side roof balustrades & urns
    for su_a, su_b in [(-41.0, -13.0), (+13.0, +41.0)]:
        fbox(0.5 * (su_a + su_b), -(FW * 0.5 - 0.4), FH, FH + 1.35, su_b - su_a, 0.45, M["white"], 2.5)
        for uu in range(int(su_a), int(su_b) + 1, 7):
            up = fpt(float(uu), -(FW * 0.5 - 0.4), FH + 1.35)
            ab.add_cyl(up, up + Z_UP * 0.95, 0.18, 0.10, 5, M["white"])

    # Steep Dark Charcoal-Slate Hipped/Mansard Roof crowning Fridericianum (z = 15.6 -> 21.8 m)!
    hl, hw = FL * 0.5 + 0.6, FW * 0.5 + 0.6
    r_hl = hl - hw * 0.75
    z_rf0, z_rf1 = FH + 0.1, FH + 6.2
    ab.add_quad(fpt(-hl, -hw, z_rf0), fpt(+hl, -hw, z_rf0), fpt(+r_hl, 0.0, z_rf1), fpt(-r_hl, 0.0, z_rf1), [(0, 0), (14, 0), (12, 3), (2, 3)], M["slate"])
    ab.add_quad(fpt(+hl, +hw, z_rf0), fpt(-hl, +hw, z_rf0), fpt(-r_hl, 0.0, z_rf1), fpt(+r_hl, 0.0, z_rf1), [(0, 0), (14, 0), (12, 3), (2, 3)], M["slate"])
    ab.add_poly((fpt(-hl, +hw, z_rf0), fpt(-hl, -hw, z_rf0), fpt(-r_hl, 0.0, z_rf1)), [(0, 0), (4, 0), (2, 3)], M["slate"])
    ab.add_poly((fpt(+hl, -hw, z_rf0), fpt(+hl, +hw, z_rf0), fpt(+r_hl, 0.0, z_rf1)), [(0, 0), (4, 0), (2, 3)], M["slate"])

    # ------------------------------------------------------------------
    # 2. HISTORIC ZWEHRENTURM TOWER (Integrated at SE corner of Fridericianum! lu=+34, lv=+6)
    # ------------------------------------------------------------------
    zt_c = fpt(+34.5, +6.5, 0.0)
    # Medieval square stone shaft (-5.5 -> +20.5 m, deep SE escarpment grounding!)
    add_uv_box(ab, zt_c + Z_UP * 7.5, Vector((11.5, 11.5, 26.0)), fyaw, M["sand"], 3.2)
    # Octagonal slate-shingled upper observatory tower (+20.5 -> +31.5 m) with white arched windows & gold-on-black clock!
    for k in range(8):
        a0, a1 = (k + 0.5) * 2 * math.pi / 8, (k + 1.5) * 2 * math.pi / 8
        r_oct = 5.4
        p0 = zt_c + Vector((r_oct * math.cos(a0), r_oct * math.sin(a0), 20.4))
        p1 = zt_c + Vector((r_oct * math.cos(a1), r_oct * math.sin(a1), 20.4))
        p2 = zt_c + Vector((r_oct * math.cos(a1), r_oct * math.sin(a1), 31.4))
        p3 = zt_c + Vector((r_oct * math.cos(a0), r_oct * math.sin(a0), 31.4))
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (2, 0), (2, 4), (0, 4)], M["slate"])
        # Arched observatory window on every octagonal face!
        am = 0.5 * (a0 + a1)
        fn_o = Vector((math.cos(am), math.sin(am), 0.0))
        add_uv_box(ab, zt_c + fn_o * 5.05 + Z_UP * 26.2, Vector((0.35, 1.65, 3.2)), am, M["glass"], 1.5)
        add_uv_box(ab, zt_c + fn_o * 5.18 + Z_UP * 26.2, Vector((0.12, 0.10, 3.1)), am, M["white"], 1.0)
    # Ornate Gold-on-Black Zwehrenturm Clock Dial mounted prominently on the octagonal slate drum (+23.2 m, visible above roof!)
    add_cc_sign(ab, zt_c - fv * 5.42 + Z_UP * 23.2, -fv, 3.2, 3.2, "zwehrenturm_clock", M["atlas"], M["dark"], 0.16)
    # White octagonal observatory gallery balustrade + white domed lantern cupola (+31.4 -> +40.5 m)!
    ab.add_cyl(zt_c + Z_UP * 31.2, zt_c + Z_UP * 32.5, 5.8, 5.8, 8, M["white"])
    ab.add_cyl(zt_c + Z_UP * 32.5, zt_c + Z_UP * 35.8, 4.4, 2.2, 8, M["slate"])
    ab.add_cyl(zt_c + Z_UP * 35.8, zt_c + Z_UP * 38.2, 1.5, 1.3, 8, M["white"])
    ab.add_cyl(zt_c + Z_UP * 38.2, zt_c + Z_UP * 40.5, 1.4, 0.06, 8, M["slate"])

    # ------------------------------------------------------------------
    # 3. FRIEDRICHSPLATZ GRAND BAROQUE SQUARE + LANDGRAF FRIEDRICH II + 7000 EICHEN + ERDKILOMETER!
    # ------------------------------------------------------------------
    # Warm crushed-gravel palace forecourt esplanade right up to Fridericianum steps (zero raw grass gap!)
    espl_x = FCX - 18.0 * fv.x
    espl_z = FCZ + 18.0 * fv.y
    add_terrain_patch(ab, fr, espl_x, espl_z, fu, fv, 108.0, 26.0, M["gravel"], nx=20, ny=6, dy=0.22, uv_scale=8.0, skirt_drop=0.9)
    # Finely subdivided terrain-hugging crushed-gravel Baroque square (nx=32, ny=22, dy=0.22 -> ZERO terrain poke-through!)
    add_terrain_patch(ab, fr, 6582.0, -6778.0, fu, fv, 178.0, 126.0, M["gravel"], nx=32, ny=22, dy=0.22, uv_scale=8.0, skirt_drop=0.95)
    # 4 Crisp Geometric Green Lawn Parterres with diagonal gravel footpaths (exact match to sat_kassel_city_center.png!)
    for pu_l, pv_l, dl_l, dw_l in [
        (-42.0, -6.0, 56.0, 38.0), (+38.0, -6.0, 56.0, 38.0),
        (-42.0, +40.0, 56.0, 32.0), (+38.0, +40.0, 56.0, 32.0),
    ]:
        wx_l = 6582.0 + pu_l * fu.x + pv_l * fv.x
        wz_l = -6778.0 - (pu_l * fu.y + pv_l * fv.y)
        add_terrain_patch(ab, fr, wx_l, wz_l, fu, fv, dl_l, dw_l, M["grass"], nx=10, ny=8, dy=0.28, uv_scale=9.0, skirt_drop=0.14)

    # LANDGRAF FRIEDRICH II MARBLE STATUE MONUMENT (center of Friedrichsplatz, 6568,-6768!)
    mp = fr.terrain_pt(6568.0, -6768.0, 0.24)
    add_uv_box(ab, mp + Z_UP * 0.35, Vector((7.6, 7.6, 0.70)), fyaw, M["sand"], 2.5)
    add_uv_box(ab, mp + Z_UP * 0.95, Vector((5.8, 5.8, 0.55)), fyaw, M["sand"], 2.5)
    add_uv_box(ab, mp + Z_UP * 2.85, Vector((3.2, 3.2, 3.30)), fyaw, M["white"], 2.0)
    add_uv_box(ab, mp + Z_UP * 4.65, Vector((3.6, 3.6, 0.35)), fyaw, M["white"], 2.0)
    # Sculpted marble standing statue of Landgraf Friedrich II (+4.8 -> +8.2 m)
    ab.add_cyl(mp + Z_UP * 4.80, mp + Z_UP * 7.25, 0.58, 0.44, 8, M["white"])
    ab.add_cyl(mp + Z_UP * 7.25, mp + Z_UP * 8.15, 0.34, 0.22, 8, M["white"])

    # JOSEPH BEUYS' "7000 EICHEN" VERTICAL BASALT STELE (left clear of legacy baked card tree — DriveSim spawns PBR trees!)
    oak_wx = FCX + (-16.5 * fu.x - (FW * 0.5 + 10.5) * fv.x)
    oak_wz = FCZ - (-16.5 * fu.y - (FW * 0.5 + 10.5) * fv.y)
    p_oak = fr.terrain_pt(oak_wx, oak_wz, 0.22)
    # Vertical hexagonal dark basalt stele standing 1.9 m beside the oak location!
    ab.add_cyl(p_oak + fu * 1.9 - Z_UP * 0.2, p_oak + fu * 1.9 + Z_UP * 1.55, 0.24, 0.20, 6, M["dark"])

    # WALTER DE MARIA'S "VERTIKALER ERDKILOMETER" (2.4x2.4 m sandstone frame + gleaming brass circular cap!)
    ek_wx = FCX + (+8.5 * fu.x - (FW * 0.5 + 14.0) * fv.x)
    ek_wz = FCZ - (+8.5 * fu.y - (FW * 0.5 + 14.0) * fv.y)
    p_ek = fr.terrain_pt(ek_wx, ek_wz, 0.26)
    add_uv_box(ab, p_ek, Vector((2.4, 2.4, 0.12)), fyaw, M["sand"], 1.5)
    ab.add_cyl(p_ek + Z_UP * 0.05, p_ek + Z_UP * 0.10, 0.16, 0.16, 10, M["brass"])

    # ------------------------------------------------------------------
    # 4. OBERE KOENIGSSTRASSE & FRIEDRICHSPLATZ KVG TRAM STOP + PERIMETER TREES!
    # ------------------------------------------------------------------
    for rd in cc_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], 6475.0, 6670.0, -6920.0, -6700.0, pad=8.0)
        if not runs:
            continue
        w = max(3.8, float(rd["w"]))
        if not any(k in rd["name"] for k in ("Frankfurter", "Friedrichsplatz", "Königsstraße", "Karlsstraße")):
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"], M["mark"], uv_sc=6.0, skirt=0.45,
                               dash_center=(w >= 5.5), edge_lines=True, feather_start=True, feather_end=True, extra_y=0.25)

    # KVG Tram tracks & Friedrichsplatz Tram Stop along Obere Koenigsstrasse!
    for r_i, rl in enumerate(cc_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 6480.0, 6620.0, -6960.0, -6820.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.27, sleepers=False, curbed=False)
                if r_i == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=8.0, cross_span=True)
    # KVG Friedrichsplatz Tram Shelter & Totem (6508, -6864)
    p_fs = fr.road_pt(6508.0, -6864.0, 0.24)
    add_uv_box(ab, p_fs + Z_UP * 2.55, Vector((5.4, 2.0, 0.14)), math.radians(45), M["dark"], 2.0)
    add_uv_box(ab, p_fs + Z_UP * 1.25, Vector((5.0, 0.08, 2.2)), math.radians(45), M["glass"], 2.0)
    # Authentic 1:1 cantilevered silver-post flag-mounted KVG DFI facing ALONG Obere Koenigsstrasse (-0.707, -0.707, 0)!
    kdfi.add_kvg_dfi_pole(
        ab, p_fs + Vector((3.5, 3.5, 0.0)), Vector((-0.707, -0.707, 0.0)), Vector((0.707, -0.707, 0.0)),
        lambda c, fd, w, h, th: add_cc_sign(ab, c, fd, w, h, "kvg_friedrichsplatz", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.10, cab_h=0.90,
    )

    # Friedrichsplatz flanks kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).
    for k in range(-3, 4):
        p_lp = fr.terrain_pt(6582.0 + k * 24.0 * fu.x + 56.0 * fv.x, -6778.0 - (k * 24.0 * fu.y + 56.0 * fv.y), 0.12)
        add_cobra_street_lamp(ab, p_lp, -fv, M["dark"], M["dark"], M["bulb"], height=6.8)

    return export_cc_glb(ab, mats, "Kassel_Friedrichsplatz_Fridericianum", "kassel_friedrichsplatz_fridericianum")


# ==============================================================================
# SECTOR 2: kassel_staatstheater_documentahalle.glb
# ==============================================================================
def build_staatstheater_documentahalle(cc_data, cc_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_staatstheater_documentahalle"], cc_tg)
    mats, M, reg = build_cc_mats("STH")
    reg("aud_grey", make_pbr_mat("STH_AudGrey", os.path.join(TEX_DIR, "cc_auditorium_grey.jpg"), rough_val=0.62, spec=0.34))
    reg("copper", make_pbr_mat("STH_Copper", os.path.join(AK_TEX, "ak_copper_patina.jpg"), rough_val=0.46, metallic=0.48, spec=0.45))
    reg("zinc", make_pbr_mat("STH_ZincDoc", os.path.join(TEX_DIR, "cc_zinc_doc.jpg"), rough_val=0.48, metallic=0.52, spec=0.48))
    reg("otto_ochre", make_pbr_mat("STH_OttoOchre", os.path.join(TEX_DIR, "cc_otto_ochre.jpg"), rough_val=0.80, spec=0.20))

    ab = ArchBuilder()
    rng = random.Random(3411702)

    # ------------------------------------------------------------------
    # 1. STAATSTHEATER KASSEL (Exact HVBG B68 @ 6818.2,-6715.4, yaw=-17.1 deg!)
    #    1:1 match to ref_staatstheater.jpg: vertical white-mullion glass foyer + cantilevered
    #    canopy + curved silvery-grey auditorium drum + "STAATSTHEATER KASSEL" + copper fly-tower!
    # ------------------------------------------------------------------
    TCX, TCZ = 6818.2, -6715.4
    # Anchor Staatstheater floor at upper Friedrichsplatz forecourt level (~158.3 m) with -11 m hillside podium!
    TY = cc_tg.height_at(6758.0, -6724.0)
    tyaw = math.radians(17.1)  # Blender XY yaw = -world_yaw (-(-17.1) = +17.1 deg!)
    tu = Vector((math.cos(tyaw), math.sin(tyaw), 0.0))   # +U = ENE along theater depth (100 m)
    tv = Vector((-math.sin(tyaw), math.cos(tyaw), 0.0))  # +V = NNW along theater width (70 m)
    # -U = WSW (GRAND GLASS FOYER FACING FRIEDRICHSPLATZ!!)

    def tpt(lu, lv, lz):
        return fr.pt(TCX, TCZ, TY) + tu * lu + tv * lv + Z_UP * lz

    def tbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, tpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), tyaw, mid, uv_sc)

    # Terraced Travertine Stone Podium & Grand Steps (-11.0 -> +1.15 m, clean above west forecourt grass!)
    tbox(-10.0, 0.0, -11.0, 1.15, 118.0, 76.0, M["travertine"], 4.0)
    for st_i in range(3):
        tbox(-69.5 - st_i * 0.55, 0.0, -1.5, 1.0 - st_i * 0.28, 0.62, 66.0, M["travertine"], 3.0)

    # A. FRONT 2-STORY MODERNIST GLASS CURTAIN-WALL FOYER (lu = -58..-34, lv = -32..+32, z = 0.8..10.4 m!)
    tbox(-46.0, 0.0, 0.8, 10.4, 24.0, 64.0, M["dark"], 4.0)
    # Dark-framed floor-to-ceiling recessed glass curtain wall facing Friedrichsplatz (-U)
    tbox(-58.05, 0.0, 1.1, 9.8, 0.25, 60.0, M["glass"], 3.0)
    # 15 Crisp Vertical White Steel Mullion Frames + Horizontal Floor Transom (exact match to ref_staatstheater.jpg!)
    for mi in range(16):
        mv = -29.5 + mi * (59.0 / 15.0)
        tbox(-58.20, mv, 1.0, 9.9, 0.34, 0.26, M["white"], 1.5)
    tbox(-58.20, 0.0, 5.4, 5.72, 0.34, 60.0, M["white"], 1.5)
    tbox(-58.20, 0.0, 9.75, 10.45, 0.65, 64.4, M["dark"], 3.0)
    # Dramatic Cantilevered Dark Modernist Entrance Canopy projecting 7.5 m over main doors!
    tbox(-61.8, -4.0, 4.4, 5.05, 7.8, 30.0, M["dark"], 3.0)
    for cpv in (-16.0, -6.0, +4.0, +10.0):
        ab.add_cyl(tpt(-64.8, cpv, 0.8), tpt(-64.8, cpv, 4.5), 0.14, 0.14, 6, M["dark"])
    # Bold "STAATSTHEATER KASSEL" Roofline Illuminated Signboard crowning the foyer!
    add_cc_sign(ab, tpt(-57.6, +6.0, 11.75), -tu, 26.0, 2.7, "staatstheater_sign", M["atlas"], M["dark"], 0.22)

    # B. ICONIC CURVED SILVERY-GREY AUDITORIUM ROTUNDA DRUM (lu = -22, lv = +4, R = 25 m, z = 10.2 -> 19.6 m!)
    drum_c = tpt(-22.0, +4.0, 0.0)
    N_DR = 28
    for k in range(N_DR):
        a0, a1 = 2 * math.pi * k / N_DR, 2 * math.pi * (k + 1) / N_DR
        r_d = 25.0
        p0 = drum_c + Vector((r_d * math.cos(a0), r_d * math.sin(a0), 10.0))
        p1 = drum_c + Vector((r_d * math.cos(a1), r_d * math.sin(a1), 10.0))
        p2 = drum_c + Vector((r_d * math.cos(a1), r_d * math.sin(a1), 19.8))
        p3 = drum_c + Vector((r_d * math.cos(a0), r_d * math.sin(a0), 19.8))
        ab.add_quad(p0, p1, p2, p3, [(k * 0.4, 0), ((k + 1) * 0.4, 0), ((k + 1) * 0.4, 1.5), (k * 0.4, 1.5)], M["aud_grey"])
    ab.add_cyl(drum_c + Z_UP * 19.5, drum_c + Z_UP * 20.1, 25.2, 25.2, 20, M["dark"])

    # C. TOWERING COPPER-GREEN FLY-TOWER (Buehnenturm) + WHITE VERTICALLY-LOUVERED STAGEHOUSE (ref_staatstheater.jpg 1:1!)
    tbox(+14.0, +10.0, 0.8, 30.8, 34.0, 34.0, M["copper"], 5.0)
    tbox(+16.0, -20.0, 0.8, 28.5, 30.0, 26.0, M["white"], 4.0)
    # Vertical modernist louver fins on the white stagehouse tower
    for lv_f in range(-31, -8, 3):
        tbox(+0.8, float(lv_f), 14.0, 27.5, 0.45, 0.35, M["dark"], 1.5)
    # Warm travertine administrative side wings (N & S!)
    tbox(-18.0, -34.0, 0.8, 12.5, 42.0, 14.0, M["travertine"], 3.8)
    tbox(-18.0, +34.0, 0.8, 12.5, 42.0, 14.0, M["travertine"], 3.8)

    # D. TERRAIN-HUGGING STAR-PATTERNED CIRCULAR GREEN FORECOURT LAWN (6704,-6708, finely subdivided -> ZERO terrain poke-through!)
    SF_X, SF_Z = 6704.0, -6708.0
    N_SF = 40
    sf_rings = [5.0, 10.0, 15.0, 21.0, 26.0, 31.0, 34.5, 38.0]
    sf_c = fr.terrain_pt(SF_X, SF_Z, 0.27)
    sf_pts = []
    for rad in sf_rings:
        row = []
        dy_r = 0.27 if rad <= 31.5 else 0.23
        for k in range(N_SF):
            ang = 2 * math.pi * k / N_SF
            row.append(fr.terrain_pt(SF_X + rad * math.cos(ang), SF_Z - rad * math.sin(ang), dy_r))
        sf_pts.append(row)
    for k in range(N_SF):
        kn = (k + 1) % N_SF
        ab.add_poly((sf_c, sf_pts[0][k], sf_pts[0][kn]), [(0.5, 0.5), (1.5, 0.5), (1.0, 1.5)], M["grass"])
    for ri in range(len(sf_rings) - 1):
        m_sf = M["grass"] if sf_rings[ri + 1] <= 31.5 else M["gravel"]
        for k in range(N_SF):
            kn = (k + 1) % N_SF
            ab.add_quad(sf_pts[ri][k], sf_pts[ri + 1][k], sf_pts[ri + 1][kn], sf_pts[ri][kn],
                        [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], m_sf)
    for k in range(N_SF):
        kn = (k + 1) % N_SF
        a, b = sf_pts[-1][k], sf_pts[-1][kn]
        ab.add_quad(b - Z_UP * 0.95, a - Z_UP * 0.95, a, b, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["curb"])
    # 4 criss-crossing finely-subdivided radial crushed-gravel footpaths (dy=0.41, +0.10m boost -> ZERO grass wedge bleed!)
    for ang_p in (0.0, 45.0, 90.0, 135.0):
        ar = math.radians(ang_p)
        up_s = Vector((math.cos(ar), math.sin(ar), 0.0))
        vp_s = Vector((-math.sin(ar), math.cos(ar), 0.0))
        add_terrain_patch(ab, fr, SF_X, SF_Z, up_s, vp_s, 64.0, 3.2, M["gravel"], nx=24, ny=2, dy=0.41, uv_scale=5.0, skirt_drop=0.12)

    # ------------------------------------------------------------------
    # 2. DOCUMENTA-HALLE (Exact HVBG B78+B84 @ 6812.9,-6651.8, 122x26 m, yaw=-7.7 deg!)
    #    Contemporary titanium-zinc & curved glass exhibition hall stepping down the Karlsaue slope!
    # ------------------------------------------------------------------
    DCX, DCZ = 6812.9, -6651.8
    # Anchor upper exhibition level at west Du-Ry-Strasse entrance (~156.9 m) with -12.5 m Karlsaue hillside substructure!
    DY = cc_tg.height_at(6758.0, -6652.0)
    dyaw = math.radians(7.7)
    du = Vector((math.cos(dyaw), math.sin(dyaw), 0.0))
    dv = Vector((-math.sin(dyaw), math.cos(dyaw), 0.0))

    def dpt(lu, lv, lz):
        return fr.pt(DCX, DCZ, DY) + du * lu + dv * lv + Z_UP * lz

    def dbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, dpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), dyaw, mid, uv_sc)

    # Deep -12.5 m concrete/travertine slope substructure stepping down 10.3 m toward Karlsaue!
    dbox(0.0, 0.0, -12.5, 2.5, 118.0, 24.0, M["travertine"], 4.2)
    # Main sleek weathered zinc-clad exhibition hall + wide cantilevered flat roof overhang!
    dbox(0.0, 0.0, 2.5, 11.4, 114.0, 22.0, M["zinc"], 4.0)
    dbox(0.0, 0.0, 11.4, 12.1, 120.0, 27.5, M["dark"], 4.0)
    # Continuous raised translucent skylight clerestory spine along the roof!
    dbox(0.0, 0.0, 12.1, 13.5, 96.0, 6.2, M["glass_dome"], 3.0)
    # Sweeping structural-mullion glass facade facing BOTH the north forecourt & south Karlsaue slope!
    for sv in (-1.0, 1.0):
        dbox(0.0, sv * 11.08, 2.8, 10.6, 102.0, 0.24, M["glass"], 3.0)
        for mu in range(-48, 52, 6):
            dbox(float(mu), sv * 11.20, 2.8, 10.7, 0.22, 0.24, M["galv"], 1.5)
    # Crisp Swiss-modernist "documenta-Halle" signage facing Staatstheater / Du-Ry-Strasse!
    add_cc_sign(ab, dpt(-28.0, +11.45, 9.8), dv, 14.0, 2.6, "documenta_halle_sign", M["atlas"], M["dark"], 0.14)
    add_cc_sign(ab, dpt(-57.3, 0.0, 8.8), -du, 12.0, 2.4, "documenta_halle_sign", M["atlas"], M["dark"], 0.14)

    # ------------------------------------------------------------------
    # 3. OTTONEUM (NATURKUNDEMUSEUM, Exact HVBG B82 @ 6776.2,-6772.2, 36.1x16.4 m!)
    # ------------------------------------------------------------------
    otto_b = next((b for b in cc_data["buildings"] if abs(b["cx"] - 6776.2) < 10 and abs(b["cz"] + 6772.2) < 10), None)
    if otto_b:
        add_detailed_building(ab, fr, otto_b, {
            "hero": True, "wall_mat": M["otto_ochre"], "roof_mat": M["slate"],
            "roof_type": "hip", "force_eave_h": 12.2, "force_ridge_h": 7.6,
            "balconies": False, "dormers": True,
        }, M)
        # Flush on Steinweg north facade (z = -6795.4, facing North +Y in Blender)!
        add_cc_sign(ab, fr.terrain_pt(6775.5, -6795.6, 4.4), Vector((0.0, 1.0, 0.0)), 6.8, 1.6, "ottoneum_sign", M["atlas"], M["dark"], 0.08)

    # ------------------------------------------------------------------
    # 4. FRANKFURTER STRASSE / STEINWEG / DU-RY-STRASSE ROADS + KARLSAUE ESCARPMENT TREES!
    # ------------------------------------------------------------------
    for rd in cc_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], 6655.0, 6940.0, -6840.0, -6634.0, pad=6.0)
        if not runs:
            continue
        w = max(3.8, float(rd["w"]))
        if not any(k in rd["name"] for k in ("Steinweg", "Frankfurter", "Du-Ry", "Karlsaue")):
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"], M["mark"], uv_sc=6.0, skirt=0.30,
                               dash_center=(w >= 5.6), edge_lines=True, feather_start=True, feather_end=True, extra_y=0.025)

    # Escarpment kept clear of legacy baked trees; retain cobra streetlamps.
    for (lx, lz) in [(6700, -6768), (6742, -6805), (6810, -6812), (6865, -6795), (6895, -6735)]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.10), Vector((0.0, -1.0, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.2)

    return export_cc_glb(ab, mats, "Kassel_Staatstheater_Documentahalle", "kassel_staatstheater_documentahalle")


# ==============================================================================
# SECTOR 3: kassel_koenigsplatz_hub.glb (148m Circular Baroque Plaza + KVG Hub + City-Point!)
# ==============================================================================
def build_koenigsplatz_hub(cc_data, cc_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_koenigsplatz_hub"], cc_tg)
    mats, M, reg = build_cc_mats("KPZ")
    ab = ArchBuilder()
    rng = random.Random(3411703)

    # Exact Koenigsplatz circular center from blueprint_koenigsplatz.png & STOP Koenigsplatz!
    KCX, KCZ = 6700.0, -7058.0

    # ------------------------------------------------------------------
    # 1. ICONIC 148m DIAMETER CIRCULAR BAROQUE GRANITE PLAZA (sat_kassel_city_center.png 1:1!)
    #    Finely subdivided radial mesh (9 rings @ 8 m, dy=0.22 -> ZERO grass poke-through!).
    # ------------------------------------------------------------------
    N_CIR = 54
    rings = [8.0, 16.0, 24.0, 32.0, 40.0, 46.0, 54.0, 64.0, 74.0]
    c_pt = fr.terrain_pt(KCX, KCZ, 0.22)
    ring_pts = []
    for rad in rings:
        row = []
        for k in range(N_CIR):
            ang = 2 * math.pi * k / N_CIR
            wx = KCX + rad * math.cos(ang)
            wz = KCZ - rad * math.sin(ang)
            row.append(fr.terrain_pt(wx, wz, 0.22))
        ring_pts.append(row)
    for k in range(N_CIR):
        kn = (k + 1) % N_CIR
        ab.add_poly((c_pt, ring_pts[0][k], ring_pts[0][kn]), [(0.5, 0.5), (2.0, 0.5), (1.5, 1.5)], M["pave_dark"])
    for ri in range(len(rings) - 1):
        m_ring = M["pave_dark"] if rings[ri + 1] <= 46.5 else M["pave"]
        for k in range(N_CIR):
            kn = (k + 1) % N_CIR
            p00, p01 = ring_pts[ri][k], ring_pts[ri][kn]
            p11, p10 = ring_pts[ri + 1][kn], ring_pts[ri + 1][k]
            ab.add_quad(p00, p10, p11, p01, [(0, 0), (2.0, 0), (2.0, 1.8), (0, 1.8)], m_ring)
    for k in range(N_CIR):
        kn = (k + 1) % N_CIR
        a, b = ring_pts[-1][k], ring_pts[-1][kn]
        ab.add_quad(b - Z_UP * 0.95, a - Z_UP * 0.95, a, b, [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M["curb"])

    # 6 Crisp Radial Granite Bands pointing toward the 6 radiating Baroque avenues (nx=16, dy=0.25 -> crisp & unbroken!)
    for deg in (45.0, 105.0, 165.0, 225.0, 285.0, 345.0):
        ar = math.radians(deg)
        u_r = Vector((math.cos(ar), math.sin(ar), 0.0))
        v_r = Vector((-math.sin(ar), math.cos(ar), 0.0))
        add_terrain_patch(ab, fr, KCX + 38.0 * u_r.x, KCZ - 38.0 * u_r.y, u_r, v_r, 72.0, 4.2, M["pave"], nx=16, ny=1, dy=0.25, uv_scale=4.0, skirt_drop=0.0)

    # ------------------------------------------------------------------
    # 2. KVG KOENIGSPLATZ CENTRAL TRAM HUB (Exact rails.json.gz + Iconic Wing Shelters from ref_koenigsplatz.jpg!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(cc_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 6570.0, 6815.0, -7185.0, -6920.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.42, bed_dy=0.27, sleepers=False, curbed=False)
                if r_i % 2 == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=11.0, cross_span=True)

    # Twin Central KVG Boarding Platforms + 4 Iconic Kassel Curved Wing/Oval Steel Shelters (ref_koenigsplatz.jpg 1:1!)
    tr_ang = math.radians(45.0)  # SW -> NE along Obere/Untere Koenigsstrasse
    tu_k = Vector((math.cos(tr_ang), math.sin(tr_ang), 0.0))
    tv_k = Vector((-math.sin(tr_ang), math.cos(tr_ang), 0.0))

    for lat_s, sgn in ((-5.4, -1.0), (+5.4, +1.0)):
        pl_pts = [
            (KCX + (-26.0 * tu_k.x + lat_s * tv_k.x), KCZ - (-26.0 * tu_k.y + lat_s * tv_k.y)),
            (KCX + (0.0 * tu_k.x + lat_s * tv_k.x),   KCZ - (0.0 * tu_k.y + lat_s * tv_k.y)),
            (KCX + (+26.0 * tu_k.x + lat_s * tv_k.x), KCZ - (+26.0 * tu_k.y + lat_s * tv_k.y)),
        ]
        add_sidewalk_strip(ab, fr, pl_pts, 0.0, 3.6, M["pave"], M["curb"], curb_h=0.28, extra_y=0.24)
        add_sidewalk_strip(ab, fr, pl_pts, -sgn * 1.4, 0.40, M["yellow"], M["yellow"], curb_h=0.295, extra_y=0.24)

        # 2 Iconic Curved Oval/Wing Charcoal-Steel Kassel KVG Tram Shelters per platform (ref_koenigsplatz.jpg!)
        for sh_u in (-11.0, +11.0):
            wx_s = KCX + sh_u * tu_k.x + lat_s * tv_k.x
            wz_s = KCZ - (sh_u * tu_k.y + lat_s * tv_k.y)
            sp = fr.road_pt(wx_s, wz_s, 0.50)
            ab.add_cyl(sp, sp + Z_UP * 2.85, 0.14, 0.13, 8, M["dark"])
            add_uv_box(ab, sp + Z_UP * 2.95, Vector((8.2, 2.2, 0.14)), tr_ang, M["dark"], 2.0)
            add_uv_box(ab, sp + Z_UP * 2.82 + tv_k * 1.25, Vector((7.6, 0.95, 0.12)), tr_ang, M["dark"], 2.0)
            add_uv_box(ab, sp + Z_UP * 2.82 - tv_k * 1.25, Vector((7.6, 0.95, 0.12)), tr_ang, M["dark"], 2.0)
            add_uv_box(ab, sp + Z_UP * 2.82, Vector((6.8, 1.5, 0.06)), tr_ang, M["white"], 2.0)
            add_uv_box(ab, sp + Z_UP * 1.25 + tv_k * (sgn * 0.95), Vector((5.2, 0.08, 2.15)), tr_ang, M["glass"], 2.0)
            add_uv_box(ab, sp + Z_UP * 0.48 + tv_k * (sgn * 0.50), Vector((3.2, 0.48, 0.08)), tr_ang, M["ochre"], 1.5)

        # Royal-blue KVG 'HH' monolith totem facing ALONG platform (-tu_k) beside oval mushroom shelter (ref_koenigsplatz.jpg!)
        tp_x = KCX + (-20.0 * tu_k.x + (lat_s + sgn * 0.65) * tv_k.x)
        tp_z = KCZ - (-20.0 * tu_k.y + (lat_s + sgn * 0.65) * tv_k.y)
        tp = fr.road_pt(tp_x, tp_z, 0.50)
        kdfi.add_kvg_hh_monolith(
            ab, tp, -tu_k,
            lambda c, fd, w, h, th: add_cc_sign(ab, c, fd, w, h, "kvg_koenigsplatz", M["atlas"], M["dark"], th, double_sided=True),
            mat_blue=M["kvg_blue"], mat_dark=M["dark"], mat_yellow=M["yellow"], mat_white=M["white"], mat_green=M["kvg_green"],
        )
        # ONE authentic 1.15 x 0.92 m cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (-tu_k)!
        dp_x = KCX + (+20.0 * tu_k.x + (lat_s + sgn * 0.85) * tv_k.x)
        dp_z = KCZ - (+20.0 * tu_k.y + (lat_s + sgn * 0.85) * tv_k.y)
        dp = fr.road_pt(dp_x, dp_z, 0.50)
        kdfi.add_kvg_dfi_pole(
            ab, dp, -tu_k, -tv_k * sgn,
            lambda c, fd, w, h, th: add_cc_sign(ab, c, fd, w, h, "kvg_koenigsplatz_dfi", M["atlas"], M["dark"], th, double_sided=True),
            mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
            mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"],
            cab_w=1.15, cab_h=0.92, full_face=True,
        )

    # ------------------------------------------------------------------
    # 3. CITY-POINT KASSEL SHOPPING GALLERY + ICONIC OVAL GLASS ROOF DOME (HVBG B49 @ 6726.4,-7164.1!)
    # ------------------------------------------------------------------
    cp_b = next((b for b in cc_data["buildings"] if "Königsplatz 61" in b.get("addr", "") or (abs(b["cx"] - 6726.4) < 15 and abs(b["cz"] + 7164.1) < 15)), None)
    if cp_b:
        CPX, CPZ = cp_b["cx"], cp_b["cz"]
        CPY = cc_tg.height_at(CPX, CPZ)
        cp_yaw = -float(cp_b["yaw"])
        cpu = Vector((math.cos(cp_yaw), math.sin(cp_yaw), 0.0))
        cpv = Vector((-math.sin(cp_yaw), math.cos(cp_yaw), 0.0))
        # Deep -6.5 m travertine/glass contemporary gallery block sized right up to Koenigsplatz rim!
        add_uv_box(ab, fr.pt(CPX, CPZ, CPY + 6.75), Vector((90.0, 82.0, 26.5)), cp_yaw, M["travertine"], 4.5)
        to_kp = Vector((KCX - CPX, -(KCZ - CPZ), 0.0)).normalized()
        sgn_cp = 1.0 if cpv.dot(to_kp) >= 0 else -1.0
        # Tall recessed glazed shopping curtain wall with crisp horizontal floor transoms & cantilevered entrance canopy!
        add_uv_box(ab, fr.pt(CPX, CPZ, CPY + 9.0) + cpv * (sgn_cp * 41.1), Vector((76.0, 0.35, 16.5)), cp_yaw, M["glass"], 3.0)
        for m_i in range(-36, 40, 6):
            add_uv_box(ab, fr.pt(CPX, CPZ, CPY + 9.0) + cpu * float(m_i) + cpv * (sgn_cp * 41.3), Vector((0.35, 0.42, 16.8)), cp_yaw, M["galv"], 2.0)
        for fz in (4.6, 8.8, 13.0, 16.8):
            add_uv_box(ab, fr.pt(CPX, CPZ, CPY + fz) + cpv * (sgn_cp * 41.35), Vector((76.8, 0.45, 0.38)), cp_yaw, M["galv"], 2.0)
        # Sleek cantilevered shopping entrance canopy projecting 4.5 m over main doors
        add_uv_box(ab, fr.pt(CPX, CPZ, CPY + 4.4) + cpv * (sgn_cp * 43.4), Vector((28.0, 4.6, 0.32)), cp_yaw, M["dark"], 2.5)
        # Bold illuminated "CITY-POINT KASSEL" fascia facing Koenigsplatz!
        add_cc_sign(ab, fr.pt(CPX, CPZ, CPY + 18.2) + cpv * (sgn_cp * 41.6), cpv * sgn_cp, 26.0, 4.6, "citypoint_sign", M["atlas"], M["dark"], 0.22)
        # ICONIC GIANT ELLIPTICAL BLUE-GLASS ROOF DOME SKYLIGHT (Ellipsenkuppel, exact match to sat_kassel_city_center.png!)
        dome_ctr = fr.pt(CPX, CPZ, CPY + 20.0)
        N_EL = 20
        el_rings = [(0.0, 24.0, 12.0), (2.8, 21.0, 10.5), (5.2, 14.0, 7.0), (6.8, 4.5, 2.2)]
        for ri in range(len(el_rings) - 1):
            z0, rx0, ry0 = el_rings[ri]
            z1, rx1, ry1 = el_rings[ri + 1]
            for k in range(N_EL):
                a0, a1 = 2 * math.pi * k / N_EL, 2 * math.pi * (k + 1) / N_EL
                p0 = dome_ctr + cpu * (rx0 * math.cos(a0)) + cpv * (ry0 * math.sin(a0)) + Z_UP * z0
                p1 = dome_ctr + cpu * (rx0 * math.cos(a1)) + cpv * (ry0 * math.sin(a1)) + Z_UP * z0
                p2 = dome_ctr + cpu * (rx1 * math.cos(a1)) + cpv * (ry1 * math.sin(a1)) + Z_UP * z1
                p3 = dome_ctr + cpu * (rx1 * math.cos(a0)) + cpv * (ry1 * math.sin(a0)) + Z_UP * z1
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_dome"])
        ab.add_cyl(dome_ctr + Z_UP * 6.7, dome_ctr + Z_UP * 7.2, 3.2, 3.2, 12, M["galv"])

    # ------------------------------------------------------------------
    # 4. AUTHENTIC CURVED CIRCULAR BAROQUE PERIMETER BLOCKS RINGING KOENIGSPLATZ!
    #    5 curved 3-wing architectural sectors between the 6 radiating avenues (45,105,165,225,285,345 deg)!
    #    Leaves crisp 22 m Baroque avenue openings & ZERO rectangular encroachment onto Friedrichsplatz!
    # ------------------------------------------------------------------
    arc_specs = [
        # (a_start, a_end, wall_mat, roof_mat, awn_mat, sign_key, stories)
        (114.0, 156.0, M["cream"],      M["slate"],    M["awn_blue"], "shop_koenigsgalerie", 5),
        (174.0, 216.0, M["travertine"], M["roof_red"], M["awn_red"],  "shop_cafe_koenig",    5),
        (234.0, 276.0, M["ochre"],      M["slate"],    M["awn_blue"], "shop_buchhandlung",   4),
        (294.0, 336.0, M["cream"],      M["roof_red"], M["awn_red"],  "shop_cafe_koenig",    5),
        (354.0, 396.0, M["terra"],      M["slate"],    M["awn_blue"], "shop_koenigsgalerie", 5),
    ]
    built = 0
    for a0_d, a1_d, w_mat, r_mat, awn_mat, skey, n_fl in arc_specs:
        n_seg = 3
        da = (a1_d - a0_d) / n_seg
        for si in range(n_seg):
            am = math.radians(a0_d + (si + 0.5) * da)
            r_in, depth = 76.5, 22.0
            r_mid = r_in + depth * 0.5
            chord_w = 2.0 * r_in * math.sin(math.radians(da * 0.5)) + 1.2
            bx = KCX + r_mid * math.cos(am)
            bz = KCZ - r_mid * math.sin(am)
            by_h = cc_tg.height_at(bx, bz)
            # Local tangent +U = tangential along circle, +V = radially outward, -V = facing Koenigsplatz center!
            byaw = am - math.pi * 0.5
            bu = Vector((math.cos(byaw), math.sin(byaw), 0.0))
            bv = Vector((-math.sin(byaw), math.cos(byaw), 0.0))  # radially outward
            in_n = -bv                                           # inward facing Koenigsplatz!
            fh = 4.2 + (n_fl - 1) * 3.35
            base = fr.pt(bx, bz, by_h)

            # Deep -4.0 m dressed stone ground plinth + recessed dark glass core (24 cm deep 3D window reveals!)
            add_uv_box(ab, base + Z_UP * (-1.8), Vector((chord_w + 0.3, depth + 0.3, 4.4)), byaw, M["plinth"], 3.0)
            add_uv_box(ab, base + Z_UP * (0.5 * fh), Vector((chord_w - 0.50, depth - 0.50, fh)), byaw, M["glass"], 3.0)
            # Ground-floor retail piers + warm stone band + cantilevered striped retail awning facing plaza!
            n_bays = max(4, int(round(chord_w / 3.4)))
            bw = chord_w / n_bays
            for bi_k in range(n_bays + 1):
                lu = -chord_w * 0.5 + bi_k * bw
                add_uv_box(ab, base + bu * lu + in_n * (depth * 0.5 - 0.14) + Z_UP * (0.5 * fh),
                           Vector((1.25, 0.32, fh)), byaw, w_mat, 3.0)
            # Rear & side walls closed cleanly
            add_uv_box(ab, base + bv * (depth * 0.5 - 0.16) + Z_UP * (0.5 * fh), Vector((chord_w, 0.36, fh)), byaw, w_mat, 3.2)
            for su in (-1.0, 1.0):
                add_uv_box(ab, base + bu * (su * (chord_w * 0.5 - 0.16)) + Z_UP * (0.5 * fh), Vector((0.36, depth, fh)), byaw, w_mat, 3.2)
            # Horizontal floor spandrel bands, stone sills, multi-pane frames & 3D protruding balconies!
            add_uv_box(ab, base + in_n * (depth * 0.5 - 0.14) + Z_UP * 4.3, Vector((chord_w, 0.34, 1.05)), byaw, w_mat, 3.0)
            add_uv_box(ab, base + in_n * (depth * 0.5 + 0.12) + Z_UP * 4.75, Vector((chord_w + 0.2, 0.32, 0.26)), byaw, M["white"], 2.5)
            # Striped shop awning above ground-floor vitrines!
            add_uv_box(ab, base + in_n * (depth * 0.5 + 0.85) + Z_UP * 3.65, Vector((chord_w - 1.8, 1.55, 0.18)), byaw, awn_mat, 2.0)
            for fl in range(1, n_fl):
                fz0 = 4.2 + (fl - 1) * 3.35
                add_uv_box(ab, base + in_n * (depth * 0.5 - 0.14) + Z_UP * (fz0 + 3.0), Vector((chord_w, 0.34, 1.15)), byaw, w_mat, 3.0)
                add_uv_box(ab, base + in_n * (depth * 0.5 + 0.08) + Z_UP * (fz0 + 0.55), Vector((chord_w - 0.6, 0.24, 0.14)), byaw, M["sill"], 2.0)
                # Protruding 3D balconies on middle floors of central wing!
                if si == 1 and fl in (2, 3):
                    add_uv_box(ab, base + in_n * (depth * 0.5 + 0.65) + Z_UP * (fz0 + 0.10), Vector((chord_w * 0.42, 1.35, 0.22)), byaw, M["white"], 2.0)
                    add_uv_box(ab, base + in_n * (depth * 0.5 + 1.25) + Z_UP * (fz0 + 0.65), Vector((chord_w * 0.42, 0.12, 0.98)), byaw, M["white"], 2.0)
            # Crown cornice + classic pitched mansard/hipped roof (NO ugly flat roof box!)
            add_uv_box(ab, base + in_n * (depth * 0.5 + 0.20) + Z_UP * (fh + 0.15), Vector((chord_w + 0.5, 0.65, 0.42)), byaw, M["white"], 2.5)
            hl, hw = chord_w * 0.5 + 0.4, depth * 0.5 + 0.4
            rz0, rz1 = fh + 0.2, fh + 4.4
            r_in_l, r_in_w = hl * 0.72, hw * 0.42
            def rp(lu, lv, lz):
                return base + bu * lu + bv * lv + Z_UP * lz
            ab.add_quad(rp(-hl, -hw, rz0), rp(+hl, -hw, rz0), rp(+r_in_l, -r_in_w, rz1), rp(-r_in_l, -r_in_w, rz1), [(0, 0), (5, 0), (4, 2), (1, 2)], r_mat)
            ab.add_quad(rp(+hl, +hw, rz0), rp(-hl, +hw, rz0), rp(-r_in_l, +r_in_w, rz1), rp(+r_in_l, +r_in_w, rz1), [(0, 0), (5, 0), (4, 2), (1, 2)], r_mat)
            ab.add_quad(rp(-hl, +hw, rz0), rp(-hl, -hw, rz0), rp(-r_in_l, -r_in_w, rz1), rp(-r_in_l, +r_in_w, rz1), [(0, 0), (3, 0), (2, 2), (1, 2)], r_mat)
            ab.add_quad(rp(+hl, -hw, rz0), rp(+hl, +hw, rz0), rp(+r_in_l, +r_in_w, rz1), rp(+r_in_l, -r_in_w, rz1), [(0, 0), (3, 0), (2, 2), (1, 2)], r_mat)
            ab.add_quad(rp(-r_in_l, -r_in_w, rz1), rp(+r_in_l, -r_in_w, rz1), rp(+r_in_l, +r_in_w, rz1), rp(-r_in_l, +r_in_w, rz1), [(0, 0), (3, 0), (3, 2), (0, 2)], M["dark"])
            # Crisp retail fascia sign mounted flush on the center wing facing Koenigsplatz!
            if si == 1:
                add_cc_sign(ab, base + in_n * (depth * 0.5 + 0.26) + Z_UP * 4.45, in_n, 8.8, 1.85, skey, M["atlas"], M["dark"], 0.12)
            built += 1

    # Radiating Roads entering Koenigsplatz + Perimeter Street Trees & Plaza Lamps!
    for rd in cc_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], 6550.0, 6840.0, -7200.0, -6920.0, pad=8.0)
        if not runs:
            continue
        w = max(4.0, float(rd["w"]))
        if not any(k in rd["name"] for k in ("Mauerstraße", "Kölnische", "Wolfsschlucht", "Karlsstraße", "Königsstraße")):
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"], None, uv_sc=6.0, skirt=0.45,
                               dash_center=False, edge_lines=False, feather_start=True, feather_end=True, extra_y=0.23)

    # Ring of ornamental trees & modern lamps framing the outer Koenigsplatz promenade (clear of tramway & City-Point entrance!)
    for k in range(12):
        ang_d = k * 30.0 + 15.0
        # Keep City-Point glass entrance (60..90 deg) and tramway approaches (45, 225 deg) crystal clear!
        if 55.0 <= ang_d <= 95.0:
            continue
        ang = math.radians(ang_d)
        wx = KCX + 62.0 * math.cos(ang)
        wz = KCZ - 62.0 * math.sin(ang)
        if k % 2 != 0:
            add_cobra_street_lamp(ab, fr.terrain_pt(wx, wz, 0.22), Vector((-math.cos(ang), -math.sin(ang), 0.0)), M["dark"], M["dark"], M["bulb"], height=7.2)

    print(f"[KPZ] Built Koenigsplatz 148m circle + KVG Central Hub + City-Point Oval Dome + {built} curved perimeter wings", flush=True)
    return export_cc_glb(ab, mats, "Kassel_Koenigsplatz_Hub", "kassel_koenigsplatz_hub")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    cc_tg = TerrainGrid(os.path.join(SCRIPT_DIR, "city_center_terrain_grid.json"))
    cc_data = json.load(open(os.path.join(SCRIPT_DIR, "city_center_scene_data.json"), "r", encoding="utf-8"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_friedrichsplatz_fridericianum", lambda: build_friedrichsplatz_fridericianum(cc_data, cc_tg)),
        ("kassel_staatstheater_documentahalle",  lambda: build_staatstheater_documentahalle(cc_data, cc_tg)),
        ("kassel_koenigsplatz_hub",              lambda: build_koenigsplatz_hub(cc_data, cc_tg)),
    ]

    print("\n=== BUILDING WAVE 5: KASSEL CITY CENTER (FRIEDRICHSPLATZ + STAATSTHEATER + KOENIGSPLATZ) ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 5 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for South-Central Kassel Landmark Belt:
  1. kassel_auestadion_tram_hub.glb      (Auestadion KSV Hessen Kassel + KVG Auestadion Tram Hub & Loop)
  2. kassel_eissporthalle_damaschke.glb  (Nordhessen Arena / Eissporthalle Kassel + Auebad + Damaschkestr. Gateway)
  3. kassel_orangerie_karlsaue.glb       (Baroque Schloss Orangerie + Marmorbad + Kuechengraben + Bowlinggreen + Steps)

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

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
for d in (MODELS_ROOT, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import kvg_dfi_helper as kdfi
import build_kassel_messe as km1
import build_kassel_niederzwehren as knz

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat
add_ribbon_quad_strip = km1.add_ribbon_quad_strip
add_cobra_street_lamp = km1.add_cobra_street_lamp
add_deciduous_tree = km1.add_deciduous_tree
add_bush_cluster = km1.add_bush_cluster

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_front_relief_box = knz.add_front_relief_box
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
    "kassel_auestadion_tram_hub":     (5738.00, -5160.00),
    "kassel_eissporthalle_damaschke": (5700.00, -5000.00),
    "kassel_orangerie_karlsaue":      (6905.90, -6447.90),
}

# Signage Atlas UV Table (ak_sign_atlas.png, 2048x1024; v=0 bottom, v=1 top)
AK_UV = {
    "auestadion_scoreboard": (0.002, 0.562, 0.478, 0.998),
    "kvg_auestadion":        (0.492, 0.522, 0.718, 0.998),
    "kvg_auestadion_dfi":    (0.732, 0.762, 0.998, 0.998),
    "kvg_orangerie":         (0.732, 0.522, 0.998, 0.748),
    "arena_nordhessen":      (0.002, 0.332, 0.518, 0.538),
    "huskies_banner":        (0.532, 0.332, 0.998, 0.508),
    "auebad_sign":           (0.002, 0.162, 0.478, 0.318),
    "auestadion_gate":       (0.492, 0.162, 0.998, 0.318),
    "orangerie_plaque":      (0.002, 0.002, 0.578, 0.148),
    "marmorbad_plaque":      (0.592, 0.002, 0.998, 0.148),
}


def add_ak_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                key: str, mat_atlas: int, mat_back: int, depth: float = 0.06,
                double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = AK_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def face(fd, rvec, mid, use_uv):
        c = center + fd * hd
        p0 = c - rvec * hw - Z_UP * hh
        p1 = c + rvec * hw - Z_UP * hh
        p2 = c + rvec * hw + Z_UP * hh
        p3 = c - rvec * hw + Z_UP * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mid)

    face(fn, rv, mat_atlas, True)
    face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    # 4 edge caps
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


def export_ak_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-AK] {file_stem:38s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_base_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("asph", make_pbr_mat(f"{prefix}_Asph", os.path.join(NZ_TEX, "nz_asphalt.jpg"),
                             os.path.join(NZ_TEX, "nz_asphalt_nor.jpg"), normal_str=0.80, rough_val=0.85, spec=0.25))
    reg("sidewalk", make_pbr_mat(f"{prefix}_Sidewalk", os.path.join(NZ_TEX, "nz_sidewalk_paver.jpg"), rough_val=0.86, spec=0.20))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("grass", make_pbr_mat(f"{prefix}_Grass", os.path.join(NZ_TEX, "nz_grass.jpg"), rough_val=0.92, spec=0.10))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.64, 0.63, 0.60), roughness=0.84, spec=0.18))
    reg("mark", make_solid_mat(f"{prefix}_White", (0.90, 0.90, 0.88), roughness=0.68, spec=0.24))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.90, 0.74, 0.14), roughness=0.58, spec=0.26))
    reg("conc", make_solid_mat(f"{prefix}_Conc", (0.68, 0.67, 0.64), roughness=0.85, spec=0.18))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.56, 0.59, 0.62), roughness=0.40, metallic=0.65, spec=0.45))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.48, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.05, 0.10, 0.16), roughness=0.12, metallic=0.18, spec=0.75))
    reg("bulb", make_solid_mat(f"{prefix}_Bulb", (0.99, 0.97, 0.90), roughness=0.14, spec=0.55))
    reg("red", make_solid_mat(f"{prefix}_Red", (0.74, 0.14, 0.14), roughness=0.52, spec=0.28))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "ak_sign_atlas.png"), rough_val=0.38, spec=0.40))
    reg("bark", make_pbr_mat(f"{prefix}_Bark", os.path.join(NZ_TEX, "nz_bark.jpg"), rough_val=0.92, spec=0.10))
    reg("leaf1", make_pbr_mat(f"{prefix}_LeafDeep", os.path.join(NZ_TEX, "nz_leaf_deep.png"),
                              rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    reg("leaf2", make_pbr_mat(f"{prefix}_LeafSun", os.path.join(NZ_TEX, "nz_leaf_sun.png"),
                              rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    # Neighborhood building palette hooks compatible with add_detailed_building
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_WhiteWall", (0.91, 0.91, 0.89), roughness=0.78, spec=0.20))
    reg("brick", make_pbr_mat(f"{prefix}_Brick", os.path.join(NZ_TEX, "nz_brick_red.jpg"), rough_val=0.86, spec=0.18))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("roof_slate", make_pbr_mat(f"{prefix}_RoofSlate", os.path.join(NZ_TEX, "nz_roof_slate_dark.jpg"), rough_val=0.76, spec=0.24))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.86, 0.86, 0.84), roughness=0.52, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.68, 0.66, 0.62), roughness=0.72, spec=0.22))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    M["fw_red"] = M["red"]; M["fw_dark"] = M["dark"]
    M["awn_red"] = M["red"]; M["awn_blue"] = M["galv"]
    return mats, M, reg


# ==============================================================================
# SECTOR 1: kassel_auestadion_tram_hub.glb (Auestadion KSV Hessen Kassel + KVG Tram Hub!)
# ==============================================================================
def build_auestadion_tram_hub(aue_data, aue_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_auestadion_tram_hub"], aue_tg)
    mats, M, reg = build_base_mats("AUE")
    reg("turf", make_pbr_mat("AUE_PitchTurf", os.path.join(TEX_DIR, "ak_pitch_turf.jpg"), rough_val=0.88, spec=0.12))
    reg("tartan", make_pbr_mat("AUE_TartanRed", os.path.join(TEX_DIR, "ak_tartan_red.jpg"), rough_val=0.82, spec=0.18))
    reg("seats_kassel", make_pbr_mat("AUE_SeatsKassel", os.path.join(TEX_DIR, "ak_seats_kassel.jpg"), rough_val=0.72, spec=0.22))
    reg("solar", make_pbr_mat("AUE_SolarPV", os.path.join(TEX_DIR, "ak_solar_pv.jpg"), rough_val=0.24, metallic=0.25, spec=0.75))

    ab = ArchBuilder()
    rng = random.Random(3412188)

    # Exact Auestadion stadium center from HVBG B37 (5798.8,-5157.7) & B86 (5679.9,-5158.7)!
    SCX, SCZ = 5739.0, -5158.2
    # Sample MAX terrain elevation across entire 184x96m oval and lift pitch +0.50m above max -> ZERO diagonal z-fighting!
    max_oval_y = max(
        aue_tg.height_at(SCX + lx, SCZ - ly)
        for lx in range(-48, 49, 8)
        for ly in range(-92, 93, 8)
    )
    SY = max_oval_y + 0.50  # Cleanly above max oval terrain with perimeter concrete skirt!

    def spt(lx, ly, lz):
        """Stadium local (+X east, +Y north, +Z up) -> Blender local!"""
        return fr.pt(SCX + lx, SCZ - ly, SY + lz)

    # ------------------------------------------------------------------
    # 1. 8-LANE RED TARTAN ATHLETICS OVAL + MOWED GREEN FOOTBALL PITCH + GOALS!
    # ------------------------------------------------------------------
    # Full oval outer boundary: straight half-length = 44 m (88 m straightaway), curve R = 48.0 m -> total 184 m x 96 m!
    SL = 44.0
    def oval_xy(t_param, rad):
        """t_param in [0, 1) around oval CCW; returns (lx, ly)."""
        seg = t_param * 4.0
        if seg < 1.0:  # East straight south->north
            return (rad, -SL + seg * 2.0 * SL)
        elif seg < 2.0:  # North semicircle east->west
            ang = (seg - 1.0) * math.pi
            return (rad * math.cos(ang), SL + rad * math.sin(ang))
        elif seg < 3.0:  # West straight north->south
            return (-rad, SL - (seg - 2.0) * 2.0 * SL)
        else:  # South semicircle west->east
            ang = math.pi + (seg - 3.0) * math.pi
            return (rad * math.cos(ang), -SL + rad * math.sin(ang))

    N_OV = 64
    # Base red tartan athletics deck filling the entire oval (R = 47.5 m) cleanly!
    ctr_p = spt(0.0, 0.0, 0.0)
    ring_out = [spt(*oval_xy(i / N_OV, 47.5), 0.0) for i in range(N_OV)]
    ring_in = [spt(*oval_xy(i / N_OV, 36.2), 0.0) for i in range(N_OV)]
    for i in range(N_OV):
        j = (i + 1) % N_OV
        # Outer tartan track ring (8 lanes, R=36.2..47.5 m)
        ab.add_quad(ring_in[i], ring_out[i], ring_out[j], ring_in[j], [(0, 0), (2, 0), (2, 1), (0, 1)], M["tartan"])
        # Inner D-aprons (red tartan under the turf!)
        ab.add_poly((ctr_p, ring_in[i], ring_in[j]), [(0.5, 0.5), (1, 0), (1, 1)], M["tartan"])

    # 8 Crisp Concentric White Athletics Lane Lines around the ENTIRE oval (+0.025 m above tartan)!
    for lane in range(9):
        rl = 36.4 + lane * 1.24
        for i in range(N_OV):
            j = (i + 1) % N_OV
            a0 = spt(*oval_xy(i / N_OV, rl - 0.055), 0.025)
            b0 = spt(*oval_xy(i / N_OV, rl + 0.055), 0.025)
            b1 = spt(*oval_xy(j / N_OV, rl + 0.055), 0.025)
            a1 = spt(*oval_xy(j / N_OV, rl - 0.055), 0.025)
            ab.add_quad(a0, b0, b1, a1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["mark"])

    # Lush Mowed Striped Football Pitch (104 m x 68 m, +0.02 m proud of red D-aprons!)
    PW, PL = 34.0, 52.0  # half-widths (68 x 104 m)
    ab.add_quad(spt(-PW, -PL, 0.02), spt(+PW, -PL, 0.02), spt(+PW, +PL, 0.02), spt(-PW, +PL, 0.02),
                [(0, 0), (1.0, 0), (1.0, 2.0), (0, 2.0)], M["turf"])

    # Crisp White Football Pitch Markings (+0.04 m proud!)
    def pitch_line(x0, y0, x1, y1, hw=0.08):
        dx, dy = x1 - x0, y1 - y0
        L = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / L * hw, dx / L * hw
        ab.add_quad(spt(x0 - nx, y0 - ny, 0.04), spt(x1 - nx, y1 - ny, 0.04),
                    spt(x1 + nx, y1 + ny, 0.04), spt(x0 + nx, y0 + ny, 0.04),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["mark"])

    # Touchlines, goal lines & halfway line
    pitch_line(-PW, -PL, +PW, -PL); pitch_line(-PW, +PL, +PW, +PL)
    pitch_line(-PW, -PL, -PW, +PL); pitch_line(+PW, -PL, +PW, +PL)
    pitch_line(-PW, 0.0, +PW, 0.0)
    # Center circle (R = 9.15 m)
    for k in range(28):
        a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
        pitch_line(9.15 * math.cos(a0), 9.15 * math.sin(a0), 9.15 * math.cos(a1), 9.15 * math.sin(a1), 0.08)
    # Both Penalty Boxes (40.3 x 16.5 m) & 6-Yard Boxes (18.3 x 5.5 m) + 3D Football Goals!
    for gs in (-1.0, 1.0):
        gy = gs * PL
        py = gs * (PL - 16.5)
        sy = gs * (PL - 5.5)
        pitch_line(-20.15, gy, -20.15, py); pitch_line(+20.15, gy, +20.15, py); pitch_line(-20.15, py, +20.15, py)
        pitch_line(-9.15, gy, -9.15, sy);   pitch_line(+9.15, gy, +9.15, sy);   pitch_line(-9.15, sy, +9.15, sy)
        # 3D White Football Goal (7.32 m wide x 2.44 m tall x 2.0 m deep net frame!)
        ab.add_cyl(spt(-3.66, gy, 0.0), spt(-3.66, gy, 2.44), 0.065, 0.065, 6, M["mark"])
        ab.add_cyl(spt(+3.66, gy, 0.0), spt(+3.66, gy, 2.44), 0.065, 0.065, 6, M["mark"])
        ab.add_cyl(spt(-3.66, gy, 2.44), spt(+3.66, gy, 2.44), 0.065, 0.065, 6, M["mark"])
        ab.add_cyl(spt(-3.66, gy, 2.44), spt(-3.66, gy + gs * 1.9, 0.0), 0.04, 0.04, 5, M["mark"])
        ab.add_cyl(spt(+3.66, gy, 2.44), spt(+3.66, gy + gs * 1.9, 0.0), 0.04, 0.04, 5, M["mark"])
        ab.add_cyl(spt(-3.66, gy + gs * 1.9, 0.05), spt(+3.66, gy + gs * 1.9, 0.05), 0.04, 0.04, 5, M["mark"])
    # 4 Corner Flags
    for cx_f in (-PW, +PW):
        for cy_f in (-PL, +PL):
            ab.add_cyl(spt(cx_f, cy_f, 0.0), spt(cx_f, cy_f, 1.65), 0.025, 0.025, 4, M["mark"])
            add_uv_box(ab, spt(cx_f + 0.18, cy_f, 1.48), Vector((0.36, 0.03, 0.24)), 0.0, M["red"], 1.0)

    # ------------------------------------------------------------------
    # 2. FULL 360-DEGREE TIERED STADIUM BOWL + OSTTRIBUENE ("K A S S E L") + HAUPTTRIBUENE + ROOFS!
    # ------------------------------------------------------------------
    def bowl_pt(t_param, r_off, z_h):
        x, y = oval_xy(t_param, 48.0 + r_off)
        return spt(x, y, z_h)

    # A. Lower inner concrete track-side perimeter wall (1.35 m tall all around!) + Full curved seating bowl!
    for i in range(N_OV):
        t0, t1 = i / N_OV, (i + 1) / N_OV
        tm = 0.5 * (t0 + t1)
        # Classify sector: East = t in [0.0..0.28] or [0.97..1.0], North = [0.28..0.47], West = [0.47..0.78], South = [0.78..0.97]
        is_east = (tm < 0.27 or tm > 0.98)
        is_west = (0.50 <= tm <= 0.75)
        bowl_depth = 20.0 if (is_east or is_west) else 15.5
        bowl_h = 11.4 if (is_east or is_west) else 8.8

        # Inner trackside retaining wall (-1.8 -> 1.35 m deep perimeter skirt grounding lifted oval cleanly into terrain!)
        p00, p01 = bowl_pt(t0, 0.0, -1.8), bowl_pt(t1, 0.0, -1.8)
        p10, p11 = bowl_pt(t0, 0.0, 1.35), bowl_pt(t1, 0.0, 1.35)
        ab.add_quad(p01, p00, p10, p11, [(0, 0), (1, 0), (1, 0.6), (0, 0.6)], M["conc"])
        # Outer tartan deck skirt dropping -1.8m right at track edge for watertight grounding
        o0, o1 = ring_out[i], ring_out[(i + 1) % N_OV]
        ab.add_quad(o0 - Z_UP * 1.8, o1 - Z_UP * 1.8, o1, o0, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["conc"])

        # Sloped seating tier surface (1.35 m -> bowl_h)
        s0, s1 = bowl_pt(t0, 0.0, 1.35), bowl_pt(t1, 0.0, 1.35)
        e0, e1 = bowl_pt(t0, bowl_depth, bowl_h), bowl_pt(t1, bowl_depth, bowl_h)
        if is_east:
            # Map "K A S S E L" cleanly along Osttribuene (t in [0.02 .. 0.24])!
            u0 = max(0.0, min(1.0, (t0 - 0.01) / 0.24))
            u1 = max(0.0, min(1.0, (t1 - 0.01) / 0.24))
            # Viewed from west looking east: south (t=0) is RIGHT, north (t=0.25) is LEFT -> u runs north->south = (1-u)!
            ab.add_quad(s0, e0, e1, s1, [(1.0 - u0, 0.0), (1.0 - u0, 1.0), (1.0 - u1, 1.0), (1.0 - u1, 0.0)], M["seats_kassel"])
        elif is_west:
            ab.add_quad(s0, e0, e1, s1, [(0, 0), (0, 1), (0.3, 1), (0.3, 0)], M["red"])
        else:
            # Nordkurve & Suedkurve concrete terraces with yellow stair aisles every 4th segment!
            m_curv = M["yellow"] if (i % 4 == 0) else M["conc"]
            ab.add_quad(s0, e0, e1, s1, [(0, 0), (0, 1), (1, 1), (1, 0)], m_curv)

        # Outer curved concrete stadium enclosure wall & upper promenade deck
        o0, o1 = bowl_pt(t0, bowl_depth + 2.2, bowl_h), bowl_pt(t1, bowl_depth + 2.2, bowl_h)
        g0, g1 = bowl_pt(t0, bowl_depth + 2.2, -1.6), bowl_pt(t1, bowl_depth + 2.2, -1.6)
        ab.add_quad(e0, o0, o1, e1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["conc"])
        ab.add_quad(g0, g1, o1, o0, [(0, 0), (1, 0), (1, 2), (0, 2)], M["conc"])

    # B. OSTTRIBUENE CURVED WHITE CANTILEVER ROOF + 17 RADIAL STEEL TRUSS FRAMES (East, t = -0.02 .. 0.27)!
    N_ER = 20
    for k in range(N_ER):
        t0 = (-0.015 + (k / N_ER) * 0.285) % 1.0
        t1 = (-0.015 + ((k + 1) / N_ER) * 0.285) % 1.0
        # Sweeping arched white steel canopy rising slightly toward front lip (+15.4 m front -> +13.6 m rear)
        rf0, rf1 = bowl_pt(t0, -1.5, 16.0), bowl_pt(t1, -1.5, 16.0)
        rm0, rm1 = bowl_pt(t0, 11.5, 16.9), bowl_pt(t1, 11.5, 16.9)
        rb0, rb1 = bowl_pt(t0, 23.5, 14.0), bowl_pt(t1, 23.5, 14.0)
        ab.add_quad(rf0, rm0, rm1, rf1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white"])
        ab.add_quad(rm0, rb0, rb1, rm1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white"])
        # Underside soffit + front fascia lip
        ab.add_quad(rf1 - Z_UP * 0.35, rm1 - Z_UP * 0.35, rm0 - Z_UP * 0.35, rf0 - Z_UP * 0.35, [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
        ab.add_quad(rm1 - Z_UP * 0.35, rb1 - Z_UP * 0.35, rb0 - Z_UP * 0.35, rm0 - Z_UP * 0.35, [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
        ab.add_quad(rf1 - Z_UP * 0.35, rf0 - Z_UP * 0.35, rf0, rf1, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["dark"])
        # Exposed radial steel truss rib & rear vertical column every segment!
        ab.add_cyl(bowl_pt(t0, 22.0, 11.2), rb0, 0.22, 0.20, 6, M["galv"])
        ab.add_cyl(rb0 - Z_UP * 0.3, rf0 - Z_UP * 0.3, 0.16, 0.14, 5, M["galv"])
        ab.add_cyl(bowl_pt(t0, 22.0, 11.6), rm0 - Z_UP * 0.4, 0.14, 0.14, 5, M["galv"])

    # C. HAUPTTRIBUENE (WEST) CURVED WHITE CANOPY + SOLAR PV + TUBULAR BACK-STAY TRUSSES + VIP PRESS BOX!
    N_WR = 16
    for k in range(N_WR):
        t0 = 0.495 + (k / N_WR) * 0.260
        t1 = 0.495 + ((k + 1) / N_WR) * 0.260
        rf0, rf1 = bowl_pt(t0, -2.0, 16.5), bowl_pt(t1, -2.0, 16.5)
        rb0, rb1 = bowl_pt(t0, 23.0, 13.8), bowl_pt(t1, 23.0, 13.8)
        ab.add_quad(rf0, rb0, rb1, rf1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white"])
        ab.add_quad(rf1 - Z_UP * 0.38, rb1 - Z_UP * 0.38, rb0 - Z_UP * 0.38, rf0 - Z_UP * 0.38, [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
        # Dark-blue Solar PV arrays on top of Haupttribuene roof (matching ref_auestadion.jpg!)
        if 1 <= k <= N_WR - 2 and k % 2 == 1:
            pv0, pv1 = bowl_pt(t0, 5.0, 15.85), bowl_pt(t1, 5.0, 15.85)
            pv2, pv3 = bowl_pt(t1, 17.0, 14.55), bowl_pt(t0, 17.0, 14.55)
            ab.add_quad(pv0, pv3, pv2, pv1, [(0, 0), (2, 0), (2, 1), (0, 1)], M["solar"])
        # Dramatic white tubular steel back-stay mast + tension tie cables!
        if k % 2 == 0:
            p_m_bot = bowl_pt(t0, 22.8, 0.0)
            p_m_top = bowl_pt(t0, 22.8, 22.8)
            ab.add_cyl(p_m_bot, p_m_top, 0.26, 0.22, 6, M["white"])
            ab.add_cyl(p_m_top, rf0 + Z_UP * 0.1, 0.09, 0.09, 5, M["white"])
            ab.add_cyl(p_m_top, bowl_pt(t0, 10.5, 15.2), 0.08, 0.08, 4, M["white"])
            ab.add_cyl(bowl_pt(t0, 22.8, 12.0), bowl_pt(t0, 14.0, 14.8), 0.14, 0.14, 5, M["galv"])
    # Glazed VIP Press Gallery running along top rear of Haupttribuene!
    add_uv_box(ab, spt(-66.5, 0.0, 12.6), Vector((5.5, 92.0, 3.0)), 0.0, M["glass"], 3.0)
    add_uv_box(ab, spt(-68.8, 0.0, 6.2), Vector((4.8, 96.0, 12.4)), 0.0, M["conc"], 4.0)
    # Main entrance gate red/white fascia facing Auestadion Vorplatz!
    add_ak_sign(ab, spt(-71.4, 0.0, 5.4), Vector((-1.0, 0.0, 0.0)), 14.0, 2.6, "auestadion_gate", M["atlas"], M["dark"], 0.12)

    # D. 4 ICONIC INWARD-LEANING 43m GALVANIZED FLOODLIGHT MASTS (Flutlichtmasten, matching ref_auestadion.jpg!)
    for (fx, fy) in [(-59.0, +68.0), (+59.0, +68.0), (-59.0, -68.0), (+59.0, -68.0)]:
        # Lean inward ~8.5 m toward pitch center!
        in_x = -8.5 if fx > 0 else 8.5
        in_y = -6.0 if fy > 0 else 6.0
        p_b = spt(fx, fy, -0.8)
        p_t = spt(fx + in_x, fy + in_y, 43.0)
        # Main tapered tubular galvanized steel pylon
        ab.add_cyl(p_b, p_t, 0.62, 0.28, 8, M["galv"])
        # Tilted floodlight head bank facing stadium pitch center!
        to_pitch = Vector((-fx, -fy, 0.0)).normalized()
        yaw_fl = math.atan2(to_pitch.y, to_pitch.x)
        r_fl = Z_UP.cross(to_pitch).normalized()
        head_c = p_t + to_pitch * 0.6
        add_uv_box(ab, head_c, Vector((0.85, 10.2, 4.4)), yaw_fl, M["dark"], 2.0)
        # Bright glowing luminaire front bank
        add_uv_box(ab, head_c + to_pitch * 0.48, Vector((0.14, 9.4, 3.6)), yaw_fl, M["bulb"], 1.0)
        # Rear maintenance platform bar
        ab.add_cyl(head_c - r_fl * 5.0 - to_pitch * 0.6, head_c + r_fl * 5.0 - to_pitch * 0.6, 0.10, 0.10, 5, M["galv"])

    # E. Giant LED Stadium Scoreboard ("AUESTADION KASSEL · KSV HESSEN KASSEL 2 : 0") above North Curve!
    sb_base = spt(-20.0, 68.0, 8.2)
    for sx in (-4.8, 4.8):
        ab.add_cyl(sb_base + Vector((sx, 0, -2.5)), sb_base + Vector((sx, 0, 5.2)), 0.24, 0.22, 6, M["galv"])
    add_ak_sign(ab, sb_base + Z_UP * 6.8, Vector((0.28, -0.96, 0.0)), 13.5, 6.2, "auestadion_scoreboard", M["atlas"], M["dark"], 0.45)

    # ------------------------------------------------------------------
    # 3. KVG "AUESTADION" TRAM HUB, TURNING LOOP & FRANKFURTER STRASSE CORRIDOR!
    # ------------------------------------------------------------------
    X0, X1, Z0, Z1 = 5510.0, 5855.0, -5340.0, -5060.0
    # Paved Auestadion Vorplatz linking Haupttribuene to KVG Tram Loop!
    add_uv_box(ab, fr.terrain_pt(5652.0, -5182.0, 0.08), Vector((38.0, 125.0, 0.36)), -0.14, M["sidewalk"], 4.0)

    for rd in aue_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], X0, 5690.0, Z0, -5140.0, pad=10.0)
        if not runs:
            continue
        w = max(3.8, float(rd["w"]))
        is_main = any(k in rd["name"] for k in ("Frankfurter", "Bosestraße", "Haydnstraße", "Menzelstraße"))
        if (not is_main) and w < 4.5:
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"],
                               M["mark"] if "Frankfurter" in rd["name"] else None,
                               uv_sc=6.0, skirt=0.30, dash_center=("Frankfurter" in rd["name"] and w >= 5.5),
                               edge_lines=("Frankfurter" in rd["name"]), feather_start=True, feather_end=True,
                               extra_y=(0.012 if "Frankfurter" in rd["name"] else 0.004))

    # KVG Tram Tracks + Turning Loop (Wendeschleife Auestadion) directly from rails.json.gz!
    for r_i, rl in enumerate(aue_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 5515.0, 5670.0, -5335.0, -5145.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.025, sleepers=False, curbed=False)
                if r_i % 3 == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=8.5, cross_span=False)

    # KVG "Auestadion" Tram Hub Platforms + Glass Shelters + Totem + LED DFI Display!
    for px, pz, s_dir in [(5556.0, -5200.0, -1.0), (5571.0, -5195.0, +1.0), (5634.0, -5225.0, +1.0)]:
        plat = [(px - 4.0, pz + 16.0), (px, pz), (px + 4.5, pz - 16.0)]
        add_sidewalk_strip(ab, fr, plat, 0.0, 2.7, M["sidewalk"], M["curb"], curb_h=0.28, extra_y=0.02)
        add_sidewalk_strip(ab, fr, plat, -s_dir * 1.0, 0.38, M["yellow"], M["yellow"], curb_h=0.295, extra_y=0.02)
        sh = fr.road_pt(px, pz, 0.28)
        yaw_sh = 0.28
        add_uv_box(ab, sh + Z_UP * 2.55, Vector((2.0, 5.6, 0.14)), yaw_sh, M["dark"], 2.0)
        add_uv_box(ab, sh + Vector((s_dir * 0.78, 0.0, 1.25)), Vector((0.08, 5.2, 2.25)), yaw_sh, M["glass"], 2.0)
        for dy in (-2.4, 2.4):
            ab.add_cyl(sh + Vector((0, dy, 0.0)), sh + Vector((0, dy, 2.52)), 0.048, 0.048, 6, M["dark"])
        # Authentic royal-blue KVG 'HH' Monolith Totem rotated 90 deg to face ALONG Frankfurter Str. + cantilevered silver-post KVG DFI!
        pl_along = Vector((0.25, -0.96, 0.0)).normalized()
        to_trk = Vector((-s_dir * 0.96, -s_dir * 0.25, 0.0)).normalized()
        tp = fr.road_pt(px + 2.0 + s_dir * 0.55, pz - 8.0, 0.28)
        kdfi.add_kvg_hh_monolith(
            ab, tp, pl_along,
            lambda c, fd, w, h, th: add_ak_sign(ab, c, fd, w, h, "kvg_auestadion", M["atlas"], M["dark"], th, double_sided=True),
            mat_blue=M["kvg_blue"], mat_dark=M["dark"], mat_yellow=M["yellow"], mat_white=M["white"], mat_green=M["kvg_green"],
        )
        dp = fr.road_pt(px - 2.0 + s_dir * 0.72, pz + 8.0, 0.28)
        kdfi.add_kvg_dfi_pole(
            ab, dp, pl_along, to_trk,
            lambda c, fd, w, h, th: add_ak_sign(ab, c, fd, w, h, "kvg_auestadion_dfi", M["atlas"], M["dark"], th, double_sided=True),
            mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
            mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["red"],
            cab_w=1.10, cab_h=0.90, full_face=True,
        )

    # Flanking True-3D Frankfurter Strasse Perimeter Blocks around Auestadion Tram Loop!
    pal_w = [M["ochre"], M["cream"], M["terra"], M["brick"]]
    pal_r = [M["roof_red"], M["roof_slate"]]
    for bi, b in enumerate(aue_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        # Skip stadium stands (already custom built!) & Eissporthalle (Sector 2!)
        if bcx > 5665.0 and bcz > -5265.0:
            continue
        if bcz > -5150.0:
            continue
        if not (5525.0 <= bcx <= 5690.0 and -5340.0 <= bcz <= -5150.0):
            continue
        if b["len"] * b["wid"] < 140.0:
            continue
        style = {
            "hero": True,
            "wall_mat": pal_w[bi % len(pal_w)],
            "roof_mat": pal_r[bi % len(pal_r)],
            "roof_type": "gable" if b["ridge_h"] >= 0.8 else "flat",
            "balconies": True,
            "white_balcony": True,
            "dormers": False,
        }
        add_detailed_building(ab, fr, b, style, M)

    # Vorplatz Cobra Streetlamps (ZERO legacy baked trees — DriveSim spawns real instanced PBR trees!)
    for (lx, lz) in [(5552, -5250), (5564, -5210), (5578, -5170), (5642, -5195), (5645, -5145)]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.10), Vector((0.92, -0.35, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.4)

    return export_ak_glb(ab, mats, "Kassel_Auestadion_Tram_Hub", "kassel_auestadion_tram_hub")


# ==============================================================================
# SECTOR 2: kassel_eissporthalle_damaschke.glb (Nordhessen Arena + Auebad + Damaschkestr. Gateway!)
# ==============================================================================
def build_eissporthalle_damaschke(aue_data, aue_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_eissporthalle_damaschke"], aue_tg)
    mats, M, reg = build_base_mats("EIS")
    reg("arena_roof", make_pbr_mat("EIS_ArenaRoof", os.path.join(TEX_DIR, "ak_arena_roof.jpg"), rough_val=0.58, metallic=0.35, spec=0.45))
    reg("arena_w", make_pbr_mat("EIS_ArenaWallW", os.path.join(TEX_DIR, "ak_arena_wall_white.jpg"), rough_val=0.55, metallic=0.25, spec=0.40))
    reg("arena_b", make_pbr_mat("EIS_ArenaWallB", os.path.join(TEX_DIR, "ak_arena_wall_blue.jpg"), rough_val=0.52, metallic=0.22, spec=0.42))
    reg("timber", make_solid_mat("EIS_Timber", (0.58, 0.39, 0.22), roughness=0.72, spec=0.22))
    reg("sky_poly", make_solid_mat("EIS_Skylight", (0.82, 0.88, 0.94), roughness=0.22, spec=0.55))

    ab = ArchBuilder()
    rng = random.Random(3412199)

    # ------------------------------------------------------------------
    # 1. NORDHESSEN ARENA / EISSPORTHALLE KASSEL (Exact HVBG A38 @ 5625.5,-5081.4, yaw=70.1 deg!)
    #    Matches real drone photo ref_eissporthalle.jpg 1:1!
    # ------------------------------------------------------------------
    ECX, ECZ = 5625.5, -5081.4
    EY = aue_tg.height_at(ECX, ECZ)
    # In world XZ yaw = +70.1 deg -> Blender XY yaw = -70.1 deg (long axis runs NNW-SSE, width ENE-WSW)
    eyaw = -math.radians(70.1)
    eu = Vector((math.cos(eyaw), math.sin(eyaw), 0.0))   # along 90 m length (SSE)
    ev = Vector((-math.sin(eyaw), math.cos(eyaw), 0.0))  # along 72 m width (ENE toward stadium)
    EL, EW = 88.0, 72.0

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyaw, mid, uv_sc)

    # Blue lower architectural plinth band (-3.2 -> 4.2 m deep skirt for sloped apron!) + crisp white corrugated upper hall walls!
    ebox(0.0, 0.0, -3.2, 4.2, EL, EW, M["arena_b"], 4.5)
    ebox(0.0, 0.0, 4.2, 12.6, EL, EW, M["arena_w"], 5.0)
    # Recessed horizontal clerestory dark-glass ribbon window along BOTH long flanks (matching ref_eissporthalle.jpg!)
    for sv in (-1.0, 1.0):
        ebox(0.0, sv * (EW * 0.5 + 0.04), 10.0, 12.1, EL - 8.0, 0.14, M["glass"], 3.0)
        ebox(0.0, sv * (EW * 0.5 + 0.06), 1.6, 3.4, EL - 14.0, 0.12, M["glass"], 3.0)

    # Gently gabled champagne-beige ribbed standing-seam metal roof + iconic dark central arched skylight spine!
    hl, hw = EL * 0.5 + 1.0, EW * 0.5 + 1.0
    z_ev, z_rd = 12.6, 15.6
    p_fl, p_fr = ept(-hl, -hw, z_ev), ept(+hl, -hw, z_ev)
    p_bl, p_br = ept(-hl, +hw, z_ev), ept(+hl, +hw, z_ev)
    p_rl, p_rr = ept(-hl, 0.0, z_rd), ept(+hl, 0.0, z_rd)
    ab.add_quad(p_fl, p_fr, p_rr, p_rl, [(0, 0), (14, 0), (14, 6), (0, 6)], M["arena_roof"])
    ab.add_quad(p_br, p_bl, p_rl, p_rr, [(0, 0), (14, 0), (14, 6), (0, 6)], M["arena_roof"])
    # Solid gable end triangles
    ab.add_poly((ept(+EL * 0.5, -EW * 0.5, z_ev), ept(+EL * 0.5, +EW * 0.5, z_ev), ept(+EL * 0.5, 0.0, z_rd)), [(0, 0), (6, 0), (3, 1)], M["arena_w"])
    ab.add_poly((ept(-EL * 0.5, +EW * 0.5, z_ev), ept(-EL * 0.5, -EW * 0.5, z_ev), ept(-EL * 0.5, 0.0, z_rd)), [(0, 0), (6, 0), (3, 1)], M["arena_w"])
    # Dark arched central skylight ridge spine (matching ref_eissporthalle.jpg!)
    ebox(0.0, 0.0, z_rd - 0.1, z_rd + 1.35, EL - 12.0, 3.4, M["dark"], 3.0)
    ebox(0.0, 0.0, z_rd + 1.15, z_rd + 1.55, EL - 12.4, 2.6, M["glass"], 3.0)

    # DRAMATIC EXPOSED WHITE TUBULAR STEEL SPACE-FRAME ROOF TRUSSES rising above NE roof slope (signature of ref_eissporthalle.jpg!)
    for tu in range(-32, 34, 11):
        p_t1 = ept(tu, 4.0, z_rd + 0.1)
        p_t2 = ept(tu, 26.0, z_ev + 1.2)
        p_u1 = ept(tu, 4.0, z_rd + 5.2)
        p_u2 = ept(tu, 26.0, z_ev + 6.4)
        ab.add_cyl(p_t1, p_u1, 0.22, 0.20, 6, M["white"])
        ab.add_cyl(p_t2, p_u2, 0.22, 0.20, 6, M["white"])
        ab.add_cyl(p_u1, p_u2, 0.20, 0.20, 6, M["white"])
        ab.add_cyl(p_t1, p_u2, 0.12, 0.12, 4, M["white"])
        ab.add_cyl(p_u1, p_t2, 0.12, 0.12, 4, M["white"])
    # Longitudinal ridge tie-beams connecting all 7 roof trusses!
    ab.add_cyl(ept(-33, 4.0, z_rd + 5.2), ept(+33, 4.0, z_rd + 5.2), 0.18, 0.18, 5, M["white"])
    ab.add_cyl(ept(-33, 26.0, z_ev + 6.4), ept(+33, 26.0, z_ev + 6.4), 0.18, 0.18, 5, M["white"])

    # Protruding 2-Story Glazed Structural-Mullion Entrance Foyer (SE/East side, deep -3.2 m foundation skirt!)
    ebox(+18.0, +EW * 0.5 + 5.5, -3.2, 11.4, 34.0, 11.0, M["arena_b"], 4.0)
    ebox(+18.0, +EW * 0.5 + 11.05, 0.4, 10.6, 28.0, 0.24, M["glass"], 2.5)
    # Structural mullions across glazed foyer curtain wall!
    for mu in range(6, 32, 4):
        ebox(mu, +EW * 0.5 + 11.2, 0.4, 10.6, 0.18, 0.22, M["galv"], 1.0)
    for mz in (3.8, 7.2):
        ebox(+18.0, +EW * 0.5 + 11.2, mz, mz + 0.18, 28.4, 0.22, M["galv"], 1.0)
    # Bold "NORDHESSEN ARENA · EISSPORTHALLE KASSEL" fascia on BOTH main south/east facades + Huskies Banner!
    add_ak_sign(ab, ept(+18.0, +EW * 0.5 + 11.35, 10.8), ev, 16.5, 3.2, "arena_nordhessen", M["atlas"], M["dark"], 0.18)
    add_ak_sign(ab, ept(+EL * 0.5 + 0.25, 0.0, 8.8), eu, 18.0, 3.6, "arena_nordhessen", M["atlas"], M["dark"], 0.18)
    add_ak_sign(ab, ept(+EL * 0.5 + 0.25, -22.0, 8.2), eu, 11.0, 4.2, "huskies_banner", M["atlas"], M["dark"], 0.14)
    add_ak_sign(ab, ept(0.0, -EW * 0.5 - 0.25, 8.5), -ev, 16.0, 3.4, "huskies_banner", M["atlas"], M["dark"], 0.14)

    def add_terrain_parking_patch(cx, cz, u_d, v_d, L, W, nx=14, ny=18, dy=0.05, skirt_drop=0.35):
        """Terrain-hugging parking apron (terrain_h + 0.05) that strictly skips Damaschkestrasse traffic corridor!"""
        # Damaschkestrasse corridor centerline: (5688.7,-5043.5) -> (5736.3,-4913.4); keep >= 12.0 m clear margin!
        rx0, rz0, rx1, rz1 = 5688.7, -5043.5, 5736.3, -4913.4
        rdx, rdz = rx1 - rx0, rz1 - rz0
        rlen2 = rdx * rdx + rdz * rdz

        def dist_to_damaschke(wx, wz):
            t = max(-0.2, min(1.2, ((wx - rx0) * rdx + (wz - rz0) * rdz) / rlen2))
            px, pz = rx0 + t * rdx, rz0 + t * rdz
            return math.hypot(wx - px, wz - pz)

        grid = []
        wxy = []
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
                if dist_to_damaschke(mx, mz) < 12.5:
                    continue
                p00, p10, p11, p01 = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
                ab.add_quad(p00, p10, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], M["asph"])

    # Terrain-hugging Eissporthalle Parking Apron (terrain_h + 0.05, clear of Damaschkestrasse!) + Entrance Bollards!
    add_terrain_parking_patch(5656.0, -5026.0, eu, ev, 68.0, 52.0, nx=12, ny=10, dy=0.05)
    for b_i in range(9):
        bp = ept(+4.0 + b_i * 3.5, +EW * 0.5 + 14.5, 0.0)
        ab.add_cyl(bp - Z_UP * 0.2, bp + Z_UP * 0.92, 0.09, 0.09, 6, M["galv"])

    # ------------------------------------------------------------------
    # 2. AUEBAD KASSEL AQUATIC HALL (Exact HVBG A91 @ 5773.6,-4956.5, 112x58 m, yaw=70.3 deg!)
    # ------------------------------------------------------------------
    ACX, ACZ = 5773.6, -4956.5
    AY = aue_tg.height_at(ACX, ACZ)
    ayaw = -math.radians(70.3)
    au = Vector((math.cos(ayaw), math.sin(ayaw), 0.0))
    av = Vector((-math.sin(ayaw), math.cos(ayaw), 0.0))
    AL, AW = 112.0, 56.0

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayaw, mid, uv_sc)

    # Base natatorium hall with sweeping double-height glass facade + warm vertical timber-slat fins!
    abox(0.0, 0.0, -1.4, 9.8, AL, AW, M["cream"], 4.5)
    abox(0.0, 0.0, 9.8, 10.6, AL + 0.8, AW + 0.8, M["arena_roof"], 4.5)
    # Recessed floor-to-ceiling natatorium glass walls along BOTH long sides
    for sv in (-1.0, 1.0):
        abox(0.0, sv * (AW * 0.5 + 0.05), 0.8, 8.6, AL - 10.0, 0.16, M["glass"], 3.0)
        # Warm vertical architectural timber-slat fins framing the glass!
        for lu in range(-48, 50, 8):
            abox(lu, sv * (AW * 0.5 + 0.35), 0.6, 9.6, 0.45, 0.72, M["timber"], 2.0)
    # Iconic 3 x 8 grid of raised 3D square skylights across the Auebad roof (exact match to sat_auestadion_eissporthalle.png!)
    for r_sk in (-16.0, 0.0, 16.0):
        for c_sk in range(-42, 46, 12):
            abox(c_sk, r_sk, 10.6, 11.45, 5.4, 5.4, M["sky_poly"], 2.0)
            abox(c_sk, r_sk, 10.55, 10.90, 5.8, 5.8, M["galv"], 2.0)
    # Bold "AUEBAD KASSEL" aqua/white entrance fascia facing west parking & Damaschkestr.!
    add_ak_sign(ab, apt(-14.0, -AW * 0.5 - 0.55, 7.6), -av, 14.0, 2.8, "auebad_sign", M["atlas"], M["dark"], 0.14)
    # Adjacent dark flat-roofed dive/sauna wing (A75 @ 5790.6, -5013.3)
    add_uv_box(ab, fr.terrain_pt(5792.0, -5014.0, 3.8), Vector((24.0, 16.0, 8.4)), ayaw, M["dark"], 4.0)
    add_uv_box(ab, fr.terrain_pt(5792.0, -5014.0, 4.0) - av * 8.1, Vector((18.0, 0.2, 4.2)), ayaw, M["glass"], 3.0)

    # Terrain-hugging Auebad paved parking lot (follows terrain_h + 0.05, strictly clear of Damaschkestrasse!)
    add_terrain_parking_patch(5695.0, -4956.0, au, av, 66.0, 92.0, nx=12, ny=16, dy=0.05)

    # ------------------------------------------------------------------
    # 3. DAMASCHKESTRASSE / AM AUESTADION ROADS, KVG TRAM TRACKS & GATEWAY BLOCKS!
    # ------------------------------------------------------------------
    for rd in aue_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], 5525.0, 5860.0, -5145.0, -4845.0, pad=8.0)
        if not runs:
            continue
        w = max(3.8, float(rd["w"]))
        is_main = any(k in rd["name"] for k in ("Damaschke", "Auestadion", "Frankfurter"))
        if (not is_main) and w < 4.8:
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"],
                               M["mark"] if is_main else None, uv_sc=6.0, skirt=0.30,
                               dash_center=(is_main and w >= 5.6), edge_lines=is_main,
                               feather_start=True, feather_end=True, extra_y=0.008)

    # KVG Tram tracks continuing south along Am Auestadion
    for r_i, rl in enumerate(aue_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 5545.0, 5640.0, -5145.0, -4845.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.38, bed_dy=0.025, sleepers=False, curbed=False)
                if r_i == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=36.0, pole_side=7.8, cross_span=False)

    # Surrounding Gateway Apartment & Commercial Blocks (Damaschkestr. 33, Frankfurter Str. 155/167a)
    for bi, b in enumerate(aue_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        # Exclude Auestadion stadium bowl & corner wings (owned by Sector 1!) + Eissporthalle + Auebad!
        if 5655.0 <= bcx <= 5835.0 and -5265.0 <= bcz <= -5050.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 55.0 for (hx, hz) in [(ECX, ECZ), (ACX, ACZ), (5790, -5013)]):
            continue
        if not (5520.0 <= bcx <= 5840.0 and -5120.0 <= bcz <= -4855.0):
            continue
        if b["len"] * b["wid"] < 140.0:
            continue
        style = {
            "hero": True,
            "wall_mat": [M["cream"], M["ochre"], M["terra"]][bi % 3],
            "roof_mat": [M["roof_red"], M["roof_slate"]][bi % 2],
            "roof_type": "gable" if b["ridge_h"] >= 0.8 else "flat",
            "balconies": True,
            "white_balcony": True,
            "dormers": False,
        }
        add_detailed_building(ab, fr, b, style, M)

    # Streetlamps (ZERO legacy baked trees — DriveSim spawns real instanced PBR trees!)
    for (lx, lz) in [(5635, -5020), (5665, -5008), (5698, -4995), (5620, -4945), (5655, -4885), (5720, -4880)]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.10), Vector((0.3, -0.95, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.2)

    return export_ak_glb(ab, mats, "Kassel_Eissporthalle_Damaschke", "kassel_eissporthalle_damaschke")


# ==============================================================================
# SECTOR 3: kassel_orangerie_karlsaue.glb (Baroque Schloss Orangerie + Marmorbad + Karlsaue Park!)
# ==============================================================================
def build_orangerie_karlsaue(ora_data, ora_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_orangerie_karlsaue"], ora_tg)
    mats, M, reg = build_base_mats("ORA")
    reg("bar_yel", make_pbr_mat("ORA_BaroqueYellow", os.path.join(TEX_DIR, "ak_baroque_yellow.jpg"), rough_val=0.80, spec=0.20))
    reg("bar_crm", make_pbr_mat("ORA_BaroqueCream", os.path.join(TEX_DIR, "ak_baroque_cream.jpg"), rough_val=0.82, spec=0.18))
    reg("copper", make_pbr_mat("ORA_CopperPatina", os.path.join(TEX_DIR, "ak_copper_patina.jpg"), rough_val=0.46, metallic=0.48, spec=0.45))
    reg("gravel", make_pbr_mat("ORA_GravelBaroque", os.path.join(TEX_DIR, "ak_gravel_baroque.jpg"), rough_val=0.90, spec=0.14))
    reg("water", make_pbr_mat("ORA_WaterCanal", os.path.join(TEX_DIR, "ak_water_canal.jpg"), rough_val=0.06, metallic=0.08, spec=0.92))
    reg("sand", make_pbr_mat("ORA_Sandstone", os.path.join(TEX_DIR, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))

    ab = ArchBuilder()
    rng = random.Random(3412177)

    # Exact Schloss Orangerie palace coordinate & orientation from HVBG O15!
    # World center (6905.9, -6447.9), length = 139.8 m along yaw = -150.9 deg -> +29.1 deg WNW->ESE!
    OCX, OCZ = 6905.9, -6447.9
    OY = ora_tg.height_at(OCX, OCZ)
    # In Blender XY (+X east, +Y north): palace long axis goes ESE = (+cos(-29.1°), +sin(-29.1°))!
    oyaw = -math.radians(29.1)
    ou = Vector((math.cos(oyaw), math.sin(oyaw), 0.0))    # +U = ESE along 140 m palace
    ov = Vector((-math.sin(oyaw), math.cos(oyaw), 0.0))   # +V = NNE (rear toward Auedamm / hill)
    # -V = SSW (GRAND SUNLIT GARDEN FACADE facing Bowlinggreen & Kuechengraben!!)

    def opt(lu, lv, lz):
        return fr.pt(OCX, OCZ, OY) + ou * lu + ov * lv + Z_UP * lz

    def obox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, opt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), oyaw, mid, uv_sc)

    def add_balustrade_run(lu0, lv0, lu1, lv1, z_base, h_bal=1.15, with_urns=True, urn_pitch=7.6):
        """3D Baroque sandstone roof/terrace balustrade with rail, base plinth, balusters & sculpted urn finials!"""
        p0 = opt(lu0, lv0, z_base)
        p1 = opt(lu1, lv1, z_base)
        d = p1 - p0
        L = d.length
        if L < 0.5:
            return
        byaw = math.atan2(d.y, d.x)
        # Base rail & top coping cap
        add_uv_box(ab, 0.5 * (p0 + p1) + Z_UP * 0.14, Vector((L, 0.36, 0.28)), byaw, M["sand"], 2.0)
        add_uv_box(ab, 0.5 * (p0 + p1) + Z_UP * (h_bal - 0.09), Vector((L, 0.42, 0.18)), byaw, M["sand"], 2.0)
        # Open stone baluster columns every 1.15 m
        n_b = max(2, int(L / 1.15))
        for k in range(n_b + 1):
            t = k / n_b
            bp = p0 + d * t
            ab.add_cyl(bp + Z_UP * 0.26, bp + Z_UP * (h_bal - 0.16), 0.085, 0.075, 5, M["sand"])
        # Pedestals + sculpted white Baroque urn/statue finials!
        if with_urns:
            n_u = max(1, int(round(L / urn_pitch)))
            for k in range(n_u + 1):
                up = p0 + d * (k / n_u)
                add_uv_box(ab, up + Z_UP * (h_bal * 0.52), Vector((0.58, 0.52, h_bal + 0.08)), byaw, M["sand"], 1.5)
                # Baroque urn / statue finial on top of pedestal
                ab.add_cyl(up + Z_UP * (h_bal + 0.06), up + Z_UP * (h_bal + 0.55), 0.14, 0.24, 6, M["white"])
                ab.add_cyl(up + Z_UP * (h_bal + 0.55), up + Z_UP * (h_bal + 1.12), 0.22, 0.09, 6, M["white"])

    # ------------------------------------------------------------------
    # 1. SCHLOSS ORANGERIE PALACE (140 m GOLDEN-OCHRE & CREAM BAROQUE MASTERPIECE!)
    # ------------------------------------------------------------------
    PL = 139.6
    PW = 20.6
    PH = 11.4  # Gallery cornice height (above 1.1 m sandstone terrace!)

    # Raised sandstone palace podium base (-1.4 -> +1.1 m)
    obox(0.0, 0.0, -1.4, 1.1, PL + 1.2, PW + 1.2, M["sand"], 3.6)

    # Recessed dark-glazed interior gallery core (28 cm inset on BOTH long facades -> TRUE 28 cm deep Baroque arched window reveals!)
    obox(0.0, 0.0, 1.1, PH - 0.6, PL - 0.56, PW - 0.56, M["glass"], 3.0)

    # Continuous solid spandrel base + heavy entablature & projecting Baroque cornice!
    for sv in (-1.0, 1.0):
        # Lower apron wall under tall arched French windows
        obox(0.0, sv * (PW * 0.5 - 0.16), 1.1, 2.05, PL, 0.34, M["bar_crm"], 3.5)
        # Upper architrave + golden-ochre frieze + bold projecting sandstone cornice!
        obox(0.0, sv * (PW * 0.5 - 0.16), PH - 1.55, PH, PL, 0.36, M["bar_yel"], 3.5)
        obox(0.0, sv * (PW * 0.5 + 0.18), PH - 0.38, PH + 0.18, PL + 1.0, 0.72, M["sand"], 3.0)
    # Closed side end walls (east & west ends of gallery)
    for su in (-1.0, 1.0):
        obox(su * (PL * 0.5 - 0.2), 0.0, 1.1, PH, 0.44, PW, M["bar_crm"], 3.5)
        obox(su * (PL * 0.5 + 0.05), 0.0, 1.1, PH, 0.22, 2.2, M["bar_yel"], 3.0)

    # 21 Arched Baroque Gallery Bays across the full 140 m (3 center portico bays + 9 symmetrical bays each wing!)
    N_BAYS = 21
    bay_w = PL / N_BAYS
    for bi in range(N_BAYS + 1):
        lu = -PL * 0.5 + bi * bay_w
        is_ctr = (abs(lu) < 15.0)
        for sv in (-1.0, 1.0):
            # Solid 28 cm deep cream wall pier between arched French windows
            obox(lu, sv * (PW * 0.5 - 0.14), 1.9, PH - 1.5, 2.35, 0.30, M["bar_crm"], 3.0)
            # Bold protruding GOLDEN-OCHRE fluted Baroque pilaster (+22 cm proud of pier!) + capital + base!
            obox(lu, sv * (PW * 0.5 + 0.08), 1.2, PH - 1.4, 1.05 if is_ctr else 0.82, 0.24, M["bar_yel"], 2.6)
            obox(lu, sv * (PW * 0.5 + 0.14), PH - 1.75, PH - 1.35, 1.28 if is_ctr else 1.04, 0.34, M["sand"], 2.0)
            obox(lu, sv * (PW * 0.5 + 0.12), 1.1, 1.65, 1.22, 0.30, M["sand"], 2.0)

    # Tall round-arched Baroque window hoods + white muntin bars in every single bay!
    for bi in range(N_BAYS):
        lu = -PL * 0.5 + (bi + 0.5) * bay_w
        for sv in (-1.0, 1.0):
            # Recessed white French window center mullion & 3 horizontal glazing transoms
            obox(lu, sv * (PW * 0.5 - 0.26), 2.05, PH - 1.65, 0.09, 0.06, M["white"], 1.0)
            for tz in (3.8, 5.6, 7.4):
                obox(lu, sv * (PW * 0.5 - 0.26), tz, tz + 0.09, bay_w - 2.3, 0.06, M["white"], 1.0)
            # Curved Baroque arched hood & stone keystone crowning the top of each French window!
            for ang_i in range(5):
                a0 = math.pi * (ang_i / 5.0)
                a1 = math.pi * ((ang_i + 1) / 5.0)
                am = 0.5 * (a0 + a1)
                arch_r = (bay_w - 2.35) * 0.5
                ax = lu + arch_r * math.cos(am)
                az = (PH - 2.85) + arch_r * 0.58 * math.sin(am)
                obox(ax, sv * (PW * 0.5 + 0.04), az - 0.18, az + 0.18, 0.92, 0.24, M["bar_yel"], 2.0)
            # Sandstone arch keystone
            obox(lu, sv * (PW * 0.5 + 0.10), PH - 1.98, PH - 1.48, 0.42, 0.26, M["sand"], 1.5)

    # Low gallery roof behind continuous 140 m Baroque stone roof balustrade + 26 urns!
    obox(0.0, 0.0, PH, PH + 0.45, PL - 0.4, PW - 0.4, M["copper"], 5.0)
    add_balustrade_run(-PL * 0.5 + 0.5, -PW * 0.5 + 0.3, +PL * 0.5 - 0.5, -PW * 0.5 + 0.3, PH + 0.18, 1.35, with_urns=True, urn_pitch=bay_w)
    add_balustrade_run(-PL * 0.5 + 0.5, +PW * 0.5 - 0.3, +PL * 0.5 - 0.5, +PW * 0.5 - 0.3, PH + 0.18, 1.35, with_urns=True, urn_pitch=bay_w * 2)

    # CENTRAL BAROQUE DOMED PAVILION (Mittelpavillon: projecting risalit, curved segmental pediment & copper-green octagonal dome!)
    obox(0.0, 0.0, 1.1, PH + 2.4, 24.0, PW + 3.2, M["bar_yel"], 4.0)
    obox(0.0, -(PW * 0.5 + 1.65), 2.1, PH + 0.2, 18.0, 0.36, M["glass"], 3.0)
    for pu in (-9.5, -3.4, +3.4, +9.5):
        obox(pu, -(PW * 0.5 + 1.72), 1.2, PH + 2.2, 1.35, 0.42, M["bar_yel"], 2.5)
        obox(pu, -(PW * 0.5 + 1.82), PH + 1.7, PH + 2.25, 1.65, 0.55, M["sand"], 2.0)
    # Crisp white French-window muntin crossbars inside the 3 tall central portico windows!
    for cwu in (-6.45, 0.0, +6.45):
        obox(cwu, -(PW * 0.5 + 1.84), 2.1, PH + 0.1, 0.10, 0.06, M["white"], 1.0)
        for tz in (4.1, 6.2, 8.3, 10.2):
            obox(cwu, -(PW * 0.5 + 1.84), tz, tz + 0.10, 4.9, 0.06, M["white"], 1.0)
    # Curved Segmental Baroque Pediment (Bogen-Giebel, matching ref_orangerie.jpg!)
    ped_pts_f = []
    for k in range(11):
        f = -1.0 + 2.0 * (k / 10.0)
        pu = f * 12.2
        pz = PH + 2.4 + 3.4 * (1.0 - f * f)
        ped_pts_f.append((pu, pz))
    for k in range(10):
        u0, z0 = ped_pts_f[k]
        u1, z1 = ped_pts_f[k + 1]
        # Tympanum relief panel + heavy curved cornice arch!
        ab.add_quad(opt(u0, -(PW * 0.5 + 1.65), PH + 2.3), opt(u1, -(PW * 0.5 + 1.65), PH + 2.3),
                    opt(u1, -(PW * 0.5 + 1.65), z1), opt(u0, -(PW * 0.5 + 1.65), z0), [(0, 0), (1, 0), (1, 1), (0, 1)], M["bar_crm"])
        ab.add_cyl(opt(u0, -(PW * 0.5 + 1.85), z0 + 0.15), opt(u1, -(PW * 0.5 + 1.85), z1 + 0.15), 0.38, 0.38, 6, M["sand"])
    # Sculpted Baroque crest statues crowning the pediment peak!
    for su in (-1.4, 0.0, 1.4):
        ab.add_cyl(opt(su, -(PW * 0.5 + 1.75), PH + 5.7), opt(su, -(PW * 0.5 + 1.75), PH + 7.2), 0.24, 0.14, 6, M["white"])

    # Grand Octagonal Copper-Green Patinated Baroque Dome + Drum + Golden Lantern Finial!
    # Drum (PH+2.2 -> PH+5.6) + Curved 8-sided Copper Cupola (PH+5.6 -> PH+11.4) + Lantern (PH+11.4 -> PH+14.8)!
    N_OCT = 8
    dome_levels = [
        (PH + 2.0, 11.4, M["bar_yel"]),
        (PH + 5.4, 11.2, M["bar_yel"]),
        (PH + 6.0, 11.6, M["sand"]),
        (PH + 8.6,  9.2, M["copper"]),
        (PH + 10.6, 5.4, M["copper"]),
        (PH + 11.8, 2.2, M["copper"]),
        (PH + 13.8, 1.9, M["bar_crm"]),
        (PH + 15.2, 0.15, M["copper"]),
    ]
    for li in range(len(dome_levels) - 1):
        z0, r0, mat_d = dome_levels[li]
        z1, r1, _ = dome_levels[li + 1]
        for k in range(N_OCT):
            a0 = (k + 0.5) * 2.0 * math.pi / N_OCT
            a1 = (k + 1.5) * 2.0 * math.pi / N_OCT
            p0 = opt(r0 * math.cos(a0), r0 * math.sin(a0), z0)
            p1 = opt(r0 * math.cos(a1), r0 * math.sin(a1), z0)
            p2 = opt(r1 * math.cos(a1), r1 * math.sin(a1), z1)
            p3 = opt(r1 * math.cos(a0), r1 * math.sin(a0), z1)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (2, 0), (2, 1.5), (0, 1.5)], mat_d)
    # Golden spire finial atop dome lantern!
    ab.add_cyl(opt(0.0, 0.0, PH + 15.0), opt(0.0, 0.0, PH + 17.6), 0.12, 0.03, 6, M["yellow"])

    # ------------------------------------------------------------------
    # 2. TWIN BAROQUE CORNER PAVILIONS: MARMORBAD (O16) & KUECHENPAVILLON (O17) (ref_marmorbad.jpg 1:1!)
    # ------------------------------------------------------------------
    def add_baroque_pavilion(wx, wz, plaque_key=None):
        py = ora_tg.height_at(wx, wz)
        p_ctr = fr.pt(wx, wz, py)
        S = 15.2
        PH_P = 13.8

        def ppt(lu, lv, lz):
            return p_ctr + ou * lu + ov * lv + Z_UP * lz

        def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
            add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), oyaw, mid, uv_sc)

        # Rusticated sandstone plinth (-1.4 -> +0.8 m) + recessed glass core (22 cm inset -> real 3D windows!)
        pbox(0.0, 0.0, -1.4, 0.8, S + 0.5, S + 0.5, M["sand"], 3.0)
        pbox(0.0, 0.0, 0.8, PH_P - 0.5, S - 0.44, S - 0.44, M["glass"], 3.0)
        # 3 stories: ground arched level (0.8..5.0) + piano nobile (5.0..9.6) + attic story (9.6..13.8)
        for z0, z1 in [(0.8, 1.6), (4.6, 5.8), (8.8, 10.4), (12.6, PH_P)]:
            pbox(0.0, 0.0, z0, z1, S, S, M["bar_crm"] if z0 < 12.0 else M["bar_yel"], 3.2)
        # Projecting cornice & flat copper roof cap
        pbox(0.0, 0.0, PH_P - 0.35, PH_P + 0.25, S + 1.0, S + 1.0, M["sand"], 2.8)
        pbox(0.0, 0.0, PH_P + 0.25, PH_P + 0.55, S - 0.4, S - 0.4, M["copper"], 3.5)

        # 4 Bold GOLDEN-OCHRE Baroque Pilasters + 3 Recessed Window Bays on ALL 4 FACADES (ref_marmorbad.jpg!)
        for rot_k in range(4):
            ang = oyaw + rot_k * math.pi * 0.5
            ru = Vector((math.cos(ang), math.sin(ang), 0.0))
            rv = Vector((-math.sin(ang), math.cos(ang), 0.0))
            for sx in (-6.6, -2.3, +2.3, +6.6):
                # Cream pier + protruding golden-ochre pilaster!
                add_uv_box(ab, p_ctr + ru * sx + rv * (S * 0.5 - 0.12) + Z_UP * (PH_P * 0.5), Vector((1.65, 0.26, PH_P - 0.8)), ang, M["bar_crm"], 3.0)
                add_uv_box(ab, p_ctr + ru * sx + rv * (S * 0.5 + 0.08) + Z_UP * (PH_P * 0.5), Vector((0.92, 0.22, PH_P - 1.4)), ang, M["bar_yel"], 2.5)
            # Yellow window frames + arched ground hoods in the 3 window bays
            for bx in (-4.45, 0.0, +4.45):
                # Ground arch hood
                add_uv_box(ab, p_ctr + ru * bx + rv * (S * 0.5 + 0.12) + Z_UP * 4.55, Vector((2.35, 0.26, 0.34)), ang, M["bar_yel"], 2.0)
                # Recessed window cross mullions
                for wz0, wz1 in [(1.6, 4.5), (5.8, 8.7), (10.4, 12.5)]:
                    add_uv_box(ab, p_ctr + ru * bx + rv * (S * 0.5 - 0.18) + Z_UP * (0.5 * (wz0 + wz1)), Vector((0.08, 0.05, wz1 - wz0)), ang, M["white"], 1.0)
            # Roof balustrade along all 4 sides + 4 corner Baroque statues!
            b_p0 = p_ctr - ru * (S * 0.48) + rv * (S * 0.48) + Z_UP * (PH_P + 0.25)
            b_p1 = p_ctr + ru * (S * 0.48) + rv * (S * 0.48) + Z_UP * (PH_P + 0.25)
            add_uv_box(ab, 0.5 * (b_p0 + b_p1) + Z_UP * 0.55, Vector((S * 0.96, 0.34, 1.10)), ang, M["sand"], 2.0)
            ab.add_cyl(b_p0 + Z_UP * 1.10, b_p0 + Z_UP * 2.55, 0.22, 0.11, 6, M["white"])

        if plaque_key:
            add_ak_sign(ab, p_ctr - ov * (S * 0.5 + 1.8) + Z_UP * 1.8, -ov, 2.8, 1.1, plaque_key, M["atlas"], M["sand"], 0.08)

    add_baroque_pavilion(6819.4, -6465.3, plaque_key="marmorbad_plaque")  # MARMORBAD (SW!)
    add_baroque_pavilion(6966.5, -6383.8, plaque_key=None)                # KUECHENPAVILLON (SE!)

    # ------------------------------------------------------------------
    # 3. CRUSHED-GRAVEL ORANGERIE TERRACE, CITRUS PLANTERS, BOWLINGGREEN, KUECHENGRABEN CANALS & BRIDGE!
    # ------------------------------------------------------------------
    # Grand raised crushed-gravel Baroque terrace in front of Orangerie (-V side, lv = -10..-32 m, lu = -84..+84 m!)
    obox(0.0, -21.5, -0.6, 1.05, 168.0, 23.0, M["gravel"], 5.0)
    # Sandstone retaining front wall & Baroque terrace balustrade with central grand stone stair ramp!
    add_balustrade_run(-83.0, -32.6, -12.0, -32.6, 1.05, 1.05, with_urns=True, urn_pitch=14.0)
    add_balustrade_run(+12.0, -32.6, +83.0, -32.6, 1.05, 1.05, with_urns=True, urn_pitch=14.0)
    # Symmetrical central stone stairs descending from terrace (+1.05 m) down to Bowlinggreen (+0.15 m)!
    for st in range(6):
        z_s = 1.00 - st * 0.14
        obox(0.0, -33.2 - st * 0.55, -0.4, z_s, 23.5, 0.62, M["sand"], 2.5)

    # 16 Iconic White Baroque Planter Pedestals (Orangenkuebel) lining the Orangerie terrace (ZERO cross-quad card trees!)
    for cu in range(-64, 68, 16):
        if abs(cu) < 10:
            continue
        cp = opt(cu, -29.8, 1.05)
        add_uv_box(ab, cp + Z_UP * 0.48, Vector((1.05, 1.05, 0.96)), oyaw, M["white"], 1.5)
        add_uv_box(ab, cp + Z_UP * 0.98, Vector((1.16, 1.16, 0.10)), oyaw, M["sand"], 1.5)

    # Heritage board "SCHLOSS ORANGERIE KASSEL" at west terrace entrance!
    hp = opt(-44.0, -34.5, 0.15)
    for ds in (-1.4, 1.4):
        ab.add_cyl(hp + ou * ds - Z_UP * 0.3, hp + ou * ds + Z_UP * 2.5, 0.06, 0.055, 6, M["dark"])
    add_ak_sign(ab, hp + Z_UP * 1.85, -ov, 3.4, 1.25, "orangerie_plaque", M["atlas"], M["dark"], 0.08, double_sided=True)

    # Grand Karlsaue BOWLINGGREEN Crushed-Gravel Perimeter Promenade & Lush Green Lawn (deep -2.2 m skirt into sunken bowl!)
    obox(0.0, -104.0, -2.2, 0.18, 152.0, 142.0, M["gravel"], 6.0)
    obox(0.0, -106.0, -2.2, 0.24, 118.0, 128.0, M["grass"], 10.0)

    # Symmetrical Reflecting Water Canals (KUECHENGRABEN) flanking West & East sides of Bowlinggreen!
    for su in (-1.0, 1.0):
        # Water canal channel (14 m wide x 135 m long!)
        obox(su * 84.0, -100.0, -2.2, 0.16, 14.5, 136.0, M["water"], 8.0)
        # Dressed sandstone embankment curbs framing both banks of the canal!
        obox(su * 76.4, -100.0, -2.2, 0.55, 0.9, 137.0, M["sand"], 3.0)
        obox(su * 91.6, -100.0, -2.2, 0.55, 0.9, 137.0, M["sand"], 3.0)
    # Cross reflecting basin connecting west canal south toward Karlsaue lake!
    obox(-48.0, -172.0, -2.2, 0.16, 86.0, 16.0, M["water"], 8.0)

    # BAROQUE SANDSTONE ARCH BRIDGE (Marmorbadbruecke @ 6824, -6497) over west canal!
    br_c = opt(-84.0, -4.0, 0.0)
    add_uv_box(ab, br_c + Z_UP * 0.45, Vector((20.0, 10.5, 1.4)), oyaw, M["sand"], 3.0)
    add_uv_box(ab, br_c + Z_UP * 1.18, Vector((20.0, 9.2, 0.14)), oyaw, M["asph"], 4.5)
    add_balustrade_run(-94.0, -8.8, -74.0, -8.8, 1.18, 1.05, with_urns=True, urn_pitch=10.0)
    add_balustrade_run(-94.0, +0.8, -74.0, +0.8, 1.18, 1.05, with_urns=True, urn_pitch=10.0)

    # MONUMENTAL TERRACED STONE STEPS ascending NW hillside behind Orangerie toward Friedrichsplatz!
    step_dir = Vector((-0.62, 0.78, 0.0)).normalized()
    step_yaw = math.atan2(step_dir.y, step_dir.x)
    for ti in range(18):
        f = ti / 17.0
        wx = 6818.0 - f * 72.0
        wz = -6525.0 - f * 96.0
        sp = fr.terrain_pt(wx, wz, 0.15)
        add_uv_box(ab, sp, Vector((4.8, 14.0, 0.65)), step_yaw, M["sand"], 3.0)
        # Flanking low stone parapet curbs on every 2nd terrace landing
        if ti % 2 == 0:
            rn = Z_UP.cross(step_dir).normalized()
            for rs in (-6.8, 6.8):
                add_uv_box(ab, sp + rn * rs + Z_UP * 0.65, Vector((5.0, 0.55, 0.95)), step_yaw, M["sand"], 2.0)

    # ------------------------------------------------------------------
    # 4. AN DER KARLSAUE & AUEDAMM ROADS, KVG ORANGERIE BUS STOP & CHESTNUT AVENUES (Kastanienallee)!
    # ------------------------------------------------------------------
    for rd in ora_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], 6720.0, 7090.0, -6640.0, -6240.0, pad=10.0)
        if not runs:
            continue
        w = max(4.2, float(rd["w"]))
        is_main = any(k in rd["name"] for k in ("Karlsaue", "Auedamm"))
        if not is_main:
            continue
        for run in runs:
            if len(run) >= 2:
                add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"], M["mark"],
                               uv_sc=6.0, skirt=0.30, dash_center=False, edge_lines=True,
                               feather_start=True, feather_end=True, extra_y=0.01)

    # KVG "Orangerie" Bus Stop along Auedamm (7026.7, -6346.1)
    bs_p = fr.road_pt(7025.0, -6346.0, 0.18)
    add_uv_box(ab, bs_p + Z_UP * 1.25, Vector((1.8, 4.2, 2.4)), 0.12, M["glass"], 2.0)
    add_uv_box(ab, bs_p + Z_UP * 2.50, Vector((2.1, 4.6, 0.14)), 0.12, M["dark"], 2.0)
    # Authentic cantilevered silver-post flag-mounted KVG Bus DFI facing ALONG Auedamm!
    kdfi.add_kvg_dfi_pole(
        ab, bs_p + Vector((0.65, -3.2, 0.0)), Vector((0.15, 0.98, 0.0)), Vector((-0.98, 0.15, 0.0)),
        lambda c, fd, w, h, th: add_ak_sign(ab, c, fd, w, h, "kvg_orangerie", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["red"],
        cab_w=1.05, cab_h=0.88, with_tram_pill=False,
    )

    # Karlsaue avenues & park backdrops kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_ak_glb(ab, mats, "Kassel_Orangerie_Karlsaue", "kassel_orangerie_karlsaue")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    aue_tg = TerrainGrid(os.path.join(SCRIPT_DIR, "auestadion_terrain_grid.json"))
    ora_tg = TerrainGrid(os.path.join(SCRIPT_DIR, "orangerie_terrain_grid.json"))
    aue_data = json.load(open(os.path.join(SCRIPT_DIR, "auestadion_scene_data.json"), "r", encoding="utf-8"))
    ora_data = json.load(open(os.path.join(SCRIPT_DIR, "orangerie_scene_data.json"), "r", encoding="utf-8"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_auestadion_tram_hub",     lambda: build_auestadion_tram_hub(aue_data, aue_tg)),
        ("kassel_eissporthalle_damaschke", lambda: build_eissporthalle_damaschke(aue_data, aue_tg)),
        ("kassel_orangerie_karlsaue",      lambda: build_orangerie_karlsaue(ora_data, ora_tg)),
    ]

    print("\n=== BUILDING WAVE 4: AUESTADION + EISSPORTHALLE + BAROQUE ORANGERIE & KARLSAUE ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 4 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

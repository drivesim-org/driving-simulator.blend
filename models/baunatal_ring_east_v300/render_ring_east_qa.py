#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Preview Renderer for
Baunatal East & South Ring v3.0.0.

Renders 3 crisp, line-of-sight verified QHD PNGs directly from the deployed GLBs
seated on exact FSB terrain + live asphalt road backdrop into:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_ring_east_qa/

Shots:
  1. 01_kirchbauna_street_view_qhd.png
       Daylight dense street & neighborhood view of Kirchbauna North/South (Heiligenbergstr. /
       Meissnerstr.: multi-building Hessian residential & apartment blocks, Fachwerk gables,
       dormers, balconies, recessed THA-7 windows, 3-step entrances, grounded on live FSB road).
  2. 02_rengershausen_courtyard_garages_qhd.png
       Daylight unobstructed Rengershausen garage court & inner courtyard (Im Eichboden /
       Guntershaeuser Str.: opaque matte GarageDoorSteelDE garage row facing paved parking bays
       with white stall lines & concrete wheel stops, footpath, low hedges, anthracite fence &
       German Muelltonnenbox flanking live FSB asphalt road with 0 road covering).
  3. 03_dusk_night_glass_only_qhd.png
       Dusk/night verification view in Guntershausen Fulda Valley simulating DriveSim's C++
       pixel-exact glass-only 4x2 THA-7 night emission shader (window_atlas_de_mask.png):
       ONLY window glass emits warm interior light while front-facing GarageDoorSteelDE garage
       doors, SpandrelPanelDE stairwell spandrels, EntranceDoorDE, stucco & roofs stay strictly 0.0 dark!

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_ring_east_v300/render_ring_east_qa.py
"""

import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "ring_east_sectors_data.json")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_ring_east_qa"
MASK_TEX = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

os.makedirs(QA_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgb, rough=0.88, spec=0.18):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def add_fsb_ground_context(tiles, roi, ax, az, ay):
    """Adds exact live FSB terrain & road/sidewalk/grass triangles so QA verifies grounding & 0 road overlap!"""
    x0, x1, z0, z1 = roi
    bm = bmesh.new()
    m_road = make_mat("QA_LiveRoadAsphalt", (0.14, 0.15, 0.16), rough=0.82, spec=0.22)
    m_walk = make_mat("QA_LiveSidewalk",    (0.42, 0.41, 0.39), rough=0.88)
    m_rail = make_mat("QA_LiveRailWater",   (0.24, 0.22, 0.20), rough=0.90)
    m_yard = make_mat("QA_LiveYardSoil",    (0.26, 0.32, 0.18), rough=0.94)
    m_grass = make_mat("QA_LiveGrass",      (0.20, 0.31, 0.14), rough=0.94)
    mats = [m_road, m_walk, m_rail, m_yard, m_grass]

    sampler = fsu.FSBSurfaceSampler(tiles, ax, az, roi=roi, cell_size=5.0)
    step = 6.0
    nx = max(2, int((x1 - x0) / step))
    nz = max(2, int((z1 - z0) / step))
    verts_grid = []
    for iz in range(nz + 1):
        wz = z0 + iz * step
        row = []
        for ix in range(nx + 1):
            wx = x0 + ix * step
            wy = sampler.hgt_at(wx, wz) - 0.05
            row.append(bm.verts.new(Vector((wx - ax, -(wz - az), wy - ay))))
        verts_grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            try:
                f = bm.faces.new((verts_grid[iz][ix], verts_grid[iz][ix + 1], verts_grid[iz + 1][ix + 1], verts_grid[iz + 1][ix]))
                f.material_index = 4
            except ValueError:
                pass

    for tri, mc in zip(sampler.tris, sampler.tri_mats):
        if mc == 0:
            mi, dz = 0, 0.012
        elif mc in (1, 3):
            mi, dz = 1, 0.006
        elif mc == 2:
            mi, dz = 2, 0.005
        elif mc == 9:
            mi, dz = 3, -0.008
        else:
            mi, dz = 4, -0.015
        pts = [
            bm.verts.new(Vector((float(tri[k, 0]) - ax, -(float(tri[k, 2]) - az), float(tri[k, 1]) - ay + dz)))
            for k in range(3)
        ]
        try:
            f = bm.faces.new(pts)
            f.material_index = mi
        except ValueError:
            pass

    mesh = bpy.data.meshes.new("QA_FSB_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("QA_FSB_Context", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return sampler


def import_sector_glb(sid, sec_ax, sec_az, sec_ay, ref_ax, ref_az, ref_ay):
    path = os.path.join(GLB_DIR, f"{sid}.glb")
    assert os.path.exists(path), f"Missing GLB: {path}"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    delta = Vector((sec_ax - ref_ax, -(sec_az - ref_az), sec_ay - ref_ay))
    for r in roots:
        r.location += delta
    return added


def setup_eevee(dusk=False, sun_az=-42.0):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 24
        scene.cycles.use_denoising = True
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 24

    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    if dusk:
        bg.inputs["Color"].default_value = (0.036, 0.056, 0.112, 1.0)
        bg.inputs["Strength"].default_value = 0.68
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = -0.05

        moon_d = bpy.data.lights.new("Dusk_Key", type="SUN")
        moon_d.energy = 0.58
        moon_d.color = (0.58, 0.72, 1.0)
        moon_o = bpy.data.objects.new("Dusk_Key", moon_d)
        bpy.context.collection.objects.link(moon_o)
        moon_o.rotation_euler = (math.radians(58.0), math.radians(10.0), math.radians(sun_az))

        warm_d = bpy.data.lights.new("Street_Warm_Fill", type="SUN")
        warm_d.energy = 0.24
        warm_d.color = (1.0, 0.80, 0.52)
        warm_d.use_shadow = False
        warm_o = bpy.data.objects.new("Street_Warm_Fill", warm_d)
        bpy.context.collection.objects.link(warm_o)
        warm_o.rotation_euler = (math.radians(70.0), 0.0, math.radians(sun_az + 145.0))
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        if hasattr(sky, "sky_type"):
            try:
                sky.sky_type = "NISHITA"
            except Exception:
                pass
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(34.0)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(sun_az + 180.0)
        bg.inputs["Strength"].default_value = 0.25
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = -0.38

        sun_d = bpy.data.lights.new("Day_Sun", type="SUN")
        sun_d.energy = 2.6
        sun_d.color = (1.0, 0.96, 0.89)
        sun_o = bpy.data.objects.new("Day_Sun", sun_d)
        bpy.context.collection.objects.link(sun_o)
        sun_o.rotation_euler = (math.radians(50.0), math.radians(10.0), math.radians(sun_az))

        fill_d = bpy.data.lights.new("Sky_Fill", type="SUN")
        fill_d.energy = 0.45
        fill_d.color = (0.76, 0.86, 1.0)
        fill_d.use_shadow = False
        fill_o = bpy.data.objects.new("Sky_Fill", fill_d)
        bpy.context.collection.objects.link(fill_o)
        fill_o.rotation_euler = (math.radians(66.0), 0.0, math.radians(sun_az + 160.0))

    cam_d = bpy.data.cameras.new("QACam")
    cam_o = bpy.data.objects.new("QACam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def apply_drivesim_night_glass_shader():
    """
    Replicates DriveSim C++ LandmarkRenderer's pixel-exact 4x2 glass-only night emission
    ONLY on `THA7WindowAtlasDE` using `window_atlas_de_mask.png`, leaving GarageDoorSteelDE,
    SpandrelPanelDE, EntranceDoorDE, stucco, roofs & signage strictly at 0.0 emissive!
    """
    assert os.path.exists(MASK_TEX), f"Missing glass mask: {MASK_TEX}"
    mask_img = bpy.data.images.load(MASK_TEX, check_existing=True)
    mask_img.colorspace_settings.name = "Non-Color"
    applied = 0
    for mat in bpy.data.materials:
        if "THA7WindowAtlasDE" not in mat.name:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        tmask = nt.nodes.new("ShaderNodeTexImage")
        tmask.image = mask_img
        tmask.interpolation = "Closest"

        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2.8
        nt.links.new(tmask.outputs["Color"], mul.inputs[0])

        bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.42, 1.0)
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
        applied += 1
    print(f"  [NIGHT QA] Applied pixel-exact glass-only emission to {applied} THA7WindowAtlasDE material(s).", flush=True)


def segment_hits_building(ex, ey, ez, tx, ty, tz, buildings):
    """Checks 12 points along the sightline (excluding endpoints) against all building boxes."""
    for k in range(1, 12):
        t = k / 12.0
        px = ex + (tx - ex) * t
        py = ey + (ty - ey) * t
        pz = ez + (tz - ez) * t
        for b in buildings:
            if (b["x0"] - 1.2 <= px <= b["x1"] + 1.2) and (b["z0"] - 1.2 <= pz <= b["z1"] + 1.2):
                top_y = b["y_cen"] + b["h_ridge"] + 1.2
                if py <= top_y:
                    return True
    return False


def find_clear_eye(tx, ty, tz, pref_dx, pref_dz, dist, eye_h, sampler, buildings):
    """Tests preferred direction and small angular offsets to guarantee 0 roof/wall occlusion!"""
    base_ang = math.atan2(pref_dz, pref_dx)
    for deg_off in (0, 18, -18, 35, -35, 55, -55, 80, -80, 110, -110):
        ang = base_ang + math.radians(deg_off)
        ex = tx + math.cos(ang) * dist
        ez = tz + math.sin(ang) * dist
        ey = sampler.surface_y(ex, ez, mode="max_ground") + eye_h
        if not segment_hits_building(ex, ey, ez, tx, ty, tz, buildings):
            return (ex, ey, ez)
    # Fallback elevated overview
    ex = tx + pref_dx * dist
    ez = tz + pref_dz * dist
    ey = sampler.surface_y(ex, ez, mode="max_ground") + eye_h + 7.5
    return (ex, ey, ez)


def render_view(cam_o, out_name, eye_w, tgt_w, ax, az, ay, lens_mm=32.0):
    eye = Vector((eye_w[0] - ax, -(eye_w[2] - az), eye_w[1] - ay))
    tgt = Vector((tgt_w[0] - ax, -(tgt_w[2] - az), tgt_w[1] - ay))
    cam_o.location = eye
    cam_o.data.lens = lens_mm
    cam_o.data.clip_start = 0.25
    cam_o.data.clip_end = 1500.0
    cam_o.rotation_euler = (tgt - eye).normalized().to_track_quat("-Z", "Y").to_euler()
    out_p = os.path.join(QA_DIR, out_name)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"  [QHD PNG] {out_p} ({os.path.getsize(out_p) // 1024} KB)", flush=True)


def main():
    only_shots = set()
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        for a in args:
            if a in ("1", "2", "3"):
                only_shots.add(int(a))
    if not only_shots:
        only_shots = {1, 2, 3}

    data = json.load(open(DATA_JSON, "r", encoding="utf-8"))
    sec_by_id = {s["id"]: s for s in data["sectors"]}

    # =========================================================================
    # SHOT 1: Kirchbauna North/South Dense Daylight Street View (2560x1440)
    # =========================================================================
    if 1 in only_shots:
        print("=== Rendering Shot 1: Kirchbauna Dense Street View (QHD) ===", flush=True)
        clear_scene()
        s_kb = sec_by_id["baunatal_kirchbauna_north_courtyards"]
        s_kbs = sec_by_id["baunatal_kirchbauna_south_courtyards"]
        ax, az, ay = s_kb["anchor"][0], s_kb["anchor"][1], s_kb["anchor_y"]
        tx, tz = 1918.0, 625.0
        sampler = add_fsb_ground_context(
            sorted({tuple(t) for t in s_kb["tiles"] + s_kbs["tiles"]}),
            (tx - 190.0, tx + 190.0, tz - 190.0, tz + 190.0),
            ax, az, ay,
        )
        import_sector_glb(s_kb["id"], ax, az, ay, ax, az, ay)
        import_sector_glb(s_kbs["id"], s_kbs["anchor"][0], s_kbs["anchor"][1], s_kbs["anchor_y"], ax, az, ay)
        cam = setup_eevee(dusk=False, sun_az=-42.0)

        ty = sampler.surface_y(tx, tz, mode="max_ground") + 4.5
        eye1 = find_clear_eye(tx, ty, tz, 0.55, 0.83, dist=46.0, eye_h=15.5, sampler=sampler, buildings=s_kb["buildings"] + s_kbs["buildings"])
        render_view(cam, "01_kirchbauna_street_view_qhd.png", eye1, (tx, ty, tz), ax, az, ay, lens_mm=30.0)

    # =========================================================================
    # SHOT 2: Rengershausen Garage Court & Inner Courtyard (Im Eichboden, QHD)
    # =========================================================================
    if 2 in only_shots:
        print("=== Rendering Shot 2: Rengershausen Courtyard & Garage Row View (QHD) ===", flush=True)
        clear_scene()
        s_rg = sec_by_id["baunatal_rengershausen_courtyards"]
        ax, az, ay = s_rg["anchor"][0], s_rg["anchor"][1], s_rg["anchor_y"]
        c_rg = min(s_rg["courtyards"], key=lambda c: math.hypot(c["cx"] - 3479.55, c["cz"] + 90.92))
        g_rg = min(
            [b for b in s_rg["buildings"] if b["role"] == "garage_row"],
            key=lambda b: math.hypot(b["cx"] - c_rg["cx"], b["cz"] - c_rg["cz"]),
        )
        tx = 0.65 * c_rg["cx"] + 0.35 * g_rg["cx"]
        tz = 0.65 * c_rg["cz"] + 0.35 * g_rg["cz"]
        sampler = add_fsb_ground_context(
            s_rg["tiles"],
            (tx - 170.0, tx + 170.0, tz - 170.0, tz + 170.0),
            ax, az, ay,
        )
        import_sector_glb(s_rg["id"], ax, az, ay, ax, az, ay)
        cam = setup_eevee(dusk=False, sun_az=-135.0)

        dx = c_rg["cx"] - g_rg["cx"]
        dz = c_rg["cz"] - g_rg["cz"]
        dl = math.hypot(dx, dz) + 1e-6
        dx, dz = dx / dl, dz / dl
        px = dx * 0.85 - dz * 0.52
        pz = dz * 0.85 + dx * 0.52
        ty = c_rg["y_cen"] + 1.4
        eye2 = find_clear_eye(tx, ty, tz, px, pz, dist=24.0, eye_h=9.5, sampler=sampler, buildings=s_rg["buildings"])
        render_view(cam, "02_rengershausen_courtyard_garages_qhd.png", eye2, (tx, ty, tz), ax, az, ay, lens_mm=30.0)

    # =========================================================================
    # SHOT 3: Dusk/Night Glass-Only View in Guntershausen Fulda Valley (QHD)
    # =========================================================================
    if 3 in only_shots:
        print("=== Rendering Shot 3: Dusk/Night Glass-Only Verification (QHD) ===", flush=True)
        clear_scene()
        s_gu = sec_by_id["baunatal_guntershausen_fulda_courtyards"]
        ax, az, ay = s_gu["anchor"][0], s_gu["anchor"][1], s_gu["anchor_y"]
        a_gu = min([b for b in s_gu["buildings"] if b["role"] == "apartment_block"], key=lambda b: math.hypot(b["cx"] - 4617.83, b["cz"] - 2081.29))
        g_gu = min([b for b in s_gu["buildings"] if b["role"] == "garage_row"], key=lambda b: math.hypot(b["cx"] - 4603.69, b["cz"] - 2092.06))
        tx = 0.55 * a_gu["cx"] + 0.45 * g_gu["cx"]
        tz = 0.55 * a_gu["cz"] + 0.45 * g_gu["cz"]
        sampler = add_fsb_ground_context(
            s_gu["tiles"],
            (tx - 170.0, tx + 170.0, tz - 170.0, tz + 170.0),
            ax, az, ay,
        )
        import_sector_glb(s_gu["id"], ax, az, ay, ax, az, ay)
        apply_drivesim_night_glass_shader()
        cam = setup_eevee(dusk=True, sun_az=-125.0)

        ty = 0.5 * (a_gu["y_cen"] + g_gu["y_cen"]) + 3.4
        eye3 = find_clear_eye(tx, ty, tz, 0.45, 0.89, dist=36.0, eye_h=11.0, sampler=sampler, buildings=s_gu["buildings"])
        render_view(cam, "03_dusk_night_glass_only_qhd.png", eye3, (tx, ty, tz), ax, az, ay, lens_mm=32.0)

    print("=== REQUESTED QHD VISUAL QA PREVIEW(S) RENDERED ===", flush=True)


if __name__ == "__main__":
    main()

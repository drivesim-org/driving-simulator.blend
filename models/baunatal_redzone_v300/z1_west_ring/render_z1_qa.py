#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Baunatal Red-Zone Z1.
Imports the ACTUAL deployed GLBs from docs/game_assets/landmarks/ seated over live
FSB terrain, asphalt roads, sidewalks, and road markings, and renders:
  1. 01_z1_car_pov_vw_roundabout_genohotel.png - Car eye-height (y+1.4m) on Schulze-Delitzsch-Str
     passing GenoHotel rotunda, SW glass pavilion, clipped privet hedges & terraced fan parking.
  2. 02_z1_car_pov_eks_sporthalle.png          - Car eye-height (y+1.4m) on Friedrich-Ebert-Allee
     looking at EKS silver pylon, red-orange/charcoal school, white/charcoal Sporthalle + lawn mound,
     bus-bay guardrails & Parkstadion south gatehouse / floodlights.
  3. 03_z1_aerial_west_ring.png                - Oblique aerial overview covering Parkstadion, fan
     parking, SGT tennis hall, GenoHotel, EKS, Sporthalle, FEA rowhouses & both roundabouts.
  4. 04_z1_dusk_night_glass.png                - Deep twilight blue-hour view proving glass-only warm
     glow on THA7WindowAtlasDE while PVC frames, SpandrelPanelDE, walls & GarageDoorSteelDE stay 0.0 lit.
  5. 05_z1_car_pov_vw_beetle_roundabout.png    - Bonus close-up car POV of the NW VW-Beetle roundabout
     (concrete portal + 3 half-buried Beetles) and Altenritter Str. West pedestrian footbridge!

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z1_west_ring/render_z1_qa.py
"""

import json
import math
import os
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

DATA_JSON = os.path.join(BASE_DIR, "z1_data.json")
OUT_QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z1_qa"
os.makedirs(OUT_QA_DIR, exist_ok=True)


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid(name, rgb, rough=0.84, spec=0.20):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def _setup_eevee(scene, width=2560, height=1440, samples=20, exposure=-1.25):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure


def _setup_day_lighting(scene, sun_elev_deg=36.0, sun_azim_deg=210.0):
    world = bpy.data.worlds.new("Z1DayWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "PREETHAM"):
            if cand in sky_enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim_deg)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.96, 0.89)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))


def _setup_dusk_lighting(scene):
    world = bpy.data.worlds.new("Z1DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.068, 0.135, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.012, 0.022, 0.055, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.42
    moon_d.color = (0.58, 0.72, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(56.0), 0.0, math.radians(215.0))


def _apply_glass_only_night_shader():
    applied = 0
    for mat in bpy.data.materials:
        if not (mat.name == "THA7WindowAtlasDE" or mat.name.startswith("THA7WindowAtlasDE.")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        img_node = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if bsdf is None or img_node is None:
            continue
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(img_node.outputs["Color"], bw.inputs["Color"])
        glass_mask = nt.nodes.new("ShaderNodeMapRange")
        glass_mask.clamp = True
        glass_mask.inputs["From Min"].default_value = 0.40
        glass_mask.inputs["From Max"].default_value = 0.24
        glass_mask.inputs["To Min"].default_value = 0.0
        glass_mask.inputs["To Max"].default_value = 1.0
        nt.links.new(bw.outputs["Val"], glass_mask.inputs["Value"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 0.34
        vor.inputs["Randomness"].default_value = 0.15
        nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
        sep_c = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])
        occ = nt.nodes.new("ShaderNodeMath")
        occ.operation = "GREATER_THAN"
        occ.inputs[1].default_value = 0.35
        nt.links.new(sep_c.outputs["Red"], occ.inputs[0])

        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        nt.links.new(glass_mask.outputs["Result"], m1.inputs[0])
        nt.links.new(occ.outputs["Value"], m1.inputs[1])
        m_str = nt.nodes.new("ShaderNodeMath")
        m_str.operation = "MULTIPLY"
        m_str.inputs[1].default_value = 4.6
        nt.links.new(m1.outputs["Value"], m_str.inputs[0])

        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        col_ramp.color_ramp.elements[0].position = 0.0
        col_ramp.color_ramp.elements[0].color = (1.0, 0.68, 0.30, 1.0)
        col_ramp.color_ramp.elements[1].position = 1.0
        col_ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.56, 1.0)
        nt.links.new(sep_c.outputs["Green"], col_ramp.inputs["Fac"])

        nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        applied += 1
    print(f"  Applied DriveSim glass-only night shader strictly to {applied} THA7WindowAtlasDE material(s).")


def _build_fsb_ground(scene, tiles, roi):
    rx0, rx1, rz0, rz1 = roi
    mat_grass = _make_solid("FSB_Grass", (0.18, 0.28, 0.12), rough=0.92, spec=0.12)
    mat_asph = _make_solid("FSB_Asphalt", (0.11, 0.12, 0.13), rough=0.84, spec=0.22)
    mat_side = _make_solid("FSB_Sidewalk", (0.38, 0.38, 0.36), rough=0.86, spec=0.18)
    mat_mark = _make_solid("FSB_RoadMark", (0.88, 0.88, 0.86), rough=0.72, spec=0.20)

    def to_b(wx, wy, wz):
        return Vector((wx, -wz, wy))

    # 1. Terrain mesh from FSB hgt grid
    bm_t = bmesh.new()
    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        size = float(hdr.get("size", 500.0))
        ng = int(hdr.get("terrainN", 101))
        step = size / (ng - 1)
        tmin = float(hdr.get("terrainMin", hdr["yBase"]))
        tscale = float(hdr.get("terrainScale", 0.04))
        hgt = (tmin + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * tscale).reshape(ng, ng)
        tx0, tz0 = tcx - size * 0.5, tcz - size * 0.5
        i0 = max(0, int(math.floor((rx0 - tx0) / step)) - 1)
        i1 = min(ng - 1, int(math.ceil((rx1 - tx0) / step)) + 1)
        j0 = max(0, int(math.floor((rz0 - tz0) / step)) - 1)
        j1 = min(ng - 1, int(math.ceil((rz1 - tz0) / step)) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        vg = {}
        for j in range(j0, j1 + 1):
            wz = tz0 + j * step
            for i in range(i0, i1 + 1):
                wx = tx0 + i * step
                vg[(i, j)] = bm_t.verts.new(to_b(wx, float(hgt[j, i]) - 0.05, wz))
        for j in range(j0, j1):
            for i in range(i0, i1):
                bm_t.faces.new((vg[(i, j)], vg[(i + 1, j)], vg[(i + 1, j + 1)], vg[(i, j + 1)]))
    mt = bpy.data.meshes.new("FSB_Terrain")
    bm_t.to_mesh(mt)
    bm_t.free()
    mt.materials.append(mat_grass)
    ot = bpy.data.objects.new("FSB_Terrain", mt)
    scene.collection.objects.link(ot)

    # 2. Live FSB asphalt roads, sidewalks & road markings!
    bm_r = bmesh.new()
    bm_m = bmesh.new()
    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = fsu._decode_section(payload, secs["ground_a8"])
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        for k in range(len(gi)):
            m = int(ga[gi[k, 0]])
            if m not in (0, 2, 8):
                continue
            tri = gi[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            dz_b = 0.02 if m == 0 else 0.0
            try:
                f = bm_r.faces.new((
                    bm_r.verts.new(to_b(float(xs[0]), float(ys[0]) + dz_b, float(zs[0]))),
                    bm_r.verts.new(to_b(float(xs[1]), float(ys[1]) + dz_b, float(zs[1]))),
                    bm_r.verts.new(to_b(float(xs[2]), float(ys[2]) + dz_b, float(zs[2]))),
                ))
                f.material_index = 0 if m in (0, 2) else 1
            except ValueError:
                pass
        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            mwx = tcx + mp[:, 0] * 0.02
            mwy = yb + mp[:, 1] * 0.01
            mwz = tcz + mp[:, 2] * 0.02
            for tri in mi:
                xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                    continue
                try:
                    bm_m.faces.new((
                        bm_m.verts.new(to_b(float(xs[0]), float(ys[0]) + 0.035, float(zs[0]))),
                        bm_m.verts.new(to_b(float(xs[1]), float(ys[1]) + 0.035, float(zs[1]))),
                        bm_m.verts.new(to_b(float(xs[2]), float(ys[2]) + 0.035, float(zs[2]))),
                    ))
                except ValueError:
                    pass
    mr = bpy.data.meshes.new("FSB_Roads")
    bm_r.to_mesh(mr)
    bm_r.free()
    mr.materials.append(mat_asph)
    mr.materials.append(mat_side)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Roads", mr))

    mm = bpy.data.meshes.new("FSB_Marks")
    bm_m.to_mesh(mm)
    bm_m.free()
    mm.materials.append(mat_mark)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Marks", mm))


def _import_deployed_z1_glbs(data, ts):
    for sid, sec in data["sectors"].items():
        glb_path = os.path.join(rc.LANDMARKS_DIR, f"{sid}.glb")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        after = set(bpy.data.objects) - before
        ax, az = float(sec["anchor"][0]), float(sec["anchor"][1])
        ay = ts.hgt_at(ax, az)
        for obj in after:
            if obj.parent is None:
                obj.location += Vector((ax, -az, ay))


def _aim_camera(scene, cam_pos_world, tgt_pos_world, lens=28.0):
    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    c_b = Vector((cam_pos_world[0], -cam_pos_world[2], cam_pos_world[1]))
    t_b = Vector((tgt_pos_world[0], -tgt_pos_world[2], tgt_pos_world[1]))
    cam_o.location = c_b
    direction = (t_b - c_b).normalized()
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o
    return cam_o


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    tiles = rc.ZONES["Z1"]["tiles"]
    roi = (-475.0, 175.0, -830.0, -100.0)
    ts = fsu.FSBSurfaceSampler(tiles, -200.0, -500.0, roi=roi)

    # --- DAYTIME SCENE (Shots 1, 2, 3, and bonus Shot 5) ---
    _clear_scene()
    scene = bpy.context.scene
    _setup_eevee(scene, width=2560, height=1440, samples=22, exposure=-1.68)
    _setup_day_lighting(scene, sun_elev_deg=29.0, sun_azim_deg=215.0)
    _build_fsb_ground(scene, tiles, roi)
    _import_deployed_z1_glbs(data, ts)

    # Shot 1: Car POV (y+1.45m) on Schulze-Delitzsch-Strasse looking at GenoHotel curved Rotunda, clipped privet hedges, SW glass pavilion & terraced fan parking!
    c1_x, c1_z = -356.0, -525.0
    c1_y = ts.surface_y(c1_x, c1_z, mode="road") + 1.50
    t1_x, t1_z = -402.0, -455.0
    t1_y = ts.hgt_at(t1_x, t1_z) + 4.8
    cam = _aim_camera(scene, (c1_x, c1_y, c1_z), (t1_x, t1_y, t1_z), lens=24.0)
    scene.render.filepath = os.path.join(OUT_QA_DIR, "01_z1_car_pov_vw_roundabout_genohotel.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print("Rendered Shot 1: 01_z1_car_pov_vw_roundabout_genohotel.png")

    # Shot 2: Car POV (y+1.45m) on Friedrich-Ebert-Allee framing EKS silver pylon ("EKS"), red-orange/charcoal school, bus-bay guardrails & H sign, white/charcoal Sporthalle + lawn mound & Parkstadion gatehouse/floodlights!
    c2_x, c2_z = -258.0, -356.0
    c2_y = ts.surface_y(c2_x, c2_z, mode="road") + 1.55
    t2_x, t2_z = -148.0, -312.0
    t2_y = ts.hgt_at(t2_x, t2_z) + 5.2
    cam = _aim_camera(scene, (c2_x, c2_y, c2_z), (t2_x, t2_y, t2_z), lens=22.0)
    scene.render.filepath = os.path.join(OUT_QA_DIR, "02_z1_car_pov_eks_sporthalle.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print("Rendered Shot 2: 02_z1_car_pov_eks_sporthalle.png")

    # Shot 3: Oblique Aerial Overview covering Parkstadion, Fan Parking, SGT Tennis, GenoHotel, EKS, Sporthalle, FEA rowhouses & both roundabouts!
    c3_x, c3_z = -415.0, -175.0
    c3_y = ts.hgt_at(-150.0, -480.0) + 275.0
    t3_x, t3_z = -120.0, -515.0
    t3_y = ts.hgt_at(t3_x, t3_z) + 5.0
    cam = _aim_camera(scene, (c3_x, c3_y, c3_z), (t3_x, t3_y, t3_z), lens=24.0)
    scene.render.filepath = os.path.join(OUT_QA_DIR, "03_z1_aerial_west_ring.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print("Rendered Shot 3: 03_z1_aerial_west_ring.png")

    # Bonus Shot 5: Car POV (y+1.4m) entering NW VW-Beetle Roundabout looking straight at concrete portal, 3 half-buried Beetles & Altenritter footbridge!
    c5_x, c5_z = -376.0, -688.0
    c5_y = ts.surface_y(c5_x, c5_z, mode="road") + 1.45
    t5_x, t5_z = -352.0, -708.0
    t5_y = ts.hgt_at(t5_x, t5_z) + 2.4
    cam = _aim_camera(scene, (c5_x, c5_y, c5_z), (t5_x, t5_y, t5_z), lens=26.0)
    scene.render.filepath = os.path.join(OUT_QA_DIR, "05_z1_car_pov_vw_beetle_roundabout.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print("Rendered Shot 5: 05_z1_car_pov_vw_beetle_roundabout.png")

    # --- DUSK / NIGHT GLASS-ONLY ILLUMINATION SCENE (Shot 4) ---
    _clear_scene()
    scene = bpy.context.scene
    _setup_eevee(scene, width=2560, height=1440, samples=24, exposure=-0.35)
    _setup_dusk_lighting(scene)
    _build_fsb_ground(scene, tiles, roi)
    _import_deployed_z1_glbs(data, ts)
    _apply_glass_only_night_shader()

    # Shot 4: Dusk/Night view on Friedrich-Ebert-Allee West (#27/#21 rowhouses, garages, Parkstadion Gatehouse & Sporthalle)
    # proving warm tungsten glow ONLY on THA7WindowAtlasDE glass panes (0 glow on spandrels/walls/garages)!
    c4_x, c4_z = -46.0, -352.0
    c4_y = ts.surface_y(c4_x, c4_z, mode="road") + 4.5
    t4_x, t4_z = 22.0, -325.0
    t4_y = ts.hgt_at(t4_x, t4_z) + 3.8
    cam = _aim_camera(scene, (c4_x, c4_y, c4_z), (t4_x, t4_y, t4_z), lens=26.0)
    scene.render.filepath = os.path.join(OUT_QA_DIR, "04_z1_dusk_night_glass.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered Shot 4: 04_z1_dusk_night_glass.png")


if __name__ == "__main__":
    main()

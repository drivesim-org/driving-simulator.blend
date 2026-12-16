#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE QA Renderer for Baunatal Red-Zone Z4 (bz_altenritter_ne_nordhoff).
Imports real FSB terrain, live asphalt roads & road lane markings from Z4 tiles,
seats our deployed game-ready Z4 GLBs at their exact world groundAnchor positions, and renders 4 QHD shots:
  1. 01_z4_car_pov_scirocco_roundabout.png      - Car-driver eye-height at Big Eastern Roundabout -> Hotel Scirocco & 10F tower
  2. 02_z4_car_pov_europaplatz_cineplex_aral.png - Car-driver eye-height on Friedrich-Ebert-Allee East -> Cineplex, Aral, Stadthalle
  3. 03_z4_car_pov_altenbauna_vw_junction.png    - Car-driver eye-height at Altenritter / NE Altenbauna -> Yellow VW Beetle island, Baunataler Hof, Fachwerk, #4 tower
  4. 04_z4_dusk_night_glass.png                  - Dusk/night view proving glass-only warm THA7WindowAtlasDE glow

Supports optional CLI arg: --only=1,2,3,4
Strictly English/German (ZERO Cyrillic).
"""

import gc
import math
import os
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z4_qa"
os.makedirs(QA_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 1050.0, -490.0, 210.0

GLB_ANCHORS = {
    "bz_z4_altenritter_altenbauna.glb":    (980.0, -640.0),
    "bz_z4_nordhoff_scirocco.glb":         (1135.0, -370.0),
    "bz_z4_europaplatz_cineplex_aral.glb": (855.0, -355.0),
    "bz_z4_streetscape_roundabouts.glb":   (1050.0, -490.0),
}


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, rough=0.85, spec=0.20):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def build_fsb_context(roi):
    rx0, rx1, rz0, rz1 = roi
    m_asph = _solid_mat("QA_FSB_Asphalt", (0.09, 0.095, 0.105), 0.80, 0.25)
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.30, 0.30, 0.29), 0.88, 0.16)
    m_grass = _solid_mat("QA_FSB_Grass", (0.12, 0.22, 0.08), 0.92, 0.12)
    m_mark = _solid_mat("QA_FSB_Marking", (0.86, 0.86, 0.83), 0.72, 0.20)
    mats = [m_asph, m_path, m_grass, m_mark]

    ts_bg = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=6.0)
    bm = bmesh.new()

    nx = max(14, min(64, int((rx1 - rx0) / 10.0)))
    nz = max(14, min(64, int((rz1 - rz0) / 10.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts_bg.hgt_at(float(x), float(z)) - 0.06)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats_g[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m == 0 else 1
            zo = 0.0 if m == 0 else -0.015
            try:
                f = bm.faces.new((
                    bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
            except ValueError:
                pass

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mwx = tcx + mp[:, 0] * 0.02
                mwy = yb + mp[:, 1] * 0.01 + 0.025
                mwz = tcz + mp[:, 2] * 0.02
                for tri in mi_arr:
                    xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                    if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                        continue
                    try:
                        f = bm.faces.new((
                            bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]))),
                            bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]))),
                            bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]))),
                        ))
                        f.material_index = 3
                    except ValueError:
                        pass

    mesh = bpy.data.meshes.new("FSB_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_Context", mesh))
    return ts_bg


def import_glbs(ts, glb_list):
    for fname in glb_list:
        ax, az = GLB_ANCHORS[fname]
        p = os.path.join(GAME_LANDMARKS_DIR, fname)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new_objs = [o for o in bpy.data.objects if o not in before]
        wy = ts.hgt_at(ax, az)
        off = w2b(ax, az, wy)
        for o in new_objs:
            if o.parent is None:
                o.location += off


def setup_eevee(scene, exposure=-1.25, samples=16):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "512"
            except Exception:
                pass
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            scene.eevee.shadow_resolution_scale = 0.5
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure


def setup_day_world(scene, sun_elev_deg=36.0, sun_azim_deg=205.0):
    world = bpy.data.worlds.new("Z4_DayWorld")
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
    sun_d.energy = 4.4
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.4)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))


def setup_dusk_world(scene):
    world = bpy.data.worlds.new("Z4_DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.04, 0.065, 0.14, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.01, 0.02, 0.055, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.45
    moon_d.color = (0.62, 0.76, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(48.0), 0.0, math.radians(145.0))


def apply_glass_only_night_shader():
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if mat.name.startswith("THA7WindowAtlasDE"):
            nt = mat.node_tree
            tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if tex is not None:
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.36
                ramp.color_ramp.elements[0].color = (1.0, 0.70, 0.34, 1.0)
                ramp.color_ramp.elements[1].position = 0.54
                ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
                nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
                if "Emission Color" in bsdf.inputs:
                    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 4.2
        else:
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0


def render_single_shot(shot_id):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene

    if shot_id == 1:
        # Car-driver eye-height at Big Eastern Roundabout looking ENE at Hotel Scirocco (portholes, blue ribs, roof VW Scirocco, cobblestone apron) & 10F tower!
        ts = build_fsb_context((975.0, 1215.0, -490.0, -240.0))
        import_glbs(ts, ["bz_z4_nordhoff_scirocco.glb", "bz_z4_streetscape_roundabouts.glb"])
        setup_eevee(sc, exposure=-1.35, samples=16)
        setup_day_world(sc, sun_elev_deg=34.0, sun_azim_deg=230.0)
        cam_w, cam_dz, tgt_w, tgt_dz, lens, out_name, mode_c = (
            (1053.0, -342.0), 1.50, (1104.0, -333.0), 5.0, 20.0, "01_z4_car_pov_scirocco_roundabout.png", "road"
        )
    elif shot_id == 2:
        # Car-driver eye-height on Friedrich-Ebert-Allee East looking ENE at Cineplex 2F glazed curtain-wall lobby, Aral canopy + diamond pylon, Stadthalle!
        ts = build_fsb_context((720.0, 1020.0, -460.0, -220.0))
        import_glbs(ts, ["bz_z4_europaplatz_cineplex_aral.glb", "bz_z4_streetscape_roundabouts.glb"])
        setup_eevee(sc, exposure=-1.35, samples=16)
        setup_day_world(sc, sun_elev_deg=35.0, sun_azim_deg=155.0)
        cam_w, cam_dz, tgt_w, tgt_dz, lens, out_name, mode_c = (
            (748.0, -352.0), 1.55, (812.0, -384.0), 4.8, 20.0, "02_z4_car_pov_europaplatz_cineplex_aral.png", "road"
        )
    elif shot_id == 3:
        # Car-driver eye-height at NE Altenbauna Junction looking WNW -> Yellow VW Beetle triangular island (foreground), Hotel Baunataler Hof + Baeckerei Doering (right), Fachwerk #3 & Modern 4F (left)!
        ts = build_fsb_context((1075.0, 1255.0, -685.0, -445.0))
        import_glbs(ts, ["bz_z4_altenritter_altenbauna.glb", "bz_z4_nordhoff_scirocco.glb", "bz_z4_streetscape_roundabouts.glb"])
        setup_eevee(sc, exposure=-1.35, samples=16)
        setup_day_world(sc, sun_elev_deg=35.0, sun_azim_deg=140.0)
        cam_w, cam_dz, tgt_w, tgt_dz, lens, out_name, mode_c = (
            (1224.0, -583.0), 1.65, (1152.0, -612.0), 4.5, 19.0, "03_z4_car_pov_altenbauna_vw_junction.png", "road"
        )
    elif shot_id == 4:
        # Dusk/night view from Heinrich-Nordhoff-Str north of Big Roundabout -> proving glass-only warm THA7WindowAtlasDE glow!
        ts = build_fsb_context((975.0, 1215.0, -520.0, -240.0))
        import_glbs(ts, ["bz_z4_nordhoff_scirocco.glb", "bz_z4_streetscape_roundabouts.glb"])
        setup_eevee(sc, exposure=-0.10, samples=16)
        setup_dusk_world(sc)
        apply_glass_only_night_shader()
        cam_w, cam_dz, tgt_w, tgt_dz, lens, out_name, mode_c = (
            (1086.0, -382.0), 1.65, (1120.0, -352.0), 6.5, 22.0, "04_z4_dusk_night_glass.png", "road"
        )
    else:
        return

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1500.0
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    cy = ts.surface_y(cam_w[0], cam_w[1], mode=mode_c) + cam_dz
    ty = ts.surface_y(tgt_w[0], tgt_w[1], mode="max_ground") + tgt_dz
    p_cam = w2b(cam_w[0], cam_w[1], cy)
    p_tgt = w2b(tgt_w[0], tgt_w[1], ty)
    cam.location = p_cam
    cam.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()

    out_path = os.path.join(QA_DIR, out_name)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[QA RENDERED] {out_path} ({os.path.getsize(out_path) // 1024} KB)")


def main():
    only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
    shots = [int(x) for x in only[0].split(",")] if only else [1, 2, 3, 4]
    for sid in shots:
        render_single_shot(sid)


if __name__ == "__main__":
    main()

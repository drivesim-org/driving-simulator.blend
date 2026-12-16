#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Baunatal-Kassel Seam Corridor.
Imports the ACTUAL DEPLOYED GLBs from docs/game_assets/landmarks/ onto exact DriveSim FSB terrain,
exact FSB asphalt roads (mat==0), and Tram 5 tracks, and renders 3 crisp QHD PNGs:
  1. qa_01_day_street_corridor.png    - Daytime arterial street corridor (Niederzwehren South B3 / Frankfurter Str.)
  2. qa_02_day_innenhof_courtyard.png - Daytime Innenhof garage/parking courtyard (Brueckenhof Surroundings)
  3. qa_03_dusk_night_windows.png     - Dusk/Night glass-only THA-7 window lighting check (Mattenberg / Altenbaunaer Str.)

Strictly English/German (0 Cyrillic).
"""
import gc
import gzip
import json
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BAU_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
PLAN_JSON = os.path.join(SCRIPT_DIR, "seam_plan.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
MAP_DIR = "/home/user/.cache/drivesim-map"
QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_kassel_seam_qa"
os.makedirs(QA_DIR, exist_ok=True)

for _p in (SCRIPT_DIR, BAU_V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from baunatal_core_fsb_utils import FSBSurfaceSampler, _read_fsb, _decode_section


def setup_eevee(is_night=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    scene = bpy.context.scene
    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    eevee_opts = {
        "taa_render_samples": 10,
        "use_raytracing": False,
        "use_shadows": True,
        "shadow_pool_size": "128",
        "shadow_resolution_scale": 0.5,
        "volumetric_tile_size": "16",
        "use_volumetric_shadows": False,
        "use_gtao": False,
        "use_ssr": False,
        "use_bloom": False,
    }
    for attr, val in eevee_opts.items():
        if hasattr(scene.eevee, attr):
            try:
                setattr(scene.eevee, attr, val)
            except Exception:
                pass
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.15 if not is_night else 0.15

    world = bpy.data.worlds.new("SeamQAWorld")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")

    if not is_night:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.78, 0.86, 0.96, 1.0)
        e0 = ramp.color_ramp.elements.new(0.10)
        e0.color = (0.50, 0.72, 0.94, 1.0)
        e1 = ramp.color_ramp.elements.new(0.32)
        e1.color = (0.18, 0.44, 0.84, 1.0)
        ramp.color_ramp.elements[-1].position = 0.85
        ramp.color_ramp.elements[-1].color = (0.08, 0.24, 0.65, 1.0)
        bg.inputs["Strength"].default_value = 1.20

        sun = bpy.data.lights.new("DaySun", "SUN")
        sun.energy = 4.4
        sun.color = (1.0, 0.95, 0.88)
        sun.angle = math.radians(1.5)
        if hasattr(sun, "shadow_maximum_resolution"):
            sun.shadow_maximum_resolution = 0.08
        so = bpy.data.objects.new("DaySun", sun)
        so.rotation_euler = (math.radians(42), 0.0, math.radians(135))
        scene.collection.objects.link(so)

        fill = bpy.data.lights.new("SkyFill", "SUN")
        fill.energy = 1.15
        fill.color = (0.76, 0.86, 1.0)
        fill.angle = math.radians(14.0)
        fill.use_shadow = False
        fo = bpy.data.objects.new("SkyFill", fill)
        fo.rotation_euler = (math.radians(55), 0.0, math.radians(-45))
        scene.collection.objects.link(fo)
    else:
        # Deep blue Hessian dusk twilight sky with warm western horizon glow
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.14, 0.13, 0.22, 1.0)
        e0 = ramp.color_ramp.elements.new(0.08)
        e0.color = (0.045, 0.065, 0.14, 1.0)
        e1 = ramp.color_ramp.elements.new(0.30)
        e1.color = (0.015, 0.028, 0.075, 1.0)
        ramp.color_ramp.elements[-1].position = 0.80
        ramp.color_ramp.elements[-1].color = (0.008, 0.014, 0.042, 1.0)
        bg.inputs["Strength"].default_value = 0.85

        moon = bpy.data.lights.new("DuskMoon", "SUN")
        moon.energy = 0.42
        moon.color = (0.58, 0.72, 1.0)
        moon.angle = math.radians(3.0)
        if hasattr(moon, "shadow_maximum_resolution"):
            moon.shadow_maximum_resolution = 0.12
        mo = bpy.data.objects.new("DuskMoon", moon)
        mo.rotation_euler = (math.radians(50), 0.0, math.radians(125))
        scene.collection.objects.link(mo)

    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])
    return scene


def build_fsb_terrain_and_roads(sec, sampler):
    """Builds exact FSB terrain mesh + actual FSB live asphalt road mesh (mat==0) + Tram 5 tracks."""
    x0, x1, z0, z1 = sec["roi"]
    anc_wx, anc_wz, anc_y = sampler.anc_wx, sampler.anc_wz, sampler.anc_y

    # 1. Smooth FSB terrain grid (12 m step -> ultra-low RAM, crisp ground underlay)
    step = 12.0
    xs = np.arange(x0 - 60.0, x1 + 65.0, step)
    zs = np.arange(z0 - 60.0, z1 + 65.0, step)
    bm = bmesh.new()
    vg = {}
    for ji, wz in enumerate(zs):
        for ii, wx in enumerate(xs):
            wy = sampler.hgt_at(float(wx), float(wz)) - 0.03
            vg[(ii, ji)] = bm.verts.new((float(wx) - anc_wx, -(float(wz) - anc_wz), wy - anc_y))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            bm.faces.new((vg[(ii, ji + 1)], vg[(ii + 1, ji + 1)], vg[(ii + 1, ji)], vg[(ii, ji)]))
    tmesh = bpy.data.meshes.new("FSBTerrainUnderlay")
    bm.to_mesh(tmesh); bm.free()
    tmat = bpy.data.materials.new("GrassGroundQA")
    tmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.24, 0.11, 1.0)
    tmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    tmesh.materials.append(tmat)
    tobj = bpy.data.objects.new("FSBTerrainUnderlay", tmesh)
    bpy.context.collection.objects.link(tobj)

    # 2. Exact FSB rendered ground road triangles (mat==0 asphalt!)
    rbm = bmesh.new()
    for tid, tri in enumerate(sampler.tris):
        if sampler.tri_mats[tid] != 0:
            continue
        pts = [Vector((float(tri[k, 0]) - anc_wx, -(float(tri[k, 2]) - anc_wz), float(tri[k, 1]) - anc_y + 0.04)) for k in range(3)]
        try:
            vs = [rbm.verts.new(p) for p in pts]
            rbm.faces.new(vs)
        except ValueError:
            pass
    rmesh = bpy.data.meshes.new("FSBLiveRoadsQA")
    rbm.to_mesh(rmesh); rbm.free()
    rmat = bpy.data.materials.new("LiveRoadAsphaltQA")
    rmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.115, 0.125, 1.0)
    rmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.84
    rmesh.materials.append(rmat)
    robj = bpy.data.objects.new("FSBLiveRoadsQA", rmesh)
    bpy.context.collection.objects.link(robj)

    # 3. Tram 5/6/7 steel rails in ROI for instant corridor visual context
    rails_path = os.path.join(MAP_DIR, "rails.json.gz")
    if os.path.exists(rails_path):
        with gzip.open(rails_path, "rt", encoding="utf-8") as f:
            rdata = json.load(f)
        tbm = bmesh.new()
        for r in rdata.get("rails", []):
            p = r.get("p", [])
            pts = [(p[i], p[i + 2]) for i in range(0, len(p) - 2, 3)]
            if not any(x0 - 20 <= px <= x1 + 20 and z0 - 20 <= pz <= z1 + 20 for px, pz in pts):
                continue
            for k in range(len(pts) - 1):
                ax, az = pts[k]; bx, bz = pts[k + 1]
                dx, dz = bx - ax, bz - az
                ln = math.hypot(dx, dz)
                if ln < 0.2:
                    continue
                nx, nz = -dz / ln * 0.65, dx / ln * 0.65
                ya = sampler.surface_y(ax, az, mode="road") - anc_y + 0.08
                yb = sampler.surface_y(bx, bz, mode="road") - anc_y + 0.08
                for sgn in (-1.0, 1.0):
                    o1 = sgn * 0.72
                    for w_off in (-0.06, 0.06):
                        pass
                    p0 = Vector((ax + (o1 - 0.07) * nx / 0.65 - anc_wx, -(az + (o1 - 0.07) * nz / 0.65 - anc_wz), ya))
                    p1 = Vector((ax + (o1 + 0.07) * nx / 0.65 - anc_wx, -(az + (o1 + 0.07) * nz / 0.65 - anc_wz), ya))
                    p2 = Vector((bx + (o1 + 0.07) * nx / 0.65 - anc_wx, -(bz + (o1 + 0.07) * nz / 0.65 - anc_wz), yb))
                    p3 = Vector((bx + (o1 - 0.07) * nx / 0.65 - anc_wx, -(bz + (o1 - 0.07) * nz / 0.65 - anc_wz), yb))
                    try:
                        tbm.faces.new([tbm.verts.new(v) for v in (p0, p1, p2, p3)])
                    except ValueError:
                        pass
        rail_mesh = bpy.data.meshes.new("TramRailsQA")
        tbm.to_mesh(rail_mesh); tbm.free()
        rail_mat = bpy.data.materials.new("TramSteelQA")
        rail_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.50, 0.54, 1.0)
        rail_mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
        rail_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
        rail_mesh.materials.append(rail_mat)
        bpy.context.collection.objects.link(bpy.data.objects.new("TramRailsQA", rail_mesh))


def apply_drivesim_night_window_shader():
    """
    Simulates DriveSim C++ LandmarkRenderer's exact pixel-level glass-only night glow on
    THA7WindowAtlasDE ONLY! Dark glass pixels emit warm residential interior light; bright
    white PVC window frames/mullions stay unlit; SpandrelPanelDE, GarageDoorSteelDE, and
    ShopFrontFasciaDE stay strictly 0 emission!
    """
    for mat in bpy.data.materials:
        if "THA7WindowAtlasDE" not in mat.name or not getattr(mat, "node_tree", None):
            continue
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        tex = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
        if not bsdf or not tex:
            continue

        # Convert Base Color luminance -> glass mask (white PVC frames have luma > 0.36 -> 0 emission;
        # dark glass panes have luma < 0.24 -> glowing warm tungsten interior!)
        rgb2bw = nodes.new("ShaderNodeRGBToBW")
        links.new(tex.outputs["Color"], rgb2bw.inputs["Color"])

        # Invert & threshold cleanly so ONLY dark interior glass panes glow!
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.16
        ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.30
        ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        links.new(rgb2bw.outputs["Val"], ramp.inputs["Fac"])

        # Subtle per-window warm indoor room variation via World Object/Position noise
        geo = nodes.new("ShaderNodeNewGeometry")
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 0.32
        vor.inputs["Randomness"].default_value = 0.0
        links.new(geo.outputs["Position"], vor.inputs["Vector"])

        room_ramp = nodes.new("ShaderNodeValToRGB")
        room_ramp.color_ramp.elements[0].position = 0.32
        room_ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1.0)  # ~32% rooms dark/asleep
        e_mid = room_ramp.color_ramp.elements.new(0.45)
        e_mid.color = (0.85, 0.85, 0.85, 1.0)
        room_ramp.color_ramp.elements[-1].position = 0.82
        room_ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(vor.outputs["Color"], room_ramp.inputs["Fac"])

        mul = nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        links.new(ramp.outputs["Color"], mul.inputs[0])
        links.new(room_ramp.outputs["Color"], mul.inputs[1])

        scale = nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = 4.2
        links.new(mul.outputs["Value"], scale.inputs[0])

        bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.36, 1.0)
        links.new(scale.outputs["Value"], bsdf.inputs["Emission Strength"])


def render_camera(scene, cam_pos, target_pos, lens, out_path):
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_pos)
    direction = Vector(target_pos) - Vector(cam_pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered QHD preview: {out_path}")


def load_sector_glb(sec):
    glb_path = os.path.join(GAME_LANDMARKS_DIR, sec["glb"])
    bpy.ops.import_scene.gltf(filepath=glb_path)


def main():
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    by_id = {s["id"]: s for s in plan["sectors"]}

    def w2s(smp, wx, wz, dz):
        return (wx - smp.anc_wx, -(wz - smp.anc_wz), smp.hgt_at(wx, wz) - smp.anc_y + dz)

    # ==========================================================================
    # QA 1: DAYTIME STREET CORRIDOR — Niederzwehren South / Frankfurter Strasse (B3)
    # ==========================================================================
    sec_b3 = by_id["kassel_niederzwehren_south_b3"]
    roi = sec_b3["roi"]
    sampler = FSBSurfaceSampler([tuple(t) for t in sec_b3["tiles"]], sec_b3["anchor"][0], sec_b3["anchor"][1],
                                roi=(roi[0] - 40, roi[1] + 40, roi[2] - 40, roi[3] + 40))
    scene = setup_eevee(is_night=False)
    build_fsb_terrain_and_roads(sec_b3, sampler)
    load_sector_glb(sec_b3)
    render_camera(
        scene,
        cam_pos=w2s(sampler, 4348.0, -3278.0, 8.5),
        target_pos=w2s(sampler, 4445.0, -3335.0, 6.5),
        lens=30.0,
        out_path=os.path.join(QA_DIR, "qa_01_day_street_corridor.png"),
    )

    # ==========================================================================
    # QA 2: DAYTIME INNENHOF GARAGE & PARKING COURTYARD — Brueckenhof Surroundings
    # ==========================================================================
    sec_bh = by_id["kassel_brueckenhof_surroundings"]
    roi = sec_bh["roi"]
    sampler = FSBSurfaceSampler([tuple(t) for t in sec_bh["tiles"]], sec_bh["anchor"][0], sec_bh["anchor"][1],
                                roi=(roi[0] - 40, roi[1] + 40, roi[2] - 40, roi[3] + 40))
    scene = setup_eevee(is_night=False)
    build_fsb_terrain_and_roads(sec_bh, sampler)
    load_sector_glb(sec_bh)
    render_camera(
        scene,
        cam_pos=w2s(sampler, 3007.0, -3114.0, 10.5),
        target_pos=w2s(sampler, 3022.0, -3094.0, 2.5),
        lens=28.0,
        out_path=os.path.join(QA_DIR, "qa_02_day_innenhof_courtyard.png"),
    )

    # ==========================================================================
    # QA 3: DUSK / NIGHT GLASS-ONLY WINDOWS — Mattenberg / Kronenacker / Altenbaunaer Str.
    # ==========================================================================
    sec_mt = by_id["kassel_mattenberg_kronenacker"]
    roi = sec_mt["roi"]
    sampler = FSBSurfaceSampler([tuple(t) for t in sec_mt["tiles"]], sec_mt["anchor"][0], sec_mt["anchor"][1],
                                roi=(roi[0] - 40, roi[1] + 40, roi[2] - 40, roi[3] + 40))
    scene = setup_eevee(is_night=True)
    build_fsb_terrain_and_roads(sec_mt, sampler)
    load_sector_glb(sec_mt)
    apply_drivesim_night_window_shader()
    render_camera(
        scene,
        cam_pos=w2s(sampler, 2968.0, -2382.0, 11.5),
        target_pos=w2s(sampler, 2908.0, -2392.0, 6.0),
        lens=28.0,
        out_path=os.path.join(QA_DIR, "qa_03_dusk_night_windows.png"),
    )


if __name__ == "__main__":
    main()

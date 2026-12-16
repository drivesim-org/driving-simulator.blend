# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Volkswagen Werk Kassel (Baunatal).
Imports all 7 exported game GLBs at their EXACT landmarks.json world coordinates
on top of the real DriveSim terrain mesh (vw_werk_terrain_grid.json) plus subtle
road-corridor reference strips from vw_werk_roads_rails.json, and renders 6 QHD
verification screenshots into vw_werk_preview/.

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "vw_werk_terrain_grid.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "vw_werk_roads_rails.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vw_werk_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from vw_werk_common import ANCHORS, terrain_h, main_wxz, otc_wxz

# Scene center origin at main plant center
ORG_X, ORG_Z = 2350.0, -400.0
ORG_Y = terrain_h(ORG_X, ORG_Z)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.10

    # Crisp Hessian daylight sky
    world = bpy.data.worlds.new("BaunatalDaySky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.78, 0.86, 0.96, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08)
    e0.color = (0.58, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.22, 0.48, 0.88, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80
    ramp.color_ramp.elements[-1].color = (0.08, 0.25, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm midday Hessian sunlight from SSW (casting crisp sawtooth & chimney shadows!)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.6
    sun.color = (1.0, 0.96, 0.89)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(46), 0.0, math.radians(142))
    scene.collection.objects.link(so)

    # Subtle cool sky bounce fill from north (shadowless so main sun gets 100% EEVEE shadow atlas!)
    fill = bpy.data.lights.new("NorthFill", "SUN")
    fill.energy = 1.15
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("NorthFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(-35))
    scene.collection.objects.link(fo)
    return scene


def build_terrain_and_road_underlay():
    """Builds exact DriveSim terrain mesh + reference road strips (preview-only) for grounding checks."""
    with open(TERRAIN_JSON, "r") as f:
        tg = json.load(f)
    nx, nz = tg["nx"], tg["nz"]
    x0, z0, step = tg["x0"], tg["z0"], tg["step"]
    H = tg["heights"]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Subsample every 3rd native 5m point (15m mesh) across 2200x2400m area -> super fast clean terrain
    xs = list(range(0, nx, 3))
    zs = list(range(0, nz, 3))
    vgrid = {}
    for ji, j in enumerate(zs):
        wz = z0 + j * step
        for ii, i in enumerate(xs):
            wx = x0 + i * step
            vgrid[(ii, ji)] = bm.verts.new(w_to_scene(wx, wz, H[j][i] - 0.04))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            f_bm = bm.faces.new((vgrid[(ii, ji + 1)], vgrid[(ii + 1, ji + 1)],
                                 vgrid[(ii + 1, ji)], vgrid[(ii, ji)]))
            for lp in f_bm.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 24.0, lp.vert.co.y / 24.0)
    mesh = bpy.data.meshes.new("DriveSimTerrain")
    bm.to_mesh(mesh)
    bm.free()

    mat_g = bpy.data.materials.new("PreviewTerrainGrass")
    mn, ml = mat_g.node_tree.nodes, mat_g.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "vw_grass_verge.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat_g)
    # Material slot 1: Industrial concrete/asphalt yard cover matching DriveSim .fsb cover inside plant!
    mat_ind = bpy.data.materials.new("PreviewIndustrialYard")
    in_n, in_l = mat_ind.node_tree.nodes, mat_ind.node_tree.links
    in_bsdf = in_n["Principled BSDF"]
    in_bsdf.inputs["Roughness"].default_value = 0.88
    t_in = in_n.new("ShaderNodeTexImage")
    t_in.image = bpy.data.images.load(os.path.join(TEX_DIR, "vw_asphalt_yard.jpg"), check_existing=True)
    in_l.new(t_in.outputs["Color"], in_bsdf.inputs["Base Color"])
    mesh.materials.append(mat_ind)

    # Paint terrain faces inside the real VW Werk & OTC 1 industrial footprint with industrial asphalt
    from vw_werk_common import MAIN_OX, MAIN_OZ, MAIN_UX, MAIN_UZ, MAIN_VX, MAIN_VZ, OTC_OX, OTC_OZ, OTC_UX, OTC_UZ, OTC_VX, OTC_VZ
    for poly in mesh.polygons:
        c = poly.center
        wx = ORG_X + c.x
        wz = ORG_Z - c.y
        dx, dz = wx - MAIN_OX, wz - MAIN_OZ
        u = dx * MAIN_UX + dz * MAIN_UZ
        v = dx * MAIN_VX + dz * MAIN_VZ
        odx, odz = wx - OTC_OX, wz - OTC_OZ
        ou = odx * OTC_UX + odz * OTC_UZ
        ov = odx * OTC_VX + odz * OTC_VZ
        in_main = (-20 <= u <= 1255 and -45 <= v <= 1220) or (180 <= u <= 605 and -160 <= v <= -50)
        in_otc = (-115 <= ou <= 645 and -370 <= ov <= 430)
        if in_main or in_otc:
            poly.material_index = 1

    obj = bpy.data.objects.new("DriveSimTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # Plant industrial asphalt apron + major road ribbons (preview-only context!)
    if os.path.exists(ROADS_RAILS_JSON):
        with open(ROADS_RAILS_JSON, "r") as f:
            rr = json.load(f)
        bm_r = bmesh.new()
        for rd in rr["roads"]:
            pts = rd["pts"]
            if len(pts) < 2:
                continue
            hw = max(3.5, rd.get("w", 6.0) * 0.65)
            for k in range(len(pts) - 1):
                x0r, y0r, z0r = pts[k]
                x1r, y1r, z1r = pts[k + 1]
                dx, dz = x1r - x0r, z1r - z0r
                dl = math.hypot(dx, dz)
                if dl < 0.5:
                    continue
                nxr, nzr = -dz / dl * hw, dx / dl * hw
                g0 = terrain_h(x0r, z0r) + 0.14
                g1 = terrain_h(x1r, z1r) + 0.14
                v0 = bm_r.verts.new(w_to_scene(x0r - nxr, z0r - nzr, g0))
                v1 = bm_r.verts.new(w_to_scene(x1r - nxr, z1r - nzr, g1))
                v2 = bm_r.verts.new(w_to_scene(x1r + nxr, z1r + nzr, g1))
                v3 = bm_r.verts.new(w_to_scene(x0r + nxr, z0r + nzr, g0))
                try:
                    bm_r.faces.new((v0, v1, v2, v3))
                except ValueError:
                    pass
        rm = bpy.data.meshes.new("PreviewRoads")
        bm_r.to_mesh(rm)
        bm_r.free()
        mat_r = bpy.data.materials.new("PreviewAsphalt")
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.16, 1.0)
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
        rm.materials.append(mat_r)
        ro = bpy.data.objects.new("PreviewRoads", rm)
        bpy.context.scene.collection.objects.link(ro)


def place_all_glbs():
    """Imports all 7 exported game GLBs at their exact landmarks.json world coordinates."""
    for stem, (ax, az) in ANCHORS.items():
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        if not os.path.exists(glb_p):
            print(f"[WARN] Missing GLB: {glb_p}")
            continue
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        new_objs = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in new_objs if o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = terrain_h(ax, az)
        holder.location = w_to_scene(ax, az, ay)
        print(f"[LOAD] Placed {stem}.glb at world ({ax:.1f}, {ay:.2f}, {az:.1f})")


def set_cam(cam_obj, eye_wxz, eye_h, tgt_wxz, tgt_h, lens=28.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    ey = terrain_h(ex, ez) + eye_h
    ty = terrain_h(tx, tz) + tgt_h
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 5000.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_and_road_underlay()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 6 crisp 2560x1440 QHD verification views matching real satellite, 3D oblique & Street View angles!
    shots = [
        # 1. Wide dramatic oblique aerial from SW looking NE across entire VW Werk Kassel complex
        ("01_aerial_full_plant_sw.png",
         (1420.0, 260.0), 390.0, (2380.0, -340.0), 15.0, 26.0),
        # 2. Opposite dramatic oblique aerial from NE/E looking SW across OTC 1, solar array, Kraftwerk & halls
        ("02_aerial_full_plant_ne.png",
         (3420.0, -520.0), 420.0, (2420.0, 60.0), 18.0, 26.0),
        # 3. Street View at Dr.-Rudolf-Leiding-Platz / Tor 1 / Nordrandbau / Skybridge / full VOLKSWAGEN sign!
        ("03_streetview_tor1_verwaltung.png",
         main_wxz(674.0, -158.0), 4.6, main_wxz(572.0, -24.0), 15.0, 19.5),
        # 4. Street View along Porschestrasse / Weststrasse: Halle 1 orange-banded towers, VW logo & HI-CUBE railcars!
        ("04_streetview_halls_vw_logo.png",
         main_wxz(-46.0, 162.0), 3.6, main_wxz(46.0, 126.0), 10.5, 22.0),
        # 5. Close-up of VW-Kraftwerk (brick hall, 2x3 cooling fans, twin stacks, mint tanks, clean pipe bridges & rail yard!)
        ("05_loading_bays_kraftwerk_detail.png",
         main_wxz(955.0, 815.0), 66.0, main_wxz(1055.0, 625.0), 18.0, 28.0),
        # 6. A49 Autobahn east approach & iconic skyline: Halle 4 VW emblem & banner, Kraftwerk stacks & 35.5 m OTC 1 silos!
        ("06_parkhaus_and_a49_skyline.png",
         (3015.0, -360.0), 34.0, (2610.0, 110.0), 18.0, 23.0),
    ]

    only_prefixes = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_prefixes = tuple(a.split("=", 1)[1].split(","))

    for fname, eye, eh, tgt, th, lens in shots:
        if only_prefixes and not fname.startswith(only_prefixes):
            continue
        set_cam(cam_obj, eye, eh, tgt, th, lens)
        out_p = os.path.join(PREVIEW_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[QHD-RENDER] Saved {out_p}")


if __name__ == "__main__":
    main()

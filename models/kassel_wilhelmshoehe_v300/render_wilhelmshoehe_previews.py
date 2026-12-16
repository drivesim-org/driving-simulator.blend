# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Wave 6 — Crown Jewel of Kassel:
  - ICE Bahnhof Kassel-Wilhelmshoehe
  - Wilhelmshoeher Allee West & Bad Wilhelmshoehe Gruenderzeit Boulevard
  - Schloss Wilhelmshoehe (UNESCO World Heritage)
  - Herkules Monument, Oktogon & Baroque Wasserkaskaden

Imports all 4 exported game GLBs at their EXACT landmarks.json world coordinates
on top of the full 4.5 km DriveSim terrain mesh (wilhelmshoehe_terrain_grid.json)
plus road & rail reference strips (wilhelmshoehe_roads_rails.json), and renders
4 crisp QHD verification screenshots into kassel_wilhelmshoehe_preview/.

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wilhelmshoehe_terrain_grid.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wilhelmshoehe_roads_rails.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wilhelmshoehe_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from wilhelmshoehe_common import ANCHORS, terrain_h

ORG_X, ORG_Z = 1200.0, -6900.0
ORG_Y = terrain_h(ORG_X, ORG_Z)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "1024"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.06

    # Crisp golden-hour Hessian daylight sky illuminating East-facing Schloss & Herkules facades!
    world = bpy.data.worlds.new("KasselBergparkSky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.80, 0.88, 0.97, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08)
    e0.color = (0.56, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.20, 0.46, 0.86, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80
    ramp.color_ramp.elements[-1].color = (0.07, 0.24, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm morning/midday sunlight from SE (illuminating East Schloss portico, Kaskaden & Herkules!)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.7
    sun.color = (1.0, 0.95, 0.87)
    sun.angle = math.radians(1.5)
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.08
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(46), 0.0, math.radians(-128))
    scene.collection.objects.link(so)

    # Cool sky bounce fill from NW (shadowless -> zero EEVEE shadow buffer exhaustion!)
    fill = bpy.data.lights.new("SkyFill", "SUN")
    fill.energy = 1.2
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("SkyFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(45))
    scene.collection.objects.link(fo)
    return scene


def build_terrain_and_roads():
    with open(TERRAIN_JSON, "r") as f:
        tg = json.load(f)
    nx, nz = tg["nx"], tg["nz"]
    x0, z0, step = tg["x0"], tg["z0"], tg["step"]
    H = tg["heights"]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Subsample every 3rd 5m point (15m mesh across 4500x1100m -> 300x74 quads!)
    xs = list(range(0, nx, 3))
    zs = list(range(0, nz, 3))
    vgrid = {}
    for ji, j in enumerate(zs):
        wz = z0 + j * step
        for ii, i in enumerate(xs):
            wx = x0 + i * step
            vgrid[(ii, ji)] = bm.verts.new(w_to_scene(wx, wz, H[j][i] - 0.06))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            f_bm = bm.faces.new((vgrid[(ii, ji + 1)], vgrid[(ii + 1, ji + 1)],
                                 vgrid[(ii + 1, ji)], vgrid[(ii, ji)]))
            for lp in f_bm.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 24.0, lp.vert.co.y / 24.0)

    mesh = bpy.data.meshes.new("DriveSimTerrain")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    mat_g = bpy.data.materials.new("PreviewBergparkGrass")
    mn, ml = mat_g.node_tree.nodes, mat_g.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "kw_grass.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat_g)

    mat_urb = bpy.data.materials.new("PreviewUrbanPaving")
    un, ul = mat_urb.node_tree.nodes, mat_urb.node_tree.links
    ubsdf = un["Principled BSDF"]
    ubsdf.inputs["Roughness"].default_value = 0.88
    tu = un.new("ShaderNodeTexImage")
    tu.image = bpy.data.images.load(os.path.join(TEX_DIR, "kw_asphalt.jpg"), check_existing=True)
    ul.new(tu.outputs["Color"], ubsdf.inputs["Base Color"])
    mesh.materials.append(mat_urb)

    # Paint Bahnhofsplatz & ICE trackbed apron with urban paving
    for poly in mesh.polygons:
        c = poly.center
        wx = ORG_X + c.x
        wz = ORG_Z - c.y
        if 3020.0 <= wx <= 3275.0 and -6795.0 <= wz <= -6475.0:
            poly.material_index = 1

    obj = bpy.data.objects.new("DriveSimTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # Road & rail reference ribbons
    if os.path.exists(ROADS_RAILS_JSON):
        with open(ROADS_RAILS_JSON, "r") as f:
            rr = json.load(f)
        bm_r = bmesh.new()
        for rd in rr.get("roads", []):
            pts = rd["pts"]
            if len(pts) < 2:
                continue
            hw = max(3.0, rd.get("w", 6.0) * 0.62)
            for k in range(len(pts) - 1):
                x0r, y0r, z0r = pts[k]
                x1r, y1r, z1r = pts[k + 1]
                dx, dz = x1r - x0r, z1r - z0r
                dl = math.hypot(dx, dz)
                if dl < 0.5 or dl > 85.0:
                    continue
                nxr, nzr = -dz / dl * hw, dx / dl * hw
                g0 = terrain_h(x0r, z0r) + 0.12
                g1 = terrain_h(x1r, z1r) + 0.12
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
        mat_r = bpy.data.materials.new("PreviewRoadAsphalt")
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.16, 1.0)
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
        rm.materials.append(mat_r)
        ro = bpy.data.objects.new("PreviewRoads", rm)
        bpy.context.scene.collection.objects.link(ro)


def place_all_glbs():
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
        print(f"[LOAD] Placed {stem}.glb at ({ax:.1f}, {ay:.2f}, {az:.1f})")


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
    cam_obj.data.clip_end = 7000.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_and_roads()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 4 iconic 2560x1440 QHD verification views matching our real Wikimedia & Esri references!
    shots = [
        # 1. ICE Bahnhof Kassel-Wilhelmshoehe Hub (matching DJI 0315.jpg aerial!):
        #    Kasseler Dach w/ 42 skylight domes, KVG Tram hub, ochre Querbahnsteig, 3 arched ICE canopies,
        #    2 white DB ICE 4 trains, Atrium, and Wilhelmshoeher Allee -> Schloss -> Herkules on skyline!
        ("01_bahnhof_wilhelmshoehe_ice_hub.png",
         (3305.0, -6805.0), 66.0, (3110.0, -6705.0), 12.0, 21.5),

        # 2. Wilhelmshoeher Allee West & Bad Wilhelmshoehe Street View:
        #    Clear driver-lane viewpoint down central KVG Tram 1 cobblestone trackbed + catenary + Tram 1 stop,
        #    Gruenderzeit villas w/ 22cm recessed windows, 3D Erker bay windows & mansard roofs, Schloss & Herkules ahead!
        ("02_wilhelmshoeher_allee_villas_sv.png",
         (2565.0, -6814.5), 4.6, (2290.0, -6838.5), 8.5, 25.0),

        # 3. Schloss Wilhelmshoehe UNESCO Hero View:
        #    Rose-ochre sandstone Corps de Logis, 6-column Ionic portico + gilded 'WILHELMVS I EL CONDIDIT'
        #    pediment, rooftop urn Attika, copper-green cupola, curved galleries, Kirchfluegel & Weissensteinfluegel,
        #    Ballhaus, reflecting Lac lake & Herkules/Kaskaden rising behind on Habichtswald!
        ("03_schloss_wilhelmshoehe_hero.png",
         (1218.0, -6838.0), 42.0, (1005.0, -6932.0), 15.0, 26.5),

        # 4. Herkules, Oktogon & Baroque Wasserkaskaden Panorama (matching 05_wiki_kaskaden_1.jpg!):
        #    Neptunbassin & organic volcanic cliff waterfall foreground -> 360m stepped foaming Wasserkaskaden +
        #    3 basins + Habichtswald conifers -> dark volcanic-tuff Oktogon, Pyramid & copper-green Herkules!
        ("04_herkules_oktogon_kaskaden_panorama.png",
         (-22.0, -6992.0), 40.0, (-565.0, -7048.0), 38.0, 26.5),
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

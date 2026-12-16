# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Wave 8:
  - Loewenburg Castle (UNESCO Bergpark Wilhelmshoehe)
  - Kongress Palais Kassel / Stadthalle + Stadtgarten + KVG Tram 4
  - Bebelplatz & Friedrich-Ebert-Strasse (Vorderer Westen) + Friedenskirche

Imports all 3 new Wave 8 GLBs PLUS Wave 6 Bergpark/Wilhelmshoehe neighbors
(kassel_bahnhof_wilhelmshoehe, kassel_wilhelmshoeher_allee_west,
kassel_schloss_wilhelmshoehe, kassel_herkules_oktogon_kaskaden) onto a combined
DriveSim terrain underlay so shot 04 verifies the unbroken Vorderer Westen ->
ICE Bahnhof -> Schloss Wilhelmshoehe -> Loewenburg -> Herkules panorama!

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "vorderer_westen_terrain_grid.json")
ROADS_JSON = os.path.join(SCRIPT_DIR, "vorderer_westen_roads_rails.json")
W6_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wilhelmshoehe_v300"
W6_TERRAIN_JSON = os.path.join(W6_DIR, "wilhelmshoehe_terrain_grid.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_vorderer_westen_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from vorderer_westen_common import ANCHORS

with open(TERRAIN_JSON, "r") as _f:
    _VW8_TG = json.load(_f)
with open(W6_TERRAIN_JSON, "r") as _f:
    _W6_TG = json.load(_f)


def _sample(tg, wx, wz):
    fx = (wx - tg["x0"]) / tg["step"]
    fz = (wz - tg["z0"]) / tg["step"]
    nx, nz = tg["nx"], tg["nz"]
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx, tz = max(0.0, min(1.0, fx - ix)), max(0.0, min(1.0, fz - iz))
    h = tg["heights"]
    h00, h10, h01, h11 = h[iz][ix], h[iz][ix + 1], h[iz + 1][ix], h[iz + 1][ix + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def combined_h(wx, wz):
    if _VW8_TG["x0"] + 10 <= wx <= _VW8_TG["x0"] + (_VW8_TG["nx"] - 1) * _VW8_TG["step"] - 10 and \
       _VW8_TG["z0"] + 10 <= wz <= _VW8_TG["z0"] + (_VW8_TG["nz"] - 1) * _VW8_TG["step"] - 10:
        return _sample(_VW8_TG, wx, wz)
    return _sample(_W6_TG, wx, wz)


ORG_X, ORG_Z = 2800.0, -6850.0
ORG_Y = combined_h(ORG_X, ORG_Z)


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

    world = bpy.data.worlds.new("KasselVordererWestenSky")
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
    e0 = ramp.color_ramp.elements.new(0.08); e0.color = (0.56, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28); e1.color = (0.20, 0.46, 0.86, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80; ramp.color_ramp.elements[-1].color = (0.07, 0.24, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm midday sunlight from SSE (illuminating South-facing Kongress Palais portico, Loewenburg & Bebelplatz!)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.7
    sun.color = (1.0, 0.95, 0.87)
    sun.angle = math.radians(1.5)
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.08
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(46), 0.0, math.radians(-145))
    scene.collection.objects.link(so)

    fill = bpy.data.lights.new("SkyFill", "SUN")
    fill.energy = 1.2
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("SkyFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(35))
    scene.collection.objects.link(fo)
    return scene


def build_terrain_and_roads():
    step = 20.0
    xs = [float(x) for x in range(-800, 5120, int(step))]
    zs = [float(z) for z in range(-7300, -6220, int(step))]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vgrid = {}
    for ji, wz in enumerate(zs):
        for ii, wx in enumerate(xs):
            vgrid[(ii, ji)] = bm.verts.new(w_to_scene(wx, wz, combined_h(wx, wz) - 0.06))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            f_bm = bm.faces.new((vgrid[(ii, ji + 1)], vgrid[(ii + 1, ji + 1)], vgrid[(ii + 1, ji)], vgrid[(ii, ji)]))
            for lp in f_bm.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 24.0, lp.vert.co.y / 24.0)
    mesh = bpy.data.meshes.new("DriveSimTerrain")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    mat_g = bpy.data.materials.new("PreviewGrass")
    mn, ml = mat_g.node_tree.nodes, mat_g.node_tree.links
    mn["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "vw8_grass.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], mn["Principled BSDF"].inputs["Base Color"])
    mesh.materials.append(mat_g)
    obj = bpy.data.objects.new("DriveSimTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)

    if os.path.exists(ROADS_JSON):
        with open(ROADS_JSON, "r") as f:
            rr = json.load(f)
        bm_r = bmesh.new()
        for rd in rr.get("roads", []):
            pts = rd["pts"]
            if len(pts) < 2:
                continue
            hw = max(3.0, rd.get("w", 6.0) * 0.62)
            for k in range(len(pts) - 1):
                x0r, _, z0r = pts[k]
                x1r, _, z1r = pts[k + 1]
                dx, dz = x1r - x0r, z1r - z0r
                dl = math.hypot(dx, dz)
                if dl < 0.5 or dl > 85.0:
                    continue
                nxr, nzr = -dz / dl * hw, dx / dl * hw
                g0, g1 = combined_h(x0r, z0r) + 0.12, combined_h(x1r, z1r) + 0.12
                try:
                    bm_r.faces.new((
                        bm_r.verts.new(w_to_scene(x0r - nxr, z0r - nzr, g0)),
                        bm_r.verts.new(w_to_scene(x1r - nxr, z1r - nzr, g1)),
                        bm_r.verts.new(w_to_scene(x1r + nxr, z1r + nzr, g1)),
                        bm_r.verts.new(w_to_scene(x0r + nxr, z0r + nzr, g0)),
                    ))
                except ValueError:
                    pass
        rm = bpy.data.meshes.new("PreviewRoads")
        bm_r.to_mesh(rm)
        bm_r.free()
        mat_r = bpy.data.materials.new("PreviewRoadAsphalt")
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.16, 1.0)
        mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
        rm.materials.append(mat_r)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("PreviewRoads", rm))


def place_all_glbs():
    # Our 3 Wave 8 GLBs + Wave 6 Bergpark/Bahnhof neighbors for true panorama verification!
    all_anchors = dict(ANCHORS)
    all_anchors.update({
        "kassel_bahnhof_wilhelmshoehe":     (3140.0, -6720.0),
        "kassel_wilhelmshoeher_allee_west": (2390.0, -6830.0),
        "kassel_schloss_wilhelmshoehe":     (1015.0, -6935.0),
        "kassel_herkules_oktogon_kaskaden": (-597.5, -7050.0),
    })
    for stem, (ax, az) in all_anchors.items():
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        if not os.path.exists(glb_p):
            continue
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        new_objs = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in new_objs if o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = combined_h(ax, az)
        holder.location = w_to_scene(ax, az, ay)
        print(f"[LOAD] Placed {stem}.glb at ({ax:.1f}, {ay:.2f}, {az:.1f})")


def set_cam(cam_obj, eye_wxz, eye_h, tgt_wxz, tgt_h, lens=28.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    p_eye = w_to_scene(ex, ez, combined_h(ex, ez) + eye_h)
    p_tgt = w_to_scene(tx, tz, combined_h(tx, tz) + tgt_h)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 8500.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_and_roads()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        # 1. Loewenburg Castle Hero View (SE oblique looking NW across drawbridge, crenellated Bergfried keep,
        #    Gothic Burgkapelle w/ stained glass & white/slate Dachreiter spire, stepped gables & Herkules behind!)
        ("01_loewenburg_castle_bergpark_hero.png",
         (556.0, -6486.0), 28.0, (486.0, -6544.0), 13.0, 28.0),

        # 2. Kongress Palais Kassel / Stadthalle Hero View (symmetrical unobstructed axis down blooming Stadtgarten
        #    rose mall -> KVG Tram 4 & Holger-Boerner-Platz fountains -> 6-column portico, cupola & 49m tower!)
        ("02_kongress_palais_stadthalle_hero.png",
         (4115.0, -6992.0), 19.0, (4115.0, -7145.0), 14.0, 21.0),

        # 3. Bebelplatz & Vorderer Westen Street View (open Friedrich-Ebert-Strasse boulevard looking WNW across
        #    cobblestone Bebelplatz market square, fountain, Litfasssaeule, KVG Tram 4/8 shelters & tram, ornate
        #    Gruenderzeit blocks w/ striped cafe awnings & 40m twin-tower copper-spired Friedenskirche!)
        ("03_bebelplatz_vorderer_westen_sv.png",
         (4708.5, -7083.0), 7.8, (4620.0, -7088.0), 13.5, 21.0),

        # 4. Grand Vorderer Westen -> ICE Bahnhof -> Bergpark Panorama Aerial!
        #    High oblique framing Bebelplatz + Friedenskirche + Kongress Palais + ICE Bahnhof Wilhelmshoehe +
        #    Wilhelmshoeher Allee + Schloss Wilhelmshoehe + Loewenburg + Herkules Monument on Habichtswald!
        ("04_vorderer_westen_to_bergpark_aerial.png",
         (4945.0, -7035.0), 205.0, (3950.0, -7035.0), 22.0, 23.0),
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

# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Baunatal-Nord Connecting Corridor
(Parkstadion Baunatal + AquaPark Baunatal + Rundsporthalle connection +
Heinrich-Nordhoff-Strasse / Altenbauna + Porschestrasse VW-Werk Gateway).

Imports all 4 exported Baunatal-Nord game GLBs PLUS all neighboring DriveSim
landmarks (Rundsporthalle friedrich_ebert_allee_6, altenritter_strasse_*,
heinrich_nordhoff_strasse_*, baunatal_cineplex_europaplatz, baunatal_stadthalle,
and Volkswagen Werk Kassel vw_werk_*) at their EXACT world coordinates on top of
the combined DriveSim terrain underlay, and renders 4 crisp QHD PNGs into
baunatal_nord_preview/.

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
GAME_ASSETS = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
GAME_LANDMARKS = os.path.join(GAME_ASSETS, "landmarks")
LANDMARKS_JSON = os.path.join(GAME_ASSETS, "landmarks.json")
BN_TERRAIN_JSON = os.path.join(SCRIPT_DIR, "baunatal_nord_terrain_grid.json")
BN_ROADS_JSON = os.path.join(SCRIPT_DIR, "baunatal_nord_roads_rails.json")
VW_DIR = "/home/user/Documents/driving-simulator.blend/models/vw_werk_baunatal_v300"
VW_TERRAIN_JSON = os.path.join(VW_DIR, "vw_werk_terrain_grid.json")
VW_ROADS_JSON = os.path.join(VW_DIR, "vw_werk_roads_rails.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_nord_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from baunatal_nord_common import ANCHORS

# Load BOTH DriveSim terrain grids (Baunatal-Nord X=-350..1900 + VW Werk X=1400..3600)
with open(BN_TERRAIN_JSON, "r") as _f:
    _BN_TG = json.load(_f)
with open(VW_TERRAIN_JSON, "r") as _f:
    _VW_TG = json.load(_f)


def _sample_grid(tg, wx, wz):
    fx = (wx - tg["x0"]) / tg["step"]
    fz = (wz - tg["z0"]) / tg["step"]
    nx, nz = tg["nx"], tg["nz"]
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    h = tg["heights"]
    h00, h10 = h[iz][ix], h[iz][ix + 1]
    h01, h11 = h[iz + 1][ix], h[iz + 1][ix + 1]
    return (h00 * (1.0 - tx) + h10 * tx) * (1.0 - tz) + (h01 * (1.0 - tx) + h11 * tx) * tz


def combined_terrain_h(wx, wz):
    if _BN_TG["x0"] <= wx <= _BN_TG["x0"] + (_BN_TG["nx"] - 1) * _BN_TG["step"] - 10.0 and \
       _BN_TG["z0"] <= wz <= _BN_TG["z0"] + (_BN_TG["nz"] - 1) * _BN_TG["step"] - 10.0:
        return _sample_grid(_BN_TG, wx, wz)
    return _sample_grid(_VW_TG, wx, wz)


# Scene reference origin centered across Baunatal-Nord -> VW Werk corridor
ORG_X, ORG_Z = 900.0, -560.0
ORG_Y = combined_terrain_h(ORG_X, ORG_Z)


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
    scene.view_settings.exposure = -0.08

    # Crisp bright Hessian summer sky
    world = bpy.data.worlds.new("BaunatalNordSky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.78, 0.87, 0.96, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08)
    e0.color = (0.56, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.20, 0.48, 0.88, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80
    ramp.color_ramp.elements[-1].color = (0.08, 0.25, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm midday sunlight from SSW casting crisp architectural shadow reveals
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.6
    sun.color = (1.0, 0.96, 0.89)
    sun.angle = math.radians(1.5)
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.08
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(45), 0.0, math.radians(140))
    scene.collection.objects.link(so)

    # Cool sky bounce fill from north (shadowless -> avoids EEVEE shadow buffer exhaustion!)
    fill = bpy.data.lights.new("NorthFill", "SUN")
    fill.energy = 1.15
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("NorthFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(-35))
    scene.collection.objects.link(fo)
    return scene


def build_terrain_and_roads():
    """Builds exact continuous DriveSim terrain (X=-320..3000, Z=-1250..+180) + road underlay."""
    step = 15.0
    xs = [x for x in range(-320, 3020, int(step))]
    zs = [z for z in range(-1400, 195, int(step))]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vgrid = {}
    for ji, wz in enumerate(zs):
        for ii, wx in enumerate(xs):
            wy = combined_terrain_h(float(wx), float(wz)) - 0.05
            vgrid[(ii, ji)] = bm.verts.new(w_to_scene(float(wx), float(wz), wy))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            f_bm = bm.faces.new((vgrid[(ii, ji + 1)], vgrid[(ii + 1, ji + 1)],
                                 vgrid[(ii + 1, ji)], vgrid[(ii, ji)]))
            for lp in f_bm.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 22.0, lp.vert.co.y / 22.0)

    mesh = bpy.data.meshes.new("DriveSimTerrain")
    bm.to_mesh(mesh)
    bm.free()

    mat_g = bpy.data.materials.new("PreviewGrass")
    mn, ml = mat_g.node_tree.nodes, mat_g.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "bn_grass.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat_g)

    mat_ind = bpy.data.materials.new("PreviewIndustrialYard")
    in_n, in_l = mat_ind.node_tree.nodes, mat_ind.node_tree.links
    in_bsdf = in_n["Principled BSDF"]
    in_bsdf.inputs["Roughness"].default_value = 0.88
    t_in = in_n.new("ShaderNodeTexImage")
    t_in.image = bpy.data.images.load(os.path.join(TEX_DIR, "bn_asphalt.jpg"), check_existing=True)
    in_l.new(t_in.outputs["Color"], in_bsdf.inputs["Base Color"])
    mesh.materials.append(mat_ind)

    # Paint VW Werk industrial footprint + dealership forecourts with industrial asphalt cover
    for poly in mesh.polygons:
        c = poly.center
        wx = ORG_X + c.x
        wz = ORG_Z - c.y
        if wx >= 1615.0 and -1100.0 <= wz <= 200.0:
            poly.material_index = 1
        elif 1474.0 <= wx <= 1598.0 and -1060.0 <= wz <= -760.0:
            poly.material_index = 1

    obj = bpy.data.objects.new("DriveSimTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # Road ribbons from both Baunatal-Nord and VW Werk map JSONs
    bm_r = bmesh.new()
    for r_json in (BN_ROADS_JSON, VW_ROADS_JSON):
        if not os.path.exists(r_json):
            continue
        with open(r_json, "r") as f:
            rr = json.load(f)
        for rd in rr.get("roads", []):
            pts = rd["pts"]
            if len(pts) < 2:
                continue
            hw = max(3.2, rd.get("w", 6.0) * 0.62)
            for k in range(len(pts) - 1):
                x0r, y0r, z0r = pts[k]
                x1r, y1r, z1r = pts[k + 1]
                if not (-320.0 <= x0r <= 3000.0 and -1250.0 <= z0r <= 180.0):
                    continue
                dx, dz = x1r - x0r, z1r - z0r
                dl = math.hypot(dx, dz)
                if dl < 0.5:
                    continue
                nxr, nzr = -dz / dl * hw, dx / dl * hw
                g0 = combined_terrain_h(x0r, z0r) + 0.14
                g1 = combined_terrain_h(x1r, z1r) + 0.14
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


def _import_glb_at(glb_path, name, ax, az, y_offset=0.0, yaw_deg=0.0, scale=1.0, ground_anchor=None):
    if not os.path.exists(glb_path):
        print(f"[WARN] Missing GLB: {glb_path}")
        return
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.context.scene.objects if o not in before]
    roots = [o for o in new_objs if o.parent is None]
    holder = bpy.data.objects.new(f"Anchor_{name}", None)
    bpy.context.scene.collection.objects.link(holder)
    for r in roots:
        r.parent = holder
    gx, gz = ground_anchor if ground_anchor else (ax, az)
    ay = combined_terrain_h(gx, gz) + y_offset
    holder.location = w_to_scene(ax, az, ay)
    holder.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    holder.scale = (scale, scale, scale)


def place_all_glbs():
    """Places our 4 new Baunatal-Nord GLBs + neighboring Stadtmitte, Rundsporthalle & VW Werk GLBs."""
    # 1. Our 4 new Baunatal-Nord Connecting Corridor GLBs
    for stem, (ax, az) in ANCHORS.items():
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        _import_glb_at(glb_p, stem, ax, az, 0.0, 0.0, 1.0, (ax, az))
        print(f"[LOAD-NEW] {stem}.glb at ({ax:.1f}, {az:.1f})")

    # 2. Existing neighboring landmarks from landmarks.json for genuine end-to-end stitch verification!
    with open(LANDMARKS_JSON, "r") as f:
        lm = json.load(f)
    skip_ids = set(ANCHORS.keys()) | {"baunatal_altenritter_west_connector"}
    loaded_n = 0
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid in skip_ids:
            continue
        bx, bz = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        # Load Baunatal Rundsporthalle, Altenritter Str., Heinrich-Nordhoff Str., Stadtmitte & VW Werk West/Center/Tor1!
        if -200.0 <= bx <= 2750.0 and -1150.0 <= bz <= 100.0:
            glb_rel = b.get("glb", "")
            glb_p = os.path.join(GAME_ASSETS, glb_rel)
            y_off = float(b.get("yOffset", 0.0))
            yaw = float(b.get("yawDeg", b.get("yaw", 0.0)))
            sc = float(b.get("scale", 1.0))
            ga = b.get("groundAnchor")
            _import_glb_at(glb_p, bid, bx, bz, y_off, yaw, sc, tuple(ga) if ga else None)
            loaded_n += 1
    print(f"[LOAD-CTX] Loaded {loaded_n} existing neighboring Baunatal & VW Werk GLBs for stitch verification!")


def set_cam(cam_obj, eye_wxz, eye_h, tgt_wxz, tgt_h, lens=28.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    ey = combined_terrain_h(ex, ez) + eye_h
    ty = combined_terrain_h(tx, tz) + tgt_h
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 5500.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_and_roads()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 4 crisp 2560x1440 QHD verification views
    shots = [
        # 1. Parkstadion Baunatal Hero Aerial: cable-stayed Haupttribuene (7 pylons, orange concourse),
        #    4 x 38m floodlights, 8-lane tartan oval, FIFA pitch + 3D goals, scoreboard, Tennishalle & 6 clay courts!
        ("01_parkstadion_aerial_hero.png",
         (138.0, -312.0), 98.0, (-56.0, -502.0), 10.0, 26.0),

        # 2. AquaPark Baunatal + Rundsporthalle Stitch View: 55m retractable Cabrio-Kuppel fan-dome,
        #    25m turquoise pool, red entrance tower + AQUAPARK sign, yellow spiral slide, white spiral
        #    footbridge over Altenritter Str., Stadtpark pitches & existing Rundsporthalle in view!
        ("02_aquapark_rundsporthalle_streetview.png",
         (236.0, -722.0), 30.0, (418.0, -608.0), 5.0, 23.0),

        # 3. Heinrich-Nordhoff-Strasse / Altenbauna Street View: authentic elevated street level looking
        #    north-northeast down the dense Altenbauna residential spine lined on BOTH sides with 22cm
        #    recessed Hessian houses, balcony Zeilenbauten, streetlamps, trees & VW Werk Kassel rising beyond!
        ("03_heinrich_nordhoff_corridor_streetview.png",
         (1292.5, -342.0), 5.2, (1358.0, -462.0), 7.5, 24.0),

        # 4. Baunatal-Nord -> VW Werk Kassel Overview: unbroken 3.5+ km stitch from Altenbauna /
        #    Heinrich-Nordhoff-Strasse -> Autohaus Baunatal / Porschestrasse VW Gateway -> VW Werk Kassel!
        ("04_baunatal_nord_to_vw_overview.png",
         (1060.0, -300.0), 185.0, (1860.0, -760.0), 14.0, 24.0),

        # 5. Live-QA Footbridge Clearance Verification along Altenritter Strasse (driver eye-level at Z=-744 looking East!)
        ("05_aquapark_footbridge_clearance_qa.png",
         (432.0, -745.5), 2.8, (478.0, -742.0), 4.5, 24.0),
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

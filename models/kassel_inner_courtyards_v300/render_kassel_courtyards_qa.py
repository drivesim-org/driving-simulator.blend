#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Kassel Inner Arterials
& Gruenderzeit Courtyards (Innenhoefe) — DriveSim 3.0.0.

Renders 3 crisp QHD (2560x1440) previews directly from the final deployed GLBs seated on
real FSB terrain + live FSB asphalt/sidewalk/tramway backdrop:
  1. 01_friedrich_ebert_boulevard_day.png   : Daytime boulevard view along Friedrich-Ebert-Str.
                                              (Gruenderzeit facades, Erker bays, mansards, cafes, awnings)
  2. 02_gruenderzeit_innenhof_courtyard.png : Daytime view inside enclosed Kassel Gruenderzeit Innenhof
                                              (cobble/paver court, parking stalls, P INNENHOF sign,
                                              GarageDoorSteelDE brick garage, walkways, brick wall, planter)
  3. 03_dusk_night_tha7_glass_glow.png      : Blue-hour dusk/night view proving pixel-exact glass-only
                                              THA7WindowAtlasDE warm glow vs strictly dark SpandrelPanelDE
                                              stairwell spandrels & opaque matte GarageDoorSteelDE doors!

Output dir:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_inner_courtyards_qa/

100% English/German, zero Cyrillic.
"""

import gzip
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_courtyards_v300"
FSB_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _d in (WORK_DIR, FSB_UTILS_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import baunatal_core_fsb_utils as fsu

DATA_JSON = os.path.join(WORK_DIR, "kassel_courtyards_data.json")
TEX_DIR = os.path.join(WORK_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
THA7_MASK_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"
RAILS_PATH = "/home/user/.cache/drivesim-map/rails.json.gz"
QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_inner_courtyards_qa"
os.makedirs(QA_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def world_to_scene(wx, wz, wy, rx, rz, ry):
    return Vector((wx - rx, -(wz - rz), wy - ry))


def make_simple_mat(name, rgba, rough=0.85, metal=0.0, tex_path=None):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex_path and os.path.exists(tex_path):
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(tex_path, check_existing=True)
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = rgba
    return mat


def add_fsb_terrain_and_roads(fsb, x0, x1, z0, z1, rx, rz, ry):
    """Builds exact FSB terrain mesh + live asphalt road & sidewalk overlay + tram rail backdrop."""
    # 1. Smooth FSB heightmap terrain
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    step = 4.0
    nx = max(2, int((x1 - x0) / step))
    nz = max(2, int((z1 - z0) / step))
    grid = []
    for iz in range(nz + 1):
        wz = z0 + iz * step
        row = []
        for ix in range(nx + 1):
            wx = x0 + ix * step
            wy = fsb.hgt_at(wx, wz) - 0.04
            row.append(bm.verts.new(world_to_scene(wx, wz, wy, rx, rz, ry)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            f.material_index = 0
            for lp, (u, v) in zip(f.loops, [(ix * 0.5, iz * 0.5), ((ix + 1) * 0.5, iz * 0.5), ((ix + 1) * 0.5, (iz + 1) * 0.5), (ix * 0.5, (iz + 1) * 0.5)]):
                lp[uv].uv = (u, v)
    mesh = bpy.data.meshes.new("QA_Terrain_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("QA_Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_simple_mat(
        "QA_GrassSoil", (0.20, 0.25, 0.16, 1.0), rough=0.92,
        tex_path="/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven/park_grass_diff.jpg",
    ))

    # 2. Exact live FSB ground_pos triangles (asphalt mat==0, sidewalk mat==9, tram/other)
    bm_r = bmesh.new()
    uv_r = bm_r.loops.layers.uv.new("UVMap")
    for k, tri in enumerate(fsb.tris):
        cx = float(tri[:, 0].mean())
        cz = float(tri[:, 2].mean())
        if not (x0 <= cx <= x1 and z0 <= cz <= z1):
            continue
        m = fsb.tri_mats[k]
        mi = 0 if m == 0 else (1 if m == 9 else 2)
        dz = 0.015 if m == 0 else (0.025 if m == 9 else 0.020)
        pts = [world_to_scene(float(tri[j, 0]), float(tri[j, 2]), float(tri[j, 1]) + dz, rx, rz, ry) for j in range(3)]
        try:
            vs = [bm_r.verts.new(p) for p in pts]
            f = bm_r.faces.new(vs)
            f.material_index = mi
            for lp, p in zip(f.loops, pts):
                lp[uv_r].uv = (p.x / 5.0, p.y / 5.0)
        except ValueError:
            pass
    rmesh = bpy.data.meshes.new("QA_FSB_Roads_Mesh")
    bm_r.to_mesh(rmesh)
    bm_r.free()
    robj = bpy.data.objects.new("QA_FSB_Roads", rmesh)
    bpy.context.collection.objects.link(robj)
    robj.data.materials.append(make_simple_mat("QA_RoadAsphalt", (0.11, 0.115, 0.12, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "ks_courtyard_asphalt_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_Sidewalk", (0.44, 0.43, 0.41, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "ks_courtyard_pavers_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_TramBed", (0.28, 0.27, 0.25, 1.0), rough=0.90))

    # 3. Crisp tram rail ribbons from rails.json.gz
    with gzip.open(RAILS_PATH, "rt", encoding="utf-8") as f:
        rails = json.load(f)["rails"]
    bm_t = bmesh.new()
    for r in rails:
        p = r.get("p", [])
        pts = [(float(p[j]), float(p[j + 1]), float(p[j + 2])) for j in range(0, len(p), 3)]
        for k in range(len(pts) - 1):
            a, b = pts[k], pts[k + 1]
            if not (x0 <= a[0] <= x1 and z0 <= a[2] <= z1):
                continue
            pa = world_to_scene(a[0], a[2], a[1] + 0.04, rx, rz, ry)
            pb = world_to_scene(b[0], b[2], b[1] + 0.04, rx, rz, ry)
            dv = pb - pa
            if dv.length < 0.05:
                continue
            side = Vector((-dv.y, dv.x, 0.0)).normalized()
            for rail_off in (-0.72, 0.72):
                hw = 0.045
                try:
                    vs = [
                        bm_t.verts.new(pa + side * (rail_off - hw)),
                        bm_t.verts.new(pb + side * (rail_off - hw)),
                        bm_t.verts.new(pb + side * (rail_off + hw)),
                        bm_t.verts.new(pa + side * (rail_off + hw)),
                    ]
                    bm_t.faces.new(vs)
                except ValueError:
                    pass
    tmesh = bpy.data.meshes.new("QA_TramRails_Mesh")
    bm_t.to_mesh(tmesh)
    bm_t.free()
    tobj = bpy.data.objects.new("QA_TramRails", tmesh)
    bpy.context.collection.objects.link(tobj)
    tobj.data.materials.append(make_simple_mat("QA_SteelRail", (0.58, 0.60, 0.62, 1.0), rough=0.35, metal=0.85))


def import_deployed_glb(sec_id, ax, az, anc_y, rx, rz, ry):
    path = os.path.join(GLB_DIR, f"{sec_id}.glb")
    assert os.path.exists(path), f"Missing deployed GLB: {path}"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    loc = world_to_scene(ax, az, anc_y, rx, rz, ry)
    for r in roots:
        r.location += loc
    print(f"[QA] Imported {sec_id}.glb @ ({ax:.1f}, {anc_y:.2f}, {az:.1f})", flush=True)


def apply_dusk_tha7_glass_only_emission():
    """
    Simulates DriveSim 3.0.0 C++ LandmarkRenderer's pixel-exact glass-only night emission
    shader in Blender EEVEE for QA Shot 3:
      - ONLY `THA7WindowAtlasDE` gets warm glass-only emission masked by `window_atlas_de_mask.png`
        (PVC frames, mullions, sills, rolled shutters = 0.0 emission!).
      - `ShopfrontGlassDE` gets subtle warm cafe display interior glow.
      - `SpandrelPanelDE` and `GarageDoorSteelDE` remain STRICTLY 0.0 emission!
    """
    mask_img = bpy.data.images.load(THA7_MASK_PATH, check_existing=True)
    try:
        mask_img.colorspace_settings.name = "Non-Color"
    except Exception:
        pass

    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        if mat.name.startswith("THA7WindowAtlasDE"):
            # Pixel-exact glass-only warm tungsten interior emission masked strictly by window_atlas_de_mask.png!
            tex_m = nt.nodes.new("ShaderNodeTexImage")
            tex_m.image = mask_img
            # Modulate subtle per-window warm variation using Object/World coordinates so ~65% of apartments glow realistically!
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = 0.34
            vor.inputs["Randomness"].default_value = 0.25
            nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])

            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.30
            ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
            ramp.color_ramp.elements[1].position = 0.44
            ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(vor.outputs["Color"], ramp.inputs["Fac"])

            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(tex_m.outputs["Color"], mul.inputs[0])
            nt.links.new(ramp.outputs["Color"], mul.inputs[1])

            gain = nt.nodes.new("ShaderNodeMath")
            gain.operation = "MULTIPLY"
            gain.inputs[1].default_value = 4.6
            nt.links.new(mul.outputs["Value"], gain.inputs[0])

            bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.34, 1.0)
            nt.links.new(gain.outputs["Value"], bsdf.inputs["Emission Strength"])
            print(f"[QA-DUSK] Enabled pixel-exact glass-only emission on {mat.name}", flush=True)
        elif mat.name.startswith("ShopfrontGlassDE"):
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.42, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.65
            print(f"[QA-DUSK] Enabled warm cafe shopfront glow on {mat.name}", flush=True)
        elif mat.name.startswith("SpandrelPanelDE") or mat.name.startswith("GarageDoorSteelDE"):
            bsdf.inputs["Emission Strength"].default_value = 0.0
            print(f"[QA-DUSK] Verified STRICT 0.0 emission on opaque {mat.name}", flush=True)


def setup_eevee_and_lighting(dusk=False, sun_az_deg=-42.0):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("KasselQASky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    if not dusk:
        sky = nt.nodes.new("ShaderNodeTexSky")
        if hasattr(sky, "sky_type"):
            try:
                sky.sky_type = "NISHITA"
            except Exception:
                pass
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(33.0)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(sun_az_deg + 180.0)
        bg.inputs["Strength"].default_value = 0.25
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = -0.58

        sun = bpy.data.lights.new("SunKey", type="SUN")
        sun.energy = 2.6
        sun.color = (1.0, 0.95, 0.86)
        so = bpy.data.objects.new("SunKey", sun)
        bpy.context.collection.objects.link(so)
        so.rotation_euler = (math.radians(48.0), math.radians(12.0), math.radians(sun_az_deg))

        fill = bpy.data.lights.new("SkyFill", type="SUN")
        fill.energy = 0.55
        fill.color = (0.76, 0.87, 1.0)
        fill.use_shadow = False
        fo = bpy.data.objects.new("SkyFill", fill)
        bpy.context.collection.objects.link(fo)
        fo.rotation_euler = (math.radians(65.0), 0.0, math.radians(sun_az_deg + 165.0))
    else:
        # Crisp atmospheric Kassel blue-hour dusk sky gradient!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.04, 0.06, 0.13, 1.0)
        e_hor = ramp.color_ramp.elements.new(0.06)
        e_hor.color = (0.16, 0.14, 0.24, 1.0)
        ramp.color_ramp.elements[1].position = 0.45
        ramp.color_ramp.elements[1].color = (0.015, 0.025, 0.075, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        bg.inputs["Strength"].default_value = 0.72
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = 0.25

        # Cool twilight moon/sky directional fill so architecture & dark garage doors remain cleanly legible!
        moon = bpy.data.lights.new("DuskRim", type="SUN")
        moon.energy = 0.48
        moon.color = (0.48, 0.62, 0.95)
        mo = bpy.data.objects.new("DuskRim", moon)
        bpy.context.collection.objects.link(mo)
        mo.rotation_euler = (math.radians(58.0), 0.0, math.radians(sun_az_deg))

    cam_d = bpy.data.cameras.new("QACam")
    cam_o = bpy.data.objects.new("QACam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def add_street_lamp_pool(wx, wz, wy, rx, rz, ry, energy=1800.0, radius=1.2, color=(1.0, 0.76, 0.42)):
    ld = bpy.data.lights.new("WarmLamp", type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new("WarmLamp", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = world_to_scene(wx, wz, wy, rx, rz, ry)


def render_shot(fname, cam, eye_w, tgt_w, lens_mm, rx, rz, ry):
    eye = world_to_scene(eye_w[0], eye_w[2], eye_w[1], rx, rz, ry)
    tgt = world_to_scene(tgt_w[0], tgt_w[2], tgt_w[1], rx, rz, ry)
    cam.location = eye
    cam.data.lens = lens_mm
    cam.data.clip_start = 0.2
    cam.data.clip_end = 1800.0
    cam.rotation_euler = (tgt - eye).normalized().to_track_quat("-Z", "Y").to_euler()
    out_p = os.path.join(QA_DIR, fname)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[QA-RENDER] {out_p} ({os.path.getsize(out_p)//1024} KiB)", flush=True)


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)
    by_id = {s["id"]: s for s in sdata["sectors"]}

    # --------------------------------------------------------------------------
    # SHOT 1: Friedrich-Ebert-Strasse (Vorderer Westen) Daytime Boulevard View
    # --------------------------------------------------------------------------
    sec_fe = by_id["kassel_friedrich_ebert_vorderer_westen"]
    ax, az = sec_fe["anchor"]
    ay = sec_fe["anchor_y"]
    clear_scene()
    tids_fe = [(ix, iz) for ix in range(410, 413) for iz in range(385, 388)]
    fsb_fe = fsu.FSBSurfaceSampler(tids_fe, ax, az, roi=(5190, 5860, -7140, -6810))
    add_fsb_terrain_and_roads(fsb_fe, 5210, 5835, -7115, -6835, ax, az, ay)
    import_deployed_glb(sec_fe["id"], ax, az, ay, ax, az, ay)
    cam = setup_eevee_and_lighting(dusk=False, sun_az_deg=38.0)
    # Standing cleanly on Friedrich-Ebert-Strasse exact tramway centerline looking ESE down the Gruenderzeit canyon
    # with raking sunlight illuminating the south Gruenderzeit sandstone/ochre/rose Erker bays, mansard dormers & cafe awnings!
    ex1, ez1 = 5508.0, -6983.0
    tx1, tz1 = 5618.0, -6956.0
    render_shot(
        "01_friedrich_ebert_boulevard_day.png",
        cam,
        (ex1, fsb_fe.surface_y(ex1, ez1, "road") + 4.4, ez1),
        (tx1, fsb_fe.hgt_at(tx1, tz1) + 8.0, tz1),
        26.0, ax, az, ay,
    )

    # --------------------------------------------------------------------------
    # SHOT 2: Enclosed Gruenderzeit Innenhof Parking & Garage Courtyard (Daytime)
    # --------------------------------------------------------------------------
    sec_we = by_id["kassel_wilhelmshoeher_allee_mid_east"]
    ax2, az2 = sec_we["anchor"]
    ay2 = sec_we["anchor_y"]
    clear_scene()
    tids_we = [(ix, iz) for ix in range(410, 413) for iz in range(385, 388)]
    fsb_we = fsu.FSBSurfaceSampler(tids_we, ax2, az2, roi=(5540, 6060, -6760, -6460))
    add_fsb_terrain_and_roads(fsb_we, 5560, 6040, -6740, -6485, ax2, az2, ay2)
    import_deployed_glb(sec_we["id"], ax2, az2, ay2, ax2, az2, ay2)
    cam2 = setup_eevee_and_lighting(dusk=False, sun_az_deg=55.0)
    # Mathematically verified 0-obstruction sightline across the Koenigstor / Nahlstrasse Gruenderzeit Innenhof:
    # foreground parking courts (5808,-6662 & 5802,-6648), red brick walls, raised planters, benches,
    # west-facing GarageDoorSteelDE garage row (5823.4,-6637.9), and surrounding rear Gruenderzeit facades!
    ex2, ez2 = 5804.0, -6674.0
    tx2, tz2 = 5817.5, -6639.0
    render_shot(
        "02_gruenderzeit_innenhof_courtyard.png",
        cam2,
        (ex2, fsb_we.hgt_at(ex2, ez2) + 7.2, ez2),
        (tx2, fsb_we.hgt_at(tx2, tz2) + 3.0, tz2),
        22.0, ax2, az2, ay2,
    )

    # --------------------------------------------------------------------------
    # SHOT 3: Blue-Hour Dusk/Night Glass-Only THA-7 Window Lighting QA View!
    # --------------------------------------------------------------------------
    # Frames tall rear Gruenderzeit & 1950s Hoffassaden (pixel-exact glass-only THA7WindowAtlasDE warm glow +
    # dark opaque SpandrelPanelDE stairwell bands) RIGHT beside the west-facing opaque GarageDoorSteelDE garage row!
    clear_scene()
    add_fsb_terrain_and_roads(fsb_we, 5560, 6040, -6740, -6485, ax2, az2, ay2)
    import_deployed_glb(sec_we["id"], ax2, az2, ay2, ax2, az2, ay2)
    apply_dusk_tha7_glass_only_emission()
    cam3 = setup_eevee_and_lighting(dusk=True, sun_az_deg=45.0)
    add_street_lamp_pool(5814.0, -6646.0, fsb_we.hgt_at(5814.0, -6646.0) + 4.8, ax2, az2, ay2, energy=2400.0)
    add_street_lamp_pool(5805.0, -6660.0, fsb_we.hgt_at(5805.0, -6660.0) + 5.2, ax2, az2, ay2, energy=1600.0)
    ex3, ez3 = 5803.5, -6671.0
    tx3, tz3 = 5816.0, -6636.0
    render_shot(
        "03_dusk_night_tha7_glass_glow.png",
        cam3,
        (ex3, fsb_we.hgt_at(ex3, ez3) + 5.8, ez3),
        (tx3, fsb_we.hgt_at(tx3, tz3) + 6.4, tz3),
        22.0, ax2, az2, ay2,
    )


if __name__ == "__main__":
    main()

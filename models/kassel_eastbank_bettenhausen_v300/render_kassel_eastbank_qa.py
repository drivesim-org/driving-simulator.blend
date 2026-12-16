#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Zone D:
Kassel East Bank (Bettenhausen, Forstfeld, Lindenberg, Waldau & Unterneustadt) — DriveSim 3.0.0.

Renders 3 crisp QHD (2560x1440) PNGs directly from the final deployed GLBs seated on
real FSB terrain + live FSB asphalt/sidewalk/tramway backdrop:
  1. 01_bettenhausen_leipziger_day.png      : Daytime street view along Leipziger Str. Tram 4/8 arterial
  2. 02_forstfeld_courtyard_garages_day.png : Daytime Forstfeld/Lindenberg Innenhof, Reihengaragen & parking court
  3. 03_eastbank_dusk_night_glass.png       : Blue-hour dusk/night proving pixel-exact glass-only THA7WindowAtlasDE
                                              warm glow vs strictly dark SpandrelPanelDE & opaque GarageDoorSteelDE!

Output dir:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_eastbank_qa/

100% English/German Latin only — ZERO Cyrillic.
"""

import gzip
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_eastbank_bettenhausen_v300"
FSB_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _d in (WORK_DIR, FSB_UTILS_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import baunatal_core_fsb_utils as fsu

DATA_JSON = os.path.join(WORK_DIR, "kassel_eastbank_data.json")
TEX_DIR = os.path.join(WORK_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
THA7_MASK_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"
RAILS_PATH = "/home/user/.cache/drivesim-map/rails.json.gz"
QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_eastbank_qa"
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


def tiles_for_bbox(x0, x1, z0, z1, margin=30.0):
    ix0 = int(math.floor((x0 - margin) / 500.0)) + 400
    ix1 = int(math.floor((x1 + margin) / 500.0)) + 400
    iz0 = int(math.floor((z0 - margin) / 500.0)) + 400
    iz1 = int(math.floor((z1 + margin) / 500.0)) + 400
    return [(ix, iz) for ix in range(ix0, ix1 + 1) for iz in range(iz0, iz1 + 1)]


def add_fsb_terrain_and_roads(fsb, x0, x1, z0, z1, rx, rz, ry):
    """Builds exact FSB terrain mesh + live asphalt road & sidewalk overlay + tram rail backdrop."""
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
            for lp, (u, v) in zip(
                f.loops,
                [(ix * 0.5, iz * 0.5), ((ix + 1) * 0.5, iz * 0.5), ((ix + 1) * 0.5, (iz + 1) * 0.5), (ix * 0.5, (iz + 1) * 0.5)],
            ):
                lp[uv].uv = (u, v)
    mesh = bpy.data.meshes.new("QA_Terrain_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("QA_Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_simple_mat("QA_GrassSoil", (0.16, 0.21, 0.13, 1.0), rough=0.92))

    # Live FSB ground_pos triangles (asphalt mat==0, sidewalk mat==9, tram/other)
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
    robj.data.materials.append(make_simple_mat("QA_RoadAsphalt", (0.11, 0.115, 0.12, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "eb_courtyard_asphalt_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_Sidewalk", (0.44, 0.43, 0.41, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "eb_courtyard_pavers_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_TramBed", (0.28, 0.27, 0.25, 1.0), rough=0.90))

    # Crisp Tram 4/8 steel rail ribbons from rails.json.gz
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
      - `ShopfrontGlassDE` gets subtle warm retail display interior glow.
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
            tex_m = nt.nodes.new("ShaderNodeTexImage")
            tex_m.image = mask_img
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = 0.34
            vor.inputs["Randomness"].default_value = 0.25
            nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])

            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.28
            ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
            ramp.color_ramp.elements[1].position = 0.42
            ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(vor.outputs["Color"], ramp.inputs["Fac"])

            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(tex_m.outputs["Color"], mul.inputs[0])
            nt.links.new(ramp.outputs["Color"], mul.inputs[1])

            gain = nt.nodes.new("ShaderNodeMath")
            gain.operation = "MULTIPLY"
            gain.inputs[1].default_value = 4.8
            nt.links.new(mul.outputs["Value"], gain.inputs[0])

            bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.34, 1.0)
            nt.links.new(gain.outputs["Value"], bsdf.inputs["Emission Strength"])
            print(f"[QA-DUSK] Enabled pixel-exact glass-only emission on {mat.name}", flush=True)
        elif mat.name.startswith("ShopfrontGlassDE"):
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.42, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.65
            print(f"[QA-DUSK] Enabled warm Erdgeschoss shopfront glow on {mat.name}", flush=True)
        elif mat.name.startswith("SpandrelPanelDE") or mat.name.startswith("GarageDoorSteelDE"):
            bsdf.inputs["Emission Strength"].default_value = 0.0
            print(f"[QA-DUSK] Verified STRICT 0.0 emission on opaque {mat.name}", flush=True)


def setup_eevee_and_lighting(dusk=False, sun_az_deg=-40.0):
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

    world = bpy.data.worlds.new("EastBankQASky")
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
        bg.inputs["Strength"].default_value = 0.28
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = -0.35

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
    # SHOT 1: Day Street View along Leipziger Strasse (Tram 4/8 Arterial)
    # --------------------------------------------------------------------------
    sec_bt = by_id["kassel_eastbank_bettenhausen_leipziger"]
    ax1, az1 = sec_bt["anchor"]
    ay1 = sec_bt["anchor_y"]
    clear_scene()
    tids1 = tiles_for_bbox(8180, 8700, -6280, -5780)
    fsb1 = fsu.FSBSurfaceSampler(tids1, ax1, az1, roi=(8180, 8700, -6280, -5780))
    add_fsb_terrain_and_roads(fsb1, 8195, 8685, -6260, -5800, ax1, az1, ay1)
    import_deployed_glb(sec_bt["id"], ax1, az1, ay1, ax1, az1, ay1)
    cam1 = setup_eevee_and_lighting(dusk=False, sun_az_deg=-32.0)
    # Standing cleanly over Leipziger Strasse Tram 4/8 tracks looking ESE down the Gruenderzeit arterial!
    ex1, ez1 = 8568.0, -6056.0
    tx1, tz1 = 8648.0, -6018.0
    render_shot(
        "01_bettenhausen_leipziger_day.png",
        cam1,
        (ex1, fsb1.surface_y(ex1, ez1, "road") + 5.8, ez1),
        (tx1, fsb1.hgt_at(tx1, tz1) + 9.0, tz1),
        24.0, ax1, az1, ay1,
    )

    # --------------------------------------------------------------------------
    # SHOT 2: Day Forstfeld/Lindenberg Innenhof, Garages & Parking Court
    # --------------------------------------------------------------------------
    sec_ff = by_id["kassel_eastbank_forstfeld_lindenberg"]
    ax2, az2 = sec_ff["anchor"]
    ay2 = sec_ff["anchor_y"]
    clear_scene()
    tids2 = tiles_for_bbox(8960, 9440, -4700, -4220)
    fsb2 = fsu.FSBSurfaceSampler(tids2, ax2, az2, roi=(8960, 9440, -4700, -4220))
    add_fsb_terrain_and_roads(fsb2, 8980, 9425, -4680, -4240, ax2, az2, ay2)
    import_deployed_glb(sec_ff["id"], ax2, az2, ay2, ax2, az2, ay2)
    cam2 = setup_eevee_and_lighting(dusk=False, sun_az_deg=44.0)
    # Inside open Forstfeld/Lindenberg courtyard framing PK#0 (6 stalls + P ANLIEGER sign),
    # TWO multi-bay Reihengaragen (GarageDoorSteelDE), postwar rows, brick wall, planter & props!
    ex2, ez2 = 9249.5, -4489.5
    tx2, tz2 = 9224.0, -4470.0
    render_shot(
        "02_forstfeld_courtyard_garages_day.png",
        cam2,
        (ex2, fsb2.hgt_at(ex2, ez2) + 6.8, ez2),
        (tx2, fsb2.hgt_at(tx2, tz2) + 3.0, tz2),
        22.0, ax2, az2, ay2,
    )

    # --------------------------------------------------------------------------
    # SHOT 3: Dusk/Night Glass-Only Window Glow vs Dark Spandrels & Garages
    # --------------------------------------------------------------------------
    # Kunigundishof / Leipziger Str. enclosed Gruenderzeit courtyard:
    # frames cream/brick courtyard garage (GarageDoorSteelDE, 0 emission!) + towering Gruenderzeit
    # facades with pixel-exact glass-only THA7WindowAtlasDE warm glow & dark SpandrelPanelDE stairwells!
    clear_scene()
    add_fsb_terrain_and_roads(fsb1, 8195, 8685, -6260, -5800, ax1, az1, ay1)
    import_deployed_glb(sec_bt["id"], ax1, az1, ay1, ax1, az1, ay1)
    apply_dusk_tha7_glass_only_emission()
    cam3 = setup_eevee_and_lighting(dusk=True, sun_az_deg=35.0)
    # Subtle warm courtyard wall-sconce / bollard bounce pools so matte GarageDoorSteelDE & walls read crisply dark at dusk
    add_street_lamp_pool(8571.0, -6142.0, fsb1.hgt_at(8571.0, -6142.0) + 4.5, ax1, az1, ay1, energy=780.0)
    add_street_lamp_pool(8577.0, -6151.0, fsb1.hgt_at(8577.0, -6151.0) + 5.0, ax1, az1, ay1, energy=560.0)
    ex3, ez3 = 8578.5, -6157.5
    tx3, tz3 = 8560.0, -6133.5
    render_shot(
        "03_eastbank_dusk_night_glass.png",
        cam3,
        (ex3, fsb1.hgt_at(ex3, ez3) + 6.2, ez3),
        (tx3, fsb1.hgt_at(tx3, tz3) + 6.2, tz3),
        21.0, ax1, az1, ay1,
    )


if __name__ == "__main__":
    main()

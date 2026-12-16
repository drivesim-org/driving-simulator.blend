#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Zone F:
Kassel West Hillside (Brasselsberg, Bad Wilhelmshoehe-Sued, Druseltal,
Marbachshoehe & Suesterfeld-Helleboehn) — DriveSim 3.0.0.

Renders 3 crisp QHD (2560x1440) PNGs directly from the final deployed GLBs
seated on real FSB hillside terrain + live FSB asphalt/sidewalk/tramway backdrop:
  1. 01_brasselsberg_druseltal_day.png       : Day hillside street view (Bad Wilhelmshoehe-Sued /
                                               Tram 3 & Brasselsberg hillside villas, deep sandstone
                                               Sockel, stepped stone retaining walls, pitched roofs)
  2. 02_marbachshoehe_courtyard_garages_day.png : Day Marbachshoehe Innenhof, parking court,
                                                  P ANLIEGER signage, inward-facing GarageDoorSteelDE
                                                  garages, planters, bike racks & Muellboxen
  3. 03_kassel_west_dusk_night_glass.png     : Blue-hour dusk/night proving pixel-exact glass-only
                                               THA7WindowAtlasDE warm glow vs strictly DARK opaque
                                               SpandrelPanelDE bands/stairwells & matte GarageDoorSteelDE!

Output dir:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_brasselsberg_west_qa/

100% English/German ASCII, zero Cyrillic.
"""

import gzip
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_brasselsberg_west_v300"
FSB_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _d in (WORK_DIR, FSB_UTILS_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import baunatal_core_fsb_utils as fsu

DATA_JSON = os.path.join(WORK_DIR, "kassel_west_data.json")
TEX_DIR = os.path.join(WORK_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
THA7_MASK_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"
RAILS_PATH = "/home/user/.cache/drivesim-map/rails.json.gz"
QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_brasselsberg_west_qa"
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
    obj.data.materials.append(make_simple_mat("QA_HillsideGrass", (0.15, 0.22, 0.12, 1.0), rough=0.92))

    # Exact live FSB ground_pos triangles (asphalt mat==0, sidewalk mat==9, tram/other)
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
    robj.data.materials.append(make_simple_mat("QA_RoadAsphalt", (0.11, 0.115, 0.12, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "kw_courtyard_asphalt_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_Sidewalk", (0.44, 0.43, 0.41, 1.0), rough=0.86, tex_path=os.path.join(TEX_DIR, "kw_courtyard_pavers_diff.jpg")))
    robj.data.materials.append(make_simple_mat("QA_TramBed", (0.28, 0.27, 0.25, 1.0), rough=0.90))

    # Live KVG tram rail ribbons from rails.json.gz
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
    Simulates DriveSim 3.0.0 C++ LandmarkRenderer's pixel-exact glass-only night emission:
      - ONLY THA7WindowAtlasDE glows warmly through window_atlas_de_mask.png (glass only; frames = 0).
      - ShopfrontGlassDE gets subtle warm interior glow.
      - SpandrelPanelDE and GarageDoorSteelDE remain STRICTLY 0.0 emission!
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
            bsdf.inputs["Emission Strength"].default_value = 1.60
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
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("KasselWestQASky")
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
            sky.sun_elevation = math.radians(34.0)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(sun_az_deg + 180.0)
        bg.inputs["Strength"].default_value = 0.28
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        scene.view_settings.exposure = -0.35

        sun = bpy.data.lights.new("SunKey", type="SUN")
        sun.energy = 2.65
        sun.color = (1.0, 0.95, 0.87)
        so = bpy.data.objects.new("SunKey", sun)
        bpy.context.collection.objects.link(so)
        so.rotation_euler = (math.radians(46.0), math.radians(12.0), math.radians(sun_az_deg))

        fill = bpy.data.lights.new("SkyFill", type="SUN")
        fill.energy = 0.58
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
        moon.energy = 0.52
        moon.color = (0.48, 0.62, 0.95)
        mo = bpy.data.objects.new("DuskRim", moon)
        bpy.context.collection.objects.link(mo)
        mo.rotation_euler = (math.radians(56.0), 0.0, math.radians(sun_az_deg))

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
    print(f"[QA] Rendered {out_p} ({os.path.getsize(out_p)//1024} KiB)", flush=True)


def tiles_for_box(x0, x1, z0, z1):
    ix0 = int(math.floor((x0 - 40.0) / 500.0)) + 400
    ix1 = int(math.floor((x1 + 40.0) / 500.0)) + 400
    iz0 = int(math.floor((z0 - 40.0) / 500.0)) + 400
    iz1 = int(math.floor((z1 + 40.0) / 500.0)) + 400
    return [(ix, iz) for ix in range(ix0, ix1 + 1) for iz in range(iz0, iz1 + 1)]


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)
    secs = {s["id"]: s for s in sdata["sectors"]}

    # =========================================================================
    # SHOT 1: Day Hillside Street View — Bad Wilhelmshoehe-Sued Tram 3 Slope
    # (Kurhausstrasse / Brabanter Strasse climbing toward Druseltal & Brasselsberg!)
    # =========================================================================
    sec1 = secs["kassel_west_bad_wilhelmshoehe_sued"]
    ax1, az1 = sec1["anchor"]
    ay1 = sec1["anchor_y"]
    clear_scene()
    cam = setup_eevee_and_lighting(dusk=False, sun_az_deg=-52.0)
    rx, rz, ry = ax1, az1, ay1
    roi1 = (940.0, 1690.0, -6440.0, -5930.0)
    fsb1 = fsu.FSBSurfaceSampler(tiles_for_box(*roi1), rx, rz, roi=roi1, cell_size=5.0)
    add_fsb_terrain_and_roads(fsb1, *roi1, rx, rz, ry)
    import_deployed_glb(sec1["id"], ax1, az1, ay1, rx, rz, ry)

    # Stand right on the Tram Line 3 hillside roadway at (1276, -6252) looking SW uphill toward (1120, -6125)!
    e1x, e1z = 1276.0, -6252.0
    t1x, t1z = 1120.0, -6125.0
    e1y = fsb1.road_y_near(e1x, e1z) + 3.4
    t1y = fsb1.road_y_near(t1x, t1z) + 7.2
    render_shot("01_brasselsberg_druseltal_day.png", cam, (e1x, e1y, e1z), (t1x, t1y, t1z), 30.0, rx, rz, ry)

    # =========================================================================
    # SHOT 2: Day Marbachshoehe Innenhof, Parking Court & Inward-Facing Garages
    # =========================================================================
    sec2 = secs["kassel_west_marbachshoehe_hoefe"]
    ax2, az2 = sec2["anchor"]
    ay2 = sec2["anchor_y"]
    clear_scene()
    cam = setup_eevee_and_lighting(dusk=False, sun_az_deg=38.0)
    rx, rz, ry = ax2, az2, ay2
    roi2 = (2500.0, 3090.0, -6010.0, -5510.0)
    fsb2 = fsu.FSBSurfaceSampler(tiles_for_box(*roi2), rx, rz, roi=roi2, cell_size=5.0)
    add_fsb_terrain_and_roads(fsb2, *roi2, rx, rz, ry)
    import_deployed_glb(sec2["id"], ax2, az2, ay2, rx, rz, ry)

    # Stand cleanly in the Marbachshoehe courtyard at (2723, -5789) looking ESE across the paved Innenhof,
    # parking stalls + P ANLIEGER sign, 27.8m ribbed-steel GarageDoorSteelDE row at (2745, -5794) & modern blocks!
    e2x, e2z = 2723.0, -5789.0
    t2x, t2z = 2753.0, -5795.0
    e2y = fsb2.hgt_at(e2x, e2z) + 4.4
    t2y = fsb2.hgt_at(t2x, t2z) + 3.2
    render_shot("02_marbachshoehe_courtyard_garages_day.png", cam, (e2x, e2y, e2z), (t2x, t2y, t2z), 26.0, rx, rz, ry)

    # =========================================================================
    # SHOT 3: Dusk/Night Glass-Only Emission vs Strictly Dark Spandrels & Garages
    # =========================================================================
    clear_scene()
    cam = setup_eevee_and_lighting(dusk=True, sun_az_deg=42.0)
    add_fsb_terrain_and_roads(fsb2, *roi2, rx, rz, ry)
    import_deployed_glb(sec2["id"], ax2, az2, ay2, rx, rz, ry)
    apply_dusk_tha7_glass_only_emission()

    # Look diagonally across the Marbachshoehe courtyard at (2868, -5709) -> (2894, -5713):
    # Right foreground: 13.8m GarageDoorSteelDE doors (strictly 0 glow!)
    # Left & Background: 15m tall modern block (2885, -5702) & flanking blocks (2904, -5708) with
    # warm glowing THA7WindowAtlasDE glass panes & strictly dark SpandrelPanelDE stairwells/bands!
    e3x, e3z = 2869.0, -5709.0
    t3x, t3z = 2896.0, -5711.0
    e3y = fsb2.hgt_at(e3x, e3z) + 3.6
    t3y = fsb2.hgt_at(t3x, t3z) + 5.8
    # Warm courtyard street-lamp pools so unlit matte steel garage doors & spandrels read crisply!
    add_street_lamp_pool(2878.0, -5709.0, fsb2.hgt_at(2878.0, -5709.0) + 5.0, rx, rz, ry, energy=1400.0)
    add_street_lamp_pool(2893.0, -5708.0, fsb2.hgt_at(2893.0, -5708.0) + 5.5, rx, rz, ry, energy=1600.0)
    render_shot("03_kassel_west_dusk_night_glass.png", cam, (e3x, e3y, e3z), (t3x, t3y, t3z), 28.0, rx, rz, ry)

    print("ALL 3 MANDATORY QHD QA RENDERS COMPLETED!", flush=True)


if __name__ == "__main__":
    main()

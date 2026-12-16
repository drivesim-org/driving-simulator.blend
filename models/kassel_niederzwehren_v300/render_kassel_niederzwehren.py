#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for
Kassel-Niederzwehren Historic Tram Corridor & Brueckenhof Staggered Tram Crossing.
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain grids!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_niederzwehren_preview"
MESSE_TEX = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_tgrid(path):
    return json.load(open(path, "r", encoding="utf-8"))


def height_at(tg, wx, wz):
    fx = (wx - tg["x0"]) / tg["step"]
    fz = (wz - tg["z0"]) / tg["step"]
    fx = max(0.0, min(tg["nx"] - 1.0001, fx))
    fz = max(0.0, min(tg["nz"] - 1.0001, fz))
    i0, j0 = int(fx), int(fz)
    tx, tz = fx - i0, fz - j0
    g = tg["grid"]
    return (
        g[j0][i0] * (1 - tx) * (1 - tz)
        + g[j0][i0 + 1] * tx * (1 - tz)
        + g[j0 + 1][i0] * (1 - tx) * tz
        + g[j0 + 1][i0 + 1] * tx * tz
    )


def build_terrain_mesh(tg, ref_x, ref_z, ref_y, stride=2):
    nx, nz = tg["nx"], tg["nz"]
    xs = list(range(0, nx, stride))
    zs = list(range(0, nz, stride))
    if xs[-1] != nx - 1:
        xs.append(nx - 1)
    if zs[-1] != nz - 1:
        zs.append(nz - 1)
    verts = []
    uvs = []
    for j in zs:
        wz = tg["z0"] + j * tg["step"]
        for i in xs:
            wx = tg["x0"] + i * tg["step"]
            wy = tg["grid"][j][i]
            verts.append((wx - ref_x, -(wz - ref_z), wy - ref_y))
            uvs.append(((wx - ref_x) / 14.0, -(wz - ref_z) / 14.0))
    cols = len(xs)
    faces = []
    for r in range(len(zs) - 1):
        for c in range(cols - 1):
            a = r * cols + c
            b = a + 1
            d = a + cols
            e = d + 1
            # Winding upward (+Z) in Blender since increasing r means increasing wz -> decreasing Blender Y
            faces.append((a, d, e, b))
    mesh = bpy.data.meshes.new("TerrainMesh")
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = uvs[vi]
    mesh.update()
    obj = bpy.data.objects.new("Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("TerrainGrass")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    img_path = os.path.join(MESSE_TEX, "messe_grass_verge.jpg")
    if os.path.exists(img_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img_path)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.24, 0.34, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    obj.data.materials.append(mat)
    return obj


def import_glb_at(glb_path, ax, az, tg, ref_x, ref_z, ref_y):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
    ay = height_at(tg, ax, az)
    offset = Vector((ax - ref_x, -(az - ref_z), ay - ref_y))
    for o in added:
        if o.parent is None:
            o.location = o.location + offset
    return added


def setup_world_and_render(sun_az_deg=145.0, sun_el_deg=38.0):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 2560
    sc.render.resolution_y = 1440
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.05
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32
    if hasattr(sc.eevee, "shadow_pool_size"):
        sc.eevee.shadow_pool_size = "512"

    # Crisp bright sunny midday blue European sky gradient (clean daylight balance!)
    w = bpy.data.worlds.new("SkyWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.64, 0.77, 0.90, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.18, 0.42, 0.78, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm midday sunlight
    ldata = bpy.data.lights.new("Sun", type="SUN")
    ldata.energy = 3.8
    ldata.angle = math.radians(1.0)
    lobj = bpy.data.objects.new("Sun", ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.rotation_euler = (math.radians(90.0 - sun_el_deg), 0.0, math.radians(sun_az_deg))


def render_cam(name, pos_w, tgt_w, tg, ref_x, ref_z, ref_y, lens=26.0, out_name="out.png"):
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1600.0
    cam = bpy.data.objects.new(name, cam_d)
    bpy.context.collection.objects.link(cam)
    p = Vector((pos_w[0] - ref_x, -(pos_w[2] - ref_z), pos_w[1] - ref_y))
    t = Vector((tgt_w[0] - ref_x, -(tgt_w[2] - ref_z), tgt_w[1] - ref_y))
    cam.location = p
    cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene
    sc.camera = cam
    out_p = os.path.join(OUT_DIR, out_name)
    sc.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER-NZ] Saved {out_p}")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    # -------- SCENE A: NIEDERZWEHREN CENTER + NORTH (Shots 01, 02, 04) --------
    if only is None or any(k in only for k in ("01", "02", "04")):
        clear_scene()
        nz_tg = load_tgrid(os.path.join(SCRIPT_DIR, "niederzwehren_terrain_grid.json"))
        rx, rz = 4716.07, -3582.10
        ry = height_at(nz_tg, rx, rz)
        build_terrain_mesh(nz_tg, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "kassel_niederzwehren_center.glb"), 4716.07, -3582.10, nz_tg, rx, rz, ry)
        import_glb_at(os.path.join(GLB_DIR, "kassel_niederzwehren_north_frankfurter.glb"), 4760.00, -3845.00, nz_tg, rx, rz, ry)
        setup_world_and_render(sun_az_deg=155.0, sun_el_deg=36.0)

        if only is None or "01" in only:
            # Shot 01: Matching match3_dennhaeuser_sv.png (on Dennhaeuser Str. looking WNW across Frankfurter Str.!)
            cy = height_at(nz_tg, 4752.0, -3553.0) + 2.15
            ty = height_at(nz_tg, 4684.0, -3586.0) + 5.2
            render_cam("Cam01", (4752.0, cy, -3553.0), (4684.0, ty, -3586.0), nz_tg, rx, rz, ry, lens=22.0,
                       out_name="01_dennhaeuser_frankfurter_sv.png")

        if only is None or "02" in only:
            # Shot 02: Street-level view along Frankfurter Strasse North (balconies, Erker, Kiosk Anno 1900, awnings, tram catenary!)
            cy = height_at(nz_tg, 4760.0, -3822.0) + 2.8
            ty = height_at(nz_tg, 4800.0, -3916.0) + 6.5
            render_cam("Cam02", (4760.0, cy, -3822.0), (4800.0, ty, -3916.0), nz_tg, rx, rz, ry, lens=24.0,
                       out_name="02_frankfurter_tram_corridor_north.png")

        if only is None or "04" in only:
            # Shot 04: Elevated overview of full ~450 m Niederzwehren historic tram corridor!
            render_cam("Cam04", (4545.0, 265.0, -3455.0), (4745.0, 152.0, -3745.0), nz_tg, rx, rz, ry, lens=28.0,
                       out_name="04_niederzwehren_aerial_overview.png")

    # -------- SCENE B: BRUECKENHOF STAGGERED TRAM CROSSING (Shot 03) --------
    if only is None or "03" in only:
        clear_scene()
        br_tg = load_tgrid(os.path.join(SCRIPT_DIR, "brueckenhof_terrain_grid.json"))
        rx, rz = 3199.57, -2947.62
        ry = height_at(br_tg, rx, rz)
        build_terrain_mesh(br_tg, rx, rz, ry, stride=1)
        import_glb_at(os.path.join(GLB_DIR, "kassel_brueckenhof_crossing.glb"), 3199.57, -2947.62, br_tg, rx, rz, ry)
        setup_world_and_render(sun_az_deg=135.0, sun_el_deg=38.0)

        # Shot 03: Driver POV approaching WEST on Hannah-Arendt-Str. (exact bush/rail barrier, right jog, orange House #2!)
        cy = height_at(br_tg, 3229.0, -2947.4) + 1.85
        ty = height_at(br_tg, 3177.0, -2949.0) + 3.2
        render_cam("Cam03", (3229.0, cy, -2947.4), (3177.0, ty, -2949.0), br_tg, rx, rz, ry, lens=22.0,
                   out_name="03_brueckenhof_staggered_crossing_pov.png")


if __name__ == "__main__":
    main()

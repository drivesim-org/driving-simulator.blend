#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 19:
  01_guxhagen_kloster_breitenau_hero.png
  02_fuldabrueck_doernhagen_kirche_sv.png
  03_gudensberg_obernburg_margarethen_hero.png
  04_wave19_gudensberg_guxhagen_aerial.png
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave19_preview"
NZ_TEX = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_tgrid(path):
    return json.load(open(path, "r", encoding="utf-8"))


def height_at(tg, wx, wz):
    fx = max(0.0, min(tg["nx"] - 1.0001, (wx - tg["x0"]) / tg["step"]))
    fz = max(0.0, min(tg["nz"] - 1.0001, (wz - tg["z0"]) / tg["step"]))
    i0, j0 = int(fx), int(fz)
    tx, tz = fx - i0, fz - j0
    g = tg["grid"]
    return (
        g[j0][i0] * (1 - tx) * (1 - tz)
        + g[j0][i0 + 1] * tx * (1 - tz)
        + g[j0 + 1][i0] * (1 - tx) * tz
        + g[j0 + 1][i0 + 1] * tx * tz
    )


def build_terrain_mesh(tg, ref_x, ref_z, ref_y, stride=2, add_water_y=None):
    nx, nz = tg["nx"], tg["nz"]
    xs = list(range(0, nx, stride))
    zs = list(range(0, nz, stride))
    if xs[-1] != nx - 1:
        xs.append(nx - 1)
    if zs[-1] != nz - 1:
        zs.append(nz - 1)
    verts, uvs = [], []
    for j in zs:
        wz = tg["z0"] + j * tg["step"]
        for i in xs:
            wx = tg["x0"] + i * tg["step"]
            wy = tg["grid"][j][i]
            verts.append((wx - ref_x, -(wz - ref_z), wy - ref_y))
            uvs.append(((wx - ref_x) / 14.0, -(wz - ref_z) / 14.0))
    cols = len(xs)
    faces = [(r * cols + c, (r + 1) * cols + c, (r + 1) * cols + c + 1, r * cols + c + 1)
             for r in range(len(zs) - 1) for c in range(cols - 1)]
    mesh = bpy.data.meshes.new("TerrainMesh")
    mesh.from_pydata(verts, [], faces)
    uv_l = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            uv_l.data[li].uv = uvs[mesh.loops[li].vertex_index]
    mesh.update()
    obj = bpy.data.objects.new("Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("TerrainGrass")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    gp = os.path.join(NZ_TEX, "nz_grass.jpg")
    if os.path.exists(gp):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(gp)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.24, 0.36, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    obj.data.materials.append(mat)

    if add_water_y is not None:
        bpy.ops.mesh.primitive_plane_add(size=1000.0, location=(0.0, 0.0, add_water_y - ref_y))
        wobj = bpy.context.active_object
        wmat = bpy.data.materials.new("FuldaWater")
        wmat.use_nodes = True
        wbsdf = wmat.node_tree.nodes.get("Principled BSDF")
        wbsdf.inputs["Base Color"].default_value = (0.07, 0.18, 0.22, 1.0)
        wbsdf.inputs["Roughness"].default_value = 0.12
        wobj.data.materials.append(wmat)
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


def setup_sunny_daylight(sun_az_deg=148.0, sun_el_deg=35.0):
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
        sc.eevee.shadow_pool_size = "1024"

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

    for lo in list(bpy.data.objects):
        if lo.type == "LIGHT":
            bpy.data.objects.remove(lo, do_unlink=True)
    ldata = bpy.data.lights.new("Sun", type="SUN")
    ldata.energy = 3.8
    ldata.angle = math.radians(1.0)
    lobj = bpy.data.objects.new("Sun", ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.rotation_euler = (math.radians(90.0 - sun_el_deg), 0.0, math.radians(sun_az_deg))


def render_cam(name, pos_w, tgt_w, ref_x, ref_z, ref_y, lens, out_name):
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 2500.0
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
    print(f"[RENDER-W19] Saved {out_p}", flush=True)


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    # --- SHOT 01: GUXHAGEN & 1113 BENEDICTINE ABBEY KLOSTER BREITENAU ---
    if only is None or "01" in only:
        clear_scene()
        tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_guxhagen.json"))
        rx, rz = 5480.0, 5500.0
        ry = height_at(tg1, rx, rz)
        build_terrain_mesh(tg1, rx, rz, ry, stride=2, add_water_y=146.1)
        import_glb_at(os.path.join(GLB_DIR, "guxhagen_kloster_breitenau.glb"), 5480.0, 5500.0, tg1, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=150.0, sun_el_deg=34.0)
        render_cam("Cam01", (5218.0, 174.0, 5502.0), (5302.0, 166.0, 5562.0), rx, rz, ry, lens=21.0,
                   out_name="01_guxhagen_kloster_breitenau_hero.png")

    # --- SHOT 02: FULDABRUECK-DOERNHAGEN EV. KIRCHE & RATHAUS ---
    if only is None or "02" in only:
        clear_scene()
        tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_doernhagen.json"))
        rx, rz = 6460.0, 2700.0
        ry = height_at(tg2, rx, rz)
        build_terrain_mesh(tg2, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "fuldabrueck_doernhagen_dennhausen.glb"), 6460.0, 2700.0, tg2, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=148.0, sun_el_deg=35.0)
        cy = height_at(tg2, 6428.0, 2700.0) + 20.0
        ty = height_at(tg2, 6474.0, 2756.0) + 12.0
        render_cam("Cam02", (6428.0, cy, 2700.0), (6474.0, ty, 2756.0), rx, rz, ry, lens=22.0,
                   out_name="02_fuldabrueck_doernhagen_kirche_sv.png")

    # --- SHOT 03 & 04: GUDENSBERG OBERNBURG CASTLE PEAK + ST. MARGARETHEN + AERIAL ---
    if only is None or "03" in only or "04" in only:
        clear_scene()
        tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_gudensberg.json"))
        rx, rz = -2340.0, 8440.0
        ry = height_at(tg3, rx, rz)
        build_terrain_mesh(tg3, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "gudensberg_obernburg_edermuende.glb"), -2340.0, 8440.0, tg3, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=155.0, sun_el_deg=34.0)

        if only is None or "03" in only:
            render_cam("Cam03", (-2345.0, 258.0, 8238.0), (-2322.0, 274.0, 8515.0), rx, rz, ry, lens=22.0,
                       out_name="03_gudensberg_obernburg_margarethen_hero.png")

        if only is None or "04" in only:
            render_cam("Cam04", (-2540.0, 395.0, 8210.0), (-2330.0, 262.0, 8515.0), rx, rz, ry, lens=24.0,
                       out_name="04_wave19_gudensberg_guxhagen_aerial.png")


if __name__ == "__main__":
    main()

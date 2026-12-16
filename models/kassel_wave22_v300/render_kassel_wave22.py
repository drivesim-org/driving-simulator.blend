#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 22:
  01_mattenberg_tram3_terminus_sv.png
  02_jungfernkopf_rt4_station_sv.png
  03_helsa_nikolaikirche_fachwerk_hero.png
  04_wave22_helsa_mattenberg_aerial.png
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave22_preview"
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


def build_terrain_mesh(tg, ref_x, ref_z, ref_y, stride=2):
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
    print(f"[RENDER-W22] Saved {out_p}", flush=True)


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    # --- SHOT 01: KASSEL-MATTENBERG TRAM 3 TERMINUS + STEPHANUSKIRCHE + 4 HIGH-RISE TOWERS ---
    if only is None or "01" in only:
        clear_scene()
        tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_mattenberg.json"))
        rx, rz = 2680.0, -2060.0
        ry = height_at(tg1, rx, rz)
        build_terrain_mesh(tg1, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "kassel_mattenberg_tram3.glb"), 2680.0, -2060.0, tg1, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=35.0)
        cy = height_at(tg1, 2852.0, -2216.0) + 23.0
        ty = height_at(tg1, 2722.0, -2048.0) + 11.0
        render_cam("Cam01", (2852.0, cy, -2216.0), (2722.0, ty, -2048.0), rx, rz, ry, lens=19.0,
                   out_name="01_mattenberg_tram3_terminus_sv.png")

    # --- SHOT 02: REGIOTRAM RT4 KASSEL-JUNGFERNKOPF STATION (1:1 ref_jungfernkopf_rt4.jpg POV!) ---
    if only is None or "02" in only:
        clear_scene()
        tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_jungfernkopf.json"))
        rx, rz = 4140.0, -9760.0
        ry = height_at(tg2, rx, rz)
        build_terrain_mesh(tg2, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "kassel_philippinenhof_jungfernkopf.glb"), 4140.0, -9760.0, tg2, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=155.0, sun_el_deg=35.0)
        cy = height_at(tg2, 4244.0, -9612.0) + 6.2
        ty = height_at(tg2, 4286.0, -9648.0) + 3.6
        render_cam("Cam02", (4244.0, cy, -9612.0), (4286.0, ty, -9648.0), rx, rz, ry, lens=24.0,
                   out_name="02_jungfernkopf_rt4_station_sv.png")

    # --- SHOT 03 & 04: HELSA 1:1 NIKOLAIKIRCHE FRONT (SOUTH!) + RATHAUS + FACHWERK OLD TOWN + AERIAL ---
    if only is None or "03" in only or "04" in only:
        clear_scene()
        tg4 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_helsa.json"))
        rx, rz = 19850.0, -700.0
        ry = height_at(tg4, rx, rz)
        build_terrain_mesh(tg4, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "helsa_lossetal_tram4.glb"), 19850.0, -700.0, tg4, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=210.0, sun_el_deg=34.0)

        if only is None or "03" in only:
            cy = height_at(tg4, 19925.0, -633.0) + 5.8
            ty = height_at(tg4, 19931.0, -663.3) + 11.4
            render_cam("Cam03", (19925.0, cy, -633.0), (19931.0, ty, -663.3), rx, rz, ry, lens=18.0,
                       out_name="03_helsa_nikolaikirche_fachwerk_hero.png")

        if only is None or "04" in only:
            setup_sunny_daylight(sun_az_deg=148.0, sun_el_deg=35.0)
            render_cam("Cam04", (19565.0, 392.0, -905.0), (19855.0, 260.0, -685.0), rx, rz, ry, lens=24.0,
                       out_name="04_wave22_helsa_mattenberg_aerial.png")

    # --- SHOT 05 (Bonus QA): KASSEL-PHILIPPINENHOF WARTEBERG ---
    if only is None or "05" in only:
        clear_scene()
        tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_philippinenhof.json"))
        rx, rz = 6570.0, -10450.0
        ry = height_at(tg3, rx, rz)
        build_terrain_mesh(tg3, rx, rz, ry, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "kassel_philippinenhof_warteberg.glb"), 6570.0, -10450.0, tg3, rx, rz, ry)
        setup_sunny_daylight(sun_az_deg=155.0, sun_el_deg=35.0)
        cy = height_at(tg3, 6685.0, -10525.0) + 22.0
        ty = height_at(tg3, 6595.0, -10435.0) + 12.0
        render_cam("Cam05", (6685.0, cy, -10525.0), (6595.0, ty, -10435.0), rx, rz, ry, lens=22.0,
                   out_name="05_philippinenhof_warteberg_sv.png")


if __name__ == "__main__":
    main()

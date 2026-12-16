#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 36:
  01_habichtswald_ehlen_wehrkirche_sv.png   (1:1 Ev. Kirche Ehlen + Rathaus Habichtswald + Fachwerk!)
  02_calden_johanneskirche_rathaus_sv.png   (1:1 40.5m Ev. Johanneskirche Calden + Rathaus + Fachwerk!)
  03_espenau_hohenkirchen_kirche_hero.png   (1:1 31.2m Ev. Kirche Hohenkirchen + 2-tier Welsche Haube!)
  04_espenau_moenchehof_rt1_bahnhof_sv.png  (1:1 Bahnhof Espenau-Moenchehof + RT1 Gleis 1/3 + Rathaus!)
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave36_preview"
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

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.96, 0.89)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_el_deg), 0.0, math.radians(sun_az_deg))


def render_cam(name, cam_w, tgt_w, tg, ref_x, ref_z, ref_y, lens=28.0):
    cx, cz, ch = cam_w
    tx, tz, th = tgt_w
    cam_pos = Vector((cx - ref_x, -(cz - ref_z), height_at(tg, cx, cz) + ch - ref_y))
    tgt_pos = Vector((tx - ref_x, -(tz - ref_z), height_at(tg, tx, tz) + th - ref_y))
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_start = 0.5
    cam_d.clip_end = 4500.0
    cam_o = bpy.data.objects.new(name, cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = cam_pos
    cam_o.rotation_euler = (tgt_pos - cam_pos).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_o
    out = os.path.join(OUT_DIR, name + ".png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER-W36] Saved {out} ({os.path.getsize(out)/1024:.0f} KB)", flush=True)


def main():
    # 1. Habichtswald-Ehlen: 1:1 Ev. Kirche Ehlen + Rathaus Habichtswald + Fachwerk!
    clear_scene()
    tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_ehlen.json"))
    ax1, az1 = -6475.00, -7810.00
    ay1 = height_at(tg1, ax1, az1)
    build_terrain_mesh(tg1, ax1, az1, ay1, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "habichtswald_ehlen_wehrkirche.glb"), ax1, az1, tg1, ax1, az1, ay1)
    setup_sunny_daylight(sun_az_deg=148.0, sun_el_deg=34.0)
    render_cam("01_habichtswald_ehlen_wehrkirche_sv",
               (-6506.0, -7758.0, 22.0), (-6472.0, -7796.0, 12.0), tg1, ax1, az1, ay1, lens=26.0)

    # 2. Calden Village Core: 1:1 40.5m Ev. Johanneskirche Calden + Rathaus + B 7 + Fachwerk!
    clear_scene()
    tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_calden.json"))
    ax2, az2 = -60.00, -17480.00
    ay2 = height_at(tg2, ax2, az2)
    build_terrain_mesh(tg2, ax2, az2, ay2, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "calden_johanneskirche_dorfkern.glb"), ax2, az2, tg2, ax2, az2, ay2)
    setup_sunny_daylight(sun_az_deg=146.0, sun_el_deg=34.0)
    render_cam("02_calden_johanneskirche_rathaus_sv",
               (-68.0, -17408.0, 26.0), (-92.0, -17474.0, 16.0), tg2, ax2, az2, ay2, lens=26.0)

    # 3. Espenau-Hohenkirchen: 1:1 31.2m Ev. Kirche Hohenkirchen w/ 2-tier Welsche Haube + Fachwerk!
    clear_scene()
    tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_hohenkirchen.json"))
    ax3, az3 = 4925.00, -16215.00
    ay3 = height_at(tg3, ax3, az3)
    build_terrain_mesh(tg3, ax3, az3, ay3, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "espenau_hohenkirchen_kirche.glb"), ax3, az3, tg3, ax3, az3, ay3)
    setup_sunny_daylight(sun_az_deg=145.0, sun_el_deg=34.0)
    render_cam("03_espenau_hohenkirchen_kirche_hero",
               (4962.0, -16152.0, 24.0), (4922.0, -16196.0, 14.0), tg3, ax3, az3, ay3, lens=28.0)

    # 4. Espenau-Moenchehof RT1: 1:1 19th-c. Bahnhof Espenau-Moenchehof + Twin RT1 Platforms + Rathaus!
    clear_scene()
    tg4 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_moenchehof.json"))
    ax4, az4 = 3740.00, -15365.00
    ay4 = height_at(tg4, ax4, az4)
    build_terrain_mesh(tg4, ax4, az4, ay4, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "espenau_moenchehof_rt1.glb"), ax4, az4, tg4, ax4, az4, ay4)
    setup_sunny_daylight(sun_az_deg=150.0, sun_el_deg=35.0)
    render_cam("04_espenau_moenchehof_rt1_bahnhof_sv",
               (3776.0, -15334.0, 14.0), (3720.0, -15362.0, 6.0), tg4, ax4, az4, ay4, lens=28.0)


if __name__ == "__main__":
    main()

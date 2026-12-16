#!/usr/bin/env python3
"""
Render 6 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 61:
  01_burghasungen_kloster_hasungen_1074.png  (1074 Kloster Hasungen 31m Kirchturmruine + 480m basalt mesa + Burghasungen!)
  02_gieselwerder_christuskirche_weser.png   (Ev. Christuskirche + Fachwerk Rathaus Muehlenplatz + Upper Weser!)
  03_allendorf_eder_viessmann_campus.png     (1:1 Viessmann Werk 1 HQ Campus w/ orange flags & roof logos!)
  03b_allendorf_eder_kirche_altstadt.png     (Ev. Kirche Allendorf (Eder) + Upper Eder Fachwerk/slate Altstadt!)
  04_habichtswald_doernberg_kirche_579m.png  (Ev. Kirche Doernberg curved 2-tier slate cupola + Habichtswald village!)
  04b_naturparkzentrum_hoher_doernberg.png   (Naturparkzentrum Habichtswald on 579m Hoher Doernberg plateau!)
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave61_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave61_preview"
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
            uvs.append(((wx - ref_x) / 20.0, -(wz - ref_z) / 20.0))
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


def setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0):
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
    cam_d.clip_end = 6000.0
    cam_o = bpy.data.objects.new(name, cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = cam_pos
    cam_o.rotation_euler = (tgt_pos - cam_pos).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_o
    out = os.path.join(OUT_DIR, name + ".png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER-W61] {name}.png ({os.path.getsize(out)/1024:.0f} KB)", flush=True)


def main():
    # 1. Zierenberg-Burghasungen (1074 Kloster Hasungen 31m Kirchturmruine + 480m Basalt Mesa!)
    clear_scene()
    tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_burghasungen.json"))
    ref1 = (-8760.0, -7870.0, height_at(tg1, -8760.0, -7870.0))
    build_terrain_mesh(tg1, *ref1, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "zierenberg_burghasungen_kloster_1074.glb"), -8760.0, -7870.0, tg1, *ref1)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("01_burghasungen_kloster_hasungen_1074",
               (-8805.0, -7692.0, 22.0), (-8844.0, -7750.0, 14.0), tg1, *ref1, lens=24.0)

    # 2. Wesertal-Gieselwerder (Ev. Christuskirche + Fachwerk Rathaus Muehlenplatz + Upper Weser!)
    clear_scene()
    tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_gieselwerder.json"))
    ref2 = (10090.0, -38640.0, height_at(tg2, 10090.0, -38640.0))
    build_terrain_mesh(tg2, *ref2, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "wesertal_gieselwerder_weser.glb"), 10090.0, -38640.0, tg2, *ref2)
    setup_sunny_daylight(sun_az_deg=144.0, sun_el_deg=35.0)
    render_cam("02_gieselwerder_christuskirche_weser",
               (10158.0, -38612.0, 18.0), (10094.0, -38672.0, 14.0), tg2, *ref2, lens=24.0)

    # 3. Allendorf (Eder) -- 1:1 Viessmann Werk 1 HQ Campus + Ev. Kirche Altstadt!
    clear_scene()
    tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_allendorf_eder.json"))
    ref3 = (-50700.0, 24830.0, height_at(tg3, -50700.0, 24830.0))
    build_terrain_mesh(tg3, *ref3, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "allendorf_eder_altstadt_viessmann.glb"), -50700.0, 24830.0, tg3, *ref3)
    setup_sunny_daylight(sun_az_deg=140.0, sun_el_deg=34.0)
    render_cam("03_allendorf_eder_viessmann_campus",
               (-50595.0, 25130.0, 18.0), (-50580.0, 25035.0, 12.0), tg3, *ref3, lens=24.0)
    render_cam("03b_allendorf_eder_kirche_altstadt",
               (-50974.0, 24756.0, 18.0), (-51029.0, 24711.0, 14.0), tg3, *ref3, lens=24.0)

    # 4a. Habichtswald-Doernberg (Ev. Kirche Doernberg curved 2-tier slate cupola + village!)
    clear_scene()
    tg4a = load_tgrid(os.path.join(SCRIPT_DIR, "grid_doernberg.json"))
    ref4a = (-4120.0, -9920.0, height_at(tg4a, -4120.0, -9920.0))
    build_terrain_mesh(tg4a, *ref4a, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "habichtswald_doernberg_579m.glb"), -4120.0, -9920.0, tg4a, *ref4a)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("04_habichtswald_doernberg_kirche_579m",
               (-4065.0, -9854.0, 18.0), (-4116.0, -9908.0, 16.0), tg4a, *ref4a, lens=24.0)

    # 4b. 579m Hoher Doernberg -- Naturparkzentrum Habichtswald!
    clear_scene()
    tg4b = load_tgrid(os.path.join(SCRIPT_DIR, "grid_naturpark.json"))
    ref4b = (-4085.0, -12430.0, height_at(tg4b, -4085.0, -12430.0))
    build_terrain_mesh(tg4b, *ref4b, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "habichtswald_naturparkzentrum_579m.glb"), -4085.0, -12430.0, tg4b, *ref4b)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("04b_naturparkzentrum_hoher_doernberg",
               (-4072.0, -12345.0, 16.0), (-4085.0, -12430.0, 8.0), tg4b, *ref4b, lens=24.0)


if __name__ == "__main__":
    main()

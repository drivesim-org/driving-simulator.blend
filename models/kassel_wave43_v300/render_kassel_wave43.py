#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 43:
  01_bugasee_fuldaaue_pavilion_pier_hero.png (1:1 Seglerheim/Strandbad Fuldaaue + 75m arched Holzsteg + boat jetty over Bugasee!)
  02_nordshausen_klosterkirche_1257_sv.png   (1:1 1257 Klosterkirche Nordshausen + slender slate Dachreiter + Fachwerk!)
  03_huemme_rt1_bahnhof_1848_sv.png          (1:1 1848 Bahnhof Huemme + 0.00m-snapped Gleis 1 & Mittelbahnsteig RT1 + live tracks!)
  04_huemme_fachwerk_turm_kirche_sv.png      (1:1 Ev. Kirche Huemme octagonal 3D Fachwerk belfry + red/gold clock + Hauptstrasse!)
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave43_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave43_preview"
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


def add_preview_water_plane(wx0, wx1, wz0, wz1, water_y, ref_x, ref_z, ref_y):
    verts = [
        (wx0 - ref_x, -(wz0 - ref_z), water_y - ref_y),
        (wx1 - ref_x, -(wz0 - ref_z), water_y - ref_y),
        (wx1 - ref_x, -(wz1 - ref_z), water_y - ref_y),
        (wx0 - ref_x, -(wz1 - ref_z), water_y - ref_y),
    ]
    mesh = bpy.data.meshes.new("BugaseeWaterMesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new("BugaseeWater", mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("WaterMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.05, 0.24, 0.36, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    obj.data.materials.append(mat)


def add_preview_rail_strips(rails, tg, ref_x, ref_z, ref_y):
    """Render live .fsb track centerlines as ballast + steel rail strips in preview ONLY to verify 0.00m platform alignment!"""
    verts, faces = [], []
    for rl in rails:
        pts = rl["pts"]
        for i in range(len(pts) - 1):
            x1, z1 = pts[i][0], pts[i][2]
            x2, z2 = pts[i + 1][0], pts[i + 1][2]
            dx, dz = x2 - x1, z2 - z1
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            nx, nz = -dz / L * 1.15, dx / L * 1.15
            y1 = height_at(tg, x1, z1) + 0.12 - ref_y
            y2 = height_at(tg, x2, z2) + 0.12 - ref_y
            bi = len(verts)
            verts.extend([
                (x1 - nx - ref_x, -(z1 - nz - ref_z), y1),
                (x1 + nx - ref_x, -(z1 + nz - ref_z), y1),
                (x2 + nx - ref_x, -(z2 + nz - ref_z), y2),
                (x2 - nx - ref_x, -(z2 - nz - ref_z), y2),
            ])
            faces.append((bi, bi + 1, bi + 2, bi + 3))
    mesh = bpy.data.meshes.new("PreviewRailsMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("PreviewRails", mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("RailBallastMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.28, 0.27, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    obj.data.materials.append(mat)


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
    print(f"[RENDER-W43] {name}.png ({os.path.getsize(out)/1024:.0f} KB)", flush=True)


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave43_scene_data.json"), "r", encoding="utf-8"))

    # 1. Kassel-Bugasee / Fuldaaue (Seglerheim Pavilion + 75m Arched Holzsteg Footbridge + Boat Jetty over lake!)
    clear_scene()
    tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_bugasee.json"))
    ref1 = (7215.0, -4475.0, height_at(tg1, 7215.0, -4475.0))
    build_terrain_mesh(tg1, *ref1, stride=2)
    add_preview_water_plane(7000.0, 7260.0, -4640.0, -4340.0, 136.78, *ref1)
    import_glb_at(os.path.join(GLB_DIR, "kassel_bugasee_fuldaaue.glb"), 7215.0, -4475.0, tg1, *ref1)
    setup_sunny_daylight(sun_az_deg=135.0, sun_el_deg=34.0)
    render_cam("01_bugasee_fuldaaue_pavilion_pier_hero",
               (7092.0, -4556.0, 22.0), (7154.0, -4474.0, 3.0), tg1, *ref1, lens=28.0)

    # 2. Kassel-Nordshausen (1257 Klosterkirche Nordshausen + slender slate Dachreiter + Fachwerk!)
    clear_scene()
    tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_nordshausen.json"))
    ref2 = (2135.0, -3110.0, height_at(tg2, 2135.0, -3110.0))
    build_terrain_mesh(tg2, *ref2, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "kassel_nordshausen_klosterkirche.glb"), 2135.0, -3110.0, tg2, *ref2)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=36.0)
    render_cam("02_nordshausen_klosterkirche_1257_sv",
               (2148.0, -3133.0, 10.5), (2190.0, -3089.0, 12.2), tg2, *ref2, lens=26.0)

    # 3. Hofgeismar-Huemme RT1 Terminus (1848 Bahnhof Huemme + 0.00m-snapped Gleis 1 & Mittelbahnsteig + live rails!)
    clear_scene()
    tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_huemme_bf.json"))
    ref3 = (-75.0, -32255.0, height_at(tg3, -75.0, -32255.0))
    build_terrain_mesh(tg3, *ref3, stride=2)
    add_preview_rail_strips(scene["huemme_bf"]["rails"], tg3, *ref3)
    import_glb_at(os.path.join(GLB_DIR, "hofgeismar_huemme_rt1_bahnhof.glb"), -75.0, -32255.0, tg3, *ref3)
    setup_sunny_daylight(sun_az_deg=136.0, sun_el_deg=34.0)
    render_cam("03_huemme_rt1_bahnhof_1848_sv",
               (-146.0, -32264.0, 14.5), (-106.0, -32318.0, 4.5), tg3, *ref3, lens=28.0)

    # 4. Hofgeismar-Huemme Village Core (Ev. Kirche Huemme octagonal 3D Fachwerk belfry + red/gold clock + Hauptstrasse!)
    clear_scene()
    tg4 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_huemme_kirche.json"))
    ref4 = (380.0, -32475.0, height_at(tg4, 380.0, -32475.0))
    build_terrain_mesh(tg4, *ref4, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "hofgeismar_huemme_kirche_fachwerk.glb"), 380.0, -32475.0, tg4, *ref4)
    setup_sunny_daylight(sun_az_deg=148.0, sun_el_deg=35.0)
    render_cam("04_huemme_fachwerk_turm_kirche_sv",
               (368.0, -32441.5, 5.8), (376.5, -32474.0, 11.2), tg4, *ref4, lens=22.0)


if __name__ == "__main__":
    main()

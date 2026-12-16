#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 90:
  01_waldkappel_bischhausen_kirche.png  (1:1 Ev. Kirche Bischhausen Terracotta Dome + Timber Drum!)
  02_bad_wildungen_hundsdorf_kirche.png (1:1 1902 Neo-Gothic Ev. Kirche Hundsdorf + 4 Spirelets!)
  03_knuellwald_berndshausen_kirche.png (1:1 Ev. Kirche Berndshausen Cream/Slate + Crimson Trim + Onion Dome!)
  04_knuellwald_rengshausen_kirche.png  (1:1 Modernist Monopitch Red-Brick Ev. Kirche Rengshausen!)
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave90_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave90_preview"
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


def setup_sunny_daylight(sun_az_deg=325.0, sun_el_deg=35.0):
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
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


def render_cam(name, cam_w, tgt_w, tg, ref_x, ref_z, ref_y, lens=19.5):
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
    print(f"[RENDER-W90] {name}.png ({os.path.getsize(out)/1024:.0f} KB)", flush=True)


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    # 1. Waldkappel-Bischhausen (Open Am Kirchplatz plaza SW looking ENE at 34m Terracotta Dome + Timber Drum!)
    if only is None or "bischhausen" in only:
        clear_scene()
        tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_bischhausen.json"))
        ref1 = (37310.0, 12360.0, height_at(tg1, 37310.0, 12360.0))
        build_terrain_mesh(tg1, *ref1, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "waldkappel_bischhausen_kirche.glb"), 37310.0, 12360.0, tg1, *ref1)
        setup_sunny_daylight(sun_az_deg=315.0, sun_el_deg=35.0)
        render_cam("01_waldkappel_bischhausen_kirche",
                   (37314.0, 12428.0, 14.0), (37348.1, 12411.0, 19.0), tg1, *ref1, lens=16.5)

    # 2. Bad Wildungen-Hundsdorf (19.4m clear SW view of 1902 Neo-Gothic Church + 4 Corner Spirelets!)
    if only is None or "hundsdorf" in only:
        clear_scene()
        tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_hundsdorf.json"))
        ref2 = (-25210.0, 19200.0, height_at(tg2, -25210.0, 19200.0))
        build_terrain_mesh(tg2, *ref2, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "bad_wildungen_hundsdorf_kirche.glb"), -25210.0, 19200.0, tg2, *ref2)
        setup_sunny_daylight(sun_az_deg=325.0, sun_el_deg=35.0)
        render_cam("02_bad_wildungen_hundsdorf_kirche",
                   (-25159.0, 19253.7, 13.0), (-25168.3, 19218.9, 14.5), tg2, *ref2, lens=19.5)

    # 3. Knuellwald-Berndshausen (SW looking NE: 1:1 ref_berndshausen_c2.jpg angle!)
    if only is None or "berndshausen" in only:
        clear_scene()
        tg3 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_berndshausen.json"))
        ref3 = (5690.0, 23250.0, height_at(tg3, 5690.0, 23250.0))
        build_terrain_mesh(tg3, *ref3, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "knuellwald_berndshausen_kirche.glb"), 5690.0, 23250.0, tg3, *ref3)
        setup_sunny_daylight(sun_az_deg=325.0, sun_el_deg=35.0)
        render_cam("03_knuellwald_berndshausen_kirche",
                   (5636.8, 23279.7, 12.5), (5651.8, 23253.7, 13.0), tg3, *ref3, lens=19.5)

    # 4. Knuellwald-Rengshausen (SE looking NW: 1:1 ref_rengshausen_c0.jpg modernist monopitch angle!)
    if only is None or "rengshausen" in only:
        clear_scene()
        tg4 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_rengshausen.json"))
        ref4 = (9650.0, 27300.0, height_at(tg4, 9650.0, 27300.0))
        build_terrain_mesh(tg4, *ref4, stride=2)
        import_glb_at(os.path.join(GLB_DIR, "knuellwald_rengshausen_kirche.glb"), 9650.0, 27300.0, tg4, *ref4)
        setup_sunny_daylight(sun_az_deg=40.0, sun_el_deg=35.0)
        render_cam("04_knuellwald_rengshausen_kirche",
                   (9644.5, 27329.7, 10.5), (9628.0, 27298.5, 10.5), tg4, *ref4, lens=20.5)


if __name__ == "__main__":
    main()

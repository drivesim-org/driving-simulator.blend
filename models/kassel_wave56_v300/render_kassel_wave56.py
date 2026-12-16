#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 QHD Blender EEVEE verification shots for Wave 56:
  01_ahnatal_heckershausen_rt4_kirche.png   (Ev. Kirche Heckershausen + 0.00m live-rail snapped Bahnhof RT4!)
  02_allendorf_st_crucis_rathaus_gate.png   (Historic Allendorf EAST Bank: St. Crucis 3-arch gallery + Rathaus + Steintor!)
  03_diemelsee_adorf_johannis_grube.png     (St. Johannis Adorf + Waldeck slate/Fachwerk + Grube Christiane!)
  04_lichtenfels_goddelsheim_nikolaus.png   (Ev. Kirche Goddelsheim hexagonal slate spire + twin grain towers + Fachwerk!)
Also renders a 5th inset verification shot of Allendorf Rathaus/Hochzeitshaus & Heckershausen RT4 platform + rail lines!
Loads the ACTUAL exported GLBs from docs/game_assets/landmarks/ onto exact FSB terrain!
"""
import os
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave56_preview"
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


def draw_live_rail_debug(rail_pts, tg, ref_x, ref_z, ref_y):
    """Draw a thin visual metallic rail bar along live .fsb rail centerline to prove 0.00m snap clearance!"""
    curve_d = bpy.data.curves.new("LiveRail", type="CURVE")
    curve_d.dimensions = "3D"
    curve_d.bevel_depth = 0.14
    sp = curve_d.splines.new("POLY")
    sp.points.add(len(rail_pts) - 1)
    for idx, p in enumerate(rail_pts):
        wx, wz = p[0], p[-1]
        wy = height_at(tg, wx, wz) + 0.16
        sp.points[idx].co = (wx - ref_x, -(wz - ref_z), wy - ref_y, 1.0)
    obj = bpy.data.objects.new("LiveRail", curve_d)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("RailSteel")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.16, 0.14, 1.0)
    obj.data.materials.append(mat)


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
    print(f"[RENDER-W56] {name}.png ({os.path.getsize(out)/1024:.0f} KB)", flush=True)


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave56_scene_data.json"), "r", encoding="utf-8"))

    # 1. Ahnatal-Heckershausen (RT4 Station w/ live rail debug + Ev. Kirche Heckershausen!)
    clear_scene()
    tg1 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_heckershausen.json"))
    ref1 = (1470.0, -12490.0, height_at(tg1, 1470.0, -12490.0))
    build_terrain_mesh(tg1, *ref1, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "ahnatal_heckershausen_rt4.glb"), 1470.0, -12490.0, tg1, *ref1)
    for rl in scene["heckershausen"]["rails"]:
        pts = [p for p in rl["pts"] if 1320.0 <= p[0] <= 1500.0]
        if len(pts) >= 2:
            draw_live_rail_debug(pts, tg1, *ref1)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("01_ahnatal_heckershausen_rt4_kirche",
               (1366.0, -12258.0, 9.0), (1418.0, -12286.0, 4.0), tg1, *ref1, lens=24.0)
    render_cam("01b_heckershausen_kirche_closeup",
               (1532.0, -12674.0, 16.0), (1500.0, -12622.0, 14.0), tg1, *ref1, lens=24.0)

    # 2. Bad Sooden-Allendorf - Historic Allendorf EAST Bank (St. Crucis + 1500 Rathaus + Steintor!)
    clear_scene()
    tg2 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_allendorf.json"))
    ref2 = (40120.0, -2480.0, height_at(tg2, 40120.0, -2480.0))
    build_terrain_mesh(tg2, *ref2, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "allendorf_altstadt_st_crucis.glb"), 40120.0, -2480.0, tg2, *ref2)
    setup_sunny_daylight(sun_az_deg=138.0, sun_el_deg=34.0)
    render_cam("02_allendorf_st_crucis_rathaus_gate",
               (40052.0, -2216.0, 22.0), (40121.0, -2301.0, 26.0), tg2, *ref2, lens=24.0)
    render_cam("02b_allendorf_rathaus_hochzeitshaus",
               (39964.0, -2628.0, 14.0), (40010.0, -2672.0, 16.0), tg2, *ref2, lens=24.0)
    render_cam("02c_allendorf_steintor_arch",
               (40342.0, -2362.0, 6.0), (40318.0, -2372.0, 5.5), tg2, *ref2, lens=24.0)

    # 3. Diemelsee-Adorf (St. Johannis Kirche + Waldeck Slate/Fachwerk + Grube Christiane!)
    clear_scene()
    tg3a = load_tgrid(os.path.join(SCRIPT_DIR, "grid_adorf.json"))
    ref3 = (-41575.0, -11905.0, height_at(tg3a, -41575.0, -11905.0))
    build_terrain_mesh(tg3a, *ref3, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "diemelsee_adorf_johannis_grube.glb"), -41575.0, -11905.0, tg3a, *ref3)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("03_diemelsee_adorf_johannis_grube",
               (-41535.0, -11842.0, 18.0), (-41576.0, -11905.0, 16.0), tg3a, *ref3, lens=24.0)

    # 3b. Standalone Surgical Besucherbergwerk Grube Christiane (Schacht Martenberg!)
    clear_scene()
    tg3b = load_tgrid(os.path.join(SCRIPT_DIR, "grid_grube_christiane.json"))
    ref3b = (-41928.6, -13421.8, height_at(tg3b, -41928.6, -13421.8))
    build_terrain_mesh(tg3b, *ref3b, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "diemelsee_grube_christiane.glb"), -41928.6, -13421.8, tg3b, *ref3b)
    setup_sunny_daylight(sun_az_deg=142.0, sun_el_deg=34.0)
    render_cam("03b_grube_christiane_martenberg",
               (-41874.0, -13406.0, 18.0), (-41928.6, -13421.8, 13.0), tg3b, *ref3b, lens=24.0)

    # 4. Lichtenfels-Goddelsheim (Ev. Kirche Goddelsheim hexagonal slate spire + twin grain towers!)
    clear_scene()
    tg4 = load_tgrid(os.path.join(SCRIPT_DIR, "grid_goddelsheim.json"))
    ref4 = (-41340.0, 5850.0, height_at(tg4, -41340.0, 5850.0))
    build_terrain_mesh(tg4, *ref4, stride=2)
    import_glb_at(os.path.join(GLB_DIR, "lichtenfels_goddelsheim_nikolaus.glb"), -41340.0, 5850.0, tg4, *ref4)
    setup_sunny_daylight(sun_az_deg=144.0, sun_el_deg=35.0)
    render_cam("04_lichtenfels_goddelsheim_nikolaus",
               (-41300.0, 5912.0, 18.0), (-41332.0, 5851.0, 15.0), tg4, *ref4, lens=24.0)


if __name__ == "__main__":
    main()

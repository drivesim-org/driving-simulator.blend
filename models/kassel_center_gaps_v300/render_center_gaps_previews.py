#!/usr/bin/env python3
"""
QHD (2560x1440) Blender Verification Renderer for all 4 Kassel Center Gap Landmarks (DriveSim 3.0.0):
  1. 01_am_stern_hub_hero.png               : Eye-level/elevated hero view of Am Stern star junction, Sternhaus, DFIs & Mercedes-Star tower
  2. 02_am_stern_platform_dfi_macro.png     : Close-up verification of KVG cantilevered DFI, HH monolith, shelter & grooved rails
  3. 03_scheidemannplatz_checkerboard.png   : Hero view of Scheidemannplatz checkerboard plaza, circular planter, Handwerkskammer & Hochhaus
  4. 04_lutherplatz_lutherkirchturm.png     : Hero view of 73.6m Lutherkirchturm (brick arch scar, CROSS banner, clocks), Trafohaus & tram stop
  5. 05_staendeplatz_staendehaus.png        : Hero view of Neo-Renaissance Staendehaus, landscaped Staendeplatz promenade & tram stop
  6. 06_grimmwelt_weinberg_hero.png         : Hero south-east view of GRIMMWELT stepped travertine terraces, slit windows & Weinberg walls
  7. 07_grimmwelt_entrance_courtyard.png    : Close-up of GRIMMWELT north entrance courtyard, circular concrete planter, foyer & typography
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import center_gaps_common as cg

GLB_DIR = cg.OUT_GAME
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_center_gaps_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def world_to_scene(wx: float, wz: float, wy: float, rx: float, rz: float, ry: float) -> Vector:
    return Vector((wx - rx, -(wz - rz), wy - ry))


def import_glb_placed(glb_name: str, ax: float, az: float, samp, rx: float, rz: float, ry: float):
    path = os.path.join(GLB_DIR, glb_name)
    assert os.path.exists(path), f"Missing GLB: {path}"
    ay = samp.height_at(ax, az)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    loc = world_to_scene(ax, az, ay, rx, rz, ry)
    for r in roots:
        r.location += loc
    print(f"[PREVIEW] Loaded {glb_name:36s} @ ({ax:.1f}, {ay:.2f}, {az:.1f})", flush=True)


def add_terrain_backdrop(samp, x0, x1, z0, z1, rx, rz, ry, tex_name="cg_asphalt.jpg", nor_name="cg_asphalt_nor.jpg"):
    mb = cg.MeshBuilder()
    mat_gnd = cg.make_pbr_mat(
        "Prev_Ground",
        os.path.join(cg.TEX_DIR, tex_name),
        os.path.join(cg.TEX_DIR, nor_name),
        normal_str=0.35, rough_val=0.86, spec=0.18,
    )
    step = 4.0
    nx = max(2, int((x1 - x0) / step))
    nz = max(2, int((z1 - z0) / step))
    grid = []
    for iz in range(nz + 1):
        wz = z0 + iz * step
        row = []
        for ix in range(nx + 1):
            wx = x0 + ix * step
            wy = samp.surface_at(wx, wz) - 0.05
            row.append(world_to_scene(wx, wz, wy, rx, rz, ry))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            mb.add_quad(
                grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix],
                [(ix * 0.4, iz * 0.4), ((ix + 1) * 0.4, iz * 0.4), ((ix + 1) * 0.4, (iz + 1) * 0.4), (ix * 0.4, (iz + 1) * 0.4)],
                0,
            )
    mesh = bpy.data.meshes.new("Prev_Terrain_Mesh")
    obj = bpy.data.objects.new("Prev_Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_gnd)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()


def setup_render_and_lighting(sun_rot_z_deg: float = -45.0):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 24
        scene.cycles.use_denoising = True
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("KasselDaySky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        try:
            sky.sky_type = "NISHITA"
        except Exception:
            pass
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(34.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_rot_z_deg + 180.0)
    bg.inputs["Strength"].default_value = 0.24
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    scene.view_settings.exposure = -0.45

    sun_d = bpy.data.lights.new("Sun_Key", type="SUN")
    sun_d.energy = 2.4
    sun_d.color = (1.0, 0.96, 0.88)
    sun_o = bpy.data.objects.new("Sun_Key", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(50.0), math.radians(10.0), math.radians(sun_rot_z_deg))

    fill_d = bpy.data.lights.new("Sky_Fill", type="SUN")
    fill_d.energy = 0.42
    fill_d.color = (0.76, 0.86, 1.0)
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Sky_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(65.0), 0.0, math.radians(sun_rot_z_deg + 160.0))

    cam_d = bpy.data.cameras.new("Cam")
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def render_shot(name: str, cam_obj, eye_w, tgt_w, lens_mm: float, rx: float, rz: float, ry: float):
    eye = world_to_scene(eye_w[0], eye_w[2], eye_w[1], rx, rz, ry)
    tgt = world_to_scene(tgt_w[0], tgt_w[2], tgt_w[1], rx, rz, ry)
    cam_obj.location = eye
    cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1800.0
    cam_obj.rotation_euler = (tgt - eye).normalized().to_track_quat("-Z", "Y").to_euler()
    out_p = os.path.join(PREV_DIR, name)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {name:38s} ({os.path.getsize(out_p)//1024:4d} KB)", flush=True)


def render_am_stern():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_am_stern.json"))
    RX, RZ = 6868.0, -7316.0
    RY = samp.height_at(RX, RZ)
    add_terrain_backdrop(samp, 6765.0, 7000.0, -7445.0, -7225.0, RX, RZ, RY)
    import_glb_placed("kassel_am_stern_tram_hub.glb", 6868.0, -7316.0, samp, RX, RZ, RY)
    cam = setup_render_and_lighting(sun_rot_z_deg=-40.0)
    # 1. Hero wide view across Am Stern 4-way star junction toward Sternhaus & Mercedes-Star Hochhaus (unobstructed!)
    render_shot("01_am_stern_hub_hero.png", cam,
                (6846.0, samp.surface_at(6846.0, -7258.0) + 32.0, -7258.0),
                (6876.0, samp.surface_at(6876.0, -7332.0) + 10.0, -7332.0), 22.0, RX, RZ, RY)
    # 2. Eye-level POV along Platform 0 showing KVG cantilevered DFI, HH monolith, shelter & Sternhaus!
    render_shot("02_am_stern_platform_dfi_macro.png", cam,
                (6835.0, samp.surface_at(6835.0, -7272.0) + 2.4, -7272.0),
                (6866.0, samp.surface_at(6866.0, -7270.0) + 3.6, -7270.0), 24.0, RX, RZ, RY)


def render_scheidemannplatz():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_scheidemannplatz.json"))
    RX, RZ = 6312.0, -7118.0
    RY = samp.height_at(RX, RZ)
    add_terrain_backdrop(samp, 6175.0, 6378.0, -7230.0, -6995.0, RX, RZ, RY)
    import_glb_placed("kassel_scheidemannplatz_hub.glb", 6312.0, -7118.0, samp, RX, RZ, RY)
    cam = setup_render_and_lighting(sun_rot_z_deg=-55.0)
    # 3. Hero view across Scheidemannplatz checkerboard plaza, circular planter, Handwerkskammer, Volksbank & Hochhaus!
    render_shot("03_scheidemannplatz_checkerboard.png", cam,
                (6308.0, samp.surface_at(6308.0, -7122.0) + 12.0, -7122.0),
                (6268.0, samp.surface_at(6268.0, -7094.0) + 6.5, -7094.0), 22.0, RX, RZ, RY)
    render_shot("03b_scheidemannplatz_overview.png", cam,
                (6250.0, samp.surface_at(6250.0, -7040.0) + 34.0, -7040.0),
                (6318.0, samp.surface_at(6318.0, -7135.0) + 10.0, -7135.0), 24.0, RX, RZ, RY)


def render_luther_staende():
    cg.clear_scene()
    s_luth = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_lutherplatz.json"))
    s_stnd = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_staendeplatz.json"))
    s_sch  = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_scheidemannplatz.json"))
    samp = cg.MultiSampler([s_luth, s_stnd, s_sch])

    # Shot 4: Lutherplatz & 73.6m Lutherkirchturm
    RX, RZ = 6610.0, -7330.0
    RY = samp.height_at(RX, RZ)
    add_terrain_backdrop(samp, 6490.0, 6735.0, -7440.0, -7255.0, RX, RZ, RY)
    import_glb_placed("kassel_lutherplatz_staendeplatz.glb", 6330.0, -7140.0, samp, RX, RZ, RY)
    cam = setup_render_and_lighting(sun_rot_z_deg=35.0)
    render_shot("04_lutherplatz_lutherkirchturm.png", cam,
                (6665.0, samp.surface_at(6665.0, -7372.0) + 14.0, -7372.0),
                (6607.5, samp.height_at(6607.5, -7318.5) + 24.0, -7318.5), 22.0, RX, RZ, RY)

    # Shot 5: Staendeplatz Promenade & Neo-Renaissance Staendehaus
    cg.clear_scene()
    RX2, RZ2 = 6140.0, -6960.0
    RY2 = samp.height_at(RX2, RZ2)
    add_terrain_backdrop(samp, 5955.0, 6255.0, -7100.0, -6815.0, RX2, RZ2, RY2)
    import_glb_placed("kassel_lutherplatz_staendeplatz.glb", 6330.0, -7140.0, samp, RX2, RZ2, RY2)
    cam2 = setup_render_and_lighting(sun_rot_z_deg=-45.0)
    render_shot("05_staendeplatz_staendehaus.png", cam2,
                (6160.0, samp.surface_at(6160.0, -6975.0) + 16.0, -6975.0),
                (6204.0, samp.height_at(6204.0, -7052.0) + 8.5, -7052.0), 24.0, RX2, RZ2, RY2)
    render_shot("05b_staendeplatz_tram_stop.png", cam2,
                (6058.0, samp.surface_at(6058.0, -6870.0) + 2.8, -6870.0),
                (6018.0, samp.surface_at(6018.0, -6892.0) + 2.4, -6892.0), 24.0, RX2, RZ2, RY2)


def render_grimmwelt():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_grimmwelt.json"))
    RX, RZ = 6110.1, -6312.3
    RY = samp.height_at(RX, RZ)
    add_terrain_backdrop(samp, 6045.0, 6235.0, -6385.0, -6225.0, RX, RZ, RY,
                         tex_name="cg_park_grass.jpg", nor_name="cg_park_grass_nor.jpg")
    import_glb_placed("kassel_grimmwelt_weinberg.glb", 6110.1, -6312.3, samp, RX, RZ, RY)
    cam = setup_render_and_lighting(sun_rot_z_deg=-35.0)
    # 6. Hero south-east view showing GRIMMWELT stepped cantilevered terraces, slit windows & Weinberg stone walls!
    render_shot("06_grimmwelt_weinberg_hero.png", cam,
                (6178.0, samp.height_at(6178.0, -6262.0) + 18.0, -6262.0),
                (6108.0, samp.height_at(6108.0, -6312.0) + 6.5, -6312.0), 26.0, RX, RZ, RY)
    # 7. Close-up of north entrance courtyard on Weinbergstrasse 21 (planter, glass foyer, Falada, typography & stairs!)
    render_shot("07_grimmwelt_entrance_courtyard.png", cam,
                (6128.0, samp.height_at(6128.0, -6348.0) + 3.2, -6348.0),
                (6108.0, samp.height_at(6108.0, -6330.0) + 4.8, -6330.0), 22.0, RX, RZ, RY)


def main():
    render_am_stern()
    render_scheidemannplatz()
    render_luther_staende()
    render_grimmwelt()
    print("[PREVIEW] All QHD (2560x1440) Kassel Center Gap previews rendered cleanly!", flush=True)


if __name__ == "__main__":
    main()

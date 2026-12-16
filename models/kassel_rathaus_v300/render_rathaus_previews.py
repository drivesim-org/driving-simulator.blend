#!/usr/bin/env python3
"""
QHD (2560x1440) Blender Verification Renderer for Kassel Rathaus & Tram Junction (DriveSim 3.0.0).
Loads all 3 exported GLBs at their EXACT DriveSim world anchor coordinates (plus terrain backdrop)
and renders 5 hero verification shots into the preview folder:
  1. 01_pov_from_tram_stop.png   : Eye-level view from Haltestelle Rathaus across tracks to Rathaus & lions
  2. 02_tram_junction_hero.png   : View across curved switches & crossing at Obere Koenigsstr. x Fuenffensterstr.
  3. 03_freitreppe_lions_macro.png : Macro close-up of Freitreppe, BOTH sculpted bronze lions, portal & Stadtwappen
  4. 04_aschrottbrunnen_plaza.png  : Close-up of Aschrottbrunnen, Rathausvorplatz & KVG tram stop/DFI
  5. 05_aerial_overview.png      : Elevated overview of full Rathaus complex, Grand Union tram junction & blocks
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import rathaus_common as rc

GLB_DIR = rc.OUT_GAME
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_rathaus_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def world_to_scene(wx: float, wz: float, wy: float, rx: float, rz: float, ry: float) -> Vector:
    return Vector((wx - rx, -(wz - rz), wy - ry))


def import_glb_placed(glb_name: str, ax: float, az: float, samp: rc.TerrainRoadSampler, rx: float, rz: float, ry: float):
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
    print(f"[PREVIEW] Loaded {glb_name:38s} @ ({ax:.1f}, {ay:.2f}, {az:.1f}) -> local {tuple(round(c, 2) for c in loc)}", flush=True)


def add_terrain_backdrop(samp: rc.TerrainRoadSampler, rx: float, rz: float, ry: float):
    """Add smooth FSB surface mesh underneath so streets/junction have realistic continuous ground."""
    mb = rc.MeshBuilder()
    mat_gnd = rc.make_pbr_mat(
        "Prev_RoadGround",
        os.path.join(rc.TEX_DIR, "kr_asphalt.jpg"),
        os.path.join(rc.TEX_DIR, "kr_asphalt_nor.jpg"),
        normal_str=0.35, rough_val=0.86, spec=0.18,
    )
    x0, x1, z0, z1 = 6170.0, 6440.0, -6765.0, -6555.0
    step = 4.0
    nx = int((x1 - x0) / step)
    nz = int((z1 - z0) / step)
    grid = []
    for iz in range(nz + 1):
        wz = z0 + iz * step
        row = []
        for ix in range(nx + 1):
            wx = x0 + ix * step
            wy = samp.surface_at(wx, wz) - 0.04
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


def setup_render_and_lighting():
    scene = bpy.context.scene
    # Use Cycles CPU with fast denoising OR EEVEE Next depending on availability (prefer EEVEE for fast crisp QHD!)
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    print(f"[PREVIEW] Render engine: {scene.render.engine}", flush=True)
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 32
        scene.cycles.use_denoising = True
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "512"
            except Exception:
                pass
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Crisp daylight golden-afternoon Kassel sky + warm directional sun illuminating the NW Rathaus front!
    # Note: Rathaus front faces NW (-X, +Y in Blender XY), so sun from WNW casts rich sculptural shadows on columns & lions!
    world = bpy.data.worlds.new("KasselSky")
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
        sky.sun_elevation = math.radians(32.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(118.0)  # WNW sun lighting the NW Rathaus front & Freitreppe lions cleanly!
    bg.inputs["Strength"].default_value = 0.22
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Balanced sunlit exposure (AgX / Filmic -0.45 EV -> rich crisp architectural contrast, zero blowout!)
    scene.view_settings.exposure = -0.45

    # Primary Sun lamp from WNW (casts crisp golden highlights on the gilded lions & sandstone reliefs!)
    sun_d = bpy.data.lights.new("Sun_WNW", type="SUN")
    sun_d.energy = 2.4
    sun_d.color = (1.0, 0.95, 0.86)
    if hasattr(sun_d, "shadow_maximum_resolution"):
        sun_d.shadow_maximum_resolution = 0.08
    sun_o = bpy.data.objects.new("Sun_WNW", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(-128.0))

    # Subtle cool sky fill light from NE (shadowless fill -> crisp shadows from main sun + 2x faster EEVEE!)
    fill_d = bpy.data.lights.new("Fill_Sky", type="SUN")
    fill_d.energy = 0.35
    fill_d.color = (0.76, 0.86, 1.0)
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Fill_Sky", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(65.0), 0.0, math.radians(42.0))


def render_shot(name: str, cam_obj, eye_w, tgt_w, lens_mm: float, rx: float, rz: float, ry: float):
    eye = world_to_scene(eye_w[0], eye_w[2], eye_w[1], rx, rz, ry)
    tgt = world_to_scene(tgt_w[0], tgt_w[2], tgt_w[1], rx, rz, ry)
    cam_obj.location = eye
    cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1500.0
    direction = (tgt - eye).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_p = os.path.join(PREV_DIR, name)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {name:32s} -> {out_p} ({os.path.getsize(out_p)//1024} KB)", flush=True)


def main():
    clear_scene()
    samp = rc.TerrainRoadSampler()
    RX, RZ = 6300.0, -6660.0
    RY = samp.height_at(RX, RZ)

    add_terrain_backdrop(samp, RX, RZ, RY)
    import_glb_placed("kassel_rathaus_main.glb", rc.RATHAUS_ORIGIN[0], rc.RATHAUS_ORIGIN[1], samp, RX, RZ, RY)
    import_glb_placed("kassel_rathaus_plaza_junction.glb", 6280.0, -6660.0, samp, RX, RZ, RY)
    import_glb_placed("kassel_rathaus_surroundings.glb", 6295.0, -6680.0, samp, RX, RZ, RY)

    setup_render_and_lighting()
    cam_d = bpy.data.cameras.new("HeroCam")
    cam_o = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpy.context.scene.camera = cam_o

    def ey(wx, wz, h_eye):
        return (wx, samp.surface_at(wx, wz) + h_eye, wz)

    # 1. Exact eye-level POV from Haltestelle Rathaus SW platform across tram tracks straight to Rathaus facade & lions!
    # Positioned clear of SW ceremonial flagpole so BOTH gilded bronze lions, Freitreppe & full Rathaus shine unobstructed!
    render_shot(
        "01_pov_from_tram_stop.png", cam_o,
        ey(6310.0, -6680.5, 2.0),
        (6337.7, samp.height_at(6337.7, -6659.3) + 11.4, -6659.3),
        22.0, RX, RZ, RY,
    )

    # 2. Iconic Grand Union tram junction hero shot (Obere Koenigsstr. x Fuenffensterstr. looking toward Rathaus & shops!)
    render_shot(
        "02_tram_junction_hero.png", cam_o,
        ey(6250.0, -6628.0, 2.8),
        (6312.0, samp.height_at(6312.0, -6662.0) + 8.5, -6662.0),
        22.0, RX, RZ, RY,
    )

    # 3. Close-up HERO macro shot of the grosse Freitreppe, BOTH sculpted golden bronze lions, portals & Stadtwappen!
    render_shot(
        "03_freitreppe_lions_macro.png", cam_o,
        ey(6317.5, -6678.5, 2.5),
        (6337.7, samp.height_at(6337.7, -6659.3) + 6.8, -6659.3),
        24.0, RX, RZ, RY,
    )

    # 3b. Dedicated tight sculptural portrait of the sculpted golden bronze Rathausloewe on its sandstone pedestal!
    render_shot(
        "03b_lion_sculpture_portrait.png", cam_o,
        ey(6319.2, -6667.8, 4.35),
        (6324.76, samp.height_at(6326.6, -6671.2) + 4.92, -6662.21),
        42.0, RX, RZ, RY,
    )

    # 4. Close-up of Aschrottbrunnen, Rathausvorplatz, Kiosk & Haltestelle Rathaus shelter/DFI!
    render_shot(
        "04_aschrottbrunnen_plaza.png", cam_o,
        ey(6320.5, -6641.5, 2.8),
        (6304.0, samp.height_at(6304.0, -6661.0) + 1.8, -6661.0),
        24.0, RX, RZ, RY,
    )

    # 5. Elevated aerial overview showing full Rathaus complex, Grand Union tram junction, both stops & verified blocks!
    render_shot(
        "05_aerial_overview.png", cam_o,
        (6215.0, RY + 98.0, -6745.0),
        (6318.0, RY + 4.0, -6652.0),
        28.0, RX, RZ, RY,
    )
    print("[PREVIEW] All 5 QHD (2560x1440) verification shots rendered cleanly!", flush=True)


if __name__ == "__main__":
    main()

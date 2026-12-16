#!/usr/bin/env python3
"""
QHD (2560x1440) Blender Verification Renderer for TUEV Hessen Kassel Pruefstelle (DriveSim 3.0.0).
Loads our exported GLB at its EXACT DriveSim anchor coordinate + DGM1/FSB road/terrain backdrop
+ PREVIEW-ONLY context (DriveSim trees, neighbor building silhouettes, and parked driving-school
Golf 4 cars with roof FAHRSCHULE sign — NEVER baked into the landmark GLB!) and renders 3 QHD shots:
  1. 01_tuev_raiffeisenstr20_pruefhalle_hero.png
  2. 02_tuev_exam_departure_pov.png
  3. 03_tuev_knorrstr36_campus_wide.png
"""
import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_tuev_v300"
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import build_tuev_kassel as bt

ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
GLB_PATH = os.path.join(ASSETS_DIR, "landmarks", "kassel_tuev_hessen_pruefstelle.glb")
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/tuev_kassel_preview"
PH_KASSEL = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
os.makedirs(PREV_DIR, exist_ok=True)


def world_to_scene(wx: float, wz: float, wy: float, rx: float, rz: float, ry: float) -> Vector:
    return Vector((wx - rx, -(wz - rz), wy - ry))


def import_glb_at(path: str, wx: float, wz: float, wy: float, yaw_deg: float, scale: float,
                  rx: float, rz: float, ry: float, ground_bottom: bool = False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    loc = world_to_scene(wx, wz, wy, rx, rz, ry)
    for r in roots:
        r.rotation_mode = "XYZ"
        r.rotation_euler.z += math.radians(yaw_deg)
        r.scale *= scale
    bpy.context.view_layer.update()
    dz_fix = 0.0
    if ground_bottom:
        min_z = 1e9
        for o in added:
            if o.type == "MESH" and o.bound_box:
                for co in o.bound_box:
                    wz_v = (o.matrix_world @ Vector(co)).z
                    if wz_v < min_z:
                        min_z = wz_v
        if min_z < 1e8:
            dz_fix = -min_z
    for r in roots:
        r.location += loc + Vector((0.0, 0.0, dz_fix))
    return roots


def add_preview_terrain_and_roads(samp: bt.TerrainRoadSampler, rx: float, rz: float, ry: float):
    """Build continuous DGM1 terrain mesh colored cleanly into grass verge vs live FSB asphalt roads."""
    mb = bt.MeshBuilder()
    mat_grass = bt.make_pbr_mat(
        "Prev_Grass",
        os.path.join(PH_KASSEL, "park_grass_diff.jpg"),
        os.path.join(PH_KASSEL, "park_grass_nor.jpg"),
        normal_str=0.45, rough_val=0.90, spec=0.14,
    )
    mat_road = bt.make_pbr_mat(
        "Prev_RoadAsphalt",
        os.path.join(bt.TEX_DIR, "th_asphalt.jpg"),
        os.path.join(bt.TEX_DIR, "th_asphalt_nor.jpg"),
        normal_str=0.40, rough_val=0.84, spec=0.22,
    )
    x0, x1, z0, z1 = 5285.0, 5525.0, -4550.0, -4305.0
    step = 2.0
    nx = int((x1 - x0) / step)
    nz = int((z1 - z0) / step)
    grid = []
    is_r = []
    for iz in range(nz + 1):
        wz = z0 + iz * step
        row = []
        rrow = []
        for ix in range(nx + 1):
            wx = x0 + ix * step
            wy = samp.surface_at(wx, wz) - 0.02
            row.append(world_to_scene(wx, wz, wy, rx, rz, ry))
            ix_g = max(0, min(samp.nx - 1, int(round((wx - samp.x0) / samp.step))))
            iz_g = max(0, min(samp.nz - 1, int(round((wz - samp.z0) / samp.step))))
            rrow.append(bool(samp.has_road[iz_g][ix_g]))
        grid.append(row)
        is_r.append(rrow)

    for iz in range(nz):
        for ix in range(nx):
            rd = (is_r[iz][ix] or is_r[iz][ix + 1] or is_r[iz + 1][ix] or is_r[iz + 1][ix + 1])
            mid = 1 if rd else 0
            sc = 0.25 if rd else 0.16
            mb.add_quad(
                grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix],
                [(ix * sc, iz * sc), ((ix + 1) * sc, iz * sc), ((ix + 1) * sc, (iz + 1) * sc), (ix * sc, (iz + 1) * sc)],
                mid,
            )
    mesh = bpy.data.meshes.new("Prev_Terrain_Mesh")
    obj = bpy.data.objects.new("Prev_Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_grass)
    obj.data.materials.append(mat_road)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()


def add_preview_neighbors(data: dict, samp: bt.TerrainRoadSampler, rx: float, rz: float, ry: float):
    """Add muted neutral neighbor building silhouettes (PREVIEW-ONLY — never in landmark GLB!)."""
    mb = bt.MeshBuilder()
    mat_wall = bt.make_solid_mat("Prev_NeighWall", (0.48, 0.46, 0.43), roughness=0.84, spec=0.18)
    mat_roof = bt.make_solid_mat("Prev_NeighRoof", (0.20, 0.21, 0.22), roughness=0.88, spec=0.14)
    heights = {
        "timberjacks": 8.5,
        "juh_rettungswache": 6.8,
        "knorr38_apt": 9.2,
        "thw_kassel": 8.2,
        "hotel_parklon": 11.5,
        "hotel_annex_1": 6.5,
        "hotel_annex_2": 6.0,
        "hotel_annex_3": 7.5,
        "druckerei_jaeger": 8.8,
        "knorr34_office": 11.0,
        "ford_koenig": 7.5,
    }
    for k, b in data["neighbors"].items():
        pts = [world_to_scene(p[0], p[1], 0.0, rx, rz, ry) for p in b["pts"]]
        zg = b["h_min"] - ry - 1.0
        zt = b["h_max"] - ry + heights.get(k, 8.0)
        mb.add_extruded_poly(pts, zg, zt, 0, 1, uv_scale=4.0, cap_top=True)
    mesh = bpy.data.meshes.new("Prev_Neighbors_Mesh")
    obj = bpy.data.objects.new("Prev_Neighbors", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_wall)
    obj.data.materials.append(mat_roof)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()


def add_preview_fahrschule_sign(wx: float, wz: float, wy: float, yaw_deg: float, rx: float, rz: float, ry: float):
    """Add tiny preview-only roof FAHRSCHULE training car roof bar atop parked exam car!"""
    mb = bt.MeshBuilder()
    mat_w = bt.make_solid_mat("Prev_FSWhite", (0.94, 0.94, 0.94), roughness=0.25, spec=0.55)
    mat_r = bt.make_solid_mat("Prev_FSRed", (0.72, 0.04, 0.04), roughness=0.30, spec=0.45)
    c = world_to_scene(wx, wz, wy + 1.56, rx, rz, ry)
    rad = math.radians(yaw_deg)
    ex = Vector((math.cos(rad), math.sin(rad), 0.0))
    ey = Vector((-math.sin(rad), math.cos(rad), 0.0))
    mb.add_oriented_box(c, ex, ey, -0.34, 0.34, -0.07, 0.07, 0.0, 0.16, 0, 1.0)
    mb.add_oriented_box(c, ex, ey, -0.36, 0.36, -0.08, 0.08, 0.14, 0.19, 1, 1.0)
    mesh = bpy.data.meshes.new("Prev_FS_Mesh")
    obj = bpy.data.objects.new("Prev_FS_RoofSign", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_w)
    obj.data.materials.append(mat_r)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()


def add_preview_trees_and_cars(samp: bt.TerrainRoadSampler, rx: float, rz: float, ry: float):
    """Load preview-only DriveSim trees along street verges & parked driving-school cars!"""
    # Preview-only trees strictly outside our buildings & apron (matching real Kassel greenery!)
    tree_spots = [
        ("tree_broadleaf_lod1.glb", 5478.0, -4514.0, 1.15, 25),
        ("tree_linden_lod1.glb",    5486.0, -4492.0, 1.05, 80),
        ("tree_birch_lod1.glb",     5415.0, -4508.0, 1.05, 140),
        ("tree_broadleaf_lod1.glb", 5392.0, -4476.0, 1.10, 40),
        ("tree_linden_lod1.glb",    5356.0, -4422.0, 1.15, 110),
        ("tree_birch_lod1.glb",     5320.0, -4385.0, 1.00, 195),
        ("tree_broadleaf_lod1.glb", 5312.0, -4348.0, 1.10, 75),
        ("tree_broadleaf_lod1.glb", 5382.0, -4342.0, 1.15, 220),
        ("tree_linden_lod1.glb",    5468.0, -4534.0, 1.10, 15),
        ("tree_broadleaf_lod1.glb", 5498.0, -4482.0, 1.05, 65),
    ]
    for fn, tx, tz, sc, yw in tree_spots:
        tp = os.path.join(ASSETS_DIR, fn)
        if os.path.exists(tp):
            ty = samp.height_at(tx, tz) - 0.10
            import_glb_at(tp, tx, tz, ty, yw, sc, rx, rz, ry)

    # Preview-only parked driving-school cars in Exam Departure Bays + 1 customer car approaching Bay 1!
    # DriveSim car GLBs have length along Blender Y-axis -> yaw=-61deg aligns length ENE (+29deg), yaw=+29deg aligns perpendicular!
    cars = [
        ("golf4_lod1.glb",  5443.5, -4501.8,  -61.0, True),  # Driving-school Golf 4 parked in Exam Departure Bay facing NE exit!
        ("a3_lod1.glb",     5438.2, -4499.0,  -61.0, True),  # 2nd Driving-school car in Exam Bay behind it!
        ("bora_lod1.glb",   5457.8, -4491.0,  119.0, False), # Customer VW Bora pulling into Bay 1 for HU/AU!
        ("astrag_lod1.glb", 5422.5, -4482.5,  -61.0, False), # Customer Opel Astra parked in West lot!
    ]
    for fn, cx, cz, yw, is_fs in cars:
        cp = os.path.join(ASSETS_DIR, fn)
        if os.path.exists(cp):
            cy = samp.surface_at(cx, cz) + 0.03
            import_glb_at(cp, cx, cz, cy, yw, 1.0, rx, rz, ry, ground_bottom=True)
            if is_fs:
                add_preview_fahrschule_sign(cx, cz, cy, yw, rx, rz, ry)


def setup_render_and_lighting():
    scene = bpy.context.scene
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
            scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "128"
            except Exception:
                pass
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Crisp sunlit Kassel morning/late-morning daylight illuminating BOTH NE Pruefhalle bays AND WNW Knorrstr 36!
    world = bpy.data.worlds.new("KasselTuevSky")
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
        sky.sun_rotation = math.radians(-38.0)  # Crisp morning-east-northeast sunlight hitting bays & reception cleanly!
    bg.inputs["Strength"].default_value = 0.24
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    scene.view_settings.exposure = -0.35

    # Primary Sun lamp from ENE (matches exact real morning sun angle in official Raiffeisenstr 20 photo!)
    sun_d = bpy.data.lights.new("Sun_ENE", type="SUN")
    sun_d.energy = 2.6
    sun_d.color = (1.0, 0.96, 0.88)
    sun_o = bpy.data.objects.new("Sun_ENE", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), math.radians(-10.0), math.radians(55.0))

    # Cool blue sky fill light from WNW (ensures Knorrstr 36 facade & obsidian glass shimmer cleanly!)
    fill_d = bpy.data.lights.new("Fill_WNW", type="SUN")
    fill_d.energy = 0.65
    fill_d.color = (0.78, 0.88, 1.0)
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Fill_WNW", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(58.0), 0.0, math.radians(-125.0))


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
    print(f"[RENDER] {name:44s} -> {out_p} ({os.path.getsize(out_p)//1024} KB)", flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(os.path.join(BASE_DIR, "tuev_scene_data.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    samp = bt.TerrainRoadSampler(os.path.join(BASE_DIR, "grid_tuev_1m.json"))

    RX, RZ = data["anchor"]["x"], data["anchor"]["z"]
    RY = samp.height_at(RX, RZ)

    # 1. Load our exported TUEV Hessen Kassel GLB at EXACT anchor coordinate
    assert os.path.exists(GLB_PATH), f"Missing exported GLB: {GLB_PATH}"
    import_glb_at(GLB_PATH, RX, RZ, RY, 0.0, 1.0, RX, RZ, RY)
    print(f"[PREVIEW] Loaded {os.path.basename(GLB_PATH)} @ ({RX}, {RY:.2f}, {RZ})", flush=True)

    # 2. Add DGM1/FSB terrain + roads + preview-only context (neighbors, trees, driving-school cars)
    add_preview_terrain_and_roads(samp, RX, RZ, RY)
    add_preview_neighbors(data, samp, RX, RZ, RY)
    add_preview_trees_and_cars(samp, RX, RZ, RY)
    setup_render_and_lighting()

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_o = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpy.context.scene.camera = cam_o

    # Shot 1: Hero shot of Raiffeisenstrasse 20 Pruefhalle, blue fascia, 3 bay doors, curved Reception,
    #         Service-Center totem, tall street pylon & Fahrschul exam parking lot!
    y_eye1 = samp.surface_at(5477.0, -4503.0) + 3.0
    render_shot(
        "01_tuev_raiffeisenstr20_pruefhalle_hero.png",
        cam_o,
        (5477.0, y_eye1, -4503.0),
        (5446.5, 148.2, -4487.0),
        25.0, RX, RZ, RY,
    )

    # Shot 2: Cinematic film-ready driver/exam-car POV from the Exam Start Parking Bay (`Fahrschul-Parkplatz`)
    #         looking past the fellow driving-school Golf 4, Treffpunkt Praktische Pruefung sign, tall TUEV Pylon,
    #         Reception pavilion & Ausfahrt sign straight out toward Raiffeisenstrasse!
    y_eye2 = samp.surface_at(5434.2, -4496.5) + 1.55
    render_shot(
        "02_tuev_exam_departure_pov.png",
        cam_o,
        (5434.2, y_eye2, -4496.5),
        (5468.0, 146.6, -4509.0),
        26.0, RX, RZ, RY,
    )

    # Shot 3: Wide Campus Hero Shot from WNW across Knorrstrasse framing BOTH Knorrstrasse 36 8-storey office tower
    #         (obsidian glass gable, Alucobond ribbons, canopy, flagpoles, Niederlassung totem, Parkdeck)
    #         AND Raiffeisenstrasse 20 Pruefhalle + Service-Center + street pylon together!
    render_shot(
        "03_tuev_knorrstr36_campus_wide.png",
        cam_o,
        (5286.0, 177.5, -4448.0),
        (5396.0, 154.0, -4422.0),
        25.0, RX, RZ, RY,
    )

    # Shot 4: Unobstructed overhead spiral-descent view directly over the Exam Departure Parking Bay
    #         verifying clear sightlines above Fahrschul-Parkplatz, Reception, blue Pruefhalle fascia & street pylon!
    render_shot(
        "04_tuev_exam_bay_overhead_spiral.png",
        cam_o,
        (5456.0, 176.0, -4528.0),
        (5444.0, 146.5, -4497.0),
        28.0, RX, RZ, RY,
    )
    print("[PREVIEW] All 4 QHD (2560x1440) verification shots rendered cleanly!", flush=True)


if __name__ == "__main__":
    main()

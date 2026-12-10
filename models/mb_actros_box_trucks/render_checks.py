# SPDX-License-Identifier: AGPL-3.0-only
"""
Studio EEVEE 1280x720 check renderer for all 3 Mercedes-Benz Actros rigid box trucks:
  1. renders/01_box_truck_7t5_front34.png      - Hero front-left 3/4 view of 7.5 t C1 truck
  2. renders/02_box_truck_12t_rear_open.png    - Rear 3/4 view of 12 t CE truck with 266-deg open doors,
                                                 hollow wooden cargo deck, interior slats/kick-rails/skylight,
                                                 Rockinger jaw trailer coupling, air/electric sockets & rear lamps
  3. renders/03_box_truck_26t_front34.png      - Hero front-left 3/4 view of 26 t 6x2 3-axle rigid box truck
  4. renders/04_fleet_side_comparison.png      - All 3 trucks lined up cleanly (7.5 t -> 12 t -> 26 t)
                                                 showing exact proportional scaling, axle layouts & heights

IMPORTANT: Always run under `flock /tmp/blender_eevee.lock`:
  flock /tmp/blender_eevee.lock blender --background --python render_checks.py
"""

import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = os.path.join(BASE_DIR, "renders")


def _configure_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def _aim(cam, loc, tgt, lens=36.0, ortho_scale=None):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens


def _render_single_shot(blend_file, root_name, out_name, loc, tgt, lens, pose_dict, extra_lights=None):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, blend_file))
    scene = bpy.context.scene
    _configure_render(scene)

    root = bpy.data.objects[root_name]
    for k, v in pose_dict.items():
        if k in root:
            root[k] = float(v)
    root.update_tag()
    bpy.context.view_layer.update()

    if extra_lights:
        col_st = bpy.data.collections.get("00_Studio_Lighting_Cameras") or scene.collection
        for lname, lloc, ltgt, energy, sx, sy, col_rgb in extra_lights:
            ld = bpy.data.lights.new(lname, type="AREA")
            ld.energy = energy
            ld.shape = "RECTANGLE"
            ld.size = sx
            ld.size_y = sy
            ld.color = col_rgb
            lo = bpy.data.objects.new(lname, ld)
            lo.location = Vector(lloc)
            lo.rotation_euler = (Vector(ltgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
            col_st.objects.link(lo)

    cam = scene.camera
    _aim(cam, loc, tgt, lens=lens)
    out_path = os.path.join(RENDER_DIR, out_name)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Saved {out_path}")


def _render_fleet_comparison():
    """Append all 3 trucks into one clean studio scene for direct side-profile scale comparison."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _configure_render(scene)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.52

    world = bpy.data.worlds.new("FleetStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.16, 0.19, 0.23, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.50, 0.54, 0.60, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.78, 0.82, 0.88, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.92
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = bpy.data.collections.new("00_Fleet_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=180.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.36
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)

    for y_pos in (-9.2, 0.0, 9.2):
        add_area(f"Fleet_Overhead_{y_pos:+.0f}", (0.0, y_pos, 11.0), (0.0, y_pos, 1.8), 950, 7.5, 9.5, (0.98, 0.99, 1.0))
        add_area(f"Fleet_SideKey_{y_pos:+.0f}", (11.5, y_pos + 1.5, 4.8), (0.0, y_pos, 1.7), 1050, 7.5, 4.2, (1.0, 0.98, 0.96))
        add_area(f"Fleet_SideRim_{y_pos:+.0f}", (-10.0, y_pos - 1.0, 5.2), (0.0, y_pos, 1.8), 540, 7.0, 4.0, (0.92, 0.96, 1.0))

    # Append each truck's vehicle collections and position cleanly left-to-right (7.5t -> 12t -> 26t)
    # Viewing from +X toward -X: -Y is LEFT, +Y is RIGHT, and all 3 trucks face RIGHT (+Y)!
    lineup = [
        ("box_truck_7t5.blend", "BoxTruck_7t5_Root", -9.05),
        ("box_truck_12t.blend", "BoxTruck_12t_Root", -0.25),
        ("box_truck_26t.blend", "BoxTruck_26t_Root", +9.15),
    ]
    for blend_fn, root_name, y_offset in lineup:
        bpath = os.path.join(BASE_DIR, blend_fn)
        with bpy.data.libraries.load(bpath, link=False) as (data_from, data_to):
            data_to.collections = [c for c in data_from.collections if c != "00_Studio_Lighting_Cameras"]
        for c in data_to.collections:
            if c is not None:
                scene.collection.children.link(c)
        r_obj = bpy.data.objects.get(root_name)
        if r_obj is not None:
            for p in ("open_door_FL", "open_door_FR", "open_rear_doors", "steer_angle_deg", "wheel_spin_deg"):
                if p in r_obj:
                    r_obj[p] = 0.0
            r_obj.location = (0.0, y_offset, 0.0)
            r_obj.update_tag()
    bpy.context.view_layer.update()

    cd = bpy.data.cameras.new("Cam_Fleet_Side")
    cd.clip_start = 0.1
    cd.clip_end = 300.0
    cam = bpy.data.objects.new("Cam_Fleet_Side", cd)
    col_st.objects.link(cam)
    scene.camera = cam

    # Clean telephoto side elevation from +X showing all 3 full trucks with generous studio margin!
    # Lineup spans Y in [-13.10 .. +13.15] (26.25 m total) -> at X=38.5, lens=45 mm covers ~30.8 m width cleanly!
    _aim(cam, (38.5, 0.0, 2.55), (0.0, 0.0, 1.85), lens=45.0)
    out_path = os.path.join(RENDER_DIR, "04_fleet_side_comparison.png")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Saved {out_path}")


def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    only = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        if idx + 1 < len(sys.argv):
            only = set(sys.argv[idx + 1].split(","))

    if only is None or "01" in only:
        _render_single_shot(
            "box_truck_7t5.blend",
            "BoxTruck_7t5_Root",
            "01_box_truck_7t5_front34.png",
            loc=(-7.60, 7.15, 2.55),
            tgt=(0.0, -0.35, 1.58),
            lens=38.0,
            pose_dict={"steer_angle_deg": 14.0, "open_rear_doors": 0.0},
        )

    if only is None or "02" in only:
        # Rear 3/4 view with 266-deg open rear doors exposing wooden deck, slats, skylight, Rockinger hitch & lamps!
        _render_single_shot(
            "box_truck_12t.blend",
            "BoxTruck_12t_Root",
            "02_box_truck_12t_rear_open.png",
            loc=(4.95, -9.85, 2.15),
            tgt=(-0.08, -2.20, 1.68),
            lens=34.0,
            pose_dict={"open_rear_doors": 1.0, "steer_angle_deg": 0.0},
            extra_lights=[
                # Soft horizontal fill aimed straight into the open cargo bay (no floor hot-spot under bumper)
                ("RearBay_Fill", (1.6, -8.2, 2.35), (-0.2, -1.2, 2.25), 240, 2.2, 1.8, (1.0, 0.97, 0.92)),
            ],
        )

    if only is None or "03" in only:
        _render_single_shot(
            "box_truck_26t.blend",
            "BoxTruck_26t_Root",
            "03_box_truck_26t_front34.png",
            loc=(-8.60, 8.20, 2.75),
            tgt=(0.0, -0.45, 1.78),
            lens=38.0,
            pose_dict={"steer_angle_deg": 14.0, "open_rear_doors": 0.0},
        )

    if only is None or "04" in only:
        _render_fleet_comparison()

    print("[RENDER] All requested studio check PNGs complete!")


if __name__ == "__main__":
    main()

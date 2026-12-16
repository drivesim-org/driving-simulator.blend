#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
QHD (2560x1440) Blender EEVEE Visual QA Renderer for DriveSim 3.0.0 Vehicle Fleet Finisher:
  1. 01_logging_truck_hero_3q.png       (offroad_6x6 full-hero 3/4: cab, crane, stanchions & 14 timber logs)
  2. 02_logging_truck_logs_closeup.png  (offroad_6x6 macro: Poly Haven bark, 4-variant sawn endgrain, Spanngurte, chain & crane grapple)
  3. 03_passat_rear_bumper_badge_fix.png (passat3bg rear close-up: clean lower bumper corners, crisp chrome/navy VW badge & intact taillights)
  4. 04_kvg_tram_bellows_fix.png        (KVG tram NGT6C articulation bellows close-up: 100% solid opaque pleats, lower skirt & floor turntable)
"""

import math
import os
import sys

import bpy
from mathutils import Vector

REPO_DIR = "/home/user/Documents/driving-simulator.blend"
GAME_ASSETS_DIR = os.path.join(REPO_DIR, "docs", "game_assets")
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vehicle_fleet_v300_qa"
os.makedirs(OUT_DIR, exist_ok=True)


def setup_studio_scene(width=2560, height=1440, sky_strength=1.15, sun_energy=3.8, dusk_mode=False, use_cycles=False):
    scene = bpy.context.scene
    if use_cycles:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 20
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.03
        scene.cycles.max_bounces = 2
        scene.cycles.diffuse_bounces = 1
        scene.cycles.glossy_bounces = 1
        scene.cycles.transmission_bounces = 2
        scene.cycles.transparent_max_bounces = 4
        scene.cycles.volume_bounces = 0
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.sample_clamp_indirect = 4.0
        # NOTE: Disable OpenImageDenoise (OIDN deadlocks inside headless container on 2 threads!)
        scene.cycles.use_denoising = False
    else:
        engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 48
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # AgX / Filmic tone mapping for realistic dynamic range on chrome & bark
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.05 if not dusk_mode else 0.15

    # Natural outdoor gradient sky world for lifelike metallic chrome reflections
    world = bpy.data.worlds.new("QA_StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.19, 1.0) if not dusk_mode else (0.06, 0.07, 0.10, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.48, 0.62, 0.80, 1.0) if not dusk_mode else (0.18, 0.24, 0.38, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.10)
    e_mid.color = (0.68, 0.72, 0.76, 1.0) if not dusk_mode else (0.36, 0.30, 0.28, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky_strength
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    # Clean matte asphalt / studio ground disc so tires rest solidly with grounded contact shadows
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=24.0, depth=0.04, location=(0.0, 0.0, -0.02))
    gnd = bpy.context.active_object
    gnd.name = "QA_Ground"
    gmat = bpy.data.materials.new("QA_GroundMat")
    gmat.use_nodes = True
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    if gbsdf:
        gbsdf.inputs["Base Color"].default_value = (0.18, 0.19, 0.21, 1.0)
        gbsdf.inputs["Roughness"].default_value = 0.84
    gnd.data.materials.append(gmat)

    # 3-point outdoor daylight rig: crisp sun key + sky cool fill + warm rim accent
    sun_d = bpy.data.lights.new("KeySun", type="SUN")
    sun_d.energy = sun_energy
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("KeySun", sun_d)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-135))

    # Skip expensive extra Area lights in Cycles CPU mode (sky dome + crisp sun gives faster, cleaner outdoor lighting!)
    if not use_cycles:
        fill_d = bpy.data.lights.new("FillArea", type="AREA")
        fill_d.energy = 260.0
        fill_d.size = 6.0
        fill_d.color = (0.82, 0.90, 1.0)
        fill = bpy.data.objects.new("FillArea", fill_d)
        scene.collection.objects.link(fill)
        fill.location = Vector((-5.5, 4.5, 4.2))
        fill.rotation_euler = (Vector((0, 0, 1.2)) - fill.location).to_track_quat("-Z", "Y").to_euler()

        rim_d = bpy.data.lights.new("RimArea", type="AREA")
        rim_d.energy = 190.0
        rim_d.size = 4.5
        rim_d.color = (1.0, 0.94, 0.86)
        rim = bpy.data.objects.new("RimArea", rim_d)
        scene.collection.objects.link(rim)
        rim.location = Vector((5.5, -5.5, 3.8))
        rim.rotation_euler = (Vector((0, -1.0, 1.5)) - rim.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("QACam")
    cam = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam, cam_d, sun


def aim_camera(cam, cam_d, loc, target, lens=45.0):
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    cam_d.clip_start = 0.05
    cam_d.clip_end = 200.0


def render_logging_truck_shots():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    glb_p = os.path.join(GAME_ASSETS_DIR, "offroad_6x6_lod0.glb")
    bpy.ops.import_scene.gltf(filepath=glb_p)
    scene, cam, cam_d, sun = setup_studio_scene(2560, 1440, sky_strength=1.15, sun_energy=4.0)

    # Shot 1: Hero 3/4 Front-Right elevated view showing full 6x6 forestry truck: bullbar, sculpted cab,
    #         Forstbetrieb livery, beacons, full Palfinger Epsilon crane + high-seat, ExTe stanchions, straps, chain & 14 timber logs!
    sun.rotation_euler = (math.radians(48), math.radians(-16), math.radians(-128))
    aim_camera(cam, cam_d, loc=(7.85, 6.25, 3.35), target=(-0.10, -0.25, 1.65), lens=38.0)
    out1 = os.path.join(OUT_DIR, "01_logging_truck_hero_3q.png")
    scene.render.filepath = out1
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered {out1}")

    # Shot 2: Rear-Right Macro Close-Up of the 14 organic timber logs: Poly Haven pine & harvester-debarked
    #         spruce bark, 4-variant sawn growth-ring end caps (42, KS 17, B6, spray dot), dark bark collars,
    #         ExTe serrated stanchions, contoured hi-vis orange Spanngurte, 3D forged link chain & crane grapple!
    sun.rotation_euler = (math.radians(46), math.radians(18), math.radians(38))
    aim_camera(cam, cam_d, loc=(2.85, -5.25, 2.52), target=(-0.05, -2.05, 1.88), lens=48.0)
    out2 = os.path.join(OUT_DIR, "02_logging_truck_logs_closeup.png")
    scene.render.filepath = out2
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered {out2}")


def render_passat_rear_shot():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    glb_p = os.path.join(GAME_ASSETS_DIR, "passat3bg_lod0.glb")
    bpy.ops.import_scene.gltf(filepath=glb_p)
    # Use Cycles CPU with OIDN for 99-material Passat (zero EEVEE shader-compile stall + crisp physical chrome!)
    scene, cam, cam_d, sun = setup_studio_scene(2560, 1440, sky_strength=1.25, sun_energy=3.8, use_cycles=True)

    # Angle key sun cleanly onto the rear trunk lid & lower bumper corners so chrome VW emblem
    # sparkles crisply against deep navy enamel and lower bumper corners are brightly illuminated!
    sun.rotation_euler = (math.radians(58), math.radians(14), math.radians(22))
    # Rear 3/4-left slightly low close-up matching the dusk QA framing so both lower bumper corners,
    # crisp circular PDC sensors, DriveSim.org decal, WOB BG 301 plate, crisp VW trunk badge &
    # intact multi-chamber taillights are all unmistakably visible at 2560x1440!
    aim_camera(cam, cam_d, loc=(-0.62, -4.78, 0.80), target=(0.0, -2.25, 0.62), lens=44.0)
    out3 = os.path.join(OUT_DIR, "03_passat_rear_bumper_badge_fix.png")
    scene.render.filepath = out3
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered {out3}")


def render_kvg_tram_bellows_shot():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Render LOD1 (the exact LOD that previously had shredded comb teeth in shotA2!) AND LOD0 side-by-side?
    # Better: render the hero deployed tram_ngt6c_lod0.glb as the primary QHD deliverable 04_kvg_tram_bellows_fix.png,
    # and also render scratch verification shots of tram_ngt6c_lod1.glb & tram_n8c_lod0.glb & tram_n8c_lod1.glb!
    scratch_dir = "/home/user/.gemini/antigravity/brain/2e5bdddb-d6a4-48a1-8b89-357f98bc021b/scratch"
    os.makedirs(scratch_dir, exist_ok=True)

    # 1. Primary QHD (2560x1440) shot: KVG NGT6C LOD0 articulation bellows close-up from platform level (Cycles CPU!)
    glb_p = os.path.join(GAME_ASSETS_DIR, "tram_ngt6c_lod0.glb")
    bpy.ops.import_scene.gltf(filepath=glb_p)
    scene, cam, cam_d, sun = setup_studio_scene(2560, 1440, sky_strength=1.25, sun_energy=4.0, use_cycles=True)
    scene.cycles.samples = 16
    # Bright light-stone concrete platform slab right underneath & behind the tram so ANY gap would glare through!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.85, -0.02))
    plat = bpy.context.active_object
    plat.scale = (16.0, 30.0, 0.04)
    pmat = bpy.data.materials.new("QA_BrightPlatform")
    pmat.use_nodes = True
    pbsdf = pmat.node_tree.nodes.get("Principled BSDF")
    if pbsdf:
        pbsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.76, 1.0)
        pbsdf.inputs["Roughness"].default_value = 0.85
    plat.data.materials.append(pmat)

    sun.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-125))
    # Full-height 3/4 platform-level close-up aimed at Joint AB (Y=3.85) showing ground, lower skirt,
    # continuous 11-pleat corrugated dark-charcoal rubber bellows, solid interior turntable & roof shroud!
    aim_camera(cam, cam_d, loc=(6.55, 0.75, 1.52), target=(0.0, 3.85, 1.68), lens=35.0)
    out4 = os.path.join(OUT_DIR, "04_kvg_tram_bellows_fix.png")
    scene.render.filepath = out4
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered {out4}")

    # 2. Fast visual verification checks (960x540 @ 8spp) of NGT6C LOD1 and N8C LOD0 + LOD1
    checks = [
        ("tram_ngt6c_lod1.glb", (6.55, 0.75, 1.52), (0.0, 3.85, 1.68), "qa_verify_ngt6c_lod1_bellows.png"),
        ("tram_n8c_lod0.glb",   (6.55, 0.15, 1.58), (0.0, 3.20, 1.72), "qa_verify_n8c_lod0_bellows.png"),
        ("tram_n8c_lod1.glb",   (6.55, 0.15, 1.58), (0.0, 3.20, 1.72), "qa_verify_n8c_lod1_bellows.png"),
    ]
    for fname, cam_loc, cam_tgt, out_name in checks:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(GAME_ASSETS_DIR, fname))
        scene, cam, cam_d, sun = setup_studio_scene(960, 540, sky_strength=1.25, sun_energy=4.0, use_cycles=True)
        scene.cycles.samples = 8
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, cam_tgt[1], -0.02))
        pl = bpy.context.active_object
        pl.scale = (16.0, 30.0, 0.04)
        pm = bpy.data.materials.new("QA_BrightPlatform2")
        pm.use_nodes = True
        pb = pm.node_tree.nodes.get("Principled BSDF")
        if pb:
            pb.inputs["Base Color"].default_value = (0.72, 0.74, 0.76, 1.0)
            pb.inputs["Roughness"].default_value = 0.85
        pl.data.materials.append(pm)
        sun.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-125))
        aim_camera(cam, cam_d, loc=cam_loc, target=cam_tgt, lens=35.0)
        out_p = os.path.join(scratch_dir, out_name)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_p}")


def main():
    mode = sys.argv[-1] if len(sys.argv) > 1 and sys.argv[-1] in ("truck", "passat", "tram") else "all"
    if mode in ("all", "truck"):
        render_logging_truck_shots()
    if mode in ("all", "passat"):
        render_passat_rear_shot()
    if mode in ("all", "tram"):
        render_kvg_tram_bellows_shot()


if __name__ == "__main__":
    main()

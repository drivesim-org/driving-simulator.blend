#!/usr/bin/env python3
"""
Render 4 crisp 2560x1440 (QHD) verification collages for DriveSim 3.0.0
Big-4 German Hero Landmarks using Cycles CPU with denoising.
"""

import math
import os
import sys

sys.path.append("/home/user/.local/lib/python3.13/site-packages")

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

OUT_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/germany_hero_preview"
TMP_DIR = "/home/user/Documents/driving-simulator.blend/models/germany_hero_landmarks/out/_tmp_renders"
os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def setup_render_scene(glb_path: str, ground_size: float = 1600.0, ground_color=(0.30, 0.32, 0.30, 1.0),
                       add_river_x=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 16
        scene.cycles.use_denoising = True
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.45

    # Crisp daylight physical sky (Blender 5.3 MULTIPLE_SCATTERING / fallback NISHITA)
    world = bpy.data.worlds.new("HeroSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = st
            break
        except Exception:
            continue
    for attr, val in [
        ("sun_disc", True),
        ("sun_elevation", math.radians(34.0)),
        ("sun_rotation", math.radians(225.0)),
        ("air_density", 1.15),
        ("dust_density", 0.85),
    ]:
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp European key sun + cool blue sky fill
    sun_d = bpy.data.lights.new("HeroKeySun", type="SUN")
    sun_d.energy = 2.6
    sun_d.color = (1.0, 0.96, 0.89)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("HeroKeySun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(45.0))

    fill_d = bpy.data.lights.new("HeroSkyFill", type="SUN")
    fill_d.energy = 0.65
    fill_d.color = (0.76, 0.86, 1.0)
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("HeroSkyFill", fill_d)
    scene.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(60.0), math.radians(-15.0), math.radians(-135.0))

    # Ground plane at z = -0.02 m
    bpy.ops.mesh.primitive_plane_add(size=ground_size, location=(0.0, 0.0, -0.02))
    g_obj = bpy.context.active_object
    g_mat = bpy.data.materials.new("PreviewGround")
    g_mat.use_nodes = True
    bsdf = g_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = ground_color
    bsdf.inputs["Roughness"].default_value = 0.90
    g_obj.data.materials.append(g_mat)

    # Optional Rhine river water strip for Cologne Dom & Hohenzollernbruecke preview
    if add_river_x is not None:
        x0, x1 = add_river_x
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.5 * (x0 + x1), 0.0, -0.5))
        r_obj = bpy.context.active_object
        r_obj.scale = (x1 - x0, ground_size, 1.0)
        r_mat = bpy.data.materials.new("RhineWater")
        r_mat.use_nodes = True
        rb = r_mat.node_tree.nodes["Principled BSDF"]
        rb.inputs["Base Color"].default_value = (0.06, 0.14, 0.22, 1.0)
        rb.inputs["Roughness"].default_value = 0.12
        rb.inputs["Metallic"].default_value = 0.15
        r_obj.data.materials.append(r_mat)

    # Import GLB
    bpy.ops.import_scene.gltf(filepath=glb_path)

    # Create camera
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.clip_start = 0.5
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene, cam_obj


def render_view(scene, cam_obj, eye, target, lens: float, res_x: int, res_y: int, out_png: str):
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    return Image.open(out_png).convert("RGB")


def load_font(size: int):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_label_bar(draw, x0, y0, x1, text, font):
    draw.rectangle([x0, y0, x1, y0 + 52], fill=(16, 20, 28))
    draw.text((x0 + 20, y0 + 26), text, fill=(242, 245, 250), font=font, anchor="lm")


def compose_two_panel(left_img, right_img, title_l, title_r, out_path):
    canvas = Image.new("RGB", (2560, 1440), (14, 18, 24))
    canvas.paste(left_img.resize((1276, 1388), Image.LANCZOS), (0, 52))
    canvas.paste(right_img.resize((1276, 1388), Image.LANCZOS), (1284, 52))
    draw = ImageDraw.Draw(canvas)
    f = load_font(26)
    draw_label_bar(draw, 0, 0, 1276, title_l, f)
    draw_label_bar(draw, 1284, 0, 2560, title_r, f)
    canvas.save(out_path, format="PNG")
    print(f"Saved QHD collage: {out_path}")


def compose_hero_plus_two_details(left_img, rt_top, rt_bot, title_l, title_rt, title_rb, out_path):
    canvas = Image.new("RGB", (2560, 1440), (14, 18, 24))
    canvas.paste(left_img.resize((1276, 1388), Image.LANCZOS), (0, 52))
    canvas.paste(rt_top.resize((1276, 668), Image.LANCZOS), (1284, 52))
    canvas.paste(rt_bot.resize((1276, 668), Image.LANCZOS), (1284, 772))
    draw = ImageDraw.Draw(canvas)
    f = load_font(25)
    draw_label_bar(draw, 0, 0, 1276, title_l, f)
    draw_label_bar(draw, 1284, 0, 2560, title_rt, f)
    draw_label_bar(draw, 1284, 720, 2560, title_rb, f)
    canvas.save(out_path, format="PNG")
    print(f"Saved QHD collage: {out_path}")


def render_all(only_ids=None):
    want = set(only_ids) if only_ids else {"1", "2", "3", "4"}
    # 1. BRANDENBURGER TOR (rotated +15.15 deg CCW: local East = (0.965, 0.261))
    if "1" in want:
        sc, cam = setup_render_scene(os.path.join(OUT_GLB_DIR, "de_berlin_brandenburger_tor.glb"),
                                     ground_size=600.0, ground_color=(0.34, 0.34, 0.33, 1.0))
        rad = math.radians(15.15)
        ca, sa = math.cos(rad), math.sin(rad)

        def bt_p(lx, ly, lz):
            return (lx * ca - ly * sa, lx * sa + ly * ca, lz)

        im1_l = render_view(sc, cam, bt_p(52.0, -34.0, 14.0), bt_p(0.0, 0.0, 11.5), 34.0, 1276, 1388,
                            os.path.join(TMP_DIR, "bt_l.png"))
        im1_r = render_view(sc, cam, bt_p(21.0, -14.0, 26.0), bt_p(0.0, 0.0, 21.8), 48.0, 1276, 1388,
                            os.path.join(TMP_DIR, "bt_r.png"))
        compose_two_panel(
            im1_l, im1_r,
            "1/4 BRANDENBURGER TOR (BERLIN) — Pariser Platz East Hero (65.5 m, 12 Doric Columns + Wachhaeuser)",
            "DETAIL — Sculpted Verdigris-Bronze Quadriga, Winged Victoria & Classical Attic Relief",
            os.path.join(PREVIEW_DIR, "01_de_berlin_brandenburger_tor.png"),
        )

    # 2. BERLINER FERNSEHTURM & URANIA-WELTZEITUHR
    if "2" in want:
        sc, cam = setup_render_scene(os.path.join(OUT_GLB_DIR, "de_berlin_fernsehturm.glb"),
                                     ground_size=1800.0, ground_color=(0.32, 0.33, 0.32, 1.0))
        im2_l = render_view(sc, cam, (215.0, -250.0, 32.0), (0.0, 0.0, 178.0), 28.0, 1276, 1388,
                            os.path.join(TMP_DIR, "ft_l.png"))
        im2_rt = render_view(sc, cam, (62.0, -56.0, 216.0), (0.0, 0.0, 216.0), 42.0, 1276, 668,
                             os.path.join(TMP_DIR, "ft_rt.png"))
        im2_rb = render_view(sc, cam, (260.46 + 11.5, 53.69 - 10.5, 5.2), (260.46, 53.69, 5.4), 38.0, 1276, 668,
                             os.path.join(TMP_DIR, "ft_rb.png"))
        compose_hero_plus_two_details(
            im2_l, im2_rt, im2_rb,
            "2/4 BERLINER FERNSEHTURM (368 m) — Starburst Pavilion, Fluted Shaft & Striped Mast",
            "DETAIL — 32 m Faceted Steel Sphere, Sloped Windows & Tele-Cafe",
            "DETAIL — Urania-Weltzeituhr (Alexanderplatz, 24-City Drum & Orrery)",
            os.path.join(PREVIEW_DIR, "02_de_berlin_fernsehturm.png"),
        )

    # 3. FRANKFURT AM MAIN BANKING SKYLINE TRIO + EURO-SKULPTUR
    if "3" in want:
        sc, cam = setup_render_scene(os.path.join(OUT_GLB_DIR, "de_frankfurt_skyline_main.glb"),
                                     ground_size=2200.0, ground_color=(0.30, 0.31, 0.33, 1.0))
        # SW-to-NE wide angle framing Eurotower, Commerzbank Tower & Main Tower cleanly together!
        im3_l = render_view(sc, cam, (235.0, -345.0, 72.0), (-36.0, 18.0, 122.0), 30.0, 1276, 1388,
                            os.path.join(TMP_DIR, "ffm_l.png"))
        im3_rt = render_view(sc, cam, (118.0, -92.0, 172.0), (10.15, 17.61, 168.0), 32.0, 1276, 668,
                             os.path.join(TMP_DIR, "ffm_rt.png"))
        # Euro-Skulptur closeup at Willy-Brandt-Platz with Eurotower soaring behind!
        im3_rb = render_view(sc, cam, (38.33 + 14.0, -152.09 - 22.0, 6.2), (38.33, -152.09, 7.6), 34.0, 1276, 668,
                             os.path.join(TMP_DIR, "ffm_rb.png"))
        compose_hero_plus_two_details(
            im3_l, im3_rt, im3_rb,
            "3/4 FRANKFURT SKYLINE TRIO — Commerzbank (259 m), Main Tower (200 m), Eurotower (148 m)",
            "DETAIL — Commerzbank Triangular Skygardens, Yellow Crown & 300 m Spire",
            "DETAIL — 14 m Illuminated Euro-Skulptur & 12 EU Stars (Willy-Brandt-Platz)",
            os.path.join(PREVIEW_DIR, "03_de_frankfurt_skyline_main.png"),
        )

    # 4. KOELNER DOM & HOHENZOLLERNBRUECKE WEST PORTAL
    if "4" in want:
        sc, cam = setup_render_scene(os.path.join(OUT_GLB_DIR, "de_koeln_dom_hohenzollern.glb"),
                                     ground_size=2200.0, ground_color=(0.31, 0.32, 0.31, 1.0),
                                     add_river_x=(242.0, 480.0))
        # Left Panel: Classic Domplatte SW 3/4 Hero of 157.4 m Twin Spires & Triple West Portal
        im4_l = render_view(sc, cam, (-192.0, -135.0, 32.0), (-26.0, 0.0, 74.0), 30.0, 1276, 1388,
                            os.path.join(TMP_DIR, "kd_l.png"))
        # Right Panel: Iconic Cologne Postcard East View from Rhine showing Hohenzollernbruecke Arches framing Koelner Dom!
        im4_r = render_view(sc, cam, (445.0, -152.0, 48.0), (95.0, -4.0, 56.0), 28.0, 1276, 1388,
                            os.path.join(TMP_DIR, "kd_r.png"))
        compose_two_panel(
            im4_l, im4_r,
            "4/4 KOELNER DOM (157.4 m) — Triple West Portal, Tracery Window & Twin Openwork Spires",
            "RHINE POSTCARD VIEW — Hohenzollernbruecke Steel Arches, East Choir & 109 m Crossing Fleche",
            os.path.join(PREVIEW_DIR, "04_de_koeln_dom_hohenzollern.png"),
        )


if __name__ == "__main__":
    only = None
    if "--" in sys.argv:
        for a in sys.argv[sys.argv.index("--") + 1:]:
            if a.startswith("--only="):
                only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    render_all(only)
    print("=== QHD GERMANY HERO VERIFICATION RENDERS COMPLETE ===")

#!/usr/bin/env python3
"""
Binary GLB auditor + close-up QHD QA verification montage renderer for all 24 upgraded KVG/NVV DFI hubs.
Usage:
  Audit only (pure Python): python3 audit_and_render_dfis.py --audit-only
  Render 6-hub close-up QA montage inside Blender:
    blender --background -t 2 --python-exit-code 1 --python audit_and_render_dfis.py
"""
import os
import sys
import re
import json
import math
import struct

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_dfi_audit_preview"

ALL_24_GLBS = [
    # Priority 1 (12 GLBs)
    "kassel_bettenhausen_leipziger_tram4",
    "kaufungen_niederkaufungen_tram4",
    "kassel_mattenberg_tram3",
    "kassel_philippinenhof_jungfernkopf",
    "kassel_philippinenhof_warteberg",
    "helsa_lossetal_tram4",
    "kassel_wesertor_hafen",
    "kassel_wolfsanger_fulda",
    "kassel_brasselsberg_druseltal",
    "kassel_brasselsberg_emmauskirche",
    "kassel_friedrichsplatz_fridericianum",
    "kassel_koenigsplatz_hub",
    # Priority 2 (12 GLBs)
    "kassel_auestadion_tram_hub",
    "kassel_orangerie_karlsaue",
    "kassel_niederzwehren_center",
    "kassel_bahnhof_wilhelmshoehe",
    "kassel_wilhelmshoeher_allee_west",
    "kassel_kongress_palais_wehlheiden",
    "kassel_waldau_historic_village",
    "lohfelden_town_center",
    "kassel_harleshausen_erloeserkirche",
    "vellmar_rathausplatz_ahnepark",
    "kaufungen_stiftskirche_oberkaufungen",
    "kassel_fasanenhof_ihringshausen",
]

MODIFIED_SCRIPTS = [
    "/home/user/Documents/driving-simulator.blend/models/kvg_dfi_helper.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave40_v300/build_kassel_wave40.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300/build_kassel_wave22.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300/build_kassel_wave15.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300/build_kassel_city_center.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300/build_kassel_auestadion_karlsaue.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300/build_kassel_niederzwehren.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wilhelmshoehe_v300/wilhelmshoehe_common.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wilhelmshoehe_v300/build_kassel_wilhelmshoehe.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_vorderer_westen_v300/build_kassel_vorderer_westen.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave14_v300/wave14_common.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave17_v300/wave17_common.py",
    "/home/user/Documents/driving-simulator.blend/models/kassel_wave21_v300/wave21_common.py",
]


def audit_glb(path):
    data = open(path, "rb").read()
    mb = len(data) / (1024.0 * 1024.0)
    magic, ver, _ = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2
    jlen, _ = struct.unpack_from("<II", data, 12)
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    bin_off = 28 + jlen
    exts = set(j.get("extensionsUsed", []) + j.get("extensionsRequired", []))
    draco = 1 if any("draco" in e.lower() for e in exts) else 0
    webp = 1 if any("webp" in e.lower() for e in exts) else 0
    sof2, bad_mime = 0, 0
    for im in j.get("images", []):
        mt = im.get("mimeType", "")
        if mt not in ("image/jpeg", "image/png"):
            bad_mime += 1
        if "webp" in mt.lower():
            webp += 1
        bv = j["bufferViews"][im["bufferView"]]
        off = bin_off + bv.get("byteOffset", 0)
        blob = data[off:off + bv["byteLength"]]
        if blob[:2] == b"\xff\xd8":
            i = 2
            while i + 3 < len(blob):
                if blob[i] != 0xFF:
                    break
                m = blob[i + 1]
                if m == 0xC2:
                    sof2 += 1
                    break
                if m in (0xD8, 0xD9, 0x01) or (0xD0 <= m <= 0xD7):
                    i += 2
                else:
                    i += 2 + struct.unpack_from(">H", blob, i + 2)[0]
    return mb, len(j.get("images", [])), draco, webp, sof2, bad_mime


def run_audit(stems=None):
    stems = stems or ALL_24_GLBS
    print("\n[DFI AUDIT: 0-CYRILLIC CHECK]")
    for sp in MODIFIED_SCRIPTS:
        hits = len(re.findall(r"[\u0400-\u04FF]", open(sp, encoding="utf-8").read()))
        assert hits == 0, f"Cyrillic found in {sp}"
    print(f"  All {len(MODIFIED_SCRIPTS)} scripts: cyrillic=0 PASS")

    print(f"\n[DFI AUDIT: {len(stems)} GLBs BINARY CHECK]")
    for stem in stems:
        p = os.path.join(GLB_DIR, f"{stem}.glb")
        mb, nimg, draco, webp, sof2, bad_mime = audit_glb(p)
        print(f"  {stem:40s}: {mb:4.2f} MB | imgs={nimg:2d} | draco={draco} | webp={webp} | sof2={sof2} | bad_mime={bad_mime}")
        assert mb <= 3.45 and draco == 0 and webp == 0 and sof2 == 0 and bad_mime == 0, f"Audit failed on {stem}"
    print("[DFI AUDIT] 100% PASS!\n")


def render_qa_frames():
    import bpy
    from mathutils import Vector

    os.makedirs(OUT_DIR, exist_ok=True)

    shots = [
        ("kaufungen_niederkaufungen_tram4",
         "1. Niederkaufungen Bf (Wave 40): 1x 1.08x0.88m silver-post DFI along platform",
         (-19.9, +2.3), (-11.0, -5.5, 2.5), 2.8),
        ("kassel_mattenberg_tram3",
         "2. Mattenberg Tram 3 (Wave 22): 1x silver-post DFI along tracks (0 duplicate!)",
         (+128.3, +150.5), (-9.5, -9.5, 2.6), 2.8),
        ("kassel_koenigsplatz_hub",
         "3. Koenigsplatz Hub (Wave 5): 1.15x0.92m DFI + royal-blue HH Monolith",
         (+9.5, +18.5), (-14.0, -14.0, 2.8), 2.8),
        ("kassel_bahnhof_wilhelmshoehe",
         "4. Bf Wilhelmshoehe: High hanging DFI under Kasseler Dach + F/E column signs",
         (+26.0, +16.0), (-19.0, -4.5, 3.2), 3.6),
        ("kassel_auestadion_tram_hub",
         "5. Auestadion Tram Hub (Wave 4): Rotated HH Monolith + 1.10x0.90m DFI",
         (-182.0, +40.0), (+5.5, -15.5, 2.6), 2.8),
        ("vellmar_rathausplatz_ahnepark",
         "6. Vellmar Stadtmitte (Wave 17): 1.08x0.88m flag-mounted KVG DFI",
         (+81.5, -60.0), (-2.0, -11.5, 2.5), 2.6),
    ]

    for stem, label, (tx, ty), (dx, dy, eh), th in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 16
        scene.eevee.shadow_pool_size = "1024"
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
        scene.view_settings.exposure = 0.0

        world = bpy.data.worlds.new("DFIWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs[0].default_value = (0.48, 0.66, 0.88, 1.0)
        bg.inputs[1].default_value = 1.0

        sun_d = bpy.data.lights.new("Sun", type="SUN")
        sun_d.energy = 3.5
        sun_o = bpy.data.objects.new("Sun", sun_d)
        scene.collection.objects.link(sun_o)
        sun_o.rotation_euler = (math.radians(48), math.radians(14), math.radians(-38))

        glb_p = os.path.join(GLB_DIR, f"{stem}.glb")
        bpy.ops.import_scene.gltf(filepath=glb_p)

        zs = []
        for obj in scene.objects:
            if obj.type != "MESH":
                continue
            mw = obj.matrix_world
            for v in obj.data.vertices:
                p = mw @ v.co
                if abs(p.x - tx) < 12.0 and abs(p.y - ty) < 12.0:
                    zs.append(p.z)
        z0 = sorted(zs)[int(len(zs) * 0.25)] if zs else 0.0

        cam_d = bpy.data.cameras.new("Cam")
        cam_o = bpy.data.objects.new("Cam", cam_d)
        scene.collection.objects.link(cam_o)
        scene.camera = cam_o
        p_tgt = Vector((tx, ty, z0 + th))
        p_eye = Vector((tx + dx, ty + dy, z0 + eh))
        cam_o.location = p_eye
        cam_o.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = 28.0
        cam_d.clip_end = 2500.0

        out_p = os.path.join(OUT_DIR, f"qa_{stem}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[DFI-QA] Rendered {out_p}", flush=True)


def stitch_qa_sheet():
    from PIL import Image, ImageDraw, ImageFont

    items = [
        ("kaufungen_niederkaufungen_tram4", "1. Niederkaufungen Bf (Wave 40): 1x 1.08x0.88m silver-post DFI along platform"),
        ("kassel_mattenberg_tram3",         "2. Mattenberg Tram 3 (Wave 22): 1x silver-post DFI along tracks (0 duplicate!)"),
        ("kassel_koenigsplatz_hub",         "3. Koenigsplatz Hub (Wave 5): 1.15x0.92m DFI + royal-blue HH Monolith"),
        ("kassel_bahnhof_wilhelmshoehe",    "4. Bf Wilhelmshoehe: High hanging DFI under Kasseler Dach + F/E column signs"),
        ("kassel_auestadion_tram_hub",      "5. Auestadion Tram Hub (Wave 4): Rotated HH Monolith + 1.10x0.90m DFI"),
        ("vellmar_rathausplatz_ahnepark",   "6. Vellmar Stadtmitte (Wave 17): 1.08x0.88m flag-mounted KVG DFI"),
    ]
    PW, PH, GAP, HDR = 1240, 700, 16, 62
    W = PW * 2 + GAP * 3
    H = HDR + PH * 3 + GAP * 4
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    try:
        f_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        f_tag = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        f_hdr = f_tag = ImageFont.load_default()
    draw.rectangle((0, 0, W, HDR), fill=(24, 34, 52))
    draw.text((22, 16), "KASSEL / KAUFUNGEN / VELLMAR -- PHOTO-VERIFIED KVG/NVV DFI UPGRADE QA (6 HUBS)", fill=(246, 248, 252), font=f_hdr)
    for idx, (stem, label) in enumerate(items):
        gx = GAP + (idx % 2) * (PW + GAP)
        gy = HDR + GAP + (idx // 2) * (PH + GAP)
        fp = os.path.join(OUT_DIR, f"qa_{stem}.png")
        im = Image.open(fp).convert("RGB").resize((PW, PH), Image.LANCZOS)
        canvas.paste(im, (gx, gy))
        draw.rectangle((gx, gy, gx + PW, gy + 42), fill=(18, 28, 46))
        draw.text((gx + 14, gy + 10), label, fill=(255, 232, 138), font=f_tag)
    sheet_p = os.path.join(OUT_DIR, "kvg_dfi_upgrade_qa_sheet.png")
    canvas.save(sheet_p, "PNG", optimize=True)
    print(f"[DFI-QA] Saved {sheet_p} ({os.path.getsize(sheet_p)/1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    if "--audit-only" in sys.argv:
        run_audit()
    elif "--render-only" in sys.argv:
        render_qa_frames()
    elif "--sheet-only" in sys.argv:
        stitch_qa_sheet()
        run_audit()
    else:
        render_qa_frames()
        stitch_qa_sheet()
        run_audit()

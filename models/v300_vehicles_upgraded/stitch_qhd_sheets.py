#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Stitches the rendered EEVEE_NEXT studio panels into two crisp 2560x1440 QHD sheets:
  1) 01_kastenwagen_offroad_before_after.png
  2) 02_kastenwagen_offroad_details.png
Also verifies pivot preservation & triangle/texture stats directly from the exported GLBs.
"""

import json
import os
import struct
from PIL import Image, ImageDraw, ImageFont

UPGRADED_DIR = os.path.dirname(os.path.abspath(__file__))
OLD_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TMP_DIR = os.path.join(UPGRADED_DIR, "renders_tmp")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vehicles_v300_upgrade_preview"

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(sz, bold=True):
    p = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()


def glb_stats(path):
    with open(path, "rb") as f:
        f.read(12)
        clen, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(clen).decode("utf-8"))
    acc = g.get("accessors", [])
    tris = 0
    for m in g.get("meshes", []):
        for p in m.get("primitives", []):
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            else:
                tris += acc[p["attributes"]["POSITION"]]["count"] // 3
    imgs = len(g.get("images", []))
    nodes = [n.get("name", "") for n in g.get("nodes", [])]
    return {
        "tris": tris,
        "imgs": imgs,
        "kb": os.path.getsize(path) // 1024,
        "nodes": set(nodes),
    }


def draw_badge(dr, xy, text, bg_rgba, fg_rgb=(255, 255, 255), font=None):
    x, y = xy
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 12, 6
    dr.rounded_rectangle([x, y, x + tw + 2 * px, y + th + 2 * py], radius=6, fill=bg_rgba)
    dr.text((x + px, y + py - 2), text, fill=fg_rgb, font=font)


def stitch_before_after():
    W, H = 2560, 1440
    HEAD_H = 60
    ROW_H = 345  # 60 + 4 * 345 = 1440 exact!

    rows = [
        ("kastenwagen", "1. Kastenwagen 3.5t (Mercedes-Benz Sprinter 901 High-Roof Cargo Van)"),
        ("offroad_4x4", "2. Offroad 4x4 Expedition (G-Class W463 / Defender Style)"),
        ("offroad_6x6", "3. Offroad 6x6 Forestry Logging Truck (MAN KAT1 / Ural 6x6 Style)"),
        ("offroad_8x8", "4. Offroad 8x8 Tactical Arctic Recovery Truck (MAN HX / Tatra 8x8 Style)"),
    ]

    canvas = Image.new("RGBA", (W, H), (14, 17, 22, 255))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)

    f_hdr = _font(26, bold=True)
    f_sub = _font(18, bold=True)
    f_row = _font(17, bold=True)
    f_tag = _font(15, bold=True)

    # Top header banner
    dr.rectangle([0, 0, W, HEAD_H], fill=(12, 15, 20, 255))
    dr.text((24, 15), "DriveSim v3.0.0 Vehicle PBR Upgrade — BEFORE (Current) vs AFTER (High-Detail PBR LOD0)", fill=(242, 246, 252, 255), font=f_hdr)
    draw_badge(dr, (1860, 14), "LEFT: BEFORE (docs/game_assets)", (168, 34, 34, 230), font=f_sub)
    draw_badge(dr, (2230, 14), "RIGHT: AFTER v3.0.0 PBR", (22, 136, 58, 235), font=f_sub)
    dr.line([(0, HEAD_H - 1), (W, HEAD_H - 1)], fill=(70, 82, 98, 255), width=2)

    for idx, (vid, label) in enumerate(rows):
        y0 = HEAD_H + idx * ROW_H
        st_old = glb_stats(os.path.join(OLD_DIR, f"{vid}_lod0.glb"))
        st_new = glb_stats(os.path.join(UPGRADED_DIR, f"{vid}_lod0.glb"))

        panels = [
            (0,    820, os.path.join(TMP_DIR, f"before_{vid}_hero.png")),
            (820,  460, os.path.join(TMP_DIR, f"before_{vid}_rear.png")),
            (1280, 820, os.path.join(TMP_DIR, f"after_{vid}_hero.png")),
            (2100, 460, os.path.join(TMP_DIR, f"after_{vid}_rear.png")),
        ]
        for x0, pw, ppath in panels:
            im = Image.open(ppath).convert("RGBA")
            if im.size != (pw, ROW_H):
                im = im.resize((pw, ROW_H), Image.LANCZOS)
            canvas.paste(im, (x0, y0))

        # Crisp dividers between Hero / Rear inset and Before / After center split
        dr.line([(820, y0), (820, y0 + ROW_H)], fill=(200, 210, 224, 160), width=2)
        dr.line([(2100, y0), (2100, y0 + ROW_H)], fill=(200, 210, 224, 160), width=2)
        dr.rectangle([1277, y0, 1283, y0 + ROW_H], fill=(12, 15, 20, 255))
        dr.line([(1280, y0), (1280, y0 + ROW_H)], fill=(240, 245, 252, 235), width=2)
        if idx > 0:
            dr.rectangle([0, y0 - 2, W, y0 + 2], fill=(14, 17, 22, 255))
            dr.line([(0, y0), (W, y0)], fill=(96, 108, 124, 210), width=1)

        # Badges with exact stats
        draw_badge(dr, (14, y0 + 10), f"BEFORE | {st_old['tris']:,} tris | {st_old['imgs']} tex", (162, 32, 32, 218), font=f_tag)
        draw_badge(dr, (834, y0 + 10), "BEFORE — Rear/Cargo", (120, 28, 28, 200), font=f_tag)
        draw_badge(dr, (1296, y0 + 10), f"AFTER v3.0.0 | {st_new['tris']:,} tris | {st_new['imgs']} PBR tex", (20, 128, 54, 225), font=f_tag)
        draw_badge(dr, (2114, y0 + 10), "AFTER — Rear/Cargo", (18, 102, 46, 210), font=f_tag)

        # Row title pill centered at bottom of row
        bb = dr.textbbox((0, 0), label, font=f_row)
        tw = bb[2] - bb[0]
        dr.rounded_rectangle([(W - tw) // 2 - 18, y0 + ROW_H - 36, (W + tw) // 2 + 18, y0 + ROW_H - 8], radius=6, fill=(10, 13, 18, 215))
        dr.text(((W - tw) // 2, y0 + ROW_H - 32), label, fill=(244, 247, 252, 255), font=f_row)

    out_p = os.path.join(PREVIEW_DIR, "01_kastenwagen_offroad_before_after.png")
    Image.alpha_composite(canvas, overlay).convert("RGB").save(out_p, "PNG", optimize=True)
    print(f"[STITCH] Saved {out_p} ({W}x{H})")


def stitch_details():
    W, H = 2560, 1440
    HEAD_H = 60
    CELL_W, CELL_H = 1280, 690  # 60 + 2 * 690 = 1440 exact!

    cells = [
        (0,    HEAD_H,          "detail_kastenwagen.png",
         "A. Kastenwagen (Sprinter 901) — Open Sliding Door (Door_RR_Pivot), Ribbed Cargo Bay, Birch Lining & CDI Cockpit"),
        (1280, HEAD_H,          "detail_offroad_4x4.png",
         "B. Offroad 4x4 Expedition — Crystal Lamps + Stone Guards, Spooled Winch, Safari Snorkel, Coils & Roof Gear"),
        (0,    HEAD_H + CELL_H, "detail_offroad_6x6.png",
         "C. Offroad 6x6 Logging Truck — Fissured Spruce Bark Logs (Tree-Ring Ends), Grapple Crane, Portal Axles & 10-Lug Tires"),
        (1280, HEAD_H + CELL_H, "detail_offroad_8x8.png",
         "D. Offroad 8x8 Tactical Recovery — Armored Crew Cab, Twin Beacons, Spare Davit Crane, Lockers, Tarped Cargo & Wrecker Boom"),
    ]

    canvas = Image.new("RGBA", (W, H), (14, 17, 22, 255))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)

    f_hdr = _font(26, bold=True)
    f_cap = _font(17, bold=True)

    dr.rectangle([0, 0, W, HEAD_H], fill=(12, 15, 20, 255))
    dr.text((24, 15), "DriveSim v3.0.0 — High-Detail PBR Craftsmanship Close-Up Audit (2560x1440 QHD)", fill=(242, 246, 252, 255), font=f_hdr)
    dr.line([(0, HEAD_H - 1), (W, HEAD_H - 1)], fill=(70, 82, 98, 255), width=2)

    for x0, y0, fname, caption in cells:
        im = Image.open(os.path.join(TMP_DIR, fname)).convert("RGBA")
        if im.size != (CELL_W, CELL_H):
            im = im.resize((CELL_W, CELL_H), Image.LANCZOS)
        canvas.paste(im, (x0, y0))
        draw_badge(dr, (x0 + 16, y0 + 14), caption, (12, 16, 24, 218), fg_rgb=(244, 248, 252), font=f_cap)

    dr.rectangle([1278, HEAD_H, 1282, H], fill=(12, 15, 20, 255))
    dr.line([(1280, HEAD_H), (1280, H)], fill=(210, 220, 232, 220), width=2)
    dr.rectangle([0, HEAD_H + CELL_H - 2, W, HEAD_H + CELL_H + 2], fill=(12, 15, 20, 255))
    dr.line([(0, HEAD_H + CELL_H), (W, HEAD_H + CELL_H)], fill=(210, 220, 232, 220), width=2)

    out_p = os.path.join(PREVIEW_DIR, "02_kastenwagen_offroad_details.png")
    Image.alpha_composite(canvas, overlay).convert("RGB").save(out_p, "PNG", optimize=True)
    print(f"[STITCH] Saved {out_p} ({W}x{H})")


def verify_pivots_and_table():
    print("\n=== STRICT PIVOT & LOD AUDIT ===")
    for vid in ("kastenwagen", "offroad_4x4", "offroad_6x6", "offroad_8x8"):
        old_s = glb_stats(os.path.join(OLD_DIR, f"{vid}_lod0.glb"))
        l0 = glb_stats(os.path.join(UPGRADED_DIR, f"{vid}_lod0.glb"))
        l1 = glb_stats(os.path.join(UPGRADED_DIR, f"{vid}_lod1.glb"))
        l2 = glb_stats(os.path.join(UPGRADED_DIR, f"{vid}_lod2.glb"))
        req_pivots = sorted(n for n in old_s["nodes"] if any(k in n for k in ("Pivot", "Headlight_L", "Headlight_R", "NavScreen", "SteeringColumn_Root")))
        missing = [p for p in req_pivots if p not in l0["nodes"]]
        extra_pivots = sorted(n for n in l0["nodes"] if "RearDoor_" in n and "Pivot" in n)
        print(f"  {vid:12s} | LOD0={l0['tris']:5d} ({l0['kb']:4d}KB, {l0['imgs']:2d} tex) | LOD1={l1['tris']:5d} ({l1['kb']:4d}KB) | LOD2={l2['tris']:4d} ({l2['kb']:3d}KB) | missing_pivots={missing} | added={extra_pivots}")


def main():
    stitch_before_after()
    stitch_details()
    verify_pivots_and_table()


if __name__ == "__main__":
    main()

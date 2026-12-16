# -*- coding: utf-8 -*-
"""Сшивает 6 пар BEFORE | AFTER (960x540 + 960x540 -> 1920x540) с чистыми подписями."""
import os
from PIL import Image, ImageDraw, ImageFont

CMP_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/passat_interior_compare"

VIEWS = [
    ("01_driver_pov",           "01 — Driver Eye POV (Dash, Cluster, Visors, A-Pillar, Mirror, MFD)"),
    ("02_center_console",       "02 — Center Stack & Console (Vents, Switches, MFD, Climatronic, Shifter, Cupholders)"),
    ("03_door_card_fl",         "03 — Front-Left Driver Door Card (Switches, Chrome Handle, Speaker, Map Pocket)"),
    ("04_headliner_vis_mirror", "04 — Headliner, Tucked Visors, W8 Dome Light, Sunroof & Separate Mirror"),
    ("05_seats_rear_cabin",     "05 — Highline Sonnenbeige Seats, Headrests, Seatbelts & Rear Parcel Shelf / 3rd Brake"),
    ("06_footwell_pedals",      "06 — Driver Footwell (Ribbed Pedals, Alu Dead-Pedal, Mats, Firewall & OBD)"),
]


def _font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_badge(dr, xy, text, bg_rgba, fg_rgb=(255, 255, 255), font=None):
    x, y = xy
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 12, 6
    dr.rounded_rectangle([x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y], radius=6, fill=bg_rgba)
    dr.text((x + pad_x, y + pad_y - 2), text, fill=fg_rgb, font=font)


def main():
    f_badge = _font(20)
    f_title = _font(17)
    for vid, title in VIEWS:
        pb = os.path.join(CMP_DIR, f"before_{vid}.png")
        pa = os.path.join(CMP_DIR, f"after_{vid}.png")
        if not (os.path.exists(pb) and os.path.exists(pa)):
            print(f"SKIP {vid}: missing before or after")
            continue
        ib = Image.open(pb).convert("RGBA")
        ia = Image.open(pa).convert("RGBA")
        canvas = Image.new("RGBA", (1920, 540), (15, 16, 18, 255))
        canvas.paste(ib, (0, 0))
        canvas.paste(ia, (960, 0))

        overlay = Image.new("RGBA", (1920, 540), (0, 0, 0, 0))
        dr = ImageDraw.Draw(overlay)
        # Разделительная вертикальная линия
        dr.rectangle([958, 0, 962, 540], fill=(240, 240, 240, 220))
        # Плашки BEFORE и AFTER
        draw_badge(dr, (16, 14), "BEFORE  (passat3bg_lod0.glb)", (165, 32, 32, 215), font=f_badge)
        draw_badge(dr, (976, 14), "AFTER  (Interior v3.0.0 Upgrade)", (24, 130, 56, 220), font=f_badge)
        # Нижняя подпись ракурса
        bb = dr.textbbox((0, 0), title, font=f_title)
        tw = bb[2] - bb[0]
        dr.rounded_rectangle([(1920 - tw) // 2 - 16, 502, (1920 + tw) // 2 + 16, 532], radius=6, fill=(14, 16, 20, 195))
        dr.text(((1920 - tw) // 2, 507), title, fill=(238, 240, 245, 255), font=f_title)

        out_img = Image.alpha_composite(canvas, overlay).convert("RGB")
        out_path = os.path.join(CMP_DIR, f"compare_{vid}.png")
        out_img.save(out_path)
        print(f"Saved {out_path}")


if __name__ == "__main__":
    main()

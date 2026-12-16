# -*- coding: utf-8 -*-
"""
Сшивает 6 финальных сравнений BEFORE | AFTER (1920x540 каждое) для линейки VW v3.0.0:
  - compare_golf4v_interior.png (Driver POV + Center Console)
  - compare_golf4v_exterior.png (Front-3/4 + Rear-3/4)
  - compare_bora_interior.png
  - compare_bora_exterior.png
  - compare_polo3_interior.png
  - compare_polo3_exterior.png
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

UPGRADE_DIR = os.path.dirname(os.path.abspath(__file__))
CMP_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vw_fleet_compare"

SHEETS = [
    ("golf4v", "interior", "VW Golf IV Variant (1J5, 1999) — Interior",
     ("int_driver", "Driver POV"), ("int_console", "Center Console & Seats")),
    ("golf4v", "exterior", "VW Golf IV Variant (1J5, 1999) — Exterior",
     ("ext_front34", "Front 3/4"), ("ext_rear34", "Rear 3/4")),
    ("bora", "interior", "VW Bora (1J2, 2000) — Interior",
     ("int_driver", "Driver POV"), ("int_console", "Center Console & Seats")),
    ("bora", "exterior", "VW Bora (1J2, 2000) — Exterior",
     ("ext_front34", "Front 3/4"), ("ext_rear34", "Rear 3/4")),
    ("polo3", "interior", "VW Polo III Facelift (6N2, 2000) — Interior",
     ("int_driver", "Driver POV"), ("int_console", "Center Console & Seats")),
    ("polo3", "exterior", "VW Polo III Facelift (6N2, 2000) — Exterior",
     ("ext_front34", "Front 3/4"), ("ext_rear34", "Rear 3/4")),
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
    px, py = 10, 5
    dr.rounded_rectangle([x, y, x + tw + 2 * px, y + th + 2 * py], radius=5, fill=bg_rgba)
    dr.text((x + px, y + py - 2), text, fill=fg_rgb, font=font)


def main():
    f_badge = _font(15)
    f_sub = _font(15)
    f_title = _font(16)

    for car, kind, title, (v1, l1), (v2, l2) in SHEETS:
        paths = [
            os.path.join(CMP_DIR, f"before_{car}_{v1}.png"),
            os.path.join(CMP_DIR, f"after_{car}_{v1}.png"),
            os.path.join(CMP_DIR, f"before_{car}_{v2}.png"),
            os.path.join(CMP_DIR, f"after_{car}_{v2}.png"),
        ]
        if not all(os.path.exists(p) for p in paths):
            print(f"SKIP {car}_{kind}: missing panels")
            continue

        # Читаем статистику полигонов для точной подписи
        tri_info = ""
        st_path = os.path.join(UPGRADE_DIR, f"stats_{car}.json")
        if os.path.exists(st_path):
            st = json.load(open(st_path, encoding="utf-8"))
            tri_info = f"   |   {st['before_tris']:,} -> {st['after_tris']:,} tris LOD0"

        canvas = Image.new("RGBA", (1920, 540), (14, 16, 20, 255))
        for idx, p in enumerate(paths):
            im = Image.open(p).convert("RGBA")
            if im.size != (480, 540):
                im = im.resize((480, 540), Image.LANCZOS)
            canvas.paste(im, (idx * 480, 0))

        overlay = Image.new("RGBA", (1920, 540), (0, 0, 0, 0))
        dr = ImageDraw.Draw(overlay)

        # Разделители между BEFORE/AFTER внутри пар (2px) и между двумя ракурсами (6px)
        dr.rectangle([479, 0, 481, 540], fill=(240, 244, 250, 220))
        dr.rectangle([1439, 0, 1441, 540], fill=(240, 244, 250, 220))
        dr.rectangle([957, 0, 963, 540], fill=(16, 18, 22, 255))
        dr.rectangle([959, 0, 961, 540], fill=(220, 226, 236, 235))

        # Плашки BEFORE (красный) / AFTER v3.0.0 (зелёный) на каждом из 4 кадров
        draw_badge(dr, (12, 12), f"BEFORE — {l1}", (168, 30, 30, 218), font=f_badge)
        draw_badge(dr, (492, 12), f"AFTER v3.0.0 — {l1}", (22, 134, 56, 222), font=f_badge)
        draw_badge(dr, (972, 12), f"BEFORE — {l2}", (168, 30, 30, 218), font=f_badge)
        draw_badge(dr, (1452, 12), f"AFTER v3.0.0 — {l2}", (22, 134, 56, 222), font=f_badge)

        # Общая нижняя плашка с названием авто и точным бюджетом треугольников
        full_title = f"{title}{tri_info}"
        bb = dr.textbbox((0, 0), full_title, font=f_title)
        tw = bb[2] - bb[0]
        dr.rounded_rectangle([(1920 - tw) // 2 - 18, 504, (1920 + tw) // 2 + 18, 533],
                             radius=6, fill=(12, 14, 18, 208))
        dr.text(((1920 - tw) // 2, 509), full_title, fill=(242, 245, 250, 255), font=f_title)

        out_path = os.path.join(CMP_DIR, f"compare_{car}_{kind}.png")
        Image.alpha_composite(canvas, overlay).convert("RGB").save(out_path)
        print(f"Saved {out_path} (1920x540)")


if __name__ == "__main__":
    main()

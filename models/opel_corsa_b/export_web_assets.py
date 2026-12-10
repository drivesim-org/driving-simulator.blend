# -*- coding: utf-8 -*-
"""
Конвертер 17 веб-рендеров Opel Corsa B (1997 Facelift) · 1.5 TD
в JPEG (max width 1440, quality 88) в docs/assets/opel_corsa_b/.
Запускается системным python3 с установленным Pillow.
"""

import os
from PIL import Image
import specs as S


def export_17_web_jpegs():
    os.makedirs(S.WEB_ASSETS_DIR, exist_ok=True)
    mapping = [
        ("01_front34.jpg",         os.path.join(S.RENDER_DIR, "01_hero_front34.png")),
        ("02_rear34.jpg",          os.path.join(S.RENDER_DIR, "02_rear34.png")),
        ("03_side_ortho.jpg",      os.path.join(S.RENDER_DIR, "03_side_profile.png")),
        ("04_all_6_open.jpg",      os.path.join(S.RENDER_DIR, "05_all6_open.png")),
        ("05_front_ortho.jpg",     os.path.join(S.AUDIT_DIR,  "audit_01_front_ortho.png")),
        ("06_rear_ortho.jpg",      os.path.join(S.AUDIT_DIR,  "audit_02_rear_ortho.png")),
        ("07_headlight.jpg",       os.path.join(S.AUDIT_DIR,  "audit_03_headlight_grille.png")),
        ("08_taillight.jpg",       os.path.join(S.AUDIT_DIR,  "audit_04_taillight_badge_plate.png")),
        ("09_wheel_brake.jpg",     os.path.join(S.AUDIT_DIR,  "audit_05_wheel_corsa_brake.png")),
        ("10_cockpit.jpg",         os.path.join(S.RENDER_DIR, "06_cockpit_corsa.png")),
        ("11_door_card.jpg",       os.path.join(S.AUDIT_DIR,  "audit_08_door_jamb_card_fl.png")),
        ("12_seats_salon.jpg",     os.path.join(S.AUDIT_DIR,  "audit_09_seats_headrests.png")),
        ("13_trunk_open.jpg",      os.path.join(S.AUDIT_DIR,  "audit_10_hatch_trunk_open.png")),
        ("14_engine_bay.jpg",      os.path.join(S.RENDER_DIR, "08_engine_bay_15td.png")),
        ("15_engine_cutaway.jpg",  os.path.join(S.RENDER_DIR, "09_engine_15td_cutaway.png")),
        ("16_gearbox_cutaway.jpg", os.path.join(S.RENDER_DIR, "10_clutch_f15_cutaway.png")),
        ("17_underbody.jpg",       os.path.join(S.RENDER_DIR, "11_underbody_full_gm4200.png")),
    ]
    for dst_name, src_path in mapping:
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Missing source render: {src_path}")
        im = Image.open(src_path).convert("RGB")
        if im.width > 1440:
            nh = int(round(im.height * 1440 / im.width))
            im = im.resize((1440, nh), Image.Resampling.LANCZOS)
        dst_path = os.path.join(S.WEB_ASSETS_DIR, dst_name)
        im.save(dst_path, "JPEG", quality=88, optimize=True)
        print(f"  {dst_name:24s} {im.size[0]}x{im.size[1]}  ({os.path.getsize(dst_path)/1024:.1f} KB)")
    print(f"[WEB ASSETS] Successfully exported 17 JPEGs to {S.WEB_ASSETS_DIR}")


if __name__ == "__main__":
    export_17_web_jpegs()

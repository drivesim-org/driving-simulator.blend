#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stitches 5 Side-by-Side Real-Photo vs ZOB v11 ULTRA Comparison Sheets in system Python (PIL)."""

import os
import sys
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRATCH_RENDERS = os.path.join(BASE_DIR, "qa_tmp")
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_zob_v12"
os.makedirs(QA_DIR, exist_ok=True)
REFS_7CDC = "/home/user/baunatal_sv_refs/05_theodor_heuss_allee_and_zob"
REFS_FORENSIC = "/home/user/baunatal_sv_refs/07_curated_baunatal_refs/zob_forensic_2026"


def make_side_by_side(real_path, render_path, out_path, left_label, right_label, real_crop=None):
    W, H = 1120, 780
    im_r = Image.open(real_path).convert("RGB")
    if real_crop is not None:
        rw, rh = im_r.size
        im_r = im_r.crop((int(rw * real_crop[0]), int(rh * real_crop[1]), int(rw * real_crop[2]), int(rh * real_crop[3])))
    im_g = Image.open(render_path).convert("RGB")

    def fit_panel(im):
        sw, sh = im.size
        scale = max(W / sw, H / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        im2 = im.resize((nw, nh), Image.LANCZOS)
        x0, y0 = (nw - W) // 2, (nh - H) // 2
        return im2.crop((x0, y0, x0 + W, y0 + H))

    p_left = fit_panel(im_r)
    p_right = fit_panel(im_g)
    sheet = Image.new("RGB", (W * 2 + 8, H + 48), (18, 20, 24))
    sheet.paste(p_left, (0, 48))
    sheet.paste(p_right, (W + 8, 48))

    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
    except Exception:
        font = ImageFont.load_default()
    draw.rectangle((0, 0, W, 44), fill=(28, 34, 42))
    draw.rectangle((W + 8, 0, W * 2 + 8, 44), fill=(22, 46, 36))
    draw.text((16, 10), f"REAL Street View / Sat: {left_label}", fill=(255, 242, 210), font=font)
    draw.text((W + 24, 10), f"DriveSim 3.0.0 1:1: {right_label}", fill=(210, 255, 224), font=font)
    sheet.save(out_path, format="JPEG", quality=88, progressive=False)
    print(f"[SIDE-BY-SIDE] {os.path.basename(out_path):46s} ({os.path.getsize(out_path)//1024:4d} KB)")


def main():
    jobs = [
        (
            os.path.join(REFS_7CDC, "step_632_shot_1_parkhaus_foto1.png"),
            os.path.join(SCRATCH_RENDERS, "c1_parkhaus_sw.png"),
            os.path.join(QA_DIR, "compare_01_parkhaus_sw_ramp.jpg"),
            "City-Parkhaus SW Wall, Spiral Stair, UFO & Ramp",
            "Parkhaus White Wall, UFO Mast, Galv Trellis & Ramp",
            (0.28, 0.04, 0.98, 0.96),
        ),
        (
            os.path.join(REFS_7CDC, "step_338_shot_1_sat_zob_parkhaus_95m.png"),
            os.path.join(SCRATCH_RENDERS, "c2_parkhaus_sat.png"),
            os.path.join(QA_DIR, "compare_02_parkhaus_aerial_sat.jpg"),
            "95m Satellite: Parkhaus Roof & West Bus Loop",
            "Split-Level Open Roof, Herringbone Loop & 0 West Sidewalk",
            (0.14, 0.08, 0.84, 0.88),
        ),
        (
            os.path.join(REFS_7CDC, "step_530_shot_1_sv_kundenzentrum_foto1.png"),
            os.path.join(SCRATCH_RENDERS, "c3_kundenzentrum.png"),
            os.path.join(QA_DIR, "compare_03_kundenzentrum_corner.jpg"),
            "Kundenzentrum HLB, Galv Canopy & Herringbone Curb",
            "Kundenzentrum HLB, Clerestory, Galv Canopy & Drain",
            (0.32, 0.06, 0.98, 0.96),
        ),
        (
            os.path.join(REFS_FORENSIC, "09_south_platform_wikimedia_fullres.png"),
            os.path.join(SCRATCH_RENDERS, "c4_wikimedia.png"),
            os.path.join(QA_DIR, "compare_04_wheelset_wikimedia.jpg"),
            "Wikimedia South Platform Canopy & NF Brick Wall",
            "Anthracite Canopy, Fine Trapezblech, Upright Trees & Brick",
            None,
        ),
        (
            os.path.join(REFS_FORENSIC, "10_tram_crossing_feb2022.png"),
            os.path.join(SCRATCH_RENDERS, "c5_carl_bantzer.png"),
            os.path.join(QA_DIR, "compare_05_carl_bantzer_south.jpg"),
            "Bue 16/17 Signal, Yellow 4F & NF Red-Brick Houses",
            "3D Bue 16/17 Signal, Yellow 4F & 24cm NF Brick House",
            None,
        ),
    ]
    raw_cams = os.environ.get("Z5_ONLY_CAMS", "").strip()
    for a in sys.argv[1:]:
        if a.startswith("--cams=") or a.startswith("Z5_ONLY_CAMS="):
            raw_cams = a.split("=", 1)[1].strip()
    only_cams = {t.strip().lower() for t in raw_cams.split(",") if t.strip()} if raw_cams else None

    cam_tags = [
        {"c1", "compare_01"},
        {"c2", "compare_02"},
        {"c3", "compare_03"},
        {"c4", "compare_04"},
        {"c5", "compare_05"},
    ]
    for tags, (rp, gp, op, ll, rl, cr) in zip(cam_tags, jobs):
        if only_cams is not None and not (only_cams & tags):
            continue
        if not os.path.isfile(gp):
            print(f"[SIDE-BY-SIDE SKIP] Missing render {gp}")
            continue
        make_side_by_side(rp, gp, op, ll, rl, cr)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz11_12_15_qa.py -- Full-world EGL 1:1 Real-SV vs Live-Engine QA renderer
for MZ-11, MZ-12 & MZ-15 (Friedrich-Ebert-Allee West, Gutenberg mid-west, FEA East),
using exact SV coordinates, eye height 2.4 m, compass heading, and 90-deg vertical FOV
(lens=11.25 on 1280x800 full-frame 36mm sensor) from sv_camera_truth.json.

Outputs in qa_r2/:
  - qa_mz11_fea_west_h90.jpg  (1280x800)  + sbs_mz11.jpg  (SV left vs Engine right)
  - qa_mz12_gutenberg_h270.jpg (1280x800) + sbs_mz12.jpg  (SV left vs Engine right)
  - qa_mz15_fea_east_h90.jpg  (1280x800)  + sbs_mz15.jpg  (SV left vs Engine right)
  - closeup_mz11_wshed.jpg / closeup_mz12_c.jpg / closeup_mz12_s2.jpg
  - 2.5x close-up crops of the fixed MZ-11 & MZ-12 facades
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

QA_DIR = Path(__file__).resolve().parent / "qa_r2"
QA_DIR.mkdir(parents=True, exist_ok=True)

RENDER_QA = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/_handoff_v300/tools/render_engine_qa.py"
SV_ROOT = Path("/home/user/baunatal_sv_refs")

# Exact 90-deg vertical FOV lens on 1280x800 full-frame 36mm sensor:
# fovDeg = 2 * atan((18 / lens) / aspect) => lens = 18 / 1.6 = 11.25
W, H = 1280, 800
LENS_90V = 18.0 / (W / float(H))  # 11.25
EYE_H = 2.4

# 3 primary 1:1 SV-aligned shots (from sv_camera_truth.json)
MAIN_SHOTS = [
    {
        "slug": "mz11",
        "out": str(QA_DIR / "qa_mz11_fea_west_h90.jpg"),
        "pos": [230.87, 0.0, -316.62],
        "target": [275.87, 0.0, -316.62],
        "heading_deg": 90.0,
        "sv_ref": str(SV_ROOT / "11_full_redzone_sweep/wave4_final8_gaps/step_28_shot_1_mz11_feaw_90.png"),
        "title_sv": "REAL STREET VIEW: MZ-11 15 Friedrich-Ebert-Allee h090 | step_28_shot_1_mz11_feaw_90",
        "title_eng": "DRIVESIM 3.0.0 ENGINE: MZ-11 (230.87,-316.62) H=2.4m h090 FOV=90 (lens 11.25) r=1800",
    },
    {
        "slug": "mz12",
        "out": str(QA_DIR / "qa_mz12_gutenberg_h270.jpg"),
        "pos": [391.93, 0.0, -299.44],
        "target": [346.93, 0.0, -299.44],
        "heading_deg": 270.0,
        "sv_ref": str(SV_ROOT / "10_redzone_gap_captures/step_173_shot_2_15_gutenberg_fea_mid_h270.png"),
        "title_sv": "REAL STREET VIEW: MZ-12 FEA mid-west h270 | step_173_shot_2_15_gutenberg_fea_mid_h270",
        "title_eng": "DRIVESIM 3.0.0 ENGINE: MZ-12 (391.93,-299.44) H=2.4m h270 FOV=90 (lens 11.25) r=1800",
    },
    {
        "slug": "mz15",
        "out": str(QA_DIR / "qa_mz15_fea_east_h90.jpg"),
        "pos": [729.70, 0.0, -338.69],
        "target": [774.70, 0.0, -338.69],
        "heading_deg": 90.0,
        "sv_ref": str(SV_ROOT / "11_full_redzone_sweep/central_mz11_23/step_44_shot_1_mz15_fea_east_h90.png"),
        "title_sv": "REAL STREET VIEW: MZ-15 Friedrich-Ebert-Allee East h090 | step_44_shot_1_mz15_fea_east_h90",
        "title_eng": "DRIVESIM 3.0.0 ENGINE: MZ-15 (729.70,-338.69) H=2.4m h090 FOV=90 (lens 11.25) r=1800",
    },
]

# Dedicated facade close-up shots for 2.5x inspection crops of fixed MZ-11 & MZ-12 buildings
CLOSEUP_SHOTS = [
    {
        "slug": "closeup_mz11_wshed",
        "out": str(QA_DIR / "closeup_mz11_wshed.jpg"),
        "pos": [155.5, 0.0, -296.2],
        "target": [147.8, 0.0, -296.2],
        "crop_box": [140, 120, 1180, 780],
    },
    {
        "slug": "closeup_mz12_c",
        "out": str(QA_DIR / "closeup_mz12_c.jpg"),
        "pos": [309.5, 0.0, -233.5],
        "target": [322.0, 0.0, -237.0],
        "crop_box": [220, 40, 1100, 760],
    },
    {
        "slug": "closeup_mz12_s2",
        "out": str(QA_DIR / "closeup_mz12_s2.jpg"),
        "pos": [271.5, 0.0, -313.0],
        "target": [254.0, 0.0, -305.6],
        "crop_box": [180, 60, 1100, 760],
    },
]


def make_shot_dict(s):
    return {
        "out": s["out"],
        "pos": s["pos"],
        "eye_above_ground": EYE_H,
        "target": s["target"],
        "target_above_ground": EYE_H,
        "fov": 90.0,
        "lens": LENS_90V,
        "w": W,
        "h": H,
        "hour": 14.5,
    }


def load_font(size):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_sbs(sv_path, eng_path, out_path, title_sv, title_eng):
    sv = Image.open(sv_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    eng = Image.open(eng_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    header_h = 44
    gap = 8
    sheet = Image.new("RGB", (W * 2 + gap, H + header_h), (14, 16, 20))
    sheet.paste(sv, (0, header_h))
    sheet.paste(eng, (W + gap, header_h))
    dr = ImageDraw.Draw(sheet)
    font = load_font(19)
    dr.rectangle([(0, 0), (W, header_h)], fill=(24, 34, 46))
    dr.rectangle([(W + gap, 0), (W * 2 + gap, header_h)], fill=(28, 44, 34))
    dr.text((14, 11), title_sv, fill=(242, 238, 210), font=font)
    dr.text((W + gap + 14, 11), title_eng, fill=(214, 244, 224), font=font)
    sheet.save(out_path, "JPEG", quality=92, subsampling=0)
    print(f"[qa-mz11-12-15] sbs -> {out_path} ({sheet.size})")


def make_zoom_crop(src_path, box, out_path, zoom=2.5):
    im = Image.open(src_path).convert("RGB")
    x0, y0, x1, y1 = box
    cr = im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
    zw = max(1, int(round(cr.width * zoom)))
    zh = max(1, int(round(cr.height * zoom)))
    zc = cr.resize((zw, zh), Image.Resampling.LANCZOS)
    zc.save(out_path, "JPEG", quality=92, subsampling=0)
    print(f"[qa-mz11-12-15] crop -> {out_path} ({zc.size})")


def main():
    all_shots = MAIN_SHOTS + CLOSEUP_SHOTS
    payload = {"shots": [make_shot_dict(s) for s in all_shots]}
    shots_json = QA_DIR / "shots_qa_r2.json"
    summary_json = QA_DIR / "summary_qa_r2.json"
    shots_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    cmd = [
        "flock", "/tmp/drivesim_engine_qa.lock",
        "python3", RENDER_QA,
        "--shots", str(shots_json),
        "--summary", str(summary_json),
        "--view-radius", "1800",
    ]
    print("[qa-mz11-12-15] exec:", " ".join(cmd), flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(res.returncode)

    # Assemble 3 clean 1:1 Real SV (left) vs Engine (right) SBS sheets
    for s in MAIN_SHOTS:
        sbs_path = QA_DIR / f"sbs_{s['slug']}.jpg"
        build_sbs(s["sv_ref"], s["out"], str(sbs_path), s["title_sv"], s["title_eng"])

    # 2.5x close-up crops of fixed MZ-11 & MZ-12 facades + main-frame building crops
    for s in CLOSEUP_SHOTS:
        crop_out = QA_DIR / f"{s['slug']}_zoom2.5x.jpg"
        make_zoom_crop(s["out"], s["crop_box"], str(crop_out), zoom=2.5)

    # Also 2.5x crops of the visible MZ-11/MZ-12 roadside facades in their main SV-aligned frames
    make_zoom_crop(str(QA_DIR / "qa_mz11_fea_west_h90.jpg"), (620, 220, 1280, 740),
                   str(QA_DIR / "qa_mz11_fea_west_h90_mz12s2_zoom2.5x.jpg"), zoom=2.5)
    make_zoom_crop(str(QA_DIR / "qa_mz12_gutenberg_h270.jpg"), (120, 180, 980, 700),
                   str(QA_DIR / "qa_mz12_gutenberg_h270_facades_zoom2.5x.jpg"), zoom=2.5)


if __name__ == "__main__":
    main()

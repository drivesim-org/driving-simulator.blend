#!/usr/bin/env python3
"""
Builds 3 crisp high-resolution side-by-side verification comparison sheets (Real Google Street View
LEFT vs Our 3D QHD Render RIGHT) for EVERY Street View angle around Messe Kassel (51.2886773, 9.4935776),
plus a 2x2 showcase of the 4 intermediate 360-degree diagonal views (NE, SE, SW, NW), and runs a
binary GLB audit on all 8 Messe Kassel GLBs (<= 3.45 MB, 0 Draco, 0 WebP, 0 SOF2, 0 bad MIME).
"""
import os
import json
import struct
from PIL import Image, ImageDraw, ImageFont

REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_messe_refs"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_messe_360_audit"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


def get_font(sz, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def fit_crop(im, tw, th):
    iw, ih = im.size
    src_ar = iw / float(ih)
    dst_ar = tw / float(th)
    if src_ar > dst_ar:
        nw = int(ih * dst_ar)
        x0 = (iw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, ih))
    else:
        nh = int(iw / dst_ar)
        y0 = (ih - nh) // 2
        im = im.crop((0, y0, iw, y0 + nh))
    return im.resize((tw, th), Image.LANCZOS)


def make_compare_sheet(out_name, banner_title, pairs):
    PW, PH = 1240, 700
    GAP = 16
    HDR = 62
    ROW_HDR = 38
    W = PW * 2 + GAP * 3
    H = HDR + len(pairs) * (ROW_HDR + PH + GAP) + GAP
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle((0, 0, W, HDR), fill=(24, 34, 52))
    draw.text((24, 15), banner_title, fill=(246, 248, 252), font=get_font(28, True))

    f_row = get_font(22, True)
    f_tag = get_font(20, True)

    for idx, (sv_fn, ren_fn, label) in enumerate(pairs):
        y_top = HDR + GAP + idx * (ROW_HDR + PH + GAP)
        draw.rectangle((GAP, y_top, W - GAP, y_top + ROW_HDR - 4), fill=(34, 42, 56))
        draw.text((GAP + 14, y_top + 6), label, fill=(255, 224, 118), font=f_row)

        y_img = y_top + ROW_HDR
        im_sv = fit_crop(Image.open(os.path.join(REF_DIR, sv_fn)).convert("RGB"), PW, PH)
        im_rn = fit_crop(Image.open(os.path.join(OUT_DIR, ren_fn)).convert("RGB"), PW, PH)
        canvas.paste(im_sv, (GAP, y_img))
        canvas.paste(im_rn, (GAP * 2 + PW, y_img))

        # Corner badges
        draw.rectangle((GAP + 10, y_img + 10, GAP + 310, y_img + 44), fill=(18, 18, 20))
        draw.text((GAP + 20, y_img + 16), "REAL GOOGLE STREET VIEW", fill=(240, 244, 248), font=f_tag)
        draw.rectangle((GAP * 2 + PW + 10, y_img + 10, GAP * 2 + PW + 310, y_img + 44), fill=(18, 48, 92))
        draw.text((GAP * 2 + PW + 20, y_img + 16), "OUR 3D QHD RENDER (1:1)", fill=(246, 250, 255), font=f_tag)

    out_p = os.path.join(OUT_DIR, out_name)
    canvas.save(out_p, "PNG", optimize=True)
    print(f"[SHEET] Saved {out_p} ({os.path.getsize(out_p)/1024:.0f} KB)")


def make_diagonals_sheet(out_name, items):
    PW, PH = 1240, 698
    GAP = 16
    HDR = 62
    W = PW * 2 + GAP * 3
    H = HDR + PH * 2 + GAP * 3
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, W, HDR), fill=(24, 34, 52))
    draw.text((24, 15), "MESSE KASSEL (51.2886773, 9.4935776) -- 360-DEGREE INTERMEDIATE DIAGONAL VIEWS (NE / SE / SW / NW)", fill=(246, 248, 252), font=get_font(26, True))
    f_tag = get_font(21, True)
    for idx, (ren_fn, label) in enumerate(items):
        gx = GAP + (idx % 2) * (PW + GAP)
        gy = HDR + GAP + (idx // 2) * (PH + GAP)
        im = fit_crop(Image.open(os.path.join(OUT_DIR, ren_fn)).convert("RGB"), PW, PH)
        canvas.paste(im, (gx, gy))
        draw.rectangle((gx, gy, gx + PW, gy + 44), fill=(18, 28, 46))
        draw.text((gx + 16, gy + 11), label, fill=(255, 232, 138), font=f_tag)
    out_p = os.path.join(OUT_DIR, out_name)
    canvas.save(out_p, "PNG", optimize=True)
    print(f"[SHEET] Saved {out_p} ({os.path.getsize(out_p)/1024:.0f} KB)")


def audit_glb(path):
    data = open(path, "rb").read()
    mb = len(data) / (1024.0 * 1024.0)
    magic, ver, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2
    jlen, jtype = struct.unpack_from("<II", data, 12)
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


def main():
    make_compare_sheet(
        "compare_01_cardinal_N_E_S_W.png",
        "MESSE KASSEL (51.2886773, 9.4935776) -- 1:1 STREET VIEW AUDIT: CARDINAL 360 (N / E / S / W)",
        [
            ("step_12_shot_1_sv_view1_north_353.png", "sv01_north_viaduct.png",
             "1. NORTH (353 deg): Double-span riveted viaduct, sandstone pier, paired Z250 + Linienverkehr frei, W-beam guardrail, tar cracks"),
            ("step_14_shot_1_sv_view2_east_80.png", "sv02_east_damaschkestrasse.png",
             "2. EAST (80 deg): Exact RMS-1 right-turn arrow into Tor A, solid->dashed divider, Z286, paired Z267, Halleneinfahrt A gantry, Halls 1-11"),
            ("step_14_shot_2_sv_view3_south_168_messe.png", "sv03_south_messe_pavilion.png",
             "3. SOUTH (168 deg): Messe Haupteingang pavilion, 4 flagpoles, 3 disc-cap lamps, white Stabgitterzaun, 7 blocks on diagonal band, canopy"),
            ("step_18_shot_1_sv_view4_west_255.png", "sv04_west_junction_pylon.png",
             "4. WEST (255 deg): Solid line, arrow tip bottom-center, curved two-tone seam + guide dashes, Z205+1002-12, cobra lamp, Messe Pylon, Z283"),
        ],
    )
    make_compare_sheet(
        "compare_02_approaches_W_E_N_Pavilion.png",
        "MESSE KASSEL (51.2886773, 9.4935776) -- 1:1 STREET VIEW AUDIT: ALL APPROACHES (W->E / E->W / N->S / CLOSE-UP)",
        [
            ("step_22_shot_1_sv_view5_from_west_looking_east.png", "sv05_from_west_looking_east.png",
             "5. WEST -> EAST: Single Autobahn sign, curved seam + dashes, westbound Geradeaus+Rechts arrow, eastbound right-turn arrow, Z267, gantry"),
            ("step_25_shot_1_sv_view6_from_east_looking_west.png", "sv06_from_east_looking_west.png",
             "6. EAST -> WEST: Narrowed one-way asphalt (0 center dashes), planted curb island, Leitbake 605, Z125+314 P<- + Z267 backs, red hydrant"),
            ("step_28_shot_1_sv_view7_from_north_looking_south.png", "sv07_under_viaduct_south.png",
             "7. UNDER VIADUCT (N -> S): Riveted girders overhead, sandstone pier right, 5 slip-lane dashes, Z357 Sackgasse + curved arrow, Pylon"),
            ("step_31_shot_1_sv_view8_closeup_messe_pavilion.png", "sv08_closeup_pavilion.png",
             "8. PAVILION CLOSE-UP: Glass curtain wall, vestibule, glass canopy, connector garage door, boulders, security blocks & diagonal band"),
        ],
    )
    make_diagonals_sheet(
        "showcase_03_360_diagonals_NE_SE_SW_NW.png",
        [
            ("dir09_northeast_viaduct_damaschke.png", "NE (~35 deg): East viaduct span, curved guardrail, Z250 right & embankment"),
            ("dir10_southeast_tor_a_halls.png",       "SE (~125 deg): Tor A approach, RMS-1 right arrow, Z286, Z267, gantry & Halls 1-11"),
            ("dir11_southwest_canopy_parkplatz_a.png","SW (~215 deg): Curved walkway canopy, Messe Pylon, Autobahn sign & Parkplatz A"),
            ("dir12_northwest_west_span_fuldaaue.png","NW (~305 deg): Teardrop island, Z205+1002-12, west span, sandstone pier & Fuldaaue"),
        ],
    )

    print("\n[MESSE KASSEL 8-GLB BINARY AUDIT]")
    for stem in [
        "kassel_messe_road_junction",
        "kassel_messe_railway_viaduct",
        "kassel_messe_haupteingang",
        "kassel_messe_hall12",
        "kassel_messe_parkplatz_verge",
        "kassel_messe_halls_east",
        "kassel_messe_west_corridor",
        "kassel_messe_north_fuldaaue",
    ]:
        p = os.path.join(GLB_DIR, f"{stem}.glb")
        mb, nimg, draco, webp, sof2, bad_mime = audit_glb(p)
        print(f"  {stem:34s}: {mb:4.2f} MB | imgs={nimg:2d} | draco={draco} | webp={webp} | sof2={sof2} | bad_mime={bad_mime}")
        assert mb <= 3.45 and draco == 0 and webp == 0 and sof2 == 0 and bad_mime == 0
    print("[MESSE AUDIT] 100% PASS!")


if __name__ == "__main__":
    main()

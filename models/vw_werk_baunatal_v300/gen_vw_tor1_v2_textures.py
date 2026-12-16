#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates dedicated baseline JPEG PBR textures & signage atlas for the
Volkswagen Werk Kassel (Baunatal) Tor 1 / Haupteingang & Dr.-Rudolf-Leiding-Platz v2 remaster:
  - vw_tor1_kpp_atlas.jpg : High-res 1024x1024 signage, StVO signs (11_sv & 12_sv),
                            illuminated Pfoertnerhaus security desk interior,
                            Werksicherheit reception, Volkswagen Bank ATM, NVV Bus Stop
                            "VW-Haupttor", EV Elli wallbox signage, lane status LEDs.
  - vw_paver_curb.jpg     : Crisp German concrete Verbundpflaster sidewalk & plaza paving.
  - vw_paver_curb_nor.jpg : Matching subtle paver normal map.

Baseline JPEG ONLY (progressive=False, optimize=False, 0 WebP, 0 Cyrillic).
"""

import os
import math
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _px_uv(x0, y0, x1, y1, size=1024.0, pad=2.0):
    return (
        (x0 + pad) / size,
        1.0 - (y1 - pad) / size,
        (x1 - pad) / size,
        1.0 - (y0 + pad) / size,
    )


TOR1_UVS = {
    # Row 0 (y=0..256): Main illuminated fascia banners
    "tor1_fascia":      _px_uv(0,   0,   512, 128),  # "TOR 1  ·  HAUPTEINGANG" wide fascia
    "werksicherheit":   _px_uv(512, 0,  1024, 128),  # "WERKSICHERHEIT  ·  BESUCHEREMPFANG"
    "einfahrt_led":     _px_uv(0,   128, 256, 256),  # Green arrow / EINFAHRT WERKSVERKEHR
    "ausfahrt_led":     _px_uv(256, 128, 512, 256),  # AUSFAHRT / KONTROLLE
    "vw_bank_atm":      _px_uv(512, 128, 768, 256),  # Volkswagen Bank Geldautomat
    "nvv_bus_stop":     _px_uv(768, 128,1024, 256),  # NVV Bus Stop "VW-Haupttor"
    # Row 1 (y=256..512): Illuminated visible glass interiors (Pfoertnerhaus & Besucher-Empfang!)
    "guard_interior":   _px_uv(0,   256, 512, 512),  # Warm lit security desk, dual CCTV screens, badge window
    "lobby_interior":   _px_uv(512, 256,1024, 512),  # Modern VW glass reception hall, lit ceiling & VW wall logo
    # Row 2 (y=512..768): Real StVO Traffic Signs from 11_sv & 12_sv (8 crisp square/rect plates!)
    "stvo_einfahrt":    _px_uv(0,   512, 256, 768),  # Z 267 Einfahrt verboten (red disc + white bar)
    "stvo_rechts":      _px_uv(256, 512, 512, 768),  # Z 222 Rechts vorbei (blue disc + white SE arrow)
    "stvo_tempo30":     _px_uv(512, 512, 768, 768),  # Z 274-30 Tempo 30 km/h
    "stvo_zebra":       _px_uv(768, 512,1024, 768),  # Z 350 Fussgaengerueberweg (blue square + zebra walker)
    # Row 3 (y=768..1024): Parken plate, Postbox, EV Elli charging sign, RFID badge reader
    "stvo_parken_txt":  _px_uv(0,   768, 384, 896),  # "Parken nur auf gekennzeichneten Flaechen" (11_sv!)
    "ev_charge_sign":   _px_uv(0,   896, 384,1024),  # Green/blue E-Ladestation VW Elli
    "rfid_reader":      _px_uv(384, 768, 576,1024),  # Werkausweis RFID card & intercom panel
    "postbox_face":     _px_uv(576, 768, 768,1024),  # Deutsche Post yellow postbox face w/ Posthorn
    "besucher_info":    _px_uv(768, 768,1024,1024),  # Werkplan / Dr.-Rudolf-Leiding-Platz 1 totem
}


def _font(sz, bold=True):
    from PIL import ImageFont
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _save_baseline_jpg(im, path, q=84):
    im.convert("RGB").save(path, "JPEG", quality=q, optimize=False, progressive=False)


def _height_to_normal(h_arr, strength=2.0):
    from PIL import Image
    gx = (np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h_arr)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def generate_tor1_v2_textures():
    from PIL import Image, ImageDraw
    # ------------------------------------------------------------------
    # 1. CRISP 512x512 GERMAN VERBUNDPFLASTER SIDEWALK PAVING
    # ------------------------------------------------------------------
    S = 512
    rng_np = np.random.default_rng(195801)
    pave = np.full((S, S, 3), [148.0, 150.0, 152.0], dtype=np.float32)
    ph = np.full((S, S), 0.78, dtype=np.float32)
    # 16 rows x 8 cols interlocking rectangular concrete pavers
    rows, cols = 16, 8
    rh, cw = S // rows, S // cols
    pave[:, :] = [92.0, 94.0, 96.0]
    ph[:, :] = 0.25
    for r in range(rows):
        ox = (cw // 2) if (r % 2 == 1) else 0
        y0, y1 = r * rh + 2, (r + 1) * rh - 1
        for c in range(cols + 1):
            x0 = (c * cw + ox) % S
            v_tone = float(rng_np.uniform(0.90, 1.08))
            col = np.array([154 * v_tone, 156 * v_tone, 158 * v_tone], dtype=np.float32)
            for dx in range(2, cw - 1):
                px = (x0 + dx) % S
                pave[y0:y1, px] = col
                ph[y0:y1, px] = 0.80
    grain = rng_np.normal(0.0, 5.0, (S, S, 1)).astype(np.float32)
    pave = np.clip(pave + grain, 40, 225)
    _save_baseline_jpg(Image.fromarray(pave.astype(np.uint8), "RGB"), os.path.join(TEX_DIR, "vw_paver_curb.jpg"), q=82)
    _save_baseline_jpg(_height_to_normal(ph, 2.2), os.path.join(TEX_DIR, "vw_paver_curb_nor.jpg"), q=76)

    # ------------------------------------------------------------------
    # 2. 1024x1024 TOR 1 KPP SIGNAGE, STVO SIGNS & VISIBLE INTERIORS ATLAS
    # ------------------------------------------------------------------
    im = Image.new("RGB", (1024, 1024), (240, 244, 248))
    d = ImageDraw.Draw(im)

    VW_NAVY = (0, 30, 80)
    VW_BLUE = (0, 68, 148)
    WHITE   = (248, 250, 254)
    RED_DE  = (204, 24, 30)
    BLUE_DE = (14, 78, 162)
    GRN_OK  = (24, 148, 68)
    YEL_DE  = (242, 198, 18)
    DARK    = (28, 32, 38)

    # (0..512, 0..128): TOR 1 · HAUPTEINGANG main fascia
    d.rectangle([0, 0, 512, 128], fill=VW_NAVY)
    d.rectangle([6, 6, 506, 122], outline=WHITE, width=4)
    d.rectangle([6, 102, 506, 118], fill=VW_BLUE)
    d.text((256, 46), "TOR 1  ·  HAUPTEINGANG", fill=WHITE, font=_font(36, True), anchor="mm")
    d.text((256, 86), "VOLKSWAGEN WERK KASSEL  ·  DR.-RUDOLF-LEIDING-PLATZ 1", fill=(192, 218, 252), font=_font(14, True), anchor="mm")

    # (512..1024, 0..128): WERKSICHERHEIT · BESUCHEREMPFANG
    d.rectangle([512, 0, 1024, 128], fill=WHITE)
    d.rectangle([512, 0, 1024, 22], fill=VW_NAVY)
    d.rectangle([512, 108, 1024, 128], fill=VW_BLUE)
    d.text((768, 52), "WERKSICHERHEIT · EMPFANG", fill=VW_NAVY, font=_font(28, True), anchor="mm")
    d.text((768, 88), "BESUCHERANMELDUNG  |  WERKAUSWEIS", fill=VW_BLUE, font=_font(17, True), anchor="mm")

    # (0..256, 128..256): EINFAHRT LED sign
    d.rectangle([0, 128, 256, 256], fill=(22, 26, 30))
    d.rectangle([8, 136, 248, 248], outline=(80, 90, 102), width=3)
    # Glowing green downward arrow
    d.polygon([(46, 154), (66, 154), (66, 198), (82, 198), (56, 234), (30, 198), (46, 198)], fill=(48, 232, 92))
    d.text((162, 174), "EINFAHRT", fill=WHITE, font=_font(26, True), anchor="mm")
    d.text((162, 212), "WERKAUSWEIS", fill=(160, 235, 175), font=_font(17, True), anchor="mm")

    # (256..512, 128..256): AUSFAHRT LED sign
    d.rectangle([256, 128, 512, 256], fill=(22, 26, 30))
    d.rectangle([264, 136, 504, 248], outline=(80, 90, 102), width=3)
    d.polygon([(302, 154), (322, 154), (322, 198), (338, 198), (312, 234), (286, 198), (302, 198)], fill=(246, 188, 36))
    d.text((418, 174), "AUSFAHRT", fill=WHITE, font=_font(26, True), anchor="mm")
    d.text((418, 212), "KONTROLLE", fill=(246, 206, 92), font=_font(17, True), anchor="mm")

    # (512..768, 128..256): Volkswagen Bank ATM
    d.rectangle([512, 128, 768, 256], fill=VW_BLUE)
    d.rectangle([520, 136, 760, 248], outline=WHITE, width=3)
    d.text((640, 168), "Volkswagen Bank", fill=WHITE, font=_font(22, True), anchor="mm")
    d.rectangle([540, 194, 740, 236], fill=WHITE)
    d.text((640, 215), "EC  ·  GELDAUTOMAT", fill=VW_NAVY, font=_font(17, True), anchor="mm")

    # (768..1024, 128..256): NVV Bus Stop "VW-Haupttor"
    d.rectangle([768, 128, 1024, 256], fill=(238, 242, 246))
    d.rectangle([776, 136, 1016, 248], fill=(244, 206, 22), outline=(14, 114, 58), width=5)
    d.ellipse([788, 152, 852, 216], fill=(244, 206, 22), outline=(14, 114, 58), width=6)
    d.text((820, 184), "H", fill=(14, 114, 58), font=_font(38, True), anchor="mm")
    d.text((934, 170), "VW-Haupttor", fill=DARK, font=_font(22, True), anchor="mm")
    d.text((934, 206), "NVV · Linie 61/62/65", fill=(14, 96, 48), font=_font(14, True), anchor="mm")

    # (0..512, 256..512): Illuminated Pfoertnerhaus Security Desk Interior (visible through booth glass!)
    d.rectangle([0, 256, 512, 512], fill=(64, 70, 78))
    # Bright acoustic ceiling & warm LED strip panels
    d.rectangle([0, 256, 512, 308], fill=(214, 218, 220))
    for lx in (38, 186, 334):
        d.rectangle([lx, 266, lx + 124, 286], fill=(254, 250, 228))
    # Warm cream back office wall w/ VW site map board & clock
    d.rectangle([0, 308, 512, 434], fill=(176, 174, 168))
    d.rectangle([40, 326, 195, 404], fill=(236, 240, 246), outline=VW_NAVY, width=4)
    d.text((117, 344), "WERKPLAN KASSEL", fill=VW_NAVY, font=_font(13, True), anchor="mm")
    d.rectangle([58, 360, 176, 392], fill=(176, 198, 220))
    # Dual glowing CCTV security monitors on counter desk!
    d.rectangle([225, 346, 342, 412], fill=(24, 30, 38), outline=(52, 58, 68), width=4)
    d.rectangle([232, 353, 284, 380], fill=(78, 122, 148))
    d.rectangle([288, 353, 335, 380], fill=(92, 134, 110))
    d.rectangle([232, 384, 284, 406], fill=(88, 102, 118))
    d.rectangle([288, 384, 335, 406], fill=(68, 112, 142))
    d.rectangle([360, 352, 466, 412], fill=(24, 30, 38), outline=(52, 58, 68), width=4)
    d.rectangle([368, 360, 458, 404], fill=(46, 108, 166))
    d.text((413, 382), "TOR 1 OK", fill=(130, 248, 160), font=_font(15, True), anchor="mm")
    # Reception desk surface & lower cabinet
    d.rectangle([0, 418, 512, 438], fill=(214, 206, 192))
    d.rectangle([0, 438, 512, 512], fill=(74, 82, 92))
    # Subtle glass glare + slim dark window mullion
    ov_g = Image.new("RGB", (512, 256), (112, 152, 192))
    crop_g = im.crop((0, 256, 512, 512))
    im.paste(Image.blend(crop_g, ov_g, 0.22), (0, 256))
    d.rectangle([252, 256, 260, 512], fill=DARK)
    d.rectangle([0, 256, 512, 264], fill=DARK)
    d.rectangle([0, 504, 512, 512], fill=DARK)

    # (512..1024, 256..512): Illuminated Besucher-Empfang Glass Lobby Interior
    d.rectangle([512, 256, 1024, 512], fill=(168, 174, 182))
    d.rectangle([512, 256, 1024, 314], fill=(224, 228, 232))
    for lx in range(548, 990, 110):
        d.rectangle([lx, 270, lx + 74, 290], fill=(255, 252, 236))
    # Back feature wall with VW blue accent stripe & white counter
    d.rectangle([512, 314, 1024, 430], fill=(208, 212, 218))
    d.rectangle([620, 336, 916, 396], fill=VW_NAVY)
    d.text((768, 366), "VOLKSWAGEN · EMPFANG", fill=WHITE, font=_font(22, True), anchor="mm")
    d.rectangle([558, 422, 978, 496], fill=(238, 240, 244), outline=(146, 152, 160), width=3)
    d.rectangle([558, 422, 978, 434], fill=VW_BLUE)
    crop_l = im.crop((512, 256, 1024, 512))
    im.paste(Image.blend(crop_l, ov_g, 0.24), (512, 256))
    for mx in (512, 680, 850, 1018):
        d.rectangle([mx, 256, mx + 6, 512], fill=DARK)
    d.rectangle([512, 256, 1024, 264], fill=DARK)
    d.rectangle([512, 504, 1024, 512], fill=DARK)

    # Row 2 (y=512..768): Real StVO Traffic Signs from 11_sv & 12_sv
    # Z 267 Einfahrt verboten (0..256, 512..768)
    d.rectangle([0, 512, 256, 768], fill=WHITE)
    d.ellipse([16, 528, 240, 752], fill=RED_DE, outline=WHITE, width=4)
    d.rectangle([42, 616, 214, 664], fill=WHITE)

    # Z 222 Vorgeschriebene Vorbeifahrt rechts (256..512, 512..768)
    d.rectangle([256, 512, 512, 768], fill=WHITE)
    d.ellipse([272, 528, 496, 752], fill=BLUE_DE, outline=WHITE, width=6)
    # Crisp white diagonal SE arrow
    d.line([(336, 592), (434, 690)], fill=WHITE, width=26)
    d.polygon([(452, 708), (442, 646), (390, 698)], fill=WHITE)

    # Z 274-30 Tempo 30 (512..768, 512..768)
    d.rectangle([512, 512, 768, 768], fill=WHITE)
    d.ellipse([528, 528, 752, 752], fill=WHITE, outline=RED_DE, width=24)
    d.text((640, 640), "30", fill=DARK, font=_font(112, True), anchor="mm")

    # Z 350 Fussgaengerueberweg / Zebra crossing sign (768..1024, 512..768)
    d.rectangle([768, 512, 1024, 768], fill=BLUE_DE)
    d.rectangle([778, 522, 1014, 758], outline=WHITE, width=6)
    d.polygon([(896, 550), (998, 732), (794, 732)], fill=WHITE)
    # Zebra stripes & pedestrian silhouette
    for zx in range(818, 974, 24):
        d.rectangle([zx, 704, zx + 14, 724], fill=DARK)
    d.ellipse([888, 608, 906, 626], fill=DARK)
    d.line([(896, 628), (894, 668)], fill=DARK, width=10)
    d.line([(894, 666), (878, 702)], fill=DARK, width=8)
    d.line([(896, 666), (912, 702)], fill=DARK, width=8)
    d.line([(876, 650), (914, 644)], fill=DARK, width=7)

    # Row 3 (y=768..1024)
    # Parken nur auf gekennzeichneten Flaechen (0..384, 768..896 — directly seen in 11_sv!)
    d.rectangle([0, 768, 384, 896], fill=WHITE)
    d.rectangle([8, 776, 376, 888], outline=DARK, width=6)
    d.text((192, 804), "Parken nur auf", fill=DARK, font=_font(26, True), anchor="mm")
    d.text((192, 836), "gekennzeichneten", fill=DARK, font=_font(26, True), anchor="mm")
    d.text((192, 868), "Flaechen", fill=DARK, font=_font(26, True), anchor="mm")

    # Green/Blue EV Charging Sign (0..384, 896..1024)
    d.rectangle([0, 896, 384, 1024], fill=GRN_OK)
    d.rectangle([8, 904, 376, 1016], outline=WHITE, width=5)
    d.text((192, 938), "E-LADESTATION", fill=WHITE, font=_font(28, True), anchor="mm")
    d.text((192, 982), "VW ELLI · NUR E-FAHRZEUGE", fill=(224, 252, 232), font=_font(17, True), anchor="mm")

    # RFID Werkausweis Card Reader & Intercom Pedestal Face (384..576, 768..1024)
    d.rectangle([384, 768, 576, 1024], fill=(42, 48, 56))
    d.rectangle([396, 780, 564, 1012], outline=(168, 176, 186), width=4)
    d.rectangle([414, 798, 546, 864], fill=VW_BLUE)
    d.text((480, 822), "WERKAUSWEIS", fill=WHITE, font=_font(14, True), anchor="mm")
    d.text((480, 846), "BITTE VORHALTEN", fill=(192, 224, 255), font=_font(11, True), anchor="mm")
    d.ellipse([444, 886, 516, 946], fill=(24, 30, 36), outline=(56, 224, 104), width=5)
    d.text((480, 916), "RFID", fill=(56, 224, 104), font=_font(18, True), anchor="mm")
    d.rectangle([426, 964, 534, 998], fill=(186, 192, 198))
    d.text((480, 981), "SPRECHANLAGE", fill=DARK, font=_font(11, True), anchor="mm")

    # Yellow Deutsche Post Mailbox (576..768, 768..1024)
    d.rectangle([576, 768, 768, 1024], fill=YEL_DE)
    d.rectangle([590, 792, 754, 826], fill=DARK)  # mail slot
    d.rectangle([604, 844, 740, 888], fill=WHITE, outline=DARK, width=3)
    d.text((672, 866), "Mo-Fr 15:00", fill=DARK, font=_font(15, True), anchor="mm")
    d.text((672, 944), "Deutsche Post", fill=DARK, font=_font(20, True), anchor="mm")

    # Werkplan / Dr.-Rudolf-Leiding-Platz 1 Visitor Totem (768..1024, 768..1024)
    d.rectangle([768, 768, 1024, 1024], fill=VW_NAVY)
    d.rectangle([780, 780, 1012, 1012], fill=WHITE, outline=VW_BLUE, width=5)
    d.rectangle([780, 780, 1012, 838], fill=VW_NAVY)
    d.text((896, 809), "TOR 1 · WERKPLAN", fill=WHITE, font=_font(20, True), anchor="mm")
    # Schematic plant blocks
    for bx in (804, 858, 912, 954):
        d.rectangle([bx, 866, bx + 38, 948], fill=(186, 196, 210), outline=VW_BLUE, width=2)
    d.rectangle([804, 852, 992, 864], fill=(166, 78, 56))  # Nordrandbau
    d.ellipse([888, 842, 906, 860], fill=RED_DE)  # You are here dot
    d.text((896, 976), "Dr.-Rudolf-Leiding-Platz 1", fill=VW_NAVY, font=_font(14, True), anchor="mm")
    d.text((896, 998), "34225 Baunatal", fill=(68, 78, 92), font=_font(13, True), anchor="mm")

    _save_baseline_jpg(im, os.path.join(TEX_DIR, "vw_tor1_kpp_atlas.jpg"), q=86)

    # ------------------------------------------------------------------
    # 3. 256x512 EBO / BOstrab TRANSITION SIGNAL & T/PORSCHESTR. PLATES (VW-Werk Photo _2_!)
    # ------------------------------------------------------------------
    ebo = Image.new("RGB", (256, 512), WHITE)
    ed = ImageDraw.Draw(ebo)
    # Top half (0..256, 0..256): Exact white "EBO / BOstrab" crossed-out transition plate + "3" below + top So16 dot-slash
    # Top square (0..256, 0..108): Diagonal black slash w/ 2 dots (railway signal marker)
    ed.rectangle([6, 6, 250, 104], fill=WHITE, outline=DARK, width=6)
    ed.line([(68, 92), (188, 18)], fill=DARK, width=14)
    ed.ellipse([72, 24, 98, 50], fill=DARK)
    ed.ellipse([158, 60, 184, 86], fill=DARK)
    # Middle plate (0..256, 112..256): "EBO" over "BOstrab" struck through diagonally in bright red!
    ed.rectangle([6, 114, 250, 250], fill=WHITE, outline=DARK, width=6)
    ed.line([(6, 182), (250, 182)], fill=DARK, width=5)
    ed.text((128, 148), "EBO", fill=DARK, font=_font(48, True), anchor="mm")
    ed.text((128, 216), "BOstrab", fill=DARK, font=_font(42, True), anchor="mm")
    ed.line([(16, 242), (240, 190)], fill=RED_DE, width=10)
    # Bottom-left (0..128, 256..512): Signal number "3" (256..384) + Mastschild red-white-red (384..512)
    ed.rectangle([6, 262, 122, 378], fill=WHITE, outline=DARK, width=5)
    ed.text((64, 320), "3", fill=DARK, font=_font(76, True), anchor="mm")
    ed.rectangle([6, 386, 122, 506], fill=WHITE, outline=DARK, width=3)
    ed.rectangle([10, 388, 118, 428], fill=RED_DE)
    ed.rectangle([10, 466, 118, 504], fill=RED_DE)
    # Bottom-right (128..256, 256..512): Blue "T" sign (256..384) + "Porschestr." switch plate (384..512)
    ed.rectangle([134, 262, 250, 378], fill=BLUE_DE, outline=WHITE, width=4)
    ed.text((192, 320), "T", fill=WHITE, font=_font(78, True), anchor="mm")
    ed.rectangle([134, 386, 250, 506], fill=WHITE, outline=DARK, width=4)
    ed.line([(160, 456), (224, 412)], fill=DARK, width=10)
    ed.ellipse([150, 446, 174, 470], fill=DARK)
    ed.text((192, 488), "Porschestr.", fill=DARK, font=_font(18, True), anchor="mm")
    _save_baseline_jpg(ebo, os.path.join(TEX_DIR, "vw_ebo_bostrab_signal.jpg"), q=86)
    print(f"[VW-TOR1-V2 TEX] Generated vw_paver_curb.jpg, vw_tor1_kpp_atlas.jpg, vw_ebo_bostrab_signal.jpg in {TEX_DIR}")


if __name__ == "__main__":
    generate_tor1_v2_textures()

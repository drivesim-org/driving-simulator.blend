# -*- coding: utf-8 -*-
"""Apply Cycle 8 upgrades to build_ks_068.py:
1) Ausbildung Gebaeude G (k3og_east/west): white plaster facade with horizontal ribbon
   windows matching street refs commons_04/05, glazed stairwell tower with red accent frame,
   projecting entrance canopy, "G" letter + clock sign, and ground-floor white/glazed
   sectional vehicle-bay doors (4 bays) facing the commons_05 yard camera.
2) LFS fire-station north vehicle bays: switch inner door panels from plain red to
   white/glazed sectional bay doors (white sash + 4 glazed vision panes per bay + dark ribs).
3) Doenche east B12 richness: more garden beds/hives/benches/picnic tables/bird boxes/
   waymark posts + hay rack, insect hotels, seed-sorting tables, boundary stones, 2 signs;
   more native trees (195 -> 240).
4) Tree species diversification (less oak-biased pools).
"""
import os, shutil

P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
if not os.path.exists(P + ".c8_backup"):
    shutil.copy2(P, P + ".c8_backup")
src = open(P, "r", encoding="utf-8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:120]!r}"
    src = src.replace(old, new)

# ---------------------------------------------------------------------------
# 1. emit_lfs_strips: add ribbon=True mode for white plaster Ausbildung G
# ---------------------------------------------------------------------------
rep('''def emit_lfs_strips(scene, b, fp, frame_mat="WhiteFrameDE", pitch=5.5, strip_w=2.1,
                    spandrel_mat=None, strip_uv=None, band_mat="ConcreteLightDE",
                    pilaster_mat="brick_red_de", decor=True):
    """Tall vertical industrial glazing strips + brick banding, pilasters & parapet coping."""
    floors = b.floors
    for ei in range(4):''',
'''def emit_lfs_strips(scene, b, fp, frame_mat="WhiteFrameDE", pitch=5.5, strip_w=2.1,
                    spandrel_mat=None, strip_uv=None, band_mat="ConcreteLightDE",
                    pilaster_mat="brick_red_de", decor=True, ribbon=False):
    """Tall vertical industrial glazing strips + brick banding, pilasters & parapet coping."""
    floors = b.floors
    if ribbon:
        # Cycle 8: Ausbildung G white plaster with horizontal ribbon windows + white mullions
        for ei in range(4):
            fr = b.faces[str(ei)]
            L = fr["L"]
            if L < 2.8:
                continue
            margin = min(1.15, L * 0.12)
            # skip ground floor on the east facade (bespoke bay doors / stairwell tower added)
            fl_start = 1 if fr["nx"] > 0.85 else 0
            for fl in range(fl_start, floors):
                yb = b.plinth_top_y + fl * b.floor_h
                wy0 = yb + 0.88
                wy1 = yb + 2.28
                if fl == 0:
                    wy0 = b.plinth_top_y + 0.95
                    wy1 = b.plinth_top_y + 2.55
                if wy1 > b.eave_y - 0.35:
                    wy1 = b.eave_y - 0.35
                if wy1 - wy0 < 0.55:
                    continue
                emit_panel(scene, fr, margin - 0.10, L - margin + 0.10, wy0 - 0.09, wy1 + 0.09, 0.032, "WhiteFrameDE")
                emit_panel(scene, fr, margin, L - margin, wy0, wy1, 0.060, "THA7WindowAtlasDE", uv_rect=strip_uv or STRIP_UV)
                nm = max(2, int(round((L - 2.0 * margin) / 1.55)))
                for k in range(1, nm):
                    um = margin + (L - 2.0 * margin) * k / nm
                    emit_panel(scene, fr, um - 0.055, um + 0.055, wy0, wy1, 0.078, "WhiteFrameDE")
                yt = 0.5 * (wy0 + wy1)
                emit_panel(scene, fr, margin, L - margin, yt - 0.04, yt + 0.04, 0.076, "WhiteFrameDE")
            if decor:
                if band_mat and floors >= 2:
                    for fl in range(1, floors):
                        yb2 = b.plinth_top_y + fl * b.floor_h
                        if b.plinth_top_y + 0.6 < yb2 < b.eave_y - 0.6:
                            emit_panel(scene, fr, 0.0, L, yb2 - 0.10, yb2 + 0.10, 0.082, band_mat)
                if pilaster_mat and L > 4.5:
                    pw = min(0.70, L * 0.11)
                    emit_panel(scene, fr, 0.0, pw, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
                    emit_panel(scene, fr, L - pw, L, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
                emit_panel(scene, fr, 0.0, L, b.eave_y - 0.26, b.eave_y + 0.02, 0.11, "ConcreteLightDE")
        return
    for ei in range(4):''')

# pass ribbon flag in build_lfs_rects
rep('''        emit_lfs_strips(scene, b, fp, frame_mat=it.get("frame", "WhiteFrameDE"),
                        pitch=it.get("pitch", 5.5), strip_w=it.get("strip_w", 2.1),
                        spandrel_mat=it.get("spandrel"), band_mat=it.get("band_mat", "ConcreteLightDE"),
                        pilaster_mat=it.get("pilaster_mat", "brick_red_de" if it.get("wall", "brick_red_de") != "brick_red_de" else "ConcreteLightDE"),
                        decor=bool(it.get("decor", True)))''',
'''        emit_lfs_strips(scene, b, fp, frame_mat=it.get("frame", "WhiteFrameDE"),
                        pitch=it.get("pitch", 5.5), strip_w=it.get("strip_w", 2.1),
                        spandrel_mat=it.get("spandrel"), band_mat=it.get("band_mat", "ConcreteLightDE"),
                        pilaster_mat=it.get("pilaster_mat", "brick_red_de" if it.get("wall", "brick_red_de") != "brick_red_de" else "ConcreteLightDE"),
                        decor=bool(it.get("decor", True)), ribbon=bool(it.get("ribbon", False)))''')

# ---------------------------------------------------------------------------
# 2. k3og_east / k3og_west: white plaster G-building + bespoke Ausbildung G dressing
# ---------------------------------------------------------------------------
rep('''        dict(name="k3og_east", cx=1612.0, cz=-5127.0, yaw=-4.0, L=17.0, W=61.0, h=14.15, floor_h=3.35,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.1,
             spandrel="ConcreteLightDE", band_mat="plaster_warm_de", pilaster_mat="plaster_warm_de",
             door=(1.0, 0.0), door_w=2.2, door_h=2.6,
             roof_boxes=[(0.0, -18.0, 4.5, 3.2, 1.5, "ConcreteLightDE")]),
        dict(name="k3og_west", cx=1581.0, cz=-5138.0, yaw=-3.5, L=44.0, W=25.0, h=11.2, floor_h=3.25,
             wall="plaster_warm_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.0,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de",
             roof_boxes=[(0.0, 0.0, 3.6, 2.8, 1.6, "ConcreteLightDE")]),''',
'''        dict(name="k3og_east", cx=1612.0, cz=-5127.0, yaw=-4.0, L=17.0, W=61.0, h=14.15, floor_h=3.35,
             wall="PlasterWhiteDE", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.1,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             ribbon=True,
             roof_boxes=[(0.0, -18.0, 4.5, 3.2, 1.5, "ConcreteLightDE")]),
        dict(name="k3og_west", cx=1581.0, cz=-5138.0, yaw=-3.5, L=44.0, W=25.0, h=11.2, floor_h=3.25,
             wall="PlasterWhiteDE", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.0,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             ribbon=True,
             roof_boxes=[(0.0, 0.0, 3.6, 2.8, 1.6, "ConcreteLightDE")]),''')

rep('''    for b in scene.building_records:
        if getattr(b, "name", "").endswith("k3od_tower"):
            _add_k3od_tower_details(scene, b)


def add_ce_stiftsheim_heroes(scene, by_id, stats, occupied):''',
'''    for b in scene.building_records:
        if getattr(b, "name", "").endswith("k3od_tower"):
            _add_k3od_tower_details(scene, b)
        elif getattr(b, "name", "").endswith("k3og_east"):
            _add_k3og_ausbildung_g_details(scene, b, stats)


def _add_k3og_ausbildung_g_details(scene, b, stats=None):
    """Cycle 8: bespoke Ausbildung Gebaeude G dressing matching street refs commons_04/05:
    ground-floor white/glazed sectional vehicle bay doors (4 bays on east yard face),
    tall glazed stairwell tower with red-framed glass accent + steel/glass entrance canopy,
    bold 'G' letter sign and wall clock on the white plaster facade."""
    import hashlib
    from PIL import Image, ImageDraw
    from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
    # pick east-facing face (largest nx)
    cb = max(range(4), key=lambda i: b.faces[str(i)]["nx"])
    fr = b.faces[str(cb)]
    L = float(fr["L"])
    ub = float(b.plinth_top_y)
    ye = float(b.eave_y)
    fh = float(b.floor_h)
    # --- ground-floor white/glazed sectional vehicle bay doors ---
    bay_cs = (30.0, 36.4, 42.8, 49.2) if L > 54.0 else (L * 0.52, L * 0.70, L * 0.88)
    for uc in bay_cs:
        emit_face_box(scene, fr, uc - 2.48, uc + 2.48, ub, ub + 3.38, 0.0, 0.082, "ConcreteLightDE")
        # white sectional door sash
        emit_panel(scene, fr, uc - 2.28, uc + 2.28, ub + 0.06, ub + 3.22, 0.108, "FireBayWhiteDE")
        # 3 glazed vision panes across the upper third of each bay
        for k_ in range(3):
            gx0 = uc - 2.06 + k_ * 1.40
            gx1 = gx0 + 1.22
            emit_panel(scene, fr, gx0 - 0.06, gx1 + 0.06, ub + 1.62, ub + 2.86, 0.124, "WhiteFrameDE")
            emit_panel(scene, fr, gx0, gx1, ub + 1.70, ub + 2.78, 0.140, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
        # dark horizontal sectional ribs + yellow kick stripe
        for ry in (0.46, 1.02, 1.54, 2.98):
            emit_panel(scene, fr, uc - 2.22, uc + 2.22, ub + ry - 0.035, ub + ry + 0.035, 0.130, "DarkMetalFrameDE")
        emit_panel(scene, fr, uc - 2.28, uc + 2.28, ub + 0.06, ub + 0.21, 0.126, "TrainingYellowFrameDE")
    # --- projecting glazed stairwell tower near north end (right side of commons_05 view) ---
    t0, t1 = 2.5, 7.3
    tc = 0.5 * (t0 + t1)
    emit_face_box(scene, fr, t0, t1, ub, ye + 2.65, 0.0, 0.78, "PlasterWhiteDE")
    emit_face_box(scene, fr, t0 - 0.20, t1 + 0.20, ye + 2.65, ye + 2.90, 0.0, 0.96, "ConcreteLightDE")
    # tall glazed stairwell strip (white mullions + transoms)
    g0, g1 = t0 + 0.52, t1 - 0.52
    gy0, gy1 = ub + 0.95, ye + 2.15
    emit_panel(scene, fr, g0 - 0.09, g1 + 0.09, gy0 - 0.09, gy1 + 0.09, 0.812, "WhiteFrameDE")
    emit_panel(scene, fr, g0, g1, gy0, gy1, 0.840, "THA7WindowAtlasDE", uv_rect=STRIP_UV)
    for um in (g0 + (g1 - g0) / 3.0, g0 + 2.0 * (g1 - g0) / 3.0):
        emit_panel(scene, fr, um - 0.055, um + 0.055, gy0, gy1, 0.862, "WhiteFrameDE")
    for kfl in range(1, 6):
        yt_ = ub + kfl * fh
        if yt_ < gy1 - 0.3:
            emit_panel(scene, fr, g0, g1, yt_ - 0.045, yt_ + 0.045, 0.860, "WhiteFrameDE")
    # red-framed glazed accent panel (matches commons_03/05 red square in stairwell)
    ry0 = ub + 3.0 * fh + 0.95
    ry1 = ry0 + 1.50
    if ry1 < gy1 - 0.10:
        emit_panel(scene, fr, g0 + 0.20, g1 - 0.20, ry0 - 0.07, ry0 + 0.07, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g0 + 0.20, g1 - 0.20, ry1 - 0.07, ry1 + 0.07, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g0 + 0.15, g0 + 0.29, ry0, ry1, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g1 - 0.29, g1 - 0.15, ry0, ry1, 0.885, "FireBayRedDE")
    # ground-floor glazed entrance door with red jambs
    dz0, dz1 = tc - 0.85, tc + 0.85
    emit_panel(scene, fr, dz0 - 0.12, dz1 + 0.12, ub, ub + 2.48, 0.822, "DarkMetalFrameDE")
    emit_panel(scene, fr, dz0, dz1, ub + 0.08, ub + 2.36, 0.85, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
    emit_panel(scene, fr, dz0 - 0.22, dz0 - 0.04, ub + 0.06, ub + 2.42, 0.865, "FireBayRedDE")
    emit_panel(scene, fr, dz1 + 0.04, dz1 + 0.22, ub + 0.06, ub + 2.42, 0.865, "FireBayRedDE")
    # steel-and-glass entrance canopy over door (asphalt clear: 3.0+ m clearance)
    emit_face_box(scene, fr, t0 + 0.55, t1 - 0.55, ub + 2.62, ub + 2.78, 0.0, 1.62, "DarkMetalFrameDE")
    emit_panel(scene, fr, t0 + 0.50, t1 - 0.50, ub + 2.78, ub + 2.86, 1.66, "WhiteFrameDE")
    for uu_ in (t0 + 0.78, t1 - 0.78):
        px_ = fr["p0"][0] + fr["ux"] * uu_ + fr["nx"] * 1.46
        pz_ = fr["p0"][1] + fr["uz"] * uu_ + fr["nz"] * 1.46
        if not _covers_asphalt(scene, px_, pz_, pad=0.10):
            add_world_cyl(scene, px_, pz_, ub - 0.35, ub + 2.64, 0.055, "GalvSteelDE", segs=6, cap_top=False)
    # --- bold "G" letter sign (PIL baseline JPEG, white bg, dark slate letter) ---
    try:
        key = "ShopSign_AusbildungG_" + hashlib.md5(b"AUSBILDUNGSGEBAEUDE_G").hexdigest()[:8]
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        scene.mat_bank._proc_files[key] = path
        if not os.path.exists(path):
            W, H = 160, 160
            im = Image.new("RGB", (W, H), (242, 242, 238))
            dr = ImageDraw.Draw(im)
            dr.rectangle([5, 5, W - 6, H - 6], outline=(120, 124, 128), width=3)
            _draw_centered(dr, (8, 2, W - 8, H - 4), "G", _load_font(116), (52, 56, 60))
            _save_baseline_jpeg(im, path, quality=88)
        emit_face_box(scene, fr, 8.15, 10.35, ub + 3.55, ub + 5.75, 0.0, 0.080, "ConcreteLightDE")
        emit_panel(scene, fr, 8.25, 10.25, ub + 3.65, ub + 5.65, 0.102, key)
    except Exception as e:
        print("  [k3og G sign err]", e, flush=True)
    # wall clock above bays (dark bezel + white dial + hands)
    cy = ub + 4.35
    emit_panel(scene, fr, tc - 0.62, tc + 0.62, cy - 0.62, cy + 0.62, 0.078, "DarkMetalFrameDE")
    emit_panel(scene, fr, tc - 0.50, tc + 0.50, cy - 0.50, cy + 0.50, 0.094, "FireBayWhiteDE")
    emit_panel(scene, fr, tc - 0.035, tc + 0.035, cy, cy + 0.40, 0.108, "DarkMetalFrameDE")
    emit_panel(scene, fr, tc, tc + 0.30, cy - 0.035, cy + 0.035, 0.108, "DarkMetalFrameDE")
    if stats is not None:
        stats["lfs_ausbildung_g"] = True


def add_ce_stiftsheim_heroes(scene, by_id, stats, occupied):''')

# ---------------------------------------------------------------------------
# 3. Fire station north bays: white/glazed sectional bay doors
# ---------------------------------------------------------------------------
rep('''            for k in range(4):
                uc = 9.0 + 10.5 * k
                emit_face_box(scene, fr, uc - 2.38, uc + 2.38, b.plinth_top_y, b.plinth_top_y + 3.28, 0.0, 0.075, "ConcreteLightDE")
                emit_panel(scene, fr, uc - 2.22, uc + 2.22, b.plinth_top_y + 0.06, b.plinth_top_y + 3.14, 0.105, "RedSteelDE")
                # white/red hazard chevron side jambs + yellow flashing strip
                emit_panel(scene, fr, uc - 2.36, uc - 2.22, b.plinth_top_y + 0.06, b.plinth_top_y + 3.14, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc + 2.22, uc + 2.36, b.plinth_top_y + 0.06, b.plinth_top_y + 3.14, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc - 2.20, uc + 2.20, b.plinth_top_y + 3.14, b.plinth_top_y + 3.30, 0.13, "TrainingYellowFrameDE")
                for ry in (0.9, 1.8, 2.6):
                    emit_panel(scene, fr, uc - 2.16, uc + 2.16, b.plinth_top_y + ry - 0.04, b.plinth_top_y + ry + 0.04, 0.125, "plinth_dark_de")''',
'''            for k in range(4):
                uc = 9.0 + 10.5 * k
                # Cycle 8: red portal surround + white/glazed sectional bay door (matches commons_03/04 look)
                emit_face_box(scene, fr, uc - 2.42, uc + 2.42, b.plinth_top_y, b.plinth_top_y + 3.32, 0.0, 0.078, "RedSteelDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.102, "FireBayWhiteDE")
                # 4 glazed vision panes across the upper third of each white bay door
                for gw in range(4):
                    gx0 = uc - 2.04 + gw * 1.03
                    gx1 = gx0 + 0.92
                    emit_panel(scene, fr, gx0 - 0.05, gx1 + 0.05, b.plinth_top_y + 1.56, b.plinth_top_y + 2.72, 0.118, "DarkMetalFrameDE")
                    emit_panel(scene, fr, gx0, gx1, b.plinth_top_y + 1.63, b.plinth_top_y + 2.65, 0.132, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
                # white jambs + yellow flashing strip + yellow kick bar
                emit_panel(scene, fr, uc - 2.36, uc - 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc + 2.24, uc + 2.36, b.plinth_top_y + 0.06, b.plinth_top_y + 3.16, 0.115, "FireBayWhiteDE")
                emit_panel(scene, fr, uc - 2.20, uc + 2.20, b.plinth_top_y + 3.16, b.plinth_top_y + 3.32, 0.13, "TrainingYellowFrameDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, b.plinth_top_y + 0.06, b.plinth_top_y + 0.22, 0.120, "TrainingYellowFrameDE")
                for ry in (0.52, 1.02, 1.50, 2.86):
                    emit_panel(scene, fr, uc - 2.18, uc + 2.18, b.plinth_top_y + ry - 0.035, b.plinth_top_y + ry + 0.035, 0.128, "DarkMetalFrameDE")''')

# ---------------------------------------------------------------------------
# 4. Tree species diversification
# ---------------------------------------------------------------------------
rep('''    if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_n", "ks068_e_valley_s"):
        pool = ["oak", "oak", "oak", "birch", "birch", "conifer", "conifer", "linden"]
    elif key.startswith("ks068_nw_"):
        pool = ["oak", "oak", "oak", "conifer", "conifer", "linden", "linden", "birch"]
    else:
        pool = ["oak", "oak", "linden", "linden", "conifer", "birch"]''',
'''    if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_n", "ks068_e_valley_s"):
        pool = ["oak", "oak", "birch", "birch", "conifer", "conifer", "linden", "linden"]
    elif key.startswith("ks068_nw_"):
        pool = ["oak", "oak", "conifer", "conifer", "linden", "linden", "birch", "birch"]
    else:
        pool = ["oak", "linden", "linden", "conifer", "birch"]''')

# ---------------------------------------------------------------------------
# 5. B12 Doenche richness: more items + new prop types + more trees
# ---------------------------------------------------------------------------
rep('''        "trees_target": 195,
    },
}''', '''        "trees_target": 240,
    },
}''')

# beds 6 -> 9, hives 3 -> 4
rep('''    # 1) Cycle 7: 6 raised teaching-garden beds + 3 beehives + tool lean-to around Freilandlabor
    for _ in range(6):
        sp = _pick_clear_spot(scene, grid_a, 1.85, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x, z, yw, gy = sp
            add_bed(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 3.6]
            added += 1
    for _ in range(3):''',
'''    # 1) Cycle 8: 9 raised teaching-garden beds + 4 beehives + tool lean-to around Freilandlabor
    for _ in range(9):
        sp = _pick_clear_spot(scene, grid_a, 1.85, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x, z, yw, gy = sp
            add_bed(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 3.6]
            added += 1
    for _ in range(4):''')

# add new helper functions right before "nb = 0" bench loop
rep('''    nb = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nb >= 6:
            break''',
'''    def add_hay_rack(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.6, 1.25
        for sx_ in (-L * 0.5 + 0.08, L * 0.5 - 0.08):
            for sy_ in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.32, gy + 2.05, 0.11, 0.11, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.08, gy + 1.18, gy + 1.28, L, 0.10, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, gy + 1.18, gy + 1.28, L, 0.10, "TimberWeatheredDE")
        # corrugated steel roof cap
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.05, gy + 2.16, L + 0.24, W + 0.28, "roof_metal_de")
        # straw round bales under roof
        for bx_ in (-0.68, 0.68):
            add_lbox(scene, x, z, a, bx_, 0.0, gy + 0.04, gy + 1.06, 0.92, 1.02, "StrawGoldDE")
            add_lbox(scene, x, z, a, bx_, 0.0, gy + 1.06, gy + 1.18, 0.98, 1.06, "TimberWeatheredDE")
        occupied.append((x - 1.7, x + 1.7, z - 1.1, z + 1.1))

    def add_insect_hotel(x, z, yw, gy):
        a = math.radians(yw)
        # twin posts + timber frame box + overhanging pitched cap + stacked stem/log blocks
        for sx_ in (-0.78, 0.78):
            add_lbox(scene, x, z, a, sx_, -0.06, gy - 0.32, gy + 2.02, 0.10, 0.10, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.78, gy + 1.92, 1.52, 0.42, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.92, gy + 2.05, 1.76, 0.62, "roof_metal_de")
        # tube/log segments on front
        for k_ in range(4):
            add_lbox(scene, x, z, a, -0.54 + k_ * 0.36, 0.23, gy + 0.90, gy + 1.80, 0.26, 0.08,
                     "TimberDarkDE" if k_ % 2 == 0 else "ScaffoldPlankDE")
        # small dry-wood base block with drilled holes look
        add_lbox(scene, x, z, a, 0.0, 0.22, gy + 0.05, gy + 0.72, 0.70, 0.34, "TimberWeatheredDE")
        occupied.append((x - 1.0, x + 1.0, z - 0.55, z + 0.55))

    def add_seed_table(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 1.95, 0.92
        for sx_ in (-L * 0.5 + 0.16, L * 0.5 - 0.16):
            for sy_ in (-W * 0.5 + 0.14, W * 0.5 - 0.14):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.28, gy + 0.78, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.78, gy + 0.86, L, W, "TimberWeatheredDE")
        # sloped seed-tray frame & trays
        for k_ in (-0.55, 0.0, 0.55):
            add_lbox(scene, x, z, a, k_, 0.0, gy + 0.86, gy + 0.97, 0.46, 0.68, "TimberDarkDE")
            add_lbox(scene, x, z, a, k_, 0.0, gy + 0.97, gy + 1.02, 0.38, 0.60, "GardenSoilDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.10, gy + 0.28, gy + 0.36, L - 0.20, 0.34, "ScaffoldPlankDE")
        occupied.append((x - 1.25, x + 1.25, z - 0.75, z + 0.75))

    def add_boundary_stone(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.30, gy + 0.82, 0.44, 0.36, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.00, 0.30, 0.26, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.00, gy + 1.06, 0.20, 0.18, "TimberDarkDE")
        occupied.append((x - 0.45, x + 0.45, z - 0.45, z + 0.45))

    nb = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nb >= 8:
            break''')

# picnic tables 3 -> 5
rep('''    nt = 0
    for (bx, bz, byw) in grid_b[:160]:
        if nt >= 3:
            break''',
'''    nt = 0
    for (bx, bz, byw) in grid_b[:160]:
        if nt >= 5:
            break''')

# bird boxes 3 -> 5, waymark posts 6 -> 8
rep('''    nh = 0
    for (bx, bz, byw) in grid_b[20:110]:
        if nh >= 3:
            break''',
'''    nh = 0
    for (bx, bz, byw) in grid_b[20:110]:
        if nh >= 5:
            break''')
rep('''    nw = 0
    for (bx, bz, byw) in grid_b[60:180]:
        if nw >= 6:
            break''',
'''    nw = 0
    for (bx, bz, byw) in grid_b[60:180]:
        if nw >= 8:
            break''')

# insert new prop placements + extra signs before "stats["doenche_garden_items"]"
rep('''    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD")]:''',
'''    # 5) Cycle 8: hay rack / insect hotels / seed tables / pasture boundary stones
    nhay = 0
    for (bx, bz, byw) in grid_b[10:90]:
        if nhay >= 1:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.45, 0.78, rects, occupied, pad=0.75, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_hay_rack(x2, z2, yw2, gy2)
            nhay += 1
            added += 1
    nin = 0
    for (bx, bz, byw) in grid_a[:80] + grid_b[:80]:
        if nin >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.85, 0.34, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_insect_hotel(x2, z2, yw2, gy2)
            nin += 1
            added += 1
    ntb = 0
    for (bx, bz, byw) in grid_a[:140]:
        if ntb >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.05, 0.52, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_seed_table(x2, z2, yw2, gy2)
            ntb += 1
            added += 1
    nbs = 0
    for (bx, bz, byw) in grid_b[30:130]:
        if nbs >= 4:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.28, 0.28, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_boundary_stone(x2, z2, yw2, gy2)
            nbs += 1
            added += 1
    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD"),
                               (2032.0, -4890.0, 165.0, "DOENCHE WIESENRUNDGANG"),
                               (1952.0, -5054.0, 110.0, "FREILANDLABOR INFOPFAD")]:''')

open(P, "w", encoding="utf-8").write(src)
print(f"[patch_c8] wrote {P}: {len(src)} chars")

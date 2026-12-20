#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-094 -- Jungfernkopf West / Erlenloch (Tier 3) Cycle 3 Builder.
Cycle 3 upgrades over Cycle 2:
  - Split into 11 balanced disjoint sub-block GLBs (each <= 2.20 MiB) for richer detail:
      w1_sw, w1_nw, w2a_west, w2b_freibad, w3a_junction, w3b_split, e1_n, e1_s, e2_heilhaus, e3n_reithalle, e3s_farm
  - Hero close-ups: Reithalle stepped masonry buttresses + arched window surrounds + timber entrance porch +
    white stable paddock fencing; Heilhaus slope-true rotunda plinth + colored timber mullions + projecting
    gabled timber entrance canopy + low wooden play-yard fence + stepping-stone path & bench.
  - Residential street edges: 12-20 m terrain-draped compact privet hedge runs + wooden/picket/chain-link
    garden fences with gate posts + <=8 m grade-following beveled granite curb chunks on steep lanes.
  - Wolfhager/Firnskuppen retail & transit: Bäckerei/Café, Friseur, Freibad Kiosk, Café Firnskuppe shopfronts,
    blade signs, NVV timetable boards, bike racks, bins, and flush conforming RM_ZebraWhiteDE crosswalks.
  - Facade & roof richness: warm/terracotta/apricot/cream plaster palette, sage/blue/cream/burgundy shutters,
    flush Velux-style roof skylights and tilted dark-blue solar PV arrays on south roofs.


Cycle 2 upgrades over Cycle 1:
  1. 6 clean sub-block GLBs (each <= 2.20 MiB, strictly disjoint tight rect masks):
       - ks094_w1_harleshausen_sw : x [1500,1878], z [-10700,-9550] (Erlenloch SW forest + Am Hilgenberg/barn)
       - ks094_w2_harleshausen_nw : x [1878,2082], z [-10700,-9550] (Apt813 / Wolfhager corridor / Freibad)
       - ks094_w3_firnskuppen      : x [2082,2350], z [-10700,-9550] (Mfg717 / Daspel / Klinik / Orchideen W)
       - ks094_e1_erlenloch_n      : x [2350,2600], z [-10700,-10090] (Erlenloch N forest + Tower15.3 + Orchideen N)
       - ks094_e2_heilhaus         : x [2350,2600], z [-10090,-9790] (Heilhaus rotunda + Tower22.9 + Block749 + Schoenes am Wald)
       - ks094_e3_reithalle        : x [2350,2600], z [-9790,-9550] (Reithalle riding hall + Farm16.3 + Orchideen S)
  2. Bespoke hero landmarks with multi-part custom 3D geometry:
       - Heilhaus kindergarten: polygonal cream pavilion + 16-seg conical clay roof + oculus + dormer
       - Reithalle: tall brick riding hall with bespoke clerestory monitor roof + ridge trusses + arched louver bays
       - Barn: articulated L-shaped timber-gabled barn with timber bracing + hayloft door + gable windows
       - LoD2 towers (22.9 m & 15.3 m): balconies, stairwell glazed bays, rooftop penthouse + mast
       - Apt813 / Blk754 / Blk749 / Mfg717 / KG234: building-handle windows, balconies, stairwells, flat roofs with HVAC
  3. Enriched 4-sided residential facades: windows with shutters/raffstores, framed glass, sills,
     entry doors with canopy, gable dormers & chimneys, and higher window coverage on rear faces.
  4. Dense Erlenloch valley mixed forest (~360 native tree_*_lod1.glb trees; previously 119) plus
     residential privet hedges & garden enclosure rows + street trees along every corridor.
  5. Continuous smooth guarded sidewalks along Wolfhager Strasse, Firnskuppenstrasse, Orchideenweg,
     Am Hilgenberg, Daspelstrasse, Adlerweg, Karl-Sommer-Strasse, Franzstrasse, Narzissenweg,
     Gladiolenweg, Obervellmarer Strasse, Fladigenfeld, Am Ziegenberg, Im Baumhof.
  6. "Schoenes am Wald" shopfront on Firnskuppenstr. 20 plus Freibad Harleshausen stop furniture,
     recycling banks, parking meters, StVO signs (Z205/Z274-30/Z350), post boxes, benches, planters.
"""
from __future__ import annotations

import math
import os
import random
import sys

try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
import kassel_builder_kit as kbk
if "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-094/build" not in sys.path:
    sys.path.insert(0, "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-094/build")
import ks094_c3_helpers as c3
import ks094_c4_helpers as c4
import ks094_c5_helpers as c5
import ks094_c6_helpers as c6

SECTOR_ID = "KS-094"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-094"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
    "PlasterTerracottaDE", "PlasterApricotDE", "PlasterCreamWarmDE",
    "SandstoneBuffDE", "ConcreteLightDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
SHUTTER_MATS = [
    "ShutterGreenDE", "ShutterBrownDE", "ShutterGreyDE",
    "ShutterSageDE", "ShutterBlueDE", "ShutterBurgundyDE", "ShutterCreamDE",
]


def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RoofMetalLightDE", (0.64, 0.66, 0.68), 0.55, 0.35, 0.30),
        ("RedSteelDE", (0.52, 0.16, 0.14), 0.52, 0.25, 0.35),
        ("RM_ZebraStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
        ("TimberDarkDE", (0.24, 0.16, 0.10), 0.82, 0.0, 0.18),
        ("TimberLightDE", (0.50, 0.37, 0.24), 0.82, 0.0, 0.18),
        ("RoofCopperPatinaDE", (0.28, 0.44, 0.38), 0.72, 0.25, 0.28),
        ("ShutterGreenDE", (0.16, 0.30, 0.20), 0.62, 0.05, 0.25),
        ("ShutterBrownDE", (0.30, 0.20, 0.13), 0.66, 0.05, 0.25),
        ("ShutterGreyDE", (0.40, 0.42, 0.44), 0.58, 0.10, 0.28),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    try:
        c3.register_c3_mats(scene)
    except Exception as _e:
        print("c3 mat warn:", _e)
    try:
        c4.register_c4_mats(scene)
    except Exception as _e:
        print("c4 mat warn:", _e)
    try:
        c5.register_c5_mats(scene)
    except Exception as _e:
        print("c5 mat warn:", _e)
    try:
        c6.register_c6_mats(scene)
    except Exception as _e:
        print("c6 mat warn:", _e)


# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _pt_clear_asphalt(scene, x, z, pad=0.65):
    if scene.is_asphalt(x, z):
        return False
    for r in (pad, pad * 0.55):
        for k in range(8):
            ang = k * math.pi / 4.0
            if scene.is_asphalt(x + r * math.cos(ang), z + r * math.sin(ang)):
                return False
    return True


def choose_poly(bld):
    """Select cleaned footprint polygon; fall back to hull_world when LoD2 polygon_world is an
    over-wide shared OSM polygon stacking duplicate small annex/shed footprints (Cycle 4)."""
    p = c4.clean_poly(bld.get("polygon_world") or [])
    h = c4.clean_poly(bld.get("hull_world") or [])
    am = float(bld.get("area_m2") or 0.0)
    if len(h) >= 4 and len(p) >= 4 and am >= 8.0:
        pa = c4.poly_area_2d(p)
        ha = c4.poly_area_2d(h)
        if pa > 1.30 * am and 0.65 * am <= ha <= 1.35 * am:
            return h
    return p


def safe_footprint(scene, pts, min_area=9.0, bbox=None):
    """Build oriented bounding rectangle strictly clear of GM_ASPHALT via kbk helper."""
    if len(pts) < 3:
        return None
    try:
        corners_raw, _ = kbk.oriented_rect_from_poly(pts)
    except Exception:
        return None
    bb = bbox if bbox is not None else [1500.0, 2600.0, -10700.0, -9550.0]
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bb, margin_m=0.8)
    if corners is None:
        return None
    if abs(poly_signed_area(corners)) < min_area:
        return None
    return corners


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_local_box(scene, wx, wy, wz, yaw, dx, dz, dy, mat, z_base=None):
    """Oriented box centered at (wx, wz), base at wy, size dx x dy(height) x dz."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    y0, y1 = wy, wy + dy
    lb = [scene.to_local(cx_, y0, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, y1, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_roof_prism_local(scene, wx, wy, wz, yaw, dx, dz, ridge_h, mat):
    """Add a gable roof prism (ridge along local X) sitting at eave height wy."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    def wpt(lx, ly, lz):
        return scene.to_local(wx + lx * ca - lz * sa, wy + ly, wz + lx * sa + lz * ca)
    c00 = wpt(-hx, 0, -hz); c10 = wpt(hx, 0, -hz)
    c11 = wpt(hx, 0, hz); c01 = wpt(-hx, 0, hz)
    r0 = wpt(-hx, ridge_h, 0); r1 = wpt(hx, ridge_h, 0)
    # Two slopes
    scene.mesh.add_quad_auto_uv(c00, c10, r1, r0, mat)
    scene.mesh.add_quad_auto_uv(c11, c01, r0, r1, mat)
    # Gable ends
    scene.mesh.add_tri_world(c01, c00, r0, mat)
    scene.mesh.add_tri_world(c10, c11, r1, mat)


def emit_wquad(scene, wpts, mat, nx_ref=None, nz_ref=None, force_up=False, uvs=None, smooth=False):
    """Emit a world-space quad with correct outward/upward winding and metric UVs."""
    lpts = [scene.to_local(*p) for p in wpts]
    if force_up:
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, smooth=smooth, force_up=True)
        return
    a, b, c, d = lpts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx_ref is not None and (cnx * nx_ref + cny * (-nz_ref)) < 0.0:
        lpts = [a, d, c, b]
    if uvs is not None:
        if lpts[0] is not a:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)
    else:
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, smooth=smooth)


def emit_wtri(scene, wpts, mat, nx_ref, nz_ref, uvs=None, smooth=False):
    """Emit a world-space triangle oriented toward world horizontal normal (nx_ref, nz_ref)."""
    lpts = [scene.to_local(*p) for p in wpts]
    a, b, c = lpts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if (cnx * nx_ref + cny * (-nz_ref)) < 0.0:
        lpts = [a, c, b]
        if uvs is not None:
            uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple",
                       with_sill=False, shutter_mat=None):
    """Lightweight 8-14 vert proud-framed window: frame backing quad + THA7 glass + optional mullion/shutters/sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # Cycle 5 guard: never project a window frame over live GM_ASPHALT (road_hits == 0)
    try:
        for _uu in (u0 - 0.16, u1 + 0.16):
            for _dd in (0.07, 0.17):
                if scene.is_asphalt(p0x + ux * _uu + nx * _dd, p0z + uz * _uu + nz * _dd):
                    return
    except Exception:
        pass

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Backing frame quad proud of wall (wide crisp white/dark surround, shallow depth to clear curbside asphalt)
    quad(u0 - 0.115, u1 + 0.115, y0 - 0.115, y1 + 0.115, 0.030, frame_mat)
    # Glass pane slightly proud of frame backing
    quad(u0, u1, y0, y1, 0.040, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style != "simple":
        quad(uc - 0.042, uc + 0.042, y0, y1, 0.048, frame_mat)
    if style == "shuttered" and shutter_mat:
        sw = min(ww * 0.44, 0.50)
        quad(u0 - sw - 0.022, u0 - 0.022, y0, y1, 0.036, shutter_mat)
        quad(u1 + 0.022, u1 + sw + 0.022, y0, y1, 0.036, shutter_mat)
    if with_sill:
        quad(u0 - 0.125, u1 + 0.125, y0 - 0.135, y0 - 0.065, 0.085, frame_mat)


def add_light_windows(scene, bh, edge_indices, floors, bays_map, frame_mat="WhiteFrameDE",
                      style_main="casement", detailed_main=True):
    """Emit lightweight direct windows on given BuildingHandle faces (no mapkit heavy window grids)."""
    for ei in edge_indices:
        fk = str(ei)
        if fk not in bh.faces:
            continue
        fr = bh.faces[fk]
        L = fr["L"]
        if L < 3.6:
            continue
        nb = bays_map.get(ei, max(1, int(round((L - 2.0) / 3.3))))
        u_off = min(1.1, L * 0.12)
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = usable / float(nb)
        ww = min(1.42, bay_w * 0.48)
        fl_h = (bh.eave_y - bh.plinth_top_y) / max(1, floors)
        wh = min(1.48, fl_h - 0.95)
        if wh < 0.7:
            continue
        for fl in range(floors):
            fl_y0 = bh.plinth_top_y + fl * fl_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > bh.eave_y - 0.18:
                wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
            for b in range(nb):
                uc = u_off + bay_w * (b + 0.5)
                if ei == 0 and detailed_main:
                    add_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                    style=style_main if fl > 0 else "casement",
                                    with_sill=(fl == 0), shutter_mat="ShutterGreenDE" if style_main == "shuttered" else None)
                else:
                    add_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                       style="casement" if fl == 0 else "simple",
                                       with_sill=(fl == 0 and ei == 1))


def add_light_balconies(scene, fr, fracs, floor_ys, depth=1.15, width=1.85, concrete_mat="concrete_conc"):
    """Lightweight oriented balcony slabs + steel railings across multiple floors."""
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    L_m = fr["L"]
    for yb in floor_ys:
        for frac in fracs:
            uc = L_m * frac
            wx_b = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * (depth * 0.5)
            wz_b = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * (depth * 0.5)
            add_local_box(scene, wx_b, yb - 0.09, wz_b, yaw_f, width, depth, 0.14, concrete_mat)
            wx_r = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * depth
            wz_r = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * depth
            # U-shaped railing: front bar + two side bars
            add_local_box(scene, wx_r, yb + 0.05, wz_r, yaw_f, width, 0.055, 0.05, "GalvSteelDE")
            add_local_box(scene, wx_r, yb + 0.82, wz_r, yaw_f, width, 0.055, 0.06, "GalvSteelDE")
            # vertical posts
            for sx in (-width * 0.46, 0.0, width * 0.46):
                px = wx_r + math.cos(yaw_f) * sx
                pz = wz_r + math.sin(yaw_f) * sx
                add_local_box(scene, px, yb + 0.14, pz, yaw_f, 0.06, 0.06, 0.78, "GalvSteelDE")


def add_light_stairwell(scene, fr, uc, width, y0, y1, floors, frame_mat="WhiteFrameDE"):
    """Lightweight protruding glazed stairwell bay: dark frame + full-height glass + floor slats."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    u0, u1 = uc - width * 0.5, uc + width * 0.5
    # Full-height frosted/reflective glass bay slightly proud of wall
    quad(u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.96))
    # Side jambs & top/bottom frame bars
    quad(u0 - 0.10, u0, y0, y1, 0.085, frame_mat)
    quad(u1, u1 + 0.10, y0, y1, 0.085, frame_mat)
    quad(u0 - 0.10, u1 + 0.10, y1, y1 + 0.12, 0.09, frame_mat)
    quad(u0 - 0.10, u1 + 0.10, y0 - 0.10, y0, 0.09, frame_mat)
    # Central vertical mullion & horizontal floor transoms
    quad(uc - 0.035, uc + 0.035, y0, y1, 0.08, frame_mat)
    fl_h = (y1 - y0) / max(1, floors)
    for fl in range(1, floors):
        yf = y0 + fl * fl_h
        quad(u0, u1, yf - 0.05, yf + 0.05, 0.082, frame_mat)


def add_cone_roof(scene, cx, y_eave, cz, radius, height, mat, segs=16, overhang=0.45, cap_oculus=0.65):
    """Multi-segment conical roof with overhang and finial oculus."""
    r_top = max(0.28, cap_oculus)
    y_tip = y_eave + height
    apex = scene.to_local(cx, y_tip, cz)
    ring = []
    r_in = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        px = cx + (radius + overhang) * math.cos(ang)
        pz = cz + (radius + overhang) * math.sin(ang)
        ring.append(scene.to_local(px, y_eave, pz))
        r_in.append(scene.to_local(cx + radius * math.cos(ang), y_eave, cz + radius * math.sin(ang)))
    for i in range(segs):
        j = (i + 1) % segs
        p0, p1 = ring[i], ring[j]
        # Orientation: compute cross and check upward/radial outward (use z-up radial)
        a0 = scene.mesh.add_vert(*p0)
        a1 = scene.mesh.add_vert(*p1)
        at = scene.mesh.add_vert(*apex)
        e1 = (p0[0] - p1[0], p0[1] - p1[1], p0[2] - p1[2])  # p0 - p1
        e2 = (apex[0] - p1[0], apex[1] - p1[1], apex[2] - p1[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        # radial outward direction in local: (cos(ang_mid), -sin(ang_mid))
        ang_m = 2.0 * math.pi * (i + 0.5) / segs
        out_x, out_y = math.cos(ang_m), -math.sin(ang_m)
        if cnx * out_x + cny * out_y >= 0.0:
            idx = (a0, a1, at)
            u0 = i * 0.45; u1 = (i + 1) * 0.45
        else:
            idx = (a1, a0, at)
            u0 = (i + 1) * 0.45; u1 = i * 0.45
        scene.mesh.add_face(idx, mat, uvs=[(u0, 0.0), (u1, 0.0), ((u0 + u1) * 0.5, height * 0.42)], smooth=True)
        # soffit underside
        b0 = scene.mesh.add_vert(*r_in[i])
        b1 = scene.mesh.add_vert(*r_in[j])
        scene.mesh.add_face((b1, b0, a1, a0), "plinth_dark_de", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # crown oculus ring + tall finial spire
    y_crown = y_tip + 0.12
    scene.mesh.add_cylinder_world(apex[0], apex[1], apex[2] - 0.05, y_crown - scene.anchor_y, r_top, "GalvSteelDE", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(apex[0], apex[1], y_crown - scene.anchor_y, y_tip + 2.3 - scene.anchor_y, 0.07, "GalvSteelDE", segs=6, cap_top=True)


def add_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple",
                    with_sill=False, shutter_mat=None):
    """Detailed 3D proud-framed German window with glass, frame, optional mullion/raffstore/shutters/sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # Cycle 5 guard: never project a window frame/shutter over live GM_ASPHALT (road_hits == 0)
    try:
        _sw = min(ww * 0.44, 0.50) + 0.08 if style == "shuttered" else 0.16
        for _uu in (u0 - _sw, u1 + _sw):
            for _dd in (0.09, 0.19):
                if scene.is_asphalt(p0x + ux * _uu + nx * _dd, p0z + uz * _uu + nz * _dd):
                    return
    except Exception:
        pass

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Glass pane slightly behind outer frame face
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    fw = 0.09
    fd = 0.08
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        quad(um - 0.036, um + 0.036, y0 + fw, y1 - fw, 0.068, frame_mat)
    if style == "shuttered" and shutter_mat:
        sw = min(ww * 0.42, 0.48)
        # Left & right louvered shutters slightly proud of wall
        quad(u0 - sw - 0.02, u0 - 0.02, y0, y1, 0.055, shutter_mat)
        quad(u1 + 0.02, u1 + sw + 0.02, y0, y1, 0.055, shutter_mat)
    if style in ("raffstore", "casement"):
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.048, "RedSteelDE")
    if with_sill:
        quad(u0 - 0.08, u1 + 0.08, y0 - 0.11, y0 - 0.055, 0.135, frame_mat)


def add_dormer(scene, fr, uc, y_eave, roof_h, fr_height, frame_mat):
    """Crisp gable front-dormer with cheek walls, pitched cap and glass window on a pitched roof."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    def wpt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    dw, dd, dh = 1.65, 1.55, min(1.25, roof_h * 0.58)

    def q(a, b):
        la = scene.to_local(*wpt(b[0][0], b[0][1], b[0][2], ))
        lb = scene.to_local(*wpt(b[1][0], b[1][1], b[1][2]))
        lc = scene.to_local(*wpt(b[2][0], b[2][1], b[2][2]))
        ld = scene.to_local(*wpt(b[3][0], b[3][1], b[3][2]))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, "plaster_cream_de", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # front cheek wall from roof intersection up
    yb = y_eave + 0.15
    yt = y_eave + dh
    dw2 = dw * 0.5
    # front wall quad
    la = scene.to_local(*wpt(uc - dw2, yb, 0.35))
    lb = scene.to_local(*wpt(uc + dw2, yb, 0.35))
    lc = scene.to_local(*wpt(uc + dw2, yt, 0.35))
    ld = scene.to_local(*wpt(uc - dw2, yt, 0.35))
    idxs = [scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
    scene.mesh.add_face(idxs, "plaster_cream_de", uvs=[(0, 0), (1.5, 0), (1.5, 1), (0, 1)])
    # dormer roof mini-slopes (ridge along outward normal)
    r0 = scene.to_local(*wpt(uc - dw2 - 0.1, yt + 0.15, 0.35))
    r1 = scene.to_local(*wpt(uc + dw2 + 0.1, yt + 0.15, 0.35))
    r_back = scene.to_local(*wpt(uc, yt + 0.15, 1.85))
    c_l = scene.to_local(*wpt(uc - dw2 - 0.25, yt - 0.25, 0.20))
    c_r = scene.to_local(*wpt(uc + dw2 + 0.25, yt - 0.25, 0.20))
    c_bl = scene.to_local(*wpt(uc - dw2 - 0.25, yt - 0.25, 2.3))
    c_br = scene.to_local(*wpt(uc + dw2 + 0.25, yt - 0.25, 2.3))
    scene.mesh.add_quad_auto_uv(c_bl, r0, r_back, c_l, "roof_clay_de")
    scene.mesh.add_quad_auto_uv(c_r, r_back, r1, c_br, "roof_clay_de")
    # dormer glazing
    ww, wh = 0.78, 0.78
    wy0 = yb + (yt - yb - wh) * 0.36
    add_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement", with_sill=True)


# ---------------------------------------------------------------------------
# Building builder
# ---------------------------------------------------------------------------

def build_lod2_building(scene, bld, idx, block_id, bbox=None):
    """Detailed 4-sided mapkit building matched to LoD2 height + OSM metadata."""
    poly = choose_poly(bld) or bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=9.0, bbox=bbox)
    if fp is None:
        # Cycle 4: recover small/awkward LoD2 footprints with tighter pad & shift search
        fp = c4.safe_single_footprint_c4(scene, poly, min_area=9.0, bbox=bbox, pad=0.42)
    if fp is None:
        poly_raw = bld.get("polygon_world") or bld.get("hull_world") or []
        fp = safe_footprint(scene, poly_raw, min_area=9.0, bbox=bbox)
        if fp is None:
            fp = c4.safe_single_footprint_c4(scene, poly_raw, min_area=9.0, bbox=bbox, pad=0.42)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    area = abs(poly_signed_area(fp))
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    shop_name = bld.get("shop_name") or ""
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bid = bld.get("id") or ""
    nl = name.lower()

    # Landmark & typology tailored materials/roofs for KS-094
    if "heilhaus" in nl:
        wall_mat = "plaster_cream_de"
        roof = "hip"
        roof_mat = "roof_clay_de"
    elif btype == "riding_hall" or bid == "way/244094346":
        wall_mat = "brick_sand_de"
        roof = "gable"
        roof_mat = "roof_metal_de"
    elif btype == "barn" or bid == "way/119560255":
        wall_mat = "TimberDarkDE"
        roof = "gable"
        roof_mat = "roof_clay_de"
    elif btype == "kindergarten":
        wall_mat = "plaster_cream_de"
        roof = "gable"
        roof_mat = "roof_clay_de"
    elif btype in ("manufacture", "industrial"):
        wall_mat = "ConcreteLightDE" if idx % 2 == 0 else "PlasterSandDE"
        roof = "gable" if "gable" in rshape else "flat"
        roof_mat = "RoofMetalLightDE" if roof == "flat" else "roof_clay_de"
    elif area >= 600.0:
        wall_mat = ["brick_sand_de", "plaster_warm_de", "PlasterOchreDE", "ConcreteLightDE"][idx % 4]
        roof = "flat" if ("flat" in rshape or area > 900.0) else "gable"
        roof_mat = "roof_metal_de" if roof == "flat" else ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
    elif btype == "apartments" or h_total >= 12.5:
        wall_mat = ["plaster_warm_de", "plaster_cream_de", "PlasterApricotDE", "PlasterOchreDE"][idx % 4]
        if "flat" in rshape or h_total >= 16.0:
            roof = "flat"
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_metal_de"
        elif "hip" in rshape:
            roof = "hip"
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
        else:
            roof = "gable"
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
    elif btype in ("garage", "garages", "carport", "shed", "greenhouse"):
        wall_mat = "PlasterPeachDE"
        roof = "flat"
        roof_mat = "roof_metal_de"
    else:
        # Harleshausen / Jungfernkopf detached & semi-detached homes (warm Hessian plaster/brick palette)
        if "brick" in (bld.get("building_material") or "") or "red" in bcol:
            wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
        elif "grey" in bcol or "gray" in bcol:
            wall_mat = "PlasterCreamWarmDE" if idx % 2 == 0 else "PlasterSandDE"
        else:
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterCreamWarmDE", "PlasterSandDE",
                        "PlasterOchreDE", "brick_sand_de", "PlasterSageDE", "PlasterTerracottaDE",
                        "PlasterRoseDE", "PlasterApricotDE", "PlasterPeachDE", "plaster_cream_de"][idx % 12]
        if "hip" in rshape or "half-hipped" in rshape:
            roof = "hip"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "black" in rcol) else "roof_clay_de"
        elif "flat" in rshape or "saltbox" in rshape or "gambrel" in rshape:
            roof = "flat" if "flat" in rshape else "gable"
            roof_mat = "roof_metal_de" if roof == "flat" else "roof_clay_de"
        elif btype in ("detached", "house", "semidetached_house", "terrace", "residential"):
            roof = "hip" if (idx % 6 == 0) else "gable"
            roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
        else:
            roof = "gable" if idx % 5 != 0 else "hip"
            roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    # Floor / height calibration
    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.2, max(1.5, min(16.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    bld_h = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    has_shop = bool(shop_name) and edge_lens[0][1] >= 8.0
    if has_shop:
        sn = shop_name[:20]
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.4, floor_h * 1.05), sign_text=sn,
                awning_color=(28, 68, 128), frame_mat="DarkMetalFrameDE", margin_ratio=0.07,
            )
        except Exception:
            has_shop = False

    # Cycle 2: ALL 4 faces get framed windows. Main face gets detailed frames + shutters/raffstore + sills;
    # secondary/rear faces get compact frames + glass (crisp at street distance, light on verts).
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    shutter_mat = SHUTTER_MATS[idx % len(SHUTTER_MATS)]
    is_small = area < 420.0
    is_tiny = area < 32.0 or btype in ("garage", "garages", "carport", "shed")
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.0:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        if is_tiny and len(edge_lens) > 2 and not is_main and L < 5.5:
            continue
        u_off = 0.82 if is_small else 1.0
        usable = max(1.0, L - 2.0 * u_off)
        if area >= 1500.0:
            bay_w = 9.5 if is_main else 10.5
            max_b = 4
        elif area >= 500.0:
            bay_w = 7.4 if is_main else 8.2
            max_b = 3
        else:
            bay_w = 5.4 if is_main else 6.2
            max_b = 3 if (is_main or is_second) else 2
        nb = max(1, min(max_b, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        fl_end = min(floors, 5) if area >= 500.0 else floors
        if is_tiny and not is_main:
            fl_end = min(floors, 1)
        if fl_end <= start_fl:
            continue
        ww = min(1.36 if is_main else 1.22, bay_w * 0.46)
        wh = min(1.38, floor_h - 1.02)
        if wh < 0.72:
            continue
        wy_base = 0.84
        if is_main:
            wstyle = "shuttered" if (is_small and idx % 2 == 0 and nb <= 3) else ("raffstore" if idx % 3 == 0 else "casement")
        elif is_second:
            wstyle = "casement" if idx % 2 == 0 else "simple"
        else:
            wstyle = "simple"
        for fl in range(start_fl, fl_end):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_h.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.32, bld_h.eave_y - 0.20 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if is_main and fl == start_fl:
                    add_fast_window(
                        scene, fr, uc, wy0, ww, wh, frame_mat,
                        style=wstyle,
                        with_sill=True,
                        shutter_mat=shutter_mat if wstyle == "shuttered" else None,
                    )
                elif is_main:
                    add_compact_window(
                        scene, fr, uc, wy0, ww, wh, frame_mat,
                        style="casement", with_sill=True,
                    )
                else:
                    add_compact_window(
                        scene, fr, uc, wy0, ww, wh, frame_mat,
                        style="casement" if fl == 0 else "simple",
                        with_sill=(fl == 0),
                        shutter_mat=None,
                    )

    # Entry door with frame + canopy on secondary facade for medium/large residential houses
    if (not has_shop) and floors >= 2 and len(edge_lens) > 1 and edge_lens[1][1] >= 7.5 and area >= 75.0 and area < 1400.0:
        try:
            fr_d = bld_h.faces[str(second_edge)]
            uc = fr_d["L"] * 0.5
            d0, d1 = uc - 0.55, uc + 0.55
            yd0, yd1 = bld_h.plinth_top_y, bld_h.plinth_top_y + 2.16
            p0x, p0z = fr_d["p0"]
            ux, uz, nx, nz = fr_d["ux"], fr_d["uz"], fr_d["nx"], fr_d["nz"]

            def _dq(u_a, y_a, u_b, y_b, d=0.05, mat="DarkMetalFrameDE"):
                la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
                lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
                lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
                ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
                idxs = [scene.mesh.add_vert(*p) for p in pts]
                scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            _dq(d0 - 0.10, yd0, d1 + 0.10, yd1 + 0.12, 0.04, "WhiteFrameDE")
            _dq(d0, yd0, d1, yd1, 0.058, "DarkMetalFrameDE")
            # Compact flat canopy over door
            if idx % 2 == 0:
                ca_x = p0x + ux * uc + nx * 0.48
                ca_z = p0z + uz * uc + nz * 0.48
                add_local_box(scene, ca_x, yd1 + 0.20, ca_z, math.atan2(uz, ux), 1.55, 0.96, 0.11, "plinth_dark_de")
        except Exception:
            pass

    # Balconies or stairwell glazing on multi-family apartments
    if floors >= 3 and area >= 200 and btype in ("apartments", "residential", "yes") and idx % 3 == 0:
        try:
            fr_m = bld_h.faces[str(main_edge)]
            yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
            L_m = fr_m["L"]
            if idx % 2 == 0:
                # Lightweight glazed stairwell bay on main face
                add_light_stairwell(scene, fr_m, L_m * 0.5, 2.3, bld_h.plinth_top_y, bld_h.eave_y, max(2, floors))
            else:
                bays = [0.30, 0.70]
                for fl in range(1, min(floors, 5)):
                    wy_b = bld_h.plinth_top_y + fl * floor_h
                    for frac in bays:
                        uc = L_m * frac
                        wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.55
                        wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.55
                        add_local_box(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 1.85, 1.05, 0.15, "concrete_conc")
                        wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.0
                        wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.0
                        add_local_box(scene, wx_r, wy_b + 0.08, wz_r, yaw_f, 1.85, 0.06, 0.82, "GalvSteelDE")
        except Exception:
            pass

    # Roof clutter: HVAC / solar units on flat roofs; roof dormers & chimneys on pitched houses
    roof_top = bld_h.eave_y + (0.55 if roof == "flat" else max(0.8, roof_add))
    if roof == "flat":
        if area > 180 and idx % 2 == 0 and not scene.is_asphalt(cx, cz):
            add_world_box(scene, cx - 1.5, roof_top, cz - 1.1, cx + 1.5, roof_top + 1.45, cz + 1.1, "plaster_grey_de")
        if area > 350 and idx % 3 == 0 and not scene.is_asphalt(cx, cz):
            add_world_box(scene, cx + 2.4, roof_top, cz - 0.8, cx + 4.6, roof_top + 0.16, cz + 1.6, "GalvSteelDE")
    elif roof in ("gable", "hip") and area < 1400.0 and n_edges == 4 and not scene.is_asphalt(cx, cz):
        if idx % 2 == 0:
            add_world_box(scene, cx - 0.32, bld_h.eave_y + roof_add * 0.18, cz - 0.32,
                          cx + 0.32, bld_h.eave_y + roof_add + 0.68, cz + 0.32, "brick_red_de")
        # Dormer on main roof face for medium/large houses (every 3rd building)
        if roof == "gable" and idx % 3 == 0 and edge_lens[0][1] >= 8.5 and floors <= 4:
            try:
                fr_m = bld_h.faces[str(main_edge)]
                r_h = getattr(bld_h, "roof_h", roof_add)
                add_dormer(scene, fr_m, fr_m["L"] * 0.5, bld_h.eave_y, r_h, fr_m["L"], frame_mat)
            except Exception:
                pass
    # Cycle 4: flush Velux-style roof skylights & tilted dark-blue solar PV arrays strictly on
    # true south/SE/SW roof faces (nz >= 0.62; no north-facing solar), non-north skylights.
    if roof in ("gable", "hip") and n_edges == 4 and bld_h.plinth_top_y < bld_h.eave_y:
        try:
            c4.add_roof_skylights_and_solar_v2(scene, bld_h, idx, area, roof, n_edges)
        except Exception:
            pass
    return bld_h


# ---------------------------------------------------------------------------
# Cycle 4: True multi-wing / L-shape OSM footprints + retail upgrade + parked cars
# ---------------------------------------------------------------------------

# Selected concave / L-shaped / stepped footprints (and key street-front retail buildings) from OSM/LoD2.
MULTI_WING_IDS = {
    # e1
    "way/227391386", "Building_DEHE06180000yyjj", "Building_DEHE06180000yyhH", "way/226130880",
    "way/371810459", "Building_DEHE06180000yyrA", "Building_DEHE061800015g06", "Building_DEHE06180000yyiK",
    # e2n
    "way/233592095", "Building_DEHE06180000yyhw", "Building_DEHE06180000yyil", "way/226443478",
    "Building_DEHE06180001akbM",
    # e2s (tight budget: 1)
    "way/226836009",
    # e3n
    "way/233594017", "way/226625503", "way/233594004", "way/233594020",
    "way/233593999", "way/233594016",
    # e3s
    "way/244094339", "way/244094345", "way/303230985",
    # w1 / w1b / w2a / w2b
    "way/119560254", "way/55459719", "way/140159220", "way/59738859", "way/69972573",
    "way/188880281",
    # w3 (keep tight budget: 4 main ones)
    "way/203122054", "way/375722795", "way/203122051", "way/375722421", "way/308444323",
    # w3b
    "way/233593997", "way/190902637", "way/233594009", "way/233594007", "way/233593998",
}

# Retail / shopfront upgrades keyed by building id -> (face_idx, sign_text, awning_mat, blade_text, shutters)
RETAIL_SPECS = {
    # w3 Daspelstrasse (budget tight: two shopfronts on Daspel street)
    "way/141191206": (0, "CAFE DASPELBLICK", "AwningRedDE", "CAFE", ["ShutterCreamDE", "ShutterBurgundyDE"]),
    "way/308445878": (0, "BISTRO AM WEG", "AwningGreenDE", "BISTRO", ["ShutterGreenDE", "ShutterSageDE"]),
    # w3b Firnskuppenstrasse / Daspel
    "way/190902637": (3, "FRISEUR FIRNSKUPPE", "AwningTealDE", "FRISEUR", ["ShutterGreyDE", "ShutterBlueDE"]),
    "way/141191204": (1, "ATELIER DASPEL", "AwningCreamDE", "ATELIER", ["ShutterCreamDE", "ShutterBrownDE"]),
    # w2b Wolfhager Strasse
    "way/140398960": (1, "CAFE AM BAD", "AwningGreenDE", "CAFE", ["ShutterGreenDE", "ShutterCreamDE"]),
    "way/140260745": (3, "IMBISS WOLFHAGER", "AwningOrangeDE", "IMBISS", ["ShutterBrownDE", "ShutterCreamDE"]),
    "way/140398963": (2, "GETRAENKEMARKT", "AwningBlueDE", "MARKT", ["ShutterBlueDE", "ShutterCreamDE"]),
    # w2a Wolfhager Strasse
    "way/514044074": (1, "BLUMEN HARLESHAUSEN", "AwningGreenDE", "BLUMEN", ["ShutterSageDE", "ShutterCreamDE"]),
    # e3n Firnskuppenstrasse
    "way/139003712": (0, "GALERIE FIRNSKUPPE", "AwningCreamDE", "GALERIE", ["ShutterCreamDE", "ShutterBrownDE"]),
    "way/233594017": (3, "BISTRO LILIE", "AwningRedDE", "BISTRO", ["ShutterBurgundyDE", "ShutterCreamDE"]),
    "way/303216507": (0, "GARTENBEDARF", "AwningGreenDE", "GARTEN", ["ShutterGreenDE", "ShutterSageDE"]),
    # e3s Obervellmarer Strasse
    "way/226130884": (2, "RESTAURANT OBERVELLMARER", "AwningRedDE", "RESTAURANT", ["ShutterBurgundyDE", "ShutterCreamDE"]),
    # e2s Firnskuppenstrasse (near Cafe Firnskuppe)
    "way/308447017": (1, "BLUMENWERK HARLESHAUSEN", "AwningCreamDE", "BLUMEN", ["ShutterSageDE", "ShutterCreamDE"]),
}

# Parked-car street pockets (block -> list of (wx, wz, heading_deg, style, rgb_tuple))
# Found with strict off-asphalt / <=5.5cm ground spread / ~1m building clearance scan.
PARKED_CARS = {
    "w3": [(2145.01, -9591.74, 43.4, "sedan", (168, 172, 176)),
           (2108.71, -9639.14, 123.0, "wagon", (124, 36, 32))],
    "w3b": [(2233.16, -9763.89, 151.2, "sedan", (176, 178, 180)),
            (2235.88, -9748.02, 151.2, "sedan", (142, 44, 38)),
            (2237.7, -9658.4, -40.1, "sedan", (72, 84, 98))],
    "w2a": [(1898.26, -9769.63, 254.8, "wagon", (190, 190, 186)),
            (1905.2, -9767.75, 254.8, "sedan", (72, 84, 98)),
            (1910.1, -9793.1, 120.2, "sedan", (156, 160, 164))],
    "w2b": [(1968.77, -9594.4, 136.7, "sedan", (170, 174, 178)),
            (2046.12, -9621.14, 6.0, "wagon", (96, 42, 36)),
            (2030.2, -9642.0, 100.7, "sedan", (188, 186, 182))],
    "w1": [(1701.92, -9602.87, -84.5, "sedan", (182, 184, 186)),
           (1702.6, -9595.82, -84.5, "wagon", (56, 74, 96))],
    "w1b": [(1821.65, -9700.46, 13.7, "sedan", (160, 162, 166)),
            (1854.05, -9782.52, 252.6, "sedan", (178, 176, 170))],
    "e1": [(2502.28, -10100.38, 181.4, "sedan", (166, 168, 172)),
           (2589.4, -10214.0, 103.3, "wagon", (64, 78, 96))],
    "e2n": [(2593.0, -10007.03, -123.9, "wagon", (92, 104, 118)),
            (2590.83, -9946.73, 167.3, "sedan", (174, 176, 178))],
    "e2s": [(2355.23, -9847.64, 231.5, "sedan", (188, 186, 180)),
            (2387.47, -9818.83, 138.2, "wagon", (132, 42, 36))],
    "e3n": [(2457.74, -9761.49, 231.7, "sedan", (172, 174, 176))],
    "e3s": [(2520.86, -9583.62, 176.4, "sedan", (176, 178, 180)),
            (2563.0, -9661.0, 129.1, "sedan", (162, 164, 168))],
}

# Style/roof palette selection shared by single-wing, multi-wing and retail builders.
def pick_building_style(bld, idx, area):
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bid = bld.get("id") or ""
    nl = name.lower()
    if "heilhaus" in nl:
        wall_mat, roof, roof_mat = "plaster_cream_de", "hip", "roof_clay_de"
    elif btype == "riding_hall" or bid == "way/244094346":
        wall_mat, roof, roof_mat = "brick_sand_de", "gable", "roof_metal_de"
    elif btype == "barn" or bid == "way/119560255":
        wall_mat, roof, roof_mat = "TimberDarkDE", "gable", "roof_clay_de"
    elif btype == "kindergarten":
        wall_mat, roof, roof_mat = "plaster_cream_de", "gable", "roof_clay_de"
    elif btype in ("manufacture", "industrial"):
        wall_mat = "ConcreteLightDE" if idx % 2 == 0 else "plaster_grey_de"
        roof = "gable" if "gable" in rshape else "flat"
        roof_mat = "RoofMetalLightDE" if roof == "flat" else "roof_clay_de"
    elif area >= 600.0:
        wall_mat = ["plaster_grey_de", "brick_sand_de", "plaster_warm_de", "ConcreteLightDE"][idx % 4]
        roof = "flat" if ("flat" in rshape or area > 900.0) else "gable"
        roof_mat = "roof_metal_de" if roof == "flat" else ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
    elif btype == "apartments" or h_total >= 12.5:
        wall_mat = ["plaster_warm_de", "plaster_cream_de", "plaster_grey_de", "PlasterOchreDE"][idx % 4]
        if "flat" in rshape or h_total >= 16.0:
            roof, roof_mat = "flat", ("roof_slate_de" if idx % 2 == 0 else "roof_metal_de")
        elif "hip" in rshape:
            roof, roof_mat = "hip", ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
        else:
            roof, roof_mat = "gable", ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
    elif btype in ("garage", "garages", "carport", "shed", "greenhouse"):
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    else:
        if "brick" in (bld.get("building_material") or "") or "red" in bcol:
            wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
        elif "grey" in bcol or "gray" in bcol:
            wall_mat = "plaster_grey_de"
        else:
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterCreamWarmDE", "plaster_grey_de",
                        "PlasterOchreDE", "brick_sand_de", "PlasterSageDE", "PlasterTerracottaDE",
                        "PlasterRoseDE", "PlasterApricotDE", "PlasterSlateBlueDE", "plaster_cream_de"][idx % 12]
        if "hip" in rshape or "half-hipped" in rshape:
            roof = "hip"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "black" in rcol) else "roof_clay_de"
        elif "flat" in rshape or "saltbox" in rshape or "gambrel" in rshape:
            roof = "flat" if "flat" in rshape else "gable"
            roof_mat = "roof_metal_de" if roof == "flat" else "roof_clay_de"
        elif btype in ("detached", "house", "semidetached_house", "terrace", "residential"):
            roof = "hip" if (idx % 6 == 0) else "gable"
            roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
        else:
            roof = "gable" if idx % 5 != 0 else "hip"
            roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"
    return wall_mat, roof, roof_mat


def _wing_inside_frac(wing, poly):
    xs = [p[0] for p in wing]
    zs = [p[1] for p in wing]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    tot = 0
    ins = 0
    for ix in range(7):
        for iz in range(7):
            x = x0 + (x1 - x0) * (ix + 0.5) / 7.0
            z = z0 + (z1 - z0) * (iz + 0.5) / 7.0
            if c4.point_in_poly(x, z, wing):
                tot += 1
                if c4.point_in_poly(x, z, poly):
                    ins += 1
    return (ins / float(tot)) if tot else 0.0


def build_multiwing_building_c4(scene, bld, idx, block_id, bbox=None):
    """Cycle 4: decompose complex concave/L/U-shaped OSM/LoD2 footprints into 2-3 true wing volumes
    with per-wing floors, pitched/flat roofs, 4-sided windows, chimneys/dormers and south-only PV.
    Falls back to the single OBB builder if decomposition is not clean enough."""
    pts = choose_poly(bld)
    if len(pts) < 5 or not c4.is_concave(pts):
        return None
    pa = c4.poly_area_2d(pts)
    if pa < 100.0:
        return None
    rects = c4.decompose_poly_wings(pts, max_wings=3)
    if len(rects) < 2:
        return None
    wings = []
    cover = 0.0
    for q in rects:
        sq = c4.safe_wing_shrink(scene, q, min_area=18.0, pad=0.36)
        if sq is None:
            continue
        if _wing_inside_frac(sq, pts) < 0.86:
            continue
        wings.append(sq)
        cover += c4.poly_area_2d(sq)
    if len(wings) < 2:
        return None
    cov = cover / max(pa, 1.0)
    if cov < 0.75 or cov > 1.10:
        return None

    # Ensure primary wing = largest area (index 0 gets detailed windows & dormer)
    wings.sort(key=lambda w: -c4.poly_area_2d(w))
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    btype = (bld.get("building_type") or "").lower()
    wall_main, roof_main, rmat_main = pick_building_style(bld, idx, pa)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    shutter_mat = SHUTTER_MATS[idx % len(SHUTTER_MATS)]
    h0 = 0.0
    for wi, sq in enumerate(wings):
        area_w = c4.poly_area_2d(sq)
        wall_w, roof_w, rmat_w = wall_main, roof_main, rmat_main
        if wi > 0:
            # Secondary wings: lower/equal wing with clay/slate roof variation; flat annexes stay flat
            if roof_w == "flat":
                rmat_w = "roof_metal_de"
            elif btype not in ("apartments", "industrial", "manufacture"):
                roof_w = "gable" if c4.poly_area_2d(sq) >= 38.0 else "hip"
                rmat_w = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"
            wall_w = wall_main
        hw = h_total * (1.0 if wi == 0 else (0.88 if btype in ("apartments", "industrial", "manufacture") else 0.92))
        hw = max(3.4, hw)
        if roof_w == "flat":
            roof_add = 0.55
            floor_h = 3.25 if hw > 15 else 3.0
            floors = max(1, min(11, int(round((hw - 0.65 - roof_add) / floor_h))))
            floor_h = max(2.7, (hw - 0.65 - roof_add) / floors)
        else:
            roof_add = min(3.2, max(1.5, min(16.0, area_w / 16.0) * 0.30))
            floor_h = 3.0 if hw > 8 else 2.85
            floors = max(1, min(8, int(round((hw - 0.65 - roof_add) / floor_h))))
            floor_h = max(2.6, (hw - 0.65 - roof_add) / floors)
        try:
            bh = scene.add_building(
                footprint_xz=sq,
                floors=floors,
                floor_h=round(floor_h, 3),
                roof=roof_w,
                roof_mat=rmat_w,
                wall_mat=wall_w,
                plinth_h=0.65,
                mask=False,
                collider=True,
                name=f"{block_id}_b{idx:03d}_w{wi}",
            )
        except Exception as e:
            print(f"[warn] multiwing wing fail {bld.get('id')} w{wi}: {e}")
            continue
        if wi == 0:
            h0 = bh

        # Windows on all 4 faces of every wing (lightweight; main wing gets detailed casement frames on main edge)
        edges = []
        for ei in range(bh.n_edges):
            L = bh.faces[str(ei)]["L"]
            if L >= 3.4:
                edges.append(ei)
        bays = {}
        for ei in edges:
            L = bh.faces[str(ei)]["L"]
            nb = max(1, min(3 if (wi == 0 and ei == 0) else 2, int(round((L - 1.8) / 3.3))))
            bays[ei] = nb
        if edges:
            add_light_windows(scene, bh, edges, bh.floors, bays, frame_mat=frame_mat,
                              style_main="shuttered" if (idx % 2 == 0) else "casement",
                              detailed_main=(wi == 0))
            bh.flush_faces()

        # Chimney / dormer on primary pitched wing
        cx_w = sum(p[0] for p in sq) / 4.0
        cz_w = sum(p[1] for p in sq) / 4.0
        if roof_w in ("gable", "hip") and bh.n_edges == 4:
            if wi == 0 and idx % 2 == 0:
                add_world_box(scene, cx_w - 0.30, bh.eave_y + roof_add * 0.16, cz_w - 0.30,
                              cx_w + 0.30, bh.eave_y + roof_add + 0.66, cz_w + 0.30, "brick_red_de")
            if wi == 0 and roof_w == "gable" and idx % 3 == 0 and bh.faces["0"]["L"] >= 8.5 and floors <= 4:
                try:
                    fr_d = bh.faces["0"]
                    add_dormer(scene, fr_d, fr_d["L"] * 0.5, bh.eave_y, getattr(bh, "roof_h", roof_add), fr_d["L"], frame_mat)
                except Exception:
                    pass
            try:
                c4.add_roof_skylights_and_solar_v2(scene, bh, idx + wi, area_w, roof_w, bh.n_edges,
                                                    allow_solar=(wi == 0), allow_skylight=(wi == 0 or area_w >= 55.0))
            except Exception:
                pass
        elif roof_w == "flat" and area_w > 90.0 and wi == 0 and not scene.is_asphalt(cx_w, cz_w):
            add_world_box(scene, cx_w - 1.1, bh.eave_y + 0.55, cz_w - 0.8,
                          cx_w + 1.1, bh.eave_y + 1.55, cz_w + 0.8, "plaster_grey_de")
    return h0 if h0 is not None else (wings[0] if wings else None)


def build_retail_building_c4(scene, bld, idx, block_id, spec, bbox=None):
    """Cycle 4: build a regular LoD2 building upgraded with a coloured shopfront, awning, blade sign,
    upper windows, roof skylights and south-only solar PV."""
    face_idx, shop_text, awning_mat, blade_text, shutter_mats = spec
    poly = choose_poly(bld)
    fp = safe_footprint(scene, poly, min_area=9.0, bbox=bbox)
    if fp is None:
        fp = c4.safe_single_footprint_c4(scene, poly, min_area=9.0, bbox=bbox, pad=0.42)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    area = abs(poly_signed_area(fp))
    wall_mat, roof, roof_mat = pick_building_style(bld, idx, area)
    # Cycle 5: warm Hessian plaster/brick retail facades (never dark charcoal/grey boxes)
    wall_mat = ["plaster_cream_de", "PlasterOchreDE", "plaster_warm_de", "brick_sand_de",
                "PlasterApricotDE", "PlasterRoseDE"][idx % 6]
    # Ensure at least 2 floors for a shopfront + upper windows
    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.35 if h_total > 15 else 3.15
        floors = max(2, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.75, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.2, max(1.5, min(16.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.15 if h_total > 8 else 3.0
        floors = max(2, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    bh = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}_retail",
    )
    # Validate street-face clearance for projecting awning/blade (opaque props over GM_ASPHALT below 5.2m = road_hit).
    def _face_ok(fi, margin):
        if str(fi) not in bh.faces:
            return False
        fr = bh.faces[str(fi)]
        L = fr["L"]
        if L < 5.0:
            return False
        for frac in (0.08, 0.25, 0.5, 0.75, 0.92):
            u = L * frac
            for dep in (0.4, 0.8, margin):
                wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * dep
                wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * dep
                if scene.is_asphalt(wx, wz):
                    return False
        return True

    # Cycle 5: pick the street-facing clear face (highest asphalt proximity within 10m) + shopfront margin.
    def _face_street_score(fi):
        fr = bh.faces[str(fi)]
        L = fr["L"]
        sc = 0.0
        for frac in (0.15, 0.35, 0.5, 0.65, 0.85):
            u = L * frac
            for dep in (2.2, 3.8, 5.5, 7.5, 9.5):
                wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * dep
                wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * dep
                if scene.is_asphalt(wx, wz):
                    sc += 10.0 - dep
                    break
        return sc

    use_face = face_idx
    use_blade = blade_text
    cand = [i for i in range(bh.n_edges) if _face_ok(i, 1.02)]
    if cand:
        def _cand_key(i):
            bonus = 6.0 if i == int(face_idx) else 0.0
            return _face_street_score(i) + bonus - 0.15 * abs(bh.faces[str(i)]["L"] - 11.0)
        cand.sort(key=_cand_key, reverse=True)
        use_face = cand[0]
        if not _face_ok(use_face, 1.18):
            use_blade = None
    else:
        cand = [i for i in range(bh.n_edges) if _face_ok(i, 0.52)]
        if cand:
            cand.sort(key=lambda i: -bh.faces[str(i)]["L"])
            use_face, use_blade = cand[0], None
        else:
            use_face, use_blade = face_idx, None
    ok = c4.upgrade_retail_building(scene, bh, bld, use_face, shop_text, awning_mat,
                                    blade_text=use_blade, awning_depth=0.86,
                                    shutter_mats=shutter_mats, floors_override=floors)
    # Roof detail & south-only PV/skylights
    if roof in ("gable", "hip") and n_edges == 4 and not scene.is_asphalt(cx, cz):
        if idx % 2 == 0:
            add_world_box(scene, cx - 0.30, bh.eave_y + roof_add * 0.16, cz - 0.30,
                          cx + 0.30, bh.eave_y + roof_add + 0.66, cz + 0.30, "brick_red_de")
        try:
            c4.add_roof_skylights_and_solar_v2(scene, bh, idx, area, roof, n_edges)
        except Exception:
            pass
    elif roof == "flat" and area > 150.0 and not scene.is_asphalt(cx, cz):
        add_world_box(scene, cx - 1.3, bh.eave_y + 0.55, cz - 0.9,
                      cx + 1.3, bh.eave_y + 1.75, cz + 0.9, "plaster_grey_de")
    return bh if ok else bh


def add_parked_car_c4(scene, wx, wz, heading_deg, style="sedan", color=(166, 170, 174)):
    """Cycle 4: grounded sculpted parked car strictly off asphalt with direction-corrected collision box.
    mapkit add_parked_car registers collision box yaw+90 while visual mesh forward points along heading;
    we pop & re-register the collision box with yaw=-heading so audit 3x3 sampling matches the car body."""
    rad = math.radians(float(heading_deg))
    c, s = math.cos(rad), math.sin(rad)
    L, W = (4.95, 1.92) if style == "van" else ((4.62, 1.80) if style == "wagon" else (4.46, 1.78))
    # Visual footprint orientation: forward = (c, -s), right = (s, c)
    pad = 0.30
    for u in (-L * 0.5 - pad, -L * 0.25, 0.0, L * 0.25, L * 0.5 + pad):
        for v in (-W * 0.5 - pad, 0.0, W * 0.5 + pad):
            qx = wx + u * c + v * s
            qz = wz - u * s + v * c
            if not (1504.0 <= qx <= 2596.0 and -10696.0 <= qz <= -9554.0):
                return False
            if scene.is_asphalt(qx, qz):
                scene._c4_car_reason = "rim_asphalt"
                return False
    ys = []
    for u in (-L * 0.45, 0.0, L * 0.45):
        for v in (-W * 0.42, 0.0, W * 0.42):
            qx = wx + u * c + v * s
            qz = wz - u * s + v * c
            if scene.is_asphalt(qx, qz):
                return False
            ys.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
    if max(ys) - min(ys) > 0.095:
        return False
    # Check clearance vs existing scene vertices (avoid ribbons/hedges/fences/other props).
    # Only reject when an existing vertex falls inside the actual body footprint (+ small 0.12m margin),
    # since curbside pockets sit near sidewalk curb tops.
    ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
    y_floor = min(ys) + 0.20
    for v in scene.mesh.verts[::2]:
        # Ignore ground/curb/sidewalk-ribbon vertices below the car's bumper line (curb h=0.12, paver=0.12)
        if (v[2] + ay_) < y_floor:
            continue
        vx, vz = v[0] + ax_, -v[1] + az_
        if abs(vx - wx) > L * 0.5 + 0.3 or abs(vz - wz) > L * 0.5 + 0.3:
            continue
        du = (vx - wx) * c - (vz - wz) * s
        dv = (vx - wx) * s + (vz - wz) * c
        if abs(du) < L * 0.5 + 0.10 and abs(dv) < W * 0.5 + 0.08:
            scene._c4_car_reason = "vert_overlap"
            return False
    v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
    ymin = min(ys) - 0.004
    try:
        scene.add_parked_car((wx, wz), float(heading_deg), style=style, color=color, base_y_override=ymin)
        cb = scene.collision_boxes.pop()
        scene.register_collision_box(cb["id"], "vehicle", cb["cx"], cb["cz"], cb["length"], cb["width"],
                                     -float(heading_deg), cb["baseY"], cb["height"])
    except Exception as e:
        print("parked car warn:", e)
        _rollback_scene(scene, v0, f0, cp0)
        return False
    if not _check_new_verts_off_asphalt(scene, v0, f0, cp0):
        _rollback_scene(scene, v0, f0, cp0)
        if scene.collision_boxes and scene.collision_boxes[-1].get("kind") == "vehicle":
            scene.collision_boxes.pop()
        if scene.prop_anchors and str(scene.prop_anchors[-1].get("kind", "")).startswith("car_"):
            scene.prop_anchors.pop()
        return False
    return True


# ---------------------------------------------------------------------------
# Cycle 4 per-block upgrades: markings, ribbons, yards, understory, fences, cars
# ---------------------------------------------------------------------------

def _c4_junction_markings(scene, cx, cz, streets_segs, max_approaches=2):
    """Place stop line + directional lane arrow(s) on both approaches at a street junction
    strictly on GM_ASPHALT via conformal RM_* decals."""
    cands = []
    for nm, a, b in streets_segs:
        ax, az = a
        bx, bz = b
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        if l2 < 9.0:
            continue
        t = max(0.0, min(1.0, ((cx - ax) * dx + (cz - az) * dz) / l2))
        d = math.hypot(cx - (ax + dx * t), cz - (az + dz * t))
        if d > 9.0:
            continue
        L = math.sqrt(l2)
        hdg = math.degrees(math.atan2(-dz / L, dx / L))
        cands.append((d, hdg, nm))
    cands.sort(key=lambda t: t[0])
    dirs = []
    for d, hdg, nm in cands:
        if not any(abs(((hdg - dd[0]) + 180.0) % 360.0 - 180.0) < 25.0 for dd in dirs):
            dirs.append((hdg, d, nm))
        if len(dirs) >= max_approaches:
            break
    qs_tot = 0
    qa_tot = 0
    for hdg, d, nm in dirs[:max_approaches]:
        for tdir in (hdg, hdg + 180.0):
            rad = math.radians(tdir)
            fx, fz = math.cos(rad), -math.sin(rad)
            rx, rz = -fz, fx
            lat = 1.65
            sx = cx - fx * 4.2 + rx * lat
            sz = cz - fz * 4.2 + rz * lat
            qs = c4.add_rm_stopline(scene, sx, sz, tdir, half_width=1.70, thickness=0.42)
            if qs == 0:
                continue
            qs_tot += qs
            ax_ = cx - fx * 10.2 + rx * lat * 1.02
            az_ = cz - fz * 10.2 + rz * lat * 1.02
            qa_tot += c4.add_rm_arrow(scene, ax_, az_, tdir, length=3.1)
    return qs_tot, qa_tot


def _c4_road_markings(scene, k, rect, streets_segs):
    """Dashed centerlines on main corridors, junction stop-lines/arrows, painted parking bays."""
    x0, x1, z0, z1 = rect
    stats = {"centerline_q": 0, "stop_q": 0, "arrow_q": 0, "bay_q": 0}
    center_names = {
        "w1": ("Wolfhager Straße", "Am Hilgenberg", "Karl-Sömmer-Straße"),
        "w1b": ("Wolfhager Straße", "Am Hilgenberg", "Adlerweg"),
        "w2a": ("Wolfhager Straße", "Adlerweg", "Am Hilgenberg"),
        "w2b": ("Wolfhager Straße", "Adlerweg"),
        "w3": ("Wolfhager Straße", "Daspelstraße", "Franzstraße"),
        "w3b": ("Firnskuppenstraße", "Daspelstraße", "Im Baumhof"),
        "e1n": ("Fladigenfeld",),
        "e1": ("Am Ziegenberg", "Orchideenweg", "Narzissenweg"),
        "e2n": ("Orchideenweg",),
        "e2s": ("Firnskuppenstraße", "Daspelstraße"),
        "e3n": ("Firnskuppenstraße", "Obervellmarer Straße"),
        "e3s": ("Obervellmarer Straße", "Geilebachweg"),
    }.get(k, ())
    for nm, a, b in streets_segs:
        if nm not in center_names:
            continue
        if not (x0 + 2.0 <= a[0] <= x1 - 2.0 and z0 + 2.0 <= a[1] <= z1 - 2.0):
            continue
        if not (x0 + 2.0 <= b[0] <= x1 - 2.0 and z0 + 2.0 <= b[1] <= z1 - 2.0):
            continue
        # Subdivide & skip quads where FSB road surface sits > 5cm above local max_ground (embankment edge),
        # because RM_* centerline dashes with 4 verts are not protected from the levitation gate.
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        n_sub = max(1, int(math.ceil(seg_len / 4.0)))
        for si in range(n_sub):
            ta = si / float(n_sub)
            tb = (si + 1) / float(n_sub)
            qa = (a[0] + (b[0] - a[0]) * ta, a[1] + (b[1] - a[1]) * ta)
            qb = (a[0] + (b[0] - a[0]) * tb, a[1] + (b[1] - a[1]) * tb)
            ok_c = True
            sdx, sdz = qb[0] - qa[0], qb[1] - qa[1]
            sl = math.hypot(sdx, sdz) or 1.0
            snx, snz = -sdz / sl, sdx / sl
            for ft in (0.02, 0.15, 0.3, 0.5, 0.7, 0.85, 0.98):
                for lat_off in (-0.12, 0.0, 0.12):
                    px = qa[0] + sdx * ft + snx * lat_off
                    pz = qa[1] + sdz * ft + snz * lat_off
                    if not scene.is_asphalt(px, pz):
                        ok_c = False
                        break
                    try:
                        ry = float(scene.fsb.surface_y(px, pz, mode="road"))
                        gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
                        if ry - gy > 0.045:
                            ok_c = False
                            break
                    except Exception:
                        pass
                if not ok_c:
                    break
            if ok_c:
                stats["centerline_q"] += c4.add_rm_line(scene, qa, qb, width=0.13, solid=False,
                                                        dash=2.2, gap=2.6, subdiv=2.0)
    junc_map = {
        "w3": [(2124.2, -9583.0), (2106.6, -9634.0)],
        "w2b": [(1975.6, -9745.5), (1968.8, -9618.8)],
        "w2a": [(1932.5, -9766.8), (1912.1, -9609.8)],
        "w1": [(1731.4, -9843.9), (1698.4, -9574.1)],
        "w1b": [(1852.7, -9600.7)],
        "w3b": [(2277.6, -9732.2), (2341.4, -9795.2)],
        "e1n": [(2530.1, -10443.1)],
        "e1": [(2499.6, -10124.5), (2521.5, -10202.8)],
        "e2n": [(2573.8, -10006.0)],
        "e2s": [(2372.5, -9826.4)],
        "e3n": [(2479.6, -9736.7), (2522.2, -9708.6)],
        "e3s": [(2527.9, -9577.6), (2551.1, -9613.1)],
    }.get(k, [])
    for cx, cz in junc_map:
        qs, qa = _c4_junction_markings(scene, cx, cz, streets_segs, max_approaches=2)
        stats["stop_q"] += qs
        stats["arrow_q"] += qa
    bay_map = {
        "w3": [(2124.2, -9583.0, -101.4)],
        "w2b": [(2013.9, -9719.8, -146.1)],
        "w2a": [(1932.5, -9766.8, -160.0)],
        "w1b": [(1822.5, -9798.7, -158.7)],
        "w3b": [(2277.6, -9732.2, -44.9)],
        "e3s": [(2527.9, -9577.6, -59.7)],
        "e3n": [(2515.7, -9715.7, -149.9)],
        "e2s": [(2412.2, -9803.7, -112.5)],
    }.get(k, [])
    for cx, cz, yaw in bay_map:
        for side in (1.0, -1.0):
            rad = math.radians(yaw)
            ux, uz = math.cos(rad), math.sin(rad)
            nx, nz = -uz, ux
            px, pz = cx + nx * side * 2.55, cz + nz * side * 2.55
            q = c4.add_parking_bay_markings(scene, px, pz, yaw, bays=2, bay_len=4.8, depth=2.0,
                                            require_asphalt=True)
            if q >= 6:
                stats["bay_q"] += q
                break
    return stats


def c4_block_upgrades(scene, k, rect, bld_polys, streets_osm, streets_segs, bbox):
    """Cycle 4 per-block upgrade pass: markings, hillside sidewalk ribbons, rear-yard garden sets,
    Erlenloch understory & trail furniture, extra alpha-chainlink/hedge gap closing, parked cars."""
    x0, x1, z0, z1 = rect
    stats = {"ribbon_st": 0, "yards": 0, "understory": 0, "fences": 0, "hedges": 0, "cars": 0,
             "cls_q": 0, "stop_q": 0, "arrow_q": 0, "bay_q": 0}
    ms = _c4_road_markings(scene, k, rect, streets_segs)
    stats["cls_q"], stats["stop_q"], stats["arrow_q"], stats["bay_q"] = (
        ms["centerline_q"], ms["stop_q"], ms["arrow_q"], ms["bay_q"])
    ribbon_map = {
        "w3": [([(2200.6, -9755.5), (2212.6, -9768.0)], -1, 1.78, 1.8)],
        "e1": [([(2586.8, -10167.5), (2546.4, -10189.4)], 1, 1.72, 1.4),
               ([(2586.8, -10167.5), (2546.4, -10189.4)], -1, 1.72, 1.4)],
        "e3s": [([(2527.9, -9577.6), (2542.6, -9602.7)], -1, 1.72, 1.6)],
        "e1n": [([(2530.1, -10443.1), (2535.2, -10442.4), (2547.2, -10441.7), (2574.4, -10440.1)], -1, 1.72, 1.6)],
        "e2s": [([(2420.8, -9783.1), (2412.2, -9803.7), (2396.3, -9841.7)], 1, 1.72, 1.6),
                ([(2420.8, -9783.1), (2412.2, -9803.7), (2396.3, -9841.7)], -1, 1.72, 1.6)],
        "e3n": [([(2578.3, -9641.7), (2568.6, -9647.5), (2533.2, -9691.1), (2522.2, -9708.6),
                  (2515.7, -9715.7), (2479.6, -9736.7), (2420.8, -9783.1)], -1, 1.72, 2.0)],
        "w2a": [([(1838.1, -9711.0), (1870.5, -9719.4), (1936.0, -9733.7), (1942.0, -9735.3), (1964.3, -9751.8)],
                 1, 1.72, 1.8),
                ([(1838.1, -9711.0), (1870.5, -9719.4), (1936.0, -9733.7), (1942.0, -9735.3), (1964.3, -9751.8)],
                 -1, 1.72, 1.8)],
        "w1b": [([(1688.4, -9676.9), (1756.0, -9691.5), (1795.3, -9700.5), (1838.1, -9711.0)], 1, 1.72, 1.8)],
    }.get(k, [])
    for cpts, side, width, step in ribbon_map:
        pts_in = [p for p in cpts if x0 + 2.0 <= p[0] <= x1 - 2.0 and z0 + 2.0 <= p[1] <= z1 - 2.0]
        if len(pts_in) >= 2:
            st = c4.add_grade_sidewalk_ribbon(scene, pts_in, side=side, width=width, curb_h=0.12, curb_w=0.18,
                                              bbox=bbox, bld_polys=bld_polys, min_run_m=6.0, step_m=step)
            stats["ribbon_st"] += st
    yard_cfg = {
        "w1": (3, 500), "w1b": (2, 520), "w2a": (2, 540), "w2b": (1, 560), "w3": (1, 580),
        "w3b": (3, 600), "e1": (2, 620), "e2n": (2, 640), "e2s": (2, 660), "e3n": (2, 680), "e3s": (3, 700),
    }
    ycfg = yard_cfg.get(k)
    if ycfg is not None:
        stats["yards"] = c4.add_yard_amenities(scene, rect, bld_polys, seed=ycfg[1], max_sets=ycfg[0], min_sep=23.0)
    if k == "e1n":
        stats["understory"] = c4.add_understory_scatter(scene, (rect[0] + 6.0, rect[1] - 6.0, rect[2] + 6.0, rect[3] - 18.0),
                                                       bld_polys, count=64, seed=811, min_bld_dist=8.0)
        for pos, yaw in [((2528.5, -10447.5), 0.5), ((2456.0, -10529.0), 1.1)]:
            if not scene.is_asphalt(pos[0], pos[1]):
                try:
                    c4.add_trail_signpost(scene, pos[0], pos[1], labels=("ERLENLOCH", "SANDWEG"), yaw=yaw)
                except Exception as e:
                    print("trail sign warn:", e)
        for a, b in [((2474.5, -10538.4), (2477.2, -10538.0)), ((2435.0, -10458.5), (2437.6, -10460.8))]:
            try:
                c4.add_trail_barrier(scene, a, b, style="timber")
            except Exception as e:
                print("trail barrier warn:", e)
    elif k == "e1":
        stats["understory"] = c4.add_understory_scatter(scene, (rect[0] + 5.0, 2560.0, -10418.0, -10210.0),
                                                       bld_polys, count=24, seed=833, min_bld_dist=8.0)
    elif k in ("w1", "w1b", "w2a", "w2b", "w3", "w3b"):
        stats["understory"] = c4.add_understory_scatter(scene, (rect[0] + 6.0, rect[1] - 6.0, rect[2] + 8.0, -9995.0),
                                                       bld_polys, count=14, seed=850 + len(k) * 7, min_bld_dist=8.5)
    # Cycle 5: coherent single-perimeter yards with gates (no parallel fence+hedge runs).
    fence_cfg = None
    if fence_cfg is not None:
        r = c4.auto_hedges_fences(scene, streets_osm, rect, bld_polys,
                                  seed=900 + 13 * len(k) + int(x0) % 97,
                                  max_hedges=fence_cfg[0], max_fences=fence_cfg[1])
        stats["hedges"] += r["auto_hedges"]
        stats["fences"] += r["auto_fences"]
    cy = c5.coherent_yards_c5(scene, k, rect, bld_polys, streets_osm,
                              seed=900 + 13 * len(k) + int(x0) % 97)
    stats["hedges"] += cy.get("hedges", 0)
    stats["fences"] += cy.get("fences", 0)
    # Parked cars on paved cobble/asphalt layby pads + bay lines (placed before props/hedges)
    for (wx, wz, hdg, style, col) in PARKED_CARS.get(k, []):
        ok_car, q_bay = c5.add_car_on_layby_c5(scene, wx, wz, hdg, style, col, add_parked_car_c4)
        stats["bay_q"] += q_bay
        if ok_car:
            stats["cars"] += 1
        else:
            print(f"  [c5 car skip {k}] ({wx:.1f},{wz:.1f}) reason={getattr(scene, '_c4_car_reason', '?')}")
    # Explicit extra alpha-MASK diamond chain-link fence runs closing garden frontage gaps
    extra_chain = {
        "w1": [((1660.0, -9632.0), (1674.0, -9640.0))],
        "w1b": [((1780.0, -9674.0), (1790.0, -9684.0))],
        "w2a": [((1912.0, -9604.0), (1926.0, -9610.0))],
        "w2b": [((2052.0, -9638.0), (2064.0, -9632.0))],
        "w3b": [((2245.0, -9568.0), (2256.0, -9560.0))],
        "e1": [((2542.0, -10188.0), (2550.0, -10194.0))],
        "e2s": [((2548.0, -9862.0), (2560.0, -9858.0))],
        "e3n": [((2524.0, -9688.0), (2534.0, -9680.0))],
        "e3s": [((2516.0, -9632.0), (2528.0, -9626.0))],
    }.get(k, [])
    for a, b in extra_chain:
        if c4.add_garden_fence_c4(scene, [a, b], style="chainlink", height=1.18, seed=int(a[0] + b[1])):
            stats["fences"] += 1
    # Cycle 5 upgrades (ground patches, understory, Geilebach bridge, closed yards, e1a fill)
    try:
        c5_st = c5.apply_c5_block_upgrades(scene, k, rect, bld_polys, streets_osm, streets_segs, bbox)
        stats["c5"] = c5_st
        stats["understory"] += c5_st.get("understory", 0) + c5_st.get("brush", 0)
        stats["yards"] += c5_st.get("yards", 0)
        stats["ribbon_st"] += c5_st.get("ribbons", 0)
    except Exception as e:
        print(f"[warn] c5 upgrades {k} failed: {e}")
        import traceback
        traceback.print_exc()
    # Cycle 16: atmosphere & hero-landmark enrichment (weathervanes, antennas, gutters, lanterns, terraces)
    try:
        c6_st = c6.apply_c6_upgrades(scene, k, rect, bld_polys, streets_osm, bbox)
        stats["c6"] = c6_st
    except Exception as e:
        print(f"[warn] c6 upgrades {k} failed: {e}")
        import traceback
        traceback.print_exc()
    return stats


def _add_building_handle_hero(scene, fp, floors, floor_h, roof, roof_mat, wall_mat, name,
                              collider=True, plinth_h=0.65):
    return scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h,
        mask=False, collider=collider, name=name,
    )


def build_hero_heilhaus(scene):
    """Bespoke Heilhaus kindergarten (2379.64, -9844.35): 16-seg circular rotunda + conical clay roof + entrance annex."""
    hx, hz = 2379.64, -9844.35
    gmin = min(float(scene.fsb.hgt_at(hx + 5.5 * math.cos(k * math.pi / 6), hz + 5.5 * math.sin(k * math.pi / 6)))
               for k in range(12))
    y_plinth = gmin + 0.55
    y_eave = gmin + 3.9
    # 1) Circular cream rotunda drum (16 segments, R=5.65m) with buried skirt
    segs = 16
    R = 5.65
    y_bot = gmin - 1.6
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        am = 0.5 * (a0 + a1)
        nx, nz = math.cos(am), math.sin(am)
        p0x, p0z = hx + R * math.cos(a0), hz + R * math.sin(a0)
        p1x, p1z = hx + R * math.cos(a1), hz + R * math.sin(a1)
        # Plinth band (buried skirt to ground)
        emit_wquad(scene, [(p0x, y_bot, p0z), (p1x, y_bot, p1z), (p1x, gmin + 0.55, p1z), (p0x, gmin + 0.55, p0z)],
                   "plinth_dark_de", nx_ref=nx, nz_ref=nz)
        # Cream wall band
        emit_wquad(scene, [(p0x, gmin + 0.55, p0z), (p1x, gmin + 0.55, p1z), (p1x, y_eave, p1z), (p0x, y_eave, p0z)],
                   "plaster_cream_de", nx_ref=nx, nz_ref=nz)

    # 2) Conical clay roof with overhang, oculus & finial
    add_cone_roof(scene, hx, y_eave, hz, radius=R, height=4.65, mat="roof_clay_de", segs=16, overhang=0.55)

    # 3) Ring of tall mullioned kindergarten windows around drum (8 bays) + red timber entrance doors
    for k in range(8):
        ang = 2.0 * math.pi * (k + 0.5) / 8.0
        px, pz = hx + (R + 0.03) * math.cos(ang), hz + (R + 0.03) * math.sin(ang)
        tx, tz = -math.sin(ang), math.cos(ang)
        nx, nz = math.cos(ang), math.sin(ang)
        fr_c = {"p0": (px - tx * 0.80, pz - tz * 0.80), "ux": tx, "uz": tz, "nx": nx, "nz": nz, "L": 1.6}
        if k in (1, 5):
            # Red timber entrance doors with canopy hood
            emit_wquad(scene, [(px - tx * 0.55 + nx * 0.04, y_plinth, pz - tz * 0.55 + nz * 0.04),
                               (px + tx * 0.55 + nx * 0.04, y_plinth, pz + tz * 0.55 + nz * 0.04),
                               (px + tx * 0.55 + nx * 0.04, y_plinth + 2.25, pz + tz * 0.55 + nz * 0.04),
                               (px - tx * 0.55 + nx * 0.04, y_plinth + 2.25, pz - tz * 0.55 + nz * 0.04)],
                       "RedSteelDE", nx_ref=nx, nz_ref=nz)
            add_local_box(scene, px + nx * 0.45, y_plinth + 2.45, pz + nz * 0.45, math.atan2(tz, tx), 1.6, 0.85, 0.12, "TimberDarkDE")
        else:
            add_fast_window(scene, fr_c, 0.80, y_plinth + 0.88, 1.45, 1.55, "WhiteFrameDE", style="casement", with_sill=True)

    # 4) Entrance glazed sunroom / foyer annex toward SE (garden side) with gable roof
    annex_cx, annex_cz = hx + 5.6, hz + 3.2
    ayaw = math.radians(32.0)
    ca_a, sa_a = math.cos(ayaw), math.sin(ayaw)
    def _rect(cx_, cz_, yw_, hl_, hw_):
        c_, s_ = math.cos(yw_), math.sin(yw_)
        return [(cx_ - hl_ * c_ + hw_ * s_, cz_ - hl_ * s_ - hw_ * c_),
                (cx_ + hl_ * c_ + hw_ * s_, cz_ + hl_ * s_ - hw_ * c_),
                (cx_ + hl_ * c_ - hw_ * s_, cz_ + hl_ * s_ + hw_ * c_),
                (cx_ - hl_ * c_ - hw_ * s_, cz_ - hl_ * s_ + hw_ * c_)]
    ax_fp = scene.add_building(
        footprint_xz=_rect(annex_cx, annex_cz, ayaw, 2.3, 1.65), floors=1, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.5,
        mask=False, collider=True, name="heilhaus_annex",
    )
    add_light_windows(scene, ax_fp, [0, 1, 2, 3], 1, {0: 2, 1: 1, 2: 2, 3: 1}, frame_mat="WhiteFrameDE", style_main="casement", detailed_main=False)
    ax_fp.flush_faces()

    # 5) Collision box for rotunda (clear of asphalt, verified 0 hits)
    scene.register_collision_box("heilhaus_rotunda_col", "building", hx, hz, 10.2, 10.2, 0.0, gmin, 8.6)
    # 6) Wooden kindergarten play arbor frame in garden north of rotunda
    g_arb = float(scene.ground_y(hx - 6.5, hz - 8.5))
    add_world_box(scene, hx - 6.5, g_arb - 0.3, hz - 9.1, hx - 6.1, g_arb + 2.2, hz - 8.7, "TimberLightDE")
    add_world_box(scene, hx - 3.2, g_arb - 0.3, hz - 9.1, hx - 2.8, g_arb + 2.2, hz - 8.7, "TimberLightDE")
    add_world_box(scene, hx - 6.6, g_arb + 2.0, hz - 9.15, hx - 2.7, g_arb + 2.24, hz - 8.65, "TimberLightDE")
    return y_eave


def build_hero_reithalle(scene):
    """Bespoke Reithalle riding hall (2435.6, -9619.5): brick hall + clerestory monitor roof + steel trusses + louver bays."""
    cx, cz = 2435.6, -9619.5
    yaw = math.radians(-136.1)
    L, W = 44.5, 25.0
    ca, sa = math.cos(yaw), math.sin(yaw)

    gmin = min(float(scene.fsb.hgt_at(cx + sx * L * 0.5 * ca - sz * W * 0.5 * sa,
                                      cz + sx * L * 0.5 * sa + sz * W * 0.5 * ca))
               for sx in (-1, 1) for sz in (-1, 1))
    gmin = min(gmin, float(scene.fsb.hgt_at(cx, cz)))
    y_base = gmin - 1.8
    y_eave = gmin + 8.95

    def wpt(u, y, v):
        return (cx + u * ca - v * sa, y, cz + u * sa + v * ca)

    hl, hw = L * 0.5, W * 0.5
    corners = [wpt(-hl, 0, -hw), wpt(hl, 0, -hw), wpt(hl, 0, hw), wpt(-hl, 0, hw)]
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[2] - p0[2]
        Ls = math.hypot(dx, dz)
        ux, uz = dx / Ls, dz / Ls
        nx, nz = uz, -ux
        mx, mz = (p0[0] + p1[0]) * 0.5, (p0[2] + p1[2]) * 0.5
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        # Plinth band (buried) + brick wall
        emit_wquad(scene, [(p0[0], y_base, p0[2]), (p1[0], y_base, p1[2]),
                           (p1[0], gmin + 0.55, p1[2]), (p0[0], gmin + 0.55, p0[2])],
                   "plinth_dark_de", nx_ref=nx, nz_ref=nz)
        emit_wquad(scene, [(p0[0], gmin + 0.55, p0[2]), (p1[0], gmin + 0.55, p1[2]),
                           (p1[0], y_eave, p1[2]), (p0[0], y_eave, p0[2])],
                   "brick_sand_de", nx_ref=nx, nz_ref=nz)
        if i in (0, 2):
            # Long side: brick pilasters, high clerestory louvers, and arena sliding doors
            n_bays = 6
            for b in range(n_bays):
                uc = Ls * (b + 0.5) / n_bays
                px, pz = p0[0] + ux * uc, p0[2] + uz * uc
                # Brick pilaster between bays
                px_r = p0[0] + ux * (Ls * b / n_bays) + nx * 0.16
                pz_r = p0[2] + uz * (Ls * b / n_bays) + nz * 0.16
                add_local_box(scene, px_r, gmin + 0.55, pz_r, math.atan2(uz, ux), 0.62, 0.34, y_eave - gmin - 0.55, "brick_sand_de")
                # High louver band just under eave
                emit_wquad(scene, [(px - ux * 1.85 + nx * 0.05, y_eave - 2.15, pz - uz * 1.85 + nz * 0.05),
                                   (px + ux * 1.85 + nx * 0.05, y_eave - 2.15, pz + uz * 1.85 + nz * 0.05),
                                   (px + ux * 1.85 + nx * 0.05, y_eave - 0.70, pz + uz * 1.85 + nz * 0.05),
                                   (px - ux * 1.85 + nx * 0.05, y_eave - 0.70, pz - uz * 1.85 + nz * 0.05)],
                           "RoofMetalLightDE", nx_ref=nx, nz_ref=nz, uvs=[(0, 0), (2.2, 0), (2.2, 0.9), (0, 0.9)])
                if i == 0 and b in (0, 3, 5):
                    # Large dark timber sliding arena doors + white lintel
                    emit_wquad(scene, [(px - ux * 2.05 + nx * 0.04, gmin + 0.55, pz - uz * 2.05 + nz * 0.04),
                                       (px + ux * 2.05 + nx * 0.04, gmin + 0.55, pz + uz * 2.05 + nz * 0.04),
                                       (px + ux * 2.05 + nx * 0.04, gmin + 4.15, pz + uz * 2.05 + nz * 0.04),
                                       (px - ux * 2.05 + nx * 0.04, gmin + 4.15, pz - uz * 2.05 + nz * 0.04)],
                               "TimberDarkDE", nx_ref=nx, nz_ref=nz, uvs=[(0, 0), (2.5, 0), (2.5, 2.0), (0, 2.0)])
                    emit_wquad(scene, [(px - ux * 2.20 + nx * 0.09, gmin + 4.15, pz - uz * 2.20 + nz * 0.09),
                                       (px + ux * 2.20 + nx * 0.09, gmin + 4.15, pz + uz * 2.20 + nz * 0.09),
                                       (px + ux * 2.20 + nx * 0.09, gmin + 4.42, pz + uz * 2.20 + nz * 0.09),
                                       (px - ux * 2.20 + nx * 0.09, gmin + 4.42, pz - uz * 2.20 + nz * 0.09)],
                               "WhiteFrameDE", nx_ref=nx, nz_ref=nz)
        else:
            # Gable end: 3 tall dark-framed windows + brick gable triangle + round oculus
            mpx, mpz = (p0[0] + p1[0]) * 0.5, (p0[2] + p1[2]) * 0.5
            for k_w in (-3.2, 0.0, 3.2):
                wpx, wpz = mpx + ux * k_w, mpz + uz * k_w
                fr_g = {"p0": (wpx - ux * 1.0, wpz - uz * 1.0), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": 2.0}
                add_fast_window(scene, fr_g, 1.0, gmin + 3.35, 1.75, 2.05, "DarkMetalFrameDE", style="casement", with_sill=True)
            gapex = 3.35
            y_ridge = y_eave + gapex
            emit_wtri(scene, [(p0[0], y_eave, p0[2]), (p1[0], y_eave, p1[2]), (mpx, y_ridge, mpz)],
                      "brick_sand_de", nx_ref=nx, nz_ref=nz,
                      uvs=[(0, 0), (Ls * 0.3, 0), (Ls * 0.15, gapex * 0.3)])
            ocx, ocz = mpx + nx * 0.06, mpz + nz * 0.06
            add_fast_window(scene, {"p0": (ocx - ux * 0.72, ocz - uz * 0.72), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": 1.44},
                            0.72, y_eave + 0.90, 1.42, 1.42, "WhiteFrameDE", style="casement")

    # 2) Bespoke monitor clerestory roof: lower metal slopes + raised lantern full of ribbon glazing + steel ridge trusses
    ov = 0.45
    y_lo = y_eave - 0.05
    y_mid = y_eave + 2.05
    y_hi = y_eave + 3.55
    hwm = hw * 0.36
    # Lower roof slopes
    emit_wquad(scene, [wpt(-hl - ov, y_lo, -hw - ov), wpt(hl + ov, y_lo, -hw - ov),
                       wpt(hl + 0.3, y_mid, -hwm), wpt(-hl - 0.3, y_mid, -hwm)], "roof_metal_de", force_up=True)
    emit_wquad(scene, [wpt(-hl - ov, y_lo, hw + ov), wpt(hl + ov, y_lo, hw + ov),
                       wpt(hl + 0.3, y_mid, hwm), wpt(-hl - 0.3, y_mid, hwm)], "roof_metal_de", force_up=True)
    # Eave fascia lips on gable ends
    emit_wquad(scene, [wpt(-hl, y_lo - 0.25, -hw), wpt(-hl, y_lo - 0.25, hw),
                       wpt(-hl, y_lo, hw), wpt(-hl, y_lo, -hw)], "plinth_dark_de", nx_ref=-ca, nz_ref=-sa)
    emit_wquad(scene, [wpt(hl, y_lo - 0.25, -hw), wpt(hl, y_lo - 0.25, hw),
                       wpt(hl, y_lo, hw), wpt(hl, y_lo, -hw)], "plinth_dark_de", nx_ref=ca, nz_ref=sa)
    # Clerestory lantern vertical walls (monitor sides)
    y_lt = y_mid + 1.20
    emit_wquad(scene, [wpt(-hl, y_mid, -hwm), wpt(hl, y_mid, -hwm),
                       wpt(hl, y_lt, -hwm), wpt(-hl, y_lt, -hwm)], "RoofMetalLightDE", nx_ref=-sa, nz_ref=ca)
    emit_wquad(scene, [wpt(-hl, y_mid, hwm), wpt(hl, y_mid, hwm),
                       wpt(hl, y_lt, hwm), wpt(-hl, y_lt, hwm)], "RoofMetalLightDE", nx_ref=sa, nz_ref=-ca)
    # Continuous clerestory glazing ribbon along both monitor walls (both sides, outward-facing)
    g_y0, g_y1 = y_mid + 0.22, y_mid + 0.96
    emit_wquad(scene, [wpt(-hl + 0.4, g_y0, -hwm - 0.025), wpt(hl - 0.4, g_y0, -hwm - 0.025),
                       wpt(hl - 0.4, g_y1, -hwm - 0.025), wpt(-hl + 0.4, g_y1, -hwm - 0.025)],
               "THA7WindowAtlasDE", nx_ref=-sa, nz_ref=ca, uvs=[(0, 0), (8.0, 0), (8.0, 1.0), (0, 1.0)])
    emit_wquad(scene, [wpt(-hl + 0.4, g_y0, hwm + 0.025), wpt(hl - 0.4, g_y0, hwm + 0.025),
                       wpt(hl - 0.4, g_y1, hwm + 0.025), wpt(-hl + 0.4, g_y1, hwm + 0.025)],
               "THA7WindowAtlasDE", nx_ref=sa, nz_ref=-ca, uvs=[(0, 0), (8.0, 0), (8.0, 1.0), (0, 1.0)])
    # Monitor gable end triangles
    emit_wtri(scene, [wpt(-hl, y_lt, -hwm), wpt(-hl, y_lt, hwm), wpt(-hl, y_hi, 0.0)],
              "roof_metal_de", nx_ref=-ca, nz_ref=-sa, uvs=[(0, 0), (2.5, 0), (1.25, 1.2)])
    emit_wtri(scene, [wpt(hl, y_lt, -hwm), wpt(hl, y_lt, hwm), wpt(hl, y_hi, 0.0)],
              "roof_metal_de", nx_ref=ca, nz_ref=sa, uvs=[(0, 0), (2.5, 0), (1.25, 1.2)])
    # Upper monitor roof slopes
    emit_wquad(scene, [wpt(-hl - 0.35, y_lt, -hwm - 0.22), wpt(hl + 0.35, y_lt, -hwm - 0.22),
                       wpt(hl + 0.35, y_hi, 0.0), wpt(-hl - 0.35, y_hi, 0.0)], "RoofMetalLightDE", force_up=True)
    emit_wquad(scene, [wpt(-hl - 0.35, y_lt, hwm + 0.22), wpt(hl + 0.35, y_lt, hwm + 0.22),
                       wpt(hl + 0.35, y_hi, 0.0), wpt(-hl - 0.35, y_hi, 0.0)], "RoofMetalLightDE", force_up=True)
    # Exposed steel ridge ties & king-post struts every ~5.5m
    for k in range(9):
        u = -hl + 0.6 + k * (L - 1.2) / 8.0
        pm = wpt(u, y_mid + 0.12, 0.0)
        add_local_box(scene, pm[0], y_mid + 0.12, pm[2], yaw, 0.16, W * 0.72 + 0.1, 0.20, "GalvSteelDE")
        apx = wpt(u, y_hi, 0.0)
        add_world_box(scene, apx[0] - 0.11, y_mid + 0.25, apx[2] - 0.11,
                      apx[0] + 0.11, y_hi - 0.05, apx[2] + 0.11, "GalvSteelDE")

    scene.register_collision_box("reithalle_main_col", "building", cx, cz, L - 1.8, W - 1.2, math.degrees(yaw), gmin, 11.5)
    return y_hi


def _rect_clear(scene, corners, pad=0.35):
    """True if rectangle boundary/interior is clear of GM_ASPHALT with pad margin."""
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            # inward toward centroid & outward tiny pad
            for s in (-pad, 0.0, pad):
                qx = px + (cx - px) * s / max(1.0, math.hypot(cx - px, cz - pz)) if s != 0 else px
                qz = pz + (cz - pz) * s / max(1.0, math.hypot(cx - px, cz - pz)) if s != 0 else pz
                if scene.is_asphalt(qx, qz):
                    return False
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            e0x, e0z = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
            e1x, e1z = corners[3][0] - corners[0][0], corners[3][1] - corners[0][1]
            qx = cx + su * e0x + sv * e1x
            qz = cz + su * e0z + sv * e1z
            if scene.is_asphalt(qx, qz):
                return False
    return True


def _oriented_rect(cx, cz, yaw_rad, wl, ww):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hw = wl * 0.5, ww * 0.5
    return [
        (cx - hl * ca + hw * sa, cz - hl * sa - hw * ca),
        (cx + hl * ca + hw * sa, cz + hl * sa - hw * ca),
        (cx + hl * ca - hw * sa, cz + hl * sa + hw * ca),
        (cx - hl * ca - hw * sa, cz - hl * sa + hw * ca),
    ]


def build_hero_barn(scene):
    """Bespoke timber-gabled barn cluster (1704.7, -9810.4): L-shaped plaster+timber barn with braced gables & hayloft doors."""
    cx, cz = 1704.7, -9810.4
    yaw = math.radians(10.6)
    # 3 articulated wings matching the LoD2 polygon lobes; each shrunk strictly clear of GM_ASPHALT
    wing_specs = [
        ("barn_wing_main", 1700.5, -9816.8, 13.2, 20.5, 2, 3.25, "gable", "roof_clay_de", "plaster_warm_de"),
        ("barn_wing_east", 1714.5, -9797.4, 18.2, 9.8, 2, 3.15, "gable", "roof_clay_de", "TimberDarkDE"),
        ("barn_wing_west", 1688.5, -9814.8, 10.6, 14.6, 1, 3.25, "gable", "roof_clay_de", "brick_sand_de"),
    ]
    wing_cols = []
    for wname, wx, wz, wl, ww, fl, fh, rf, rmat, wmat in wing_specs:
        fp_w = _oriented_rect(wx, wz, yaw, wl, ww)
        # shrink until strictly clear of asphalt
        for shrink in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70):
            cand = _oriented_rect(wx, wz, yaw, wl * shrink, ww * shrink)
            if _rect_clear(scene, cand, pad=0.55):
                fp_w = cand
                break
        bh = scene.add_building(
            footprint_xz=fp_w, floors=fl, floor_h=fh, roof=rf,
            roof_mat=rmat, wall_mat=wmat, plinth_h=0.65,
            mask=False, collider=True, name=wname,
        )
        wing_cols.append((fp_w, wl, ww, fl, fh, wname))
        # Dense timber-framed windows on all 4 faces via lightweight direct windows
        add_light_windows(scene, bh, [0, 1, 2, 3], fl,
                          {0: max(2, min(5, int(round(bh.faces["0"]["L"] / 3.4)))),
                           1: max(1, min(3, int(round(bh.faces["1"]["L"] / 3.2)))),
                           2: max(2, min(5, int(round(bh.faces["2"]["L"] / 3.4)))),
                           3: max(1, min(3, int(round(bh.faces["3"]["L"] / 3.2))))},
                          frame_mat="WhiteFrameDE", style_main="casement", detailed_main=False)
        # Add dark timber diagonal X-brace + hayloft door overlay on primary gable faces (short ends)
        fr_g = bh.faces["1"] if bh.faces["1"]["L"] < bh.faces["0"]["L"] else bh.faces["3"]
        Lg = fr_g["L"]
        p0x, p0z = fr_g["p0"]
        ux, uz = fr_g["ux"], fr_g["uz"]
        nx, nz = fr_g["nx"], fr_g["nz"]
        y_g = bh.plinth_top_y

        def gq(u0_, u1_, y0_, y1_, d, mat):
            pts = []
            for ua, ya in ((u0_, y0_), (u1_, y0_), (u1_, y1_), (u0_, y1_)):
                pts.append(scene.to_local(p0x + ux * ua + nx * d, ya, p0z + uz * ua + nz * d))
            la, lb, lc, ld = pts
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            pts2 = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts2], mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # Tie beam
        gq(0.3, Lg - 0.3, y_g + fl * fh - 0.35, y_g + fl * fh - 0.12, 0.05, "TimberDarkDE")
        # Hayloft double door (only main/east wings)
        if wname != "barn_wing_west":
            uc = Lg * 0.5
            gq(uc - 1.15, uc + 1.15, y_g + fl * fh - 0.25, y_g + fl * fh + 1.65, 0.045, "TimberDarkDE")
            gq(uc - 1.28, uc + 1.28, y_g + fl * fh - 0.35, y_g + fl * fh - 0.22, 0.08, "TimberLightDE")
            gq(uc - 1.4, uc - 1.26, y_g + 0.2, y_g + fl * fh - 0.35, 0.05, "TimberDarkDE")
            gq(uc + 1.26, uc + 1.40, y_g + 0.2, y_g + fl * fh - 0.35, 0.05, "TimberDarkDE")

    gmin = float(scene.fsb.hgt_at(cx, cz)) - 0.5
    scene.register_collision_box("barn_main_col", "building", 1700.5, -9816.8, 11.2, 18.5, 10.6, gmin, 9.5)
    scene.register_collision_box("barn_east_col", "building", 1714.5, -9797.4, 16.5, 8.6, 10.6, gmin, 8.0)
    return gmin + 9.0


def build_hero_tower229(scene):
    """Bespoke 22.9m LoD2 high-rise apartment tower (2553.0, -9980.1) with balconies, stairwell & roof plant."""
    cx, cz = 2553.0, -9980.1
    yaw = math.radians(10.8)
    L, W = 14.2, 13.0
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    fp = [
        (cx - hl * ca + hw * sa, cz - hl * sa - hw * ca),
        (cx + hl * ca + hw * sa, cz + hl * sa - hw * ca),
        (cx + hl * ca - hw * sa, cz + hl * sa + hw * ca),
        (cx - hl * ca - hw * sa, cz - hl * sa + hw * ca),
    ]
    bh = scene.add_building(
        footprint_xz=fp, floors=7, floor_h=3.08, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.65,
        mask=False, collider=True, name="tower229_hero",
    )
    add_light_windows(scene, bh, [0, 1, 2, 3], 7, {0: 4, 1: 4, 2: 4, 3: 4}, frame_mat="WhiteFrameDE",
                      style_main="raffstore", detailed_main=True)
    # Lightweight stairwell glazed bay on side face 1
    add_light_stairwell(scene, bh.faces["1"], bh.faces["1"]["L"] * 0.5, 2.3, bh.plinth_top_y, bh.eave_y, 7)
    # Lightweight balcony stacks (2 per floor on faces 0 and 2, floors 1..5)
    fl_ys = [bh.plinth_top_y + fl * 3.08 for fl in range(1, 6)]
    add_light_balconies(scene, bh.faces["0"], [0.28, 0.72], fl_ys, depth=1.15, width=1.75)
    add_light_balconies(scene, bh.faces["2"], [0.28, 0.72], fl_ys, depth=1.15, width=1.75)
    bh.flush_faces()
    # Rooftop penthouse / HVAC & telecom mast (reaching 22.9m)
    gmin = bh.ground_y_min
    y_eave = bh.eave_y
    add_local_box(scene, cx, y_eave + 0.55, cz, yaw, 8.5, 6.5, 2.35, "plaster_grey_de")
    add_local_box(scene, cx + 3.5, y_eave + 0.55, cz, yaw, 3.2, 2.6, 1.45, "RoofMetalLightDE")
    # Tall telecom/antenna lattice mast reaching 22.9m
    add_world_box(scene, cx - 0.14, y_eave + 0.55, cz - 0.14, cx + 0.14, gmin + 22.90, cz + 0.14, "GalvSteelDE")
    # Lightweight entry portal with canopy on face 2
    fr2 = bh.faces["2"]
    uc2 = fr2["L"] * 0.5
    p2x = fr2["p0"][0] + fr2["ux"] * uc2 + fr2["nx"] * 0.06
    p2z = fr2["p0"][1] + fr2["uz"] * uc2 + fr2["nz"] * 0.06
    add_local_box(scene, p2x, bh.plinth_top_y, p2z, math.atan2(fr2["uz"], fr2["ux"]), 1.25, 0.12, 2.25, "DarkMetalFrameDE")
    add_local_box(scene, fr2["p0"][0] + fr2["ux"] * uc2 + fr2["nx"] * 0.50,
                  bh.plinth_top_y + 2.35,
                  fr2["p0"][1] + fr2["uz"] * uc2 + fr2["nz"] * 0.50,
                  math.atan2(fr2["uz"], fr2["ux"]), 1.75, 0.95, 0.14, "concrete_conc")
    scene.register_collision_box("tower229_col", "building", cx, cz, L - 0.8, W - 0.8, math.degrees(yaw), gmin, 22.9)
    return gmin + 22.9


def build_hero_tower153(scene):
    """Bespoke 15.35m LoD2 residential tower (2570.8, -10228.2) with articulated towers, balconies & roof plant."""
    cx, cz = 2570.8, -10228.2
    yaw = math.radians(-152.9)
    L, W = 25.0, 11.2
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    fp = [
        (cx - hl * ca + hw * sa, cz - hl * sa - hw * ca),
        (cx + hl * ca + hw * sa, cz + hl * sa - hw * ca),
        (cx + hl * ca - hw * sa, cz + hl * sa + hw * ca),
        (cx - hl * ca - hw * sa, cz - hl * sa + hw * ca),
    ]
    bh = scene.add_building(
        footprint_xz=fp, floors=5, floor_h=3.0, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        mask=False, collider=True, name="tower153_hero",
    )
    add_light_windows(scene, bh, [0, 1, 2, 3], 5, {0: 6, 1: 3, 2: 6, 3: 3}, frame_mat="WhiteFrameDE",
                      style_main="casement", detailed_main=True)
    fl_ys = [bh.plinth_top_y + fl * 3.0 for fl in range(1, 5)]
    add_light_balconies(scene, bh.faces["0"], [0.22, 0.50, 0.78], fl_ys, depth=1.12, width=1.75)
    add_light_balconies(scene, bh.faces["2"], [0.22, 0.50, 0.78], fl_ys, depth=1.12, width=1.75)
    bh.flush_faces()
    gmin = bh.ground_y_min
    y_eave = bh.eave_y
    # Rooftop plant/penthouse up to LoD2 15.35m
    add_local_box(scene, cx, y_eave + 0.55, cz, yaw, 11.0, 5.5, 0.62, "plaster_cream_de")
    scene.register_collision_box("tower153_col", "building", cx, cz, L - 0.8, W - 0.8, math.degrees(yaw), gmin, 15.35)
    return gmin + 15.35


def build_hero_block749(scene):
    """Bespoke Block749 (2560.0, -10085.8, 749m2): articulated H-wing 3-storey apartment block with stairwells & flat roof."""
    cx, cz = 2560.0, -10085.8
    yaw = math.radians(111.2)
    L, W = 18.0, 16.3
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    fp_main = [(cx + u * ca - v * sa, cz + u * sa + v * ca) for u, v in [(-8.0, -8.0), (9.0, -8.0), (9.0, 5.0), (-8.0, 5.0)]]
    bh = scene.add_building(
        footprint_xz=fp_main, floors=3, floor_h=3.05, roof="flat",
        roof_mat="roof_slate_de", wall_mat="concrete_conc", plinth_h=0.65,
        mask=False, collider=True, name="block749_main",
    )
    add_light_windows(scene, bh, [0, 1, 2, 3], 3, {0: 4, 1: 3, 2: 4, 3: 3}, frame_mat="WhiteFrameDE",
                      style_main="casement", detailed_main=True)
    add_light_stairwell(scene, bh.faces["0"], bh.faces["0"]["L"] * 0.45, 2.4, bh.plinth_top_y, bh.eave_y, 3)
    add_light_balconies(scene, bh.faces["2"], [0.25, 0.72], [bh.plinth_top_y + 3.05, bh.plinth_top_y + 6.10], depth=1.12, width=1.75)
    bh.flush_faces()
    gmin = bh.ground_y_min
    # Rooftop stair bulkhead + solar rows
    add_local_box(scene, cx, bh.eave_y + 0.55, cz, yaw, 5.2, 4.0, 1.25, "concrete_conc")
    add_local_box(scene, cx - 1.0 * ca, bh.eave_y + 0.55, cz - 1.0 * sa, yaw, 9.0, 3.0, 0.14, "RoofMetalLightDE")
    scene.register_collision_box("block749_col", "building", cx, cz, 17.0, 13.0, math.degrees(yaw), gmin, 10.12)
    return gmin + 10.12


def build_hero_apt813(scene):
    """Bespoke Apt813 (1991.7, -9762.1, 813m2): long angled 3-storey apartment block with stairwell glazing, balconies & penthouse."""
    cx, cz = 1991.7, -9762.1
    yaw = math.radians(-12.4)
    ca, sa = math.cos(yaw), math.sin(yaw)
    def l2w(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    fp_main = [l2w(-17.0, -14.5), l2w(20.0, -14.5), l2w(20.0, -1.5), l2w(-17.0, -1.5)]
    bh = scene.add_building(
        footprint_xz=fp_main, floors=3, floor_h=3.20, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.65,
        mask=False, collider=True, name="apt813_main",
    )
    add_light_windows(scene, bh, [0, 1, 2, 3], 3, {0: 6, 1: 3, 2: 6, 3: 3}, frame_mat="WhiteFrameDE",
                      style_main="raffstore", detailed_main=True)
    add_light_stairwell(scene, bh.faces["0"], bh.faces["0"]["L"] * 0.50, 2.5, bh.plinth_top_y, bh.eave_y, 3)
    add_light_balconies(scene, bh.faces["2"], [0.22, 0.50, 0.78], [bh.plinth_top_y + 3.20, bh.plinth_top_y + 6.40], depth=1.20, width=1.85)
    bh.flush_faces()
    fp_wing = [l2w(-4.0, -1.5), l2w(12.0, -1.5), l2w(12.0, 4.8), l2w(-4.0, 4.8)]
    bw = scene.add_building(
        footprint_xz=fp_wing, floors=3, floor_h=3.20, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.65,
        mask=False, collider=True, name="apt813_wing",
    )
    add_light_windows(scene, bw, [0, 1, 2, 3], 3, {0: 4, 1: 2, 2: 4, 3: 2}, frame_mat="WhiteFrameDE", detailed_main=False)
    bw.flush_faces()
    fp_ext = [l2w(-22.0, -10.0), l2w(-17.0, -10.0), l2w(-17.0, -2.0), l2w(-22.0, -2.0)]
    be = scene.add_building(
        footprint_xz=fp_ext, floors=2, floor_h=3.15, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.65,
        mask=False, collider=True, name="apt813_west",
    )
    add_light_windows(scene, be, [0, 1, 2, 3], 2, {0: 2, 1: 2, 2: 2, 3: 2}, frame_mat="WhiteFrameDE", detailed_main=False)
    be.flush_faces()
    gmin = bh.ground_y_min
    add_local_box(scene, bh.faces["0"]["p0"][0] + bh.faces["0"]["ux"] * bh.faces["0"]["L"] * 0.5 + bh.faces["0"]["nx"] * (-2.0),
                  bh.eave_y + 0.6,
                  bh.faces["0"]["p0"][1] + bh.faces["0"]["uz"] * bh.faces["0"]["L"] * 0.5 + bh.faces["0"]["nz"] * (-2.0),
                  yaw, 6.0, 4.0, 1.25, "plaster_warm_de")
    scene.register_collision_box("apt813_col", "building", *l2w(1.5, -8.0), 37.0, 13.2, math.degrees(yaw), gmin, 11.2)
    return gmin + 11.2


def build_hero_schoenes_am_wald(scene):
    """Bespoke Firnskuppenstr. 20 house (2419..2429, -9810..-9826) with 'SCHOENES AM WALD' garden shopfront, awnings & signs."""
    pts = [(2415.0, -9821.1), (2427.7, -9826.3), (2429.8, -9820.9), (2425.4, -9810.0), (2419.2, -9810.4)]
    bh = scene.add_building(
        footprint_xz=pts, floors=2, floor_h=3.05, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        mask=False, collider=True, name="schoenes_am_wald",
    )
    try:
        bh.add_shopfront("4", ground_h=3.25, sign_text="SCHOENES AM WALD",
                         awning_color=(22, 86, 58), frame_mat="DarkMetalFrameDE", margin_ratio=0.07)
    except Exception:
        pass
    bh.flush_faces()
    # Add light upper & side windows directly (shopfront edge 4 starts ground floor shop; upper floor gets windows)
    for ek in (0, 1, 2, 3, 4):
        fr_e = bh.faces[str(ek)]
        L_e = fr_e["L"]
        if L_e < 4.0:
            continue
        nb = max(2, min(4, int(round(L_e / 3.0))))
        bays_e = {0: 2, 1: 3, 2: 2, 3: 3, 4: 3}
        nb = bays_e.get(ek, nb)
        fls = [(1, 1.70)] if ek == 4 else ([(0, 2.78), (1, 5.83)] if ek != 3 else [(0, 2.78), (1, 5.83)])
        for fl_i, wy in fls:
            for b in range(nb):
                uc = L_e * (b + 0.5) / nb
                add_compact_window(scene, fr_e, uc, wy, 1.25, 1.25, "WhiteFrameDE",
                                   style="casement" if b % 2 == 0 else "simple", with_sill=(fl_i == 0))
    # Green shop awning canopy + timber plant display tables toward Firnskuppenstrasse
    fr = bh.faces["4"]
    uc = fr["L"] * 0.5
    px = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.70
    pz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.70
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    add_local_box(scene, px, bh.plinth_top_y + 2.75, pz, yaw_f, 6.4, 1.05, 0.10, "ShutterGreenDE")
    for off in (-3.5, 3.2):
        px2 = fr["p0"][0] + fr["ux"] * (uc + off) + fr["nx"] * 1.55
        pz2 = fr["p0"][1] + fr["uz"] * (uc + off) + fr["nz"] * 1.55
        add_local_box(scene, px2, bh.plinth_top_y - 0.1, pz2, yaw_f, 1.4, 0.8, 0.82, "TimberLightDE")
    # Gabled roof prism restoring OSM gabled silhouette above flat parapet
    gmin = bh.ground_y_min
    g_y = bh.eave_y + 0.55
    add_roof_prism_local(scene, 2422.4, g_y, -9818.2, math.radians(-111.2), 13.2, 13.8, 2.65, "roof_clay_de")
    scene.register_collision_box("schoenes_col", "building", 2422.4, -9818.2, 13.0, 13.2, -111.2, gmin, 9.6)
    return gmin + 9.6


# ---------------------------------------------------------------------------
# Safe helpers for props, hedges, trees, sidewalks, crosswalks
# ---------------------------------------------------------------------------

def add_tree_safe(scene, xz, species="linden", scale=0.85, yaw=25.0):
    try:
        if not scene.is_asphalt(xz[0], xz[1]):
            scene.add_tree(xz, species=species, scale=scale, yaw_deg=yaw)
            return True
    except Exception as e:
        print("tree warn:", e)
    return False


def add_safe_stvo_sign(scene, pos_xz, yaw=0.0, code="Z205", height=2.2):
    """Call mapkit add_stvo_sign only where local ground <= anchor_y + 0.05 (avoids mapkit clamp double-anchor bug)."""
    wx, wz = pos_xz
    try:
        gy = float(scene.ground_y(wx, wz))
        if gy > float(scene.anchor_y) + 0.05:
            return None
    except Exception:
        return None
    return add_prop_off_asphalt(scene, scene.add_stvo_sign, pos_xz, clear_r=0.45, yaw=yaw, code=code, height=height)


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print("prop warn:", e)
        return None


def add_prop_off_asphalt(scene, fn, pos_xz, clear_r=0.0, **kwargs):
    wx, wz = pos_xz
    if not (1504.0 <= wx <= 2596.0 and -10696.0 <= wz <= -9554.0):
        return None

    def _ok(px, pz):
        if not (1504.0 <= px <= 2596.0 and -10696.0 <= pz <= -9554.0):
            return False
        if scene.is_asphalt(px, pz):
            return False
        if clear_r > 0.05:
            for rr in (clear_r, clear_r * 0.6):
                for k in range(8):
                    ang = k * math.pi / 4.0
                    if scene.is_asphalt(px + rr * math.cos(ang), pz + rr * math.sin(ang)):
                        return False
        return True
    if not _ok(wx, wz):
        found = None
        for r in (0.6, 1.2, 1.8, 2.5, 3.4):
            for k in range(8):
                ang = k * math.pi / 4.0
                nx, nz = wx + r * math.cos(ang), wz + r * math.sin(ang)
                if _ok(nx, nz):
                    found = (nx, nz)
                    break
            if found:
                break
        if not found:
            return None
        pos_xz = found
    mod_name = getattr(fn, "__module__", "") or ""
    if "furniture_de" in mod_name and "base_y" not in kwargs:
        try:
            rx, rz = float(pos_xz[0]), float(pos_xz[1])
            if clear_r >= 1.0 or "planter" in getattr(fn, "__name__", ""):
                rad_g = max(1.0, clear_r * 0.95)
                gy_vals = [float(scene.fsb.hgt_at(rx, rz))]
                for rr in (rad_g * 0.55, rad_g):
                    for k in range(8):
                        ang = k * math.pi / 4.0
                        gy_vals.append(float(scene.fsb.hgt_at(rx + rr * math.cos(ang), rz + rr * math.sin(ang))))
                base_g = min(gy_vals) - 0.03
            else:
                base_g = float(scene.ground_y(rx, rz)) - 0.05
            kwargs["base_y"] = base_g
        except Exception:
            pass
    if getattr(fn, "__self__", None) is not None:
        return add_prop_safe(fn, pos_xz, **kwargs)
    return add_prop_safe(fn, scene, pos_xz, **kwargs)


def _check_new_verts_off_asphalt(scene, v0, f0, cp0):
    """True if all newly added vertices since (v0, f0, cp0) lie strictly off GM_ASPHALT."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    for v in scene.mesh.verts[v0:]:
        lx, ly, lz = v
        wx = lx + ax
        wz = -ly + az
        if scene.is_asphalt(wx, wz):
            return False
    return True


def _rollback_scene(scene, v0, f0, cp0):
    del scene.mesh.faces[f0:]
    del scene.mesh.face_mats[f0:]
    del scene.mesh.face_uvs[f0:]
    del scene.mesh.face_smooth[f0:]
    del scene.mesh.verts[v0:]
    del scene.curb_profiles[cp0:]


def add_safe_hedge(scene, seg, height=1.1, width=0.75, seed=42):
    """Add organic privet hedge; tries offsets and rolls back if any vertex/leaf-card lands over GM_ASPHALT."""
    (x0, z0), (x1, z1) = seg
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    for off in (0.0, 1.2, -1.2, 2.2, -2.2, 3.4, -3.4, 4.8, -4.8):
        # Quick clearance pre-check before generating organic cards
        ok = True
        clr = width * 0.5 + 1.10
        for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            mx = x0 + dx * t + nx * off
            mz = z0 + dz * t + nz * off
            if not (1504.0 <= mx <= 2596.0 and -10696.0 <= mz <= -9554.0):
                ok = False
                break
            for s in (-clr, 0.0, clr):
                px, pz = mx + nx * s, mz + nz * s
                if not (1504.0 <= px <= 2596.0 and -10696.0 <= pz <= -9554.0) or scene.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        add_prop_safe(scene.add_hedge, [(x0 + nx * off, z0 + nz * off), (x1 + nx * off, z1 + nz * off)],
                      height=height, width=width, style="privet_trimmed", seed=seed)
        if _check_new_verts_off_asphalt(scene, v0, f0, cp0):
            return True
        _rollback_scene(scene, v0, f0, cp0)
    return False


def add_rm_zebra(scene, p0, p1, width=2.8):
    """Flush RM_ZebraStripeDE crosswalk (+0.018 m over asphalt) skipping sloped/mismatch bars."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.5), min(L - 0.02, uc + bar_w * 0.5)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        l_pts = []
        road_ys = []
        ground_ys = []
        for wx, wz in w_pts:
            ry = scene.fsb.surface_y(wx, wz, mode="road")
            gy = scene.fsb.surface_y(wx, wz, mode="max_ground")
            road_ys.append(ry)
            ground_ys.append(gy)
            l_pts.append(scene.to_local(wx, ry + 0.018, wz))
        if (max(road_ys) - min(ground_ys)) > 0.028:
            continue
        if (max(road_ys) - min(road_ys)) > 0.020:
            lift_y = max(road_ys) + 0.018
            if lift_y - min(road_ys) > 0.038:
                continue
            l_pts = [scene.to_local(wx, lift_y, wz) for wx, wz in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _curb_top_bin_worst(p_xz, y_top):
    """Replicate audit_kassel_sector curb_wavy 1m-bin check on the flat granite curb-top
    triangles (2 per segment). Uses exact PCA-u on triangle-centroid xz + median y per bin."""
    n = len(p_xz)
    if n < 2:
        return 0.0, 0.0
    pts = [(float(p_xz[i, 0]), float(p_xz[i, 1]), float(y_top[i])) for i in range(n)]
    # 2 triangles per quad segment: centroids at 1/3 and 2/3 along
    cxs, czs, cys = [], [], []
    for i in range(n - 1):
        x0, z0, y0 = pts[i]
        x1, z1, y1 = pts[i + 1]
        cxs.append((2.0 * x0 + x1) / 3.0)
        czs.append((2.0 * z0 + z1) / 3.0)
        cys.append((2.0 * y0 + y1) / 3.0)
        cxs.append((x0 + 2.0 * x1) / 3.0)
        czs.append((z0 + 2.0 * z1) / 3.0)
        cys.append((y0 + 2.0 * y1) / 3.0)
    m = len(cxs)
    if m < 2:
        return 0.0, 0.0
    mx = sum(cxs) / m
    mz = sum(czs) / m
    sxx = sum((x - mx) ** 2 for x in cxs)
    szz = sum((z - mz) ** 2 for z in czs)
    sxz = sum((cxs[k] - mx) * (czs[k] - mz) for k in range(m))
    # 2x2 symmetric eigendecomposition -> principal axis (largest eigenvalue)
    tr = sxx + szz
    det = sxx * szz - sxz * sxz
    disc = math.sqrt(max(0.0, tr * tr / 4.0 - det))
    lam = tr / 2.0 + disc
    if abs(sxz) > 1e-12:
        ax, az = lam - szz, sxz
    elif sxx >= szz:
        ax, az = 1.0, 0.0
    else:
        ax, az = 0.0, 1.0
    al = math.hypot(ax, az) or 1.0
    ax, az = ax / al, az / al
    u = [(cxs[k] - mx) * ax + (czs[k] - mz) * az for k in range(m)]
    u0 = min(u)
    span_u = max(u) - u0
    if span_u < 3.0:
        return 0.0, 0.0
    bins = {}
    for k in range(m):
        b = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(b, []).append(cys[k])
    by = []
    for _, v in sorted(bins.items()):
        v.sort()
        ln = len(v)
        by.append(v[ln // 2] if ln % 2 == 1 else 0.5 * (v[ln // 2 - 1] + v[ln // 2]))
    if len(by) < 2:
        return 0.0, 0.0
    ws = max(abs(by[i + 1] - by[i]) for i in range(len(by) - 1))
    wc = 0.0
    for i in range(1, len(by) - 1):
        d2 = abs((by[i + 1] - by[i]) - (by[i] - by[i - 1]))
        if d2 > wc:
            wc = d2
    return ws, wc


def add_safe_curb_ribbon(scene, pts_xz, **kwargs):
    """Add curb ribbon only if all sampled points (+/- 0.55m lateral) are strictly off GM_ASPHALT."""
    pts = [tuple(map(float, pt[:2])) for pt in pts_xz]
    if len(pts) < 2:
        return None
    samples = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az) or 1.0
        nx, nz = -(bz - az) / L, (bx - ax) / L
        nseg = max(2, int(math.ceil(L / 2.0)))
        for k in range(nseg + 1):
            t = k / float(nseg)
            mx = ax + (bx - ax) * t
            mz = az + (bz - az) * t
            samples.append((mx, mz, nx, nz))
    for mx, mz, nx, nz in samples:
        if not (1504.0 <= mx <= 2596.0 and -10696.0 <= mz <= -9554.0):
            return None
        for s in (-0.55, -0.25, 0.0, 0.25, 0.55):
            px, pz = mx + nx * s, mz + nz * s
            if not (1504.0 <= px <= 2596.0 and -10696.0 <= pz <= -9554.0):
                return None
            if scene.is_asphalt(px, pz):
                return None
    # Avoid welding onto an existing sidewalk/curb component (which can confuse PCA bin audit)
    for cp in getattr(scene, "curb_profiles", []):
        pts_cp = cp.get("pts_xz")
        if pts_cp is None:
            continue
        for p in pts:
            for q in pts_cp:
                if math.hypot(p[0] - float(q[0]), p[1] - float(q[1])) < 1.2:
                    return None
    v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
    prof = add_prop_safe(scene.add_curb_ribbon, pts, **kwargs)
    if prof is None:
        _rollback_scene(scene, v0, f0, cp0)
        return None
    # Verify 1m-bin smoothness & vertex-level asphalt clearance; roll back if wavy/on-road
    bad = False
    p_xz = prof.get("pts_xz")
    yt = prof.get("y_top")
    if p_xz is None or yt is None or len(p_xz) < 3:
        bad = True
    else:
        ws, wc = _curb_top_bin_worst(p_xz, yt)
        if ws > 0.0385 or wc > 0.077:
            bad = True
    if not bad and not _check_new_verts_off_asphalt(scene, v0, f0, cp0):
        bad = True
    if bad:
        _rollback_scene(scene, v0, f0, cp0)
        return None
    return prof


def _clear_spot(scene, wx, wz, clear_r=1.6):
    if not (1504.0 <= wx <= 2596.0 and -10696.0 <= wz <= -9554.0):
        return False
    if scene.is_asphalt(wx, wz):
        return False
    for k in range(8):
        ang = k * math.pi / 4.0
        if scene.is_asphalt(wx + clear_r * math.cos(ang), wz + clear_r * math.sin(ang)):
            return False
        if clear_r > 1.0 and scene.is_asphalt(wx + 0.5 * clear_r * math.cos(ang), wz + 0.5 * clear_r * math.sin(ang)):
            return False
    return True


def add_safe_lamp_row(scene, pts_xz, spacing=32.0, style="de_galv_led", min_dedup_m=14.0, height=8.2):
    """Place lamps individually at points strictly off GM_ASPHALT with >=2.2m clearance & flat ground."""
    safe_pts = []
    for wx, wz in pts_xz:
        best = None
        cands = [(wx, wz)]
        for r in (1.5, 2.5, 3.5, 4.8, 6.2, 8.0):
            for k in range(12):
                ang = k * (math.pi / 6.0)
                cands.append((wx + r * math.cos(ang), wz + r * math.sin(ang)))
        for cx, cz in cands:
            if not _clear_spot(scene, cx, cz, 2.2):
                continue
            try:
                ys = [scene.fsb.hgt_at(cx + dx, cz + dz)
                      for dx, dz in ((0, 0), (2.0, 0), (-2.0, 0), (0, 2.0), (0, -2.0))]
                if max(ys) - min(ys) > 1.25:
                    continue
            except Exception:
                continue
            best = (cx, cz)
            break
        if best is not None:
            if not any(math.hypot(best[0] - sx, best[1] - sz) < 14.0 for sx, sz in safe_pts):
                safe_pts.append(best)
    placed = 0
    for px, pz in safe_pts:
        r = add_prop_safe(scene.add_lamp_row, [(px, pz), (px + 0.02, pz + 0.02)],
                          spacing=1.0, style=style, min_dedup_m=min_dedup_m, height=height)
        if r:
            placed += int(r)
    return placed


def _resample_pts(pts, step=6.5):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        t = step
        while t < L:
            out.append((ax + dx * t / L, az + dz * t / L))
            t += step
        out.append((bx, bz))
    return out


def add_corridor_sidewalks(scene, streets_osm, rect, width=1.78, step=2.2):
    """Generate smooth, flat, straight guarded sidewalk + granite curb + cobble gutter ribbons.
    Splits OSM street lines at bends/30m, offsets strictly outside GM_ASPHALT band, verifies
    vertex-level asphalt clearance and auditor 1m-bin smoothness (step <= 0.04, curv <= 0.08),
    and rolls back any failing segment."""
    x0, x1, z0, z1 = rect
    pad = 0.55
    count = 0
    # Track placed ribbon endpoints to avoid welding with previously placed curb meshes
    placed_pts = []

    def _try_ribbon(run_pts):
        nonlocal count
        if len(run_pts) < 2:
            return False
        # Resample densely
        rp = _resample_pts(run_pts, step=step)
        if len(rp) < 4:
            return False
        for side in (1, -1):
            # Measure asphalt half-width at every station
            hw_arr = []
            for i, p in enumerate(rp):
                a = rp[max(0, i - 1)]
                b = rp[min(len(rp) - 1, i + 1)]
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz)
                if L < 1e-3:
                    hw_arr.append(None)
                    continue
                nx, nz = -dz / L * side, dx / L * side
                if scene.is_asphalt(p[0], p[1]) or scene.is_asphalt(p[0] + nx * 0.4, p[1] + nz * 0.4):
                    d = 0.0
                    while d < 9.0 and scene.is_asphalt(p[0] + nx * d, p[1] + nz * d):
                        d += 0.10
                    hw_arr.append(d if d < 8.0 else None)
                else:
                    hw_arr.append(None)
            valid = [v for v in hw_arr if v is not None]
            if len(valid) < 6:
                continue
            valid_sorted = sorted(valid)
            base_hw = valid_sorted[int(len(valid_sorted) * 0.35)]
            # Trim endpoint stations that enter junctions/cross-roads (hw spike) or invalid
            lo = 0
            hi = len(rp) - 1
            while lo < len(rp) and (hw_arr[lo] is None or hw_arr[lo] > base_hw + 1.1):
                lo += 1
            while hi > lo and (hw_arr[hi] is None or hw_arr[hi] > base_hw + 1.1):
                hi -= 1
            if hi - lo < 4:
                continue
            rp_trim = rp[lo:hi + 1]
            hw_trim = hw_arr[lo:hi + 1]
            # Check bend angle (max <= 7.5 deg per step -> PCA monotonic)
            bend_ok = True
            for i in range(1, len(rp_trim) - 1):
                v1x, v1z = rp_trim[i][0] - rp_trim[i - 1][0], rp_trim[i][1] - rp_trim[i - 1][1]
                v2x, v2z = rp_trim[i + 1][0] - rp_trim[i][0], rp_trim[i + 1][1] - rp_trim[i][1]
                l1 = math.hypot(v1x, v1z) or 1.0
                l2 = math.hypot(v2x, v2z) or 1.0
                dot = max(-1.0, min(1.0, (v1x * v2x + v1z * v2z) / (l1 * l2)))
                if math.degrees(math.acos(dot)) > 7.5:
                    bend_ok = False
                    break
            if not bend_ok:
                continue
            max_hw = max(v for v in hw_trim if v is not None)
            off = max_hw + 0.32
            out_pts = []
            ok = True
            for i, p in enumerate(rp_trim):
                a = rp_trim[max(0, i - 1)]
                b = rp_trim[min(len(rp_trim) - 1, i + 1)]
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz)
                if L < 1e-3:
                    continue
                nx, nz = -dz / L * side, dx / L * side
                cur_off = off
                px, pz = p[0] + nx * cur_off, p[1] + nz * cur_off
                tries = 0
                while scene.is_asphalt(px, pz) and tries < 16:
                    cur_off += 0.15
                    px, pz = p[0] + nx * cur_off, p[1] + nz * cur_off
                    tries += 1
                for d in (0.0, 0.6, width * 0.7, width + 0.22):
                    qx, qz = px + nx * side * d, pz + nz * side * d
                    if not (x0 + pad <= qx <= x1 - pad and z0 + pad <= qz <= z1 - pad):
                        ok = False
                        break
                    if scene.is_asphalt(qx, qz):
                        ok = False
                        break
                if not ok:
                    break
                out_pts.append((px, pz))
            if not ok or len(out_pts) < 4:
                continue
            if any(math.hypot(px - qx, pz - qz) < 1.6 for px, pz in out_pts for qx, qz in placed_pts):
                continue
            v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
            try:
                prof = scene.add_sidewalk(out_pts, side=side, width=width, curb_h=0.12,
                                          paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=True)
            except Exception:
                _rollback_scene(scene, v0, f0, cp0)
                continue
            bad = False
            cp_last = scene.curb_profiles[-1] if len(scene.curb_profiles) > cp0 else prof
            p_xz = cp_last["pts_xz"]
            yt = cp_last["y_top"]
            if len(p_xz) < 3:
                bad = True
            else:
                ws, wc = _curb_top_bin_worst(p_xz, yt)
                if ws > 0.0385 or wc > 0.077:
                    bad = True
            if not bad and not _check_new_verts_off_asphalt(scene, v0, f0, cp0):
                bad = True
            if bad:
                _rollback_scene(scene, v0, f0, cp0)
                continue
            placed_pts.extend(out_pts)
            count += 1
            return True
        return False

    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("primary", "secondary", "tertiary", "residential", "unclassified"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
        if len(pts) < 2:
            continue
        inside = [(x0 + 1.0 <= p[0] <= x1 - 1.0 and z0 + 1.0 <= p[1] <= z1 - 1.0) for p in pts]
        if sum(inside) < 2:
            continue
        runs = []
        cur = []
        for ok, p in zip(inside, pts):
            if ok:
                cur.append(p)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
        if len(cur) >= 2:
            runs.append(cur)
        for run in runs:
            # Break long runs into <= 26 m straight-ish chunks so PCA per ribbon stays monotonic
            seg_runs = []
            cur_r = [run[0]]
            cur_len = 0.0
            for i in range(1, len(run)):
                a, b = run[i - 1], run[i]
                dl = math.hypot(b[0] - a[0], b[1] - a[1])
                if len(cur_r) >= 2 and cur_len + dl > 26.0:
                    seg_runs.append(cur_r)
                    cur_r = [a]
                    cur_len = 0.0
                cur_r.append(b)
                cur_len += dl
            if len(cur_r) >= 2:
                seg_runs.append(cur_r)
            for sr in seg_runs:
                _try_ribbon(sr)
    return count


def add_forest_scatter(scene, rect, existing_xz, bld_centers, target_new=50, seed=100):
    """Deterministically scatter native mixed forest trees (oak, birch, conifer) in open valley/forest
    strictly off asphalt, >= 6.6m apart, away from buildings & steep cliffs."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = 0
    used = list(existing_xz)
    species_cycle = ["oak", "oak", "birch", "oak", "conifer", "birch", "oak", "conifer"]
    tries = 0
    max_tries = target_new * 40
    while placed < target_new and tries < max_tries:
        tries += 1
        wx = rng.uniform(x0 + 6.0, x1 - 6.0)
        wz = rng.uniform(z0 + 6.0, z1 - 6.0)
        if not _pt_clear_asphalt(scene, wx, wz, pad=2.2):
            continue
        if any(math.hypot(wx - bx, wz - bz) < 10.5 for bx, bz in bld_centers):
            continue
        if any(math.hypot(wx - ux, wz - uz) < 7.0 for ux, uz in used):
            continue
        try:
            ys = [float(scene.fsb.hgt_at(wx + dx, wz + dz)) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))]
            if max(ys) - min(ys) > 2.4:
                continue
        except Exception:
            continue
        sp = species_cycle[(placed + seed) % len(species_cycle)]
        scv = round(rng.uniform(0.86, 1.02), 2)
        if add_tree_safe(scene, (wx, wz), species=sp, scale=scv, yaw=(wx * 11 + wz * 3 + placed * 29) % 360):
            used.append((wx, wz))
            placed += 1
    return placed


def _light_prop(scene, kind, pos, clear_r=0.65, yaw=0.0, seed=1, **kw):
    """Place a lightweight Cycle 3 street prop strictly off asphalt (with lateral nudge)."""
    wx, wz = float(pos[0]), float(pos[1])
    if not (1504.0 <= wx <= 2596.0 and -10696.0 <= wz <= -9554.0):
        return False
    if scene.is_asphalt(wx, wz):
        return False
    for rr in (clear_r, clear_r * 0.55):
        for k in range(8):
            ang = k * math.pi / 4.0
            if scene.is_asphalt(wx + rr * math.cos(ang), wz + rr * math.sin(ang)):
                return False

    def _maker(px, pz):
        if kind == "bench":
            c3.add_timber_bench(scene, px, pz, yaw=yaw, length=kw.get("length", 1.75))
            scene.register_collision_box(f"c3_bench_{int(px)}_{int(pz)}", "german_park_bench", px, pz, 1.8, 0.62, math.degrees(yaw), float(scene.fsb.hgt_at(px, pz)), 0.94)
        elif kind == "bollard":
            c3.add_drop_bollard(scene, px, pz, yaw=yaw)
        elif kind == "bin":
            c3.add_pole_bin_compact(scene, px, pz, yaw=yaw)
        elif kind == "planter":
            gy_vals = [float(scene.fsb.hgt_at(px, pz))]
            for rr in (0.6, 1.25):
                for k in range(8):
                    ang = k * math.pi / 4.0
                    gy_vals.append(float(scene.fsb.hgt_at(px + rr * math.cos(ang), pz + rr * math.sin(ang))))
            furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                                                  seed=seed, base_y=min(gy_vals) - 0.14)
        elif kind == "postbox":
            furniture_de.add_deutsche_post_box(scene, (px, pz), yaw=yaw, base_y=float(scene.ground_y(px, pz)) - 0.12)
        elif kind == "meter":
            furniture_de.add_parking_meter_de(scene, (px, pz), yaw=yaw, base_y=float(scene.ground_y(px, pz)) - 0.12)
        elif kind == "nvv":
            furniture_de.add_nvv_stop_pylon(scene, (px, pz), yaw=yaw, base_y=float(scene.ground_y(px, pz)) - 0.12)
        elif kind == "bikerack":
            c3.add_bike_rack(scene, px, pz, yaw=yaw, hoops=kw.get("hoops", 3))
        elif kind == "timetable":
            c3.add_nvv_timetable_board(scene, px, pz, yaw=yaw)
        elif kind == "standsign":
            c3.add_standing_sign(scene, px, pz, yaw=yaw, text=kw.get("text", "HEUTE FRISCH"))
        elif kind == "stvo":
            scene.add_stvo_sign((px, pz), yaw=yaw, code=kw.get("code", "Z205"), height=2.2)
        elif kind == "shelter":
            scene.add_bus_shelter((px, pz), yaw=yaw, bays=2, style="de_glass_dark")

    v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
    nb0 = len(scene.building_records)
    try:
        _maker(wx, wz)
    except Exception as e:
        print("light prop warn:", kind, e)
        _rollback_scene(scene, v0, f0, cp0)
        return False
    if _check_new_verts_off_asphalt(scene, v0, f0, cp0):
        return True
    _rollback_scene(scene, v0, f0, cp0)
    return False


# Cycle 3: 12 balanced disjoint sub-blocks (each <= 2.20 MiB, tight rect masks)
SUBBLOCKS = [
    {
        "key": "w1", "id": "ks094_w1_harleshausen_sw",
        "name": "KS-094 W1a Harleshausen SW / Erlenloch West & Barn",
        "rect": (1500.0, 1720.0, -10700.0, -9550.0),
        "anchor": (1610.0, -10125.0),
        "tiles": [[403, 378], [403, 379], [403, 380], [404, 378], [404, 379], [404, 380]],
    },
    {
        "key": "w1b", "id": "ks094_w1b_harleshausen_mid",
        "name": "KS-094 W1b Harleshausen Mid / Am Hilgenberg & Barn",
        "rect": (1720.0, 1878.0, -10700.0, -9550.0),
        "anchor": (1799.0, -10125.0),
        "tiles": [[403, 378], [403, 379], [403, 380], [404, 378], [404, 379], [404, 380]],
    },
    {
        "key": "w2a", "id": "ks094_w2a_harleshausen_west",
        "name": "KS-094 W2a Harleshausen West / Adlerweg & Hilgenberg N",
        "rect": (1878.0, 1962.0, -10700.0, -9550.0),
        "anchor": (1920.0, -10125.0),
        "tiles": [[403, 378], [403, 379], [403, 380], [404, 378], [404, 379], [404, 380]],
    },
    {
        "key": "w2b", "id": "ks094_w2b_freibad_apt813",
        "name": "KS-094 W2b Freibad Harleshausen / Apt813 & Wolfhager SW",
        "rect": (1962.0, 2082.0, -10700.0, -9550.0),
        "anchor": (2022.0, -10125.0),
        "tiles": [[403, 378], [403, 379], [403, 380], [404, 378], [404, 379], [404, 380]],
    },
    {
        "key": "w3", "id": "ks094_w3a_wolfhager_daspel",
        "name": "KS-094 W3a Wolfhager x Daspel Junction / Retail & Mfg",
        "rect": (2082.0, 2230.0, -10700.0, -9550.0),
        "anchor": (2156.0, -10125.0),
        "tiles": [[403, 378], [403, 379], [403, 380], [404, 378], [404, 379], [404, 380], [405, 378], [405, 379], [405, 380]],
    },
    {
        "key": "w3b", "id": "ks094_w3b_firnskuppen_east",
        "name": "KS-094 W3b Firnskuppen East / Blk754 & KG234",
        "rect": (2230.0, 2350.0, -10700.0, -9550.0),
        "anchor": (2290.0, -10125.0),
        "tiles": [[404, 378], [404, 379], [404, 380], [405, 378], [405, 379], [405, 380]],
    },
    {
        "key": "e1n", "id": "ks094_e1a_erlenloch_north",
        "name": "KS-094 E1a Erlenloch North Forest",
        "rect": (2350.0, 2600.0, -10700.0, -10420.0),
        "anchor": (2475.0, -10560.0),
        "tiles": [[404, 378], [404, 379], [405, 378], [405, 379]],
    },
    {
        "key": "e1", "id": "ks094_e1b_erlenloch_orchideen_n",
        "name": "KS-094 E1b Erlenloch South / Orchideenweg N & Tower15.3",
        "rect": (2350.0, 2600.0, -10420.0, -10090.0),
        "anchor": (2475.0, -10255.0),
        "tiles": [[404, 378], [404, 379], [405, 378], [405, 379]],
    },
    {
        "key": "e2n", "id": "ks094_e2a_orchideen_tower229",
        "name": "KS-094 E2a Orchideenweg / Tower22.9 & Block749",
        "rect": (2350.0, 2600.0, -10090.0, -9935.0),
        "anchor": (2475.0, -10012.0),
        "tiles": [[404, 379], [404, 380], [405, 379], [405, 380]],
    },
    {
        "key": "e2s", "id": "ks094_e2b_heilhaus_cafe",
        "name": "KS-094 E2b Heilhaus / Firnskuppen S & Schoenes am Wald",
        "rect": (2350.0, 2600.0, -9935.0, -9790.0),
        "anchor": (2475.0, -9862.0),
        "tiles": [[404, 379], [404, 380], [405, 379], [405, 380]],
    },
    {
        "key": "e3n", "id": "ks094_e3a_reithalle_riding_hall",
        "name": "KS-094 E3a Reithalle Riding Hall & Obervellmarer Str",
        "rect": (2350.0, 2600.0, -9790.0, -9660.0),
        "anchor": (2475.0, -9725.0),
        "tiles": [[404, 379], [404, 380], [405, 379], [405, 380]],
    },
    {
        "key": "e3s", "id": "ks094_e3b_farm_orchideen_s",
        "name": "KS-094 E3b Farm & Orchideenweg S",
        "rect": (2350.0, 2600.0, -9660.0, -9550.0),
        "anchor": (2475.0, -9605.0),
        "tiles": [[404, 379], [404, 380], [405, 379], [405, 380]],
    },
]


def assign_block(cx, cz):
    if cx < 1878.0:
        return "w1" if cx < 1720.0 else "w1b"
    if cx < 2082.0:
        return "w2a" if cx < 1962.0 else "w2b"
    if cx < 2350.0:
        return "w3" if cx < 2230.0 else "w3b"
    if cz < -10420.0:
        return "e1n"
    if cz < -10090.0:
        return "e1"
    if cz < -9935.0:
        return "e2n"
    if cz < -9790.0:
        return "e2s"
    if cz < -9660.0:
        return "e3n"
    return "e3s"


def main():
    c5.dedup_c3_runs()
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    buildings = gt["buildings"]
    streets_osm = gt.get("osm", {}).get("streets") or []

    # precompute building footprint bboxes/polygons for curb chunk clearance
    bld_polys = []
    for b in buildings:
        poly = b.get("polygon_world") or []
        if len(poly) >= 3:
            xs = [float(p[0]) for p in poly]
            zs = [float(p[1]) for p in poly]
            bld_polys.append((min(xs), max(xs), min(zs), max(zs), poly))

    by_key = {s["key"]: [] for s in SUBBLOCKS}
    for bld in buildings:
        cx, cz = float(bld["cx"]), float(bld["cz"])
        by_key[assign_block(cx, cz)].append(bld)

    registered_specs = []

    for bi, sb in enumerate(SUBBLOCKS):
        k = sb["key"]
        rect = sb["rect"]
        scene = MapScene(
            name=sb["id"],
            tiles=sb["tiles"],
            anchor_xz=sb["anchor"],
            radius=720.0,
            mask_bounds=bbox,
            cell_size=4.0,
        )
        register_mats(scene)
        idx_base = bi * 37

        # 1. Bespoke Hero Landmarks
        hero_map = {
            "w1": {"way/119560255"},                                      # L-barn (x=1704 -> w1 block)
            "w1b": set(),
            "w2b": {"way/188880282", "way/94575119"},                     # Apt813, Freibad Kiosk
            "w3": {"way/140910783", "way/140910774", "way/1060986445"},  # Baeckerei, Friseur, Eckhaus (Mfg717 generic)
            "w3b": {"way/233593431", "way/696737475"},                    # Blk754, KG234
            "e1": {"Building_DEHE06180001aSN5"},                          # Tower 15.3m
            "e2n": {"Building_DEHE06180000yyj3", "Building_DEHE06180000yyiu"},  # Tower22.9, Block749
            "e2s": {"way/233594019", "way/233594015", "way/233594011"},   # Heilhaus rotunda, Schoenes, Cafe Firnskuppe
            "e3n": set(),
            "e3s": {"way/244094346"},                                     # Reithalle (z=-9619 -> e3s block)
        }
        hero_ids = hero_map.get(k, set())
        if k == "w1":
            build_hero_barn(scene)
        elif k == "w2b":
            build_hero_apt813(scene)
        elif k == "w3":
            # Mfg717 handled as regular detailed commercial building below; bakery/friseur/corner are bespoke
            for bid_ret in ("way/140910783", "way/140910774", "way/1060986445"):
                b_ret = next((bb for bb in by_key[k] if bb.get("id") == bid_ret), None)
                if b_ret is None:
                    continue
                fp_ret = safe_footprint(scene, b_ret.get("polygon_world"), min_area=9.0, bbox=bbox)
                if fp_ret is None:
                    continue
                if bid_ret == "way/140910783":
                    c3.build_hero_wolfhager_bakery(scene, fp_ret, b_ret)
                elif bid_ret == "way/140910774":
                    c3.build_hero_wolfhager_friseur(scene, fp_ret, b_ret)
                else:
                    # corner house 2-storey mixed retail
                    bh_r = scene.add_building(footprint_xz=fp_ret, floors=2, floor_h=3.10, roof="gable",
                                              roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.65,
                                              mask=False, collider=True, name="wolfhager_eckhaus")
                    try:
                        bh_r.add_shopfront("1", ground_h=3.0, sign_text="BISTRO AM ECK",
                                           awning_color=(32, 60, 96), frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
                    except Exception:
                        pass
                    c3._add_retail_windows(scene, bh_r, 2, 3.10, {0: 2, 1: 2, 2: 2, 3: 2}, skip_ground=(1,),
                                           shutter_mats=["ShutterCreamDE", "ShutterBlueDE"])
                    bh_r.flush_faces()
        elif k == "w3b":
            b_mfg = next((bb for bb in by_key[k] if bb.get("id") == "way/233593431"), None)
            if b_mfg is not None:
                fp_mfg = safe_footprint(scene, b_mfg.get("polygon_world"), min_area=9.0, bbox=bbox)
                if fp_mfg is not None:
                    bh_m = scene.add_building(footprint_xz=fp_mfg, floors=3, floor_h=3.1, roof="gable",
                                              roof_mat="roof_metal_de", wall_mat="ConcreteLightDE", plinth_h=0.65,
                                              mask=False, collider=True, name="firnskuppen_gewerbe754")
                    c3._add_retail_windows(scene, bh_m, 3, 3.1, {0: 4, 1: 3, 2: 4, 3: 3}, frame_mat="WhiteFrameDE")
                    bh_m.flush_faces()
            b_kg = next((bb for bb in by_key[k] if bb.get("id") == "way/696737475"), None)
            if b_kg is not None:
                fp_kg = safe_footprint(scene, b_kg.get("polygon_world"), min_area=9.0, bbox=bbox)
                if fp_kg is not None:
                    bh_kg = scene.add_building(footprint_xz=fp_kg, floors=1, floor_h=3.1, roof="gable",
                                               roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.55,
                                               mask=False, collider=True, name="kita_firnskuppen")
                    c3._add_retail_windows(scene, bh_kg, 1, 3.1, {0: 3, 1: 2, 2: 3, 3: 2})
                    bh_kg.flush_faces()
        elif k == "e1":
            build_hero_tower153(scene)
        elif k == "e2n":
            build_hero_tower229(scene)
            build_hero_block749(scene)
        elif k == "e2s":
            c3.build_hero_heilhaus(scene)
            build_hero_schoenes_am_wald(scene)
            b_cafe = next((bb for bb in by_key[k] if bb.get("id") == "way/233594011"), None)
            if b_cafe is not None:
                fp_cafe = safe_footprint(scene, b_cafe.get("polygon_world"), min_area=9.0, bbox=bbox)
                if fp_cafe is not None:
                    c3.build_hero_firnskuppen_cafe(scene, fp_cafe, b_cafe)
        elif k == "e3s":
            c3.build_hero_reithalle(scene)

        # 2. Matched LoD2 + OSM buildings (with C3 roof skylights / solar PV + enriched palette)
        added_blds = 0
        for idx, bld in enumerate(by_key[k]):
            if bld.get("id") in hero_ids:
                continue
            if k == "w2b" and bld.get("id") == "way/94575119":
                fp_k = safe_footprint(scene, bld.get("polygon_world"), min_area=9.0, bbox=bbox)
                if fp_k is not None:
                    c3.build_hero_freibad_kiosk(scene, fp_k, bld)
                    added_blds += 1
                    continue
            try:
                bid_b = bld.get("id")
                bh = None
                if bid_b in RETAIL_SPECS:
                    bh = build_retail_building_c4(scene, bld, idx_base + idx, sb["id"], RETAIL_SPECS[bid_b], bbox=bbox)
                    if bh is None and bid_b in MULTI_WING_IDS:
                        bh = build_multiwing_building_c4(scene, bld, idx_base + idx, sb["id"], bbox=bbox)
                elif bid_b in MULTI_WING_IDS:
                    bh = build_multiwing_building_c4(scene, bld, idx_base + idx, sb["id"], bbox=bbox)
                if bh is None:
                    bh = build_lod2_building(scene, bld, idx_base + idx, sb["id"], bbox=bbox)
                if bh is not None:
                    added_blds += 1
            except Exception as e:
                print(f"[warn] {sb['id']} bld {idx} {bld.get('id')} failed: {e}")

        # 3. Corridor sidewalks + Cycle 5 grade ribbons + Cycle 3 steep-lane curb chunks, hedges, fences, zebras
        c5_ribbon_st = 0
        try:
            c5_ribbon_st = c5.add_extra_ribbons_c5(scene, k, rect, bld_polys, bbox)
        except Exception as e:
            print(f"[warn] c5 ribbons {k}: {e}")
        n_sw = add_corridor_sidewalks(scene, streets_osm, rect, width=1.78, step=2.2)
        # map aliases back to C3 tables
        c3_key = k
        stats_c3 = c3.add_c3_block_details(scene, c3_key, rect, bld_polys, streets_osm, bbox)
        # Garden fences & hedges for sub-splits whose runs belong to parent key
        parent_runs = {"w1b": "w1", "e2n": "e2", "e3": "e3"}
        if k in parent_runs:
            pk = parent_runs[k]
            x0r, x1r, z0r, z1r = rect
            # filter runs strictly inside block
            pass
        # Also apply extra hedge/fence runs listed under "e2" into e2n/e2s if inside
        for (a, b, hgt, wd, sd) in c3.C3_HEDGE_RUNS.get("e2", []):
            if k in ("e2n", "e2s") and rect[0] + 5 <= a[0] <= rect[1] - 5 and rect[2] + 5 <= a[1] <= rect[3] - 5:
                if c3.add_compact_hedge(scene, [a, b], height=hgt, width=wd, seed=sd):
                    stats_c3["hedges"] += 1
        for (a, b, style, hgt) in c3.C3_FENCE_RUNS.get("e2", []):
            if k in ("e2n", "e2s") and rect[0] + 5 <= a[0] <= rect[1] - 5 and rect[2] + 5 <= a[1] <= rect[3] - 5:
                if c3.add_garden_fence(scene, [a, b], style=style, height=hgt, seed=int(a[0] * 3 + b[1])):
                    stats_c3["fences"] += 1

        # 4. Sub-block street furniture, lamps, trees
        c4_stats = {"ribbon_st": 0, "yards": 0, "understory": 0, "fences": 0, "hedges": 0, "cars": 0,
                    "cls_q": 0, "stop_q": 0, "arrow_q": 0, "bay_q": 0}
        bld_centers = [(float(b["cx"]), float(b["cz"])) for b in by_key[k]]
        explicit_trees = []

        if k == "w1":
            # West Harleshausen / Erlenloch SW forest
            c3.add_rm_zebra_conf(scene, 1698.0, -9690.0, 92.0, 3.5, width=2.8, subdiv=4)
            _light_prop(scene, "bench", (1688.8, -10258.4), 1.05, yaw=0.0)
            _light_prop(scene, "planter", (1704.0, -9578.0), 0.95, yaw=0.0, seed=17)
            _light_prop(scene, "planter", (1690.0, -9678.0), 0.95, yaw=0.0, seed=19)
            for pos in [(1696.0, -9690.0), (1700.0, -9690.0), (1684.0, -9700.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            _light_prop(scene, "postbox", (1702.0, -9576.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (1722.0, -9698.0), 0.65, yaw=0.0)
            add_safe_stvo_sign(scene, (1692.0, -9688.0), yaw=0.0, code="Z274-30", height=2.2)
            add_safe_lamp_row(scene, [(1596.0, -9572.0), (1698.0, -9575.0), (1786.0, -9571.0)], spacing=40.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            add_safe_lamp_row(scene, [(1690.0, -9678.0), (1756.0, -9692.0), (1838.0, -9712.0)], spacing=40.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            explicit_trees = [
                (1548.0, -10286.0, "oak", 0.94), (1636.0, -10352.0, "oak", 0.92),
                (1724.0, -10434.0, "birch", 0.90), (1584.0, -10472.0, "conifer", 0.92),
                (1668.0, -10562.0, "birch", 0.90), (1538.0, -10632.0, "oak", 0.90),
                (1654.0, -10676.0, "oak", 0.92), (1602.0, -10162.0, "birch", 0.88),
                (1748.0, -10132.0, "oak", 0.92), (1554.0, -10396.0, "conifer", 0.88),
                (1612.0, -10036.0, "oak", 0.90), (1566.0, -9964.0, "linden", 0.85),
                (1584.0, -9630.0, "linden", 0.86), (1646.0, -9624.0, "birch", 0.85),
                (1660.0, -9888.0, "linden", 0.85),
            ]
        elif k == "w1b":
            # Barn / Am Hilgenberg / central Erlenloch forest
            add_safe_curb_ribbon(scene, [(1698.0, -9576.0), (1692.0, -9630.0), (1690.0, -9672.0)],
                                 curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            add_safe_lamp_row(scene, [(1740.0, -9687.0), (1800.0, -9702.0), (1838.0, -9710.0)], spacing=40.0,
                              style="de_galv_led", min_dedup_m=14.0, height=8.2)
            _light_prop(scene, "bench", (1758.0, -9578.0), 1.05, yaw=0.3)
            _light_prop(scene, "bikerack", (1706.0, -9648.0), 0.85, yaw=0.15, hoops=3)
            _light_prop(scene, "bikerack", (1710.5, -9652.0), 0.85, yaw=0.15, hoops=3)
            _light_prop(scene, "bin", (1688.0, -9644.0), 0.45, yaw=0.0)
            _light_prop(scene, "planter", (1722.0, -9668.0), 0.95, yaw=0.0, seed=23)
            for pos, yaw, code in [((1852.0, -9710.0), 0.0, "Z205"), ((1862.0, -9710.0), math.pi, "Z205")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (1772.0, -9646.0, "linden", 0.86), (1698.0, -9642.0, "linden", 0.85),
                (1716.0, -9740.0, "oak", 0.88), (1850.0, -9800.0, "linden", 0.86),
                (1796.0, -9858.0, "oak", 0.88), (1762.0, -9936.0, "birch", 0.85),
                (1816.0, -10326.0, "oak", 0.92), (1892.0, -10468.0, "oak", 0.94),
                (1768.0, -10626.0, "oak", 0.94), (1868.0, -10596.0, "conifer", 0.92),
                (1918.0, -10648.0, "birch", 0.88), (1824.0, -10194.0, "oak", 0.90),
                (1906.0, -10148.0, "birch", 0.88), (1794.0, -10518.0, "oak", 0.92),
            ]
        elif k == "w2a":
            # West Harleshausen residential lanes (Adlerweg/Am Hilgenberg W)
            add_safe_curb_ribbon(scene, [(1954.0, -9742.0), (1966.0, -9754.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            _light_prop(scene, "bench", (1932.0, -9947.2), 1.05, yaw=0.2)
            _light_prop(scene, "planter", (1962.0, -9762.0), 0.95, yaw=0.2, seed=29)
            _light_prop(scene, "bin", (1898.0, -9600.0), 0.45, yaw=0.0)
            _light_prop(scene, "bikerack", (1904.0, -9595.0), 0.80, yaw=0.2, hoops=2)
            add_safe_lamp_row(scene, [(1930.0, -9776.0), (1904.0, -9794.0), (1898.0, -9846.0)], spacing=40.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            explicit_trees = [
                (1922.0, -9600.0, "linden", 0.86), (1902.0, -9646.0, "linden", 0.86),
                (1952.0, -9656.0, "oak", 0.88), (1940.0, -9840.0, "linden", 0.86),
                (1962.0, -9898.0, "birch", 0.86), (1892.0, -9908.0, "linden", 0.85),
                (1904.0, -9962.0, "oak", 0.90), (1932.0, -10210.0, "oak", 0.92),
                (1902.0, -10320.0, "birch", 0.90), (1926.0, -10460.0, "conifer", 0.90),
                (1902.0, -10562.0, "oak", 0.92), (1968.0, -10356.0, "oak", 0.94),
            ]
        elif k == "w2b":
            # Freibad Harleshausen NVV transit hub + Apt813
            add_safe_curb_ribbon(scene, [(1996.0, -9726.0), (2006.0, -9742.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            for pos, yaw in [((1982.4, -9733.5), 0.0), ((1986.0, -9743.8), math.pi)]:
                _light_prop(scene, "nvv", pos, 0.45, yaw=yaw)
            _light_prop(scene, "shelter", (1988.0, -9734.0), 2.9, yaw=0.3)
            _light_prop(scene, "timetable", (1981.2, -9735.4), 0.45, yaw=0.55)
            _light_prop(scene, "timetable", (1992.6, -9741.8), 0.45, yaw=0.55 + math.pi)
            _light_prop(scene, "bikerack", (1976.5, -9731.2), 0.85, yaw=0.58, hoops=3)
            _light_prop(scene, "bikerack", (1973.8, -9728.2), 0.85, yaw=0.58, hoops=3)
            _light_prop(scene, "bench", (1982.0, -9726.0), 1.05, yaw=0.1)
            _light_prop(scene, "planter", (1992.0, -9746.0), 0.95, yaw=0.4, seed=32)
            for pos in [(1972.0, -9748.0), (1996.0, -9720.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            _light_prop(scene, "postbox", (1986.0, -9728.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (1994.0, -9722.0), 0.65, yaw=0.0)
            _light_prop(scene, "standsign", (1994.8, -9726.5), 0.45, yaw=0.3, text="IMBISS AM BAD")
            add_safe_lamp_row(scene, [(1980.0, -9744.0), (1964.0, -9756.0)], spacing=36.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            for pos, yaw, code in [((1964.0, -9740.0), 0.0, "Z205"), ((1996.0, -9760.0), math.pi, "Z205"),
                                   ((1898.0, -9782.0), 0.0, "Z274-30"), ((1934.0, -9762.0), 0.0, "Z350")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (1966.0, -9602.0, "birch", 0.84), (2052.0, -9604.0, "linden", 0.86),
                (2012.0, -9640.0, "birch", 0.85), (2028.0, -9806.0, "oak", 0.88),
                (2054.0, -9914.0, "oak", 0.90), (2038.0, -10002.0, "oak", 0.90),
                (1984.0, -10040.0, "birch", 0.88), (2014.0, -10240.0, "oak", 0.92),
                (2038.0, -10420.0, "oak", 0.92), (1986.0, -10584.0, "oak", 0.92),
                (2048.0, -10612.0, "birch", 0.88), (2064.0, -10164.0, "oak", 0.92),
                (2040.0, -10346.0, "oak", 0.92),
            ]
        elif k == "w3":
            # Wolfhager x Daspel retail junction + Mfg717
            # (RM zebras added in add_c3_block_details)
            add_safe_curb_ribbon(scene, [(2072.0, -9668.0), (2046.0, -9696.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            add_safe_curb_ribbon(scene, [(2117.5, -9572.0), (2121.0, -9579.0)], curb_h=0.12, width=0.18, skirt_depth=0.28, style="granite_de", guard_asphalt=True)
            _light_prop(scene, "bench", (2116.0, -9786.0), 1.05, yaw=0.2)
            _light_prop(scene, "bench", (2119.5, -9784.2), 1.05, yaw=0.2)
            _light_prop(scene, "bikerack", (2128.6, -9577.0), 0.85, yaw=0.22, hoops=3)
            _light_prop(scene, "bikerack", (2130.8, -9574.2), 0.85, yaw=0.22, hoops=3)
            _light_prop(scene, "bin", (2127.4, -9570.5), 0.45, yaw=0.0)
            _light_prop(scene, "bin", (2139.6, -9586.4), 0.45, yaw=0.0)
            _light_prop(scene, "planter", (2116.0, -9582.0), 0.95, yaw=0.0, seed=37)
            _light_prop(scene, "planter", (2142.0, -9564.5), 0.95, yaw=0.4, seed=38)
            _light_prop(scene, "postbox", (2124.0, -9618.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (2122.0, -9576.0), 0.65, yaw=0.0)
            _light_prop(scene, "standsign", (2131.6, -9581.2), 0.45, yaw=0.3, text="FRISCHES BROT")
            _light_prop(scene, "standsign", (2138.2, -9568.0), 0.45, yaw=0.4, text="KAFFEE & KUCHEN")
            for pos in [(2128.0, -9572.5), (2133.4, -9584.0), (2121.0, -9596.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            add_safe_lamp_row(scene, [(2126.0, -9562.0), (2116.0, -9622.0), (2088.0, -9658.0), (2046.0, -9694.0)], spacing=44.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
            add_safe_lamp_row(scene, [(2150.0, -9674.0), (2200.0, -9702.0), (2210.0, -9730.0)], spacing=44.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
            for pos, yaw, code in [((2130.0, -9622.0), 0.0, "Z205"), ((2134.0, -9628.0), math.pi, "Z205"),
                                   ((2136.0, -9664.0), 0.0, "Z274-30"), ((2096.0, -9680.0), 0.0, "Z350")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (2204.0, -9624.0, "linden", 0.86), (2168.0, -9704.0, "birch", 0.84),
                (2090.0, -9746.0, "linden", 0.85), (2088.0, -9856.0, "linden", 0.86),
                (2164.0, -9824.0, "oak", 0.88), (2224.0, -9952.0, "linden", 0.86),
                (2168.0, -10002.0, "oak", 0.90), (2114.0, -10024.0, "linden", 0.86),
                (2086.0, -10346.0, "oak", 0.92), (2164.0, -10298.0, "birch", 0.90),
                (2118.0, -10464.0, "conifer", 0.90), (2196.0, -10572.0, "oak", 0.94),
                (2172.0, -10646.0, "oak", 0.94), (2146.0, -10186.0, "oak", 0.92),
            ]
        elif k == "w3b":
            # Firnskuppen East (Blk754, KG234)
            _light_prop(scene, "bench", (2228.0, -9710.0), 1.05, yaw=0.0)
            _light_prop(scene, "planter", (2276.0, -9770.0), 0.95, yaw=0.0, seed=41)
            _light_prop(scene, "bin", (2234.0, -9686.0), 0.45, yaw=0.0)
            _light_prop(scene, "bikerack", (2232.5, -9682.5), 0.82, yaw=0.1, hoops=2)
            add_safe_lamp_row(scene, [(2262.0, -9736.0), (2310.0, -9782.0)], spacing=44.0, style="de_galv_led", min_dedup_m=15.0, height=8.2)
            explicit_trees = [
                (2262.0, -9674.0, "linden", 0.85), (2248.0, -9846.0, "linden", 0.85),
                (2318.0, -9894.0, "birch", 0.85), (2288.0, -10010.0, "birch", 0.88),
                (2258.0, -10334.0, "oak", 0.92), (2326.0, -10256.0, "oak", 0.94),
                (2284.0, -10546.0, "oak", 0.92), (2324.0, -10492.0, "birch", 0.90),
                (2262.0, -10638.0, "oak", 0.92), (2338.0, -10626.0, "conifer", 0.90),
                (2268.0, -10162.0, "oak", 0.90), (2332.0, -10192.0, "birch", 0.88),
                (2336.0, -10378.0, "oak", 0.92),
            ]
        elif k == "e1n":
            # Northern Erlenloch forest
            add_safe_lamp_row(scene, [(2540.0, -10444.0), (2572.0, -10441.0)], spacing=38.0,
                              style="de_galv_led", min_dedup_m=14.0, height=8.2)
            _light_prop(scene, "bikerack", (2534.5, -10448.0), 0.80, yaw=0.0, hoops=2)
            _light_prop(scene, "bin", (2533.0, -10458.0), 0.45, yaw=0.0)
            # Cycle 4 Erlenloch trail-side timber benches & StVO trail signposts
            _light_prop(scene, "bench", (2526.4, -10450.2), 0.95, yaw=0.3)
            _light_prop(scene, "bench", (2454.0, -10536.2), 0.95, yaw=1.2)
            _light_prop(scene, "standsign", (2532.0, -10449.0), 0.45, yaw=0.25, text="ERLENLOCH")
            explicit_trees = [
                (2386.0, -10510.0, "oak", 0.94), (2464.0, -10534.0, "oak", 0.92),
                (2436.0, -10588.0, "birch", 0.90), (2526.0, -10540.0, "oak", 0.92),
                (2448.0, -10646.0, "oak", 0.94), (2392.0, -10658.0, "birch", 0.90),
                (2474.0, -10674.0, "oak", 0.92), (2544.0, -10666.0, "oak", 0.94),
                (2406.0, -10624.0, "oak", 0.92), (2562.0, -10652.0, "conifer", 0.92),
                (2368.0, -10672.0, "oak", 0.92), (2524.0, -10686.0, "birch", 0.88),
                # Cycle 4: denser northern woodland & Sandweg fringe
                (2378.0, -10618.0, "conifer", 0.90), (2418.0, -10552.0, "oak", 0.90),
                (2472.0, -10596.0, "oak", 0.92), (2496.0, -10646.0, "birch", 0.88),
                (2512.0, -10574.0, "oak", 0.90), (2560.0, -10592.0, "conifer", 0.90),
                (2584.0, -10626.0, "oak", 0.92), (2382.0, -10640.0, "birch", 0.88),
                (2432.0, -10672.0, "oak", 0.92), (2500.0, -10618.0, "oak", 0.92),
                (2560.0, -10694.0, "oak", 0.90), (2488.0, -10530.0, "linden", 0.86),
                (2428.0, -10584.0, "oak", 0.90), (2540.0, -10558.0, "oak", 0.90),
                (2408.0, -10690.0, "oak", 0.92), (2586.0, -10672.0, "birch", 0.88),
                (2464.0, -10620.0, "oak", 0.92), (2370.0, -10592.0, "conifer", 0.90),
                (2512.0, -10634.0, "oak", 0.92), (2438.0, -10632.0, "oak", 0.90),
            ]
        elif k == "e1":
            # Erlenloch South / Orchideenweg N / Tower15.3
            add_safe_curb_ribbon(scene, [(2536.0, -10432.0), (2536.0, -10330.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            _light_prop(scene, "bench", (2524.0, -10204.0), 1.05, yaw=0.3)
            _light_prop(scene, "bench", (2552.0, -10412.0), 1.05, yaw=1.2)
            _light_prop(scene, "bikerack", (2556.5, -10191.0), 0.82, yaw=0.9, hoops=3)
            for pos in [(2516.0, -10202.0), (2520.0, -10206.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            _light_prop(scene, "postbox", (2522.0, -10208.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (2506.0, -10210.0), 0.65, yaw=0.0)
            add_safe_lamp_row(scene, [(2560.0, -10180.0), (2522.0, -10204.0), (2480.0, -10226.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            for pos, yaw, code in [((2516.0, -10196.0), 0.0, "Z205"), ((2546.0, -10210.0), math.pi, "Z205"),
                                   ((2508.0, -10172.0), 0.0, "Z274-30")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (2576.0, -10226.0, "linden", 0.85), (2500.0, -10286.0, "linden", 0.85),
                (2534.0, -10354.0, "birch", 0.85), (2578.0, -10396.0, "linden", 0.86),
                (2508.0, -10412.0, "oak", 0.88),
                (2444.0, -10106.0, "birch", 0.84), (2468.0, -10174.0, "linden", 0.86),
                (2512.0, -10142.0, "linden", 0.85), (2564.0, -10156.0, "birch", 0.85),
                (2386.0, -10268.0, "oak", 0.94), (2464.0, -10264.0, "oak", 0.92),
                (2436.0, -10348.0, "birch", 0.90), (2488.0, -10384.0, "oak", 0.94),
                (2414.0, -10416.0, "oak", 0.92), (2378.0, -10364.0, "conifer", 0.90),
                (2426.0, -10294.0, "conifer", 0.88), (2566.0, -10316.0, "oak", 0.90),
            ]
        elif k == "e2n":
            # Orchideenweg / Tower22.9 / Block749
            _light_prop(scene, "bench", (2536.0, -10022.0), 1.05, yaw=0.3)
            _light_prop(scene, "planter", (2564.0, -10046.0), 0.95, yaw=0.0, seed=47)
            _light_prop(scene, "bikerack", (2546.0, -10016.0), 0.82, yaw=0.2, hoops=3)
            _light_prop(scene, "bin", (2548.8, -10028.0), 0.45, yaw=0.0)
            _light_prop(scene, "standsign", (2551.0, -10034.0), 0.45, yaw=0.2, text="BIO MARKT")
            add_safe_lamp_row(scene, [(2558.0, -9962.0), (2546.0, -9998.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            for pos, yaw, code in [((2560.0, -10040.0), 0.0, "Z205"), ((2528.0, -10030.0), math.pi, "Z274-30")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (2582.0, -9912.0, "linden", 0.86), (2576.0, -9988.0, "linden", 0.85),
                (2482.0, -9996.0, "oak", 0.88), (2592.0, -9978.0, "linden", 0.85),
                (2538.0, -9996.0, "birch", 0.84), (2502.0, -9948.0, "linden", 0.85),
                (2474.0, -10050.0, "linden", 0.85),
            ]
        elif k == "e2s":
            # Heilhaus / Schoenes am Wald / Cafe Firnskuppe
            add_safe_curb_ribbon(scene, [(2494.0, -9838.0), (2536.0, -9832.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            add_safe_curb_ribbon(scene, [(2584.0, -9942.0), (2524.0, -9948.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            _light_prop(scene, "bench", (2384.8, -9830.8), 1.05, yaw=0.2)
            _light_prop(scene, "bench", (2422.0, -9828.0), 1.05, yaw=0.0)
            _light_prop(scene, "bikerack", (2415.5, -9806.5), 0.82, yaw=0.35, hoops=3)
            _light_prop(scene, "bikerack", (2420.2, -9804.8), 0.82, yaw=0.35, hoops=3)
            _light_prop(scene, "bin", (2410.6, -9804.2), 0.45, yaw=0.0)
            _light_prop(scene, "planter", (2388.0, -9834.0), 0.95, yaw=0.0, seed=51)
            _light_prop(scene, "planter", (2420.0, -9804.0), 0.95, yaw=0.2, seed=52)
            _light_prop(scene, "planter", (2536.0, -9840.0), 0.95, yaw=0.0, seed=53)
            _light_prop(scene, "standsign", (2425.8, -9820.5), 0.45, yaw=0.9, text="GARTEN & HUND")
            _light_prop(scene, "standsign", (2377.2, -9808.8), 0.45, yaw=0.8, text="KAFFEE & TORTE")
            _light_prop(scene, "timetable", (2370.4, -9823.5), 0.45, yaw=0.8)
            for pos in [(2534.0, -9838.0), (2418.0, -9802.0), (2376.5, -9822.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            _light_prop(scene, "postbox", (2408.0, -9804.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (2504.0, -9830.0), 0.65, yaw=0.0)
            add_safe_lamp_row(scene, [(2558.0, -9962.0), (2540.0, -9912.0), (2538.0, -9838.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            add_safe_lamp_row(scene, [(2420.0, -9784.0), (2372.0, -9826.0), (2354.0, -9800.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            for pos, yaw, code in [((2528.0, -9840.0), 0.0, "Z205"), ((2500.0, -9838.0), math.pi, "Z205"),
                                   ((2412.0, -9810.0), 0.0, "Z274-30"), ((2378.0, -9820.0), 0.0, "Z350")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (2442.0, -9794.0, "linden", 0.86), (2394.0, -9804.0, "birch", 0.84),
                (2560.0, -9864.0, "linden", 0.86), (2492.0, -9892.0, "oak", 0.88),
                (2386.0, -9886.0, "linden", 0.85), (2582.0, -9912.0, "linden", 0.86),
                (2414.0, -9904.0, "birch", 0.85), (2372.0, -9888.0, "oak", 0.88),
                (2576.0, -9888.0, "linden", 0.85), (2446.0, -9856.0, "linden", 0.84),
                (2464.0, -9872.0, "birch", 0.85), (2368.0, -9902.0, "oak", 0.88),
                (2402.0, -9860.0, "linden", 0.84), (2482.0, -9896.0, "oak", 0.88),
                (2592.0, -9878.0, "linden", 0.85), (2538.0, -9896.0, "birch", 0.84),
            ]
        elif k == "e3n":
            # Reithalle & Obervellmarer Str
            add_safe_curb_ribbon(scene, [(2556.0, -9766.0), (2572.0, -9744.0)], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            _light_prop(scene, "bench", (2568.0, -9662.0), 1.05, yaw=0.2)
            _light_prop(scene, "bench", (2514.0, -9642.0), 1.05, yaw=1.2)
            _light_prop(scene, "planter", (2566.0, -9666.0), 0.95, yaw=0.0, seed=57)
            _light_prop(scene, "planter", (2478.0, -9602.0), 0.95, yaw=0.4, seed=58)
            _light_prop(scene, "planter", (2554.0, -9738.0), 0.95, yaw=0.0, seed=59)
            _light_prop(scene, "bikerack", (2482.0, -9610.0), 0.82, yaw=0.45, hoops=3)
            _light_prop(scene, "bin", (2485.0, -9606.5), 0.45, yaw=0.0)
            _light_prop(scene, "bikerack", (2520.5, -9645.5), 0.82, yaw=1.0, hoops=2)
            for pos in [(2560.0, -9764.0), (2564.0, -9762.0)]:
                _light_prop(scene, "bollard", pos, 0.42, yaw=0.0)
            _light_prop(scene, "postbox", (2558.0, -9758.0), 0.55, yaw=0.0)
            _light_prop(scene, "meter", (2562.0, -9752.0), 0.65, yaw=0.0)
            add_safe_lamp_row(scene, [(2560.0, -9764.0), (2578.0, -9705.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            add_safe_lamp_row(scene, [(2534.0, -9716.0), (2484.0, -9664.0), (2432.0, -9614.0)], spacing=42.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            for pos, yaw, code in [((2560.0, -9766.0), 0.0, "Z205"), ((2568.0, -9750.0), math.pi, "Z205"), ((2502.0, -9640.0), 0.0, "Z274-30")]:
                add_safe_stvo_sign(scene, pos, yaw=yaw, code=code, height=2.2)
            explicit_trees = [
                (2396.0, -9596.0, "linden", 0.86), (2478.0, -9590.0, "birch", 0.85),
                (2574.0, -9686.0, "linden", 0.86), (2522.0, -9676.0, "linden", 0.85),
                (2412.0, -9676.0, "oak", 0.88), (2472.0, -9706.0, "linden", 0.85),
                (2562.0, -9712.0, "birch", 0.84), (2504.0, -9768.0, "linden", 0.85),
                (2590.0, -9762.0, "linden", 0.85), (2372.0, -9724.0, "linden", 0.85),
                (2546.0, -9756.0, "linden", 0.84), (2532.0, -9662.0, "oak", 0.86),
                (2362.0, -9760.0, "linden", 0.84), (2460.0, -9610.0, "linden", 0.84),
                (2588.0, -9710.0, "oak", 0.86),
            ]
        elif k == "e3s":
            # Farm / Orchideenweg S
            add_safe_lamp_row(scene, [(2532.0, -9582.0), (2554.0, -9612.0)], spacing=38.0,
                              style="de_galv_led", min_dedup_m=14.0, height=8.2)
            _light_prop(scene, "bench", (2526.0, -9584.0), 1.05, yaw=0.1)
            _light_prop(scene, "bin", (2536.0, -9596.0), 0.45, yaw=0.0)
            _light_prop(scene, "bikerack", (2538.5, -9602.0), 0.82, yaw=0.5, hoops=2)
            explicit_trees = [
                (2590.0, -9602.0, "linden", 0.85), (2592.0, -9646.0, "birch", 0.84),
                (2470.0, -9584.0, "linden", 0.84), (2564.0, -9638.0, "linden", 0.85),
            ]

        # Place explicit trees first
        placed_xz = []
        for i, (tx, tz, sp, scv) in enumerate(explicit_trees):
            if add_tree_safe(scene, (tx, tz), species=sp, scale=scv, yaw=(tx * 13 + tz * 7 + i * 23) % 360):
                placed_xz.append((tx, tz))

        # Forest scatter target per sub-block
        scatter_cfg = {
            "w1": (rect, 26, 111),
            "w1b": (rect, 22, 161),
            "w2a": (rect, 20, 191),
            "w2b": (rect, 16, 211),
            "w3": (rect, 26, 311),
            "w3b": (rect, 16, 361),
            "e1n": (rect, 50, 411),
            "e1": (rect, 14, 446),
            "e2n": (None, 0, 0),
            "e2s": ((rect[0], rect[1], rect[2], rect[2] + 60.0), 4, 551),
            "e3n": (None, 0, 0),
            "e3s": (None, 0, 0),
        }
        r_sc, n_sc, sd_sc = scatter_cfg.get(k, (None, 0, 0))
        if r_sc is not None and n_sc > 0:
            sx0, sx1, sz0, sz1 = r_sc
            if k in ("w2a", "w2b", "w3", "w3b"):
                sz1 = -10025.0
            elif k in ("w1", "w1b"):
                sz1 = -9985.0
            added_sc = add_forest_scatter(scene, (sx0, sx1, sz0, sz1), placed_xz, bld_centers,
                                          target_new=n_sc, seed=sd_sc)
            print(f"  [{sb['id']}] explicit_trees={len(placed_xz)} + forest_scatter={added_sc}")

        # Cycle 4 upgrades: road markings, hillside grade sidewalk ribbons, rear-yard amenities,
        # Erlenloch understory & trail props, extra alpha chain-link fences, parked cars.
        streets_segs = []
        for st in streets_osm:
            nm_s = st.get("name") or ""
            hw_s = (st.get("highway") or "").lower()
            if hw_s not in ("primary", "secondary", "tertiary", "residential", "unclassified"):
                continue
            pts_s = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
            for i_s in range(len(pts_s) - 1):
                streets_segs.append((nm_s, pts_s[i_s], pts_s[i_s + 1]))
        try:
            c4_stats = c4_block_upgrades(scene, k, rect, bld_polys, streets_osm, streets_segs, bbox)
            c4_stats["ribbon_st"] += c5_ribbon_st
        except Exception as e:
            print(f"[warn] c4 upgrades {sb['id']} failed: {e}")
            import traceback
            traceback.print_exc()

        # Export GLB (Tier 3 limit <= 2.15 MiB, Cycle 4 hard gate)
        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[{sb['id']}] ok={ok} blds={added_blds}/{len(by_key[k])} sidewalks={n_sw} c3={stats_c3} c4={c4_stats} verts={len(scene.mesh.verts)} "
              f"tris={report.get('triangles')} size={report.get('size_mib')} road_hits={report.get('road_hits')} "
              f"mask_ov={report.get('mask_overlaps')} lev={report.get('max_levitation')}")
        if not ok:
            print("  FAILURES:", report.get("failures") or report.get("errors") or report.get("issues"))

        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": rect[0], "maxX": rect[1], "minZ": rect[2], "maxZ": rect[3]}],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("Registered KS-094:", {k_: res[k_] for k_ in ("count", "glbs", "trees", "mask_overlaps") if k_ in res} if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()

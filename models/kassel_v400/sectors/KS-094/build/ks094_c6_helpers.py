#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-094 Cycle 16 helpers: weather/atmosphere & hero-landmark enrichment.
 - Roof weathervanes, TV/Yagi antennas, satellite dishes, ridge finials
 - Galvanised gutters + downspouts on hero landmarks
 - Entrance wall lanterns, cafe terrace umbrellas & tables
 - Hero upgrades: Reithalle paddock lanterns/finial, Heilhaus play-yard bunting & sandbox,
   Tower 229/153 rooftop masts & entrance signage, L-Barn hoist beam & weathervane,
   Freibad Kiosk terrace, Firnskuppen Cafe / Schoenes am Wald terrace sets.
"""
from __future__ import annotations

import math
import random

from mapkit import furniture_de


def register_c6_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("WeatherVaneBrassDE", (0.62, 0.48, 0.20), 0.42, 0.85, 0.60),
        ("LanternGlassWarmDE", (0.98, 0.86, 0.56), 0.35, 0.0, 0.40),
        ("UmbrellaCreamDE", (0.86, 0.80, 0.66), 0.82, 0.0, 0.22),
        ("UmbrellaRedDE", (0.66, 0.20, 0.18), 0.82, 0.0, 0.22),
        ("UmbrellaGreenDE", (0.20, 0.42, 0.26), 0.82, 0.0, 0.22),
        ("SatDishGreyDE", (0.74, 0.75, 0.76), 0.55, 0.35, 0.40),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Roof weathervanes / antennas / dishes
# ---------------------------------------------------------------------------

def add_weathervane(scene, x, z, base_y, height=1.35, yaw=0.0):
    """Roof weathervane: vertical rod + brass arrow + compass cross."""
    import ks094_c3_helpers as c3
    rod_h = height
    c3.add_box8(scene, x, z, base_y - 0.12, base_y + rod_h, 0.055, 0.055, "DarkMetalFrameDE",
                yaw=yaw, skip_bottom=False)
    # arrow shaft + head
    ca, sa = math.cos(yaw), math.sin(yaw)
    ay = base_y + rod_h - 0.10
    p0 = (x - ca * 0.55, ay, z + sa * 0.55)
    p1 = (x + ca * 0.55, ay, z - sa * 0.55)
    c3.add_box8(scene, x, z, ay - 0.035, ay + 0.035, 1.10, 0.05, "WeatherVaneBrassDE", yaw=yaw, skip_bottom=True)
    # arrowhead cone (tiny box + diagonal bar)
    c3.add_box8(scene, p1[0], p1[2], ay - 0.11, ay + 0.11, 0.22, 0.06, "WeatherVaneBrassDE",
                yaw=yaw + 1.2, skip_bottom=True)
    # compass cross arms
    c3.add_box8(scene, x, z, ay - 0.24, ay - 0.18, 0.62, 0.045, "WeatherVaneBrassDE",
                yaw=yaw + math.pi * 0.5, skip_bottom=True)
    c3.add_box8(scene, x, z, ay - 0.24, ay - 0.18, 0.62, 0.045, "WeatherVaneBrassDE",
                yaw=yaw, skip_bottom=True)


def add_tv_antenna(scene, x, z, base_y, height=2.6, yaw=0.0):
    """Rooftop TV/Yagi aerial: mast, horizontal boom, 5 director elements."""
    import ks094_c3_helpers as c3
    c3.add_box8(scene, x, z, base_y - 0.10, base_y + height, 0.045, 0.045, "GalvSteelDE",
                yaw=yaw, skip_bottom=False)
    ca, sa = math.cos(yaw), math.sin(yaw)
    by = base_y + height - 0.15
    for k in range(5):
        off = -0.55 + k * 0.26
        cx = x + ca * off
        cz = z - sa * off
        span = 0.62 - k * 0.07
        c3.add_box8(scene, cx, cz, by - 0.018, by + 0.018, 0.04, span, "GalvSteelDE",
                    yaw=yaw, skip_bottom=True)
    # boom
    c3.add_box8(scene, x, z, by - 0.022, by + 0.022, 1.35, 0.035, "GalvSteelDE",
                yaw=yaw, skip_bottom=True)


def add_sat_dish(scene, x, z, y, yaw=0.0):
    """Small wall/balcony satellite dish (tilted disc box + LNB arm)."""
    import ks094_c3_helpers as c3
    ca, sa = math.cos(yaw), math.sin(yaw)
    c3.add_box8(scene, x, z, y - 0.34, y + 0.34, 0.07, 0.68, "SatDishGreyDE",
                yaw=yaw, skip_bottom=True)
    # tilt the dish slightly by adding a top rim block offset forward
    c3.add_box8(scene, x + ca * 0.10, z + sa * 0.10, y + 0.24, y + 0.44, 0.06, 0.62, "SatDishGreyDE",
                yaw=yaw, skip_bottom=True)
    c3.add_box8(scene, x + ca * 0.24, z + sa * 0.24, y - 0.04, y + 0.04, 0.34, 0.04, "DarkMetalFrameDE",
                yaw=yaw, skip_bottom=True)


# ---------------------------------------------------------------------------
# Gutters, downspouts, entrance lanterns
# ---------------------------------------------------------------------------

def add_downspout(scene, x, z, y_top, y_bot, yaw=0.0):
    """Galvanised rectangular downspout with elbow at top and shoe at bottom."""
    import ks094_c3_helpers as c3
    c3.add_box8(scene, x, z, y_bot, y_top, 0.09, 0.07, "GalvSteelDE", yaw=yaw, skip_bottom=False)
    # top hopper / elbow
    ca, sa = math.cos(yaw), math.sin(yaw)
    c3.add_box8(scene, x + ca * 0.16, z + sa * 0.16, y_top - 0.10, y_top + 0.10, 0.32, 0.14,
                "GalvSteelDE", yaw=yaw, skip_bottom=False)
    # bottom shoe kick
    c3.add_box8(scene, x + ca * 0.10, z + sa * 0.10, y_bot, y_bot + 0.10, 0.22, 0.09,
                "GalvSteelDE", yaw=yaw, skip_bottom=False)


def add_gutter_run(scene, a, b, y, mat="GalvSteelDE"):
    import ks094_c3_helpers as c3
    c3.add_beam(scene, (a[0], y, a[1]), (b[0], y, b[1]), 0.11, 0.09, mat)


def add_wall_lantern(scene, x, z, y, yaw=0.0):
    """Wall-mounted German entrance lantern: bracket arm, dark cap, warm glass."""
    import ks094_c3_helpers as c3
    ca, sa = math.cos(yaw), math.sin(yaw)
    # bracket arm out from wall
    c3.add_box8(scene, x + ca * 0.14, z + sa * 0.14, y - 0.02, y + 0.04, 0.30, 0.05,
                "DarkMetalFrameDE", yaw=yaw, skip_bottom=True)
    lx, lz = x + ca * 0.30, z + sa * 0.30
    c3.add_box8(scene, lx, lz, y + 0.04, y + 0.10, 0.16, 0.16, "DarkMetalFrameDE",
                yaw=yaw, skip_bottom=True)
    c3.add_box8(scene, lx, lz, y - 0.20, y + 0.04, 0.13, 0.13, "LanternGlassWarmDE",
                yaw=yaw, skip_bottom=True)
    c3.add_box8(scene, lx, lz, y - 0.24, y - 0.20, 0.16, 0.16, "DarkMetalFrameDE",
                yaw=yaw, skip_bottom=True)


# ---------------------------------------------------------------------------
# Cafe terrace umbrella + table + chairs
# ---------------------------------------------------------------------------

def add_cafe_umbrella(scene, wx, wz, mat="UmbrellaCreamDE", radius=1.55, height=2.35):
    """Parasol: pole, 8-gon canopy (tent-like), finial."""
    import ks094_c3_helpers as c3
    gy = float(scene.fsb.hgt_at(wx, wz))
    c3.add_box8(scene, wx, wz, gy - 0.15, gy + height, 0.055, 0.055, "TimberLightDE", yaw=0.0, skip_bottom=False)
    # base
    c3.add_box8(scene, wx, wz, gy - 0.05, gy + 0.10, 0.44, 0.44, "ConcreteLightDE", yaw=0.0, skip_bottom=False)
    # 8 triangular canopy panels
    segs = 8
    y_rim = gy + height - 0.34
    y_top = gy + height + 0.14
    apex = (wx, y_top, wz)
    rim = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs + 0.2
        rim.append((wx + radius * math.cos(a), y_rim, wz + radius * math.sin(a)))
    for i in range(segs):
        j = (i + 1) % segs
        c3.emit_wtri(scene, [apex, rim[i], rim[j]], mat,
                     math.cos(i * 0.8 + 0.2), math.sin(i * 0.8 + 0.2))


def add_terrace_table(scene, wx, wz, with_umbrella=True, umb_mat="UmbrellaCreamDE"):
    import ks094_c3_helpers as c3
    gy = float(scene.fsb.hgt_at(wx, wz))
    if with_umbrella:
        add_cafe_umbrella(scene, wx, wz, mat=umb_mat, radius=1.45, height=2.30)
    # round table (octagonal top + pedestal)
    top = []
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        top.append((wx + 0.52 * math.cos(a), gy + 0.74, wz + 0.52 * math.sin(a)))
    c3.add_box8(scene, wx, wz, gy - 0.04, gy + 0.06, 0.42, 0.42, "DarkMetalFrameDE", yaw=0.0, skip_bottom=False)
    c3.add_box8(scene, wx, wz, gy + 0.06, gy + 0.70, 0.07, 0.07, "DarkMetalFrameDE", yaw=0.0, skip_bottom=False)
    # octagonal top fan
    for i in range(8):
        j = (i + 1) % 8
        c3.emit_wtri(scene, [(wx, gy + 0.74, wz), top[j], top[i]], "TimberDarkDE", 0.0, 0.0)
    # four simple chairs around
    for k in range(4):
        a = k * math.pi * 0.5 + 0.4
        cx = wx + 0.95 * math.cos(a)
        cz = wz + 0.95 * math.sin(a)
        gcy = float(scene.fsb.hgt_at(cx, cz))
        yawc = a + math.pi
        c3.add_box8(scene, cx, cz, gcy + 0.38, gcy + 0.44, 0.44, 0.44, "TimberLightDE", yaw=yawc, skip_bottom=True)
        for sx, sy in ((-0.17, -0.17), (0.17, -0.17), (-0.17, 0.17), (0.17, 0.17)):
            ca, sa = math.cos(yawc), math.sin(yawc)
            lx = cx + sx * ca - sy * sa
            lz = cz + sx * sa + sy * ca
            c3.add_box8(scene, lx, lz, gcy - 0.02, gcy + 0.38, 0.04, 0.04, "DarkMetalFrameDE", yaw=yawc, skip_bottom=False)
        # backrest
        ca, sa = math.cos(yawc), math.sin(yawc)
        bx, bz = cx - 0.22 * ca, cz - 0.22 * sa
        c3.add_box8(scene, bx, bz, gcy + 0.44, gcy + 0.86, 0.05, 0.44, "TimberLightDE", yaw=yawc, skip_bottom=True)


def add_planter_box(scene, wx, wz, yaw=0.0, length=1.4, width=0.42):
    import ks094_c3_helpers as c3
    gy = float(scene.fsb.hgt_at(wx, wz))
    c3.add_box8(scene, wx, wz, gy - 0.06, gy + 0.42, length, width, "ShedWoodDE", yaw=yaw, skip_bottom=False)
    c3.add_box8(scene, wx, wz, gy + 0.40, gy + 0.46, length - 0.12, width - 0.10, "GardenSoilDE", yaw=yaw, skip_bottom=True)
    # small flower clumps (colorful boxes)
    import ks094_c5_helpers as c5
    ca, sa = math.cos(yaw), math.sin(yaw)
    for k in (-0.36, 0.0, 0.36):
        px, pz = wx + ca * k, wz + sa * k
        c3.add_box8(scene, px, pz, gy + 0.44, gy + 0.66, 0.24, 0.22,
                    ["PlayRedDE", "PlayYellowDE", "PlayBlueDE"][int((k + 0.4) * 7) % 3], yaw=yaw, skip_bottom=True)


# ---------------------------------------------------------------------------
# Hero upgrades
# ---------------------------------------------------------------------------

def upgrade_hero_reithalle_c6(scene):
    """Reithalle (2435.6,-9619.5, yaw -136.1): weathervane + ridge finials, gutters/downspouts,
    porch lanterns, paddock fence continuation."""
    cx, cz = 2435.6, -9619.5
    yaw = math.radians(-136.1)
    ca, sa = math.cos(yaw), math.sin(yaw)
    L, W = 44.5, 25.0
    hl, hw = L * 0.5, W * 0.5

    def l2w(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    # base heights from terrain
    g0 = float(scene.fsb.hgt_at(cx, cz))
    y_eave = g0 + 8.95
    y_ridge = y_eave + 3.35
    # weathervane at ridge centre + 2 ridge finials at ends
    add_weathervane(scene, cx, cz, y_ridge - 0.15, height=1.75, yaw=yaw)
    for u_end in (-hl * 0.82, hl * 0.82):
        gx, gz = l2w(u_end, 0.0)
        import ks094_c3_helpers as c3
        c3.add_box8(scene, gx, gz, y_ridge - 0.8, y_ridge + 1.0, 0.12, 0.12, "DarkMetalFrameDE",
                    yaw=yaw, skip_bottom=False)
        c3.add_box8(scene, gx, gz, y_ridge + 1.0, y_ridge + 1.22, 0.24, 0.24, "WeatherVaneBrassDE",
                    yaw=yaw, skip_bottom=True)
    # gutters & downspouts on all 4 corners (outside faces)
    for (su, sv) in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)):
        gx, gz = l2w(su * 1.01, sv * 1.01)
        gy = float(scene.fsb.hgt_at(gx, gz))
        add_downspout(scene, gx, gz, y_eave - 0.05, gy - 0.05, yaw=yaw)
        add_wall_lantern(scene, gx, gz, gy + 2.65, yaw=math.atan2((gx - cx), (gz - cz)) * -1.0 + math.pi * 0.5)
    # porch lanterns flanking entrance porch on side i=2 near center bay
    corners = [l2w(-hl, -hw), l2w(hl, -hw), l2w(hl, hw), l2w(-hl, hw)]
    p0, p1 = corners[2], corners[3]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    Ls = math.hypot(dx, dz)
    ux, uz = dx / Ls, dz / Ls
    nx, nz = uz, -ux
    mx, mz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
    if (mx - cx) * nx + (mz - cz) * nz < 0:
        nx, nz = -nx, -nz
    uc = Ls * 2.5 / 6.0
    bx, bz = p0[0] + ux * uc, p0[1] + uz * uc
    for sgn in (-1.0, 1.0):
        lx = bx + ux * 2.6 * sgn + nx * 2.2
        lz = bz + uz * 2.6 * sgn + nz * 2.2
        gy = float(scene.fsb.hgt_at(lx, lz))
        import ks094_c3_helpers as c3
        c3.add_box8(scene, lx, lz, gy - 0.25, gy + 2.25, 0.16, 0.16, "TimberDarkDE", yaw=yaw, skip_bottom=False)
        c3.add_box8(scene, lx, lz, gy + 2.25, gy + 2.58, 0.20, 0.20, "LanternGlassWarmDE", yaw=yaw, skip_bottom=True)
        c3.add_box8(scene, lx, lz, gy + 2.58, gy + 2.68, 0.26, 0.26, "DarkMetalFrameDE", yaw=yaw, skip_bottom=True)
    # long paddock fence continuation on the SE side (parallel to side 2)
    f_pts = []
    for k in range(7):
        u = -hl * 0.1 + k * 4.0
        px, pz = p0[0] + ux * u + nx * 9.8, p0[1] + uz * u + nz * 9.8
        f_pts.append((px, pz))
    for i in range(len(f_pts) - 1):
        a, b = f_pts[i], f_pts[i + 1]
        if scene.is_asphalt(a[0], a[1]) or scene.is_asphalt(b[0], b[1]):
            continue
        if not (2350.0 <= a[0] <= 2600.0 and 2350.0 <= b[0] <= 2600.0 and -9660.0 <= a[1] <= -9550.0 and -9660.0 <= b[1] <= -9550.0):
            continue
        import ks094_c4_helpers as c4
        try:
            c4.add_garden_fence_c4(scene, [a, b], style="wood", height=1.12, seed=6100 + i)
        except Exception:
            pass


def upgrade_hero_heilhaus_c6(scene):
    """Heilhaus (2379.64,-9844.35): colorful bunting between yard posts, sandbox, play frame, weathervane."""
    hx, hz = 2379.64, -9844.35
    R = 5.65
    gmax = max(float(scene.fsb.hgt_at(hx + R * math.cos(k * math.pi / 4), hz + R * math.sin(k * math.pi / 4))) for k in range(8))
    y_eave = gmax + 2.85
    # weathervane at cone apex
    add_weathervane(scene, hx, hz, y_eave + 4.20, height=1.15, yaw=0.4)
    # colorful bunting garland from roof finial down to 2 yard posts
    import ks094_c3_helpers as c3
    post_spots = [(2372.0, -9834.0), (2388.5, -9835.0), (2391.0, -9852.0), (2368.5, -9851.5)]
    posts = []
    for (px, pz) in post_spots:
        if scene.is_asphalt(px, pz):
            continue
        gy = float(scene.fsb.hgt_at(px, pz))
        # below the front-facing tree line so it won't block the SE view
        c3.add_box8(scene, px, pz, gy - 0.30, gy + 2.55, 0.15, 0.15, "TimberLightDE", yaw=0.0, skip_bottom=False)
        posts.append((px, gy + 2.5, pz))
    colors = ["PlayRedDE", "PlayYellowDE", "PlayBlueDE", "PlayGreenDE"]
    for pi in range(len(posts) - 1):
        a, b = posts[pi], posts[pi + 1]
        # catenary of 6 pennants
        for k in range(6):
            t0, t1 = k / 6.0, (k + 1) / 6.0
            x0 = a[0] + (b[0] - a[0]) * t0
            z0 = a[2] + (b[2] - a[2]) * t0
            x1 = a[0] + (b[0] - a[0]) * t1
            z1 = a[2] + (b[2] - a[2]) * t1
            sag0 = 0.45 * 4 * t0 * (1 - t0)
            sag1 = 0.45 * 4 * t1 * (1 - t1)
            y0 = a[1] + (b[1] - a[1]) * t0 - sag0
            y1 = a[1] + (b[1] - a[1]) * t1 - sag1
            # pennant triangle handing down
            ym = 0.5 * (y0 + y1) - 0.34
            xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            c3.emit_wtri(scene, [(xm, ym, zm), (x0, y0, z0), (x1, y1, z1)],
                         colors[(pi * 3 + k) % 4], b[0] - a[0], b[2] - a[2])
    # sandbox + play frame on the low side of the slope (NW, away from entry path)
    import ks094_c4_helpers as c4
    try:
        sx, sz = 2370.5, -9856.5
        if not scene.is_asphalt(sx, sz):
            gy = float(scene.fsb.hgt_at(sx, sz))
            c3.add_box8(scene, sx, sz, gy - 0.25, gy + 0.34, 2.4, 2.0, "TimberLightDE", yaw=0.25, skip_bottom=False)
            c3.add_box8(scene, sx, sz, gy + 0.30, gy + 0.40, 2.05, 1.65, "GardenSoilDE", yaw=0.25, skip_bottom=False)
            # little play frame: two A-posts + crossbar + slide ramp
            px0, pz0 = sx + 1.0, sz + 0.6
            g2 = float(scene.fsb.hgt_at(px0, pz0))
            c3.add_box8(scene, px0, pz0, g2 - 0.2, g2 + 2.25, 0.12, 0.12, "TimberLightDE", yaw=0.0, skip_bottom=False)
            c3.add_box8(scene, px0 + 1.6, pz0 - 0.4, g2 - 0.2, g2 + 2.25, 0.12, 0.12, "TimberLightDE", yaw=0.0, skip_bottom=False)
            c3.add_box8(scene, px0 + 0.8, pz0 - 0.2, g2 + 2.20, g2 + 2.34, 1.9, 0.14, "TimberLightDE", yaw=-0.25, skip_bottom=True)
            c3.add_box8(scene, px0 + 0.8, pz0 + 0.5, g2 + 0.06, g2 + 1.30, 1.4, 0.42, "PlayYellowDE", yaw=-0.25, skip_bottom=True)
    except Exception as e:
        print("c6 heilhaus yard warn:", e)
    # entrance lanterns (two sides with doors k=1 and k=5)
    for k in (1, 5):
        ang = 2.0 * math.pi * (k + 0.5) / 8.0
        lx = hx + (R + 0.85) * math.cos(ang)
        lz = hz + (R + 0.85) * math.sin(ang)
        if not scene.is_asphalt(lx, lz):
            gy = float(scene.fsb.hgt_at(lx, lz))
            c3.add_box8(scene, lx, lz, gy - 0.25, gy + 2.35, 0.14, 0.14, "TimberDarkDE", yaw=0.0, skip_bottom=False)
            c3.add_box8(scene, lx, lz, gy + 2.35, gy + 2.66, 0.18, 0.18, "LanternGlassWarmDE", yaw=0.0, skip_bottom=True)
            c3.add_box8(scene, lx, lz, gy + 2.66, gy + 2.76, 0.24, 0.24, "DarkMetalFrameDE", yaw=0.0, skip_bottom=True)


def upgrade_hero_towers_c6(scene, which=None):
    """Tower229 (which='229'), Tower153 (which='153'), Apt813 (which='813'):
    rooftop Yagi antennas, satellite dishes, roofline gutters/downspouts.
    Only adds the requested landmark so props never land in the wrong sub-block GLB."""
    if which in (None, "229"):
        _upgrade_tower229_c6(scene)
    if which in (None, "153"):
        _upgrade_tower153_c6(scene)
    if which in (None, "813"):
        _upgrade_apt813_c6(scene)


def _upgrade_tower229_c6(scene):
    # Tower 229
    cx, cz = 2553.0, -9980.1
    g0 = float(scene.fsb.hgt_at(cx, cz))
    y_roof = g0 + 22.90
    y_eave = g0 + 7 * 3.08
    add_tv_antenna(scene, cx - 2.6, cz + 1.0, y_roof - 2.55, height=3.0, yaw=0.7)
    add_weathervane(scene, cx + 2.4, cz - 1.2, y_roof - 2.65, height=1.4, yaw=0.3)
    add_downspout(scene, cx - 7.2, cz - 6.4, y_eave - 0.1, g0 - 0.1, yaw=0.19)
    add_downspout(scene, cx + 6.8, cz + 5.2, y_eave - 0.1, g0 - 0.1, yaw=0.19)
    # satellite dishes on east + west faces (balcony levels)
    for fl in (2, 4):
        y_b = g0 + fl * 3.08 + 1.4
        add_sat_dish(scene, cx - 7.6, cz - 1.2, y_b + 0.6, yaw=1.4)
        add_sat_dish(scene, cx + 7.4, cz + 0.8, y_b + 0.6, yaw=-1.7)
    # wall lanterns at entrance
    add_wall_lantern(scene, cx + 7.3, cz - 0.4, g0 + 2.6, yaw=0.0)
    add_wall_lantern(scene, cx - 7.2, cz + 0.2, g0 + 2.6, yaw=math.pi)

def _upgrade_tower153_c6(scene):
    # Tower 153 (2569.4,-10229.4)
    cx2, cz2 = 2569.4, -10229.4
    g2 = float(scene.fsb.hgt_at(cx2, cz2))
    y2 = g2 + 15.35
    add_tv_antenna(scene, cx2 + 3.0, cz2 - 1.2, y2 - 1.55, height=2.8, yaw=-0.5)
    add_sat_dish(scene, cx2 - 5.4, cz2 - 1.8, g2 + 7.4, yaw=2.4)
    add_sat_dish(scene, cx2 + 5.2, cz2 + 1.8, g2 + 10.4, yaw=0.4)
    add_wall_lantern(scene, cx2 - 5.3, cz2 + 0.4, g2 + 2.6, yaw=math.pi)
    add_downspout(scene, cx2 + 4.8, cz2 - 3.8, y2 - 0.2, g2 - 0.1, yaw=0.0)

def _upgrade_apt813_c6(scene):
    # Apt813 (1991.3, -9764.9)
    cx3, cz3 = 1991.3, -9764.9
    g3 = float(scene.fsb.hgt_at(cx3, cz3))
    y3 = g3 + 11.2
    add_tv_antenna(scene, cx3 + 2.4, cz3 + 0.8, y3 - 0.75, height=2.4, yaw=0.2)
    add_sat_dish(scene, cx3 - 4.2, cz3 + 1.0, g3 + 6.8, yaw=2.8)
    add_downspout(scene, cx3 + 4.5, cz3 - 2.8, y3 - 0.15, g3 - 0.1, yaw=0.3)


def upgrade_hero_barn_c6(scene):
    """L-Barn (1704.7,-9810.4, yaw 10.6): weathervane, hayloft hoist beam, gutters & lanterns."""
    cx, cz = 1704.7, -9810.4
    yaw = math.radians(10.6)
    g0 = min(float(scene.fsb.hgt_at(cx + dx, cz + dz)) for dx in (-5.0, 0.0, 5.0) for dz in (-4.0, 0.0, 4.0)) - 1.0
    y_ridge = g0 + 7.25
    add_weathervane(scene, cx, cz, y_ridge - 0.25, height=1.55, yaw=yaw)
    import ks094_c3_helpers as c3
    # hoist beam projecting from gable near top
    ca, sa = math.cos(yaw), math.sin(yaw)
    bx, bz = cx + ca * 4.6, cz + sa * 4.6
    c3.add_box8(scene, bx, bz, y_ridge - 1.55, y_ridge - 1.35, 2.4, 0.16, "TimberDarkDE", yaw=yaw, skip_bottom=True)
    # hoist rope + hook block
    hx2, hz2 = bx + ca * 0.85, bz + sa * 0.85
    c3.add_box8(scene, hx2, hz2, y_ridge - 3.4, y_ridge - 1.50, 0.035, 0.035, "DarkMetalFrameDE", yaw=yaw, skip_bottom=True)
    c3.add_box8(scene, hx2, hz2, y_ridge - 3.72, y_ridge - 3.40, 0.22, 0.12, "DarkMetalFrameDE", yaw=yaw, skip_bottom=True)
    # corner downspouts + entrance lanterns
    for sx in (-1, 1):
        for sz in (-1, 1):
            gx = cx + ca * 5.4 * sx - sa * 3.2 * sz
            gz = cz + sa * 5.4 * sx + ca * 3.2 * sz
            gy = float(scene.fsb.hgt_at(gx, gz))
            add_downspout(scene, gx, gz, g0 + 6.2, gy - 0.05, yaw=yaw)
            add_wall_lantern(scene, gx, gz, gy + 2.55, yaw=math.atan2(gx - cx, gz - cz) + math.pi * 0.5)


def upgrade_cafe_kiosk_c6(scene, which="cafe"):
    """Firnskuppen Cafe + Schoenes am Wald (which='cafe'), Freibad Kiosk (which='kiosk'):
    terrace umbrellas/tables + planter boxes."""
    import ks094_c3_helpers as c3
    if which == "cafe":
        cafe_sets = [
            (2374.0, -9801.5, "UmbrellaCreamDE"),
            (2385.5, -9800.0, "UmbrellaRedDE"),
            (2402.5, -9802.5, "UmbrellaGreenDE"),   # Schoenes am Wald
            (2412.0, -9806.5, "UmbrellaCreamDE"),
        ]
        planter_pts = ((2370.0, -9805.0, 0.1), (2392.0, -9803.0, -0.2))
        lantern_pts = ()
    else:
        cafe_sets = [
            (1988.0, -9724.5, "UmbrellaCreamDE"),   # Freibad kiosk terrace
            (1996.5, -9718.5, "UmbrellaRedDE"),
        ]
        planter_pts = ((1983.5, -9722.0, 0.3), (1992.0, -9712.5, 0.15))
        lantern_pts = ()
    for i, (wx, wz, mat) in enumerate(cafe_sets):
        if scene.is_asphalt(wx, wz):
            continue
        # avoid placing inside buildings roughly by checking nearby existing verts? simple checks on asphalt + in-sector
        if not (1504.0 <= wx <= 2596.0 and -10696.0 <= wz <= -9554.0):
            continue
        try:
            add_terrace_table(scene, wx, wz, with_umbrella=True, umb_mat=mat)
        except Exception as e:
            print("c6 terrace warn:", e)
    # planter boxes flanking cafe / kiosk fronts
    for (wx, wz, yaw) in planter_pts:
        if scene.is_asphalt(wx, wz):
            continue
        try:
            add_planter_box(scene, wx, wz, yaw=yaw, length=1.5, width=0.45)
        except Exception as e:
            print("c6 planter warn:", e)
    # lanterns on bakery & friseur facades (only placed in w3 via cafe which)
    for (wx, wz, yaw) in lantern_pts:
        if scene.is_asphalt(wx, wz):
            continue
        gy = float(scene.fsb.hgt_at(wx, wz))
        add_wall_lantern(scene, wx, wz, gy + 2.85, yaw=yaw)


def add_street_atmosphere_c6(scene, k, rect, bld_polys):
    """Block-level weather/atmosphere props: a few wall lanterns, terracotta planters with flowers, pitched-roof weathervanes."""
    import ks094_c3_helpers as c3
    rng = random.Random(1600 + len(k) * 37)
    n_lantern = n_box = 0
    # collect building facade points near streets using bld_polys corners facing roads
    x0, x1, z0, z1 = rect
    street_edges = []
    for (bx0, bx1, bz0, bz1, poly) in bld_polys:
        cx = 0.5 * (bx0 + bx1)
        cz = 0.5 * (bz0 + bz1)
        if not (x0 + 2 <= cx <= x1 - 2 and z0 + 2 <= cz <= z1 - 2):
            continue
        # sample 8 points along building bbox perimeter; pick ones 1..4m from asphalt
        per = []
        n = len(poly)
        for i in range(n):
            ax, az = float(poly[i][0]), float(poly[i][1])
            bx, bz = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 2.0:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            if (mx - cx) * nx + (mz - cz) * nz < 0:
                nx, nz = -nx, -nz
            d = 0.4
            while d < 5.0 and not scene.is_asphalt(mx + nx * d, mz + nz * d):
                d += 0.25
            if d < 4.8 and 1506.0 <= mx <= 2594.0 and -10694.0 <= mz <= -9558.0:
                street_edges.append((mx, mz, nx, nz, d))
    rng.shuffle(street_edges)
    used = []
    for (mx, mz, nx, nz, d) in street_edges:
        if n_lantern >= 2 and n_box >= 1:
            break
        if any(math.hypot(mx - u[0], mz - u[1]) < 16.0 for u in used):
            continue
        if n_lantern < 2 and rng.random() < 0.7:
            # anchor bracket right at wall face (slightly recessed) so lantern merges with building geometry (no levitation)
            lx = mx - nx * 0.05
            lz = mz - nz * 0.05
            if (1506.0 <= lx <= 2594.0 and -10694.0 <= lz <= -9557.0) and not scene.is_asphalt(lx, lz):
                gy = float(scene.fsb.hgt_at(lx, lz))
                yaw = math.atan2(nx, -nz)
                add_wall_lantern(scene, lx, lz, gy + 2.75, yaw=yaw)
                n_lantern += 1
                used.append((lx, lz))
        elif n_box < 1:
            px = mx + nx * (d + 0.65)
            pz = mz + nz * (d + 0.65)
            if 1504.0 <= px <= 2596.0 and -10696.0 <= pz <= -9554.0 and not scene.is_asphalt(px, pz):
                try:
                    add_planter_box(scene, px, pz, yaw=math.atan2(nx, -nz) + math.pi * 0.5, length=1.35, width=0.42)
                    n_box += 1
                    used.append((px, pz))
                except Exception:
                    pass
    n_roof = 0
    return {"lanterns": n_lantern, "planter_boxes": n_box, "roof_weather": n_roof}


def apply_c6_upgrades(scene, k, rect, bld_polys, streets_osm, bbox):
    """Cycle 16 per-block pass: hero landmark enrichments + weather/atmosphere block details."""
    stats = {"hero": 0, "street_atmo": 0}
    try:
        if k == "e3s":
            upgrade_hero_reithalle_c6(scene)
            stats["hero"] += 1
        elif k == "e2s":
            upgrade_hero_heilhaus_c6(scene)
            upgrade_cafe_kiosk_c6(scene, which="cafe")
            stats["hero"] += 2
        elif k == "e2n":
            upgrade_hero_towers_c6(scene, which="229")
            stats["hero"] += 1
        elif k == "e1":
            upgrade_hero_towers_c6(scene, which="153")
            stats["hero"] += 1
        elif k == "w1":
            upgrade_hero_barn_c6(scene)
            stats["hero"] += 1
        elif k == "w2b":
            upgrade_hero_towers_c6(scene, which="813")
            upgrade_cafe_kiosk_c6(scene, which="kiosk")
            stats["hero"] += 2
    except Exception as e:
        print(f"c6 hero {k} warn:", e)
        import traceback
        traceback.print_exc()
    try:
        st = add_street_atmosphere_c6(scene, k, rect, bld_polys)
        stats["street_atmo"] = st.get("lanterns", 0) + st.get("planter_boxes", 0) + st.get("roof_weather", 0)
    except Exception as e:
        print(f"c6 street atmo {k} warn:", e)
    return stats

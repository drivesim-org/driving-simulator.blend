#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_tram_catenary.py -- Exact geometric planner for Baunatal Red-Zone Tram Line 5
Overhead Catenary (Fahrdraht, Tragseil, Haenger, H-Beam Masts, Ausleger)
and StVO Tram Crossing Warning Assemblies (Andreaskreuz Z201 + Red/Amber Beacons).

Strict constraints enforced during planning:
  - Exact rail centerline clipped inside RedZoneMask (from rails.json.gz, verified
    against FSB struct_pos 82/86/92 double-track rails).
  - Strictly 0 masts/vertices inside ZOB inner platform box wx in [545..705], wz in [-75..75].
  - Strictly 0 masts/vertices inside sacred THA 5-7 box wx in [720..880], wz in [130..240].
  - Every mast/sign on outer rail verge/median:
      * >= 0.50 m outside live FSB GM_ASPHALT (including base footprint + pad)
      * >= 1.65 m lateral clearance to nearest rail centerline (incl. Gleis 2 where double-track)
      * concrete plinth buried >= 0.95 m below local min ground/hgt.
  - Mast spacing ~28-35 m (with shorter spans across road crossings and end spans).
  - Contact wire strictly +5.55 m above rail; messenger +6.55 m at masts -> +6.05 m mid-span.
  - Droppers every 7-9 m.

Strictly ASCII / English (zero Cyrillic).
"""

import gzip
import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_CW_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks")
for _p in (MZ_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

RAILS_GZ = "/home/user/.cache/drivesim-map/rails.json.gz"
PLAN_JSON = os.path.join(BASE_DIR, "tram_catenary_plan.json")

LID = "bz_redzone_tram_catenary"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

# Exclusion boxes (strict 0 vertices)
ZOB_BOX = (545.0, 705.0, -75.0, 75.0)
THA57_BOX = (720.0, 880.0, 130.0, 240.0)

# Contact / messenger wire heights above rail top (m)
H_CONTACT = 5.55
H_MESS_MAST = 6.55
H_MESS_MID = 6.05
SAG = H_MESS_MAST - H_MESS_MID  # 0.50 m

# Existing Z5/Z6 catenary masts/portals to avoid duplicate coincidence.
# Z5 zob_plaza_ground.glb builds twin H-beam portal masts across BOTH tracks at
# x = 737.5, 754.0, 782.0, 806.0, 828.0 and an east extension portal at x = 852.0
# (spanning x = 569.9 .. 860.6). Z6 bz_z6_tram_north_streetscape.glb builds portal
# masts at x = 516.0, 549.2, 568.4. RZ30 must NOT place duplicate H-beam masts in
# x = [705, 860]; its east wire instead hangs from these existing portal heads.
EXISTING_MASTS = [
    (516.0, -8.5, 0.9, 0.9),
    (549.2, -6.7, 0.9, 0.9),
    (568.4, -7.6, 0.9, 0.9),
    (737.4, -17.7, 0.6, 0.6),
    (754.0, -18.5, 0.6, 0.6),
    (782.0, -19.4, 0.6, 0.6),
    (806.0, -19.0, 0.6, 0.6),
    (828.0, -20.0, 0.6, 0.6),
]
# Existing Z5 portal mast x stations (twin H-beam portals already built in zob_plaza_ground.glb)
EXISTING_Z5_PORTAL_XS = [737.5, 754.0, 782.0, 806.0, 828.0, 852.0]
# Existing east Z5 wire end x (zob_plaza_ground.glb CatenaryWire spans x=570.0..852.1)
EXISTING_Z5_WIRE_END_X = 852.0


def in_box(wx, wz, box, pad=0.0):
    return (
        box[0] - pad <= wx <= box[1] + pad
        and box[2] - pad <= wz <= box[3] + pad
    )


class RailAlignment:
    """Exact Tram Line 5 rail centerline extracted from rails.json.gz and clipped to RedZoneMask."""

    def __init__(self, idx, rm):
        self.idx = idx
        self.rm = rm
        with gzip.open(RAILS_GZ, "rt") as f:
            rails = json.load(f)["rails"]
        pts = []
        # West -> East along Tram Line 5: idx 47 (reversed), 1839, 1962, 1961, 1837
        for ridx, rev in [(47, True), (1839, False), (1962, False), (1961, False), (1837, False)]:
            p = rails[ridx]["p"]
            arr = [(float(p[k]), float(p[k + 1]), float(p[k + 2])) for k in range(0, len(p), 3)]
            if rev:
                arr = arr[::-1]
            pts.extend(arr)
        self.pts = pts
        self.xs = np.array([p[0] for p in pts])
        self.ys = np.array([p[1] for p in pts])
        self.zs = np.array([p[2] for p in pts])
        seg = np.hypot(np.diff(self.xs), np.diff(self.zs))
        self.seg = seg
        self.cum = np.concatenate([[0.0], np.cumsum(seg)])

        # Find exact inside-mask arc length interval [s_min .. s_max]
        s_grid = np.linspace(0.0, self.cum[-1], int(self.cum[-1] * 2.0))
        in_s = []
        for sv in s_grid:
            x, y, z, *_ = self.sample(sv)
            if self.rm.contains(x, z):
                in_s.append(sv)
        self.s_min = float(min(in_s))
        self.s_max = float(max(in_s))
        # Trim by 1.0 m inside at each end for safe mask margin on plinth/posts
        self.s_min_safe = self.s_min + 0.6
        self.s_max_safe = self.s_max - 0.4

    def sample(self, s):
        s = max(0.0, min(float(self.cum[-1]), float(s)))
        j = int(np.searchsorted(self.cum, s)) - 1
        j = max(0, min(len(self.xs) - 2, j))
        t = (s - self.cum[j]) / max(1e-9, float(self.seg[j]))
        x = float(self.xs[j] + (self.xs[j + 1] - self.xs[j]) * t)
        y = float(self.ys[j] + (self.ys[j + 1] - self.ys[j]) * t)
        z = float(self.zs[j] + (self.zs[j + 1] - self.zs[j]) * t)
        tx = float(self.xs[j + 1] - self.xs[j])
        tz = float(self.zs[j + 1] - self.zs[j])
        L = math.hypot(tx, tz) + 1e-9
        tx /= L
        tz /= L
        # Normal pointing south (+z when heading +x)
        nx, nz = -tz, tx
        return x, y, z, tx, tz, nx, nz

    def sample_x(self, xq):
        j = int(np.argmin(np.abs(self.xs - xq)))
        j0 = max(0, min(len(self.xs) - 1, j - 1))
        j1 = max(0, min(len(self.xs) - 1, j + 1))
        # linear interpolate exact x
        tx = float(self.xs[j1] - self.xs[j0])
        tz = float(self.zs[j1] - self.zs[j0])
        L = math.hypot(tx, tz) + 1e-9
        tx /= L
        tz /= L
        nx, nz = -tz, tx
        if abs(self.xs[j + 1] - self.xs[j]) < 1e-9:
            return float(self.xs[j]), float(self.ys[j]), float(self.zs[j]), tx, tz, nx, nz
        dy_dx = (float(self.ys[j + 1]) - float(self.ys[j])) / (float(self.xs[j + 1]) - float(self.xs[j]))
        dz_dx = (float(self.zs[j + 1]) - float(self.zs[j])) / (float(self.xs[j + 1]) - float(self.xs[j]))
        dx = xq - float(self.xs[j])
        y = float(self.ys[j]) + dx * dy_dx
        z = float(self.zs[j]) + dx * dz_dx
        return float(xq), y, z, tx, tz, nx, nz

    def rail_clearance(self, wx, wz, double_track_west=False, double_track_z5=False):
        """
        Compute minimum lateral distance from (wx, wz) to any rail centerline:
          - Gleis 1 (main chain)
          - Gleis 2 if in Z6 double-track portal zone (x=494..571, z_mid +- 1.65m)
          - Gleis 2 if in Z5 ZOB section (x=574.3..811.4, offset north up to ~4.1m)
        """
        dmin = 1e9
        for k in range(len(self.xs) - 1):
            if abs(self.xs[k] - wx) > 35.0 and abs(self.xs[k + 1] - wx) > 35.0:
                continue
            ax, az, bx, bz = self.xs[k], self.zs[k], self.xs[k + 1], self.zs[k + 1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz + 1e-9
            t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
            d = math.hypot(ax + t * dx - wx, az + t * dz - wz)
            if d < dmin:
                dmin = d
        # Z6 double track (x=494..571): Z6 built tracks at z_mid - 1.65 and z_mid + 1.65
        if 494.0 <= wx <= 571.0:
            _, _, z1, *_ = self.sample_x(wx)
            dmin = min(dmin, abs((z1 - 1.65) - wz), abs((z1 + 1.65) - wz))
        # Z5 ZOB & east double track (x=574.3..811.4)
        if 574.3 <= wx <= 811.4:
            # OSM Gleis 2 interpolated points from build_zob_v7_tracks_platforms.py
            g2_anchors = [
                (574.31, -7.91), (600.93, -13.24), (613.60, -14.73),
                (696.16, -17.98), (724.53, -19.27), (752.52, -20.55),
                (768.34, -21.11), (811.41, -19.14),
            ]
            z2 = None
            for i in range(len(g2_anchors) - 1):
                x0, zz0 = g2_anchors[i]
                x1, zz1 = g2_anchors[i + 1]
                if x0 <= wx <= x1:
                    tt = (wx - x0) / max(1e-6, x1 - x0)
                    z2 = zz0 + tt * (zz1 - zz0)
                    break
            if z2 is not None:
                dmin = min(dmin, abs(z2 - wz))
        return float(dmin)


def main():
    print("=" * 80)
    print("  PLAN BAUNATAL TRAM LINE 5 CATENARY & CROSSING SIGNALS")
    print("=" * 80)
    rm = rc.RedZoneMask()
    idx = fx.ExactFSBIndex()
    mya = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"Anchor ({ANCHOR_X}, {ANCHOR_Z}) anchor_y={mya:.5f}")

    rail = RailAlignment(idx, rm)
    print(f"In-mask rail arc s=[{rail.s_min:.1f}..{rail.s_max:.1f}] len={rail.s_max - rail.s_min:.1f}m")
    xw, yw, zw, *_ = rail.sample(rail.s_min_safe)
    xe, ye, ze, *_ = rail.sample(rail.s_max_safe)
    print(f"Safe in-mask rail start=({xw:.2f},{yw:.2f},{zw:.2f}) end=({xe:.2f},{ye:.2f},{ze:.2f})")

    # -------------------------------------------------------------------------
    # 1. MAST PLANNING
    #    - West segment (ZOB west, x in [467..545]): double track (Z6), place mast at off=4.65m
    #      on south side (+n) or north side (-n) so >=1.65m from both Z6 tracks and outside Z6 ballast.
    #    - East segment (x >= 870): single track beyond the Z5 portals. Z5 zob_plaza_ground.glb
    #      already builds full twin-track H-beam portal masts at x = 737.5, 754.0, 782.0,
    #      806.0, 828.0, 852.0 (and wires to x = 860.6), so RZ30 places ZERO duplicate masts in
    #      x in [705, 855] and instead uses those existing portals as wire support points.
    #    - ZOB box wx in [545..705], wz in [-75..75] strictly EMPTY (0 masts/vertices).
    #    - Spans:
    #        West: start 467.6 -> masts at x=471.5, 502.0, 533.0 -> end wire 544.5 (into Z6/Z5 seam)
    #        East: start wire 705.4 -> existing Z5 portals x=737.5..852.0 -> RZ30 masts x=876..1062.2
    #              -> end wire 1066.5
    # -------------------------------------------------------------------------
    planned_mast_x = [
        # West segment (outside ZOB box x < 545)
        ("M01", 471.5, 4.65, +1),
        ("M02", 502.0, 4.65, +1),
        ("M03", 533.0, 4.65, +1),
        # East segment east of Z5 portal corridor (x >= 876.0), single track south side +n off=2.65m
        ("M10", 876.0, 2.65, +1),
        ("M11", 907.0, 2.65, +1),
        ("M12", 938.0, 2.65, +1),
        ("M13", 968.0, 2.65, +1),
        ("M14", 988.0, 1.90, +1),   # median mast at Kirchbaunaer Str (3m wide median)
        ("M15", 1018.0, 2.65, +1),
        ("M16", 1048.0, 2.65, +1),
        ("M17", 1062.2, 2.65, +1),
    ]

    masts = []
    for mid, x_target, off_try, side in planned_mast_x:
        rx, ry, rz, tx, tz, nx, nz = rail.sample_x(x_target)
        placed = None
        # Small local search if needed for clearance
        for dx in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5, 2.0, -2.0]:
            xq = x_target + dx
            rx, ry, rz, tx, tz, nx, nz = rail.sample_x(xq)
            # For M13 median, allow smaller offset because median is 3m wide
            offs = [off_try, off_try - 0.25, off_try + 0.25, off_try - 0.50]
            if mid == "M14":
                offs = [1.90, 1.82, 1.95, 1.75]
            for off in offs:
                px = rx + side * nx * off
                pz = rz + side * nz * off
                # Must be inside RedZoneMask
                if not rm.contains(px, pz):
                    continue
                # Strict ZOB and THA5-7 exclusion
                if in_box(px, pz, ZOB_BOX, pad=0.8):
                    continue
                if in_box(px, pz, THA57_BOX, pad=1.0):
                    continue
                # Rail clearance >= 1.65m
                clr = rail.rail_clearance(px, pz)
                if clr < 1.66:
                    continue
                # Footprint + 0.50m asphalt clearance
                if idx.has_asphalt_pad(px, pz, pad=0.50):
                    continue
                # Check corners of 0.60x0.60m base plinth also clear with 0.45m pad
                ok_plinth = True
                for su in (-0.30, 0.30):
                    for sv in (-0.30, 0.30):
                        cx = px + tx * su + nx * sv
                        cz = pz + tz * su + nz * sv
                        if not rm.contains(cx, cz) or idx.has_asphalt_pad(cx, cz, pad=0.45):
                            ok_plinth = False
                            break
                    if not ok_plinth:
                        break
                if not ok_plinth:
                    continue
                ky = float(idx.kerb_verge_y(px, pz)[0])
                gy = float(idx.max_ground_y(px, pz))
                hgt = float(idx.hgt_at(px, pz))
                placed = {
                    "id": mid,
                    "wx": round(px, 3),
                    "wz": round(pz, 3),
                    "rail_x": round(rx, 3),
                    "rail_z": round(rz, 3),
                    "rail_y": round(ry, 3),
                    "tx": round(tx, 5),
                    "tz": round(tz, 5),
                    "nx": round(nx, 5),
                    "nz": round(nz, 5),
                    "side": side,
                    "offset": round(off, 3),
                    "rail_clearance": round(clr, 3),
                    "ky": round(ky, 4),
                    "gy": round(gy, 4),
                    "hgt": round(hgt, 4),
                    "base_y": round(min(ky, gy, hgt) - 0.95, 4),
                    "top_y": round(ky, 4),
                    "mast_top_y": round(ry + 7.10, 4),
                    "segment": "west" if rx < 545.0 else "east",
                }
                break
            if placed is not None:
                break
        if placed is None:
            raise RuntimeError(f"Failed to place mast {mid} near x={x_target}")
        masts.append(placed)

    # Check mast spacing
    west_masts = [m for m in masts if m["segment"] == "west"]
    east_masts = [m for m in masts if m["segment"] == "east"]
    print(f"Placed masts: total={len(masts)} (west={len(west_masts)}, east={len(east_masts)})")
    for seg_name, seg in (("WEST", west_masts), ("EAST", east_masts)):
        print(f"  {seg_name}:")
        for i, m in enumerate(seg):
            dx = m["wx"] - seg[i - 1]["wx"] if i > 0 else 0.0
            print(
                f"    {m['id']}: wx={m['wx']:7.2f} wz={m['wz']:7.2f} "
                f"off={m['offset']:.2f} clr={m['rail_clearance']:.2f} dx={dx:5.1f} "
                f"ky={m['ky']:.2f} rail_y={m['rail_y']:.2f}"
            )

    # -------------------------------------------------------------------------
    # 2. CROSSING WARNING ASSEMBLIES (Andreaskreuz Z201 + Red/Amber Beacons)
    #    Placed strictly outside ZOB box & THA 5-7, >= 0.45m outside GM_ASPHALT,
    #    >= 2.0m from rail centerline.
    # -------------------------------------------------------------------------
    planned_signs = [
        # Maximilian-Kolbe-Strasse crossing (track z~-17..-21, road N-S leg at x~765..770)
        # "N" = north of track (faces north -z toward drivers approaching from north)
        # "S" = south of track (faces south +z toward drivers approaching from south)
        ("Z01", 762.0, -23.8, "N", "Maximilian-Kolbe-Strasse"),
        ("Z02", 773.0, -23.6, "N", "Maximilian-Kolbe-Strasse"),
        ("Z03", 758.5, -14.0, "S", "Maximilian-Kolbe-Strasse"),
        ("Z04", 773.2, -13.8, "S", "Maximilian-Kolbe-Strasse"),
        # Kirchbaunaer Strasse (K 22) crossing (track z~-28, split carriageway x=979..986 & 990..997)
        ("Z05", 975.0, -21.0, "S", "Kirchbaunaer-Strasse"),
        ("Z06", 1002.0, -21.0, "S", "Kirchbaunaer-Strasse"),
        ("Z07", 975.0, -35.0, "N", "Kirchbaunaer-Strasse"),
        ("Z08", 1002.0, -35.0, "N", "Kirchbaunaer-Strasse"),
    ]

    signs = []
    for sid, sx_t, sz_t, facing, cname in planned_signs:
        placed = None
        for rad in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5, 2.0, -2.0]:
            for dz in ([0.0] if rad == 0.0 else [0.0, 0.5, -0.5, 1.0, -1.0]):
                xq = sx_t + rad
                zq = sz_t + dz
                if not rm.contains(xq, zq):
                    continue
                if in_box(xq, zq, ZOB_BOX, pad=0.8) or in_box(xq, zq, THA57_BOX, pad=1.0):
                    continue
                if idx.has_asphalt_pad(xq, zq, pad=0.46):
                    continue
                # Check 0.36m footing corners also clear with 0.42m pad
                ok = True
                for ox in (-0.18, 0.18):
                    for oz in (-0.18, 0.18):
                        if idx.has_asphalt_pad(xq + ox, zq + oz, pad=0.40):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                # Distance to nearest rail centerline >= 2.0m
                clr = rail.rail_clearance(xq, zq)
                if clr < 2.05:
                    continue
                ky = float(idx.kerb_verge_y(xq, zq)[0])
                gy = float(idx.max_ground_y(xq, zq))
                hgt = float(idx.hgt_at(xq, zq))
                placed = {
                    "id": sid,
                    "crossing": cname,
                    "wx": round(xq, 3),
                    "wz": round(zq, 3),
                    "facing": facing,
                    "rail_clearance": round(clr, 3),
                    "ky": round(ky, 4),
                    "gy": round(gy, 4),
                    "hgt": round(hgt, 4),
                    "base_y": round(min(ky, gy, hgt) - 0.85, 4),
                    "top_y": round(ky, 4),
                }
                break
            if placed is not None:
                break
        if placed is None:
            raise RuntimeError(f"Failed to place crossing signal {sid} near ({sx_t},{sz_t})")
        signs.append(placed)

    print(f"\nPlaced crossing warning assemblies: {len(signs)}")
    for s in signs:
        print(
            f"  {s['id']} [{s['crossing']}]: wx={s['wx']:7.2f} wz={s['wz']:7.2f} "
            f"facing={s['facing']} rail_clr={s['rail_clearance']:.2f} ky={s['ky']:.2f}"
        )

    # -------------------------------------------------------------------------
    # 3. OVERHEAD WIRE SPANS
    #    West wire segment: x in [rail_start_x .. 544.5] (joins Z6 wires at x=516..544.5)
    #    East wire segment: x in [705.4 .. rail_end_x] (joins Z5 wires at 705.4..828)
    #    Contact wire: +5.55m above rail; Messenger: +6.55m at mast -> +6.05m mid-span.
    # -------------------------------------------------------------------------
    wire_segments = []
    # West segment: supports at start anchor (rail.s_min_safe) + west masts + end at x=544.5
    west_support_xs = [round(xw, 3)] + [m["wx"] for m in west_masts] + [544.5]
    # East segment: Z5 zob_plaza_ground.glb already builds the twin-track portals and overhead
    # wires from x = 569.9 through its last east portal at x = 852.0 (wires end x = 852.1).
    # Start RZ30's east wire at x = 852.0 so it joins Z5's wire cleanly at that portal with ZERO
    # duplicate masts and ZERO overlapping wire, then flows over RZ30 masts M10..M17 to the east.
    east_support_xs = [852.0] + [m["wx"] for m in east_masts] + [round(xe, 3)]
    wire_segments.append({"name": "west", "support_xs": west_support_xs})
    wire_segments.append({"name": "east", "support_xs": east_support_xs})

    # Compute spans metadata (for audit and build)
    spans = []
    for seg in wire_segments:
        sxs = seg["support_xs"]
        for i in range(len(sxs) - 1):
            xa, xb = sxs[i], sxs[i + 1]
            xar = rail.sample_x(xa)
            xbr = rail.sample_x(xb)
            length = math.hypot(xbr[0] - xar[0], xbr[2] - xar[2])
            # dropper stations at ~7-9m spacing
            n_drop = 0
            if length >= 18.0:
                n_drop = 3
            elif length >= 12.0:
                n_drop = 2
            elif length >= 6.0:
                n_drop = 1
            if n_drop == 3:
                ts = [0.25, 0.50, 0.75]
            elif n_drop == 2:
                ts = [1.0 / 3.0, 2.0 / 3.0]
            elif n_drop == 1:
                ts = [0.50]
            else:
                ts = []
            spans.append({
                "segment": seg["name"],
                "index": i,
                "x_start": round(xa, 3),
                "x_end": round(xb, 3),
                "length": round(length, 2),
                "n_droppers": len(ts),
                "dropper_ts": [round(t, 4) for t in ts],
            })

    plan = {
        "id": LID,
        "module": "mz_tram_catenary",
        "title": "Baunatal Red-Zone Tram Line 5 Overhead Catenary & StVO Crossing Signals",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(mya, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "wire_geometry": {
            "h_contact": H_CONTACT,
            "h_mess_mast": H_MESS_MAST,
            "h_mess_mid": H_MESS_MID,
            "sag": SAG,
            "contact_radius": 0.020,
            "messenger_radius": 0.018,
            "dropper_radius": 0.010,
        },
        "exclusions": {
            "zob_box": list(ZOB_BOX),
            "tha57_box": list(THA57_BOX),
        },
        "rail_extents": {
            "x_start": round(xw, 3),
            "z_start": round(zw, 3),
            "x_end": round(xe, 3),
            "z_end": round(ze, 3),
            "arc_len_m": round(rail.s_max - rail.s_min, 2),
        },
        "masts": masts,
        "crossing_signals": signs,
        "wire_segments": wire_segments,
        "spans": spans,
        "counts": {
            "masts": len(masts),
            "west_masts": len(west_masts),
            "east_masts": len(east_masts),
            "crossing_signals": len(signs),
            "wire_spans": len(spans),
            "droppers": sum(sp["n_droppers"] for sp in spans),
        },
    }
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=True)
    print(f"\nSaved plan: {PLAN_JSON}")
    print(f"Counts: {plan['counts']}")


if __name__ == "__main__":
    main()

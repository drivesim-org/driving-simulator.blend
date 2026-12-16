#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_wayfinding.py -- Fast vectorized junction placement planner for Baunatal
Red-Zone German signage (Strassenschilder + Wegweiser + P-Parkleitsystem).

Strictly enforces:
  - exact RedZoneMask.contains(x, z) == True for post center and every footprint corner
  - outside THA 5-7 (pad 10 m)
  - zero building overlap (FSB bldg occupancy raster 0.5 m)
  - zero GM_ASPHALT hits + >= 0.55 m asphalt clearance (vertex audit needs >= 0.45 m outside GM_ASPHALT)
  - >= 1.6 m from FSB signs, lamps, and crosswalk bollards/tactiles/gullies
  - ground triangle present at post location (len(mats) > 0)

Strictly ASCII / English identifiers and JSON output (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

CW_MANIFEST = os.path.join(CROSSWALK_DIR, "mz_crosswalks_manifest.json")
BLDG_NPZ = os.path.join(BASE_DIR, "fsb_bldg_occ.npz")
BLDG_JSON = os.path.join(BASE_DIR, "fsb_bldg_occ.json")
PLAN_JSON = os.path.join(BASE_DIR, "wayfinding_plan.json")

THA57 = (720.0, 880.0, 130.0, 240.0)
THA57_SAFE_PAD = 12.0

STREET_SPECS = [
    ("fea_mid",      "Friedrich-Ebert-Allee",    (393.3, -303.1)),
    ("fea_stadt",    "Friedrich-Ebert-Allee",    (717.7, -265.1)),
    ("fea_europa",   "Friedrich-Ebert-Allee",    (830.8, -353.4)),
    ("tha_west",     "Theodor-Heuss-Allee",      (655.7,  193.1)),
    ("tha_curve",    "Theodor-Heuss-Allee",      (603.4,  215.1)),
    ("tha_sw",       "Theodor-Heuss-Allee",      (595.3,  223.6)),
    ("alt_aqua",     "Altenritter Straße",       (614.4, -711.0)),
    ("alt_park",     "Altenritter Straße",       (747.0, -679.5)),
    ("alt_rathaus",  "Altenritter Straße",       (886.7, -648.0)),
    ("alt_west",     "Altenritter Straße",       (497.1, -738.8)),
    ("alt_baun_ne",  "Altenritter Straße",       (1180.0, -578.2)),
    ("kirch_round",  "Kirchbaunaer Straße",      (1076.0, -331.5)),
    ("kirch_mozart", "Kirchbaunaer Straße",      (1049.6,  140.9)),
    ("kirch_markt",  "Kirchbaunaer Straße",      (998.1, -149.9)),
    ("kirch_mitte",  "Kirchbaunaer Straße",      (990.7,  -47.0)),
    ("nordhoff_ne",  "Heinrich-Nordhoff-Straße", (1241.5, -586.2)),
    ("nordhoff_mid", "Heinrich-Nordhoff-Straße", (1136.9, -451.7)),
    ("nordhoff_sw",  "Heinrich-Nordhoff-Straße", (1043.8, -350.3)),
    ("rd_nord",      "Rudolf-Diesel-Straße",     (556.4,   59.0)),
    ("rd_mid",       "Rudolf-Diesel-Straße",     (558.9, -170.3)),
    ("rd_south",     "Rudolf-Diesel-Straße",     (525.7, -310.5)),
    ("rd_tha",       "Rudolf-Diesel-Straße",     (569.0,  135.3)),
    ("birken_ne",    "Birkenallee",              (1153.6, -674.5)),
    ("birken_w",     "Birkenallee",              (1121.2, -694.7)),
    ("ulmen_mid",    "Ulmenstraße",              (1172.8, -626.0)),
    ("ulmen_n",      "Ulmenstraße",              (1186.7, -584.1)),
    ("mozart_tha",   "Mozartstraße",             (891.0,  170.2)),
    ("mozart_mid",   "Mozartstraße",             (998.8,  184.9)),
    ("mozart_e",     "Mozartstraße",             (1003.9, 154.9)),
    ("mozart_s",     "Mozartstraße",             (1070.1, 256.4)),
    ("cb_rd",        "Carl-Bantzer-Straße",      (561.9,  104.5)),
    ("cb_zob",       "Carl-Bantzer-Straße",      (716.1,   45.6)),
    ("cb_mid",       "Carl-Bantzer-Straße",      (636.7,   57.6)),
    ("cb_sw",        "Carl-Bantzer-Straße",      (558.7,    7.1)),
    ("sds_west",     "Schulze-Delitzsch-Straße", (-389.0, -454.0)),
    ("sds_junc",     "Schulze-Delitzsch-Straße", (-355.3, -446.9)),
    ("markt_platz",  "Marktstraße",              (977.1, -230.3)),
    ("markt_nord",   "Marktstraße",              (956.4, -155.8)),
    ("markt_zob",    "Marktstraße",              (885.1,  -34.2)),
    ("markt_east",   "Marktstraße",              (863.9,  -32.8)),
    ("wiesen_west",  "Im Wiesental",             (1033.6, -143.2)),
    ("wiesen_mid",   "Im Wiesental",             (1060.0, -139.1)),
    ("wiesen_kirch", "Im Wiesental",             (1083.1, -135.6)),
    ("einstein_j",   "Albert-Einstein-Straße",   (66.1,  -344.2)),
    ("einstein_m",   "Albert-Einstein-Straße",   (61.7,  -272.6)),
    ("einstein_n",   "Albert-Einstein-Straße",   (59.9,  -249.7)),
    ("kolbe_zob",    "Maximilian-Kolbe-Straße",  (686.1,   -27.4)),
    ("kolbe_w",      "Maximilian-Kolbe-Straße",  (661.0,   -37.5)),
    ("glatzer_sw",   "Glatzer Straße",           (-441.8, -330.8)),
    ("glatzer_n",    "Glatzer Straße",           (-354.5, -129.1)),
    ("glatzer_ne",   "Glatzer Straße",           (-308.0, -112.6)),
    ("duerer_e",     "Dürerstraße",              (1016.0,   64.0)),
    ("duerer_w",     "Dürerstraße",              (953.4,   163.4)),
    ("stadtpark",    "Am Stadtpark",             (747.0,  -679.5)),
    ("kollwitz",     "Käthe-Kollwitz-Weg",       (655.7,   193.1)),
    ("zwehrener",    "Zwehrener Weg",            (1197.0, -637.0)),
    ("neue_str",     "Neue Straße",              (1180.0, -578.2)),
]

TOWER_SPECS = [
    {
        "id": "ww_fea_kirch",
        "junction_xy": (393.3, -303.1),
        "title": "Friedrich-Ebert-Allee / Kirchbaunaer-Arc Arterial",
        "panels": [
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "up"},
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "up"},
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "right"},
            {"kind": "white",  "text": "Cineplex", "arrow": "right"},
        ],
    },
    {
        "id": "ww_fea_europa",
        "junction_xy": (830.8, -353.4),
        "title": "Friedrich-Ebert-Allee / Europaplatz Roundabout",
        "panels": [
            {"kind": "yellow", "text": "VW-Werk", "arrow": "right"},
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "right"},
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "left"},
            {"kind": "white",  "text": "Cineplex", "arrow": "right"},
            {"kind": "blue",   "text": "P Parkhaus", "arrow": "left"},
        ],
    },
    {
        "id": "ww_rd_south",
        "junction_xy": (525.7, -310.5),
        "title": "Rudolf-Diesel / FEA / Carl-Benz 5-Arm Junction",
        "panels": [
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "up"},
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "up"},
            {"kind": "yellow", "text": "Parkstadion", "arrow": "left"},
            {"kind": "yellow", "text": "VW-Werk", "arrow": "up"},
            {"kind": "blue",   "text": "P Parkstadion", "arrow": "left"},
        ],
    },
    {
        "id": "ww_alt_aqua",
        "junction_xy": (614.4, -711.0),
        "title": "Altenritter / AquaPark / KSV Sportwelt Approach",
        "panels": [
            {"kind": "yellow", "text": "AquaPark", "arrow": "left"},
            {"kind": "yellow", "text": "Rundsporthalle", "arrow": "left"},
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "right"},
            {"kind": "white",  "text": "KSV Sportwelt", "arrow": "left"},
            {"kind": "blue",   "text": "P AquaPark", "arrow": "left"},
        ],
    },
    {
        "id": "ww_alt_park",
        "junction_xy": (747.0, -679.5),
        "title": "Altenritter / Am Stadtpark / AquaPark East",
        "panels": [
            {"kind": "yellow", "text": "AquaPark", "arrow": "right"},
            {"kind": "yellow", "text": "Rundsporthalle", "arrow": "up"},
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "right"},
            {"kind": "white",  "text": "KSV Sportwelt", "arrow": "right"},
        ],
    },
    {
        "id": "ww_alt_rathaus",
        "junction_xy": (886.7, -648.0),
        "title": "Altenritter / Rathaus / Großenritte West Corridor",
        "panels": [
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "right"},
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "up"},
            {"kind": "yellow", "text": "Hertingshausen", "arrow": "left"},
            {"kind": "yellow", "text": "Großenritte", "arrow": "left"},
            {"kind": "blue",   "text": "P Rathaus", "arrow": "right"},
        ],
    },
    {
        "id": "ww_baun_ne",
        "junction_xy": (1241.5, -586.2),
        "title": "Altenritter / Heinrich-Nordhoff / L3219 Altenbauna Gate",
        "panels": [
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "right"},
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "left"},
            {"kind": "yellow", "text": "VW-Werk", "arrow": "right"},
            {"kind": "yellow", "text": "Birkenallee", "arrow": "left"},
        ],
    },
    {
        "id": "ww_kirch_round",
        "junction_xy": (1076.0, -331.5),
        "title": "Kirchbaunaer / Heinrich-Nordhoff Roundabout",
        "panels": [
            {"kind": "yellow", "text": "Baunatal-Altenbauna", "arrow": "left"},
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "right"},
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "left"},
            {"kind": "yellow", "text": "VW-Werk", "arrow": "left"},
        ],
    },
    {
        "id": "ww_cb_zob",
        "junction_xy": (716.1, 45.6),
        "title": "Carl-Bantzer / ZOB Stadtmitte Entry",
        "panels": [
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "up"},
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "up"},
            {"kind": "blue",   "text": "P Parkhaus", "arrow": "left"},
            {"kind": "white",  "text": "Cineplex", "arrow": "right"},
        ],
    },
    {
        "id": "ww_tha_west",
        "junction_xy": (603.4, 215.1),
        "title": "Theodor-Heuss-Allee / Carl-Bantzer West Curve",
        "panels": [
            {"kind": "yellow", "text": "Großenritte", "arrow": "left"},
            {"kind": "yellow", "text": "Hertingshausen", "arrow": "left"},
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "right"},
            {"kind": "blue",   "text": "P Parkhaus", "arrow": "right"},
        ],
    },
    {
        "id": "ww_duerer_mozart",
        "junction_xy": (953.4, 163.4),
        "title": "Dürerstraße / Mozartstraße / Stadtmitte North-East",
        "panels": [
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "up"},
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "up"},
            {"kind": "yellow", "text": "Hertingshausen", "arrow": "right"},
            {"kind": "yellow", "text": "Großenritte", "arrow": "up"},
        ],
    },
    {
        "id": "ww_rd_north",
        "junction_xy": (556.4, 59.0),
        "title": "Rudolf-Diesel / Carl-Bantzer North-West Arterial",
        "panels": [
            {"kind": "yellow", "text": "Parkstadion", "arrow": "left"},
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "up"},
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "right"},
            {"kind": "blue",   "text": "P Parkstadion", "arrow": "left"},
        ],
    },
    {
        "id": "ww_markt_zob",
        "junction_xy": (885.1, -34.2),
        "title": "Marktstraße / Carl-Bantzer Stadtmitte Core",
        "panels": [
            {"kind": "yellow", "text": "ZOB / Rathaus", "arrow": "left"},
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "up"},
            {"kind": "white",  "text": "Parkhaus", "arrow": "left"},
            {"kind": "white",  "text": "Cineplex", "arrow": "up"},
            {"kind": "blue",   "text": "P Rathaus", "arrow": "left"},
        ],
    },
    {
        "id": "ww_glatzer_west",
        "junction_xy": (-441.8, -330.8),
        "title": "Glatzer / Hirschberger West Ring Parkstadion Approach",
        "panels": [
            {"kind": "yellow", "text": "Parkstadion", "arrow": "up"},
            {"kind": "yellow", "text": "Kassel / L 3219", "arrow": "right"},
            {"kind": "yellow", "text": "Stadtmitte", "arrow": "right"},
        ],
    },
]

PARKLEIT_SPECS = [
    {"id": "pk_parkhaus",  "text": "P Parkhaus",      "arrow": "left",  "junction_xy": (716.1,  45.6)},
    {"id": "pk_aquapark",  "text": "P AquaPark",      "arrow": "left",  "junction_xy": (614.4, -711.0)},
    {"id": "pk_parkstad",  "text": "P Parkstadion",   "arrow": "left",  "junction_xy": (525.7, -310.5)},
    {"id": "pk_rathaus",   "text": "P Rathaus",       "arrow": "right", "junction_xy": (977.1, -230.3)},
    {"id": "pk_cineplex",  "text": "P Cineplex",      "arrow": "right", "junction_xy": (830.8, -353.4)},
    {"id": "pk_ksv",       "text": "P KSV Sportwelt", "arrow": "left",  "junction_xy": (747.0, -679.5)},
]


class OccupancyIndex:
    def __init__(self, npz_path, meta_path):
        data = np.load(npz_path)
        self.occ = data["occ"]
        self.meta = json.load(open(meta_path, "r", encoding="utf-8"))
        self.x0 = float(self.meta["x0"])
        self.z0 = float(self.meta["z0"])
        self.res = float(self.meta["res"])
        self.nz, self.nx = self.occ.shape

    def rect_hits(self, cx, cz, fx_dir, fz_dir, half_w, depth_front, depth_back, pad=0.50):
        tx, tz = -fz_dir, fx_dir
        u = -half_w - pad
        while u <= half_w + pad + 1e-6:
            v = -depth_back - pad
            while v <= depth_front + pad + 1e-6:
                qx = cx + fx_dir * v + tx * u
                qz = cz + fz_dir * v + tz * u
                ix = int(math.floor((qx - self.x0) / self.res))
                iz = int(math.floor((qz - self.z0) / self.res))
                if 0 <= ix < self.nx and 0 <= iz < self.nz:
                    if self.occ[iz, ix]:
                        return True
                v += 0.30
            u += 0.30
        return False


class LocalWindow:
    """Vectorized 0.25 m raster of FSB ground materials & heights around a junction."""
    def __init__(self, idx, mask, cx, cz, half=30.0, res=0.25):
        self.x0 = cx - half
        self.z0 = cz - half
        self.half = half
        self.res = res
        n = int(round(2.0 * half / res)) + 1
        self.n = n
        xs = self.x0 + np.arange(n) * res
        zs = self.z0 + np.arange(n) * res
        GX, GZ = np.meshgrid(xs, zs)
        qx = GX.ravel()
        qz = GZ.ravel()
        m = len(qx)

        has_asph = np.zeros(m, dtype=bool)
        has_non_asph = np.zeros(m, dtype=bool)
        y_val = np.full(m, -1e9, dtype=np.float64)

        cell = idx.cell_size
        gx_c = np.floor(qx / cell).astype(np.int64)
        gz_c = np.floor(qz / cell).astype(np.int64)
        cell_keys = (gx_c + 32768) * 100000 + (gz_c + 32768)
        order = np.argsort(cell_keys)
        sorted_keys = cell_keys[order]
        uniq_k, start_idx = np.unique(sorted_keys, return_index=True)
        ends = np.r_[start_idx[1:], m]
        grid = idx.grid
        tris = idx.tris
        mats = idx.mats
        den = idx.den

        for ui in range(len(uniq_k)):
            k = int(uniq_k[ui])
            cxl = (k // 100000) - 32768
            czl = (k % 100000) - 32768
            cand_lists = []
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    a = grid.get((cxl + dx, czl + dz))
                    if a is not None:
                        cand_lists.append(a)
            if not cand_lists:
                continue
            tids = np.concatenate(cand_lists) if len(cand_lists) > 1 else cand_lists[0]
            pids = order[start_idx[ui] : ends[ui]]
            tx = tris[tids]  # (K,3,3)
            x0t, y0t, z0t = tx[:, 0, 0], tx[:, 0, 1], tx[:, 0, 2]
            x1t, y1t, z1t = tx[:, 1, 0], tx[:, 1, 1], tx[:, 1, 2]
            x2t, y2t, z2t = tx[:, 2, 0], tx[:, 2, 1], tx[:, 2, 2]
            dent = den[tids]
            okd = np.abs(dent) > 1e-10
            dens = np.where(okd, dent, 1.0)
            mt = mats[tids]
            is_a = (mt == 0)
            is_ns = (mt != 0)

            # Single vectorized block for all points in this cell
            px = qx[pids][:, None]  # (P,1)
            pz = qz[pids][:, None]
            w0 = ((z1t - z2t) * (px - x2t) + (x2t - x1t) * (pz - z2t)) / dens
            w1 = ((z2t - z0t) * (px - x2t) + (x0t - x2t) * (pz - z2t)) / dens
            w2 = 1.0 - w0 - w1
            inside = okd[None, :] & (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            any_h = inside.any(axis=1)
            if not np.any(any_h):
                continue
            has_asph[pids] |= (inside & is_a[None, :]).any(axis=1)
            has_non_asph[pids] |= (inside & is_ns[None, :]).any(axis=1)
            yy = w0 * y0t + w1 * y1t + w2 * y2t
            y_max = np.where(inside, yy, -1e9).max(axis=1)
            upd = any_h & (y_max > y_val[pids])
            y_val[pids[upd]] = y_max[upd]

        self.has_asph = has_asph.reshape(n, n)
        self.has_non_asph = has_non_asph.reshape(n, n)
        self.y_ground = y_val.reshape(n, n)
        self.asph_pad_085 = self._dilate(self.has_asph, 4)
        self.asph_pad_055 = self._dilate(self.has_asph, 2)

        # Exact RedZoneMask (margin_px=0 -> strict)
        mx = np.zeros((n, n), dtype=bool)
        for iz in range(n):
            wz = zs[iz]
            for ix in range(n):
                wx = xs[ix]
                mx[iz, ix] = mask.contains(wx, wz, margin_px=0)
        self.rz_mask = mx

    def _dilate(self, mask2d, r_cells):
        out = mask2d.copy()
        for dy in range(-r_cells, r_cells + 1):
            for dx in range(-r_cells, r_cells + 1):
                if dx * dx + dy * dy > r_cells * r_cells:
                    continue
                src = np.zeros_like(mask2d)
                y0s, y1s = max(0, -dy), min(self.n, self.n - dy)
                x0s, x1s = max(0, -dx), min(self.n, self.n - dx)
                y0d, y1d = max(0, dy), min(self.n, self.n + dy)
                x0d, x1d = max(0, dx), min(self.n, self.n + dx)
                src[y0d:y1d, x0d:x1d] = mask2d[y0s:y1s, x0s:x1s]
                out |= src
        return out

    def idx2(self, wx, wz):
        ix = int(round((wx - self.x0) / self.res))
        iz = int(round((wz - self.z0) / self.res))
        if 0 <= ix < self.n and 0 <= iz < self.n:
            return ix, iz
        return -1, -1

    def get_mask(self, wx, wz):
        ix, iz = self.idx2(wx, wz)
        return bool(self.rz_mask[iz, ix]) if ix >= 0 else False

    def get_asph_pad(self, wx, wz, tight=False):
        ix, iz = self.idx2(wx, wz)
        if ix < 0:
            return True
        return bool((self.asph_pad_055 if tight else self.asph_pad_085)[iz, ix])

    def get_y(self, wx, wz):
        ix, iz = self.idx2(wx, wz)
        if ix < 0:
            return None
        y = self.y_ground[iz, ix]
        return None if np.isnan(y) else float(y)


def load_existing_furniture():
    idx = fx.ExactFSBIndex()
    pts = []
    for s in idx.header_signs:
        pts.append((s["wx"], s["wz"], "fsb_sign"))
    for ix, iz in fx.REDZONE_TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        hdr, _ = fsu._read_fsb(p)
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        for o in hdr.get("objects", []):
            if o.get("k") == "lamp":
                pts.append((tcx + float(o["x"]), tcz + float(o["z"]), "fsb_lamp"))
    if os.path.exists(CW_MANIFEST):
        cw = json.load(open(CW_MANIFEST, "r", encoding="utf-8"))
        for it in cw.get("items", []):
            t = it.get("type", "")
            if t in ("bollard", "tactile_full", "tactile_ribbed", "tactile_blister", "gully"):
                pts.append((float(it["x"]), float(it["z"]), "cw_" + t))
    mp = os.path.join(MICROZONES_DIR, "mz31", "mz31_manifest.json")
    if os.path.exists(mp):
        m = json.load(open(mp, "r", encoding="utf-8"))
        for lp in m.get("lamp_positions", []):
            pts.append((float(lp[0]), float(lp[1]), "mz31_lamp"))
    return idx, pts


def in_tha57_safe(px, pz, pad=THA57_SAFE_PAD):
    return (
        THA57[0] - pad <= px <= THA57[1] + pad
        and THA57[2] - pad <= pz <= THA57[3] + pad
    )


def find_spot(cx, cz, idx, mask, occ, win, furn_arr, half_w, depth_front, depth_back,
              chosen_arr, min_furn_dist=1.9, min_chosen_dist=8.0,
              r_min=3.5, r_max=32.0, tight_asph=False):
    r = r_min
    while r <= r_max + 1e-6:
        n_ang = 96
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            px = cx + r * math.cos(ang)
            pz = cz + r * math.sin(ang)

            if in_tha57_safe(px, pz, THA57_SAFE_PAD):
                continue
            if not mask.contains(px, pz, margin_px=0):
                continue
            if win.get_asph_pad(px, pz, tight=tight_asph):
                continue

            fx_dir = cx - px
            fz_dir = cz - pz
            fl = math.hypot(fx_dir, fz_dir)
            if fl < 1e-3:
                continue
            fx_dir /= fl
            fz_dir /= fl
            tx, tz = -fz_dir, fx_dir

            if occ.rect_hits(px, pz, fx_dir, fz_dir, half_w, depth_front, depth_back, pad=0.45):
                continue

            # Footprint corners & ends: strict exact mask + asphalt clearance
            c_ok = True
            for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
                for sv in (-depth_back, 0.0, depth_front):
                    qx = px + fx_dir * sv + tx * (su * half_w)
                    qz = pz + fz_dir * sv + tz * (su * half_w)
                    if in_tha57_safe(qx, qz, 10.0) or not mask.contains(qx, qz, margin_px=0):
                        c_ok = False
                        break
                    if win.get_asph_pad(qx, qz, tight=True):
                        c_ok = False
                        break
                if not c_ok:
                    break
            if not c_ok:
                continue

            if len(furn_arr) > 0:
                d0 = float(np.min(np.hypot(furn_arr[:, 0] - px, furn_arr[:, 1] - pz)))
                if d0 < min_furn_dist:
                    continue
                for su in (-0.75 * half_w, 0.75 * half_w):
                    ex = px + tx * su
                    ez = pz + tz * su
                    if float(np.min(np.hypot(furn_arr[:, 0] - ex, furn_arr[:, 1] - ez))) < 1.6:
                        c_ok = False
                        break
                if not c_ok:
                    continue
            else:
                d0 = 99.0

            if len(chosen_arr) > 0:
                if float(np.min(np.hypot(chosen_arr[:, 0] - px, chosen_arr[:, 1] - pz))) < min_chosen_dist:
                    continue

            y_est = win.get_y(px, pz)
            if y_est is None:
                continue

            # Exact FSB ground / kerb query at post center
            hits = idx.hits_at(px, pz)
            if not hits:
                continue
            ky, gy, mats = idx.kerb_verge_y(px, pz)
            if 0 in mats:
                continue
            return {
                "x": round(px, 3),
                "z": round(pz, 3),
                "r_from_junc": round(r, 2),
                "fx": round(fx_dir, 5),
                "fz": round(fz_dir, 5),
                "tx": round(tx, 5),
                "tz": round(tz, 5),
                "yaw_from_north_deg": round(math.degrees(math.atan2(fx_dir, -fz_dir)), 2),
                "ky": round(float(ky), 4),
                "gy": round(float(gy), 4),
                "mats": sorted(mats),
                "d_furn": round(d0, 2),
            }
        r += 0.5
    return None


def main():
    t0 = time.time()
    idx, furn_pts = load_existing_furniture()
    mask = rc.RedZoneMask()
    occ = OccupancyIndex(BLDG_NPZ, BLDG_JSON)
    furn_arr = np.array([(p[0], p[1]) for p in furn_pts], dtype=np.float64)
    print(f"[plan] FSB idx ready: {len(idx.tris)} tris, {len(furn_pts)} furn pts ({time.time()-t0:.1f}s)", flush=True)

    windows = {}

    def get_win(cx, cz):
        key = (int(round(cx / 25.0)), int(round(cz / 25.0)))
        if key not in windows:
            windows[key] = LocalWindow(idx, mask, cx, cz, half=30.0, res=0.25)
        return windows[key]

    chosen = []
    plan = {"streets": [], "towers": [], "parkleit": [], "counts": {}}
    failed = []

    print("[plan] Searching street-name plaque sites...", flush=True)
    for key, name, (jx, jz) in STREET_SPECS:
        win = get_win(jx, jz)
        chosen_arr = np.array(chosen, dtype=np.float64) if chosen else np.zeros((0, 2))
        spot = find_spot(
            jx, jz, idx, mask, occ, win, furn_arr,
            half_w=0.92, depth_front=0.22, depth_back=0.22,
            chosen_arr=chosen_arr,
            min_furn_dist=2.0, min_chosen_dist=8.0, r_min=3.5, r_max=26.0, tight_asph=False,
        )
        if spot is None:
            spot = find_spot(
                jx, jz, idx, mask, occ, win, furn_arr,
                half_w=0.88, depth_front=0.22, depth_back=0.22,
                chosen_arr=chosen_arr,
                min_furn_dist=1.6, min_chosen_dist=5.0, r_min=3.5, r_max=38.0, tight_asph=True,
            )
        if spot is None:
            failed.append(("street", key, name, jx, jz))
            print(f"  [FAIL] street {key} {name} @ ({jx},{jz})", flush=True)
            continue
        chosen.append((spot["x"], spot["z"]))
        rec = {
            "id": f"wf_st_{key}",
            "kind": "street_plaque",
            "street_name": name,
            "junction_xy": [jx, jz],
            **spot,
        }
        plan["streets"].append(rec)
        print(f"  [OK] street {key:14s} ({name:24s}) @ ({spot['x']:7.2f},{spot['z']:7.2f}) r={spot['r_from_junc']:4.1f} mats={spot['mats']} ky={spot['ky']:.2f} dfurn={spot['d_furn']:.2f}", flush=True)

    print("[plan] Searching Wegweiser direction board sites...", flush=True)
    for spec in TOWER_SPECS:
        jx, jz = spec["junction_xy"]
        win = get_win(jx, jz)
        chosen_arr = np.array(chosen, dtype=np.float64) if chosen else np.zeros((0, 2))
        spot = find_spot(
            jx, jz, idx, mask, occ, win, furn_arr,
            half_w=1.30, depth_front=0.24, depth_back=0.24,
            chosen_arr=chosen_arr,
            min_furn_dist=2.2, min_chosen_dist=10.0, r_min=4.0, r_max=26.0, tight_asph=False,
        )
        if spot is None:
            spot = find_spot(
                jx, jz, idx, mask, occ, win, furn_arr,
                half_w=1.22, depth_front=0.24, depth_back=0.24,
                chosen_arr=chosen_arr,
                min_furn_dist=1.6, min_chosen_dist=6.0, r_min=4.0, r_max=38.0, tight_asph=True,
            )
        if spot is None:
            failed.append(("tower", spec["id"], spec["title"], jx, jz))
            print(f"  [FAIL] tower {spec['id']} @ ({jx},{jz})", flush=True)
            continue
        chosen.append((spot["x"], spot["z"]))
        rec = dict(spec)
        rec.update(spot)
        rec["kind"] = "wegweiser_tower"
        plan["towers"].append(rec)
        print(f"  [OK] tower {spec['id']:16s} @ ({spot['x']:7.2f},{spot['z']:7.2f}) r={spot['r_from_junc']:4.1f} mats={spot['mats']} ky={spot['ky']:.2f} dfurn={spot['d_furn']:.2f}", flush=True)

    print("[plan] Searching blue P Parkleitsystem board sites...", flush=True)
    for spec in PARKLEIT_SPECS:
        jx, jz = spec["junction_xy"]
        win = get_win(jx, jz)
        chosen_arr = np.array(chosen, dtype=np.float64) if chosen else np.zeros((0, 2))
        spot = find_spot(
            jx, jz, idx, mask, occ, win, furn_arr,
            half_w=0.68, depth_front=0.22, depth_back=0.22,
            chosen_arr=chosen_arr,
            min_furn_dist=2.0, min_chosen_dist=8.0, r_min=4.0, r_max=26.0, tight_asph=False,
        )
        if spot is None:
            spot = find_spot(
                jx, jz, idx, mask, occ, win, furn_arr,
                half_w=0.62, depth_front=0.22, depth_back=0.22,
                chosen_arr=chosen_arr,
                min_furn_dist=1.6, min_chosen_dist=5.0, r_min=4.0, r_max=36.0, tight_asph=True,
            )
        if spot is None:
            failed.append(("parkleit", spec["id"], spec["text"], jx, jz))
            print(f"  [FAIL] parkleit {spec['id']} @ ({jx},{jz})", flush=True)
            continue
        chosen.append((spot["x"], spot["z"]))
        rec = dict(spec)
        rec.update(spot)
        rec["kind"] = "parkleit_board"
        plan["parkleit"].append(rec)
        print(f"  [OK] parkleit {spec['id']:14s} @ ({spot['x']:7.2f},{spot['z']:7.2f}) r={spot['r_from_junc']:4.1f} mats={spot['mats']} ky={spot['ky']:.2f} dfurn={spot['d_furn']:.2f}", flush=True)

    plan["counts"] = {
        "street_plaques": len(plan["streets"]),
        "wegweiser_towers": len(plan["towers"]),
        "parkleit_boards": len(plan["parkleit"]),
        "failed": len(failed),
    }
    plan["failed"] = failed
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=True)
    print(f"[plan] saved {PLAN_JSON}: streets={len(plan['streets'])} towers={len(plan['towers'])} parkleit={len(plan['parkleit'])} failed={len(failed)} ({time.time()-t0:.1f}s)", flush=True)
    for it in failed:
        print("  FAILED:", it, flush=True)


if __name__ == "__main__":
    main()

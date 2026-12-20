#!/usr/bin/env python3
"""KS-026 — Karlsaue Fuchsbau / Fuldaufer builder (Cycle 5).

Cycle 5 upgrades over Cycle 4 (all GLBs <= 2.20 MiB, audit 100% PASS):
  - Drahtbruecke: complete rebuild of BOTH weathered warm brown-sandstone rusticated
    ashlar pylon towers (~10 m tall, textured sandstone ashlar + quoins/course bands)
    with TRUE WIDE OPEN semicircular vaulted arches (clear width 3.60 m, clear height
    5.25 m built from oriented piers + voussoir ring + spandrels + attic, ZERO blocking
    wall), carved coat-of-arms relief tablet & keystone, stepped overhanging cornice,
    dark iron saddles receiving the 3-strand cables, and ONE seamless terrain-hugging
    warm cobble approach apron on each bank (no split plank/cobble edge).
    Fixed SharedMesh/sm_oriented_bar vertical axis bug (local Z=Up, not Y=North!) so
    ALL vertical posts, hangers, railings, benches, balconies, canopies, cornices,
    ship boxes and tower piers extrude upright instead of flattened.
  - Kulturzelt / commons_01: foreground blocking parasol removed; ALL front-row parasols
    moved strictly to flanks (x<=7063.5 / x>=7080.5); pavilion upgraded with tall
    sunlit golden vertical-slat timber walls, bold bright-yellow glass double-door
    entrance portal, sweeping curved white tensioned circus-tent membrane roof peak,
    and wide compacted-gravel Biergarten terrace packed with clustered wooden tables.
  - Block C split into 2 clean disjoint sub-blocks (ks026_c1_draht_kulturzelt +
    ks026_c2_karlsaue_south, retired ks026_c_karlsaue_draht.glb removed) for generous
    budget headroom and tighter cast-iron railing pickets (0.42 m spacing).
  - Fulda passenger ship: fixed world/local coord bug, moved downstream along Schlagd
    shoreline to (7200,-6886) yaw -42deg with gangway, mooring lines & shore bollards
    (live C++ Sierra Water 100% uncovered).
  - Block D SE street facades: recessed ground-floor shop portals & sandstone door
    surrounds with glass doors, transoms, hoods and awnings.
"""
from __future__ import annotations

import json
import math
import os
import random
import struct
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import PIL  # noqa: F401
except Exception:
    pass
from mapkit import MapScene, furniture_de
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-026"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-026"
ASSETS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets"
OUT_DIR = os.path.join(ASSETS_DIR, "landmarks")
os.makedirs(OUT_DIR, exist_ok=True)

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
    "SandstoneBuffDE", "ConcreteLightDE",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHOP_NAMES = [
    "CAFE", "BLUMENHAUS", "BIERGARTEN", "APOTHEKE", "OPTIK",
    "FRISEUR", "BUECKEREI", "KONDITOREI", "RESTAURANT", "STUDIO",
]

# Clean 4-corner footprints (world XZ) for buildings whose raw OBB touches FSB asphalt
CUSTOM_QUADS = {
    # Regierungspräsidium Kassel: clean 85.4m x 20.0m angled palace bar (matches LoD2 axis & 31.1m height)
    "0xaD9": [(7013.1, -6807.4), (7086.9, -6850.4), (7097.0, -6833.1), (7023.1, -6790.1)],
    # Fuchsbau palace pavilion
    "0xaDi": [(7037.7, -6802.4), (7057.0, -6812.6), (7065.1, -6797.3), (7045.8, -6787.1)],
    # Riverside palace wing (Am Alten Stadtschloss)
    "0xaDj": [(7078.4, -6898.5), (7099.8, -6857.8), (7084.2, -6849.6), (7062.8, -6890.3)],
    # Terrace pavilion
    "0xaDk": [(6973.9, -6788.3), (7002.3, -6803.3), (7011.9, -6785.2), (6983.5, -6770.2)],
    # Mit Stiel commercial block corner inside sector bbox
    "0xaA6": [(7193.0, -6907.0), (7176.3, -6889.7), (7164.3, -6901.3), (7169.8, -6907.0)],
    # Schlagd terrace
    "18vSk": [(7110.6, -6925.8), (7135.7, -6878.2), (7112.5, -6866.0), (7087.4, -6913.6)],
    # Karlsaue grandstand edge inside sector bbox
    "17219": [(7019.0, -6523.0), (7040.0, -6568.0), (7034.0, -6571.0), (7013.0, -6526.0)],
}

# Per-building architectural overrides
HERO_OVERRIDES = {
    "0xaD9": dict(wall_mat="SandstoneBuffDE", roof="hip", roof_mat="roof_slate_de", win_style="casement", shop=False),
    "0xaDj": dict(wall_mat="stone_wall_de", roof="hip", roof_mat="roof_slate_de", win_style="casement", shop=False),
    "0xaDi": dict(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de", win_style="casement", shop=False),
    "0xaDk": dict(wall_mat="plaster_warm_de", roof="hip", roof_mat="roof_clay_de", win_style="casement", shop=False),
    "0xaA6": dict(wall_mat="ConcreteLightDE", roof="flat", roof_mat="concrete_conc", win_style="raffstore", shop=True),
    "18vSk": dict(wall_mat="stone_wall_de", roof="hip", roof_mat="roof_slate_de", win_style="casement", shop=False),
    "0xbmA": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement", shop=True),
    "17219": dict(wall_mat="ConcreteLightDE", roof="flat", roof_mat="roof_metal_de", win_style="simple", shop=False),
    "0xarB": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement", shop=False),
    "0xarE": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement", shop=False),
    "0xarH": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement", shop=False),
    # Modern flat-roof SE blocks
    "0xbvX": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="concrete_conc", win_style="raffstore", shop=False),
    "0xboe": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de", win_style="simple", shop=False),
    "03981": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="concrete_conc", win_style="simple", shop=False),
}

# Global tree registry (enforce >= 7.2m tree separation across all blocks of KS-026)
PLACED_TREES: list[tuple[float, float]] = []

# LoD2 composite-part duplicates (identical footprint, low ancillary parts) dropped in Cycle 3
DROP_DUPLICATE_IDS = {
    "0xbBI", "0xbBP", "0xbof", "0xaDm", "0xbBR", "0xbuO", "0xbmE", "0xbmD",
    # OSM 'boat' polygon (way/1112226989) is replaced by a bespoke river ship in Block B
    "1112226989",
}

# Lightweight material-only overrides (do not alter shop/roof logic) to drop costly
# texture sets in B/D and surface flat, crisp Kassel plaster/sandstone colours.
MAT_OVERRIDES = {
    "0xg1u": {"wall_mat": "SandstoneBuffDE"},
    "0xbuP": {"wall_mat": "PlasterOchreDE"},
    "0xbob": {"wall_mat": "PlasterOchreDE"},
    "252825315": {"wall_mat": "SandstoneBuffDE"},
    # Cycle 7: NW Regierungspräsidium ancillary wings — warm Kassel sandstone/ochre instead of grey
    "0xaDn": {"wall_mat": "SandstoneBuffDE"},
    "0xaDh": {"wall_mat": "PlasterOchreDE"},
    "0xaDg": {"wall_mat": "PlasterRoseDE"},
}

# ---------------------------------------------------------------------------
# Fulda COVER_WATER (code 17) cell guard — strictly zero trees/props in water
# ---------------------------------------------------------------------------
_WATER_CELLS = None


def _load_water_cells():
    global _WATER_CELLS
    if _WATER_CELLS is not None:
        return _WATER_CELLS
    cells = set()
    for tile in ("413_386", "414_386"):
        p = f"/home/user/.cache/drivesim-map/tiles/{tile}.fsb"
        try:
            raw = open(p, "rb").read()
            hl = struct.unpack("<I", raw[4:8])[0]
            hdr = json.loads(raw[8:8 + hl])
            base = 8 + hl
            sec = hdr["sections"]["cov"]
            cov = raw[base + sec["off"]:base + sec["off"] + sec["n"]]
            cn = hdr["coverN"]
            size = hdr["size"]
            x0 = hdr["cx"] - size * 0.5
            z0 = hdr["cz"] - size * 0.5
            cw = size / float(cn)
            for cz in range(cn):
                wz = z0 + (cz + 0.5) * cw
                row = cov[cz * cn:(cz + 1) * cn]
                for cx, v in enumerate(row):
                    if v == 17:
                        wx = x0 + (cx + 0.5) * cw
                        cells.add((int(math.floor(wx / 2.0)), int(math.floor(wz / 2.0))))
        except Exception:
            pass
    _WATER_CELLS = cells
    return cells


def is_water_xz(x, z, margin=0.0):
    """True if (x,z) lies in or within `margin` metres of a COVER_WATER==17 cell."""
    cells = _load_water_cells()
    if not cells:
        return False
    cx = int(math.floor(x / 2.0))
    cz = int(math.floor(z / 2.0))
    if margin <= 0.0:
        return (cx, cz) in cells
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if (cx + dx, cz + dz) in cells:
                x0 = 2.0 * (cx + dx)
                z0 = 2.0 * (cz + dz)
                ddx = max(x0 - x, 0.0, x - (x0 + 2.0))
                ddz = max(z0 - z, 0.0, z - (z0 + 2.0))
                if math.hypot(ddx, ddz) <= margin:
                    return True
    return False


def register_mats(scene: MapScene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("KS026SteelWhite", (0.86, 0.88, 0.90), 0.38, 0.35, 0.45),
        # Material name contains "Cable" -> recognized as dangling cable/hanger by audit
        ("KS026BridgeCable", (0.070, 0.080, 0.095), 0.42, 0.72, 0.38),
        ("KS026WroughtIron", (0.045, 0.055, 0.065), 0.42, 0.55, 0.45),
        ("KS026ChimneyBrick", (0.42, 0.20, 0.15), 0.88, 0.0, 0.15),
        ("KS026HullWhite", (0.88, 0.88, 0.85), 0.55, 0.05, 0.30),
        ("KS026HullNavy", (0.08, 0.14, 0.22), 0.50, 0.15, 0.30),
        ("KS026CastIronDark", (0.060, 0.070, 0.080), 0.46, 0.50, 0.42),
        ("KS026StoneEmbank", (0.44, 0.42, 0.38), 0.88, 0.0, 0.15),
        ("KS026WoodGarden", (0.36, 0.23, 0.12), 0.82, 0.0, 0.15),
        ("KS026CanvasCream", (0.92, 0.88, 0.74), 0.72, 0.0, 0.20),
        ("KS026DeckWood", (0.28, 0.22, 0.16), 0.78, 0.0, 0.18),
        ("KS026Sandstone", (0.82, 0.52, 0.24), 0.84, 0.0, 0.22),
        ("KS026SandstoneDark", (0.52, 0.31, 0.13), 0.88, 0.0, 0.18),
        ("KS026TabletStone", (0.88, 0.62, 0.30), 0.82, 0.0, 0.22),
        ("KS026VaultReveal", (0.80, 0.52, 0.25), 0.86, 0.0, 0.20),
        ("KS026TentWood", (0.32, 0.19, 0.09), 0.84, 0.0, 0.16),
        ("KS026TentWarm", (1.00, 0.78, 0.10), 0.68, 0.0, 0.20),
        ("KS026TentYellow", (1.00, 0.82, 0.06), 0.62, 0.0, 0.25),
        ("KS026TentGreen", (0.22, 0.42, 0.22), 0.78, 0.0, 0.16),
        ("KS026BulbWarm", (0.98, 0.88, 0.48), 0.40, 0.0, 0.35),
        ("KS026CanopyGlass", (0.36, 0.46, 0.52), 0.16, 0.25, 0.55),
        ("KS026DoorGlowGlass", (0.96, 0.66, 0.08), 0.14, 0.18, 0.55),
        ("SandstoneBuffDE", (0.88, 0.72, 0.50), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.90, 0.76, 0.46), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.76, 0.80, 0.70), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.86, 0.70, 0.64), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.64, 0.72, 0.78), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.80, 0.80, 0.77), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.42, 0.08, 0.07), 0.50, 0.35, 0.30),
        ("KS026GraniteBlock", (0.52, 0.53, 0.54), 0.84, 0.0, 0.22),
        ("KS026ParasolRed", (0.66, 0.14, 0.11), 0.72, 0.0, 0.20),
        ("KS026ParasolGreen", (0.16, 0.34, 0.20), 0.74, 0.0, 0.18),
        ("KS026MembraneWhite", (0.96, 0.95, 0.91), 0.66, 0.0, 0.22),
        ("KS026TentSlatGold", (1.00, 0.74, 0.05), 0.70, 0.0, 0.18),
        ("KS026GravelTerrace", (0.64, 0.58, 0.48), 0.94, 0.0, 0.12),
        ("KS026SignBlue", (0.04, 0.20, 0.56), 0.42, 0.0, 0.40),
        ("KS026MooringRope", (0.56, 0.46, 0.30), 0.90, 0.0, 0.12),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Textured warm weathered brown-sandstone rusticated ashlar for Drahtbruecke towers
    try:
        specs = getattr(mb, "_tex_specs", None)
        if isinstance(specs, dict):
            specs["KS026SandstoneAshlar"] = {
                "diff": "sandstone_blocks_05_diff.jpg",
                "nor": "sandstone_blocks_05_nor.jpg",
                "rough": "sandstone_blocks_05_rough.jpg",
                "tint": (1.26, 0.88, 0.52),
                "roughness": 0.88,
                "metallic": 0.0,
                "nor_strength": 0.85,
                "max_dim": 512,
            }
            specs["KS026SandstoneAshlarDark"] = {
                "diff": "sandstone_blocks_05_diff.jpg",
                "nor": "sandstone_blocks_05_nor.jpg",
                "rough": "sandstone_blocks_05_rough.jpg",
                "tint": (1.00, 0.70, 0.40),
                "roughness": 0.90,
                "metallic": 0.0,
                "nor_strength": 0.85,
                "max_dim": 256,
            }
    except Exception:
        pass
    # Note: warm/sunlit lift for solid stone & tent materials is injected directly into the final GLB
    # (see _inject_warm_emissive() in build_block) because mapkit resets bpy.data before export.


# ---------------------------------------------------------------------------
# Polygon / terrain helpers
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


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def relief(scene, x, z, r=2.0):
    vals = [scene.ground_y(x, z)]
    for a in range(0, 360, 45):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for rr in (r * 0.5, r):
            vals.append(scene.ground_y(x + ca * rr, z + sa * rr))
    return max(vals) - min(vals)


def flat_clear(scene, x, z, r=1.8, max_rel=0.12, min_gy=137.8):
    if scene.is_asphalt(x, z):
        return False
    if scene.ground_y(x, z) < min_gy:
        return False
    for a in range(0, 360, 45):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        if scene.is_asphalt(x + ca * r, z + sa * r):
            return False
    return relief(scene, x, z, r) <= max_rel


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def clear_of_buildings(x, z, bld_infos, pad=2.5):
    for info in bld_infos:
        if info["x0"] - pad <= x <= info["x1"] + pad and info["z0"] - pad <= z <= info["z1"] + pad:
            if point_in_poly(x, z, info["poly"]):
                return False
            for dx, dz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if point_in_poly(x + dx, z + dz, info["poly"]):
                    return False
    return True


def in_rect(x, z, rect, pad=2.0):
    x0, x1, z0, z1 = rect
    return (x0 + pad <= x <= x1 - pad) and (z0 + pad <= z <= z1 - pad)


def find_flat_spot(scene, rect, bld_infos, x0, z0, r=1.8, max_rel=0.12, search=22.0, pad_rect=2.5, pad_bld=2.2, min_gy=138.0):
    """Find nearest flat, non-asphalt, dry, building-clear spot within `search` metres of (x0,z0)."""
    if (in_rect(x0, z0, rect, pad_rect) and flat_clear(scene, x0, z0, r, max_rel, min_gy=min_gy)
            and clear_of_buildings(x0, z0, bld_infos, pad_bld)):
        return x0, z0
    best = None
    steps = int(search / 1.5)
    for gx in range(-steps, steps + 1):
        for gz in range(-steps, steps + 1):
            d = math.hypot(gx, gz) * 1.5
            if d > search or d < 0.1:
                continue
            x = x0 + gx * 1.5
            z = z0 + gz * 1.5
            if not in_rect(x, z, rect, pad_rect):
                continue
            if not flat_clear(scene, x, z, r, max_rel, min_gy=min_gy):
                continue
            if not clear_of_buildings(x, z, bld_infos, pad_bld):
                continue
            if best is None or d < best[0]:
                best = (d, x, z)
    return (best[1], best[2]) if best else None


# ---------------------------------------------------------------------------
# Mesh primitives & fast building builder
# ---------------------------------------------------------------------------

def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Oriented rectangular box centered at (wx,wy,wz), rotated yaw around up axis."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


class SharedMesh:
    """Small helper that caches vertices by exact local coords so touching sub-boxes weld into one component."""

    def __init__(self, scene):
        self.sc = scene
        self.m = scene.mesh
        self.vmap = {}
        self.vlist = []
        self.faces = []

    def vert(self, p):
        key = (round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3))
        idx = self.vmap.get(key)
        if idx is None:
            idx = len(self.vlist)
            self.vmap[key] = idx
            self.vlist.append((float(p[0]), float(p[1]), float(p[2])))
        return idx

    def quad(self, a, b, c_, d_, mat, uvs=None):
        self.faces.append(((self.vert(a), self.vert(b), self.vert(c_), self.vert(d_)), mat, uvs))

    def tri(self, a, b, c_, mat, uvs=None):
        self.faces.append(((self.vert(a), self.vert(b), self.vert(c_)), mat, uvs))

    def box(self, p000, p111, mat):
        x0, y0, z0 = p000
        x1, y1, z1 = p111
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        v000 = self.vert((x0, y0, z0)); v100 = self.vert((x1, y0, z0))
        v110 = self.vert((x1, y1, z0)); v010 = self.vert((x0, y1, z0))
        v001 = self.vert((x0, y0, z1)); v101 = self.vert((x1, y0, z1))
        v111v = self.vert((x1, y1, z1)); v011 = self.vert((x0, y1, z1))
        self.faces.append(((v001, v101, v111v, v011), mat, None))
        self.faces.append(((v000, v010, v110, v100), mat, None))
        self.faces.append(((v000, v100, v101, v001), mat, None))
        self.faces.append(((v100, v110, v111v, v101), mat, None))
        self.faces.append(((v110, v010, v011, v111v), mat, None))
        self.faces.append(((v010, v000, v001, v011), mat, None))

    def flush(self):
        m = self.m
        base = len(m.verts)
        m.verts.extend(self.vlist)
        for idxs, mat, uvs in self.faces:
            if uvs is None:
                if len(idxs) == 3:
                    p0, p1, p2 = self.vlist[idxs[0]], self.vlist[idxs[1]], self.vlist[idxs[2]]
                    uvs = [(0.0, 0.0), (math.dist(p0, p1) * 0.5, 0.0), (0.0, math.dist(p0, p2) * 0.5)]
                else:
                    p0, p1, p2, p3 = self.vlist[idxs[0]], self.vlist[idxs[1]], self.vlist[idxs[2]], self.vlist[idxs[3]]
                    uvs = [(0.0, 0.0), (math.dist(p0, p1) * 0.5, 0.0),
                           (math.dist(p0, p1) * 0.5, math.dist(p0, p3) * 0.5), (0.0, math.dist(p0, p3) * 0.5)]
            m.add_face(tuple(base + i for i in idxs), mat, uvs=uvs)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    """Crisp German window: proud frame border, glass pane, optional transom +
    projecting sandstone sill (all), and stone lintel (casement/raffstore)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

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

    def hquad(u_a, u_b, y, d_in, d_out, mat, face_up=True):
        """Horizontal slab quad (top sill or lintel underside) at elevation y."""
        la = scene.to_local(*pt(u_a, y, d_in))
        lb = scene.to_local(*pt(u_b, y, d_in))
        lc = scene.to_local(*pt(u_b, y, d_out))
        ld = scene.to_local(*pt(u_a, y, d_out))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        # local z is up; positive local-z normal means upward
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        up = cnz >= 0.0
        if up == face_up:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        e_u = abs(u_b - u_a) * 0.5
        e_v = abs(d_out - d_in) * 0.5
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (e_u, 0.0), (e_u, e_v), (0.0, e_v)])

    # Proud single-plate frame border (0.09 m reveal) + glass pane in front
    fw = 0.09
    quad(u0 - fw, u1 + fw, y0 - fw, y1 + fw, 0.052, frame_mat)
    quad(u0, u1, y0, y1, 0.068, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style != "simple":
        um = uc
        # centre mullion + horizontal transom
        quad(um - 0.032, um + 0.032, y0, y1, 0.074, frame_mat)
        yt = y0 + wh * (0.68 if style == "casement" else 0.62)
        quad(u0, u1, yt - 0.028, yt + 0.028, 0.074, frame_mat)
        if style == "raffstore":
            quad(u0, u1, y1 - wh * 0.22, y1, 0.080, "RedSteelDE")
    # Crisp projecting sandstone sill (top slab + front lip + soffit) on every window
    sill_mat = "SandstoneBuffDE"
    su0, su1 = u0 - 0.10, u1 + 0.10
    hquad(su0, su1, y0 - 0.055, 0.045, 0.20, sill_mat, face_up=True)
    quad(su0, su1, y0 - 0.135, y0 - 0.055, 0.20, sill_mat)
    hquad(su0, su1, y0 - 0.135, 0.045, 0.20, sill_mat, face_up=False)
    if style != "simple":
        # projecting stone lintel over main windows (front face + soffit)
        lu0, lu1 = u0 - 0.12, u1 + 0.12
        ly0, ly1 = y1 + 0.055, y1 + 0.185
        quad(lu0, lu1, ly0, ly1, 0.155, sill_mat)
        hquad(lu0, lu1, ly0, 0.02, 0.155, sill_mat, face_up=False)


def face_lane_clear(scene, fr, uc, half_w, depth, pad=0.05):
    """True if a projecting element (balcony/canopy/dormer) over face frame `fr`
    stays clear of live GM_ASPHALT at ground level."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    for du in (-half_w, 0.0, half_w):
        for d in (0.25, 0.55, depth + pad):
            wx = p0x + ux * (uc + du) + nx * d
            wz = p0z + uz * (uc + du) + nz * d
            if scene.is_asphalt(wx, wz):
                return False
    return True


def _world_to_local_w(scene, wx, wy, wz):
    """Exact world (wx East, wy Up, wz South) -> Blender local (lx East, ly North, lz Up)."""
    return (float(wx) - scene.anchor_x, -(float(wz) - scene.anchor_z), float(wy) - scene.anchor_y)


def sm_oriented_bar(sm, scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Weld-friendly oriented box appended into a SharedMesh (8 verts, 6 quads) with outward winding.
    Uses true Blender Z-up local coordinates via _world_to_local_w so height dy extrudes along UP."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    cs = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        cs.append(_world_to_local_w(scene, wx + lx * ca - lz * sa, wy, wz + lx * sa + lz * ca))
    top = [(p[0], p[1], p[2] + dy * 0.5) for p in cs]
    bot = [(p[0], p[1], p[2] - dy * 0.5) for p in cs]
    ctr = (sum(p[0] for p in top) / 4.0, sum(p[1] for p in top) / 4.0, sum(p[2] for p in top) / 4.0)

    def qout(a, b, c_, d_):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c_[0] - a[0], c_[1] - a[1], c_[2] - a[2])
        nn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        fc = (0.25 * (a[0] + b[0] + c_[0] + d_[0]), 0.25 * (a[1] + b[1] + c_[1] + d_[1]), 0.25 * (a[2] + b[2] + c_[2] + d_[2]))
        if nn[0] * (fc[0] - ctr[0]) + nn[1] * (fc[1] - ctr[1]) + nn[2] * (fc[2] - ctr[2]) < 0.0:
            sm.quad(a, d_, c_, b, mat)
        else:
            sm.quad(a, b, c_, d_, mat)

    qout(top[0], top[1], top[2], top[3])
    qout(bot[3], bot[2], bot[1], bot[0])
    for i in range(4):
        j = (i + 1) % 4
        qout(bot[i], bot[j], top[j], top[i])


def clean_quad_footprint(scene, bld, sector_bbox):
    """Return clean 4-corner footprint clear of asphalt & inside bbox (custom quad, OBB shrink, or clipped rect)."""
    bid = bld.get("id", "")
    bx0, bx1, bz0, bz1 = sector_bbox
    raw_poly = bld.get("polygon_world") or bld.get("hull_world") or []
    if not raw_poly:
        return None
    # Check custom quads by last 5 chars
    for key, quad in CUSTOM_QUADS.items():
        if bid.endswith(key):
            pts = [(float(p[0]), float(p[1])) for p in quad]
            pts = [(max(bx0 + 2.0, min(bx1 - 2.0, x)), max(bz0 + 2.0, min(bz1 - 2.0, z))) for x, z in pts]
            if not kbk.rect_hits_asphalt(scene, pts, pad_m=0.80):
                return ensure_ccw(pts)

    try:
        corners_raw, _m = kbk.oriented_rect_from_poly(raw_poly)
    except Exception:
        return None
    c = [(float(p[0]), float(p[1])) for p in corners_raw]
    cx = sum(p[0] for p in c) / 4.0
    cz = sum(p[1] for p in c) / 4.0
    for s in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56):
        cand = [(cx + (p[0] - cx) * s, cz + (p[1] - cz) * s) for p in c]
        cand = [(max(bx0 + 2.5, min(bx1 - 2.5, x)), max(bz0 + 2.5, min(bz1 - 2.5, z))) for x, z in cand]
        # Verify non-degenerate quad & clear of asphalt
        a = abs(poly_signed_area(cand))
        if a < 14.0:
            break
        if not kbk.rect_hits_asphalt(scene, cand, pad_m=0.80):
            return ensure_ccw(cand)
    return None


def _add_cornice_ring(scene, fp, y, band_h, over, mat):
    """Projecting all-around eave cornice / stringcourse band welded into one component."""
    sm = SharedMesh(scene)
    n = len(fp)
    cx, cz = poly_centroid(fp)
    for i in range(n):
        x0, z0 = fp[i]
        x1, z1 = fp[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if (mx + nx - cx) ** 2 + (mz + nz - cz) ** 2 < (mx - cx) ** 2 + (mz - cz) ** 2:
            nx, nz = -nx, -nz
        px = mx + nx * (over * 0.5 + 0.02)
        pz = mz + nz * (over * 0.5 + 0.02)
        sm_oriented_bar(sm, scene, px, y, pz, math.atan2(uz, ux), L + over * 0.9, over, band_h, mat)
    sm.flush()


def _sm_face_quad(sm, scene, fr, ua, ub, ya, yb, d, mat):
    """Single quad on a facade plane inserted into a SharedMesh."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    sm.quad(P(ua, ya, d), P(ub, ya, d), P(ub, yb, d), P(ua, yb, d), mat)


def _emit_wrought_iron_balcony(scene, fr, uc, floor_y, width=1.8, depth=1.10,
                               iron="KS026WroughtIron", slab_mat="SandstoneBuffDE",
                               slab_thick=0.14):
    """Detailed projecting balcony: sandstone/concrete slab, cast-iron top & bottom
    rails, corner posts and slender balusters (welded component)."""
    sm = SharedMesh(scene)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = math.atan2(uz, ux)

    def W(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    d0, d1 = 0.04, 0.04 + depth
    dc = 0.5 * (d0 + d1)
    # Slab
    wx, wz = W(uc, floor_y - slab_thick * 0.5, dc)[0], W(uc, floor_y - slab_thick * 0.5, dc)[2]
    sm_oriented_bar(sm, scene, wx, floor_y - slab_thick * 0.5, wz, yaw, width, depth, slab_thick, slab_mat)
    # Top & bottom rails around 3 sides
    y_top = floor_y + 0.94
    y_bot = floor_y + 0.10
    for yr, th in ((y_top, 0.050), (y_bot, 0.036)):
        fx, fz = W(uc, yr, d1)[0], W(uc, yr, d1)[2]
        sm_oriented_bar(sm, scene, fx, yr, fz, yaw, width + 0.04, 0.045, th, iron)
        for sgn in (-1.0, 1.0):
            sx, sz = W(uc + sgn * (width * 0.5), yr, dc)[0], W(uc + sgn * (width * 0.5), yr, dc)[2]
            sm_oriented_bar(sm, scene, sx, yr, sz, yaw + math.pi * 0.5, depth, 0.045, th, iron)
    # Corner posts + vertical balusters (single crossed-safety quads, solid double-sided iron)
    for sgn in (-1.0, 1.0):
        pxw, pzw = W(uc + sgn * width * 0.5, 0.0, d1)[0], W(uc + sgn * width * 0.5, 0.0, d1)[2]
        sm_oriented_bar(sm, scene, pxw, 0.5 * (y_bot + y_top), pzw, yaw, 0.045, 0.045, y_top - y_bot + 0.04, iron)
    nb = max(4, int(round(width / 0.26)))
    for k in range(1, nb):
        ub = uc - width * 0.5 + width * k / nb
        _sm_face_quad(sm, scene, fr, ub - 0.014, ub + 0.014, y_bot, y_top, d1, iron)
    for sgn in (-1.0, 1.0):
        us = uc + sgn * width * 0.5
        for k in range(1, 3):
            dd = d0 + depth * k / 3.0
            wa = W(us + sgn * 0.014, y_bot, dd)
            wb = W(us - sgn * 0.014, y_bot, dd)
            wc_ = W(us - sgn * 0.014, y_top, dd)
            wd = W(us + sgn * 0.014, y_top, dd)
            sm.quad(scene.to_local(*wa), scene.to_local(*wb), scene.to_local(*wc_), scene.to_local(*wd), iron)
    sm.flush()


def _emit_glass_canopy(scene, fr, uc, width=3.4, depth=1.30, y_attach=3.3,
                       frame_mat="GalvSteelDE", iron="KS026WroughtIron",
                       glass_mat="KS026CanopyGlass"):
    """Projecting steel-and-glass retail shopfront canopy with brackets & fascia."""
    sm = SharedMesh(scene)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = math.atan2(uz, ux)

    def W(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    d0, d1 = 0.06, 0.06 + depth
    dc = 0.5 * (d0 + d1)
    y_roof = y_attach + 0.16
    # Glazed sloping-look thin roof slab (solid glass mat) + front fascia beam & 3 cross rafters
    gx, gz = W(uc, y_roof, dc)[0], W(uc, y_roof, dc)[2]
    sm_oriented_bar(sm, scene, gx, y_roof + 0.035, gz, yaw, width, depth, 0.05, glass_mat)
    fx, fz = W(uc, y_roof, d1)[0], W(uc, y_roof, d1)[2]
    sm_oriented_bar(sm, scene, fx, y_roof, fz, yaw, width + 0.10, 0.10, 0.16, frame_mat)
    for fu in (-0.5, 0.0, 0.5):
        u = uc + fu * width
        rx, rz = W(u, y_roof, dc)[0], W(u, y_roof, dc)[2]
        sm_oriented_bar(sm, scene, rx, y_roof - 0.03, rz, yaw + math.pi * 0.5, depth, 0.07, 0.11, frame_mat)
    # Diagonal tie-rods / brackets from wall under outer edge
    for fu in (-0.44, 0.44):
        u = uc + fu * width
        bx, bz = W(u, y_roof - 0.55, dc)[0], W(u, y_roof - 0.55, dc)[2]
        sm_oriented_bar(sm, scene, bx, y_roof - 0.55, bz, yaw + math.pi * 0.5, depth * 0.92, 0.045, 0.06, iron)
    sm.flush()


def _emit_shop_portal(scene, fr, uc, floor_h=3.05, ground_h=2.85, width=1.85, has_shop=True, idx=0,
                      with_awning=True, with_sign=True, frame_mat="DarkMetalFrameDE"):
    """Recessed ground-floor shop portal / door surround:
    projecting sandstone pilasters, stone lintel hood, dark recessed entry reveal, glazed door + transom,
    stone threshold step, and optional shop fascia sign + striped awning."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def W(u, y, d):
        return p0x + ux * u + nx * d, p0z + uz * u + nz * d

    sm = SharedMesh(scene)
    yaw = math.atan2(uz, ux)
    # Check clearance off asphalt at projecting depth
    if not face_lane_clear(scene, fr, uc, width * 0.5 + 0.15, 0.42):
        return False

    y0 = fr.get("y_base", fr.get("y0", 0.0))
    y1 = y0 + min(ground_h, floor_h - 0.22)
    hw = width * 0.5
    st = "SandstoneBuffDE"

    # 1) Projecting sandstone door surround: L/R pilasters + stone lintel + keystone
    for sgn in (-1.0, 1.0):
        px, pz = W(uc + sgn * (hw + 0.14), y0 + (y1 - y0) * 0.5, 0.14)
        sm_oriented_bar(sm, scene, px, y0 + (y1 - y0) * 0.5, pz, yaw, 0.28, 0.32, (y1 - y0) + 0.12, st)
        # Capital block
        cx_, cz_ = W(uc + sgn * (hw + 0.14), y1 + 0.06, 0.14)
        sm_oriented_bar(sm, scene, cx_, y1 + 0.06, cz_, yaw, 0.36, 0.36, 0.18, st)
    # Projecting lintel hood + cornice drip
    lx, lz = W(uc, y1 + 0.19, 0.18)
    sm_oriented_bar(sm, scene, lx, y1 + 0.19, lz, yaw, width + 0.78, 0.46, 0.24, st)
    lx2, lz2 = W(uc, y1 + 0.35, 0.22)
    sm_oriented_bar(sm, scene, lx2, y1 + 0.35, lz2, yaw, width + 0.96, 0.54, 0.11, "KS026SandstoneDark")

    # 2) Recessed dark door leaf + glazed transom + kick plate + handle (set 0.04 m inside surround)
    d_bot, d_top = y0 + 0.06, y1 - 0.24
    # Dark recessed opening backing
    px, pz = W(uc, 0.5 * (d_bot + d_top), 0.045)
    sm_oriented_bar(sm, scene, px, 0.5 * (d_bot + d_top), pz, yaw, width, 0.075, d_top - d_bot, "KS026WroughtIron")
    # Double door leaves (two recessed bays with frame mullion)
    half_in = (hw - 0.10)
    for sgn in (-1.0, 1.0):
        du = uc + sgn * half_in * 0.5
        # Upper glazed door panel
        g_y0 = d_bot + 0.55
        g_y1 = d_top - 0.18
        gx, gz = W(du, 0.5 * (g_y0 + g_y1), 0.088)
        sm_oriented_bar(sm, scene, gx, 0.5 * (g_y0 + g_y1), gz, yaw, half_in - 0.22, 0.035, g_y1 - g_y0, "THA7WindowAtlasDE")
        # Lower solid kick panel
        kx, kz = W(du, d_bot + 0.30, 0.088)
        sm_oriented_bar(sm, scene, kx, d_bot + 0.30, kz, yaw, half_in - 0.20, 0.035, 0.48, "DarkMetalFrameDE")
    # Centre stile + top transom glass above door leaves
    cx_, cz_ = W(uc, 0.5 * (d_bot + d_top), 0.092)
    sm_oriented_bar(sm, scene, cx_, 0.5 * (d_bot + d_top), cz_, yaw, 0.085, 0.07, d_top - d_bot, "DarkMetalFrameDE")
    tx, tz = W(uc, y1 - 0.11, 0.086)
    sm_oriented_bar(sm, scene, tx, y1 - 0.11, tz, yaw, width - 0.12, 0.04, 0.18, "THA7WindowAtlasDE")
    # Brass/steel pull handle on one leaf
    hx_, hz_ = W(uc - 0.14, y0 + 1.05, 0.125)
    sm_oriented_bar(sm, scene, hx_, y0 + 1.05, hz_, yaw, 0.035, 0.045, 0.42, "GalvSteelDE")
    # Stone threshold step (buried base)
    thx, thz = W(uc, y0 + 0.03, 0.20)
    sm_oriented_bar(sm, scene, thx, y0 + 0.03, thz, yaw, width + 0.44, 0.42, 0.12, "KS026GraniteBlock")

    # 3) Shop fascia sign board + striped awning tucked under lintel
    if has_shop:
        if with_sign:
            sn = SHOP_NAMES[(idx * 5 + 2) % len(SHOP_NAMES)]
            bg = (44, 82, 128) if idx % 3 == 0 else ((116, 38, 32) if idx % 3 == 1 else (34, 92, 58))
            try:
                sign_mat = scene.mat_bank.make_shop_sign_tex(f"{sn} KASSEL", bg_rgb=bg, fg_rgb=(248, 245, 236))
            except Exception:
                sign_mat = "DarkMetalFrameDE"
            sx_, sz_ = W(uc, y1 + 0.20, 0.46)
            sm_oriented_bar(sm, scene, sx_, y1 + 0.20, sz_, yaw, min(width + 1.4, 3.8), 0.06, 0.44, sign_mat)
        if with_awning:
            # Sloping-look awning strips below fascia
            aw_mat = "KS026ParasolRed" if idx % 2 == 0 else "KS026TentGreen"
            ax_, az_ = W(uc, y1 - 0.04, 0.52)
            sm_oriented_bar(sm, scene, ax_, y1 - 0.04, az_, yaw, width + 0.9, 0.62, 0.07, aw_mat)
    sm.flush()
    return True


def _choose_facade_bays(bld_h, face_id, floors, n_cols=2, fl_from=1, fl_to=None):
    fr = bld_h.faces[str(face_id)]
    L = fr["L"]
    u_off = 1.05
    usable = max(1.0, L - 2.6)
    out = []
    for k in range(n_cols):
        uc = u_off + usable * (k + 0.5) / n_cols if n_cols > 1 else L * 0.5
        out.append(uc)
    return out


def _embellish_building(scene, bld_h, fp, bid, block_id, idx, main_edge, second_edge,
                        edge_lens, floors, floor_h, area, has_shop, roof):
    """Cycle 4 facade & cornice enrichment: projecting eave cornice, floor stringcourse,
    wrought-iron balconies and steel/glass shopfront canopies (all checked clear of asphalt)."""
    eave_y = bld_h.eave_y
    plinth_top = bld_h.plinth_top_y
    h_total = eave_y - plinth_top
    cornice_mat = "SandstoneBuffDE" if "Sand" in bld_h.wall_mat or "stone" in bld_h.wall_mat else (
        "granite_de" if block_id in ("B", "D") else "SandstoneBuffDE")
    if h_total >= 3.6:
        _add_cornice_ring(scene, fp, eave_y - 0.06, 0.24, 0.26, cornice_mat)
    if floors >= 3 and h_total >= 8.0:
        _add_cornice_ring(scene, fp, plinth_top + floor_h - 0.02, 0.15, 0.13, cornice_mat)

    long_edges = [i for i, L in edge_lens]

    def face_priority():
        seen = []
        for ei in [main_edge, second_edge] + long_edges:
            if ei not in seen:
                seen.append(ei)
        return seen

    # ---- Per-building balcony plan ----
    balc_plan = []  # (face_id, uc, floors_list, width)
    is_D_balc = bid.endswith(("0xbsH", "0xbog", "0xbob", "0x1aX6d", "0xg7J", "0xfZn", "0xbrK"))
    if bid.endswith("0xaA6"):
        f3 = bld_h.faces["3"]
        for uc in _choose_facade_bays(bld_h, "3", floors, n_cols=3):
            balc_plan.append(("3", uc, [1, 2], 1.95))
        for uc in _choose_facade_bays(bld_h, "1", floors, n_cols=2):
            balc_plan.append(("1", uc, [1, 2], 1.9))
    elif bid.endswith(("0xaDj", "18vSk")):
        for uc in _choose_facade_bays(bld_h, str(main_edge), floors, n_cols=3):
            balc_plan.append((str(main_edge), uc, [1] if floors >= 3 else [1], 2.0))
        if floors >= 4:
            for uc in _choose_facade_bays(bld_h, str(json_second := second_edge), floors, n_cols=2):
                balc_plan.append((str(second_edge), uc, [1, 2], 1.9))
    elif bid.endswith("0xaD9"):
        # Central sandstone palace balconies on both long facades at 1st & 4th floor
        for ei, L in edge_lens[:2]:
            fr = bld_h.faces[str(ei)]
            balc_plan.append((str(ei), fr["L"] * 0.5, [1, 4] if floors >= 5 else [1], 3.8))
    elif bid.endswith("0xbmA"):
        for uc in _choose_facade_bays(bld_h, str(second_edge), floors, n_cols=2):
            balc_plan.append((str(second_edge), uc, [1], 1.9))
    elif bid.endswith("0xbvX"):
        for uc in _choose_facade_bays(bld_h, str(second_edge), floors, n_cols=2):
            balc_plan.append((str(second_edge), uc, [1, 2] if floors >= 4 else [1], 1.9))
    elif is_D_balc:
        for uc in _choose_facade_bays(bld_h, str(main_edge), floors, n_cols=2):
            balc_plan.append((str(main_edge), uc, [1, 2], 1.8))
    elif floors >= 3 and area >= 130 and idx % 3 == 0 and block_id == "A" and not bid.endswith("0xaD9"):
        fr = bld_h.faces[str(main_edge)]
        balc_plan.append((str(main_edge), fr["L"] * 0.5, [1, 2], 1.9))

    for face_id, uc, fls, bw in balc_plan:
        fr = bld_h.faces[str(face_id)]
        if fr["L"] < bw + 1.4 or uc - bw * 0.5 < 0.35 or uc + bw * 0.5 > fr["L"] - 0.35:
            continue
        if not face_lane_clear(scene, fr, uc, bw * 0.5 + 0.05, 1.26):
            continue
        for fl in fls:
            if fl >= floors:
                continue
            fy = plinth_top + fl * floor_h
            _emit_wrought_iron_balcony(scene, fr, uc, fy, width=bw, depth=1.08,
                                       slab_mat=cornice_mat)

    # ---- Cycle 8: enrich Block D REAR/SECONDARY facades (door surrounds, balconies, cornice relief) ----
    if block_id == "D" and area >= 45.0:
        # Determine third and fourth edge ids for rear/secondary enrichment
        ordered_e = [e for e, _ in edge_lens] + [0, 1, 2, 3]
        rear_edges = []
        for ee in ordered_e:
            if ee not in (main_edge, second_edge) and ee not in rear_edges:
                rear_edges.append(ee)
        for ei in [main_edge, second_edge]:
            fr = bld_h.faces[str(ei)]
            L = fr["L"]
            if L < 6.5:
                continue
            n_port = 2 if L >= 15.0 else 1
            for k in range(n_port):
                uc = L * (k + 0.5) / n_port + (0.8 if k == 0 else -0.8)
                if uc - 1.2 < 0.6 or uc + 1.2 > L - 0.6:
                    uc = L * (k + 0.5) / n_port
                has_shop_p = (ei == main_edge and k == 0 and bool(has_shop))
                _emit_shop_portal(scene, fr, uc, floor_h=floor_h, ground_h=min(2.95, floor_h * 0.98),
                                  width=1.85, has_shop=has_shop_p, idx=idx + k,
                                  with_awning=has_shop_p, with_sign=has_shop_p)
        # Cycle 9: rear/third AND fourth face door surrounds + cornice moulding + timber shutters
        for ri, rear_e in enumerate(rear_edges[:2]):
            fr_r = bld_h.faces[str(rear_e)]
            Lr = fr_r["L"]
            if Lr < 5.5:
                continue
            uc_r = Lr * 0.5
            has_shop_r = bool(has_shop) and floors >= 2 and ((idx + ri) % 2 == 0)
            _emit_shop_portal(scene, fr_r, uc_r, floor_h=floor_h, ground_h=min(2.85, floor_h * 0.96),
                              width=1.60, has_shop=has_shop_r, idx=idx + 11 + ri * 3,
                              with_awning=False, with_sign=has_shop_r)
            # Cycle 9: secondary flanking narrow door surround on long rear faces (>= 12 m)
            if Lr >= 12.0:
                for uc_alt in (Lr * 0.23, Lr * 0.77):
                    _emit_shop_portal(scene, fr_r, uc_alt, floor_h=floor_h, ground_h=min(2.75, floor_h * 0.95),
                                      width=1.32, has_shop=False, idx=idx + 15 + ri,
                                      with_awning=False, with_sign=False)
        # Cycle 9: rear wrought-iron Juliet balconies on floors 1-2 (floors>=3, area>=90, rear >= 8 m)
        if floors >= 3 and area >= 90.0:
            sm_jb = SharedMesh(scene)
            for ri, rear_e in enumerate(rear_edges[:2]):
                fr_r = bld_h.faces[str(rear_e)]
                Lr = fr_r["L"]
                if Lr < 8.0:
                    continue
                ux_r, uz_r, nx_r, nz_r = fr_r["ux"], fr_r["uz"], fr_r["nx"], fr_r["nz"]
                p0x_r, p0z_r = fr_r["p0"]
                yaw_r = math.atan2(uz_r, ux_r)
                n_j = max(1, min(3, int(round(Lr / 5.4))))
                for fl_j in range(1, min(floors, 4)):
                    yj_slab = plinth_top + fl_j * floor_h
                    yj_top = yj_slab + 0.82
                    yj_bot = yj_slab + 0.08
                    for bj in range(n_j):
                        uc_j = 1.1 + max(1.0, Lr - 2.2) * (bj + 0.5) / n_j
                        if not face_lane_clear(scene, fr_r, uc_j, 0.95, 0.70):
                            continue
                        if (idx + ri + fl_j + bj) % 3 == 0:
                            # stone bracket slab + iron railing front & short returns
                            for sgn_j in (-1.0, 1.0):
                                us = uc_j + sgn_j * 0.86
                                px_s = p0x_r + ux_r * us + nx_r * 0.30
                                pz_s = p0z_r + uz_r * us + nz_r * 0.30
                                sm_oriented_bar(sm_jb, scene, px_s, yj_slab - 0.12, pz_s, yaw_r + math.pi * 0.5, 0.54, 0.10, 0.12, cornice_mat)
                            px_f = p0x_r + ux_r * uc_j + nx_r * 0.54
                            pz_f = p0z_r + uz_r * uc_j + nz_r * 0.54
                            sm_oriented_bar(sm_jb, scene, px_f, yj_top, pz_f, yaw_r, 1.76, 0.045, 0.045, "KS026WroughtIron")
                            sm_oriented_bar(sm_jb, scene, px_f, yj_bot, pz_f, yaw_r, 1.76, 0.040, 0.035, "KS026WroughtIron")
                            for bk in range(7):
                                ub = uc_j - 0.84 + 1.68 * bk / 6.0
                                px_b = p0x_r + ux_r * ub + nx_r * 0.54
                                pz_b = p0z_r + uz_r * ub + nz_r * 0.54
                                sm_oriented_bar(sm_jb, scene, px_b, 0.5 * (yj_bot + yj_top), pz_b, yaw_r, 0.030, 0.030, yj_top - yj_bot, "KS026WroughtIron")
            sm_jb.flush()
        # Corner pilaster strips on D buildings >= 2 floors for vertical articulation
        if floors >= 2 and area >= 80.0:
            sm_cp = SharedMesh(scene)
            for ci, corner in enumerate(fp):
                nxt = fp[(ci + 1) % 4]
                ang_c = math.atan2(nxt[1] - corner[1], nxt[0] - corner[0])
                y_mid = 0.5 * (plinth_top + eave_y)
                sm_oriented_bar(sm_cp, scene, corner[0], y_mid, corner[1], ang_c,
                                0.34, 0.34, max(0.8, eave_y - plinth_top - 0.15), cornice_mat)
            sm_cp.flush()
        # Cycle 8/9: extra floor stringcourses + window shutter boxes on D rear faces (floors >= 3, area >= 85)
        if floors >= 3 and area >= 85.0:
            sm_st = SharedMesh(scene)
            for rear_e in rear_edges[:2]:
                fr_r = bld_h.faces[str(rear_e)]
                Lr = fr_r["L"]
                if Lr < 6.5:
                    continue
                ux_r, uz_r, nx_r, nz_r = fr_r["ux"], fr_r["uz"], fr_r["nx"], fr_r["nz"]
                p0x_r, p0z_r = fr_r["p0"]
                yaw_r = math.atan2(uz_r, ux_r)
                # mid stringcourse bands at 2nd, 3rd & 4th floor lines
                for fl_b in (2, 3, 4):
                    if fl_b < floors:
                        yb = plinth_top + fl_b * floor_h - 0.06
                        px_b = p0x_r + ux_r * (Lr * 0.5) + nx_r * 0.09
                        pz_b = p0z_r + uz_r * (Lr * 0.5) + nz_r * 0.09
                        sm_oriented_bar(sm_st, scene, px_b, yb, pz_b, yaw_r, Lr - 0.9, 0.16, 0.16, cornice_mat)
                # louvered timber shutters flanking windows on rear facade (floors 1..)
                n_bays = max(1, min(4, int(round(Lr / 5.6))))
                u_use = max(1.0, Lr - 2.2)
                for fl_s in range(1, min(floors, 5)):
                    ys = plinth_top + fl_s * floor_h + 0.82 + 0.72
                    for b in range(n_bays):
                        uc_s = 1.1 + u_use * (b + 0.5) / n_bays
                        for sgn_s in (-1.0, 1.0):
                            us = uc_s + sgn_s * 0.92
                            px_s = p0x_r + ux_r * us + nx_r * 0.08
                            pz_s = p0z_r + uz_r * us + nz_r * 0.08
                            sm_oriented_bar(sm_st, scene, px_s, ys, pz_s, yaw_r, 0.42, 0.07, 1.28, "KS026TentGreen" if (idx + fl_s + b) % 2 == 0 else "KS026TentWood")
            sm_st.flush()

    # ---- Shopfront glazed canopy over main shopfront ----
    if has_shop and block_id != "D":
        fr = bld_h.faces[str(main_edge)]
        if fr["L"] >= 7.5:
            m_u = fr["L"] * 0.08
            cu = 0.5 * fr["L"]
            cw = max(2.4, min(6.0, fr["L"] - 2 * m_u - 1.4))
            if face_lane_clear(scene, fr, cu, cw * 0.5 + 0.05, 1.42):
                gh = min(3.5, floor_h * 1.05)
                if plinth_top + gh + 0.75 < eave_y:
                    _emit_glass_canopy(scene, fr, cu, width=cw, depth=1.30,
                                       y_attach=plinth_top + gh + 0.08)
    return


def build_fast_lod2_building(scene, bld, idx, block_id, sector_bbox):
    """Detailed 4-sided mapkit building matched to LoD2 height + OSM metadata with real pitched roofs."""
    # Normalize full block eid (e.g. 'ks026_d_sternstr_karlsaue') -> short block key ('D')
    block_key = {
        "ks026_a_fuchsbau_ufer": "A",
        "ks026_b_fulda_schlagd": "B",
        "ks026_c1_draht_kulturzelt": "C",
        "ks026_c2_karlsaue_south": "C",
        "ks026_d_sternstr_karlsaue": "D",
    }.get(block_id, block_id)
    if block_id != block_key:
        block_id = block_key
    bid = bld.get("id", "")
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    area_m2 = float(bld.get("area_m2") or 0.0)
    ov = {}
    for key, d in HERO_OVERRIDES.items():
        if bid.endswith(key):
            ov = d
            break
    min_area = 12.0 if ov else 16.0
    if area_m2 < min_area:
        return None
    fp = clean_quad_footprint(scene, bld, sector_bbox)
    if fp is None or len(fp) != 4:
        return None

    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    rng = random.Random(idx * 137 + 11)
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    shop_name = bld.get("shop_name") or ""

    # Compute exact roof height formula matching mapkit BuildingHandle
    e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    short_span = min(e0, e1)

    if ov:
        wall_mat = ov.get("wall_mat", "plaster_cream_de")
        roof = ov.get("roof", "gable")
        roof_mat = ov.get("roof_mat", "roof_clay_de")
        wstyle_main = ov.get("win_style", "casement")
        force_shop = ov.get("shop", False)
    else:
        wstyle_main = None
        force_shop = None
        if "flat" in rshape and area > 200:
            wall_mat = ["plaster_grey_de", "ConcreteLightDE", "plaster_warm_de", "plaster_cream_de"][idx % 4]
            roof = "flat"
            roof_mat = "roof_metal_de" if rng.random() < 0.35 else "concrete_conc"
        elif "hip" in rshape:
            wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
            roof = "hip"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol) else "roof_clay_de"
        elif h_total >= 18.0:
            # Tall urban blocks in SE/Schlagd -> slate/clay hipped or gabled roofs (authentic Kassel skyline)
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE", "plaster_grey_de", "PlasterSageDE"][idx % 6]
            roof = "hip" if idx % 2 == 0 else "gable"
            roof_mat = "roof_slate_de" if idx % 3 != 0 else "roof_clay_de"
        else:
            wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
            if btype in ("apartments", "residential", "yes") and idx % 3 == 0:
                wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE"][idx % 4]
            roof = "gable" if idx % 4 != 0 else "hip"
            roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    if roof == "flat":
        roof_h_est = 0.55
        floor_h = 3.2 if h_total > 15 else 2.95
        floors = max(1, min(10, int(round((h_total - 0.65 - roof_h_est) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_h_est) / floors)
    else:
        if roof == "gable":
            roof_h_est = min(3.6, max(1.6, short_span * 0.30))
        else:
            roof_h_est = min(3.4, max(1.5, short_span * 0.28))
        floor_h = 3.05 if h_total > 8 else 2.85
        floors = max(1, min(9, int(round((h_total - 0.65 - roof_h_est) / floor_h))))
        floor_h = max(2.55, (h_total - 0.65 - roof_h_est) / floors)

    # Lightweight material overrides (budget + richer flat plaster palette)
    for key, d in MAT_OVERRIDES.items():
        if bid.endswith(key):
            wall_mat = d.get("wall_mat", wall_mat)
            break
    if block_id == "D":
        wall_mat = {
            "plaster_cream_de": "PlasterOchreDE",
            "plaster_grey_de": "ConcreteLightDE",
            "plaster_warm_de": "PlasterRoseDE",
            "plaster_cream_de": "PlasterOchreDE",
            "stone_wall_de": "SandstoneBuffDE",
            "brick_sand_de": "PlasterOchreDE",
            "brick_red_de": "PlasterSageDE",
        }.get(wall_mat, wall_mat)
    elif block_id == "C" and wall_mat == "stone_wall_de":
        wall_mat = "SandstoneBuffDE"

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

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(4)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0]
    third_edge = edge_lens[2][0] if len(edge_lens) > 2 else main_edge

    if force_shop is None:
        has_shop = bool(shop_name) or (floors >= 2 and edge_lens[0][1] >= 9.0 and h_total >= 8.5 and
                                       btype in ("commercial", "retail", "mixed", "apartments"))
    else:
        has_shop = force_shop and floors >= 2 and edge_lens[0][1] >= 7.0

    if has_shop and block_id != "D":
        sn = shop_name or SHOP_NAMES[(idx * 5 + 2) % len(SHOP_NAMES)]
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.5, floor_h * 1.05), sign_text=sn,
                awning_color=((132 + (idx * 23) % 80, 34 + (idx * 11) % 40, 34) if idx % 2 == 0 else None),
                frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
        except Exception:
            has_shop = False

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    for ei in range(4):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        is_main = (ei == main_edge)
        u_off = 0.85
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = 5.6 if is_main else 6.4
        nb = max(1, min(5 if is_main else 3, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        ww = min(1.45 if is_main else 1.25, bay_w * 0.46)
        wh = min(1.48, floor_h - 1.05)
        if wh < 0.7:
            continue
        wy_base = 0.82
        secondary_casement = (ei == second_edge and floors >= 3 and edge_lens[1][1] >= 8.0 and block_id in ("A", "B", "C", "D"))
        wstyle = wstyle_main if (is_main and wstyle_main) else ("casement" if (is_main or secondary_casement) else "simple")
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wstyle)

    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 6.5:
        try:
            bld_h.add_entry_door(
                str(second_edge), center_u=bld_h.faces[str(second_edge)]["L"] * 0.5,
                width=1.08, height=2.15, frame_mat="DarkMetalFrameDE",
                door_mat="plinth_dark_de", with_canopy=True,
            )
        except Exception:
            pass

    # Roof embellishments: chimneys, dormers, palace cupola & risalit
    roof_top = bld_h.eave_y + (0.16 if roof == "flat" else roof_h_est)
    if roof == "flat" and area > 110 and (idx % 2 == 0 or block_id == "D"):
        # HVAC / stair bulkhead
        add_world_box(scene, cx - 1.5, roof_top + 0.25, cz - 1.2, cx + 1.5, roof_top + 1.85, cz + 1.2, "ConcreteLightDE")
        add_world_box(scene, cx + 2.2, roof_top + 0.25, cz - 1.6, cx + 3.6, roof_top + 1.25, cz - 0.2, "GalvSteelDE")
    elif roof in ("gable", "hip"):
        # Brick chimney stacks along ridge
        n_ch = (2 if e0 > 14 else 1) + (1 if block_id == "D" and area >= 90 else 0)
        for ci in range(n_ch):
            t = (0.3 + 0.4 * ci) if n_ch == 2 else (0.24 + 0.26 * ci if n_ch == 3 else 0.5)
            # place slightly off ridge toward main edge
            wcx = cx + (fp[0][0] - cx) * (1 - 2 * t) * 0.7 if e0 >= e1 else cx
            wcz = cz + (fp[1][1] - cz) * (1 - 2 * t) * 0.7 if e1 > e0 else cz
            add_world_box(scene, wcx - 0.42, bld_h.eave_y + roof_h_est * 0.35, wcz - 0.42,
                          wcx + 0.42, bld_h.eave_y + roof_h_est + 0.85, wcz + 0.42, "KS026ChimneyBrick")
    elif roof == "flat" and block_id == "D" and area >= 90:
        # Cycle 9 D flat-roof penthouse setback + slim parapet pilotis for skyline silhouette
        add_world_box(scene, cx - 2.2, roof_top + 0.16, cz - 1.4, cx + 2.2, roof_top + 1.45, cz + 1.4, "PlasterOchreDE" if idx % 2 == 0 else "PlasterSageDE")

    # Cycle 4 projecting cornices, stringcourses, wrought-iron balconies & shop canopies
    _embellish_building(scene, bld_h, fp, bid, block_id, idx, main_edge, second_edge,
                        edge_lens, floors, floor_h, area, has_shop, roof)

    # BESPOKE Regierungspräsidium Kassel (0xaD9): classical palace articulation
    if bid.endswith("0xaD9"):
        _embellish_regierungsprasidium(scene, bld_h, fp, roof_top)

    # BESPOKE Fuchsbau pavilion (0xaDi): octagonal cupola finial & sandstone plinth band
    if bid.endswith("0xaDi"):
        for cidx, corner in enumerate(fp):
            nxt = fp[(cidx + 1) % 4]
            ang = math.atan2(nxt[1] - corner[1], nxt[0] - corner[0])
            # sandstone corner pilaster strips
            add_oriented_bar(scene, corner[0], (bld_h.plinth_top_y + bld_h.eave_y) * 0.5, corner[1],
                             ang + math.pi * 0.25, 0.65, 0.65, bld_h.eave_y - bld_h.plinth_top_y, "SandstoneBuffDE")
        # central cupola / lantern dome on slate hip roof
        add_oriented_bar(scene, cx, bld_h.eave_y + roof_h_est + 0.55, cz, 0.0, 2.2, 2.2, 1.1, "plaster_cream_de")
        add_oriented_bar(scene, cx, bld_h.eave_y + roof_h_est + 1.45, cz, 0.0, 1.55, 1.55, 0.85, "roof_slate_de")
        add_oriented_bar(scene, cx, bld_h.eave_y + roof_h_est + 2.1, cz, 0.0, 0.22, 0.22, 1.3, "GalvSteelDE")

    return bld_h


def _embellish_regierungsprasidium(scene, bld_h, fp, roof_top):
    """Classical sandstone cornices, pilasters, central pedimented risalit & slate dormers."""
    cx, cz = poly_centroid(fp)
    # Long axis vector fp[0]->fp[1]
    dx, dz = fp[1][0] - fp[0][0], fp[1][1] - fp[0][1]
    L = math.hypot(dx, dz)
    if L < 2:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux  # across width
    yaw = math.atan2(uz, ux)
    eave_y = bld_h.eave_y
    # 1) Horizontal sandstone cornice bands at eave and mid-stringcourse (3 bands)
    for y_band, band_h, over in [
        (eave_y - 0.15, 0.42, 0.45),
        (bld_h.plinth_top_y + bld_h.floor_h * 4.0, 0.28, 0.25),
        (bld_h.plinth_top_y + 0.05, 0.35, 0.22),
    ]:
        add_oriented_bar(scene, cx, y_band, cz, yaw, L + over * 2.0, 20.0 + over * 2.0, band_h, "SandstoneBuffDE")
    # 2) Vertical classical pilasters along both long facades every ~6.2m
    n_pil = max(4, int(L / 6.4))
    for k in range(n_pil + 1):
        u = (k / n_pil - 0.5) * (L - 0.6)
        px = cx + ux * u
        pz = cz + uz * u
        for side in (-1.0, 1.0):
            add_oriented_bar(scene, px + vx * side * 10.15, (bld_h.plinth_top_y + eave_y) * 0.5,
                             pz + vz * side * 10.15, yaw, 0.62, 0.34, eave_y - bld_h.plinth_top_y, "SandstoneBuffDE")
    # 3) Central projecting risalit + triangular stone pediment + slate dome cupola
    for side in (-1.0, 1.0):
        add_oriented_bar(scene, cx + vx * side * 10.55, (bld_h.plinth_top_y + eave_y) * 0.5,
                         cz + vz * side * 10.55, yaw, 14.5, 1.15, eave_y - bld_h.plinth_top_y + 0.3, "SandstoneBuffDE")
    # Triangular pediment gable over risalit on both sides
    for side in (-1.0, 1.0):
        bx = cx + vx * side * 11.1
        bz = cz + vz * side * 11.1
        p_l = scene.to_local(bx - ux * 7.2, eave_y + 0.2, bz - uz * 7.2)
        p_r = scene.to_local(bx + ux * 7.2, eave_y + 0.2, bz + uz * 7.2)
        p_t = scene.to_local(bx, eave_y + 3.3, bz)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_l, p_r, p_t)], "SandstoneBuffDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_r, p_l, p_t)], "SandstoneBuffDE", smooth=False)
    # 4) Slate roof dormers along ridge + two slate cupola turrets + tall chimneys
    for uc in (-0.36, -0.18, 0.0, 0.18, 0.36):
        for side in (-1.0, 1.0):
            px = cx + ux * (L * uc) + vx * side * 5.6
            pz = cz + uz * (L * uc) + vz * side * 5.6
            add_oriented_bar(scene, px, eave_y + 1.05, pz, yaw, 2.2, 2.0, 2.0, "plaster_cream_de")
            add_oriented_bar(scene, px, eave_y + 2.25, pz, yaw, 2.6, 2.4, 0.45, "roof_slate_de")
    # End pavilion corner towers with slate pyramidal caps
    for end_u in (-0.47, 0.47):
        for side in (-1.0, 1.0):
            px = cx + ux * (L * end_u) + vx * side * 6.2
            pz = cz + uz * (L * end_u) + vz * side * 6.2
            add_oriented_bar(scene, px, eave_y + 2.0, pz, yaw, 5.2, 5.2, 4.0, "plaster_cream_de")
            add_oriented_bar(scene, px, eave_y + 4.8, pz, yaw, 4.4, 4.4, 1.8, "roof_slate_de")
            add_oriented_bar(scene, px, eave_y + 6.1, pz, yaw, 2.6, 2.6, 1.1, "roof_slate_de")
            add_oriented_bar(scene, px, eave_y + 7.0, pz, yaw, 0.22, 0.22, 1.1, "GalvSteelDE")


def add_tree_safe(scene, pos_xz, species="linden", scale=0.95, yaw=None, min_sep=7.4, min_gy=138.0):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if scene.is_asphalt(wx, wz):
        return False
    if scene.ground_y(wx, wz) < min_gy:
        return False
    # Strictly zero trees in or within 2.2 m of Fulda COVER_WATER cells
    if is_water_xz(wx, wz, margin=2.2):
        return False
    if dist_to_bridge(wx, wz, extend_ends=False) < 5.2:
        return False
    for px, pz in PLACED_TREES:
        if (wx - px) ** 2 + (wz - pz) ** 2 < min_sep ** 2:
            return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw if yaw is not None else (wx * 37 + wz * 13) % 360.0)
        PLACED_TREES.append((wx, wz))
        return True
    except Exception:
        return False


def add_prop_safe(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
        return True
    except Exception as e:
        print(f"[prop warn] {getattr(fn, '__name__', fn)}: {e}")
        return False


# Drahtbruecke exact OSM axis (way/372550627, west end -> east end, L = 83.09 m)
# West approach footway way/25992811 + way/24824135 meets west end at (7079.80,-6680.60);
# east approach path way/8489926 leaves east end at (7159.70,-6657.80).
BR_PW = (7079.80, -6680.60)
BR_PE = (7159.70, -6657.80)
BR_DX = BR_PE[0] - BR_PW[0]
BR_DZ = BR_PE[1] - BR_PW[1]
BR_L = math.hypot(BR_DX, BR_DZ)
BR_UX = BR_DX / BR_L
BR_UZ = BR_DZ / BR_L
BR_VX = -BR_UZ
BR_VZ = BR_UX

# Smooth cosine-interpolated deck elevation profile along axis u (metres from west OSM end)
# Verified against live FSB terrain: always >= ground + 0.08 m to u=89.6, then flush at bank grade.
BR_DECK_KEYS = [
    (-24.0, 139.12), (-20.0, 139.12), (-16.0, 139.15), (-14.0, 139.32), (-12.0, 139.48),
    (-10.0, 139.61), (-8.0, 139.90), (-6.0, 140.13), (-4.0, 140.18), (-2.0, 140.36),
    (0.0, 140.64), (1.0, 140.38), (2.0, 139.94), (3.0, 139.46), (4.0, 139.00),
    (5.0, 138.72), (6.0, 138.52), (7.5, 138.44), (9.5, 138.40), (15.0, 138.10),
    (30.0, 137.94), (44.5, 137.80), (60.0, 137.90), (70.0, 137.98), (73.6, 138.06),
    (78.0, 138.22), (80.0, 138.48), (82.0, 138.94), (84.0, 139.44), (85.5, 139.84),
    (86.5, 140.10), (87.5, 140.36), (88.5, 140.54), (89.5, 140.46), (90.5, 140.33),
    (94.0, 140.32), (100.0, 140.20),
]
BR_U_START = -24.0
BR_U_END = 94.0
BR_U_TWR_W = 9.8
BR_U_TWR_E = 73.6


def dist_to_bridge(wx, wz, extend_ends=True):
    """Perpendicular distance to Drahtbruecke centerline."""
    ax, az = BR_PW
    u = (wx - ax) * BR_UX + (wz - az) * BR_UZ
    if not extend_ends:
        u = max(0.0, min(BR_L, u))
    px = ax + u * BR_UX
    pz = az + u * BR_UZ
    return math.hypot(wx - px, wz - pz)


def _br_deck_y(u):
    """Smooth cosine-interpolated footbridge deck profile along exact OSM axis u."""
    if u <= BR_DECK_KEYS[0][0]:
        return BR_DECK_KEYS[0][1]
    if u >= BR_DECK_KEYS[-1][0]:
        return BR_DECK_KEYS[-1][1]
    for i in range(len(BR_DECK_KEYS) - 1):
        u0, y0 = BR_DECK_KEYS[i]
        u1, y1 = BR_DECK_KEYS[i + 1]
        if u0 <= u <= u1:
            t = (u - u0) / (u1 - u0)
            s = 0.5 - 0.5 * math.cos(math.pi * t)
            return y0 + (y1 - y0) * s
    return BR_DECK_KEYS[-1][1]


def _br_pt(u, off=0.0):
    wx = BR_PW[0] + u * BR_UX + off * BR_VX
    wz = BR_PW[1] + u * BR_UZ + off * BR_VZ
    return wx, wz


def _sm_obox_uv(sm, scene, u_pos, s0, s1, v0, v1, y0, y1, mat):
    """True oriented rectangular box in bridge (s along axis, v across, y up) coordinates,
    converted directly to Blender local (X East, Y North, Z Up). NEVER uses local AABB min/max."""
    wx0, wz0 = _br_pt(u_pos, 0.0)

    def PL(s, v, y):
        wx = wx0 + s * BR_UX + v * BR_VX
        wz = wz0 + s * BR_UZ + v * BR_VZ
        return _world_to_local_w(scene, wx, y, wz)

    c = [
        PL(s0, v0, y0), PL(s1, v0, y0), PL(s1, v1, y0), PL(s0, v1, y0),  # bottom 0..3
        PL(s0, v0, y1), PL(s1, v0, y1), PL(s1, v1, y1), PL(s0, v1, y1),  # top 4..7
    ]
    ctr = tuple(sum(p[i] for p in c) / 8.0 for i in range(3))

    def q(a, b, c_, d_):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c_[0] - a[0], c_[1] - a[1], c_[2] - a[2])
        nn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        fc = (0.25 * (a[0] + b[0] + c_[0] + d_[0]), 0.25 * (a[1] + b[1] + c_[1] + d_[1]), 0.25 * (a[2] + b[2] + c_[2] + d_[2]))
        if nn[0] * (fc[0] - ctr[0]) + nn[1] * (fc[1] - ctr[1]) + nn[2] * (fc[2] - ctr[2]) < 0.0:
            sm.quad(a, d_, c_, b, mat)
        else:
            sm.quad(a, b, c_, d_, mat)

    q(c[4], c[5], c[6], c[7])      # top
    q(c[3], c[2], c[1], c[0])      # bottom
    q(c[0], c[1], c[5], c[4])      # s0 face
    q(c[2], c[3], c[7], c[6])      # s1 face
    q(c[1], c[2], c[6], c[5])      # v1 face
    q(c[3], c[0], c[4], c[7])      # v0 face


def _build_sandstone_portal_tower(scene, u_pos):
    """Monumental warm weathered Hessian brown-sandstone rusticated ashlar pylon tower (~10m tall):
    TWO true piers + semicircular vaulted archway (3.60 m wide x 5.25 m clear height, ZERO wall
    blocking deck), pitched voussoir ring, radial spandrels, rusticated ashlar course bands &
    corner quoins, stepped overhanging stone cornice cap + parapet, carved coat-of-arms shield
    tablet above keystone, and dark cast-iron cable saddles aligned with the 3-strand cables."""
    wx, wz = _br_pt(u_pos, 0.0)
    dy = _br_deck_y(u_pos)
    thickness = 2.50
    outer_hw = 2.82
    inner_r = 1.80
    arch_spring = dy + 3.42
    arch_crown = arch_spring + inner_r  # dy + 5.22 m clear height
    base_y = min(dy - 4.4, 131.4)
    cornice_y = dy + 7.85
    attic_y = dy + 8.75
    top_cap_y = dy + 9.45
    saddle_y = dy + 9.95

    st = "KS026SandstoneAshlar"
    st_dk = "KS026SandstoneAshlarDark"
    st_s = "KS026Sandstone"
    st_sd = "KS026SandstoneDark"

    def Pl(s, v, y):
        ddx = s * BR_UX + v * BR_VX
        ddz = s * BR_UZ + v * BR_VZ
        return _world_to_local_w(scene, wx + ddx, y, wz + ddz)

    sm = SharedMesh(scene)

    # 1) Two massive rusticated sandstone piers leaving a clean 3.60 m open passage along deck!
    for sgn in (-1.0, 1.0):
        v0, v1 = (-outer_hw, -inner_r) if sgn < 0 else (inner_r, outer_hw)
        _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5, thickness * 0.5, v0, v1, base_y, arch_spring, st)
        # Rusticated plinth & impost course bands (proud 0.10 m)
        _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.10, thickness * 0.5 + 0.10, v0 - 0.05 * sgn, v1 + 0.05 * sgn,
                    base_y + 1.2, dy - 0.15, st_dk)
        _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.09, thickness * 0.5 + 0.09, v0 - 0.04 * sgn, v1 + 0.04 * sgn,
                    dy - 0.15, dy + 0.35, st_sd)
        _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.10, thickness * 0.5 + 0.10, v0, v1,
                    arch_spring - 0.24, arch_spring + 0.06, st_sd)
        # Horizontal ashlar rustication course grooves (4 proud dark stone bands up each pier)
        for k in range(5):
            yk = dy + 0.85 + k * 0.52
            if yk + 0.08 < arch_spring - 0.25:
                _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.035, thickness * 0.5 + 0.035, v0, v1,
                            yk, yk + 0.09, st_dk)
        # Corner quoin blocks along outer edge
        for k in range(6):
            yk = dy + 0.45 + k * 0.50
            if yk + 0.36 < arch_spring:
                vo = sgn * (outer_hw - 0.34 + (0.06 if k % 2 == 0 else -0.02))
                v1q = sgn * outer_hw
                _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.04, thickness * 0.5 + 0.04,
                            min(vo, v1q), max(vo, v1q), yk, yk + 0.38, st_s)

    # 2) True semicircular vaulted arch ring (12 segments, alternated voussoirs, full 2.5m depth)
    n_arc = 12
    r_out = inner_r + 0.52
    for i in range(n_arc):
        a0 = math.pi * i / n_arc
        a1 = math.pi * (i + 1) / n_arc
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # Intrados (vault ceiling) — Cycle 6: light warm sandstone reveal so mid-tunnel arch reads luminous
        v_i0, y_i0 = inner_r * c0, arch_spring + inner_r * s0
        v_i1, y_i1 = inner_r * c1, arch_spring + inner_r * s1
        # Ensure inward-facing normals toward arch center (v=0, y=arch_spring)
        q_lo = sm.quad  # alias
        pA0 = Pl(-thickness * 0.5, v_i0, y_i0); pB0 = Pl(thickness * 0.5, v_i0, y_i0)
        pA1 = Pl(-thickness * 0.5, v_i1, y_i1); pB1 = Pl(thickness * 0.5, v_i1, y_i1)
        # winding so normal points toward center
        mv = 0.5 * (v_i0 + v_i1); my = 0.5 * (y_i0 + y_i1) - arch_spring
        e1 = (pB0[0] - pA0[0], pB0[1] - pA0[1], pB0[2] - pA0[2])
        e2 = (pA1[0] - pA0[0], pA1[1] - pA0[1], pA1[2] - pA0[2])
        nn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ctr_d = _world_to_local_w(scene, wx - mv * 0.0, arch_spring, wz + (0.0 if abs(mv) < 0.1 else 0.0))
        # simpler: check direction toward world point at v=0, y=arch_spring + inner_r*0.2
        ctr_l = Pl(u_pos * 0 + 0.0, 0.0, arch_spring + inner_r * 0.25)
        fc = tuple(0.25 * (pA0[i] + pB0[i] + pA1[i] + pB1[i]) for i in range(3))
        if nn[0] * (ctr_l[0] - fc[0]) + nn[1] * (ctr_l[1] - fc[1]) + nn[2] * (ctr_l[2] - fc[2]) < 0.0:
            sm.quad(pA0, pA1, pB1, pB0, "KS026VaultReveal")
        else:
            sm.quad(pB0, pB1, pA1, pA0, "KS026VaultReveal")
        # Voussoir ring proud faces on both tower faces (-s and +s)
        v_o0, y_o0 = r_out * c0, arch_spring + r_out * s0
        v_o1, y_o1 = r_out * c1, arch_spring + r_out * s1
        sp = thickness * 0.5 + 0.055
        mat_v = st_s if i % 2 == 0 else st_dk
        # -s face (west face, faces cameras from west): outward normal points world -u
        f_w0 = Pl(-sp, v_i0, y_i0); f_w1 = Pl(-sp, v_i1, y_i1)
        f_w2 = Pl(-sp, v_o1, y_o1); f_w3 = Pl(-sp, v_o0, y_o0)
        f_e0 = Pl(sp, v_i0, y_i0); f_e1 = Pl(sp, v_i1, y_i1)
        f_e2 = Pl(sp, v_o1, y_o1); f_e3 = Pl(sp, v_o0, y_o0)
        # outward reference points: west face center minus 1m in world u -> local Pl(-sp-1.0, 0, ...)
        cw_ref = Pl(-sp - 1.0, 0.5 * (v_i0 + v_o0), 0.5 * (y_i0 + y_o0))
        ce_ref = Pl(sp + 1.0, 0.5 * (v_i0 + v_o0), 0.5 * (y_i0 + y_o0))

        def out_quad(a, b, c_, d_, ref):
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c_[0] - a[0], c_[1] - a[1], c_[2] - a[2])
            nn_ = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            fc_ = (0.25 * (a[0] + b[0] + c_[0] + d_[0]), 0.25 * (a[1] + b[1] + c_[1] + d_[1]), 0.25 * (a[2] + b[2] + c_[2] + d_[2]))
            if nn_[0] * (ref[0] - fc_[0]) + nn_[1] * (ref[1] - fc_[1]) + nn_[2] * (ref[2] - fc_[2]) < 0.0:
                sm.quad(a, d_, c_, b, mat_v)
            else:
                sm.quad(a, b, c_, d_, mat_v)

        out_quad(f_w0, f_w1, f_w2, f_w3, cw_ref)
        out_quad(f_e0, f_e1, f_e2, f_e3, ce_ref)
        # Top edge of voussoir ring (joins spandrel, facing radially outward)
        ctr_ref = Pl(0.0, 1.5 * (v_o0 + v_o1), arch_spring + 1.5 * (0.5 * (y_o0 + y_o1) - arch_spring))
        out_quad(f_w3, f_w2, f_e2, f_e3, ctr_ref)

    # 3) Spandrel masonry walls filling between voussoir ring and outer rectangular frame up to cornice_y
    # Built as radial segments from angle 0..pi; outer point clipped to rectangle [-outer_hw,outer_hw]x[..cornice_y]
    def ray_rect_inter(ca, sa):
        """Ray from (v=0, y=arch_spring) along (ca, sa) (sa>=0) to rectangle |v|<=outer_hw, y<=cornice_y."""
        t = 1e9
        if sa > 1e-6:
            t = min(t, (cornice_y - arch_spring) / sa)
        if ca < -1e-6:
            t = min(t, (-outer_hw) / ca)
        elif ca > 1e-6:
            t = min(t, outer_hw / ca)
        return t * ca, arch_spring + t * sa

    for i in range(n_arc):
        a0 = math.pi * i / n_arc
        a1 = math.pi * (i + 1) / n_arc
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        vi0, yi0 = r_out * c0, arch_spring + r_out * s0
        vi1, yi1 = r_out * c1, arch_spring + r_out * s1
        vo0, yo0 = ray_rect_inter(c0, s0)
        vo1, yo1 = ray_rect_inter(c1, s1)
        # Extend beyond angle 0/pi down to springing line along outer vertical strip if needed:
        if i == 0:
            vo0, yo0 = -outer_hw, arch_spring
        if i == n_arc - 1:
            vo1, yo1 = outer_hw, arch_spring
        for sface, ref_s in ((-thickness * 0.5, -thickness * 0.5 - 1.0), (thickness * 0.5, thickness * 0.5 + 1.0)):
            p_in0 = Pl(sface, vi0, yi0); p_in1 = Pl(sface, vi1, yi1)
            p_out1 = Pl(sface, vo1, yo1); p_out0 = Pl(sface, vo0, yo0)
            ref = Pl(ref_s, 0.5 * (vo0 + vo1), 0.5 * (yo0 + yo1))
            e1 = (p_in1[0] - p_in0[0], p_in1[1] - p_in0[1], p_in1[2] - p_in0[2])
            e2 = (p_out1[0] - p_in0[0], p_out1[1] - p_in0[1], p_out1[2] - p_in0[2])
            nn_ = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            fc_ = (0.25 * (p_in0[0] + p_in1[0] + p_out1[0] + p_out0[0]), 0.25 * (p_in0[1] + p_in1[1] + p_out1[1] + p_out0[1]), 0.25 * (p_in0[2] + p_in1[2] + p_out1[2] + p_out0[2]))
            mat_sp = st
            if nn_[0] * (ref[0] - fc_[0]) + nn_[1] * (ref[1] - fc_[1]) + nn_[2] * (ref[2] - fc_[2]) < 0.0:
                sm.quad(p_in0, p_out0, p_out1, p_in1, mat_sp)
            else:
                sm.quad(p_in0, p_in1, p_out1, p_out0, mat_sp)

    # Top solid attic block above spandrel crown from cornice_y to attic_y (true oriented box)
    _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5, thickness * 0.5, -outer_hw, outer_hw, cornice_y, attic_y, st)

    # 4) Stepped overhanging sandstone cornice cap (3 wide molded bands)
    _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.22, thickness * 0.5 + 0.22, -outer_hw - 0.22, outer_hw + 0.22,
                attic_y, attic_y + 0.24, st_dk)
    _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.38, thickness * 0.5 + 0.38, -outer_hw - 0.38, outer_hw + 0.38,
                attic_y + 0.24, attic_y + 0.42, st_s)
    _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.44, thickness * 0.5 + 0.44, -outer_hw - 0.44, outer_hw + 0.44,
                attic_y + 0.42, top_cap_y, st_dk)
    # Low parapet wall & four corner pedestals on top cap
    _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 + 0.10, thickness * 0.5 - 0.10, -outer_hw + 0.12, outer_hw - 0.12,
                top_cap_y, top_cap_y + 0.36, st)
    for sv in (-1.0, 1.0):
        for ss in (-1.0, 1.0):
            _sm_obox_uv(sm, scene, u_pos,
                        ss * thickness * 0.5 - 0.34, ss * thickness * 0.5 + 0.34,
                        sv * (outer_hw - 0.16) - 0.36, sv * (outer_hw - 0.16) + 0.36,
                        top_cap_y, top_cap_y + 0.62, st_s)

    # 5) Carved sandstone coat-of-arms relief tablet above arch keystone on both faces (-s and +s)
    tab_w = 1.85
    tab_y0, tab_y1 = arch_crown + 0.72, cornice_y - 0.32
    for sgn_s in (-1.0, 1.0):
        sface = sgn_s * (thickness * 0.5)
        sout = sface + sgn_s * 0.14
        # Outer molded stone surround
        _sm_obox_uv(sm, scene, u_pos, min(sface, sout), max(sface, sout),
                    -tab_w * 0.5 - 0.14, tab_w * 0.5 + 0.14, tab_y0 - 0.14, tab_y1 + 0.14, st_dk)
        # Recessed tablet face
        s_in = sface + sgn_s * 0.18
        _sm_obox_uv(sm, scene, u_pos, min(sface, s_in), max(sface, s_in),
                    -tab_w * 0.5, tab_w * 0.5, tab_y0, tab_y1, "KS026TabletStone")
        # Carved heraldic shield (pointed bottom) + lions/scroll bars + crest chevron in relief
        scx, scy = 0.0, 0.5 * (tab_y0 + tab_y1) + 0.06
        shield_pts = [(-0.56, scy + 0.42), (0.56, scy + 0.42), (0.52, scy - 0.02), (0.0, scy - 0.52), (-0.52, scy - 0.02)]
        # raised triangular/shield relief in st_dk on face
        for k in range(len(shield_pts) - 1):
            va, ya = shield_pts[k]; vb, yb = shield_pts[k + 1]
            pa = Pl(s_in + sgn_s * 0.06, scx + va, scy + (ya - scy))
            pb = Pl(s_in + sgn_s * 0.06, scx + vb, scy + (yb - scy))
            pc = Pl(s_in + sgn_s * 0.06, scx, scy)
            if sgn_s > 0:
                sm.tri(pa, pb, pc, st_dk)
            else:
                sm.tri(pb, pa, pc, st_dk)
        # Corner crest bosses & flanking scroll consoles
        for bv in (-0.78, 0.78):
            _sm_obox_uv(sm, scene, u_pos, min(sface, s_in + sgn_s * 0.10), max(sface, s_in + sgn_s * 0.10),
                        bv - 0.10, bv + 0.10, tab_y0 + 0.35, tab_y1 - 0.35, st_s)
        # Keystone block right at arch crown
        _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5 - 0.09, thickness * 0.5 + 0.09,
                    -0.26, 0.26, arch_crown - 0.16, arch_crown + 0.42, "KS026TabletStone")

    # 6) Cast-iron cable saddles on top shoulders, precisely aligned with 3-strand cable line (v=±1.66)
    v_cab = 1.66
    for sgn in (-1.0, 1.0):
        v_s = sgn * v_cab
        _sm_obox_uv(sm, scene, u_pos, -0.78, 0.78, v_s - 0.32, v_s + 0.32, top_cap_y + 0.12, top_cap_y + 0.56, "KS026CastIronDark")
        _sm_obox_uv(sm, scene, u_pos, -0.52, 0.52, v_s - 0.24, v_s + 0.24, top_cap_y + 0.56, saddle_y + 0.10, "KS026BridgeCable")
        for vv in (-0.125, -0.042, 0.042, 0.125):
            _sm_obox_uv(sm, scene, u_pos, -0.14, 0.14, v_s + vv - 0.050, v_s + vv + 0.050, saddle_y + 0.10, saddle_y + 0.30, "GalvSteelDE")

    # 7) Cycle 6 — Side (north/south) flank relief: projecting corner pilasters, plinth/impost/cornice
    #    returns, recessed blind-arch panels + carved sandstone plaque on both flank faces (v=±outer_hw)
    st_rev = "KS026VaultReveal"
    for sv in (-1.0, 1.0):
        vf = sv * outer_hw
        v_pil = sv * (outer_hw + 0.14)
        # 3 projecting corner/bay pilasters up each flank (s=-1.05, 0, +1.05), proud 0.14 m
        for spil in (-1.08, 0.0, 1.08):
            s0p, s1p = spil - 0.28, spil + 0.28
            _sm_obox_uv(sm, scene, u_pos, s0p, s1p, min(vf, v_pil), max(vf, v_pil),
                        dy + 0.35, cornice_y - 0.12, st_s)
            # pilaster capital & base blocks
            _sm_obox_uv(sm, scene, u_pos, s0p - 0.05, s1p + 0.05, min(vf, sv * (outer_hw + 0.21)), max(vf, sv * (outer_hw + 0.21)),
                        cornice_y - 0.36, cornice_y - 0.10, st)
            _sm_obox_uv(sm, scene, u_pos, s0p - 0.05, s1p + 0.05, min(vf, sv * (outer_hw + 0.20)), max(vf, sv * (outer_hw + 0.20)),
                        dy + 0.35, dy + 0.62, st_dk)
        # Recessed blind-arch panelled frame in each flank bay (s = -0.68..0.68), carved stone surround
        v_out = sv * (outer_hw + 0.09)
        # outer sandstone frame around bay panel
        _sm_obox_uv(sm, scene, u_pos, -0.80, -0.60, min(vf, v_out), max(vf, v_out), dy + 0.55, cornice_y - 0.46, st_dk)
        _sm_obox_uv(sm, scene, u_pos, 0.60, 0.80, min(vf, v_out), max(vf, v_out), dy + 0.55, cornice_y - 0.46, st_dk)
        _sm_obox_uv(sm, scene, u_pos, -0.60, 0.60, min(vf, v_out), max(vf, v_out), cornice_y - 0.64, cornice_y - 0.46, st_dk)
        _sm_obox_uv(sm, scene, u_pos, -0.60, 0.60, min(vf, v_out), max(vf, v_out), dy + 0.55, dy + 0.74, st_dk)
        # Warm recessed panel field (vault reveal mat for luminous contrast) + keystone
        v_in = sv * (outer_hw + 0.03)
        _sm_obox_uv(sm, scene, u_pos, -0.60, 0.60, min(vf, v_in), max(vf, v_in), dy + 0.74, cornice_y - 0.64, st_rev)
        _sm_obox_uv(sm, scene, u_pos, -0.18, 0.18, min(vf, v_out), max(vf, v_out), cornice_y - 1.95, cornice_y - 1.45, "KS026TabletStone")
        # Horizontal rusticated stringcourses continuing across flank at dy+1.6 and dy+3.0
        for yc_off in (dy + 1.55, dy + 2.95):
            _sm_obox_uv(sm, scene, u_pos, -thickness * 0.5, thickness * 0.5, min(vf, sv * (outer_hw + 0.10)), max(vf, sv * (outer_hw + 0.10)),
                        yc_off, yc_off + 0.13, st_dk)
        # Small flank plaque tablet at attic level (dy+8.1..8.65)
        _sm_obox_uv(sm, scene, u_pos, -0.62, 0.62, min(vf, v_out), max(vf, v_out), dy + 8.08, dy + 8.52, "KS026TabletStone")
    sm.flush()


def _build_drahtbruecke(scene):
    """SINGLE monumental weathered brown-sandstone Drahtbruecke along the exact OSM footway axis.
    Unified terrain-hugging cobblestone approach apron on both banks (buried skirts, flush to bank
    cross-slope) -> timber plank river span -> two tall (~10 m) open-arch sandstone pylon towers ->
    clustered 3-strand suspension cables + vertical hangers + railings."""
    m = scene.mesh
    width = 2.72
    hw = width * 0.5
    u_start, u_end = BR_U_START, BR_U_END
    u_wt, u_et = BR_U_TWR_W, BR_U_TWR_E

    def apron_hw(u):
        """Wide fanned cobble apron on both banks tapering to bridge deck width."""
        if u <= -14.0:
            return 3.30
        if u <= 3.5:
            return 3.30 + (hw - 3.30) * (u + 14.0) / 17.5
        if u <= 80.5:
            return hw
        if u <= 91.0:
            return hw + (3.15 - hw) * (u - 80.5) / 10.5
        return 3.15

    # 1. Deck: unified cobble banks + timber plank river span, following live terrain across width
    n_seg = 60
    u_timber0, u_timber1 = 4.0, 80.5
    deck_zs = [(u_start + (u_end - u_start) * i / n_seg) for i in range(n_seg + 1)]
    for i in range(n_seg):
        u0, u1 = deck_zs[i], deck_zs[i + 1]
        um = 0.5 * (u0 + u1)
        hw0, hw1 = apron_hw(u0), apron_hw(u1)
        y0c, y1c = _br_deck_y(u0), _br_deck_y(u1)
        # Lateral cross-slope hugging for approach aprons (buried into bank -> zero floating edge!)
        on_bank = (um < u_timber0 or um > u_timber1)
        if on_bank:
            # sample along both edges and take max with deck center + 0.035 so slab rests cleanly on terrain
            def edge_y(u, h):
                ym = _br_deck_y(u)
                yl = scene.ground_y(*_br_pt(u, -h)) + 0.035
                yr = scene.ground_y(*_br_pt(u, +h)) + 0.035
                return max(ym, min(yl, ym + 0.30)), max(ym, min(yr, ym + 0.30))
            yl0, yr0 = edge_y(u0, hw0)
            yl1, yr1 = edge_y(u1, hw1)
            deck_mat = "cobble_cool_de"
        else:
            yl0 = yr0 = y0c
            yl1 = yr1 = y1c
            deck_mat = "KS026DeckWood"

        ax0, az0 = _br_pt(u0, -hw0); bx0, bz0 = _br_pt(u0, hw0)
        ax1, az1 = _br_pt(u1, -hw1); bx1, bz1 = _br_pt(u1, hw1)
        # Top quad (tilted laterally if bank apron)
        m.add_quad_auto_uv(_world_to_local_w(scene, ax0, yl0, az0), _world_to_local_w(scene, ax1, yl1, az1),
                           _world_to_local_w(scene, bx1, yr1, bz1), _world_to_local_w(scene, bx0, yr0, bz0),
                           deck_mat, uv_scale=0.65, force_up=True)
        # Buried side skirts + underside fascia (deep on banks, steel fascia girder over river)
        drop = 1.35 if on_bank else 0.42
        for (px0, pz0, y0s, px1, pz1, y1s, sgn) in (
            (ax0, az0, yl0, ax1, az1, yl1, -1.0),
            (bx0, bz0, yr0, bx1, bz1, yr1, 1.0),
        ):
            t0 = _world_to_local_w(scene, px0, y0s + 0.01, pz0)
            t1 = _world_to_local_w(scene, px1, y1s + 0.01, pz1)
            b0 = _world_to_local_w(scene, px0, y0s - drop, pz0)
            b1 = _world_to_local_w(scene, px1, y1s - drop, pz1)
            side_mat = "KS026SandstoneDark" if on_bank else "KS026SteelWhite"
            if sgn < 0:
                m.add_quad_auto_uv(t0, t1, b1, b0, side_mat, uv_scale=0.8)
            else:
                m.add_quad_auto_uv(t1, t0, b0, b1, side_mat, uv_scale=0.8)
        if on_bank:
            # buried underside closes the apron slab into a solid grounded bank body
            m.add_quad_auto_uv(_world_to_local_w(scene, ax0, yl0 - drop, az0),
                               _world_to_local_w(scene, bx0, yr0 - drop, bz0),
                               _world_to_local_w(scene, bx1, yr1 - drop, bz1),
                               _world_to_local_w(scene, ax1, yl1 - drop, az1),
                               "KS026SandstoneDark", uv_scale=0.8)
        else:
            m.add_quad_auto_uv(_world_to_local_w(scene, ax1, y1c - 0.22, az1),
                               _world_to_local_w(scene, ax0, y0c - 0.22, az0),
                               _world_to_local_w(scene, bx0, y0c - 0.22, bz0),
                               _world_to_local_w(scene, bx1, y1c - 0.22, bz1),
                               "KS026BridgeCable", uv_scale=0.8)

    # Crisp steel transition beams where cobble apron meets timber plank span
    for u_tr in (u_timber0, u_timber1):
        y_tr = _br_deck_y(u_tr)
        wxa, wza = _br_pt(u_tr, -hw - 0.04); wxb, wzb = _br_pt(u_tr, hw + 0.04)
        add_oriented_bar(scene, 0.5 * (wxa + wxb), y_tr - 0.09, 0.5 * (wza + wzb),
                         math.atan2(BR_UZ, BR_UX) + math.pi * 0.5, width + 0.12, 0.16, 0.22, "KS026SteelWhite")

    # 2. Two monumental warm brown-sandstone open-arch pylon towers (u=9.8 & 73.6)
    _build_sandstone_portal_tower(scene, u_wt)
    _build_sandstone_portal_tower(scene, u_et)

    # 3. Clustered 3-strand suspension cables, upright vertical hangers, and iron railings
    #    confined strictly to the RIVER SPAN between the two sandstone towers (u=3.65..80.85);
    #    the cobbled bank approach aprons remain open pedestrian paths with stone cable anchors at span ends.
    SADDLE_PEAK_OFF = 9.96  # above _br_deck_y(u_twr)
    u_cab0, u_cab1 = u_timber0 - 0.35, u_timber1 + 0.35

    def cable_y(u):
        if u <= u_wt:
            t = max(0.0, min(1.0, (u - u_cab0) / (u_wt - u_cab0)))
            y_base = _br_deck_y(u_cab0) + 0.32
            y_top = _br_deck_y(u_wt) + SADDLE_PEAK_OFF
            return y_base + (y_top - y_base) * (t ** 1.55)
        if u >= u_et:
            t = max(0.0, min(1.0, (u_cab1 - u) / (u_cab1 - u_et)))
            y_base = _br_deck_y(u_cab1) + 0.32
            y_top = _br_deck_y(u_et) + SADDLE_PEAK_OFF
            return y_base + (y_top - y_base) * (t ** 1.45)
        t = (u - u_wt) / (u_et - u_wt)
        y_saddle = (_br_deck_y(u_wt) + SADDLE_PEAK_OFF) + ((_br_deck_y(u_et) + SADDLE_PEAK_OFF) - (_br_deck_y(u_wt) + SADDLE_PEAK_OFF)) * t
        dip = 4.0 * t * (1.0 - t) * (6.15 - 1.15)
        return y_saddle - dip

    n_c = 32
    n_h = 24
    STRAND_OFFS = (-0.125, -0.042, 0.042, 0.125)
    STRAND_RAD = (0.040, 0.050, 0.050, 0.040)
    sm_cab = SharedMesh(scene)
    bridge_yaw = math.atan2(BR_UZ, BR_UX)
    cable_off = hw + 0.30  # 1.66 m -> passes cleanly inside the 1.80 m arch half-width!
    for sgn in (-1.0, 1.0):
        off = sgn * cable_off
        for si, (v_off, rad) in enumerate(zip(STRAND_OFFS, STRAND_RAD)):
            centers = []
            for i in range(n_c + 1):
                u = u_cab0 + (u_cab1 - u_cab0) * i / n_c
                wx, wz = _br_pt(u, off + v_off)
                cy = cable_y(u) - (0.045 if si in (0, 3) else 0.0)
                centers.append((wx, cy, wz))
            rings = []
            for i, (wx, cy, wz) in enumerate(centers):
                if i == 0:
                    ax, az = centers[1][0] - wx, centers[1][2] - wz
                elif i == len(centers) - 1:
                    ax, az = wx - centers[i - 1][0], wz - centers[i - 1][2]
                else:
                    ax, az = centers[i + 1][0] - centers[i - 1][0], centers[i + 1][2] - centers[i - 1][2]
                al = math.hypot(ax, az) or 1.0
                px, pz = -az / al, ax / al
                rv = rad * 1.08
                rh = rad * 0.92
                ring = [
                    _world_to_local_w(scene, wx - px * rh, cy - rv, wz - pz * rh),
                    _world_to_local_w(scene, wx + px * rh, cy - rv, wz + pz * rh),
                    _world_to_local_w(scene, wx + px * rh, cy + rv, wz + pz * rh),
                    _world_to_local_w(scene, wx - px * rh, cy + rv, wz - pz * rh),
                ]
                rings.append(ring)
            for i in range(len(rings) - 1):
                r0, r1 = rings[i], rings[i + 1]
                for k in range(4):
                    j = (k + 1) % 4
                    sm_cab.quad(r0[k], r1[k], r1[j], r0[j], "KS026BridgeCable")

        # True vertical hangers along river span only, skipping tower masonry and the commons_10 viewpoint
        for i in range(1, n_h):
            u = u_cab0 + (u_cab1 - u_cab0) * i / n_h
            dy = _br_deck_y(u)
            cy = cable_y(u)
            h_len = cy - dy
            if 0.50 < h_len < 9.0:
                if abs(u - u_wt) < 1.65 or abs(u - u_et) < 1.65:
                    continue
                if abs(u - 13.63) < 1.65:
                    continue
                wx, wz = _br_pt(u, off)
                sm_oriented_bar(sm_cab, scene, wx, dy + h_len * 0.5, wz, bridge_yaw,
                                0.072, 0.072, h_len, "KS026BridgeCable")
                # small cable clamp at top of every other hanger
                if i % 2 == 0:
                    sm_oriented_bar(sm_cab, scene, wx, cy - 0.06, wz, bridge_yaw,
                                    0.12, 0.09, 0.16, "KS026CastIronDark")

        # Railings along river span only: top steel handrail at +1.04 m + intermediate rail + vertical posts
        for i in range(n_h):
            u0 = u_cab0 + (u_cab1 - u_cab0) * i / n_h
            u1 = u_cab0 + (u_cab1 - u_cab0) * (i + 1) / n_h
            w0x, w0z = _br_pt(u0, sgn * (hw - 0.03))
            w1x, w1z = _br_pt(u1, sgn * (hw - 0.03))
            y0 = _br_deck_y(u0) + 1.04
            y1 = _br_deck_y(u1) + 1.04
            sm_oriented_bar(sm_cab, scene, 0.5 * (w0x + w1x), 0.5 * (y0 + y1), 0.5 * (w0z + w1z),
                            bridge_yaw, math.hypot(w1x - w0x, w1z - w0z) + 0.02, 0.048, 0.052, "KS026BridgeCable")
            # mid rail
            sm_oriented_bar(sm_cab, scene, 0.5 * (w0x + w1x), 0.5 * (y0 + y1) - 0.44, 0.5 * (w0z + w1z),
                            bridge_yaw, math.hypot(w1x - w0x, w1z - w0z) + 0.02, 0.028, 0.028, "KS026BridgeCable")
        for i in range(0, n_h + 1):
            u = u_cab0 + (u_cab1 - u_cab0) * i / n_h
            if abs(u - u_wt) < 1.60 or abs(u - u_et) < 1.60:
                continue
            if abs(u - 13.63) < 1.65:
                continue
            dy = _br_deck_y(u)
            wx, wz = _br_pt(u, sgn * (hw - 0.04))
            sm_oriented_bar(sm_cab, scene, wx, dy + 0.52, wz, bridge_yaw + math.pi * 0.5,
                            0.048, 0.048, 1.04, "KS026BridgeCable")
    # 4. Carved sandstone cable-anchor blocks at both span ends (receiving the 3-strand cables)
    for u_anc in (u_cab0 - 0.15, u_cab1 + 0.15):
        for sgn in (-1.0, 1.0):
            v_a = sgn * cable_off
            y_anc = _br_deck_y(u_anc)
            _sm_obox_uv(sm_cab, scene, u_anc, -0.48, 0.48, v_a - 0.34, v_a + 0.34, y_anc - 0.45, y_anc + 0.62, "KS026SandstoneAshlar")
            _sm_obox_uv(sm_cab, scene, u_anc, -0.54, 0.54, v_a - 0.40, v_a + 0.40, y_anc + 0.50, y_anc + 0.68, "KS026SandstoneAshlarDark")
            _sm_obox_uv(sm_cab, scene, u_anc, -0.20, 0.20, v_a - 0.16, v_a + 0.16, y_anc + 0.68, y_anc + 0.92, "KS026CastIronDark")
    sm_cab.flush()


def _add_gravel_terrace(scene, cx=7072.0, cz=-6709.5, x0=7056.5, x1=7086.5, z0=-6727.0, z1=-6694.0):
    """Wide compacted-gravel Biergarten terrace conforming to terrain with buried edge skirts."""
    m = scene.mesh
    mat = "KS026GravelTerrace"
    step = 4.0
    xs = []
    xcur = x0
    while xcur < x1:
        xs.append(xcur)
        xcur += step
    xs.append(x1)
    zs = []
    zcur = z0
    while zcur < z1:
        zs.append(zcur)
        zcur += step
    zs.append(z1)

    def gy_ok(x, z):
        if scene.is_asphalt(x, z):
            return None
        if is_water_xz(x, z, margin=0.5):
            return None
        return scene.ground_y(x, z) + 0.045

    for ix in range(len(xs) - 1):
        for iz in range(len(zs) - 1):
            xa, xb = xs[ix], xs[ix + 1]
            za, zb = zs[iz], zs[iz + 1]
            ya = gy_ok(xa, za); yb = gy_ok(xb, za); yc = gy_ok(xb, zb); yd = gy_ok(xa, zb)
            if None in (ya, yb, yc, yd):
                continue
            la = _world_to_local_w(scene, xa, ya, za)
            lb = _world_to_local_w(scene, xb, yb, za)
            lc = _world_to_local_w(scene, xb, yc, zb)
            ld = _world_to_local_w(scene, xa, yd, zb)
            m.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.35, force_up=True)

    # Perimeter buried gravel-to-earth edging skirt so terrace edges never float
    edge_pts = []
    for x in xs:
        edge_pts.append((x, z0))
    for z in zs[1:]:
        edge_pts.append((x1, z))
    for x in reversed(xs[:-1]):
        edge_pts.append((x, z1))
    for z in reversed(zs[:-1]):
        edge_pts.append((x0, z))
    for i in range(len(edge_pts)):
        px, pz = edge_pts[i]
        qx, qz = edge_pts[(i + 1) % len(edge_pts)]
        if scene.is_asphalt(px, pz) or scene.is_asphalt(qx, qz):
            continue
        gpy = scene.ground_y(px, pz) + 0.045
        gqy = scene.ground_y(qx, qz) + 0.045
        # inward normal (toward center)
        dx, dz = qx - px, qz - pz
        nx, nz = -dz, dx
        if (px + nx - cx) ** 2 + (pz + nz - cz) ** 2 < (px - cx) ** 2 + (pz - cz) ** 2:
            nx, nz = -nx, -nz
        el = math.hypot(nx, nz) or 1.0
        nx, nz = nx / el * 0.25, nz / el * 0.25
        t_p = _world_to_local_w(scene, px, gpy, pz)
        t_q = _world_to_local_w(scene, qx, gqy, qz)
        b_p = _world_to_local_w(scene, px, gpy - 0.55, pz)
        b_q = _world_to_local_w(scene, qx, gqy - 0.55, qz)
        m.add_quad_auto_uv(t_p, t_q, b_q, b_p, mat, uv_scale=0.35)
        # subtle stone edge curb strip on section away from asphalt
        if not scene.is_asphalt(px + nx * 2.0, pz + nz * 2.0):
            add_oriented_bar(scene, px, gpy - 0.08, pz, math.atan2(dz, dx),
                             math.hypot(dx, dz) + 0.04, 0.14, 0.20, "KS026StoneEmbank")


def _add_kulturzelt(scene, cx=7072.6, cz=-6702.6, length=10.4, width=6.4):
    """Kulturzelt festival pavilion rebuilt to match commons_01 reference:
    - Tall warm sunlit golden VERTICAL-SLATTED timber walls (~3.25 m eave) with warm backlit glow
    - Bold bright-yellow glazed DOUBLE-DOOR entrance portal facing north toward commons_01 camera
    - Sweeping curved white tensioned circus-tent membrane roof peak (~5.6 m) with radial ribs & mast
    - Timber string-light poles strictly on terrace flanks."""
    gy = scene.ground_y(cx, cz)
    hl, hw = length * 0.5, width * 0.5
    eave_h, peak_h = 3.25, 5.55
    y_e, y_p = gy + eave_h, gy + peak_h

    def Wl(lu, wy, lv):
        """local pavilion (u=East along length, v=South toward back; north face is v=-hw) -> Blender local Z-up."""
        wx = cx + lu
        wz = cz + lv
        return _world_to_local_w(scene, wx, wy, wz)

    sm = SharedMesh(scene)

    # 1) Heavy corner & mid timber posts buried into ground
    for sx in (-1.0, 0.0, 1.0):
        for sv in (-1.0, 1.0):
            pu, pv = sx * hl, sv * hw
            bot = scene.ground_y(cx + pu, cz + pv) - 1.15
            post_hw = 0.13 if sx != 0.0 else 0.09
            sm.box(Wl(pu - post_hw, bot, pv - 0.11), Wl(pu + post_hw, y_e + 0.05, pv + 0.11), "KS026TentWood")

    # 2) Sweeping curved white tensioned circus-tent membrane roof above timber drum
    # Eave ring overhangs by 0.55 m; membrane rises in 3 curved tiers to central peak
    n_rad = 12
    ev_hl, ev_hw = hl + 0.50, hw + 0.50
    eave_pts = []
    # perimeter polygon around rectangle expanded by 0.50m with gently rounded corners
    eave_pts = [
        (-ev_hl, -ev_hw * 0.55), (-ev_hl * 0.72, -ev_hw), (-ev_hl * 0.25, -ev_hw),
        (ev_hl * 0.25, -ev_hw), (ev_hl * 0.72, -ev_hw), (ev_hl, -ev_hw * 0.55),
        (ev_hl, ev_hw * 0.55), (ev_hl * 0.72, ev_hw), (ev_hl * 0.25, ev_hw),
        (-ev_hl * 0.25, ev_hw), (-ev_hl * 0.72, ev_hw), (-ev_hl, ev_hw * 0.55),
    ]
    n_ep = len(eave_pts)
    apex_w = Wl(0.0, y_p, 0.0)
    # Two intermediate tensioned membrane rings (sweeping curve: eave -> mid1 -> mid2 -> apex)
    tiers = [
        (1.00, 0.00),          # eave
        (0.62, 2.15),          # mid lower ring: rises 2.15m
        (0.30, 4.10),          # mid upper ring: rises 4.10m
    ]
    rings = []
    for sc_r, rise in tiers:
        ring = []
        for (ex, ez) in eave_pts:
            lx = ex * sc_r
            lz = ez * sc_r
            # subtle catenary sag between corners along horizontal edge? keep crisp tensioned curve
            ly = y_e + rise
            ring.append(Wl(lx, ly, lz))
        rings.append(ring)
    mat_mem = "KS026MembraneWhite"
    mat_mem2 = "KS026CanvasCream"
    # Outer membrane slopes (double-sided quads so visible both from outside and under canopy)
    for ti in range(len(rings)):
        r_lo = rings[ti]
        r_hi = rings[ti + 1] if ti + 1 < len(rings) else None
        for i in range(n_ep):
            j = (i + 1) % n_ep
            p0, p1 = r_lo[i], r_lo[j]
            p2 = r_hi[j] if r_hi else apex_w
            p3 = r_hi[i] if r_hi else apex_w
            m_t = mat_mem if ti == 0 else (mat_mem2 if ti == 1 else mat_mem)
            # outer face
            sm.quad(p0, p1, p2, p3, m_t)
            # inner face (visible from below)
            sm.quad(p3, p2, p1, p0, m_t)
    # Scalloped cream valance skirt along outer eave edge (0.22 m)
    for i in range(n_ep):
        j = (i + 1) % n_ep
        ex0, ez0 = eave_pts[i]
        ex1, ez1 = eave_pts[j]
        p0 = Wl(ex0, y_e + 0.02, ez0)
        p1 = Wl(ex1, y_e + 0.02, ez1)
        p2 = Wl(ex1, y_e - 0.22, ez1)
        p3 = Wl(ex0, y_e - 0.22, ez0)
        sm.quad(p0, p1, p2, p3, "KS026CanvasCream")
        sm.quad(p3, p2, p1, p0, "KS026CanvasCream")
    # Central mast extending slightly through tent peak with finial ball + radial tension spokes
    sm.box(Wl(-0.06, y_e - 0.30, -0.06), Wl(0.06, y_p + 0.55, 0.06), "KS026TentWood")
    sm.box(Wl(-0.14, y_p + 0.55, -0.14), Wl(0.14, y_p + 0.83, 0.14), "KS026TentYellow")
    # Thin radial rib seams along membrane from apex to eave corners
    for i in range(0, n_ep, 2):
        ex, ez = eave_pts[i]
        for ti in range(len(tiers)):
            sc_a, rise_a = tiers[ti]
            if ti + 1 < len(tiers):
                sc_b, rise_b = tiers[ti + 1]
                pa = Wl(ex * sc_a, y_e + rise_a + 0.025, ez * sc_a)
                pb = Wl(ex * sc_b, y_e + rise_b + 0.025, ez * sc_b)
            else:
                pa = Wl(ex * sc_a, y_e + rise_a + 0.025, ez * sc_a)
                pb = Wl(0.0, y_p + 0.025, 0.0)
            sm.quad(pa, pb, (pb[0] + 0.02, pb[1], pb[2] + 0.02), (pa[0] + 0.02, pa[1], pa[2] + 0.02), "KS026TentYellow")

    # 3) Tall sunlit golden VERTICAL-SLATTED timber drum walls + warm backlit glow
    # North face (facing commons_01 camera at z = cz - hw)
    wall_v = -hw + 0.10
    door_hw = 1.32
    # Left & right vertical-slat wall wings on North face
    for (u0, u1) in [(-hl + 0.12, -door_hw - 0.16), (door_hw + 0.16, hl - 0.12)]:
        # Warm sunlit golden interior glow backing panel (visible between vertical slats)
        sm.box(Wl(u0, gy + 0.08, wall_v + 0.06), Wl(u1, y_e - 0.14, wall_v + 0.14), "KS026TentWarm")
        # Vertical golden timber slats across full wall height (every 0.22 m: 0.14 m slat + 0.08 m warm gap)
        n_sl = max(4, int(round((u1 - u0) / 0.22)))
        for k in range(n_sl):
            su = u0 + (u1 - u0) * (k + 0.5) / n_sl
            sw = min(0.165, (u1 - u0) / n_sl * 0.78)
            sm.box(Wl(su - sw * 0.5, gy - 0.18, wall_v - 0.06), Wl(su + sw * 0.5, y_e + 0.12, wall_v + 0.03), "KS026TentSlatGold")
        # Dark timber footing rail, mid rail & eave header beam
        sm.box(Wl(u0, gy - 0.20, wall_v - 0.09), Wl(u1, gy + 0.34, wall_v + 0.08), "KS026TentWood")
        sm.box(Wl(u0, y_e - 0.18, wall_v - 0.10), Wl(u1, y_e + 0.14, wall_v + 0.08), "KS026TentWood")
        # vertical framing posts at bay edges
        for su in (u0, 0.5 * (u0 + u1), u1):
            sm.box(Wl(su - 0.075, gy - 0.20, wall_v - 0.11), Wl(su + 0.075, y_e + 0.14, wall_v + 0.04), "KS026TentWood")

    # East & West side walls: tall vertical golden slats with warm backing too
    for sx_face in (-1.0, 1.0):
        su_w = sx_face * (hl - 0.12)
        v_a, v_b = -hw + 0.16, hw - 0.16
        sm.box(Wl(su_w + 0.04, gy + 0.08, v_a), Wl(su_w + 0.12, y_e - 0.14, v_b), "KS026TentWarm")
        n_sl = max(4, int(round((v_b - v_a) / 0.24)))
        for k in range(n_sl):
            sv = v_a + (v_b - v_a) * (k + 0.5) / n_sl
            sw = min(0.160, (v_b - v_a) / n_sl * 0.74)
            sm.box(Wl(su_w - 0.07, gy - 0.18, sv - sw * 0.5), Wl(su_w + 0.04, y_e + 0.12, sv + sw * 0.5), "KS026TentSlatGold")
        sm.box(Wl(su_w - 0.08, gy - 0.20, v_a), Wl(su_w + 0.08, gy + 0.34, v_b), "KS026TentWood")
        sm.box(Wl(su_w - 0.09, y_e - 0.18, v_a), Wl(su_w + 0.08, y_e + 0.14, v_b), "KS026TentWood")

    # South back wall: golden slatted pavilion drum + dark timber framing + green plinth & cream header
    sm.box(Wl(-hl + 0.14, gy - 0.18, hw - 0.18), Wl(hl - 0.14, y_e + 0.10, hw - 0.06), "KS026TentSlatGold")
    sm.box(Wl(-hl + 0.14, y_e - 0.24, hw - 0.20), Wl(hl - 0.14, y_e + 0.12, hw - 0.04), "KS026CanvasCream")
    sm.box(Wl(-hl + 0.14, gy - 0.15, hw - 0.22), Wl(hl - 0.14, gy + 0.95, hw - 0.08), "KS026TentGreen")
    sm.box(Wl(-hl + 0.14, gy - 0.20, hw - 0.24), Wl(hl - 0.14, gy + 0.30, hw - 0.06), "KS026TentWood")
    for su in (-hl + 0.24, -hl * 0.34, hl * 0.34, hl - 0.24):
        sm.box(Wl(su - 0.075, gy - 0.20, hw - 0.22), Wl(su + 0.075, y_e + 0.12, hw - 0.02), "KS026TentWood")

    # 4) Signature BRIGHT YELLOW GLASS DOUBLE-DOOR ENTRANCE PORTAL on North face
    pv = wall_v - 0.14
    # Bold yellow outer portal frame: twin jambs + deep lintel + stepped festive crown
    for su in (-door_hw - 0.11, door_hw + 0.11):
        sm.box(Wl(su - 0.15, gy - 0.22, pv - 0.14), Wl(su + 0.15, gy + 2.98, pv + 0.12), "KS026TentYellow")
    sm.box(Wl(-door_hw - 0.28, gy + 2.76, pv - 0.16), Wl(door_hw + 0.28, gy + 3.14, pv + 0.14), "KS026TentYellow")
    # Festive banner header board above lintel (yellow with deep red/green accent band)
    sm.box(Wl(-2.45, gy + 3.14, pv - 0.10), Wl(2.45, gy + 3.74, pv + 0.12), "KS026TentYellow")
    sm.box(Wl(-2.20, gy + 3.30, pv - 0.14), Wl(2.20, gy + 3.58, pv - 0.06), "KS026TentGreen")
    # Glazed double doors (two glass leaves with dark frames, centre mullion, yellow push bars, transom)
    d_bot, d_top = gy + 0.06, gy + 2.68
    # Cycle 10: warm illuminated interior vestibule backing behind door glazing so portal reads warm golden glow
    sm.box(Wl(-door_hw + 0.04, gy - 0.10, wall_v + 0.55), Wl(door_hw - 0.04, d_top + 0.05, wall_v + 0.65), "KS026TentWarm")
    sm.box(Wl(-door_hw + 0.08, gy + 0.12, wall_v + 0.30), Wl(door_hw - 0.08, d_top - 0.04, wall_v + 0.40), "KS026TentYellow")
    for (du0, du1) in [(-door_hw + 0.02, -0.045), (0.045, door_hw - 0.02)]:
        # Dark metal door leaf perimeter frame
        sm.box(Wl(du0, d_bot, pv - 0.04), Wl(du0 + 0.09, d_top, pv + 0.06), "KS026WroughtIron")
        sm.box(Wl(du1 - 0.09, d_bot, pv - 0.04), Wl(du1, d_top, pv + 0.06), "KS026WroughtIron")
        sm.box(Wl(du0, d_bot, pv - 0.04), Wl(du1, d_bot + 0.14, pv + 0.06), "KS026WroughtIron")
        sm.box(Wl(du0, d_top - 0.12, pv - 0.04), Wl(du1, d_top, pv + 0.06), "KS026WroughtIron")
        # Mid transom bar
        sm.box(Wl(du0, d_top - 0.56, pv - 0.04), Wl(du1, d_top - 0.48, pv + 0.06), "KS026TentYellow")
        # Cycle 10: warm golden glazed door pane (amber interior glow + specular sheen, replacing cool blue-grey)
        sm.box(Wl(du0 + 0.08, d_bot + 0.13, pv - 0.01), Wl(du1 - 0.08, d_top - 0.11, pv + 0.02), "KS026DoorGlowGlass")
        # Yellow horizontal push bar
        sm.box(Wl(du0 + 0.14, gy + 1.10, pv - 0.08), Wl(du1 - 0.14, gy + 1.20, pv - 0.01), "KS026TentYellow")
    # Centre door stile
    sm.box(Wl(-0.06, d_bot, pv - 0.05), Wl(0.06, d_top, pv + 0.06), "KS026TentYellow")
    # Low timber entry deck step under portal
    sm.box(Wl(-door_hw - 0.25, gy - 0.50, pv - 0.45), Wl(door_hw + 0.25, gy + 0.05, pv + 0.30), "KS026DeckWood")
    # Warm bistro terrace bar counter on west flank just outside portal
    sm.box(Wl(-4.4, gy - 0.40, pv - 0.85), Wl(-2.8, gy + 1.02, pv - 0.25), "KS026TentWood")
    sm.box(Wl(-4.5, gy + 1.02, pv - 0.95), Wl(-2.7, gy + 1.10, pv - 0.18), "KS026DeckWood")
    sm.flush()

    # 5) Timber string-light poles moved strictly to terrace FLANKS & rear so center sightline is completely clear
    m = scene.mesh
    pole_pts = [
        (cx - 9.6, cz - 5.0), (cx + 9.2, cz - 5.4),
        (cx - 9.8, cz + 2.5), (cx + 9.4, cz + 2.2),
        (cx - 9.6, cz + 9.5), (cx + 9.2, cz + 9.2),
    ]
    pole_tops = []
    for px, pz in pole_pts:
        pgy = scene.ground_y(px, pz)
        if scene.is_asphalt(px, pz) or pgy < 138.5:
            pole_tops.append(None)
            continue
        add_oriented_bar(scene, px, pgy + 1.9, pz, 0.0, 0.13, 0.13, 4.1, "KS026TentWood")
        pole_tops.append((px, pgy + 3.85, pz))
    strands = [(0, 2), (2, 4), (1, 3), (3, 5), (4, 5)]
    for a, b in strands:
        if pole_tops[a] is None or pole_tops[b] is None:
            continue
        p0, p1 = pole_tops[a], pole_tops[b]
        n_pts = 8
        prev = None
        for k in range(n_pts + 1):
            t = k / n_pts
            wx = p0[0] + (p1[0] - p0[0]) * t
            wz = p0[2] + (p1[2] - p0[2]) * t
            sag = 0.42 * 4.0 * t * (1.0 - t)
            wy = p0[1] + (p1[1] - p0[1]) * t - sag
            cur = _world_to_local_w(scene, wx, wy, wz)
            if prev is not None:
                m.add_quad_auto_uv((prev[0], prev[1] - 0.015, prev[2]), (cur[0], cur[1] - 0.015, cur[2]),
                                   (cur[0], cur[1] + 0.015, cur[2]), (prev[0], prev[1] + 0.015, prev[2]),
                                   "KS026BridgeCable", uv_scale=1.0)
            if 1 <= k <= n_pts - 1:
                # in Z-up local coords cur[2] is height; hang bulb 0.11 m below wire
                m.add_box_world((cur[0] - 0.045, cur[1] - 0.045, cur[2] - 0.12),
                                (cur[0] + 0.045, cur[1] + 0.045, cur[2] - 0.02), "KS026BulbWarm")
            prev = cur


def _add_picnic_table(scene, cx, cz, yaw_deg=0.0, length=1.8, width=0.68, base_y=None):
    """German biergarten A-frame wooden table with two attached benches — single connected mesh, buried legs."""
    gy = scene.ground_y(cx, cz) if base_y is None else float(base_y)
    ang = math.radians(yaw_deg)
    c, s = math.cos(ang), math.sin(ang)

    def w2l(lu, wy, lv):
        wx = cx + lu * c - lv * s
        wz = cz + lu * s + lv * c
        return scene.to_local(wx, wy, wz)

    sm = SharedMesh(scene)
    hl, hw = length * 0.5, width * 0.5
    b_off = hw + 0.38
    b_hw = 0.16
    outer = b_off + b_hw
    bot = gy - 0.55

    sm.box(w2l(-hl, gy + 0.74, -hw), w2l(hl, gy + 0.81, hw), "KS026WoodGarden")
    # 2 benches
    for sgn in (-1.0, 1.0):
        zc = sgn * b_off
        sm.box(w2l(-hl, gy + 0.45, zc - b_hw), w2l(hl, gy + 0.50, zc + b_hw), "KS026WoodGarden")
    # 2 end trestle frames (trapezoid-like A-frame: full width slab + buried leg blocks)
    for xa in (-hl, hl - 0.14):
        sm.box(w2l(xa, bot, -outer), w2l(xa + 0.14, gy + 0.45, outer), "KS026WoodGarden")
        sm.box(w2l(xa, gy + 0.44, -hw), w2l(xa + 0.14, gy + 0.73, hw), "KS026WoodGarden")
    sm.flush()


def _densify(pts, step=1.0):
    out = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / float(step))))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append(pts[-1])
    return out


def _add_parasol(scene, cx, cz, mat="KS026TentYellow", radius=1.25, pole_h=2.35, yaw_deg=0.0):
    """Biergarten Sonnenschirm: sloped 8-gon canvas parasol + timber pole + weighted base, buried."""
    gy = scene.ground_y(cx, cz)
    sm = SharedMesh(scene)
    top_y = gy + pole_h
    eave_y = gy + pole_h - 0.42
    n = 8
    ang0 = math.radians(yaw_deg)
    ring = []
    for i in range(n):
        a = ang0 + 2.0 * math.pi * i / n
        ring.append((cx + math.cos(a) * radius, eave_y, cz + math.sin(a) * radius))
    apex = scene.to_local(cx, top_y + 0.16, cz)
    ring_l = [scene.to_local(*p) for p in ring]
    for i in range(n):
        j = (i + 1) % n
        sm.tri(apex, ring_l[i], ring_l[j], mat)
        # thin scalloped valance skirt 0.16 m
        r0b = scene.to_local(ring[i][0], eave_y - 0.16, ring[i][2])
        r1b = scene.to_local(ring[j][0], eave_y - 0.16, ring[j][2])
        sm.quad(ring_l[i], r0b, r1b, ring_l[j], mat)
    # finial + pole + base (apex is Blender local Z-up: [2] is height!)
    sm.box((apex[0] - 0.035, apex[1] - 0.035, apex[2]), (apex[0] + 0.035, apex[1] + 0.035, apex[2] + 0.22), "KS026TentWood")
    sm.flush()
    add_oriented_bar(scene, cx, gy + 1.05, cz, 0.0, 0.075, 0.075, 2.9, "KS026TentWood")
    add_oriented_bar(scene, cx, gy + 0.10, cz, 0.0, 0.52, 0.52, 0.42, "KS026GraniteBlock")


def _add_biergarten_set(scene, cx, cz, yaw_deg=0.0, parasol_mat="KS026TentYellow"):
    """One biergarten table + two benches under a parasol (shared pole)."""
    _add_picnic_table(scene, cx, cz, yaw_deg=yaw_deg, length=1.55, width=0.64)
    _add_parasol(scene, cx, cz, mat=parasol_mat, radius=1.22, pole_h=2.38, yaw_deg=yaw_deg + 17.0)


def _add_embankment_wall(scene, pts_xz, height_top=0.55, thickness=0.65, mat="KS026StoneEmbank", skirt=2.2):
    m = scene.mesh
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        nx, nz = -dz / L * (thickness * 0.5), dx / L * (thickness * 0.5)
        y0 = scene.ground_y(x0, z0)
        y1 = scene.ground_y(x1, z1)
        y_top0, y_top1 = y0 + height_top, y1 + height_top
        y_bot0, y_bot1 = min(y0, 136.4) - skirt, min(y1, 136.4) - skirt
        a0 = scene.to_local(x0 - nx, y_top0, z0 - nz)
        a1 = scene.to_local(x1 - nx, y_top1, z1 - nz)
        b0 = scene.to_local(x0 + nx, y_top0, z0 + nz)
        b1 = scene.to_local(x1 + nx, y_top1, z1 + nz)
        c0 = scene.to_local(x0 + nx, y_bot0, z0 + nz)
        c1 = scene.to_local(x1 + nx, y_bot1, z1 + nz)
        d0 = scene.to_local(x0 - nx, y_bot0, z0 - nz)
        d1 = scene.to_local(x1 - nx, y_bot1, z1 - nz)
        m.add_quad_auto_uv(a0, a1, c1, c0, mat, uv_scale=0.5)
        m.add_quad_auto_uv(b1, b0, d0, d1, mat, uv_scale=0.5)
        m.add_quad_auto_uv(b0, b1, a1, a0, mat, uv_scale=0.5)


def _add_staircase(scene, cx, cz, yaw_deg, width=2.4, steps=10, rise=0.24, run=0.42, mat="granite_de"):
    """Flight of oriented stone stair slabs climbing along yaw direction, buried foundation."""
    ang = math.radians(yaw_deg)
    ux, uz = math.cos(ang), math.sin(ang)
    y_start = scene.ground_y(cx - ux * steps * 0.5 * run, cz - uz * steps * 0.5 * run)
    for s in range(steps):
        d = (s - steps * 0.5 + 0.5) * run
        sx = cx + ux * d
        sz = cz + uz * d
        gy_s = scene.ground_y(sx, sz)
        if gy_s < 137.6 or scene.is_asphalt(sx, sz):
            continue
        top_y = max(y_start + (s + 1) * rise, gy_s + 0.18)
        bot_y = gy_s - 1.5
        bar_h = max(0.35, top_y - bot_y)
        add_oriented_bar(scene, sx, bot_y + bar_h * 0.5, sz, ang, run * 1.06, width, bar_h, mat)


def _add_biergarten_rondell(scene, cx=7155.0, cz=-6861.5, radius=4.5):
    """Circular stone bastion terrace 'Biergarten auf dem Rondell' on the dry hilltop with rim wall & tables."""
    m = scene.mesh
    gy = scene.ground_y(cx, cz)
    n = 14
    top_y = gy + 0.22
    bot_y = gy - 2.0
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        c_pt = scene.to_local(cx, top_y, cz)
        p0 = scene.to_local(cx + math.cos(a0) * radius, top_y, cz + math.sin(a0) * radius)
        p1 = scene.to_local(cx + math.cos(a1) * radius, top_y, cz + math.sin(a1) * radius)
        m.add_poly_world([c_pt, p0, p1], "cobble_blue_de")
        r0 = scene.to_local(cx + math.cos(a0) * radius, top_y + 0.30, cz + math.sin(a0) * radius)
        r1 = scene.to_local(cx + math.cos(a1) * radius, top_y + 0.30, cz + math.sin(a1) * radius)
        b0 = scene.to_local(cx + math.cos(a0) * (radius + 0.38), top_y + 0.30, cz + math.sin(a0) * (radius + 0.38))
        b1 = scene.to_local(cx + math.cos(a1) * (radius + 0.38), top_y + 0.30, cz + math.sin(a1) * (radius + 0.38))
        b0d = scene.to_local(cx + math.cos(a0) * (radius + 0.38), bot_y, cz + math.sin(a0) * (radius + 0.38))
        b1d = scene.to_local(cx + math.cos(a1) * (radius + 0.38), bot_y, cz + math.sin(a1) * (radius + 0.38))
        m.add_quad_auto_uv(r0, b0, b1, r1, "KS026StoneEmbank", uv_scale=0.7, force_up=True)
        m.add_quad_auto_uv(b0, b0d, b1d, b1, "KS026StoneEmbank", uv_scale=0.7, force_up=False)
    for i in range(4):
        ang = math.radians(i * 90 + 25)
        tx = cx + math.cos(ang) * 2.35
        tz = cz + math.sin(ang) * 2.35
        _add_picnic_table(scene, tx, tz, yaw_deg=math.degrees(-ang) + 90, length=1.65, width=0.62, base_y=top_y + 0.02)


def _sm_bar3d(sm, scene, p0, p1, width, thick, mat):
    """Horizontal/sloped oriented bar between two world points (p0=(x,y,z), p1=(x,y,z)) into SharedMesh."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1e-3:
        return
    ang = math.atan2(dz, dx)
    sm_oriented_bar(sm, scene, 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1), ang, L + 0.02, width, thick, mat)


def _add_promenade_railing(scene, pts_xz, height=1.02, post_spacing=3.2, pk_spacing=0.40,
                           mat="KS026WroughtIron", gap_bridge=4.2, gap_stairs=None):
    """Compact cast-iron riverside promenade railing: welded rectangular-tube rails (top/mid/bottom),
    4-sided posts with cap every 3.2m, single double-sided vertical pickets every 0.78m (budget-lean,
    ~5k verts for both banks). Auto-gaps around bridge ramp & quay stair landings."""
    sm = SharedMesh(scene)
    # Build station list at ~2.6 m spacing
    stations = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / 2.6)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            wx, wz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            ok = (not scene.is_asphalt(wx, wz)) and scene.ground_y(wx, wz) >= 137.2 and not is_water_xz(wx, wz, 0.45)
            if ok and dist_to_bridge(wx, wz, extend_ends=True) < gap_bridge:
                ok = False
            if ok and gap_stairs:
                for sx, sz in gap_stairs:
                    if math.hypot(wx - sx, wz - sz) < 2.4:
                        ok = False
                        break
            stations.append((wx, wz, ok))

    runs = []
    cur = []
    for st in stations:
        if st[2]:
            cur.append(st)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)

    def ribbon(rail_lo, rail_hi, half_w):
        """Extrude a rectangular tube along a station run (4 verts/station, 4 quads/span)."""
        for run in runs:
            rings = []
            for idx, (wx, wz, _ok) in enumerate(run):
                # tangent
                if idx == 0:
                    tx, tz = run[1][0] - wx, run[1][1] - wz
                elif idx == len(run) - 1:
                    tx, tz = wx - run[idx - 1][0], wz - run[idx - 1][1]
                else:
                    tx, tz = run[idx + 1][0] - run[idx - 1][0], run[idx + 1][1] - run[idx - 1][1]
                tl = math.hypot(tx, tz) or 1.0
                tx, tz = tx / tl, tz / tl
                px, pz = -tz, tx  # perpendicular horizontal
                gy = scene.ground_y(wx, wz)
                ya, yb = gy + rail_lo, gy + rail_hi
                # 4 corners: left-low, right-low, right-hi, left-hi
                ring = [
                    scene.to_local(wx - px * half_w, ya, wz - pz * half_w),
                    scene.to_local(wx + px * half_w, ya, wz + pz * half_w),
                    scene.to_local(wx + px * half_w, yb, wz + pz * half_w),
                    scene.to_local(wx - px * half_w, yb, wz - pz * half_w),
                ]
                rings.append(ring)
            for idx in range(len(rings) - 1):
                r0, r1 = rings[idx], rings[idx + 1]
                for k in range(4):
                    j = (k + 1) % 4
                    sm.quad(r0[k], r1[k], r1[j], r0[j], mat)

    # top rail, mid rail, bottom rail (thin rectangular tubes)
    ribbon(height - 0.028, height + 0.028, 0.034)
    ribbon(0.555 - 0.020, 0.555 + 0.020, 0.024)
    ribbon(0.110 - 0.018, 0.110 + 0.018, 0.022)

    # Pickets (single vertical double-sided quad every ~0.78 m along each run)
    for run in runs:
        acc = 0.0
        for idx in range(len(run) - 1):
            wx0, wz0, _ = run[idx]
            wx1, wz1, _ = run[idx + 1]
            seg = math.hypot(wx1 - wx0, wz1 - wz0)
            if seg < 1e-3:
                continue
            tx, tz = (wx1 - wx0) / seg, (wz1 - wz0) / seg
            gy0 = scene.ground_y(wx0, wz0)
            gy1 = scene.ground_y(wx1, wz1)
            nstep = max(1, int(round(seg / pk_spacing)))
            for k in range(nstep):
                t = (k + 0.5) / nstep
                if idx == 0 or k > 0:
                    pass
                px_, pz_ = wx0 + (wx1 - wx0) * t, wz0 + (wz1 - wz0) * t
                gy = gy0 + (gy1 - gy0) * t
                hw = 0.017
                qa = scene.to_local(px_ - tx * hw, gy + 0.11, pz_ - tz * hw)
                qb = scene.to_local(px_ + tx * hw, gy + 0.11, pz_ + tz * hw)
                qc = scene.to_local(px_ + tx * hw, gy + height - 0.03, pz_ + tz * hw)
                qd = scene.to_local(px_ - tx * hw, gy + height - 0.03, pz_ - tz * hw)
                sm.quad(qa, qb, qc, qd, mat)

    # Posts every post_spacing with simple cap finial
    for run in runs:
        last = None
        for wx, wz, _ in run:
            if last is None or math.hypot(wx - last[0], wz - last[1]) >= post_spacing - 0.4:
                gy = scene.ground_y(wx, wz)
                ang = math.atan2(wz - last[1], wx - last[0]) if last is not None else 0.0
                sm_oriented_bar(sm, scene, wx, gy + (height + 0.16) * 0.5 - 0.16, wz,
                                ang, 0.085, 0.085, height + 0.16 + 0.32, mat)
                sm_oriented_bar(sm, scene, wx, gy + height + 0.20, wz,
                                ang, 0.125, 0.125, 0.09, mat)
                last = (wx, wz)
    sm.flush()


def _add_riverside_bench(scene, cx, cz, yaw_deg=0.0, length=1.65):
    """Heritage cast-iron & timber promenade bench (slats + scrolled iron end frames), buried legs."""
    gy = scene.ground_y(cx, cz)
    ang = math.radians(yaw_deg)
    c, s = math.cos(ang), math.sin(ang)
    iron = "KS026CastIronDark"
    wood = "KS026WoodGarden"
    sm = SharedMesh(scene)
    hl = length * 0.5
    bot = gy - 0.32

    def O(lu, wy, lv, du, dy, dv, mat):
        wx = cx + lu * c - lv * s
        wz = cz + lu * s + lv * c
        sm_oriented_bar(sm, scene, wx, wy, wz, ang, du, dv, dy, mat)

    # Side cast-iron frames (front leg, rear/back upright, seat rail, armrest + support)
    for sx in (-hl + 0.14, hl - 0.14):
        O(sx, gy + 0.05, -0.175, 0.085, 0.74, 0.055, iron)        # front leg (buried)
        O(sx, gy + 0.05, 0.165, 0.085, 0.74, 0.060, iron)         # rear leg lower (buried)
        O(sx, gy + 0.675, 0.170, 0.085, 0.49, 0.060, iron)        # backrest upright
        O(sx, gy + 0.405, 0.005, 0.080, 0.050, 0.42, iron)         # seat rail
        O(sx, gy + 0.625, -0.060, 0.080, 0.050, 0.32, iron)        # armrest
        O(sx, gy + 0.515, -0.170, 0.070, 0.180, 0.085, iron)       # armrest front bracket
    # Seat timber slats (4)
    for k in range(4):
        lv = -0.17 + k * 0.098 + 0.038
        O(0.0, gy + 0.4525, lv, length, 0.045, 0.076, wood)
    # Backrest timber slats (3, slight rake)
    for k in range(3):
        y0 = gy + 0.56 + k * 0.115
        lv = 0.170 + k * 0.014
        O(0.0, y0 + 0.0425, lv, length, 0.085, 0.046, wood)
    # Centre support leg (buried)
    O(0.0, gy + 0.035, 0.0, 0.085, 0.71, 0.34, iron)
    sm.flush()
    try:
        if hasattr(scene, "register_collision_box"):
            scene.register_collision_box(
                f"{scene.name}_heritage_bench_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}",
                "german_park_bench", cx, cz, float(length), 0.62, float(yaw_deg), float(gy), 0.94)
    except Exception:
        pass
    return True


def _add_mooring_bollard(scene, x, z):
    """Heritage cast-iron Fulda mooring bollard (flared base, waisted stem, mushroom head, rope groove), buried."""
    gy = scene.ground_y(x, z)
    lx, ly, lz = scene.to_local(x, gy, z)
    m = scene.mesh
    # Cycle 8 budget trim: 4-seg8 cylinders (base flare, stem, head, cap) instead of 5-seg10 + collar
    m.add_cylinder_world(lx, ly, lz - 0.38, lz + 0.14, 0.24, "KS026CastIronDark", segs=8, cap_top=True)
    m.add_cylinder_world(lx, ly, lz + 0.14, lz + 0.54, 0.115, "KS026CastIronDark", segs=8, cap_top=True)
    m.add_cylinder_world(lx, ly, lz + 0.54, lz + 0.63, 0.20, "KS026CastIronDark", segs=8, cap_top=True)
    m.add_cylinder_world(lx, ly, lz + 0.63, lz + 0.69, 0.15, "KS026CastIronDark", segs=8, cap_top=True)
    try:
        if hasattr(scene, "register_collision_box"):
            scene.register_collision_box(
                f"{scene.name}_mooring_bollard_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}",
                "herst_mooring_bollard", x, z, 0.48, 0.48, 0.0, float(gy), 0.69)
    except Exception:
        pass
    return True


def _add_fulda_ship(scene, cx=7200.0, cz=-6886.0, length=17.2, beam=4.4, yaw_deg=-42.0):
    """Bespoke Fulda excursion passenger ship ('Hessen') moored on live Sierra water along
    Schlagd shoreline: tapered white hull with navy sheer stripe, timber sun-deck, glazed
    panoramic saloon with THA7 window band, navy roof, wheelhouse, red/black funnel, mast.
    All vertices converted via _world_to_local_w (Z-up local)."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    def Wl(lu, wy, lv):
        wx = cx + lu * ca - lv * sa
        wz = cz + lu * sa + lv * ca
        return _world_to_local_w(scene, wx, wy, wz)

    def Ww(lu, wy, lv):
        return cx + lu * ca - lv * sa, wy, cz + lu * sa + lv * ca

    sm = SharedMesh(scene)
    # Live Sierra water at this shoreline sits ~136.78 m; keel below waterline, deck ~138.55 m
    y_keel, y_wl, y_deck, y_cab, y_roof = 135.70, 136.62, 138.55, 140.80, 141.18
    hl, hb = length * 0.5, beam * 0.5

    def OBox(u0, u1, v0, v1, y0, y1, mat):
        uc, vc, yc = 0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.5 * (y0 + y1)
        wx, wy, wz = Ww(uc, yc, vc)
        sm_oriented_bar(sm, scene, wx, wy, wz, ang, abs(u1 - u0), abs(v1 - v0), abs(y1 - y0), mat)

    # Hull: 11-point plan with pointed bow (+u) and rounded stern (-u)
    plan = [
        (-hl * 0.96, -hb * 0.72), (-hl * 0.80, -hb * 0.97), (-hl * 0.30, -hb), (hl * 0.42, -hb),
        (hl * 0.82, -hb * 0.78), (hl, 0.0), (hl * 0.82, hb * 0.78), (hl * 0.42, hb),
        (-hl * 0.30, hb), (-hl * 0.80, hb * 0.97), (-hl * 0.96, hb * 0.72),
    ]
    n_ring = len(plan)
    rings = [
        ([(u * 0.96, v * 0.88) for u, v in plan], y_keel),
        ([(u * 0.99, v * 0.96) for u, v in plan], y_wl),
        (plan, y_deck),
    ]
    for ri in range(len(rings) - 1):
        r0, y0 = rings[ri]
        r1, y1 = rings[ri + 1]
        hm = "KS026HullNavy" if ri == 0 else "KS026HullWhite"
        for i in range(n_ring):
            j = (i + 1) % n_ring
            sm.quad(Wl(r0[i][0], y0, r0[i][1]), Wl(r0[j][0], y0, r0[j][1]),
                    Wl(r1[j][0], y1, r1[j][1]), Wl(r1[i][0], y1, r1[i][1]), hm)
    for i in range(1, n_ring - 1):
        sm.tri(Wl(plan[0][0], y_deck, plan[0][1]), Wl(plan[i][0], y_deck, plan[i][1]),
               Wl(plan[i + 1][0], y_deck, plan[i + 1][1]), "KS026DeckWood")
        sm.tri(Wl(plan[0][0], y_keel, plan[0][1]), Wl(plan[i + 1][0], y_keel, plan[i + 1][1]),
               Wl(plan[i][0], y_keel, plan[i][1]), "KS026HullNavy")
    # Navy sheer/rub-rail stripe + red waterline boot-top
    for i in range(n_ring):
        j = (i + 1) % n_ring
        p0 = (plan[i][0] * 1.012, plan[i][1] * 1.012)
        p1 = (plan[j][0] * 1.012, plan[j][1] * 1.012)
        sm.quad(Wl(p0[0], y_deck - 0.17, p0[1]), Wl(p1[0], y_deck - 0.17, p1[1]),
                Wl(p1[0], y_deck - 0.02, p1[1]), Wl(p0[0], y_deck - 0.02, p0[1]), "KS026HullNavy")
        sm.quad(Wl(p0[0], y_wl + 0.10, p0[1]), Wl(p1[0], y_wl + 0.10, p1[1]),
                Wl(p1[0], y_wl + 0.26, p1[1]), Wl(p0[0], y_wl + 0.26, p0[1]), "RedSteelDE")

    # Panoramic saloon cabin
    c_u0, c_u1, c_v = -hl * 0.72, hl * 0.55, hb * 0.74
    OBox(c_u0, c_u1, -c_v, c_v, y_deck, y_deck + 0.95, "KS026HullWhite")
    OBox(c_u0 + 0.10, c_u1 - 0.10, -c_v - 0.02, c_v + 0.02, y_deck + 0.95, y_cab - 0.22, "THA7WindowAtlasDE")
    nb = 7
    for k in range(nb + 1):
        u = c_u0 + (c_u1 - c_u0) * k / nb
        OBox(u - 0.06, u + 0.06, -c_v - 0.05, -c_v + 0.01, y_deck + 0.95, y_cab - 0.22, "KS026HullWhite")
        OBox(u - 0.06, u + 0.06, c_v - 0.01, c_v + 0.05, y_deck + 0.95, y_cab - 0.22, "KS026HullWhite")
    for sgn in (-1.0, 1.0):
        vv = sgn * c_v
        OBox(c_u0, c_u0 + 0.14, vv - 0.05, vv + 0.05, y_deck + 0.95, y_cab - 0.22, "KS026HullWhite")
        OBox(c_u1 - 0.14, c_u1, vv - 0.05, vv + 0.05, y_deck + 0.95, y_cab - 0.22, "KS026HullWhite")
    OBox(c_u0, c_u1, -c_v, c_v, y_cab - 0.22, y_cab, "KS026HullWhite")
    OBox(c_u0 - 0.45, c_u1 + 0.45, -c_v - 0.24, c_v + 0.24, y_cab, y_roof, "KS026HullNavy")
    OBox(c_u0 - 0.30, c_u1 + 0.30, -c_v - 0.10, c_v + 0.10, y_roof, y_roof + 0.08, "KS026HullWhite")

    # Wheelhouse, mast, funnel
    wh_u0, wh_u1 = c_u1 - 2.5, c_u1 - 0.25
    OBox(wh_u0, wh_u1, -c_v * 0.60, c_v * 0.60, y_roof + 0.08, y_roof + 1.05, "KS026HullWhite")
    OBox(wh_u0 + 0.12, wh_u1 - 0.12, -c_v * 0.63, c_v * 0.63, y_roof + 0.46, y_roof + 0.95, "THA7WindowAtlasDE")
    OBox(wh_u0 - 0.14, wh_u1 + 0.14, -c_v * 0.70, c_v * 0.70, y_roof + 1.05, y_roof + 1.15, "KS026HullNavy")
    mu = 0.5 * (wh_u0 + wh_u1)
    OBox(mu - 0.07, mu + 0.07, -0.07, 0.07, y_roof + 1.15, y_roof + 3.25, "GalvSteelDE")
    OBox(mu - 0.05, mu + 0.05, -1.05, 1.05, y_roof + 2.45, y_roof + 2.55, "KS026HullWhite")
    OBox(mu - 0.03, mu - 0.01, 0.25, 1.20, y_roof + 2.55, y_roof + 2.95, "RedSteelDE")
    fu0, fu1 = c_u0 + 1.5, c_u0 + 3.2
    OBox(fu0, fu1, -0.44, 0.44, y_roof + 0.08, y_roof + 1.05, "KS026HullNavy")
    OBox(fu0 + 0.05, fu1 - 0.05, -0.38, 0.38, y_roof + 1.05, y_roof + 1.55, "KS026HullWhite")
    OBox(fu0 + 0.08, fu1 - 0.08, -0.34, 0.34, y_roof + 1.55, y_roof + 1.85, "RedSteelDE")
    OBox(fu0 + 0.10, fu1 - 0.10, -0.30, 0.30, y_roof + 1.85, y_roof + 2.02, "KS026CastIronDark")

    # Open bow & stern deck railings (posts + top rails)
    for sv in (-1.0, 1.0):
        prev_pt = None
        for k in range(6):
            t = k / 5.0
            u = c_u1 + 0.35 + (hl * 0.92 - c_u1 - 0.35) * t
            v = sv * (hb * 0.78 - 0.55 * t * t)
            wx, wy, wz = Ww(u, y_deck + 0.43, v)
            sm_oriented_bar(sm, scene, wx, wy, wz, ang, 0.055, 0.055, 0.86, "KS026HullWhite")
            cur = Ww(u, y_deck + 0.86, v)
            if prev_pt is not None:
                _sm_bar3d(sm, scene, prev_pt, cur, 0.055, 0.055, "KS026HullWhite")
            prev_pt = cur
        prev_pt = None
        for k in range(3):
            t = k / 2.0
            u = c_u0 - 0.25 - (hl * 0.80 - c_u0 + 0.25) * t
            v = sv * (hb * 0.78 - 0.18 * t * t)
            wx, wy, wz = Ww(u, y_deck + 0.43, v)
            sm_oriented_bar(sm, scene, wx, wy, wz, ang, 0.055, 0.055, 0.86, "KS026HullWhite")
            cur = Ww(u, y_deck + 0.86, v)
            if prev_pt is not None:
                _sm_bar3d(sm, scene, prev_pt, cur, 0.055, 0.055, "KS026HullWhite")
            prev_pt = cur
    OBox(-hl * 0.86, -hl * 0.86 + 0.08, -0.04, 0.04, y_deck, y_deck + 1.35, "GalvSteelDE")

    # Mooring lines: thick tan hawser ropes from ship port side to shore bollards (verified dry points)
    shore_bollards = [(7191.0, -6885.5), (7194.2, -6888.2), (7196.8, -6889.8)]
    ship_hawse = [(-6.5, -2.10), (0.5, -2.15), (5.8, -1.95)]
    for (bu, bv), (bx, bz) in zip(ship_hawse, shore_bollards):
        sx, sy, sz = Ww(bu, y_deck + 0.22, bv)
        bgy = scene.ground_y(bx, bz)
        ty = bgy + 0.38
        # catenary rope in 3 sagging segments
        pts = []
        for k in range(5):
            t = k / 4.0
            px = sx + (bx - sx) * t
            pz = sz + (bz - sz) * t
            py = sy + (ty - sy) * t - 0.60 * 4.0 * t * (1.0 - t)
            pts.append((px, py, pz))
        for k in range(len(pts) - 1):
            _sm_bar3d(sm, scene, pts[k], pts[k + 1], 0.065, 0.065, "KS026MooringRope")
    sm.flush()

    # Gangway plank from verified dry quay (7190.8,-6886.2) over to ship port deck at u=-2.2
    gx0, gz0 = 7190.8, -6886.2
    gy0 = scene.ground_y(gx0, gz0) + 0.08
    sx1, sy1, sz1 = Ww(-2.2, y_deck + 0.08, -hb + 0.25)
    ng = 6
    for k in range(ng):
        t0, t1 = k / ng, (k + 1) / ng
        ax_, ay_, az_ = gx0 + (sx1 - gx0) * t0, gy0 + (sy1 - gy0) * t0, gz0 + (sz1 - gz0) * t0
        bx_, by_, bz_ = gx0 + (sx1 - gx0) * t1, gy0 + (sy1 - gy0) * t1, gz0 + (sz1 - gz0) * t1
        _sm_bar3d(sm, scene, (ax_, ay_, az_), (bx_, by_, bz_), 1.05, 0.10, "KS026DeckWood")
        # side kick rails
        dx, dz = bx_ - ax_, bz_ - az_
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl * 0.52, dx / dl * 0.52
        for sgn in (-1.0, 1.0):
            ra = (ax_ + nx * sgn, ay_ + 0.48, az_ + nz * sgn)
            rb = (bx_ + nx * sgn, by_ + 0.48, bz_ + nz * sgn)
            _sm_bar3d(sm, scene, ra, rb, 0.05, 0.05, "KS026SteelWhite")
    sm.flush()
    # Shore gangway landing pad + 3 shore mooring bollards
    for bx, bz in shore_bollards:
        _add_mooring_bollard(scene, bx, bz)
    try:
        if hasattr(scene, "register_collision_box"):
            scene.register_collision_box(
                f"{scene.name}_fulda_ship", "boat", cx, cz, float(length), float(beam), float(yaw_deg), 135.70, 7.2)
    except Exception:
        pass
    return True


def _smooth_series(vals, passes=8):
    y = list(vals)
    for _ in range(passes):
        z = y[:]
        for i in range(1, len(y) - 1):
            z[i] = 0.25 * y[i - 1] + 0.5 * y[i] + 0.25 * y[i + 1]
        y = z
    return y


def _add_curb_safe(sc, pts, curb_h=0.12, width=0.17, style="granite_de", step=1.0):
    """Add verified anti-wave BordsteinGranitDE curb ribbon (densified 1m) via mapkit add_curb_ribbon."""
    try:
        dp = _densify(pts, step=step)
        sc.add_curb_ribbon(dp, curb_h=curb_h, width=width, skirt_depth=0.30,
                           style=style, guard_asphalt=True)
        return True
    except Exception as e:
        print(f"[{sc.name}] curb ribbon warn: {e}")
        return False


def _safe_curb_and_walk(sc, pts, width=1.8, paver="cobble_cool_de", curb_h=0.12, walk_side=1):
    """Crisp 3D beveled granite curb + flush cobble promenade strip with terrain-locked,
    low-pass smoothed longitudinal profile (buried skirts, strictly dry & off GM_ASPHALT)."""
    m = sc.mesh
    side = 1.0 if walk_side >= 0 else -1.0
    curb_w = 0.18
    bev = 0.03
    skirt = 0.45
    curb_mat = "KS026GraniteBlock"

    stations = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz * side, ux * side
        nseg = max(1, int(round(L / 2.2)))
        for k in range(nseg + (1 if i == len(pts) - 2 else 0)):
            t = k / float(nseg)
            stations.append((ax + dx * t, az + dz * t, nx, nz))
    if len(stations) < 2:
        return

    valid = []
    for wx, wz, nx, nz in stations:
        ok = sc.ground_y(wx, wz) >= 137.9
        if ok:
            for d in (-0.25, -0.06, 0.10, curb_w + 0.08, 0.5 * width, width, width + 0.25):
                if sc.is_asphalt(wx + nx * d, wz + nz * d):
                    ok = False
                    break
        valid.append(ok)

    runs, cur = [], []
    for i, v in enumerate(valid):
        if v:
            cur.append(stations[i])
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)

    def pt_xz(st, d):
        return st[0] + st[2] * d, st[1] + st[3] * d

    def emit_band(st0, st1, d0a, d0b, y0a, y0b, d1a, d1b, y1a, y1b, mat, force_up=False):
        p00 = pt_xz(st0, d0a); p01 = pt_xz(st0, d0b)
        p10 = pt_xz(st1, d1a); p11 = pt_xz(st1, d1b)
        l00 = sc.to_local(p00[0], y0a, p00[1])
        l01 = sc.to_local(p01[0], y0b, p01[1])
        l10 = sc.to_local(p10[0], y1a, p10[1])
        l11 = sc.to_local(p11[0], y1b, p11[1])
        m.add_quad_auto_uv(l00, l10, l11, l01, mat, uv_scale=0.9, force_up=force_up)

    for run in runs:
        raw_y = [sc.ground_y(st[0], st[1]) for st in run]
        sm_y = _smooth_series(raw_y, passes=10)
        yc = [max(r - 0.22, min(r + 0.22, sv)) for r, sv in zip(raw_y, sm_y)]
        for _ in range(40):
            bad = False
            for i in range(len(yc) - 1):
                d = yc[i + 1] - yc[i]
                if abs(d) > 0.028:
                    corr = (abs(d) - 0.028) * 0.5 * (1.0 if d > 0 else -1.0)
                    yc[i] += corr
                    yc[i + 1] -= corr
                    bad = True
            if not bad:
                break
        for i in range(len(run) - 1):
            st0, st1 = run[i], run[i + 1]
            y0, y1 = yc[i], yc[i + 1]
            p00 = pt_xz(st0, 0.0); p10 = pt_xz(st1, 0.0)
            l00 = sc.to_local(p00[0], y0 - skirt, p00[1])
            l01 = sc.to_local(p00[0], y0 + curb_h - bev, p00[1])
            l10 = sc.to_local(p10[0], y1 - skirt, p10[1])
            l11 = sc.to_local(p10[0], y1 + curb_h - bev, p10[1])
            m.add_quad_auto_uv(l00, l10, l11, l01, curb_mat, uv_scale=0.9)
            emit_band(st0, st1, 0.0, bev, y0 + curb_h - bev, y0 + curb_h, 0.0, bev, y1 + curb_h - bev, y1 + curb_h, curb_mat, force_up=True)
            emit_band(st0, st1, bev, curb_w, y0 + curb_h, y0 + curb_h, bev, curb_w, y1 + curb_h, y1 + curb_h, curb_mat, force_up=True)
            emit_band(st0, st1, curb_w, width, y0 + curb_h - 0.03, y0 + curb_h + 0.010, curb_w, width, y1 + curb_h - 0.03, y1 + curb_h + 0.010, paver, force_up=True)
            p0w = pt_xz(st0, width); p1w = pt_xz(st1, width)
            q00 = sc.to_local(p0w[0], y0 + curb_h + 0.010, p0w[1])
            q10 = sc.to_local(p1w[0], y1 + curb_h + 0.010, p1w[1])
            q01 = sc.to_local(p0w[0], y0 - skirt, p0w[1])
            q11 = sc.to_local(p1w[0], y1 - skirt, p1w[1])
            m.add_quad_auto_uv(q00, q10, q11, q01, paver, uv_scale=0.9)


def _place_lamp_row_safe(sc, pts, spacing=28.0, height=6.6, min_dedup_m=16.0, style="de_galv_led"):
    """Place mapkit add_lamp_row along a verified dry non-asphalt route."""
    try:
        n = sc.add_lamp_row(pts, spacing=spacing, style=style, min_dedup_m=min_dedup_m, height=height)
        return bool(n)
    except Exception as e:
        print(f"[{sc.name}] lamp row warn: {e}")
        return False


def _place_lamp_safe(sc, x, z, height=7.6):
    gy = sc.ground_y(x, z)
    if gy < 138.0:
        return False
    for dx, dz in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)):
        if sc.is_asphalt(x + dx, z + dz):
            return False
    try:
        n = sc.add_lamp_row([(x, z)], spacing=40.0, style="de_galv_led", min_dedup_m=12.0, height=height)
        return bool(n)
    except Exception as e:
        print(f"[{sc.name}] lamp warn ({x},{z}): {e}")
        return False


# ---------------------------------------------------------------------------
# Anchor-height alignment
# ---------------------------------------------------------------------------

def _align_anchor_height(sc):
    """Cycle 5: groundAnchor is registered as (anchor_x, anchor_z) so C++ engine and audit both
    place the GLB at fsb.hgt_at(anchor_x, anchor_z) == sc.anchor_y. Vertices built via
    scene.to_local / _world_to_local_w are already relative to sc.anchor_y, so NO shift is applied!"""
    print(f"[{sc.name}] anchor_xz=({sc.anchor_x:.1f},{sc.anchor_z:.1f}) anchor_y={sc.anchor_y:.2f} (no vertical shift)")
    return 0.0


# ---------------------------------------------------------------------------
# Sub-block construction
# ---------------------------------------------------------------------------

def _place_bench_flat(sc, rect, bld_infos, x0, z0, yaw_deg=0.0):
    spot = find_flat_spot(sc, rect, bld_infos, x0, z0, r=1.6, max_rel=0.12, search=20.0, pad_rect=2.2, pad_bld=2.0, min_gy=138.0)
    if spot is None:
        return False
    return add_prop_safe(furniture_de.add_german_park_bench, sc, spot, yaw=math.radians(yaw_deg), length=1.8)


def _place_planter_flat(sc, rect, bld_infos, x0, z0, yaw_deg=0.0):
    spot = find_flat_spot(sc, rect, bld_infos, x0, z0, r=1.2, max_rel=0.12, search=18.0, pad_rect=2.2, pad_bld=1.8, min_gy=138.0)
    if spot is None:
        return False
    return add_prop_safe(furniture_de.add_hex_concrete_planter, sc, spot, yaw=math.radians(yaw_deg), with_shrub=True)


def _inject_warm_emissive(glb_path, factors):
    """Post-compaction GLB tweak: add subtle emissiveFactor to named solid materials so shaded
    sandstone / golden timber pavilion walls read warm in midday engine lighting (engine scales
    static emissive to 10% in daylight and full glow at dusk)."""
    try:
        raw = open(glb_path, "rb").read()
        magic, ver, length = struct.unpack("<III", raw[:12])
        if magic != 0x46546C67:
            return False
        off = 12
        chunks = []
        while off < length:
            clen, ctype = struct.unpack("<II", raw[off:off + 8])
            chunks.append((ctype, raw[off + 8:off + 8 + clen]))
            off += 8 + clen
        if not chunks or chunks[0][0] != 0x4E4F534A:
            return False
        j = json.loads(chunks[0][1].decode("utf-8"))
        changed = 0
        for mat in j.get("materials", []) or []:
            nm = str(mat.get("name", ""))
            if nm in factors:
                mat["emissiveFactor"] = [float(v) for v in factors[nm]]
                changed += 1
        if changed == 0:
            return False
        jb = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        pad = (4 - (len(jb) % 4)) % 4
        jb += b" " * pad
        bin_chunk = chunks[1][1] if len(chunks) > 1 else b""
        bin_type = chunks[1][0] if len(chunks) > 1 else 0x004E4942
        total = 12 + 8 + len(jb) + (8 + len(bin_chunk) if bin_chunk else 0)
        out = bytearray()
        out += struct.pack("<III", 0x46546C67, 2, total)
        out += struct.pack("<II", len(jb), 0x4E4F534A) + jb
        if bin_chunk:
            out += struct.pack("<II", len(bin_chunk), bin_type) + bin_chunk
        with open(glb_path, "wb") as fh:
            fh.write(out)
        return True
    except Exception as e:
        print(f"[inject_warm_emissive] warn: {e}")
        return False


WARM_EMISSIVE_FACTORS = {
    "KS026DoorGlowGlass": (1.52, 1.02, 0.14),
    "KS026TentSlatGold": (2.20, 1.56, 0.24),
    "KS026TentWarm": (2.30, 1.66, 0.26),
    "KS026TentYellow": (2.20, 1.58, 0.18),
    "KS026SandstoneAshlar": (1.34, 0.82, 0.34),
    "KS026SandstoneAshlarDark": (0.98, 0.58, 0.22),
    "KS026Sandstone": (0.74, 0.46, 0.17),
    "KS026VaultReveal": (0.78, 0.50, 0.20),
    "KS026TabletStone": (0.72, 0.48, 0.20),
    "SandstoneBuffDE": (0.26, 0.18, 0.09),
}


def build_block(eid, ename, anchor_xz, rect, raw_bld_list, gt, rng, tri_budget, extra_fn=None, prop_fn=None):
    tiles = gt["sector"].get("tiles", [[413, 386], [414, 386]])
    sector_bbox = [float(v) for v in gt["bbox"]]
    sc = MapScene(name=eid, tiles=tiles, anchor_xz=anchor_xz, radius=235.0)
    register_mats(sc)

    # Deduplicate overlapping/co-located LoD2 parts (same centroid within 4.0m -> keep highest area*height)
    bld_list = []
    kept_c = []
    for bld in raw_bld_list:
        poly = bld.get("polygon_world") or bld.get("hull_world") or []
        if not poly:
            continue
        bid_ = str(bld.get("id", ""))
        if any(bid_.endswith(k) for k in DROP_DUPLICATE_IDS):
            continue
        cx, cz = float(bld["cx"]), float(bld["cz"])
        if any(math.hypot(cx - kc[0], cz - kc[1]) < 4.0 for kc in kept_c):
            continue
        kept_c.append((cx, cz))
        bld_list.append(bld)

    bld_infos = []
    for idx, bld in enumerate(bld_list):
        if sc.mesh.triangle_count() >= tri_budget:
            print(f"[{eid}] tri_budget reached ({sc.mesh.triangle_count()})")
            break
        bh = build_fast_lod2_building(sc, bld, idx, eid, sector_bbox)
        if bh is not None:
            poly = bh.footprint.tolist() if hasattr(bh.footprint, "tolist") else [tuple(p) for p in bh.footprint]
            xs = [float(p[0]) for p in poly]; zs = [float(p[1]) for p in poly]
            bld_infos.append({"poly": poly, "x0": min(xs), "x1": max(xs), "z0": min(zs), "z1": max(zs)})
    if extra_fn is not None:
        extra_fn(sc, bld_infos)
    if prop_fn is not None:
        prop_fn(sc, gt, rng, bld_infos)

    _align_anchor_height(sc)

    glb_path = os.path.join(OUT_DIR, f"{eid}.glb")
    manifest_path = os.path.join(SDIR, "build", f"{eid}_manifest.json")
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
    if ok and os.path.exists(glb_path):
        n_inj = _inject_warm_emissive(glb_path, WARM_EMISSIVE_FACTORS)
        if n_inj:
            print(f"[{eid}] injected warm emissiveFactor on paved/tent mats")
    size_mib = os.path.getsize(glb_path) / (1024 * 1024) if os.path.exists(glb_path) else 0.0
    print(f"[{eid}] ok={ok} size={size_mib:.2f}MiB tris={sc.mesh.triangle_count()} bld={len(bld_infos)}/{len(bld_list)} "
          f"trees={len(rep.get('tree_instances', []))} lamps={len(rep.get('lamp_positions', []))}")
    if not ok:
        print(f"  ISSUES: {json.dumps(rep.get('hard_gates') or rep, default=str)[:1100]}")
    return {"scene": sc, "id": eid, "name": ename, "glb": glb_path, "report": rep}


def main():
    rng = random.Random(2603)
    PLACED_TREES.clear()
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]

    def valid_house(b):
        bid = str(b.get("id", ""))
        if any(bid.endswith(k) for k in DROP_DUPLICATE_IDS):
            return False
        area = float(b.get("area_m2") or 0.0)
        if area < 15.0:
            return False
        raw = b.get("polygon_world") or []
        if len(raw) > 26 and area < 40.0:
            return False
        return True

    bld_a, bld_b, bld_c1, bld_c2, bld_d = [], [], [], [], []
    for b in buildings:
        if not valid_house(b):
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if cz < -6770.0:
            (bld_a if cx < 7170.0 else bld_b).append(b)
        else:
            if cx >= 7170.0:
                bld_d.append(b)
            elif cz >= -6646.0:
                bld_c2.append(b)
            else:
                bld_c1.append(b)

    for lst in (bld_a, bld_b, bld_c1, bld_c2, bld_d):
        lst.sort(key=lambda b: (0 if (b.get("area_m2") or 0) > 500 else 1,
                                0 if b.get("name") or b.get("shop_name") else 1,
                                -(float(b.get("height_m") or 0) * float(b.get("area_m2") or 0))))
    print(f"Partition: A={len(bld_a)} B={len(bld_b)} C1={len(bld_c1)} C2={len(bld_c2)} D={len(bld_d)}")

    # ---------------- Block A: NW Fuchsbau / West terrace & palace ----------------
    rect_a = (6900.0, 7170.0, -6910.0, -6770.0)

    def extra_a(sc, bld_infos):
        # Dry upper-terrace embankment retaining walls & stone stairs
        _add_embankment_wall(sc, [(7048, -6808), (7058, -6802), (7070, -6806), (7078, -6820)], height_top=0.75, thickness=0.65)
        _add_embankment_wall(sc, [(7088, -6720), (7092, -6735), (7096, -6750)], height_top=0.80, thickness=0.75)
        _add_staircase(sc, 7042, -6792, yaw_deg=105.0, width=2.4, steps=11, rise=0.25, run=0.45)
        _add_staircase(sc, 7052, -6808, yaw_deg=95.0, width=2.2, steps=11, rise=0.25, run=0.45)
        # Palace terrace balustrade along southeast garden edge
        for bx in (7028.0, 7036.0, 7044.0, 7052.0, 7060.0, 7068.0, 7076.0):
            pgy = sc.ground_y(bx, -6788.0)
            if pgy > 148.0 and not sc.is_asphalt(bx, -6788.0):
                add_oriented_bar(sc, bx, pgy + 0.45, -6788.0, 0.0, 0.38, 0.38, 0.95, "SandstoneBuffDE")
        # Verified anti-wave granite curb ribbons along west terrace roads
        _add_curb_safe(sc, [(6985, -6882), (7019, -6905)])
        _add_curb_safe(sc, [(7101, -6841), (7111, -6847), (7115, -6859)])

    def props_a(sc, gt_, rng_, bld_infos):
        for bx, bz, byaw in [(7028, -6808, 90.0), (7034, -6786, 90.0), (7052, -6805, 180.0), (7015, -6800, 45.0), (7082, -6812, 210.0)]:
            _place_bench_flat(sc, rect_a, bld_infos, bx, bz, byaw)
        for bx, bz in [(7012, -6795), (7020, -6798), (7028, -6801), (7040, -6806)]:
            if flat_clear(sc, bx, bz, 0.6, 0.25, min_gy=148.0) and clear_of_buildings(bx, bz, bld_infos, 1.5):
                add_prop_safe(furniture_de.add_stvo_bollard, sc, (bx, bz), yaw=0.0, style="drop_post")
        for px, pz in [(7008, -6805), (7022, -6810), (7040, -6815)]:
            _place_planter_flat(sc, rect_a, bld_infos, px, pz)
        for px, pz in [(6904.5, -6751.8)]:
            spot = find_flat_spot(sc, rect_a, bld_infos, px, pz, r=1.0, max_rel=0.20, search=18.0, pad_rect=2.0, pad_bld=1.8, min_gy=137.8)
            if spot:
                add_prop_safe(furniture_de.add_nvv_stop_pylon, sc, spot, yaw=math.pi * 0.5)
        for hp, seed in [([(7025, -6815), (7040, -6810), (7055, -6802)], 61), ([(7010, -6792), (7028, -6796)], 62)]:
            if all(flat_clear(sc, x, z, 1.5, 0.45, min_gy=148.0) and clear_of_buildings(x, z, bld_infos, 1.8) for x, z in hp):
                add_prop_safe(sc.add_hedge, hp, height=1.15, width=0.85, style="privet_trimmed", seed=seed)
        for lx, lz in [(7024, -6790), (7055, -6808), (7074, -6838), (7008, -6782)]:
            _place_lamp_safe(sc, lx, lz, height=6.8)
        _place_lamp_row_safe(sc, [(6985, -6882), (7019, -6905)], spacing=26.0, height=7.2, min_dedup_m=15.0)
        # West bank trees (park canopy + riverbank line) — dry and >=7.4m separated
        tcnt = 0
        for tx in range(6915, 7055, 14):
            for tz in range(-6885, -6775, 14):
                if tcnt >= 20:
                    break
                px, pz = tx + rng_.uniform(-3, 3), tz + rng_.uniform(-3, 3)
                if in_rect(px, pz, rect_a, 4.0) and clear_of_buildings(px, pz, bld_infos, 3.5):
                    if add_tree_safe(sc, (px, pz), rng_.choice(["linden", "linden", "oak"]), rng_.uniform(0.85, 1.12), min_gy=147.5):
                        tcnt += 1
        for tz in range(-6825, -6775, 12):
            if tcnt >= 26:
                break
            tx = 7050 + rng_.uniform(-4, 4)
            if in_rect(tx, tz, rect_a, 4.0) and clear_of_buildings(tx, tz, bld_infos, 3.5):
                if add_tree_safe(sc, (tx, tz), rng_.choice(["linden", "oak", "birch"]), rng_.uniform(0.85, 1.08), min_gy=147.5):
                    tcnt += 1
        # Cycle 4: dense west-bank / palace-terrace canopy (water-guarded, >=7.2 m spaced)
        for tx, tz, sp in [
            (7020, -6902, "linden"), (7036, -6898, "oak"), (7052, -6902, "linden"),
            (7010, -6888, "oak"), (7026, -6888, "linden"), (7042, -6888, "oak"), (7058, -6888, "linden"),
            (7020, -6864, "linden"), (7036, -6864, "oak"), (7052, -6864, "linden"),
            (7008, -6820, "oak"), (6994, -6824, "linden"), (6978, -6828, "oak"),
            (7024, -6778, "linden"), (7040, -6778, "oak"), (7046, -6898, "linden"),
            (6990, -6858, "oak"), (7052, -6782, "linden"),
            (7100, -6814, "linden"), (7108, -6814, "oak"), (7100, -6822, "linden"), (7108, -6822, "oak"),
        ]:
            if in_rect(tx, tz, rect_a, 4.0) and clear_of_buildings(tx, tz, bld_infos, 2.6):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.82, 1.02), min_gy=147.0, min_sep=7.2):
                    tcnt += 1

    spec_a = build_block(
        "ks026_a_fuchsbau_ufer", "KS-026 Fuchsbau & Fulda Riverbank West",
        (7035.0, -6840.0), rect_a, bld_a, gt, rng, tri_budget=16500, extra_fn=extra_a, prop_fn=props_a,
    )

    # ---------------- Block B: NE Fulda / Die Schlagd + Rondell Biergarten ----------------
    rect_b = (7170.0, 7250.0, -6910.0, -6770.0)

    def extra_b(sc, bld_infos):
        _add_embankment_wall(sc, [(7155, -6867.5), (7160, -6865), (7162, -6860), (7160, -6855), (7154, -6854)],
                             height_top=0.55, thickness=0.55)
        _add_biergarten_rondell(sc, cx=7155.0, cz=-6861.5, radius=4.5)
        _safe_curb_and_walk(sc, [(7150, -6874), (7154, -6866), (7155, -6858), (7152, -6850)], width=1.6, paver="cobble_blue_de", walk_side=1)
        # Bespoke Fulda passenger ship moored on live Sierra water along Schlagd shore
        # (moved downstream per Cycle 5: center 7200,-6886, yaw -42deg, all hull pts in COVER_WATER=17
        #  with gangway, mooring lines & shore bollards on dry quay 7193..7200,-6892..-6886)
        _add_fulda_ship(sc, cx=7200.0, cz=-6886.0, length=17.2, beam=4.4, yaw_deg=-42.0)

    def props_b(sc, gt_, rng_, bld_infos):
        for bx, bz, byaw in [(7148, -6858, 250.0), (7161, -6868, 50.0), (7156, -6851, 180.0), (7240, -6818, 270.0)]:
            _place_bench_flat(sc, rect_b, bld_infos, bx, bz, byaw)
        for bx, bz in [(7150, -6864), (7158, -6855), (7241, -6828)]:
            if flat_clear(sc, bx, bz, 0.6, 0.25, min_gy=138.5) and clear_of_buildings(bx, bz, bld_infos, 1.5):
                add_prop_safe(furniture_de.add_stvo_bollard, sc, (bx, bz), yaw=0.0, style="drop_post")
        for px, pz in [(7149, -6867), (7160, -6858)]:
            _place_planter_flat(sc, rect_b, bld_infos, px, pz)
        for lx, lz in [(7152, -6868), (7160, -6858), (7242, -6822)]:
            _place_lamp_safe(sc, lx, lz, height=6.4)
        # Hilltop & dry SE tree avenue around Rondell + verified SE park trees
        tcnt = 0
        for i in range(8):
            if tcnt >= 5:
                break
            ang = math.radians(i * 45 + 10)
            tx, tz = 7155.0 + math.cos(ang) * 8.6, -6861.5 + math.sin(ang) * 8.6
            if in_rect(tx, tz, rect_b, 4.0) and clear_of_buildings(tx, tz, bld_infos, 3.0):
                if add_tree_safe(sc, (tx, tz), "linden", rng_.uniform(0.85, 1.05), min_gy=140.0):
                    tcnt += 1
        for tx, tz, sp in [(7216, -6806, "linden"), (7228, -6798, "oak"), (7220, -6784, "linden"),
                           (7240, -6782, "linden"), (7210, -6776, "birch"), (7240, -6810, "linden")]:
            if in_rect(tx, tz, rect_b, 4.0) and clear_of_buildings(tx, tz, bld_infos, 3.0):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.88, 1.06), min_gy=139.0, min_sep=6.8):
                    tcnt += 1
        for tx, tz, sp in [(7210, -6790, "linden"), (7218, -6798, "oak"), (7218, -6806, "linden"),
                           (7226, -6790, "oak"), (7226, -6806, "linden"), (7234, -6790, "linden"),
                           (7226, -6814, "birch"), (7242, -6790, "oak")]:
            if in_rect(tx, tz, rect_b, 4.0) and clear_of_buildings(tx, tz, bld_infos, 2.6):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.86, 1.04), min_gy=139.0, min_sep=7.2):
                    tcnt += 1

    spec_b = build_block(
        "ks026_b_fulda_schlagd", "KS-026 Fulda Riverfront & Die Schlagd",
        (7195.0, -6865.0), rect_b, bld_b, gt, rng, tri_budget=15500, extra_fn=extra_b, prop_fn=props_b,
    )

    # ---------------- Block C1: Drahtbruecke, Kulturzelt Biergarten & north west-bank promenade ----------------
    rect_c1 = (6900.0, 7170.0, -6770.0, -6646.0)

    def extra_c1(sc, bld_infos):
        # 1) Rebuilt monumental warm brown-sandstone open-arch Drahtbruecke along exact OSM axis
        _build_drahtbruecke(sc)
        # 2) Wide terrain-hugging compacted-gravel Biergarten terrace + upgraded Kulturzelt pavilion
        _add_gravel_terrace(sc, cx=7072.0, cz=-6710.5, x0=7056.5, x1=7086.5, z0=-6727.0, z1=-6694.0)
        _add_kulturzelt(sc, cx=7072.6, cz=-6702.6, length=10.4, width=6.4)
        # 3) Biergarten parasols strictly on FLANKS (x <= 7063.8 or x >= 7080.0) so center
        #    commons_01 sightline to Kulturzelt portal & curved tent peak is 100% unobstructed!
        for tx, tz, yaw, pmat in [
            # West flank (x <= 7063.8)
            (7059.5, -6715.0, 15, "KS026ParasolGreen"),
            (7063.2, -6709.5, 80, "KS026ParasolRed"),
            (7059.0, -6708.5, 95, "KS026TentYellow"),
            (7063.8, -6703.5, 85, "KS026TentYellow"),
            (7060.0, -6700.5, 100, "KS026ParasolRed"),
            (7063.2, -6696.5, 75, "KS026ParasolGreen"),
            # East flank (x >= 7080.0)
            (7081.5, -6714.5, -10, "KS026TentYellow"),
            (7081.0, -6709.0, 90, "KS026ParasolRed"),
            (7084.5, -6709.5, 85, "KS026ParasolGreen"),
            (7080.0, -6703.5, 90, "KS026TentYellow"),
            (7084.0, -6703.0, 95, "KS026ParasolRed"),
            (7081.0, -6697.0, 80, "KS026ParasolGreen"),
            (7084.2, -6697.5, 85, "KS026TentYellow"),
        ]:
            if not sc.is_asphalt(tx, tz) and sc.ground_y(tx, tz) > 138.8:
                _add_biergarten_set(sc, tx, tz, yaw_deg=yaw, parasol_mat=pmat)
        # 4) Clustered low wooden Biergarten tables & chairs in foreground (no parasols -> clear view to tent!)
        for tx, tz, yaw in [
            (7068.2, -6713.8, 12), (7073.6, -6713.2, -8), (7077.2, -6711.2, 82),
            (7067.6, -6710.6, 92), (7064.6, -6718.2, 5), (7080.4, -6718.6, -6),
        ]:
            if not sc.is_asphalt(tx, tz) and sc.ground_y(tx, tz) > 138.8:
                _add_picnic_table(sc, tx, tz, yaw_deg=yaw, length=1.55, width=0.62)
        # 5) Low dry riverbank embankment walls along verified dry crest (Cycle 7: 0.8 m clear of water cells)
        _add_embankment_wall(sc, [(7096.8, -6742), (7096.2, -6736), (7095.8, -6730), (7095.6, -6722), (7094.2, -6714),
                                  (7093.2, -6706), (7092.2, -6698), (7090.2, -6690), (7088.4, -6682), (7086.8, -6674),
                                  (7085.0, -6666), (7084.2, -6658), (7084.2, -6650), (7082.6, -6643)],
                             height_top=0.56, thickness=0.64)
        _add_embankment_wall(sc, [(7184.6, -6746), (7181.2, -6740), (7177.2, -6730), (7173.2, -6720), (7170.8, -6710),
                                  (7168.8, -6700), (7168.4, -6690), (7164.8, -6680), (7162.8, -6670), (7160.8, -6660),
                                  (7158.8, -6650), (7158.2, -6643)],
                             height_top=0.56, thickness=0.64)
        _add_embankment_wall(sc, [(7081.0, -6649), (7080.2, -6642), (7078.8, -6634)], height_top=0.42, thickness=0.68)
        _add_staircase(sc, 7088, -6712, yaw_deg=200.0, width=2.0, steps=7, rise=0.22, run=0.42)
        _add_staircase(sc, 7166, -6684, yaw_deg=20.0, width=2.0, steps=7, rise=0.22, run=0.42)
        _add_staircase(sc, 7095.9, -6738, yaw_deg=180.0, width=2.0, steps=5, rise=0.18, run=0.40)
        _add_staircase(sc, 7182.8, -6736, yaw_deg=0.0, width=2.0, steps=5, rise=0.18, run=0.40)
        # 6) Cast-iron promenade railings with tighter 0.40 m picket spacing (auto-gap at bridge & stairs)
        RAIL_W = [(7098.4, -6752), (7096.4, -6746), (7095.4, -6740), (7094.4, -6734), (7093.4, -6728),
                  (7090.4, -6722), (7089.4, -6716), (7089.4, -6710), (7088.4, -6704), (7087.4, -6698),
                  (7086.4, -6692), (7085.4, -6686), (7084.4, -6680), (7082.4, -6674), (7081.4, -6668),
                  (7080.4, -6662), (7079.4, -6656), (7079.4, -6650), (7078.8, -6646)]
        RAIL_E = [(7189.6, -6752), (7185.6, -6746), (7184.6, -6740), (7181.6, -6734), (7179.6, -6728),
                  (7178.6, -6722), (7176.6, -6716), (7175.6, -6710), (7171.6, -6704), (7169.6, -6698),
                  (7169.6, -6692), (7168.6, -6686), (7165.6, -6680), (7165.6, -6674), (7165.6, -6668),
                  (7164.6, -6662), (7162.6, -6656), (7160.6, -6650), (7160.6, -6646)]
        _add_promenade_railing(sc, RAIL_W, gap_stairs=[(7088, -6712), (7095.9, -6738)], pk_spacing=0.48)
        _add_promenade_railing(sc, RAIL_E, gap_stairs=[(7166, -6684), (7182.8, -6736)], pk_spacing=0.48)
        # 7) Heritage benches & mooring bollards (north section)
        for bxx, bzz, byaw in [(7078, -6744, 10.0), (7078, -6724, 5.0), (7074, -6664, 190.0), (7072, -6648, 185.0)]:
            _add_riverside_bench(sc, bxx, bzz, yaw_deg=byaw)
        for qx, qz in [(7099, -6742), (7093, -6716), (7089, -6688), (7083, -6656), (7166, -6688), (7158, -6646)]:
            _add_mooring_bollard(sc, qx, qz)
        # Cycle 7 bank detail: cast-iron mooring bollards along dry waterline crest
        for qx, qz in [(7092.2, -6704), (7087.0, -6684), (7082.4, -6654)]:
            if not is_water_xz(qx, qz, 0.4):
                _add_mooring_bollard(sc, qx, qz)
        # 8) Promenade granite curbs + cobble sidewalks (rerouted around gravel terrace & tent footprint)
        _safe_curb_and_walk(sc, [(7066, -6750), (7070, -6736), (7073, -6726), (7073.0, -6716), (7072.6, -6708.0)],
                            width=1.6, paver="cobble_cool_de", walk_side=1)
        _safe_curb_and_walk(sc, [(7076.5, -6706.0), (7080.5, -6703.5), (7082.2, -6696.0), (7082.4, -6688.0), (7079.8, -6680.6)],
                            width=1.6, paver="cobble_cool_de", walk_side=-1)
        _safe_curb_and_walk(sc, [(7175, -6668), (7178, -6682), (7181, -6696), (7184, -6710), (7187, -6724), (7190, -6740)],
                            width=1.8, paver="cobble_blue_de", walk_side=1)
        # Drahtbruecke west approach: the fanned cobble apron directly receives the OSM footpath
        # (no stray curb ribbon crossing the bridge deck; subtle stone edge kerb along north flank only)
        _safe_curb_and_walk(sc, [(7059.7, -6689.2), (7063.0, -6688.3), (7066.3, -6687.4), (7069.4, -6687.1)],
                            width=1.4, paver="cobble_cool_de", walk_side=1)
        _add_curb_safe(sc, [(7066, -6650), (7068, -6646)])

    def props_c1(sc, gt_, rng_, bld_infos):
        for bx, bz, byaw in [(7062, -6722, 140.0), (7055, -6658, 90.0), (7090, -6674, 180.0), (7052, -6718, 90.0)]:
            if flat_clear(sc, bx, bz, 1.1, 0.16, min_gy=137.8) and clear_of_buildings(bx, bz, bld_infos, 1.5) and not is_water_xz(bx, bz, 0.8):
                _add_riverside_bench(sc, bx, bz, yaw_deg=byaw)
        for bx, bz in [(7058, -6688), (7076, -6688), (7080, -6672)]:
            if flat_clear(sc, bx, bz, 0.6, 0.25, min_gy=138.5) and clear_of_buildings(bx, bz, bld_infos, 1.5):
                add_prop_safe(furniture_de.add_stvo_bollard, sc, (bx, bz), yaw=0.0, style="drop_post")
        for px, pz in [(7062, -6692), (7080, -6692)]:
            _place_planter_flat(sc, rect_c1, bld_infos, px, pz)
        _place_lamp_row_safe(sc, [(7066, -6750), (7070, -6736), (7073, -6726), (7073.0, -6716)],
                             spacing=26.0, height=6.6, min_dedup_m=15.0)
        _place_lamp_row_safe(sc, [(7175, -6668), (7178, -6682), (7181, -6696), (7184, -6710), (7187, -6724), (7190, -6740)],
                             spacing=24.0, height=6.4, min_dedup_m=14.0)
        # StVO signs: blue shared pedestrian/cycle sign at west bridge apron + east approach
        for sx, sz, syaw, code in [(7074.0, -6684.0, 100.0, "Z286"), (7166.5, -6659.5, 95.0, "Z286"),
                                   (7176.0, -6653.5, 280.0, "Z286"), (7066.0, -6638.0, 0.0, "Z205")]:
            if not sc.is_asphalt(sx, sz):
                add_prop_safe(sc.add_stvo_sign, (sx, sz), yaw=syaw, code=code, height=2.2)
        for hp, seed in [([(7052, -6666), (7058, -6668), (7064, -6672)], 81), ([(7088, -6748), (7105, -6746), (7122, -6744)], 82)]:
            if all(flat_clear(sc, x, z, 2.0, 0.5, min_gy=138.2) and clear_of_buildings(x, z, bld_infos, 2.0) for x, z in hp):
                add_prop_safe(sc.add_hedge, hp, height=1.15, width=0.85, style="privet_trimmed", seed=seed)
        # North riverbank & Karlsaue terrace trees (dry, >=7.2 m separated)
        tcnt = 0
        for tx, tz in [(7056, -6746), (7052, -6730), (7051, -6714), (7052, -6698),
                       (7048, -6668), (7052, -6652),
                       (7176, -6738), (7180, -6722), (7184, -6706), (7188, -6690), (7192, -6674),
                       (7060, -6738), (7074, -6738), (7068, -6668), (7072, -6634), (7044, -6680),
                       (7036, -6706), (7030, -6722), (7040, -6722), (7044, -6696), (7034, -6682),
                       (7028, -6688), (7068, -6730), (7060, -6730), (7076, -6730), (7084, -6730),
                       (7068, -6746), (7084, -6738), (7004, -6760), (7056, -6658)]:
            if in_rect(tx, tz, rect_c1, 3.0) and clear_of_buildings(tx, tz, bld_infos, 2.6):
                if add_tree_safe(sc, (tx, tz), rng_.choice(["linden", "oak", "linden"]), rng_.uniform(0.90, 1.12), min_gy=137.8, min_sep=7.2):
                    tcnt += 1

    spec_c1 = build_block(
        "ks026_c1_draht_kulturzelt", "KS-026 Drahtbruecke, Kulturzelt & Biergarten",
        (7070.0, -6675.0), rect_c1, bld_c1, gt, rng, tri_budget=20000, extra_fn=extra_c1, prop_fn=props_c1,
    )

    # ---------------- Block C2: Karlsaue South park, embankment & grandstand ----------------
    rect_c2 = (6900.0, 7170.0, -6646.0, -6520.0)

    def extra_c2(sc, bld_infos):
        # South dry riverbank embankment walls continuing to z=-6528
        _add_embankment_wall(sc, [(7079, -6646), (7077.4, -6638), (7075, -6624), (7073, -6610), (7071, -6596), (7069, -6582),
                                  (7067, -6568), (7065, -6554), (7063, -6540), (7061, -6528)],
                             height_top=0.50, thickness=0.62)
        _add_embankment_wall(sc, [(7158, -6646), (7155, -6625), (7156, -6612), (7158, -6598), (7160, -6584), (7161, -6568),
                                  (7161, -6552), (7160, -6538), (7159, -6528)],
                             height_top=0.50, thickness=0.62)
        RAIL_W_S = [(7078.8, -6646), (7077.4, -6638), (7077.4, -6630), (7076.4, -6622), (7074.4, -6610), (7072.4, -6596),
                    (7070.4, -6582), (7068.4, -6568), (7066.4, -6554), (7064.4, -6540), (7062.4, -6528)]
        RAIL_E_S = [(7160.6, -6646), (7160.6, -6638), (7160.6, -6630), (7161.6, -6620), (7163.6, -6608), (7164.6, -6594),
                    (7165.6, -6580), (7165.6, -6564), (7165.6, -6548), (7164.6, -6534)]
        _add_promenade_railing(sc, RAIL_W_S, pk_spacing=0.40)
        _add_promenade_railing(sc, RAIL_E_S, pk_spacing=0.40)
        # South promenade curb ribbons
        _add_curb_safe(sc, [(7047, -6520), (7059, -6601)])
        _add_curb_safe(sc, [(7059, -6601), (7066, -6646)])
        # South Karlsaue riverside benches
        for bxx, bzz, byaw in [(7073, -6598, 190.0), (7070, -6576, 185.0), (7165, -6592, 170.0), (7166, -6566, 175.0)]:
            _add_riverside_bench(sc, bxx, bzz, yaw_deg=byaw)

    def props_c2(sc, gt_, rng_, bld_infos):
        for bx, bz, byaw in [(7054, -6616, 90.0), (7075, -6544, 180.0), (7168, -6540, 180.0)]:
            if flat_clear(sc, bx, bz, 1.1, 0.16, min_gy=137.8) and clear_of_buildings(bx, bz, bld_infos, 1.5) and not is_water_xz(bx, bz, 0.8):
                _add_riverside_bench(sc, bx, bz, yaw_deg=byaw)
        _place_lamp_row_safe(sc, [(7058, -6644), (7062, -6628), (7060, -6610)], spacing=24.0, height=6.6, min_dedup_m=14.0)
        _place_lamp_row_safe(sc, [(7166, -6636), (7170, -6612), (7174, -6586)], spacing=24.0, height=6.4, min_dedup_m=14.0)
        # Karlsaue south park canopy (~28 native trees, strictly dry / off water via add_tree_safe)
        tcnt = 0
        for tx in range(6925, 7075, 14):
            for tz in range(-6635, -6530, 14):
                if tcnt >= 26:
                    break
                px, pz = tx + rng_.uniform(-3, 3), tz + rng_.uniform(-3, 3)
                if in_rect(px, pz, rect_c2, 4.0) and clear_of_buildings(px, pz, bld_infos, 3.5):
                    if add_tree_safe(sc, (px, pz), rng_.choice(["linden", "oak", "oak", "linden"]), rng_.uniform(0.95, 1.18), min_gy=137.8, min_sep=7.4):
                        tcnt += 1
        for tx, tz, sp in [
            (7070, -6588, "linden"), (7064, -6574, "oak"), (7066, -6554, "linden"),
            (7058, -6566, "oak"), (7046, -6620, "oak"), (7040, -6606, "linden"),
            (7020, -6598, "linden"), (7010, -6578, "oak"), (7000, -6562, "linden"),
            (6990, -6600, "oak"), (6980, -6574, "linden"), (6970, -6554, "oak"),
            (6960, -6610, "linden"), (6950, -6586, "oak"), (6940, -6566, "linden"),
            (6934, -6620, "oak"), (6976, -6628, "linden"), (7004, -6630, "oak"),
            (7030, -6632, "linden"), (7046, -6634, "oak"),
            (7160, -6638, "linden"), (7156, -6618, "oak"), (7158, -6594, "linden"),
            (7154, -6568, "oak"), (7150, -6544, "linden"), (7138, -6576, "oak"),
            (7124, -6560, "linden"), (7082, -6628, "oak"), (7092, -6596, "linden"), (7112, -6582, "oak"),
        ]:
            if in_rect(tx, tz, rect_c2, 3.5) and clear_of_buildings(tx, tz, bld_infos, 2.6):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.88, 1.12), min_gy=137.8, min_sep=7.2):
                    tcnt += 1
        print(f"[ks026_c2_karlsaue_south] trees={tcnt}")

    spec_c2 = build_block(
        "ks026_c2_karlsaue_south", "KS-026 Karlsaue South Park & Embankment",
        (7035.0, -6585.0), rect_c2, bld_c2, gt, rng, tri_budget=12000, extra_fn=extra_c2, prop_fn=props_c2,
    )

    # ---------------- Block D: SE Sternstrasse / Bluetcherstrasse / Kurbad Jungborn ----------------
    rect_d = (7170.0, 7250.0, -6770.0, -6520.0)

    def extra_d(sc, bld_infos):
        _safe_curb_and_walk(sc, [(7200, -6640), (7208, -6634), (7218, -6627), (7228, -6620)], width=1.8, paver="concrete_block_de", walk_side=1)
        _safe_curb_and_walk(sc, [(7228, -6682), (7228, -6696), (7229, -6710)], width=1.8, paver="concrete_block_de", walk_side=1)
        # Verified anti-wave granite curb ribbons along SE streets
        _add_curb_safe(sc, [(7236, -6584), (7237, -6520)])
        _add_curb_safe(sc, [(7229, -6615), (7230, -6584)])
        _add_curb_safe(sc, [(7194, -6644), (7235, -6610)])
        _add_curb_safe(sc, [(7213, -6676), (7196, -6650)])
        # Cycle 4: heritage cast-iron/timber promenade benches on east bank
        for bxx, bzz, byaw in [(7186, -6728, 185.0), (7178, -6696, 175.0), (7174, -6682, 170.0)]:
            _add_riverside_bench(sc, bxx, bzz, yaw_deg=byaw)
        # Cycle 4: heritage cast-iron mooring bollards on east bank waterline
        for qx, qz in [(7181, -6742), (7172, -6716)]:
            _add_mooring_bollard(sc, qx, qz)

    def props_d(sc, gt_, rng_, bld_infos):
        for bx, bz, byaw in [(7224, -6684, 340.0), (7228, -6702, 340.0), (7215, -6544, 180.0), (7216, -6626, 340.0)]:
            _place_bench_flat(sc, rect_d, bld_infos, bx, bz, byaw)
        for bx, bz in [(7228, -6678), (7220, -6538), (7212, -6638)]:
            if flat_clear(sc, bx, bz, 0.6, 0.25, min_gy=138.0) and clear_of_buildings(bx, bz, bld_infos, 1.5):
                add_prop_safe(furniture_de.add_stvo_bollard, sc, (bx, bz), yaw=0.0, style="drop_post")
        for px, pz in [(7224, -6698), (7226, -6542)]:
            _place_planter_flat(sc, rect_d, bld_infos, px, pz)
        for lx, lz in [(7227, -6682), (7225, -6708), (7220, -6535), (7214, -6614)]:
            _place_lamp_safe(sc, lx, lz, height=7.2)
        _place_lamp_row_safe(sc, [(7194, -6644), (7235, -6610)], spacing=22.0, height=7.2, min_dedup_m=14.0)
        _place_lamp_row_safe(sc, [(7236, -6584), (7237, -6520)], spacing=24.0, height=7.2, min_dedup_m=14.0)
        spot = find_flat_spot(sc, rect_d, bld_infos, 7226.0, -6678.0, r=1.0, max_rel=0.14, search=14.0, pad_rect=2.0, pad_bld=1.8, min_gy=138.0)
        if spot:
            add_prop_safe(furniture_de.add_deutsche_post_box, sc, spot, yaw=0.0)
        if not sc.is_asphalt(7203.0, -6637.0):
            add_prop_safe(sc.add_stvo_sign, (7203.0, -6637.0), yaw=260.0, code="Z205", height=2.2)
        # Verified dry SE tree spots
        tcnt = 0
        for tx, tz, sp in [(7199, -6755, "linden"), (7207, -6747, "linden"), (7215, -6739, "oak"),
                           (7223, -6731, "linden"), (7191, -6731, "linden"), (7207, -6715, "birch"),
                           (7231, -6699, "linden"), (7190, -6674, "linden")]:
            if in_rect(tx, tz, rect_d, 3.5) and clear_of_buildings(tx, tz, bld_infos, 3.0):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.85, 1.05), min_gy=138.0, min_sep=7.2):
                    tcnt += 1
        for tx, tz, sp in [
            (7188, -6740, "linden"), (7188, -6636, "oak"), (7178, -6624, "linden"),
            (7222, -6672, "oak"), (7236, -6666, "linden"), (7242, -6722, "oak"),
            (7244, -6688, "linden"), (7200, -6742, "oak"), (7196, -6696, "linden"),
            (7238, -6732, "linden"), (7212, -6552, "oak"), (7178, -6722, "linden"),
            (7178, -6690, "oak"), (7178, -6658, "linden"), (7186, -6650, "oak"),
            (7186, -6626, "linden"), (7218, -6666, "oak"),
        ]:
            if in_rect(tx, tz, rect_d, 3.5) and clear_of_buildings(tx, tz, bld_infos, 2.6):
                if add_tree_safe(sc, (tx, tz), sp, rng_.uniform(0.84, 1.04), min_gy=138.0, min_sep=7.2):
                    tcnt += 1

    spec_d = build_block(
        "ks026_d_sternstr_karlsaue", "KS-026 Sternstrasse & Bluetcherstrasse SE",
        (7210.0, -6645.0), rect_d, bld_d, gt, rng, tri_budget=16000, extra_fn=extra_d, prop_fn=props_d,
    )

    specs = [spec_a, spec_b, spec_c1, spec_c2, spec_d]
    # Remove retired Block C GLB after registration so only active 5 sub-blocks remain on disk
    old_c_glb = os.path.join(OUT_DIR, "ks026_c_karlsaue_draht.glb")
    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=[])
    if os.path.exists(old_c_glb):
        try:
            os.remove(old_c_glb)
            print(f"Removed retired GLB: {old_c_glb}")
        except Exception as e:
            print(f"WARN could not remove retired GLB: {e}")
    print("Registered KS-026:", list(res.keys()) if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()

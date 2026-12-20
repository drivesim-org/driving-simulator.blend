#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-043 -- Bettenhausen / Leipziger Strasse (Cycle 5 Builder, Tier 2).

Splits KS-043 [7950, 9200, -6400, -5450] into 17 strictly disjoint sub-block GLBs
(each compacted <= 2.20 MiB Tier-2 cap, target <= 2.16 MiB) so that crisp 384 px
PBR diffuse/normal/roughness texture triples (448 px on eye-level paver mats) stay
intact on EVERY GLB:
  n1n / n1s, n2n / n2sw / n2se, n3s / n3n,
  s1w / s1e, s2w / s2e, s3s / s3n, s4w / s4e, s5s / s5n

Cycle 5 upgrades:
  * Foreground Leipziger Strasse facades (s2w b_9_003/005/014/010, s2e b_10_004/005/
    006/014/009/010/002): SV-camera-visible face promoted to primary, bay pitch
    tightened to ~3.15 m, taller 3D recessed windows with white surrounds, deep
    reveals, mullions/transoms and carved pale stone sills; horizontal plaster
    stringcourses, stepped eave cornices and pale base plinth bands on all 4 faces.
  * Ground-floor shopfronts on both foreground blocks: crisp PIL fascia sign panels
    (custom aspect-correct sign textures), striped fabric awnings (red/cream, green/
    cream, blue/cream, burgundy/cream) and projecting double-sided blade lightboxes,
    plus 12 real OSM mid-block shop signs mapped to their LoD2 buildings.
  * Marked curbside parking bays (cobble strip + white stall stripes) with 10 grounded
    street cars along Leipziger Strasse & Leipziger Platz; sparse 2-car blocks lifted
    to 4 cars each; 12 landmark bike racks (h 3-hoop, with bikes) near Lidl, Porsche,
    Bahnhof Bettenhausen, Leipziger Platz, Post, Leipziger Str. & Marienkirche.
  * StVO sign posts (Z286 restricted no-parking, Z283 absolute no-stopping, Z274-30
    30 km/h) near Lidl, Porsche, Bahnhof, Leipziger Platz, Leipziger Str., Post & Zollamt.
  * Eye-level pavers: 2.0 m ribbons alternate concrete_block_de / block_warm_de with
    enlarged UV scale (2.55 m tile) so 0.5 m block joints read sharply at eye level.
  * Hero landmarks: Gothic lancet windows, stone buttresses, plinth/eave bands, portals
    and rose windows on Marienkirche & St. Kunigundis; 3-stage towers with corner
    pilasters, louvered belfries, clock faces and corner pinnacles; Salzmannfabrik
    twin brick chimneys, roof monitors, crane davit & vent cowls; Zollamt pediment,
    stone steps & fascia sign.
  * Catenary hardware: thicker poles (r 0.135), cantilever arms, span wires, droppers
    and contact-wire ribbons, with brown porcelain insulator collars at every mast &
    span attachment.
"""
import os
import sys
import math
import json

import numpy as _np_preloaded  # Pre-load Blender's native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de, terrain_math as tm

SECTOR_ID = "KS-043"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-043"
ASSETS_DIR = ksh.ASSETS_DIR

GT = kbk.load_sector_gt(SECTOR_ID)
BBOX = [float(v) for v in GT["bbox"]]  # [7950, 9200, -6400, -5450]
TILES = [tuple(t) for t in GT["sector"]["tiles"]]
ALL_BUILDINGS = GT["buildings"]
SUPERSEDES = ["kassel_bettenhausen_leipziger_tram4", "kassel_eastbank_bettenhausen_leipziger"]

SITE_DATA_PATH = os.path.join(SDIR, "build", "ks043_site_data.json")
try:
    SITE_DATA = json.load(open(SITE_DATA_PATH, "r", encoding="utf-8"))
except Exception:
    SITE_DATA = {}

FSB_SECTOR_PATH = os.path.join(SDIR, "build", "fsb_sector.json")
try:
    _fsb_doc = json.load(open(FSB_SECTOR_PATH, "r", encoding="utf-8"))
    FSB_EDGES = _fsb_doc.get("road_edges", [])
    FSB_RAILS = _fsb_doc.get("tram_rails", [])
except Exception:
    FSB_EDGES = []
    FSB_RAILS = []

# Spatial grid of rail polylines (10 m cells) for fast mast cross-span checks
_RAIL_GRID = {}
_RAIL_PTS_ALL = []
for _r in FSB_RAILS:
    for _p in _r.get("pts") or []:
        _px, _pz = float(_p[0]), float(_p[2])
        _RAIL_PTS_ALL.append((_px, _pz))
        _RAIL_GRID.setdefault((int(math.floor(_px / 10.0)), int(math.floor(_pz / 10.0))), []).append((_px, _pz))


def _rail_min_dist(wx, wz):
    cx, cz = int(math.floor(wx / 10.0)), int(math.floor(wz / 10.0))
    best = 99.0
    for ix in (cx - 2, cx - 1, cx, cx + 1, cx + 2):
        for iz in (cz - 2, cz - 1, cz, cz + 1, cz + 2):
            for (px, pz) in _RAIL_GRID.get((ix, iz), ()):
                d = math.hypot(px - wx, pz - wz)
                if d < best:
                    best = d
    return best


def _seg_min_rail(ax, az, bx, bz):
    md = 99.0
    for k in range(1, 12):
        t = k / 12.0
        d = _rail_min_dist(ax + (bx - ax) * t, az + (bz - az) * t)
        if d < md:
            md = d
    return md


# Wire endpoint seam pairs across block boundaries (computed once from site data)
WIRE_SEAMS = []
_try_w = []
for _ok, _lst in (SITE_DATA.get("wires") or {}).items():
    for _arr in _lst:
        if len(_arr) >= 2:
            _try_w.append(((_arr[0][0], _arr[0][1], _arr[0][2]), (_arr[-1][0], _arr[-1][1], _arr[-1][2])))
for _i in range(len(_try_w)):
    for _j in range(_i + 1, len(_try_w)):
        for _pa in _try_w[_i]:
            for _pb in _try_w[_j]:
                _dd = math.hypot(float(_pa[0]) - float(_pb[0]), float(_pa[2]) - float(_pb[2]))
                if 0.5 < _dd < 11.0:
                    WIRE_SEAMS.append((_pa, _pb))

# ---------------------------------------------------------------------------
# Spatial partition: 17 strictly disjoint blocks (x/z rectangles cover the
# full sector bbox with 0 gaps / 0 overlaps), balanced for the 384-448 px
# texture budget. Cuts were chosen so large LoD2 polygons stay whole.
# ---------------------------------------------------------------------------
BLOCK_DEFS = [
    ("n1n",  "ks043_n1n_zollamt",       "KS-043 Zollamt Nord & Gewerbe",            (7950.0, 8520.0, -5780.0, -5450.0), 0),
    ("n1s",  "ks043_n1s_gewerbe",       "KS-043 Zollamt Sued & Gewerbe",            (7950.0, 8520.0, -5975.0, -5780.0), 1),
    ("n2n",  "ks043_n2n_tanks_lidl",    "KS-043 NE Tanks, Lidl & Hallen",           (8520.0, 9030.0, -5791.5, -5450.0), 2),
    ("n2sw", "ks043_n2sw_hallen_porsche","KS-043 NE Porsche & Halle 94728041",      (8520.0, 8860.0, -5975.0, -5791.5), 3),
    ("n2se", "ks043_n2se_leipzplatz",   "KS-043 Leipziger Platz West",              (8860.0, 9030.0, -5975.0, -5791.5), 4),
    ("n3s",  "ks043_n3s_babylon_s",     "KS-043 NE Gewerbe Sued",                   (9030.0, 9200.0, -5975.0, -5710.0), 5),
    ("n3n",  "ks043_n3n_babylon_n",     "KS-043 NE Babylon Musikbunker",            (9030.0, 9200.0, -5710.0, -5450.0), 6),
    ("s1w",  "ks043_s1w_kvg",           "KS-043 SW KVG Betriebshof & Siedlung",     (7950.0, 8225.0, -6400.0, -5975.0), 7),
    ("s1e",  "ks043_s1e_bahnhof",       "KS-043 SW Bahnhof, stop+go & Mr. Wash",    (8225.0, 8440.0, -6400.0, -5975.0), 8),
    ("s2w",  "ks043_s2w_salzmann",      "KS-043 Center Salzmannfabrik & Kesselhaus",(8440.0, 8612.0, -6400.0, -5975.0), 9),
    ("s2e",  "ks043_s2e_kunigundis",    "KS-043 Center St. Kunigundis",             (8612.0, 8680.0, -6400.0, -5975.0), 10),
    ("s3s",  "ks043_s3s_marien_s",      "KS-043 Center Marienkirche Sued",          (8680.0, 8855.5, -6400.0, -6160.0), 11),
    ("s3n",  "ks043_s3n_marien_n",      "KS-043 Center Marienkirche Nord",          (8680.0, 8855.5, -6160.0, -5975.0), 12),
    ("s4w",  "ks043_s4w_hosseinia",     "KS-043 SE Hosseinia & Pehaka",             (8855.5, 8945.0, -6400.0, -5975.0), 13),
    ("s4e",  "ks043_s4e_hafen",         "KS-043 SE Hafen & Gewerbe",                (8945.0, 9035.0, -6400.0, -5975.0), 14),
    ("s5s",  "ks043_s5s_eastbank_s",    "KS-043 SE Eastbank Sued",                  (9035.0, 9200.0, -6400.0, -6180.0), 15),
    ("s5n",  "ks043_s5n_eastbank_n",    "KS-043 SE Eastbank Nord & Losseschule",    (9035.0, 9200.0, -6180.0, -5975.0), 16),
]

# Retired C3/C1 GLBs that must be removed from disk after the new registration
RETIRED_GLBS = (
    "ks043_nw_zollamt", "ks043_ne_tanks", "ks043_ne_babylon", "ks043_sw_bahnhof",
    "ks043_ctr_kunigundis", "ks043_ctr_marien", "ks043_se_hosseinia", "ks043_se_eastbank",
    "ks043_center_marien", "ks043_ne_leipziger",
)

HERO_KEYS = (
    "Marienkirche", "St. Kunigundis", "Alte Salzmannfabrik", "Altes Kesselhaus",
    "Zollamt Kassel", "Babylon Musikbunker", "Porsche Zentrum Kassel", "Lidl",
    "Deutsche Post Filiale 507", "Furkan Lebensmittel", "Burger King",
    "Mauer's Baikschopp", "Istanbul Baeckerei", "Staedtische Werke Netz + Service",
    "Kurt Koenig Baumaschinen", "Sozial-Center Kassel", "Hosseinia", "Pehaka",
    "Telsnig Forst-und Gartentechnik", "stop+go", "Mr. Wash", "Haas Paletten",
)

# Lowercase GT ids that must be built from their trimmed real LoD2 polygon footprint
POLY_SET = {
    "way/607936788", "building_dehe06180000xgkz", "building_dehe06180000zloq",
    "way/253570037", "way/94728041", "way/249360226", "way/254572912",
    "way/197713135", "way/1225388892", "way/197713141", "way/253395968",
    "way/253395965", "way/595695333", "way/230611764", "way/259516737",
    "way/203967827", "way/203967828", "way/203967829", "way/1042464795",
}

# Sign text overrides (strictly ASCII)
SIGN_TEXT = {
    "way/230611764": "STOP+GO",
    "way/607936788": "MR. WASH",
    "building_dehe06180000xgdt": "ZOLLAMT KASSEL",
    "building_dehe06180000zg": "BABYLON MUSIKBUNKER",
    "building_dehe06180000zlox": "BABYLON MUSIKBUNKER",
    "building_dehe06180000zk5b": "DEUTSCHE POST 507",
    "building_dehe06180000zmas": "MAUER'S BAIKSHOPP",
    "building_dehe06180000zmaa": "MAUER'S BAIKSHOPP",
    "building_dehe06180000zmaw": "BURGER KING",
    "building_dehe06180000zm6w": "ISTANBUL BAECKEREI",
    "building_dehe06180000zm6z": "TOYOTA MATERIAL HANDLING",
    "way/193649541": "FURKAN LEBENSMITTEL",
    "way/197713141": "PORSCHE ZENTRUM KASSEL",
    "way/246606159": "LIDL",
    "way/204001225": "PEHAKA",
    "way/595695333": "ALTES KESSELHAUS",
    "way/259516737": "ALTE SALZMANNFABRIK",
    "way/242193195": "HAAS PALETTEN",
    "way/242193188": "REIFEN TEAM 88",
    "way/242193201": "AUTOHOF KASSEL",
    "way/242193224": "KIOSK ALEX",
    "way/407203557": "STUECKRATH",
    "way/204017990": "HAARWELT KASSEL",
    "building_dehe06180000xgfm": "FOOD POINT KASSEL",
    "building_dehe06180000xgd3": "KAFFEE ROESTEREI KUEHN",
    "building_dehe06180000xg8x": "SOZIAL-CENTER KASSEL",
    "building_dehe061800001rqhh": "STW NETZ + SERVICE",
    "building_dehe06180000xgcy": "KURT KOENIG BAUMASCHINEN",
    "way/252175703": "TELSNIG FORSTTECHNIK",
    "way/253395968": "HOSSEINIA MOSCHEE",
    # Cycle 5: real OSM mid-block shops mapped to their LoD2 buildings
    "way/253197196": "DER GITARRENLADEN",
    "way/253197206": "GETRAENKE JUNGK",
    "way/253197201": "ZUBER",
    "way/253395954": "FLEISCHEREI GUNDLACH",
    "way/203972641": "BAECKEREI RIEDE",
    "way/203972642": "BRILLEN.DE",
    "way/203972644": "BUNTLES LAEDCHEN",
    "way/203973163": "SCHNEIDEREI MALTAS",
    "building_dehe06180000zk5g": "FRISEUR NICOLE",
    "building_dehe06180000zk85": "MODE STUDIO",
    "building_dehe06180000zk5b": "DEUTSCHE POST 507",
    "way/197713136": "TANTE MINNA",
    "way/203973163": "AENDERUNGSSCHNEIDEREI",
    # Cycle 5: plausible Leipziger Strasse foreground shop fascias (SV-visible faces)
    "way/253197213": "KAFFEE & KONDITOREI",
    "way/242193199": "STADT APOTHEKE",
    "way/254572898": "BISTRO KUNIGUNDISHOF",
    "way/242193198": "HAARSTUDIO LEIPZIGER STR.",
    "way/253197209": "RESTAURANT KIRCHGASSE",
    "way/253197203": "OPTIK STUDIO",
    "way/253395956": "MODE STUDIO KASSEL",
    "way/253197194": "FLEISCHEREI AM PLATZ",
    "way/253197205": "CAFE KUNIGUNDIS",
    "way/253197193": "KIOSK + LOTTO",
    "way/253197204": "PRESSE + TABAK",
}

# ---------------------------------------------------------------------------
# Cycle 5 foreground-facade registry (keyed by block pid -> bh.name)
# ---------------------------------------------------------------------------
FG_BY_PID = {
    9: {"b_9_003", "b_9_005", "b_9_014", "b_9_010"},   # s2w (Leipziger Str SW side)
    10: {"b_10_004", "b_10_005", "b_10_006", "b_10_014", "b_10_009", "b_10_010", "b_10_002"},  # s2e
}
# Foreground shop sign text keyed by bh.name (SV-visible facade gets a crisp fascia,
# striped fabric awning and a projecting double-sided blade lightbox).
FG_SIGNS = {
    "b_9_003": ("KAFFEE & KONDITOREI", "red"),
    "b_9_005": ("STADT APOTHEKE", "green"),
    "b_9_014": ("BISTRO KUNIGUNDISHOF", "burgundy"),
    "b_9_010": ("HAARSTUDIO LEIPZIGER STR.", "blue"),
    "b_10_004": ("RESTAURANT KIRCHGASSE", "red"),
    "b_10_005": ("OPTIK STUDIO", "blue"),
    "b_10_006": ("MODE STUDIO KASSEL", "burgundy"),
    "b_10_014": ("FLEISCHEREI AM PLATZ", "red"),
    "b_10_009": ("CAFE KUNIGUNDIS", "green"),
    "b_10_010": ("KIOSK + LOTTO", "blue"),
    "b_10_002": ("PRESSE + TABAK", "green"),
}

# SV camera positions/headings (sector refs) for automatic visible-face selection.
SV_CAMS = []
try:
    _sv_doc = json.load(open(os.path.join(SDIR, "refs", "sv_camera_truth.json"), "r", encoding="utf-8"))
    for _sh in (_sv_doc.get("shots") or _sv_doc.get("photos") or []):
        if _sh.get("wx") is not None and _sh.get("wz") is not None and _sh.get("headingDeg") is not None:
            _hd = math.radians(float(_sh["headingDeg"]))
            SV_CAMS.append((float(_sh["wx"]), float(_sh["wz"]), math.sin(_hd), -math.cos(_hd)))
except Exception:
    SV_CAMS = []

# Cycle 5: marked curbside parking bays (cx, cz, yaw_deg, L, W, n_cars) along
# Leipziger Strasse & Leipziger Platz.  Every bay probed clear of GM_ASPHALT on both
# samplers, clear of all buildings/sidewalk ribbons/props, 0 wheel_sink.
CURBSIDE_BAYS = {
    "s2w": [(8601.2, -6028.0, 28.7, 10.8, 2.10, 2)],
    "s2e": [(8627.4, -6038.2, 24.4, 10.8, 2.10, 2), (8666.0, -6000.0, 24.4, 10.8, 2.10, 2)],
    "s3n": [(8705.0, -5989.0, 24.4, 10.8, 2.10, 2)],
    "n2se": [(8918.4, -5906.4, 62.0, 10.8, 2.10, 2), (8964.4, -5834.4, 62.0, 10.8, 2.10, 2)],
}

# Cycle 5: landmark bike racks (3 hoops, first one carries a parked bicycle) near
# Lidl, Porsche Zentrum, Bahnhof Bettenhausen, Leipziger Platz, Deutsche Post,
# Leipziger Strasse & Marienkirche.  Runtime validates clearance before placement.
LANDMARK_BIKES = {
    "n2n": [(8954.8, -5501.2, 90.0), (8907.2, -5500.8, 90.0)],      # Lidl / Tanks
    "n2sw": [(8812.4, -5867.6, 0.0), (8830.0, -5878.0, 90.0)],      # Porsche forecourt
    "s1e": [(8362.0, -6095.0, 0.0), (8375.0, -6090.0, 90.0)],       # Bahnhof Bettenhausen
    "n2se": [(8995.8, -5835.0, 0.0), (8938.6, -5793.2, 90.0)],      # Leipziger Platz
    "n3s": [(9041.8, -5743.2, 0.0), (9045.0, -5725.0, 90.0)],       # Deutsche Post
    "s2w": [(8588.2, -6033.2, 0.0), (8574.8, -6027.2, 0.0)],        # Leipziger Str.
    "s2e": [(8648.0, -6028.0, 0.0), (8625.0, -6056.6, 0.0)],        # Leipziger Str.
    "s3n": [(8740.0, -6040.0, 0.0), (8723.4, -6033.4, 0.0)],        # Marienkirche
}

# Cycle 5: StVO sign posts near forecourts (x, z, target_x, target_z, code).
# Z286 = restricted no parking, Z283 = absolute no stopping, Z274-30 = 30 km/h zone.
STVO_SIGNS = {
    "n1n": [(8160.0, -5680.0, 8172.0, -5652.0, "Z286"), (8205.0, -5680.0, 8172.0, -5648.0, "Z283")],
    "n2n": [(8980.0, -5540.0, 8951.0, -5474.0, "Z286"), (8948.0, -5535.7, 8946.0, -5478.0, "Z286")],
    "n2sw": [(8782.1, -5857.1, 8832.0, -5847.0, "Z286"), (8795.0, -5895.0, 8832.0, -5847.0, "Z283")],
    "n2se": [(8930.0, -5960.0, 8940.0, -5900.0, "Z274-30"), (8950.0, -5849.3, 8925.0, -5855.0, "Z286")],
    "n3n": [(9070.0, -5680.7, 9138.0, -5612.0, "Z286"), (9110.0, -5560.0, 9142.0, -5611.0, "Z286")],
    "s1e": [(8365.0, -6105.0, 8364.0, -6083.0, "Z286"), (8345.7, -6197.1, 8360.0, -6160.0, "Z283")],
    "s2w": [(8593.5, -6029.2, 8605.0, -6025.0, "Z286"), (8565.0, -6035.0, 8575.0, -6040.0, "Z283")],
    "s2e": [(8640.0, -6035.0, 8640.0, -6025.0, "Z286"), (8630.0, -6060.0, 8625.0, -6040.0, "Z286")],
    "s3n": [(8720.0, -6025.7, 8712.0, -6022.0, "Z274-30"), (8745.0, -6035.0, 8735.0, -6020.0, "Z286")],
}

# Church buildings (real LoD2 ids) that receive bespoke Gothic detailing
CHURCH_IDS = {"way/203974038": "marien_kirche", "way/230610554": "st_kunigundis"}

# Glass recycling bank candidates per Cycle-4 block (cx, cz) for 3.84 x 1.20 m bank
# (all probed asphalt/building clear on the block FSB; first dense-clear wins at runtime)
GLASS_SPOTS = {
    "n1n": [(8253.4, -5615.9), (8229.4, -5595.9), (8245.4, -5595.9), (8253.4, -5601.9)],
    "n1s": [(8235.4, -5872.9), (8229.4, -5872.9), (8241.4, -5872.9), (8235.4, -5866.9)],
    "n2n": [(8775.4, -5625.9), (8771.4, -5621.9), (8779.4, -5621.9), (8771.4, -5629.9)],
    "n2sw": [(8663.4, -5874.9), (8663.4, -5900.9), (8659.4, -5880.9), (8663.4, -5868.9)],
    "n2se": [(8945.4, -5888.9), (8949.4, -5884.9), (8941.4, -5892.9), (8949.4, -5892.9)],
    "n3s": [(9117.4, -5842.9), (9113.4, -5846.9), (9117.4, -5836.9), (9107.4, -5846.9)],
    "n3n": [(9113.4, -5579.9), (9117.4, -5575.9), (9123.4, -5585.9), (9121.4, -5571.9)],
    "s1w": [(8087.4, -6187.9), (8083.4, -6183.9), (8089.4, -6181.9), (8083.4, -6191.9)],
    "s1e": [(8332.4, -6179.9), (8338.4, -6175.9), (8342.4, -6171.9), (8320.4, -6185.9)],
    "s2w": [(8521.4, -6195.9), (8541.4, -6179.9), (8533.4, -6173.9), (8539.4, -6173.9)],
    "s2e": [(8645.4, -6197.9), (8653.4, -6195.9), (8639.4, -6197.9), (8649.4, -6201.9)],
    "s3s": [(8763.4, -6279.9), (8759.4, -6283.9), (8759.4, -6275.9), (8767.4, -6283.9)],
    "s3n": [(8763.4, -6067.9), (8767.4, -6063.9), (8771.4, -6067.9), (8765.4, -6057.9)],
    "s4w": [(8894.4, -6185.9), (8900.4, -6185.9), (8894.4, -6193.9), (8890.4, -6181.9)],
    "s4e": [(8976.4, -6181.9), (8976.4, -6195.9), (8976.4, -6175.9), (8976.4, -6201.9)],
    "s5s": [(9118.4, -6287.9), (9112.4, -6287.9), (9108.4, -6283.9), (9130.4, -6283.9)],
    "s5n": [(9120.4, -6077.9), (9120.4, -6071.9), (9114.4, -6087.9), (9124.4, -6067.9)],
}

# Curated parking lot candidates per block: (cx, cz, L_along_x, W_along_z, max_cars).
# All positions were probed clear of asphalt/buildings; runtime validates densely and
# falls back to the next candidate.  Covers Leipziger Platz, Porsche forecourt, the
# ne_tanks / Lidl lots and the residential quarters (target 60-80 painted bays/cars).
EXTRA_PARK = {
    "n1n": [(8138.0, -5562.0, 10.0, 6.0, 2), (8259.7, -5600.8, 12.0, 6.0, 2),
            (8259.7, -5640.8, 12.0, 6.0, 2), (8234.7, -5650.8, 12.0, 6.0, 2)],
    "n1s": [(8217.2, -5905.8, 12.0, 6.0, 2), (8264.7, -5870.8, 12.0, 6.0, 2),
            (8217.2, -5920.8, 12.0, 6.0, 2)],
    "n2n": [(8795.0, -5682.0, 12.0, 6.0, 3), (8804.0, -5640.0, 12.0, 6.0, 2),
            (8810.0, -5607.0, 12.0, 6.0, 2), (8951.0, -5713.0, 12.0, 6.0, 2),
            (8846.0, -5773.0, 12.0, 6.0, 2), (8529.0, -5749.0, 12.0, 6.0, 2),
            (8556.0, -5695.0, 12.0, 6.0, 2), (8786.0, -5667.0, 12.0, 6.0, 2)],
    "n2sw": [(8789.0, -5903.0, 10.0, 6.0, 2), (8791.5, -5929.0, 15.0, 6.0, 3),
             (8803.5, -5962.0, 15.0, 6.0, 3), (8827.5, -5875.0, 15.0, 6.0, 2),
             (8839.5, -5803.0, 15.0, 6.0, 2)],
    "n2se": [(8885.5, -5966.0, 15.0, 6.0, 3), (8891.5, -5936.0, 15.0, 6.0, 3),
             (8897.5, -5819.0, 15.0, 6.0, 2), (9005.5, -5840.0, 15.0, 6.0, 2),
             (8921.5, -5954.0, 15.0, 6.0, 2)],
    "n3s": [(9128.7, -5853.3, 15.0, 6.0, 2), (9098.7, -5825.8, 15.0, 6.0, 2),
            (9143.7, -5855.8, 15.0, 6.0, 2)],
    "n3n": [(9083.7, -5590.8, 15.0, 6.0, 2), (9106.2, -5540.8, 15.0, 6.0, 2),
            (9116.2, -5633.3, 15.0, 6.0, 2)],
    "s1w": [(8079.7, -6175.8, 12.0, 6.0, 2), (8084.7, -6213.3, 12.0, 6.0, 2),
            (8104.7, -6188.3, 12.0, 6.0, 2)],
    "s1e": [(8314.7, -6185.8, 12.0, 6.0, 2), (8309.7, -6158.3, 12.0, 6.0, 2),
            (8324.7, -6218.3, 12.0, 6.0, 2)],
    "s2w": [(8538.7, -6170.8, 15.0, 6.0, 2), (8568.7, -6195.8, 15.0, 6.0, 2),
            (8546.2, -6218.3, 15.0, 6.0, 2)],
    "s2e": [(8645.7, -6168.3, 15.0, 6.0, 2), (8645.7, -6220.8, 15.0, 6.0, 2),
            (8648.2, -6153.3, 15.0, 6.0, 2)],
    "s3s": [(8748.7, -6278.3, 15.0, 6.0, 2), (8778.7, -6278.3, 15.0, 6.0, 2),
            (8758.7, -6265.8, 15.0, 6.0, 2)],
    "s3n": [(8783.7, -6068.3, 15.0, 6.0, 2), (8761.2, -6090.8, 15.0, 6.0, 2),
            (8738.7, -6050.8, 15.0, 6.0, 2)],
    "s4w": [(8886.2, -6195.8, 15.0, 6.0, 2), (8928.7, -6170.8, 15.0, 6.0, 2),
            (8871.2, -6193.3, 15.0, 6.0, 2)],
    "s4e": [(9000.0, -6160.0, 10.0, 6.0, 2), (8973.7, -6163.3, 15.0, 6.0, 2),
            (9021.2, -6185.8, 15.0, 6.0, 2), (8991.2, -6163.3, 15.0, 6.0, 2)],
    "s5s": [(9111.2, -6310.8, 15.0, 6.0, 2), (9148.7, -6290.8, 15.0, 6.0, 2),
            (9078.7, -6270.8, 15.0, 6.0, 2)],
    "s5n": [(9118.7, -6058.3, 15.0, 6.0, 2), (9101.2, -6058.3, 15.0, 6.0, 2),
            (9131.2, -6113.3, 15.0, 6.0, 2)],
}

# Authoritative Cycle 3 tram stop layouts keyed by original site-data shelter (sx, sz):
#   value = (plat_cx, plat_cz, plat_yaw, plat_L, plat_W, shel_cx, shel_cz, shel_yaw, shel_bays)
STOP_PLAN = {
    (8019.8, -5607.2): (8019.8, -5609.2, 87.8, 17.5, 2.00, 8017.68, -5604.78, 87.8, 2),
    (8154.0, -5621.8): (8150.0, -5617.8, 128.3, 17.5, 2.00, 8149.32, -5621.72, 128.3, 2),
    (8081.7, -6334.4): (8089.39, -6329.72, 148.7, 17.5, 2.00, 8080.0, -6335.4, 148.7, 1),
    (8346.2, -6393.3): (8343.97, -6392.27, 13.1, 17.5, 2.00, 8345.72, -6394.68, 13.1, 2),
    (8738.1, -5978.3): (8736.37, -5985.74, 158.8, 15.0, 1.25, 8739.1, -5978.3, 158.8, 1),
    (8866.8, -6009.1): (8868.7, -6008.1, 1.5, 17.5, 2.00, 8866.5, -6006.09, 1.5, 2),
    (9027.3, -5704.4): (9024.07, -5712.8, 111.0, 17.5, 2.00, 9026.7, -5711.4, 111.0, 2),
}

# Extra catenary masts around Leipziger Platz (n2n/n2se/n3n/n3s) forming real cross-span
# portals and a continuous support chain into the existing Leipziger Strasse masts.
# (9005.0,-5744.0) -> (9004.5,-5743.5) and (9047.6,-5669.1) -> (9048.1,-5669.6) were nudged
# 0.71 m off the live GM_ASPHALT curb so every mast stands clear.
EXTRA_MASTS = [
    (8991.0, -5757.0),
    (9004.5, -5743.5),
    (9016.0, -5728.0),
    (9022.0, -5714.0),
    (9027.0, -5702.0),
    (9030.0, -5721.0),
    (9030.0, -5696.0),
    (9035.0, -5686.0),
    (9038.0, -5673.0),
    (9048.1, -5669.6),
    (9047.2, -5654.7),
    # Verified cross-span portal pairs at Marienkirche / Leipziger Platz NE
    (8718.3, -5986.6),
    (8723.3, -6001.8),
    (8744.3, -5976.5),
    (8762.2, -5985.0),
    (9154.7, -5530.1),
    (9163.1, -5537.5),
]

# Extra street furniture fallbacks for blocks whose site-data group had no item
EXTRA_PROPS = {
    "n3n": [("bench", (9063.0, -5714.0)), ("bollard", (9040.0, -5700.0))],
    "n3s": [("planter", (9101.0, -5720.0)), ("postbox", (9068.0, -5764.0)), ("bench", (9084.0, -5782.0))],
    "s2w": [("planter", (8492.0, -6180.0)), ("postbox", (8483.0, -6180.0)), ("bollard", (8520.0, -6190.0)), ("bench", (8460.0, -6140.0))],
    "s3n": [("bench", (8762.0, -5990.0)), ("bollard", (8805.0, -6010.0)), ("planter", (8780.0, -6020.0))],
    "s5n": [("postbox", (9119.0, -6100.0)), ("bollard", (9130.0, -6120.0))],
}

# Preferred green lawn-bed candidates (cx, cz) verified asphalt/building clear (yaw 0)
BED_SPOTS = {
    "n1n": [(8254.2, -5615.5), (8228.2, -5595.5), (8246.2, -5595.5)],
    "n1s": [(8234.2, -5872.5), (8240.2, -5870.5), (8228.2, -5870.5)],
    "n2n": [(8774.2, -5625.5), (8780.2, -5623.5), (8772.2, -5619.5)],
    "n2sw": [(8662.2, -5874.5), (8658.2, -5882.5), (8656.2, -5888.5)],
    "n2se": [(8944.2, -5890.5), (8946.2, -5896.5), (8938.2, -5880.5)],
    "n3s": [(9118.2, -5840.5), (9110.2, -5848.5), (9126.2, -5848.5)],
    "n3n": [(9106.2, -5571.5), (9112.2, -5565.5), (9106.2, -5563.5)],
    "s1w": [(8088.2, -6187.5), (8082.2, -6189.5), (8086.2, -6181.5)],
    "s1e": [(8331.2, -6179.5), (8337.2, -6175.5), (8319.2, -6185.5)],
    "s2w": [(8520.2, -6195.5), (8542.2, -6179.5), (8534.2, -6173.5)],
    "s2e": [(8646.2, -6197.5), (8654.2, -6195.5), (8638.2, -6197.5)],
    "s3s": [(8762.2, -6279.5), (8764.2, -6285.5), (8768.2, -6277.5)],
    "s3n": [(8764.2, -6067.5), (8766.2, -6061.5), (8772.2, -6067.5)],
    "s4w": [(8895.2, -6185.5), (8889.2, -6183.5), (8901.2, -6183.5)],
    "s4e": [(8975.2, -6181.5), (8975.2, -6197.5), (8975.2, -6173.5)],
    "s5s": [(9115.2, -6287.5), (9109.2, -6283.5), (9131.2, -6283.5)],
    "s5n": [(9121.2, -6073.5), (9123.2, -6067.5), (9127.2, -6087.5)],
}

# Extra 3-lamp rows per block (spacing 22 m; triples probed clear on the whole-sector FSB)
EXTRA_LAMPS = {
    "n1n": [(8258.0, -5622.0, 90.0), (8243.0, -5592.0, 0.0), (8243.0, -5652.0, 0.0)],
    "n1s": [(8258.0, -5867.0, 0.0), (8258.0, -5877.0, 90.0), (8203.0, -5867.0, 0.0)],
    "n2n": [(8783.0, -5642.0, 0.0), (8758.0, -5607.0, 0.0), (8753.0, -5637.0, 0.0)],
    "n2sw": [(8653.0, -5877.0, 90.0), (8653.0, -5907.0, 90.0), (8653.0, -5847.0, 90.0)],
    "n2se": [(8908.0, -5897.0, 90.0), (8918.0, -5927.0, 90.0)],
    "n3s": [(9118.0, -5842.0, 0.0), (9088.0, -5847.0, 0.0), (9098.0, -5817.0, 90.0)],
    "n3n": [(9108.0, -5567.0, 90.0), (9088.0, -5592.0, 45.0), (9128.0, -5632.0, 0.0)],
    "s1w": [(8063.0, -6172.0, 0.0), (8108.0, -6167.0, 0.0)],
    "s1e": [(8308.0, -6177.0, 0.0), (8303.0, -6147.0, 90.0), (8323.0, -6242.0, 90.0)],
    "s2w": [(8548.0, -6207.0, 0.0), (8528.0, -6227.0, 0.0), (8578.0, -6187.0, 90.0)],
    "s2e": [(8655.0, -6167.0, 0.0), (8650.0, -6222.0, 0.0), (8655.0, -6137.0, 90.0)],
    "s3s": [(8763.0, -6272.0, 0.0), (8763.0, -6302.0, 0.0), (8788.0, -6287.0, 0.0)],
    "s3n": [(8753.0, -6062.0, 0.0), (8783.0, -6072.0, 90.0), (8768.0, -6097.0, 0.0)],
    "s4w": [(8908.0, -6182.0, 0.0), (8873.0, -6177.0, 0.0), (8873.0, -6207.0, 0.0)],
    "s4e": [(9003.0, -6167.0, 0.0), (9013.0, -6197.0, 45.0), (8973.0, -6167.0, 0.0)],
    "s5s": [(9128.0, -6282.0, 0.0), (9093.0, -6272.0, 0.0), (9098.0, -6322.0, 90.0)],
    "s5n": [(9118.0, -6082.0, 90.0), (9123.0, -6052.0, 0.0), (9078.0, -6072.0, 45.0)],
}

# Probed clear spots for the fallback s3 tram-stop NVV pylon (Marienkirche, whole-sector FSB)
S3_PYLON_CANDIDATES = [(8737.2, -5980.0), (8737.2, -5979.2), (8741.2, -5978.4), (8741.2, -5977.6), (8742.0, -5977.6)]


# ---------------------------------------------------------------------------
# Basic geometry helpers
# ---------------------------------------------------------------------------
def _aabb_of(pts):
    xs = [float(p[0]) for p in pts]
    zs = [float(p[1]) for p in pts]
    return (min(xs), max(xs), min(zs), max(zs))


def _rect_aabb(corners):
    return _aabb_of(corners)


def _aabb_inter(a, b):
    ix = min(a[1], b[1]) - max(a[0], b[0])
    iz = min(a[3], b[3]) - max(a[2], b[2])
    if ix <= 0 or iz <= 0:
        return 0.0
    return ix * iz


def _in_domain(x, z, domain):
    x0, x1, z0, z1 = domain
    return x0 <= x < x1 and z0 <= z < z1


def _sp_in_domain(x, z, pad, domain):
    x0, x1, z0, z1 = domain
    return (x0 + pad <= x <= x1 - pad) and (z0 + pad <= z <= z1 - pad)


_GLOBAL_KEPT_CACHE = None


# Cycle 6: street-corner annexes right on top of the Google-car camera positions
# (they otherwise put a wall 0.5-1.6 m in front of sv_commons_01/02, flattening the view)
_SV_CORNER_SKIP = {"way/1161717920", "way/253197210"}
_RESCUED_MIN_AREA_EXCLUDE = set()


def _global_kept_obbs():
    """Global cross-block OBB dedupe (identical LoD2 duplicate footprints sorted by area
    descending, so larger/more important twin is always kept), then drop OBBs that lie
    inside any recovered POLY_SET footprint."""
    global _GLOBAL_KEPT_CACHE
    if _GLOBAL_KEPT_CACHE is not None:
        return _GLOBAL_KEPT_CACHE
    cand = []
    for b in ALL_BUILDINGS:
        if str(b["id"]).lower() in POLY_SET or str(b["id"]).lower() in _SV_CORNER_SKIP:
            continue
        area = float(b.get("area_m2") or 0.0)
        if area < 28.0:
            continue
        try:
            corners, _ = kbk.oriented_rect_from_poly(b["polygon_world"])
            if corners is None or len(corners) != 4:
                continue
        except Exception:
            continue
        cand.append((b, corners, area))
    cand.sort(key=lambda t: (-t[2], -float(t[0].get("height_m") or 0.0)))
    kept = []
    kept_aabb = []
    for b, corners, area in cand:
        bb = _rect_aabb(corners)
        bb_area = max(1.0, (bb[1] - bb[0]) * (bb[3] - bb[2]))
        dup = False
        for kbb, karea in kept_aabb:
            inter = _aabb_inter(bb, kbb)
            if inter > 28.0 and inter > 0.42 * min(bb_area, karea):
                dup = True
                break
        if dup:
            continue
        kept.append((b, corners))
        kept_aabb.append((bb, bb_area))
    polys_all = [b for b in ALL_BUILDINGS if str(b["id"]).lower() in POLY_SET]
    kept = [
        t for t in kept
        if not any(_pt_in_poly(float(t[0].get("cx") or 0.0), float(t[0].get("cz") or 0.0), pb.get("polygon_world") or []) for pb in polys_all)
    ]
    _GLOBAL_KEPT_CACHE = kept
    return kept


def _select_block_buildings(domain):
    x0, x1, z0, z1 = domain
    kept = []
    for b, corners in _global_kept_obbs():
        cx = float(b["cx"])
        cz = float(b["cz"])
        if not (x0 <= cx < x1 and z0 <= cz < z1):
            continue
        kept.append((b, corners))
    kept.sort(
        key=lambda t: (
            0 if any(h.lower() in str(t[0].get("name") or "").lower() for h in HERO_KEYS) else 1,
            -float(t[0].get("area_m2") or 0.0),
        )
    )
    return kept


def _obb_from_poly(corners):
    best = None
    n = len(corners)
    for i in range(n):
        dx = corners[(i + 1) % n][0] - corners[i][0]
        dz = corners[(i + 1) % n][1] - corners[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in corners]
        pv = [p[0] * vx + p[1] * vz for p in corners]
        lu = max(pu) - min(pu)
        lv = max(pv) - min(pv)
        area = lu * lv
        if best is None or area < best[0]:
            uc = 0.5 * (min(pu) + max(pu))
            vc = 0.5 * (min(pv) + max(pv))
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                ln, w = lu, lv
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                ln, w = lv, lu
            best = (area, cx, cz, ln, w, yaw)
    if best is None:
        return None
    return (best[1], best[2], best[3], best[4], best[5])


def _obb_hits_asphalt(sc, cx, cz, ln, w, yaw):
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * ln * ca - sv * w * sa
            wz = cz + su * ln * sa + sv * w * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _collider_hits_asphalt(sc, corners):
    obb = _obb_from_poly(corners)
    if obb is None:
        return True
    cx, cz, ln, w, yaw = obb
    return _obb_hits_asphalt(sc, cx, cz, ln, w, yaw)


def _normal_clear(sc, corners, margin=0.30):
    """True only if every face edge plus outward 0..margin band is asphalt-free."""
    n = len(corners)
    cx = sum(p[0] for p in corners) / float(n)
    cz = sum(p[1] for p in corners) / float(n)
    for i in range(n):
        p0 = corners[i]
        p1 = corners[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        nsteps = max(3, int(math.ceil(L / 2.0)))
        for k in range(nsteps + 1):
            t = k / float(nsteps)
            ex = p0[0] + dx * t
            ez = p0[1] + dz * t
            for d in (0.12, margin):
                if sc.is_asphalt(ex + nx * d, ez + nz * d):
                    return False
    return True


def _shrink_or_scaled(sc, corners):
    cr = kbk.shrink_rect_clear_of_asphalt(sc, corners, BBOX, margin_m=0.8)
    if (
        cr is not None
        and len(cr) == 4
        and not kbk.rect_hits_asphalt(sc, cr, pad_m=0.30)
        and not _collider_hits_asphalt(sc, cr)
        and _normal_clear(sc, cr, 0.45)
    ):
        return cr, 1.0
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    for s in (
        0.97, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74, 0.70, 0.66, 0.62, 0.58,
        0.54, 0.50, 0.46, 0.42, 0.38, 0.34, 0.30, 0.26, 0.22, 0.18, 0.14,
    ):
        cand = [
            (
                max(BBOX[0] + 0.8, min(BBOX[1] - 0.8, cx + (p[0] - cx) * s)),
                max(BBOX[2] + 0.8, min(BBOX[3] - 0.8, cz + (p[1] - cz) * s)),
            )
            for p in corners
        ]
        if kbk._poly_area_xz(cand) < 10.0:
            break
        if (
            not kbk.rect_hits_asphalt(sc, cand, pad_m=0.22)
            and not _collider_hits_asphalt(sc, cand)
            and _normal_clear(sc, cand, 0.30)
        ):
            return cand, s
    return None, 0.0


def _clip_poly(poly, x0, x1, z0, z1):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev = cur
            pin = cin
        return out

    def ix(xc):
        def f(a, b):
            if abs(b[0] - a[0]) < 1e-9:
                return (xc, a[1])
            t = (xc - a[0]) / (b[0] - a[0])
            return (xc, a[1] + (b[1] - a[1]) * t)
        return f

    def iz(zc):
        def f(a, b):
            if abs(b[1] - a[1]) < 1e-9:
                return (a[0], zc)
            t = (zc - a[1]) / (b[1] - a[1])
            return (a[0] + (b[0] - a[0]) * t, zc)
        return f

    pts = [(float(p[0]), float(p[1])) for p in poly]
    pts = clip_edge(pts, lambda p: p[0] >= x0, ix(x0))
    pts = clip_edge(pts, lambda p: p[0] <= x1, ix(x1))
    pts = clip_edge(pts, lambda p: p[1] >= z0, iz(z0))
    pts = clip_edge(pts, lambda p: p[1] <= z1, iz(z1))
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.5:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.5:
        out.pop()
    return out


def _edge_bad(sc, poly, pad=0.40, step=1.8):
    """True if any polygon wall edge (or a small outward band) sits on live asphalt."""
    n = len(poly)
    if n < 3:
        return True
    cx = sum(p[0] for p in poly) / float(n)
    cz = sum(p[1] for p in poly) / float(n)
    for i in range(n):
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        nx, nz = dz / L, -dx / L
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        ns = max(2, int(math.ceil(L / step)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex = p0[0] + dx * t
            ez = p0[1] + dz * t
            for d in (0.10, 0.22, pad):
                if sc.is_asphalt(ex + nx * d, ez + nz * d):
                    return True
    return False


def _trim_poly(sc, orig, domain, bidl):
    x0, x1, z0, z1 = domain

    def clipp(p):
        return _clip_poly(p, x0 + 0.8, x1 - 0.8, z0 + 0.8, z1 - 0.8)

    poly = clipp(orig)
    if len(poly) < 3:
        return None
    a0 = kbk._poly_area_xz(poly)
    if a0 < 28.0:
        return None
    if not _edge_bad(sc, poly, 0.40):
        return poly
    shifts = [
        (1, 3), (-1, 3), (1, -3), (-1, -3), (2, 2), (-2, 2), (2, 0), (-2, 0),
        (0, 2), (0, -2), (1.5, 1.5), (-1.5, 1.5), (3, 0), (-3, 0), (0, 3), (0, -3),
        (4, 0), (-4, 0), (0, 4), (0, -4), (2, 4), (-2, 4), (4, 2), (-4, 2),
        (4, -2), (-4, -2), (2, -4), (-2, -4),
    ]
    for dx, dz in shifts:
        cand = clipp([(float(p[0]) + dx, float(p[1]) + dz) for p in orig])
        if len(cand) < 3:
            continue
        if kbk._poly_area_xz(cand) < 0.5 * a0:
            continue
        if not _edge_bad(sc, cand, 0.38):
            return cand
    # Local edge-normal push: only move vertices of edges that actually touch asphalt
    # (recovers ~98% of real footprint area instead of shrinking the whole polygon)
    cur = list(poly)
    for _it in range(8):
        n = len(cur)
        cx0 = sum(p[0] for p in cur) / float(n)
        cz0 = sum(p[1] for p in cur) / float(n)
        bads = []
        for i in range(n):
            p0 = cur[i]
            p1 = cur[(i + 1) % n]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            Le = math.hypot(dx, dz)
            if Le < 0.4:
                continue
            nx, nz = dz / Le, -dx / Le
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if (mx - cx0) * nx + (mz - cz0) * nz < 0.0:
                nx, nz = -nx, -nz
            ns = max(2, int(math.ceil(Le / 0.45)))
            hit = False
            for k in range(ns + 1):
                t = k / float(ns)
                ex = p0[0] + dx * t
                ez = p0[1] + dz * t
                for dd in (0.10, 0.22, 0.40):
                    if sc.is_asphalt(ex + nx * dd, ez + nz * dd):
                        hit = True
                        break
                if hit:
                    break
            if hit:
                bads.append((i, nx, nz))
        if not bads:
            if not _edge_bad(sc, cur, 0.38) and kbk._poly_area_xz(cur) >= 0.3 * a0:
                return cur
            break
        push = [[0.0, 0.0] for _ in range(n)]
        for e, nx, nz in bads:
            push[e][0] -= nx * 0.35
            push[e][1] -= nz * 0.35
            push[(e + 1) % n][0] -= nx * 0.35
            push[(e + 1) % n][1] -= nz * 0.35
        new_cur = []
        for i, (x, z) in enumerate(cur):
            px, pz = push[i]
            m = math.hypot(px, pz)
            if m > 0.55:
                px *= 0.55 / m
                pz *= 0.55 / m
            new_cur.append((x + px, z + pz))
        cur = new_cur
    cur = poly
    for _it in range(140):
        cx = sum(p[0] for p in cur) / float(len(cur))
        cz = sum(p[1] for p in cur) / float(len(cur))
        cur = [(p[0] + (cx - p[0]) * 0.035, p[1] + (cz - p[1]) * 0.035) for p in cur]
        if kbk._poly_area_xz(cur) < max(60.0, 0.15 * a0):
            break
        if not _edge_bad(sc, cur, 0.38):
            return cur
    return None


# 384-448 px PBR diffuse + normal + roughness triples per material class.
# Geometry budget freed by the 17-block split makes the full triple affordable on every
# GLB while staying <= 2.12 MiB.  (rough=None only where the source has no rough map.)
_HERO_PBR_MATS = (
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_red_de", "brick_sand_de",
    "roof_clay_de", "roof_slate_de", "roof_metal_de",
    "granite_de", "concrete_block_de", "cobble_cool_de", "concrete_conc",
)
_MID_PBR_MATS = ("plinth_dark_de", "grass", "block_warm_de", "stone_wall_de")


# Cycle 5 texture LOD: 384 px PBR diffuse+normal+roughness triples on all facade/roof/
# ground PBR materials; 448 px kept on the eye-level paver materials; 320 px utility.
# Frees ~0.23 MiB/GLB of image budget for the densified foreground facades, hero
# churches, curbside bays, bike racks, signs & catenary hardware.
_PAVER_448_MATS = ("concrete_block_de", "block_warm_de")
# Slightly brighter, warmer plaster tones (Cycle 4 renders read muddy brown in shadow).
_PLASTER_TINTS = {
    "plaster_cream_de": (1.36, 1.29, 1.14),
    "plaster_warm_de": (1.24, 1.10, 0.97),
    "plaster_grey_de": (0.92, 0.94, 0.97),
}


def _trim_textures(sc):
    for _tk, _sp in list(sc.mat_bank._tex_specs.items()):
        if _sp is None:
            continue
        _sp2 = dict(_sp)
        if _tk in _PAVER_448_MATS:
            _sp2["max_dim"] = 448
        elif _tk in _HERO_PBR_MATS or _tk in _MID_PBR_MATS:
            _sp2["max_dim"] = 384
        else:
            _sp2["max_dim"] = 320
        if _tk in _PLASTER_TINTS:
            _sp2["tint"] = _PLASTER_TINTS[_tk]
        # keep the authentic roughness map (never forcibly None)
        sc.mat_bank._tex_specs[_tk] = _sp2


# ---------------------------------------------------------------------------
# Material / style selection (diversified plaster + pitched roofs)
# ---------------------------------------------------------------------------
def _style_for(b, idx, pid):
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 10.0)
    bidl = str(b.get("id") or "").lower()
    name = str(b.get("name") or "")
    namel = name.lower()
    btype = str(b.get("building_type") or "").lower()

    if "marienkirche" in namel:
        return "plaster_cream_de", "gable", "roof_slate_de", 3, 2.90, ""
    if "kunigundis" in namel:
        return "plaster_cream_de", "gable", "roof_slate_de", 3, 2.90, ""
    if "salzmannfabrik" in namel:
        return "brick_red_de", "flat", "roof_metal_de", 3, 3.15, "ALTE SALZMANNFABRIK"
    if "kesselhaus" in namel:
        return "brick_red_de", "flat", "roof_slate_de", 3, 2.95, "ALTES KESSELHAUS"
    if "babylon" in namel:
        return "concrete_conc", "flat", "roof_metal_de", 6, 3.35, "BABYLON MUSIKBUNKER"
    if "zollamt" in namel:
        return "plaster_cream_de", "hip", "roof_slate_de", 3, 3.30, "ZOLLAMT KASSEL"
    if "sozial-center" in namel:
        return "plaster_warm_de", "flat", "roof_slate_de", 4, 3.05, "SOZIAL-CENTER KASSEL"
    if "staedtische werke" in namel:
        return "plaster_cream_de", "flat", "roof_slate_de", 4, 3.05, "STW NETZ + SERVICE"
    if "koenig baumaschinen" in namel:
        return "plaster_grey_de", "flat", "roof_metal_de", 3, 3.35, "KURT KOENIG BAUMASCHINEN"
    if "porsche" in namel:
        return "plaster_grey_de", "flat", "roof_metal_de", 3, 3.35, "PORSCHE ZENTRUM KASSEL"
    if "lidl" in namel:
        return "plaster_cream_de", "flat", "roof_metal_de", 3, 3.35, "LIDL"
    if "hosseinia" in namel or btype == "mosque":
        return "plaster_warm_de", "flat", "roof_slate_de", 2, 3.30, "HOSSEINIA MOSCHEE"
    if btype == "storage_tank":
        return "plaster_grey_de", "flat", "roof_metal_de", 3, 3.00, ""
    if btype == "church":
        return "plaster_cream_de", "gable", "roof_slate_de", 3, 2.90, ""
    if btype in ("industrial", "warehouse") or area >= 1800.0:
        w = "brick_red_de" if (("brick" in str(b.get("building_material") or "").lower()) or (idx + pid) % 3 == 0) else "plaster_grey_de"
        return w, "flat", ("roof_metal_de" if (idx + pid) % 3 != 0 else "roof_slate_de"), max(2, min(5, int(round((h - 0.55) / 3.3)))), 3.30, ""
    if btype in ("retail", "commercial", "office", "public", "parking", "school") or area >= 700.0:
        w = ["plaster_cream_de", "plaster_grey_de", "plaster_warm_de", "plaster_cream_de"][(idx + pid) % 4]
        return w, "flat", ("roof_slate_de" if (idx + pid) % 2 == 0 else "roof_metal_de"), max(2, min(5, int(round((h - 0.55) / 3.2)))), 3.20, ""
    if h <= 4.4:
        return ("plaster_grey_de" if (idx + pid) % 2 == 0 else "plaster_cream_de"), "flat", ("roof_slate_de" if (idx + pid) % 2 == 0 else "roof_metal_de"), 1, 3.0, ""
    pal = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de", "plaster_cream_de", "plaster_warm_de", "brick_sand_de"]
    w = pal[abs(idx * 7 + pid * 3 + int(abs(float(b.get("cx") or 0.0)) / 7.0)) % len(pal)]
    if h >= 15.0 or area > 950.0:
        return w, "flat", ("roof_slate_de" if (idx + pid) % 2 == 0 else "roof_metal_de"), max(2, min(4, int(round((h - 0.55) / 3.05)))), 3.05, ""
    hsh = (idx * 13 + pid * 7 + int(abs(float(b.get("cx") or 0.0))) // 9) % 10
    if hsh < 6:
        rmat = "roof_clay_de" if (idx + pid) % 7 < 4 else "roof_slate_de"
        return w, "gable", rmat, max(1, min(4, int(round((h - 1.8) / 3.05)))), 3.05, ""
    if hsh < 9:
        rmat = "roof_slate_de" if (idx + pid) % 3 != 0 else "roof_clay_de"
        return w, "hip", rmat, max(1, min(4, int(round((h - 2.0) / 3.05)))), 3.05, ""
    return w, "flat", ("roof_slate_de" if (idx + pid) % 2 == 0 else "roof_metal_de"), max(1, min(4, int(round((h - 0.55) / 3.05)))), 3.05, ""


# ---------------------------------------------------------------------------
# World-aware mesh helpers
# ---------------------------------------------------------------------------
def _oriented_quad(sc, pts_w, mat, ref_w=None, force_up=False, uv_scale=0.5):
    loc = [sc.to_local(*p) for p in pts_w]
    if ref_w is not None:
        rc = sc.to_local(*ref_w)
        a, b, c = loc[0], loc[1], loc[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nn = (e1[1] * e2[2] - e1[2] * e2[1],
              e1[2] * e2[0] - e1[0] * e2[2],
              e1[0] * e2[1] - e1[1] * e2[0])
        cc = ((loc[0][0] + loc[1][0] + loc[2][0] + loc[3][0]) * 0.25,
              (loc[0][1] + loc[1][1] + loc[2][1] + loc[3][1]) * 0.25,
              (loc[0][2] + loc[1][2] + loc[2][2] + loc[3][2]) * 0.25)
        if nn[0] * (cc[0] - rc[0]) + nn[1] * (cc[1] - rc[1]) + nn[2] * (cc[2] - rc[2]) < 0.0:
            loc = [loc[0], loc[3], loc[2], loc[1]]
    sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=uv_scale, force_up=force_up)


def _box_w(sc, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True):
    p0 = sc.to_local(x0, y0, z0)
    p1 = sc.to_local(x1, y1, z1)
    sc.mesh.add_box_world(p0, p1, mat, skip_bottom=skip_bottom)


def _rot_corners(cx, cz, sx, sz, yaw_deg):
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hx, hz = sx * 0.5, sz * 0.5
    out = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        out.append((cx + lx * ca + lz * sa, cz - lx * sa + lz * ca))
    return out


def _rect_dense_clear(sc, cx, cz, sx, sz, yaw_deg, pad=0.0, check_build=True):
    """Dense asphalt (+ optional building AABB) check for an oriented rectangle."""
    L2 = float(sx) + 2.0 * float(pad)
    D2 = float(sz) + 2.0 * float(pad)
    nu = max(3, int(math.ceil(L2 / 0.80)))
    nv = max(3, int(math.ceil(D2 / 0.40)))
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hx, hz = L2 * 0.5, D2 * 0.5
    cs = []
    for iu in range(nu + 1):
        lx = -hx + L2 * iu / float(nu)
        for iv in range(nv + 1):
            lz = -hz + D2 * iv / float(nv)
            wx = cx + lx * ca + lz * sa
            wz = cz - lx * sa + lz * ca
            cs.append((wx, wz))
            if sc.is_asphalt(wx, wz):
                return False
    if check_build:
        xs = [p[0] for p in cs]
        zs = [p[1] for p in cs]
        sx0, sx1, sz0, sz1 = min(xs), max(xs), min(zs), max(zs)
        for brec in sc.building_records:
            bp = brec.footprint
            bxs = [float(p[0]) for p in bp]
            bzs = [float(p[1]) for p in bp]
            if not (sx1 + 0.35 < min(bxs) or sx0 - 0.35 > max(bxs) or sz1 + 0.35 < min(bzs) or sz0 - 0.35 > max(bzs)):
                return False
    return True


def _match_stop_plan(sx, sz):
    for k, v in STOP_PLAN.items():
        if abs(k[0] - sx) <= 0.8 and abs(k[1] - sz) <= 0.8:
            return v
    return None


def _find_prop_spot(sc, wx, wz, r, avoid_circles, rmax=7.0):
    """Find a clear, avoid-circle-free street furniture spot near (wx, wz)."""
    def ok(x, z):
        if not _spot_clear(sc, x, z, r, check_bbox=True):
            return False
        for ax, az, ar in avoid_circles:
            if math.hypot(x - ax, z - az) < ar + r + 0.35:
                return False
        return True
    if ok(wx, wz):
        return (wx, wz)
    best = None
    step = 1.0
    n = int(rmax / step)
    for ix in range(-n, n + 1):
        for iz in range(-n, n + 1):
            x = wx + ix * step
            z = wz + iz * step
            d = math.hypot(ix * step, iz * step)
            if best is not None and d >= best[0]:
                continue
            if ok(x, z):
                best = (d, x, z)
    return (best[1], best[2]) if best is not None else None


def _add_box_prism(sc, cx, cz, sx, sz, yaw_deg, y0, y1, mat, top_mat=None):
    cs = _rot_corners(cx, cz, sx, sz, yaw_deg)
    cy = 0.5 * (y0 + y1)
    ref = (cx, cy, cz)
    for i in range(4):
        p0 = cs[i]
        p1 = cs[(i + 1) % 4]
        pts = [(p0[0], y0, p0[1]), (p1[0], y0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y1, p0[1])]
        _oriented_quad(sc, pts, mat, ref_w=ref)
    top = [(cs[0][0], y1, cs[0][1]), (cs[1][0], y1, cs[1][1]), (cs[2][0], y1, cs[2][1]), (cs[3][0], y1, cs[3][1])]
    _oriented_quad(sc, top, top_mat or mat, force_up=True)
    return cs


def _add_beam(sc, p0w, p1w, r, mat):
    dx, dy, dz = p1w[0] - p0w[0], p1w[1] - p0w[1], p1w[2] - p0w[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    ax = (dx / L, dy / L, dz / L)
    up = (0.0, 1.0, 0.0) if abs(ax[1]) < 0.85 else (1.0, 0.0, 0.0)
    ux = ax[1] * up[2] - ax[2] * up[1]
    uy = ax[2] * up[0] - ax[0] * up[2]
    uz = ax[0] * up[1] - ax[1] * up[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    u = (ux / ul * r, uy / ul * r, uz / ul * r)
    vx = ax[1] * u[2] - ax[2] * u[1]
    vy = ax[2] * u[0] - ax[0] * u[2]
    vz = ax[0] * u[1] - ax[1] * u[0]
    vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
    v = (vx / vl * r, vy / vl * r, vz / vl * r)

    def pt(p, su, sv):
        return (p[0] + u[0] * su + v[0] * sv, p[1] + u[1] * su + v[1] * sv, p[2] + u[2] * su + v[2] * sv)

    ring0 = [pt(p0w, 1, 1), pt(p0w, -1, 1), pt(p0w, -1, -1), pt(p0w, 1, -1)]
    ring1 = [pt(p1w, 1, 1), pt(p1w, -1, 1), pt(p1w, -1, -1), pt(p1w, 1, -1)]
    mid = (0.5 * (p0w[0] + p1w[0]), 0.5 * (p0w[1] + p1w[1]), 0.5 * (p0w[2] + p1w[2]))
    for i in range(4):
        j = (i + 1) % 4
        _oriented_quad(sc, [ring0[i], ring0[j], ring1[j], ring1[i]], mat, ref_w=mid)


# ---------------------------------------------------------------------------
# Lean street-furniture & parked-car helpers (Cycle 4 geometry budget)
# ---------------------------------------------------------------------------
# Audit-resolution (whole-sector, cell_size=8) FSB sampler is created lazily once so
# every prop/car/lamp candidate is validated against the EXACT sampler the auditor uses.
_AUDIT_FSB = None


def _audit_fsb():
    global _AUDIT_FSB
    if _AUDIT_FSB is None:
        try:
            from baunatal_core_fsb_utils import FSBSurfaceSampler
            _AUDIT_FSB = FSBSurfaceSampler(TILES, 8600.0, -5925.0, roi=None, cell_size=8.0)
        except Exception:
            _AUDIT_FSB = False
    return _AUDIT_FSB or None


def _audit_asphalt(wx, wz):
    f = _audit_fsb()
    if f is None:
        return False
    try:
        return bool(f.has_asphalt(wx, wz))
    except Exception:
        return False


def _lean_in_domain(sc, wx, wz, pad=0.4, domain=None):
    if domain is None:
        return True
    x0, x1, z0, z1 = domain
    return (x0 + pad <= wx <= x1 - pad) and (z0 + pad <= wz <= z1 - pad)


def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat, skip_bottom=False):
    p0 = sc.to_local(x0, y0, z0)
    p1 = sc.to_local(x1, y1, z1)
    pmin = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    pmax = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    sc.mesh.add_box_world(pmin, pmax, mat, skip_bottom=skip_bottom)


def _add_oriented_box(sc, cx, cy, cz, sx, sy, sz, yaw, mat, uv_s=0.5, skip_bottom=False, skip_top=False):
    """Rotated local box centered at world (cx, cy, cz). sx along facing, sz across, sy vertical."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw), math.sin(yaw)

    def pt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = pt(-hx, -hy, -hz); b1 = pt(hx, -hy, -hz); b2 = pt(hx, -hy, hz); b3 = pt(-hx, -hy, hz)
    t0 = pt(-hx, hy, -hz); t1 = pt(hx, hy, -hz); t2 = pt(hx, hy, hz); t3 = pt(-hx, hy, hz)
    if not skip_top:
        sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_s, force_up=True)
    if not skip_bottom:
        sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_s)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_s)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_s)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_s)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_s)


def _add_tilted_bar(sc, p0, p1, thick=0.055, depth=0.045, mat="GalvSteelDE"):
    """Two-sided rectangular bar between 3D world points (lean 8 verts / 2 quads)."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    sl = math.hypot(dx, dz)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = -dz / sl, 0.0, dx / sl
    nx = uy * sz - uz * sy
    ny = uz * sx - ux * sz
    nz = ux * sy - uy * sx
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    ht, hd = thick * 0.5, depth * 0.5

    def pt(t, st, sn):
        return sc.to_local(
            x0 + dx * t + sx * hd * st + nx * ht * sn,
            y0 + dy * t + sy * hd * st + ny * ht * sn,
            z0 + dz * t + sz * hd * st + nz * ht * sn,
        )

    c = {}
    for it, t in enumerate((0.0, 1.0)):
        for st in (-1, 1):
            for sn in (-1, 1):
                c[(it, st, sn)] = pt(t, float(st), float(sn))

    def quad(a, b, q, d_, out_dir):
        ls = [a, b, q, d_]
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        wnx, wny, wnz = cnx, cnz, -cny
        if wnx * out_dir[0] + wny * out_dir[1] + wnz * out_dir[2] < 0.0:
            ls = [ls[0], ls[3], ls[2], ls[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*q_) for q_ in ls], mat, smooth=False)

    quad(c[(0, -1, 1)], c[(1, -1, 1)], c[(1, 1, 1)], c[(0, 1, 1)], (nx, ny, nz))
    quad(c[(0, 1, -1)], c[(1, 1, -1)], c[(1, -1, -1)], c[(0, -1, -1)], (-nx, -ny, -nz))


def _add_quad_normal(sc, pts_w, normal_xz, mat, uvs=None):
    """Single-sided quad in world coords with outward horizontal normal (nx, nz)."""
    ls = [sc.to_local(*p) for p in pts_w]
    nx_l, ny_l = normal_xz[0], -normal_xz[1]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*pp) for pp in q]
    sc.mesh.add_face(idxs, mat, uvs=qu, smooth=False)


def _add_visual_car(sc, wx, wz, yaw_deg=90.0, style="wagon", color=(188, 192, 196), domain=None, base_lift=0.0):
    """Lean sculpted parked German car silhouette (~125 tris vs ~996 tris in mapkit):
    double-sided lower body hull, greenhouse glass band, 4 octagonal tires with hub discs
    seated flush on local terrain minimum (0 wheel_sink, 0 levitation).  Validated clear of
    live GM_ASPHALT on the whole-sector audit FSB sampler."""
    if domain is not None and not _lean_in_domain(sc, wx, wz, pad=1.0, domain=domain):
        return False
    cos_y, sin_y = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    half_l = 2.55 if style == "van" else 2.45
    half_w = 1.06
    sample_lz = (-half_w, -0.45, 0.0, 0.45, half_w)
    sample_lx = (-half_l, -1.3, 0.0, 1.3, half_l)
    for ox in sample_lx:
        for oz in sample_lz:
            px = wx + ox * cos_y - oz * sin_y
            pz = wz + ox * sin_y + oz * cos_y
            if sc.is_asphalt(px, pz) or _audit_asphalt(px, pz):
                return False
    paint_rgb = tuple(float(v) / 255.0 for v in color[:3])
    paint_mat = sc.mat_bank.register_car_paint(paint_rgb)
    gy = min(sc.ground_y(wx + ox, wz + oz) for ox in (-1.5, 0.0, 1.5) for oz in (-0.75, 0.0, 0.75)) + float(base_lift)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    if style == "van":
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.90, 1.90, 1.18, 1.86, 0.35, 1.48, -1.48
    elif style == "sedan":
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.42, 1.78, 0.86, 1.44, 0.31, 1.30, -1.26
    else:
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.60, 1.80, 0.90, 1.50, 0.32, 1.36, -1.30

    def P(lx, lz, y):
        return wx + lx * c - lz * s, y, wz + lx * s + lz * c

    hw = W * 0.5
    hL = L * 0.5
    y_bot = wheel_r * 0.88
    secs = [
        (-hL, hw * 0.86, hw * 0.92, y_bot + 0.06, H_cab - 0.06),
        (-hL * 0.45, hw * 0.96, hw * 1.00, y_bot, H_cab),
        (hL * 0.42, hw * 0.96, hw * 1.00, y_bot, H_cab),
        (hL, hw * 0.84, hw * 0.90, y_bot + 0.06, H_cab - 0.10),
    ]
    rings = []
    for (lx, hw_b, hw_t, yb, yt) in secs:
        rings.append([
            P(lx, -hw_b, gy + yb), P(lx, hw_b, gy + yb),
            P(lx, hw_t, gy + yt), P(lx, -hw_t, gy + yt),
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for (fa, fb) in ((0, 1), (1, 2), (2, 3), (3, 0)):
            p0, p1, p2, p3 = r0[fa], r0[fb], r1[fb], r1[fa]
            la, lb, lc, ld = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, paint_mat, uv_scale=0.5)
            if fa != 0:
                sc.mesh.add_quad_auto_uv(ld, lc, lb, la, paint_mat, uv_scale=0.5)
    for end_ring in (rings[0], rings[-1]):
        la, lb, lc, ld = [sc.to_local(*p) for p in end_ring]
        sc.mesh.add_face([sc.mesh.add_vert(*q) for q in (la, lb, lc, ld)], paint_mat, smooth=False)
    cab_x0 = -hL * 0.56 if style != "van" else -hL * 0.72
    cab_x1 = hL * 0.34 if style != "van" else hL * 0.56
    cab_r = [
        (cab_x0 - 0.18, hw * 0.86, hw * 0.68, H_cab + 0.01, H_roof - 0.06),
        (cab_x0 + 0.22, hw * 0.88, hw * 0.76, H_cab + 0.01, H_roof),
        (cab_x1 - 0.30, hw * 0.88, hw * 0.76, H_cab + 0.01, H_roof),
        (cab_x1 + 0.10, hw * 0.84, hw * 0.66, H_cab - 0.02, H_roof - 0.12),
    ]
    crings = []
    for (lx, hwb, hwt, yb, yt) in cab_r:
        crings.append([
            P(lx, -hwb, gy + yb + 0.02), P(lx, hwb, gy + yb + 0.02),
            P(lx, hwt, gy + yt), P(lx, -hwt, gy + yt),
        ])
    for i in range(len(crings) - 1):
        r0, r1 = crings[i], crings[i + 1]
        for (fa, fb, mat) in ((1, 2, "THA7WindowAtlasDE"), (3, 0, "THA7WindowAtlasDE"), (2, 3, paint_mat)):
            p0, p1, p2, p3 = r0[fa], r0[fb], r1[fb], r1[fa]
            la, lb, lc, ld = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.5)
    for (r_a, r_b) in ((crings[-2], crings[-1]), (crings[0], crings[1])):
        p0, p1, p2, p3 = r_a[2], r_a[3], r_b[3], r_b[2]
        la, lb, lc, ld = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        sc.mesh.add_quad_auto_uv(la, lb, lc, ld, "THA7WindowAtlasDE", uv_scale=0.5)
    # 4 lean 8-seg wheels seated flush at gy
    for wx_off in (wb_f, wb_r):
        for side in (-1.0, 1.0):
            lz_w = side * (hw - 0.04)
            wc_x, _, wc_z = P(wx_off, lz_w, gy + wheel_r)
            nxc, nzc = -s * side, c * side
            for cap_side, d_off, r_c, m_c in ((1.0, 0.105, wheel_r, "CarTireDE"), (1.0, 0.114, wheel_r * 0.54, "CarRimDE")):
                ring = []
                for k_i in range(8):
                    ang = math.tau * k_i / 8.0
                    du = math.cos(ang) * r_c
                    dv = math.sin(ang) * r_c
                    px_w = wc_x + du * c + nxc * (d_off * cap_side)
                    pz_w = wc_z + du * s + nzc * (d_off * cap_side)
                    ring.append(sc.to_local(px_w, gy + wheel_r + dv, pz_w))
                ctr_l = sc.to_local(wc_x + nxc * (d_off + 0.008) * cap_side, gy + wheel_r, wc_z + nzc * (d_off + 0.008) * cap_side)
                c_idx = sc.mesh.add_vert(*ctr_l)
                for k_i in range(8):
                    kn = (k_i + 1) % 8
                    v0 = sc.mesh.add_vert(*ring[k_i])
                    v1 = sc.mesh.add_vert(*ring[kn])
                    idxs = (c_idx, v0, v1) if cap_side > 0 else (c_idx, v1, v0)
                    sc.mesh.add_face(idxs, m_c, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    return True


def _add_lean_planter(sc, px, pz, radius=0.74, height=0.60, seed=42):
    """Hexagonal precast concrete planter with dark soil and botanical leaf cards (86 verts)."""
    gy = sc.ground_y(px, pz)
    R = float(radius)
    H = float(height)
    phase = math.radians(30.0)
    r_bot, r_top = R * 0.72, R
    y_base, y_top, y_soil = gy - 0.40, gy + H, gy + H - 0.10
    br, tr, ir = [], [], []
    for k in range(6):
        ang = phase + k * (math.tau / 6.0)
        ca, sa = math.cos(ang), math.sin(ang)
        br.append(sc.to_local(px + ca * r_bot, y_base, pz + sa * r_bot))
        tr.append(sc.to_local(px + ca * r_top, y_top, pz + sa * r_top))
        ir.append(sc.to_local(px + ca * (r_top * 0.84), y_top - 0.04, pz + sa * (r_top * 0.84)))
    for k in range(6):
        kn = (k + 1) % 6
        a, b, c_, d = br[k], br[kn], tr[kn], tr[k]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        ang_mid = phase + (k + 0.5) * (math.tau / 6.0)
        pts = (a, b, c_, d) if (cnx * math.cos(ang_mid) + cny * (-math.sin(ang_mid)) >= 0.0) else (a, d, c_, b)
        sc.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], "concrete_conc", uv_scale=0.45)
        sc.mesh.add_quad_auto_uv(tr[k], tr[kn], ir[kn], ir[k], "concrete_conc", uv_scale=0.45, force_up=True)
    soil_c = sc.to_local(px, y_soil, pz)
    sp = [sc.to_local(px + math.cos(phase + k * math.tau / 6.0) * (r_top * 0.80), y_soil, pz + math.sin(phase + k * math.tau / 6.0) * (r_top * 0.80)) for k in range(6)]
    for k in range(6):
        sc.mesh.add_face([sc.mesh.add_vert(*soil_c), sc.mesh.add_vert(*sp[k]), sc.mesh.add_vert(*sp[(k + 1) % 6])],
                         "plinth_dark_de", uvs=[(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)], smooth=False)
    for i_c in range(4):
        ang_c = math.pi * i_c / 4.0 + 0.2
        tilt_c = 0.26 + 0.05 * i_c
        cy, sy = math.cos(ang_c), math.sin(ang_c)
        ct, st = math.cos(tilt_c), math.sin(tilt_c)
        u_vec = (cy * ct, sy * ct, st)
        up_u, up_v, up_w = -st * cy, -st * sy, ct
        v_vec = (-sy * 0.78 + up_u * 0.54, cy * 0.78 + up_v * 0.54, up_w * 0.54)
        c_loc = sc.to_local(px + 0.08 * (i_c - 1.5), gy + H + 0.22, pz - 0.05 * (i_c - 1))
        sc.add_foliage_card(c_loc, u_vec, v_vec, 0.50, 0.42,
                            mat_name=("BotanicalLeafMaskDE" if i_c % 2 == 0 else "BotanicalLeafDarkDE"))
    return True


def _add_lean_bench(sc, px, pz, yaw_deg=0.0, length=1.80):
    """Galvanized steel + timber park bench (lean ~120 verts; FurnDE_Timber texture)."""
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    if "FurnDE_Timber" not in sc.mat_bank._proc_files:
        sc.mat_bank._proc_files["FurnDE_Timber"] = os.path.join(
            "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache",
            "furnde_timber.jpg",
        )
    gy = min(sc.ground_y(px + ox, pz + oz) for ox in (-0.75, 0.0, 0.75) for oz in (-0.32, 0.0, 0.32))
    hl = float(length) * 0.5
    frame_xs = (-hl + 0.22, hl - 0.22)
    yaw = math.radians(float(yaw_deg))
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, lz, y):
        return (px + lx * c - lz * s, y, pz + lx * s + lz * c)

    def bar(lx0, lz0, y0, lx1, lz1, y1, thick, depth, mat):
        _add_tilted_bar(sc, P(lx0, lz0, y0), P(lx1, lz1, y1), thick=thick, depth=depth, mat=mat)

    for fx in frame_xs:
        for lz_f in (-0.21, 0.21):
            wx_f, _, wz_f = P(fx, lz_f, gy)
            _add_world_box(sc, wx_f - 0.08, wx_f + 0.08, gy - 0.35, gy + 0.06, wz_f - 0.08, wz_f + 0.08, "concrete_conc")
        for lz_f in (-0.20, 0.21):
            bar(fx, lz_f, gy + 0.05, fx, lz_f, gy + 0.44, 0.042, 0.042, "GalvSteelDE")
        bar(fx, -0.20, gy + 0.43, fx, 0.22, gy + 0.43, 0.044, 0.044, "GalvSteelDE")
        bar(fx, -0.24, gy + 0.64, fx, 0.20, gy + 0.64, 0.036, 0.036, "GalvSteelDE")
        bar(fx, 0.20, gy + 0.43, fx, 0.20, gy + 0.64, 0.036, 0.036, "GalvSteelDE")
        bar(fx, -0.19, gy + 0.43, fx, -0.29, gy + 0.88, 0.042, 0.042, "GalvSteelDE")
    for i_sl in range(3):
        lz_s = -0.15 + i_sl * 0.15
        wx_s, _, wz_s = P(0.0, lz_s, gy + 0.47)
        _add_oriented_box(sc, wx_s, gy + 0.47, wz_s, float(length) - 0.06, 0.032, 0.12, yaw, "FurnDE_Timber", uv_s=0.75)
    for i_bk in range(2):
        frac = i_bk / 1.0
        y_b = gy + 0.66 + frac * 0.18
        lz_b = -0.235 - frac * 0.085
        wx_b, _, wz_b = P(0.0, lz_b, y_b)
        _add_oriented_box(sc, wx_b, y_b, wz_b, float(length) - 0.06, 0.085, 0.034, yaw, "FurnDE_Timber", uv_s=0.75)
    return True


def _add_lean_glass_bank(sc, px, pz, yaw_deg=0.0, bins=("weiss", "gruen", "braun")):
    """Lean round-igloo glass recycling bank (~100 tris/bin): domed 8-seg fiberglass bodies
    with dark skirt, crane neck, drop-chute recess and solid colour label band.  0 texture cost."""
    import random as _random
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    if "FurnDE_Timber" not in sc.mat_bank._proc_files:
        sc.mat_bank._proc_files["FurnDE_Timber"] = os.path.join(
            "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache",
            "furnde_timber.jpg",
        )
    gy_vals = [sc.ground_y(px + ox, pz + oz) for ox in (-1.8, 0.0, 1.8) for oz in (-0.7, 0.0, 0.7)]
    gy = min(gy_vals)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, lz, y):
        return px + lx * c - lz * s, y, pz + lx * s + lz * c

    px_p, _, pz_p = P(0.0, 0.0, gy)
    _add_oriented_box(sc, px_p, gy - 0.25, pz_p, len(bins) * 1.16 + 0.34, 0.68, 1.12, rad, "concrete_conc", uv_s=0.6)
    bin_mats = {"weiss": "FurnDE_GlassWhite", "white": "FurnDE_GlassWhite",
                "braun": "FurnDE_GlassBrown", "brown": "FurnDE_GlassBrown",
                "gruen": "FurnDE_GlassGreen", "green": "FurnDE_GlassGreen"}
    segs = 8
    pitch = 1.16
    for bi, bk in enumerate(bins):
        bmat = bin_mats.get(str(bk).lower(), "FurnDE_GlassWhite")
        lx_b = (bi - (len(bins) - 1) * 0.5) * pitch
        wx_b, _, wz_b = P(lx_b, 0.0, gy)
        rings = [(0.06, 0.50, 0.42), (0.44, 0.56, 0.47), (0.90, 0.50, 0.42), (1.22, 0.30, 0.25), (1.36, 0.13, 0.11)]
        ring_pts = []
        for (hh, rx, ry) in rings:
            pts = []
            for i in range(segs):
                ang = math.tau * i / segs
                wx_r, _, wz_r = P(lx_b + math.cos(ang) * rx, math.sin(ang) * ry, gy + hh)
                pts.append(sc.to_local(wx_r, gy + hh, wz_r))
            ring_pts.append(pts)
        skirt_bot = []
        for i in range(segs):
            ang = math.tau * i / segs
            wx_r, _, wz_r = P(lx_b + math.cos(ang) * 0.47, math.sin(ang) * 0.40, gy - 0.05)
            skirt_bot.append(sc.to_local(wx_r, gy - 0.05, wz_r))
        for layer, (ra, rb, mat) in enumerate((
            (skirt_bot, ring_pts[0], "FurnDE_AnthraciteSteel"),
            (ring_pts[0], ring_pts[1], bmat),
            (ring_pts[1], ring_pts[2], bmat),
            (ring_pts[2], ring_pts[3], bmat),
            (ring_pts[3], ring_pts[4], bmat),
        )):
            for i in range(segs):
                jn = (i + 1) % segs
                a, b, q, d = ra[i], ra[jn], rb[jn], rb[i]
                ang_mid = math.tau * (i + 0.5) / segs
                # local outward radial at mid-angle (world +x -> local +x, world +z -> local -y)
                out_x, out_y = math.cos(ang_mid), -math.sin(ang_mid)
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                pts_q = (a, b, q, d) if (cnx * out_x + cny * out_y >= 0.0) else (a, d, q, b)
                idxs = [sc.mesh.add_vert(*pp) for pp in pts_q]
                sc.mesh.add_face(idxs, mat, uvs=[(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, 1.0), (i / segs, 1.0)], smooth=False)
        _add_oriented_box(sc, wx_b, gy + 1.39, wz_b, 0.25, 0.08, 0.22, rad, "FurnDE_AnthraciteSteel", uv_s=0.5)
        wx_f, _, wz_f = P(lx_b, 0.432, gy)
        _add_oriented_box(sc, wx_f, gy + 0.88, wz_f, 0.36, 0.19, 0.045, rad, "FurnDE_RubberBlack", uv_s=0.5)
        wx_l, _, wz_l = P(lx_b, 0.445, gy)
        _add_oriented_box(sc, wx_l, gy + 0.36, wz_l, 0.46, 0.34, 0.035, rad, "FurnDE_WhiteReflective", uv_s=0.5, skip_bottom=True)
    return True


def _add_lean_nvv_pylon(sc, px, pz, yaw_deg=0.0, height=3.35, with_timetable=True, with_bin=True, domain=None):
    """Lean NVV/KVG Haltestelle stop pylon (~90 tris): buried pole on concrete foot,
    10-seg H-sign disc (FurnDE_HSign texture), blue route sub-plate, timetable vitrine, bin."""
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    gy = sc.ground_y(px, pz)
    lx, ly, _ = sc.to_local(px, gy, pz)
    z_bot = sc.to_local(px, gy - 0.35, pz)[2]
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.43, 0.12, "concrete_conc", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.43, sc.to_local(px, gy + height, pz)[2], 0.042, "GalvSteelDE", segs=6, cap_top=True)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(right, y):
        return px + 0.045 * c + right * s, y, pz + 0.045 * s - right * c

    cy_sign = gy + height - 0.32
    for (d_off, r_d, mat, uv_mode) in ((-0.022, 0.29, "SignBackDE", "back"), (0.010, 0.29, "FurnDE_HSign", "sign")):
        ctr = sc.to_local(px + (0.045 + d_off) * c, cy_sign, pz + (0.045 + d_off) * s)
        ring_pts = []
        for k_i in range(10):
            ang = math.tau * k_i / 10.0
            rx_w = math.cos(ang) * r_d * s
            ry_w = -math.cos(ang) * r_d * c
            p_w = (px + (0.045 + d_off) * c + rx_w, cy_sign + math.sin(ang) * r_d, pz + (0.045 + d_off) * s + ry_w)
            ring_pts.append(sc.to_local(*p_w))
        for k_i in range(10):
            kn = (k_i + 1) % 10
            a0, a1 = math.tau * k_i / 10.0, math.tau * kn / 10.0
            uvs = [(0.5, 0.5), (0.5 + 0.48 * math.cos(a0), 0.5 + 0.48 * math.sin(a0)), (0.5 + 0.48 * math.cos(a1), 0.5 + 0.48 * math.sin(a1))]
            if mat == "SignBackDE":
                uvs = [(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)]
            if mat == "FurnDE_HSign":
                l0, l1, l2 = ctr, ring_pts[k_i], ring_pts[kn]
                e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
                e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                if cnx * c + cny * (-s) < 0.0:
                    idxs = [sc.mesh.add_vert(*l0), sc.mesh.add_vert(*l2), sc.mesh.add_vert(*l1)]
                    uvs = [uvs[0], uvs[2], uvs[1]]
                else:
                    idxs = [sc.mesh.add_vert(*l0), sc.mesh.add_vert(*l1), sc.mesh.add_vert(*l2)]
            else:
                idxs = [sc.mesh.add_vert(*ctr), sc.mesh.add_vert(*ring_pts[k_i]), sc.mesh.add_vert(*ring_pts[kn])]
            sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    cy_sub = gy + 2.32
    _add_oriented_box(sc, px + 0.045 * c, cy_sub, pz + 0.045 * s, 0.024, 0.14, 0.50, rad, "FurnDE_GlassGreen", uv_s=0.5)
    if with_timetable:
        cy_tt = gy + 1.44
        _add_oriented_box(sc, px + 0.045 * c, cy_tt, pz + 0.045 * s, 0.062, 0.72, 0.50, rad, "FurnDE_AnthraciteSteel", uv_s=0.5)
        p_t0, p_t1, p_t2, p_t3 = P(-0.22, cy_tt - 0.31), P(0.22, cy_tt - 0.31), P(0.22, cy_tt + 0.31), P(-0.22, cy_tt + 0.31)
        _add_quad_normal(sc, (p_t0, p_t1, p_t2, p_t3), (c, s), "FurnDE_NVV_Timetable", [(0, 0), (1, 0), (1, 1), (0, 1)])
    if with_bin:
        bx, bz = px + 0.15 * c, pz + 0.15 * s
        lbx, lby, _ = sc.to_local(bx, gy, bz)
        cz0, cz1, cz2 = sc.to_local(bx, gy + 0.52, bz)[2], sc.to_local(bx, gy + 0.86, bz)[2], sc.to_local(bx, gy + 0.92, bz)[2]
        sc.mesh.add_cylinder_world(lbx, lby, cz0, cz1, 0.115, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
        sc.mesh.add_cylinder_world(lbx, lby, cz1, cz2, 0.125, "RedSteelDE", segs=6, cap_top=True)
    return True


def _add_lean_privet_row(sc, pts_xz, height=1.15, width=0.76, seed=77, pitch=0.85):
    """Low trimmed privet shrub row from alphaMode=MASK foliage cards (~12 tris/m) using
    BotanicalLeafMaskDE / BotanicalLeafDarkDE; grounded skirt (no levitation)."""
    import random as _random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    rng = _random.Random(int(seed))
    n_st = 0
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.3:
            continue
        dx, dz = (x1 - x0) / seg, (z1 - z0) / seg
        nx, nz = -dz, dx
        n_s = max(1, int(math.ceil(seg / pitch)))
        for k in range(n_s + 1):
            t = k / float(n_s)
            wx, wz = x0 + dx * seg * t, z0 + dz * seg * t
            if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                continue
            gy = sc.ground_y(wx, wz)
            h_c = height * (0.94 + 0.08 * math.sin(k * 0.9 + seed))
            # ground-hugging dark leaf skirt (2 crossed cards per station, 0.15 m above ground)
            for yaw_off, mat_c, sz in ((0.0, "BotanicalLeafMaskDE", 1.12), (math.pi * 0.50, "BotanicalLeafDarkDE", 1.08)):
                ang_c = math.atan2(-dz, dx) + yaw_off + rng.uniform(-0.18, 0.18)
                tilt_c = 0.22 + rng.uniform(-0.08, 0.08)
                cy, sy = math.cos(ang_c), math.sin(ang_c)
                ct, st = math.cos(tilt_c), math.sin(tilt_c)
                u_vec = (cy * ct, sy * ct, st)
                up_u, up_v, up_w = -st * cy, -st * sy, ct
                v_vec = (-sy * 0.80 + up_u * 0.52, cy * 0.80 + up_v * 0.52, up_w * 0.52)
                c_loc = sc.to_local(wx + nx * rng.uniform(-0.10, 0.10), gy + h_c * 0.50, wz + nz * rng.uniform(-0.10, 0.10))
                sc.add_foliage_card(c_loc, u_vec, v_vec, sz * 0.52, h_c * 0.62, mat_name=mat_c)
            n_st += 1
    return n_st


def _add_bike_rack(sc, cx, cz, yaw_deg=0.0, n_hoops=2, with_bike=False):
    """Lean steel bicycle stand: inverted-U galvanized hoops with buried legs (~48 tris/hoop)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    made = 0
    for k in range(n_hoops):
        lz_off = (k - (n_hoops - 1) * 0.5) * 0.72
        hx = cx - lz_off * s
        hz = cz + lz_off * c
        gy_p = sc.ground_y(hx, hz)
        for side in (-1.0, 1.0):
            wx = hx - side * 0.34 * s
            wz = hz + side * 0.34 * c
            _add_world_box(sc, wx - 0.026, wx + 0.026, gy_p - 0.45, gy_p + 0.80, wz - 0.026, wz + 0.026, "GalvSteelDE")
        _add_oriented_box(sc, hx, gy_p + 0.80, hz, 0.052, 0.052, 0.74, rad, "GalvSteelDE", uv_s=0.5)
        made += 1
    if with_bike and made > 0:
        bx = cx + 0.10 * c
        bz = cz + 0.10 * s
        gy_b = sc.ground_y(bx, bz)
        dx_b, dz_b = -s, c
        for along in (-0.46, 0.46):
            wx = bx + along * dx_b
            wz = bz + along * dz_b
            _add_tilted_bar(sc, (wx - 0.30 * dx_b, gy_b + 0.32, wz - 0.30 * dz_b), (wx + 0.30 * dx_b, gy_b + 0.32, wz + 0.30 * dz_b), 0.22, 0.045, "CarTireDE")
        _add_tilted_bar(sc, (bx - 0.42 * dx_b, gy_b + 0.62, bz - 0.42 * dz_b), (bx + 0.10 * dx_b, gy_b + 0.64, bz + 0.10 * dz_b), 0.036, 0.036, "RedSteelDE")
        _add_tilted_bar(sc, (bx + 0.10 * dx_b, gy_b + 0.64, bz + 0.10 * dz_b), (bx + 0.36 * dx_b, gy_b + 0.88, bz + 0.36 * dz_b), 0.036, 0.036, "RedSteelDE")
    return made


def _add_lean_lamp(sc, wx, wz, height=8.0, axis=(1.0, 0.0)):
    """Lean German galvanized LED street lamp (~58 verts vs 129 in props.add_lamp_row):
    concrete foot, tapered pole, outreach arm beam and luminaire head. Registers in
    sc.lamp_positions (dedup >= 16 m)."""
    if not sc.register_lamp(wx, wz, min_dedup_m=16.0):
        return False
    gy = sc.ground_y(wx, wz)
    lx, ly, _ = sc.to_local(wx, gy, wz)
    z_gy = sc.to_local(wx, gy, wz)[2]
    sc.mesh.add_cylinder_world(lx, ly, z_gy - 0.35, z_gy + 0.14, 0.145, "concrete_conc", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_gy + 0.14, sc.to_local(wx, gy + height, wz)[2], 0.068, "GalvSteelDE", segs=6, cap_top=False)
    ax, az = axis
    al = math.hypot(ax, az) or 1.0
    ax, az = ax / al, az / al
    head_x = wx + ax * 1.45
    head_z = wz + az * 1.45
    _add_tilted_bar(sc, (wx, gy + height - 0.02, wz), (head_x, gy + height + 0.16, head_z), 0.055, 0.055, "GalvSteelDE")
    yaw = math.degrees(math.atan2(az, ax))
    _add_oriented_box(sc, head_x, gy + height + 0.14, head_z, 0.66, 0.14, 0.28, math.radians(yaw), "plinth_dark_de", uv_s=0.5)
    return True


def _add_lean_bollard(sc, px, pz):
    """Lean German StVO drop-post bollard (~36 verts vs 456 in furniture_de): dark steel
    6-seg post with buried skirt, cap and reflective red band."""
    gy = sc.ground_y(px, pz)
    lx, ly, _ = sc.to_local(px, gy, pz)
    z0 = sc.to_local(px, gy - 0.35, pz)[2]
    z1 = sc.to_local(px, gy + 0.86, pz)[2]
    sc.mesh.add_cylinder_world(lx, ly, z0, z1, 0.056, "DarkMetalFrameDE", segs=6, cap_top=True)
    zb0 = sc.to_local(px, gy + 0.68, pz)[2]
    zb1 = sc.to_local(px, gy + 0.80, pz)[2]
    sc.mesh.add_cylinder_world(lx, ly, zb0, zb1, 0.061, "RedSteelDE", segs=6, cap_top=False)
    return True


def _add_lean_postbox(sc, px, pz, yaw_deg=0.0):
    """Lean iconic yellow Deutsche Post mailbox (~70 verts vs 810 in furniture_de):
    dark pedestal, yellow body, sloped cap, dark mail slot recess and white plate."""
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    gy = sc.ground_y(px, pz)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    _add_oriented_box(sc, px, gy + 0.15, pz, 0.24, 0.80, 0.24, rad, "FurnDE_AnthraciteSteel", uv_s=0.5, skip_bottom=True)
    _add_oriented_box(sc, px, gy + 1.02, pz, 0.52, 0.86, 0.44, rad, "FurnDE_PostYellow", uv_s=0.5, skip_bottom=True)
    _add_oriented_box(sc, px, gy + 1.49, pz, 0.58, 0.09, 0.50, rad, "FurnDE_PostYellow", uv_s=0.5, skip_bottom=True)
    _add_oriented_box(sc, px + 0.268 * c, gy + 1.16, pz + 0.268 * s, 0.03, 0.06, 0.30, rad, "FurnDE_AnthraciteSteel", uv_s=0.5, skip_bottom=True)
    _add_oriented_box(sc, px + 0.268 * c, gy + 0.80, pz + 0.268 * s, 0.025, 0.16, 0.26, rad, "FurnDE_WhiteReflective", uv_s=0.5, skip_bottom=True)
    return True


def _add_road_patch_walk(sc, cx, cz, L, W, yaw_deg, mat="cobble_cool_de", lift=0.016):
    """Terrain-conforming flush paving strip / parking forecourt apron (2x4 grid, 8 quads)
    sitting <= +0.025 m above the live FSB surface, strictly off GM_ASPHALT.
    Also emits painted white stall dividers (RM_WireStripeDE decal at +0.020 m)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    nu = max(2, int(round(L / 3.0)))
    nv = 2
    inv_uv = 1.0 / sc.mesh.uv_meters

    def wp(u, v):
        lx = -L * 0.5 + u * L
        lz = -W * 0.5 + v * W
        return cx + lx * c - lz * s, cz + lx * s + lz * c

    grid = []
    for iu in range(nu + 1):
        row = []
        for iv in range(nv + 1):
            wx, wz = wp(iu / float(nu), iv / float(nv))
            gy = sc.ground_y(wx, wz)
            row.append((wx, gy + lift, wz))
        grid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            p00, p10, p11, p01 = grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]
            locs = [sc.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=False)
            else:
                sc.mesh.add_face([sc.mesh.add_vert(*locs[k]) for k in (0, 3, 2, 1)], mat,
                                 uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)
    return grid


def _emit_stall_stripes(sc, cx, cz, L, W, yaw_deg, n_bays):
    """Painted white stall dividers + front line as RM_WireStripeDE decals (exempt from road_hits,
    sits +0.020 m above local ground)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, lz):
        return cx + lx * c - lz * s, cz + lx * s + lz * c

    def quad_line(lx0, lz0, lx1, lz1, half_w):
        dx, dz = lx1 - lx0, lz1 - lz0
        dl = math.hypot(dx, dz)
        if dl < 0.2:
            return
        px, pz = -dz / dl * half_w, dx / dl * half_w
        pts_l = []
        for (lx, lz) in ((lx0 - px, lz0 - pz), (lx1 - px, lz1 - pz), (lx1 + px, lz1 + pz), (lx0 + px, lz0 + pz)):
            wx, wz = wp(lx, lz)
            gy = sc.ground_y(wx, wz)
            pts_l.append(sc.to_local(wx, gy + 0.026, wz))
        e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1])
        e2 = (pts_l[3][0] - pts_l[0][0], pts_l[3][1] - pts_l[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        idxs = [sc.mesh.add_vert(*p) for p in pts_l]
        sc.mesh.add_face(idxs, "RM_WireStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    bay_w = L / float(n_bays)
    for k in range(n_bays + 1):
        lx = -L * 0.5 + bay_w * k
        quad_line(lx, -W * 0.5 + 0.10, lx, W * 0.5 - 0.10, 0.055)
    quad_line(-L * 0.5, W * 0.5 - 0.14, L * 0.5, W * 0.5 - 0.14, 0.055)
    return n_bays + 1


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Cycle 5: bespoke PIL sign / striped awning textures + FG facade helpers
# ---------------------------------------------------------------------------
_K_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_AWN_SCHEMES = {
    "red": ((168, 36, 34), (244, 238, 224)),
    "green": ((30, 92, 58), (242, 238, 222)),
    "blue": ((28, 68, 122), (240, 240, 236)),
    "burgundy": ((112, 22, 38), (238, 230, 214)),
    "orange": ((198, 102, 20), (250, 244, 228)),
}


def _k_font(size):
    try:
        if os.path.exists(_K_FONT_BOLD):
            return _pil_font.truetype(_K_FONT_BOLD, int(size))
    except Exception:
        pass
    return _pil_font.load_default()


def _save_base_jpeg(im, path, quality=86):
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    rgb.save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {path}"
    return path


def _ks_sign_key(sc, text, scheme="dark"):
    """Wide aspect-correct PIL shop fascia sign texture (512x72 -> 7.1:1)."""
    txt = str(text).upper()
    pal = {
        "dark": ((22, 30, 38), (246, 244, 236)),
        "white": ((242, 240, 234), (26, 32, 40)),
        "red": ((146, 28, 28), (250, 246, 238)),
        "green": ((24, 86, 54), (248, 246, 236)),
        "blue": ((24, 62, 112), (246, 246, 244)),
        "gold": ((186, 146, 34), (28, 26, 20)),
    }
    bg, fg = pal.get(scheme, pal["dark"])
    key = "ShopSign_ks043_" + __import__("hashlib").md5(f"{txt}|{scheme}|v5".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 72
        im = _pil_image.new("RGB", (W, H), bg)
        dr = _pil_draw.ImageDraw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg, width=2)
        fsize = 50 if len(txt) <= 18 else (42 if len(txt) <= 24 else 34)
        font = _k_font(fsize)
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), txt, font=font, fill=fg)
        _save_base_jpeg(im, path, quality=88)
    return key


def _ks_blade_key(sc, text, scheme="dark"):
    """Compact 192x120 (1.6:1) double-sided blade lightbox sign texture."""
    txt = str(text).upper()
    pal = {
        "dark": ((24, 32, 40), (248, 244, 230)),
        "red": ((146, 28, 28), (252, 248, 240)),
        "green": ((24, 86, 54), (250, 248, 238)),
        "blue": ((24, 62, 112), (248, 248, 244)),
        "white": ((244, 242, 236), (26, 32, 40)),
    }
    bg, fg = pal.get(scheme, pal["dark"])
    key = "ShopSign_ks043_bld_" + __import__("hashlib").md5(f"{txt}|{scheme}|v5".encode("utf-8")).hexdigest()[:8]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 192, 120
        im = _pil_image.new("RGB", (W, H), bg)
        dr = _pil_draw.ImageDraw(im)
        dr.rectangle([4, 4, W - 5, H - 5], outline=fg, width=3)
        dr.rectangle([10, 10, W - 11, H - 11], outline=tuple(int(c * 0.72) for c in fg), width=1)
        words = txt.split()
        if len(txt) > 11 and len(words) > 1:
            mid = len(words) // 2
            lines = [" ".join(words[:mid]), " ".join(words[mid:])]
        else:
            lines = [txt]
        fsize = 42 if len(lines) == 1 and len(txt) <= 6 else (32 if len(lines) == 1 else 27)
        font = _k_font(fsize)
        for li, ln in enumerate(lines):
            bb = dr.textbbox((0, 0), ln, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            cy = H // 2 + (li - (len(lines) - 1) * 0.5) * (fsize + 8)
            dr.text(((W - tw) // 2 - bb[0], int(cy - th // 2 - bb[1])), ln, font=font, fill=fg)
        _save_base_jpeg(im, path, quality=88)
    return key


def _ks_display_key(sc, variant=0):
    """Warm, brightly lit shop-window display texture (shelves, products, posters) so
    ground-floor storefronts never read as black glass voids at close range."""
    key = f"ShopSign_ks043_disp_{variant}"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W = H = 256
        im = _pil_image.new("RGB", (W, H), (205, 190, 164))
        dr = _pil_draw.ImageDraw(im)
        # warm ceiling glow band
        for y in range(0, 46):
            f = 0.82 + 0.18 * (y / 46.0)
            dr.rectangle([0, y, W, y + 1], fill=(int(250 * f), int(238 * f), int(208 * f)))
        # top signage / poster panels
        posters = [
            ((14, 8, 112, 40), (196, 40, 36), (250, 244, 230)),
            ((128, 8, 244, 40), (30, 76, 132), (246, 244, 236)),
            ((16, 86, 84, 122), (246, 242, 228), (40, 60, 80)),
            ((170, 86, 242, 122), (222, 170, 36), (30, 30, 30)),
        ]
        for (box, bgc, fgc) in posters[(variant % 2)::2] if variant % 2 else posters:
            dr.rectangle(box, fill=bgc)
            x0, y0, x1, y1 = box
            for li in range(2):
                yy = y0 + 6 + li * 11
                dr.rectangle([x0 + 6, yy, x1 - 12 - li * 14, yy + 4], fill=fgc)
        seed = (variant * 7919 + 1013) & 0x7FFFFFFF

        def rnd():
            nonlocal seed
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            return seed / float(0x7FFFFFFF)

        pal = [
            (186, 44, 40), (36, 112, 62), (34, 78, 142), (224, 174, 44), (238, 234, 224),
            (120, 62, 34), (204, 104, 36), (76, 140, 172), (214, 130, 150), (54, 54, 60),
        ]
        # 3 shelves with rows of colourful goods
        for si, ys in enumerate((84, 142, 198)):
            dr.rectangle([0, ys, W, ys + 8], fill=(112, 78, 48))
            dr.rectangle([0, ys + 8, W, ys + 12], fill=(64, 44, 28))
            x = 4 + int(rnd() * 8)
            while x < W - 8:
                bw = 8 + int(rnd() * 12)
                bh = 16 + int(rnd() * 26)
                col = pal[int(rnd() * len(pal)) % len(pal)]
                dr.rectangle([x, ys - bh, min(W - 3, x + bw), ys], fill=col)
                if rnd() > 0.55:
                    dr.rectangle([x + 2, ys - bh + 4, min(W - 5, x + bw - 2), ys - bh + 8],
                                 fill=(min(255, col[0] + 70), min(255, col[1] + 70), min(255, col[2] + 70)))
                x += bw + 2 + int(rnd() * 5)
        # floor strip
        dr.rectangle([0, H - 18, W, H], fill=(138, 108, 78))
        _save_base_jpeg(im, path, quality=86)
    return key


def _emit_shop_display_panels(sc, fr, u0, u1, y0, y1, d, n_bays, seed=0):
    """Bright retail display panels inset into each glazing bay (in front of dark THA7
    glass, behind the shopfront mullions)."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def W(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    w = u1 - u0
    if w < 1.0 or n_bays < 1 or y1 - y0 < 0.6:
        return 0
    bay_w = w / float(n_bays)
    n = 0
    for k in range(n_bays):
        bu0 = u0 + k * bay_w + 0.12
        bu1 = u0 + (k + 1) * bay_w - 0.12
        if bu1 - bu0 < 0.45:
            continue
        key = _ks_display_key(sc, (seed + k) % 3)
        _add_tex_quad(
            sc,
            [W(bu0, y0, d), W(bu1, y0, d), W(bu1, y1, d), W(bu0, y1, d)],
            key, (nx, nz), uv_pts=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        )
        n += 1
    return n


def _ks_curtain_key(sc):
    """Cycle 8: pleated semi-sheer curtain texture (64x64, pale vertical folds)."""
    key = "ShopSign_ks043_curtain"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = _pil_image.new("RGB", (64, 64), (226, 220, 204))
        dr = _pil_draw.ImageDraw(im)
        for x in range(64):
            m = x % 8
            f = 1.03 if m in (1, 2, 3) else (0.82 if m in (6, 7) else 0.94)
            dr.line([(x, 0), (x, 63)], fill=(int(226 * f), int(220 * f), int(204 * f)))
        _save_base_jpeg(im, path, quality=86)
    return key


def _ks_blind_key(sc, variant=0):
    """Cycle 7: horizontal-slat roller blind (raffstore) texture with soft shading
    bands and a bottom rail; 128x128 JPEG, two colour variants (cream / grey)."""
    key = f"ShopSign_ks043_blind_{variant}"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        base = (206, 196, 172) if variant == 0 else (156, 160, 164)
        im = _pil_image.new("RGB", (128, 128), base)
        dr = _pil_draw.ImageDraw(im)
        for y in range(128):
            # alternate slat highlight / shadow every 8 px
            m = (y % 8)
            f = 1.04 if m in (1, 2) else (0.76 if m in (6, 7) else 0.94)
            f *= 1.0 - 0.10 * (y / 128.0)
            dr.line([(0, y), (127, y)], fill=(int(min(255, base[0] * f)), int(min(255, base[1] * f)), int(min(255, base[2] * f))))
        # soft fabric folds + bottom rail
        for x in range(0, 128, 32):
            dr.line([(x, 0), (x, 127)], fill=(int(base[0] * 0.86), int(base[1] * 0.86), int(base[2] * 0.86)))
        dr.rectangle([0, 121, 127, 127], fill=(int(base[0] * 0.62), int(base[1] * 0.62), int(base[2] * 0.62)))
        _save_base_jpeg(im, path, quality=86)
    return key


def _ks_awning_key(sc, scheme="red"):
    """Striped fabric awning texture (vertical 64px stripes, 192x64 JPEG)."""
    col, col2 = _AWN_SCHEMES.get(scheme, _AWN_SCHEMES["red"])
    key = f"ShopSign_ks043_awn_{scheme}"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 192, 64
        im = _pil_image.new("RGB", (W, H), col2)
        dr = _pil_draw.ImageDraw(im)
        for k in range(6):
            if k % 2 == 0:
                dr.rectangle([k * 32, 0, k * 32 + 32, H], fill=col)
        # Subtle fabric shading gradient towards bottom hem
        for y in range(H):
            f = 0.86 + 0.14 * (1.0 - y / float(H))
            px = im.crop((0, y, W, y + 1)).point(lambda v: int(min(255, v * f)))
            im.paste(px, (0, y))
        dr.rectangle([0, H - 4, W, H], fill=(int(col[0] * 0.72), int(col[1] * 0.72), int(col[2] * 0.72)))
        _save_base_jpeg(im, path, quality=86)
    return key


def _add_tex_quad(sc, pts_w, mat, n_ref_xz, uv_pts=None):
    """Single-sided textured quad in world coords with outward ref normal (nx, nz)."""
    ls = [sc.to_local(*p) for p in pts_w]
    nx_l, ny_l = n_ref_xz[0], -n_ref_xz[1]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    uvs = uv_pts if uv_pts is not None else [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in q]
    sc.mesh.add_face(idxs, mat, uvs=qu, smooth=False)


def _emit_face_band(sc, fr, y0, y1, d, mat, uv_scale=2.0, u0=0.0, u1=None):
    """Horizontal facade band (stringcourse / cornice / plinth cap) proud of the wall."""
    L = float(fr["L"])
    u1 = L if u1 is None else min(L, float(u1))
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def P(u, y):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    sc.mesh.add_quad_auto_uv(P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1), mat, uv_scale=uv_scale)


def _fg_face_score(fr, bh):
    """Visibility score of one facade from the sector SV cameras (0 if not visible)."""
    cx, cz = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    L = float(fr["L"])
    mx = cx + ux * L * 0.5 + fr["nx"] * 2.0
    mz = cz + uz * L * 0.5 + fr["nz"] * 2.0
    nx, nz = fr["nx"], fr["nz"]
    score = 0.0
    for (wx, wz, vx, vz) in SV_CAMS:
        dx, dz = wx - mx, wz - mz
        d = math.hypot(dx, dz)
        if d > 85.0 or d < 1.0:
            continue
        if (dx * nx + dz * nz) / d < 0.18:
            continue
        # camera view direction roughly toward the face midpoint
        if (vx * (-dx) + vz * (-dz)) / d < 0.25:
            continue
        score += 1.0 / (d + 8.0)
    return score


def _pick_fg_face(bh):
    best = None
    best_s = 0.0
    for i in range(bh.n_edges):
        fk = str(i)
        fr = bh.faces.get(fk)
        if fr is None or float(fr["L"]) < 5.0:
            continue
        s = _fg_face_score(fr, bh)
        if s > best_s:
            best_s = s
            best = fk
    if best is None:
        best = max((str(i) for i in range(bh.n_edges)), key=lambda k: float(bh.faces[k]["L"]))
    return best


def _emit_striped_awning(sc, fr, u0, u1, y_top, proj, drop, scheme="red", valance=0.17):
    """Sloped striped fabric awning + front valance (4 quads) clamped off asphalt."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    # clamp projection so no part of the awning overhangs GM_ASPHALT
    use_proj = 0.0
    for pr in (proj, min(proj, 0.72), min(proj, 0.52), min(proj, 0.36)):
        ok = True
        for su in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            uu = u0 + (u1 - u0) * su
            for dd in (pr * 0.55, pr):
                wx = p0x + ux * uu + nx * dd
                wz = p0z + uz * uu + nz * dd
                if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            use_proj = pr
            break
    if use_proj < 0.3:
        return False
    mat = _ks_awning_key(sc, scheme)
    reps = max(2.0, min(12.0, round((u1 - u0) / 1.55)))
    uvs = [(0.0, 1.0), (reps, 1.0), (reps, 0.0), (0.0, 0.0)]

    def W(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    ref = (nx, nz)
    # top slope (wall side high, outer edge lower), oriented upward/outward
    t0, t1 = W(u0, y_top, 0.03), W(u1, y_top, 0.03)
    b0, b1 = W(u0, y_top - drop, 0.03 + use_proj), W(u1, y_top - drop, 0.03 + use_proj)
    ls = [sc.to_local(*p) for p in (t0, t1, b1, b0)]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if ny >= 0.0:
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in ls], mat, uvs=uvs, smooth=False)
    else:
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (ls[0], ls[3], ls[2], ls[1])], mat,
                         uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)
    # front valance hanging down with soft corner fold
    v0, v1 = W(u0, y_top - drop - valance, 0.03 + use_proj), W(u1, y_top - drop - valance, 0.03 + use_proj)
    _add_tex_quad(sc, [b0, b1, v1, v0], mat, ref,
                  uv_pts=[(0.0, 0.22), (reps, 0.22), (reps, 0.0), (0.0, 0.0)])
    # Underside quad (darker fabric lining, single extra quad so the awning is solid from below)
    _add_tex_quad(sc, [t0, b0, b1, t1], mat, (-nx, -nz), uv_pts=uvs[::-1])
    return True


def _emit_blade_lightbox(sc, fr, u_at, y_c, text_key, out_side=0.0):
    """Projecting double-sided illuminated blade sign (0.24 m thick x 0.62 m tall x 0.92 m deep)."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    # clamp depth off asphalt
    depth = 0.92
    for td in (0.92, 0.74, 0.58, 0.42):
        ok = True
        for dd in (0.12, td * 0.6, td):
            wx = p0x + ux * u_at + nx * dd
            wz = p0z + uz * u_at + nz * dd
            if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                ok = False
                break
        if ok:
            depth = td
            break
    if depth < 0.4:
        return False
    th = 0.11
    y0, y1 = y_c - 0.31, y_c + 0.31

    def W(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # bracket arms to wall
    for yb in (y0 + 0.10, y1 - 0.10):
        p_w = W(u_at, yb, 0.03)
        p_b = W(u_at, yb, depth - 0.04)
        _add_beam(sc, p_w, p_b, 0.028, "GalvSteelDE")
    # two sign faces perpendicular to wall (facing +u_tangent and -u_tangent)
    for sgn in (1.0, -1.0):
        du = sgn * th
        ua = u_at + du
        # face normal is +/- tangent (ux,uz)
        q = [W(ua, y0, 0.06), W(ua, y1, 0.06), W(ua, y1, depth - 0.05), W(ua, y0, depth - 0.05)]
        # quad uvs: u along depth (text reads horizontally), v vertical
        _add_tex_quad(sc, q, text_key, (ux * sgn, uz * sgn),
                      uv_pts=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)])
        # thin dark rim strip around outer edge
        q_top = [W(ua, y1, 0.06), W(ua, y1, depth - 0.05), W(u_at, y1, depth - 0.05), W(u_at, y1, 0.06)]
        _add_tex_quad(sc, q_top, "DarkMetalFrameDE", (0, 1))
    # end cap at outer edge facing outward normal
    cap = [W(u_at - th, y0, depth - 0.05), W(u_at + th, y0, depth - 0.05),
           W(u_at + th, y1, depth - 0.05), W(u_at - th, y1, depth - 0.05)]
    _add_tex_quad(sc, cap, "DarkMetalFrameDE", (nx, nz))
    return True


def _emit_econ_windows(sc, bh, fk, max_floors, bays, skip_bays_ground=(), frame_mat="WhiteFrameDE", with_sill=False, start_fl=0, tall=False, rich=False, trim_mat="KS_CopingPaleDE"):
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    tot_fl = max(1, int(getattr(bh, "floors", max_floors)))
    fl_h = (y_top - y_base) / float(tot_fl)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def ptl(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    margin = min(0.85, L * 0.10)
    if tall:
        margin = min(0.70, max(0.42, L * 0.035))
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / float(max(1, bays))
    if tall:
        win_w = min(1.76, bay_w * 0.58)
        win_h = min(2.12, fl_h * 0.68)
    else:
        win_w = min(1.55, bay_w * 0.56)
        win_h = min(1.55, fl_h * 0.54)
    end_fl = min(int(max_floors), tot_fl)
    nwin = 0
    for fl in range(max(0, int(start_fl)), end_fl):
        if tall:
            # sill sits at 0.72 m (fl 0) or 0.78 m; head leaves 0.44 m below the slab
            sill = 0.74 if fl == 0 else 0.80
            y0 = y_base + fl * fl_h + sill
            y1 = min(y_top - 0.34, y0 + win_h)
            if y1 - y0 < 0.55:
                continue
        else:
            cy = y_base + fl * fl_h + fl_h * 0.54
            y0 = max(y_base + 0.35, cy - win_h * 0.5)
            y1 = min(y_top - 0.28, cy + win_h * 0.5)
            if y1 - y0 < 0.45:
                continue
        for b in range(bays):
            if fl == 0 and b in skip_bays_ground:
                continue
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            if u0 < 0.14 or u1 > L - 0.14:
                continue
            if rich:
                # White stucco surround panel (+0.032) with pale carved stone sill block
                sc.mesh.add_quad_auto_uv(
                    ptl(u0 - 0.14, y0 - 0.12, 0.032), ptl(u1 + 0.14, y0 - 0.12, 0.032),
                    ptl(u1 + 0.14, y1 + 0.15, 0.032), ptl(u0 - 0.14, y1 + 0.15, 0.032),
                    trim_mat, uv_scale=2.0,
                )
                # projecting pale stone sill ledge (single sloped top face reading as a carved sill)
                sc.mesh.add_quad_auto_uv(
                    ptl(u0 - 0.20, y0 - 0.115, 0.032), ptl(u1 + 0.20, y0 - 0.115, 0.032),
                    ptl(u1 + 0.20, y0 - 0.115, 0.185), ptl(u0 - 0.20, y0 - 0.115, 0.185),
                    trim_mat, uv_scale=2.0, force_up=True,
                )
                # frame + glass recessed inside the white surround
                sc.mesh.add_quad_auto_uv(
                    ptl(u0 - 0.065, y0 - 0.065, 0.040), ptl(u1 + 0.065, y0 - 0.065, 0.040),
                    ptl(u1 + 0.065, y1 + 0.065, 0.040), ptl(u0 - 0.065, y1 + 0.065, 0.040),
                    frame_mat, uv_scale=2.0,
                )
                gd = 0.058
                sc.mesh.add_quad_auto_uv(
                    ptl(u0, y0, gd), ptl(u1, y0, gd),
                    ptl(u1, y1, gd), ptl(u0, y1, gd),
                    "THA7WindowAtlasDE", uv_scale=1.6,
                )
                # Cycle 6: per-bay blind/raffstore variation on ~38 % of bays (slat-texture
                # raffstore card in front of the glass)
                if ((fl * 7 + b * 13 + bays * 3 + int(fr["p0"][0] * 0.37)) % 11) in (0, 2, 4, 5, 8):
                    drop = (y1 - y0) * (0.16 + 0.13 * ((b * 3 + fl) % 4))
                    bkey_ = _ks_blind_key(sc, (fl + b) % 2)
                    _add_tex_quad(
                        sc,
                        [ptl(u0, y1 - drop, gd + 0.014), ptl(u1, y1 - drop, gd + 0.014),
                         ptl(u1, y1, gd + 0.014), ptl(u0, y1, gd + 0.014)],
                        bkey_, (nx, nz),
                        uv_pts=[(0.0, 0.0), (max(1.0, (u1 - u0) / 0.65), 0.0),
                                (max(1.0, (u1 - u0) / 0.65), max(1.0, drop / 0.9)), (0.0, max(1.0, drop / 0.9))],
                    )
                # Cycle 8: pleated curtain cards drawn to one side on ~15 % of bays
                if ((fl * 5 + b * 19 + bays * 7 + int(fr["p0"][1] * 0.43)) % 7) == 1:
                    cw_ = (u1 - u0) * 0.34
                    ckey_ = _ks_curtain_key(sc)
                    _add_tex_quad(
                        sc,
                        [ptl(u0, y0, gd + 0.018), ptl(u0 + cw_, y0, gd + 0.018),
                         ptl(u0 + cw_, y1, gd + 0.018), ptl(u0, y1, gd + 0.018)],
                        ckey_, (nx, nz),
                        uv_pts=[(0.0, 0.0), (2.0, 0.0), (2.0, 4.0), (0.0, 4.0)],
                    )
                # 3D centre mullion bar proud of the glass
                um = cu
                sc.mesh.add_quad_auto_uv(
                    ptl(um - 0.036, y0, gd + 0.020), ptl(um + 0.036, y0, gd + 0.020),
                    ptl(um + 0.036, y1, gd + 0.020), ptl(um - 0.036, y1, gd + 0.020),
                    frame_mat, uv_scale=2.0,
                )
                # (reveal strips skipped in Cycle 5 to stay inside the 2.16 MiB GLB cap)
            else:
                sc.mesh.add_quad_auto_uv(
                    ptl(u0 - 0.08, y0 - 0.06, 0.025), ptl(u1 + 0.08, y0 - 0.06, 0.025),
                    ptl(u1 + 0.08, y1 + 0.06, 0.025), ptl(u0 - 0.08, y1 + 0.06, 0.025),
                    frame_mat, uv_scale=2.0,
                )
                sc.mesh.add_quad_auto_uv(
                    ptl(u0, y0, 0.042), ptl(u1, y0, 0.042),
                    ptl(u1, y1, 0.042), ptl(u0, y1, 0.042),
                    "THA7WindowAtlasDE", uv_scale=1.6,
                )
                # Cycle 6: subtle per-bay blind variation on ~30 % of standard bays too
                if ((fl * 11 + b * 17 + L * 0.5 + int(fr["p0"][0] * 0.61)) % 10) in (0, 3, 7):
                    drop = (y1 - y0) * (0.22 + 0.12 * ((b + fl) % 2))
                    bkey_ = _ks_blind_key(sc, (fl + b) % 2)
                    _add_tex_quad(
                        sc,
                        [ptl(u0, y1 - drop, 0.050), ptl(u1, y1 - drop, 0.050),
                         ptl(u1, y1, 0.050), ptl(u0, y1, 0.050)],
                        bkey_, (nx, nz),
                        uv_pts=[(0.0, 0.0), (max(1.0, (u1 - u0) / 0.65), 0.0),
                                (max(1.0, (u1 - u0) / 0.65), max(1.0, drop / 0.9)), (0.0, max(1.0, drop / 0.9))],
                    )
                if with_sill:
                    sc.mesh.add_quad_auto_uv(
                        ptl(u0 - 0.11, y0 - 0.06, 0.025), ptl(u1 + 0.11, y0 - 0.06, 0.025),
                        ptl(u1 + 0.11, y0 - 0.06, 0.095), ptl(u0 - 0.11, y0 - 0.06, 0.095),
                        frame_mat, uv_scale=2.0, force_up=True,
                    )
            nwin += 1
    return nwin


def _emit_door(sc, bh, fk, u_center, frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=False):
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def wpt(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    def ptl(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    gx, gz = wpt(u_center, 0.45)
    gy = float(sc.fsb.hgt_at(gx, gz))
    y0 = gy - 0.06
    y1 = y0 + 2.42
    DF = 0.272
    DL = 0.284
    # Frame slightly proud of 0.26 m plinth
    sc.mesh.add_quad_auto_uv(
        ptl(u_center - 0.68, y0, DF), ptl(u_center + 0.68, y0, DF),
        ptl(u_center + 0.68, y1, DF), ptl(u_center - 0.68, y1, DF),
        frame_mat, uv_scale=2.0,
    )
    # Door leaf
    sc.mesh.add_quad_auto_uv(
        ptl(u_center - 0.52, y0 + 0.08, DL), ptl(u_center + 0.52, y0 + 0.08, DL),
        ptl(u_center + 0.52, y1 - 0.10, DL), ptl(u_center - 0.52, y1 - 0.10, DL),
        door_mat, uv_scale=2.0,
    )
    if with_canopy and u_center - 0.85 > 0.2 and u_center + 0.85 < L - 0.2:
        okc = True
        for su in (-0.85, 0.0, 0.85):
            for dd in (0.35, 0.82):
                wx, wz = wpt(u_center + su, dd)
                if sc.is_asphalt(wx, wz):
                    okc = False
                    break
            if not okc:
                break
        if okc:
            yc = max(y1 - 0.05, gy + 2.55)
            ca, cb = wpt(u_center - 0.85, 0.27), wpt(u_center + 0.85, 0.27)
            da, db = wpt(u_center - 0.85, 0.82), wpt(u_center + 0.85, 0.82)
            c_mid = wpt(u_center, 0.55)
            _oriented_quad(
                sc, [(ca[0], yc, ca[1]), (cb[0], yc, cb[1]), (db[0], yc, db[1]), (da[0], yc, da[1])],
                "DarkMetalFrameDE", ref_w=(c_mid[0], yc - 1.5, c_mid[1]), force_up=True,
            )
            _oriented_quad(
                sc, [(da[0], yc - 0.12, da[1]), (db[0], yc - 0.12, db[1]), (db[0], yc, db[1]), (da[0], yc, da[1])],
                "DarkMetalFrameDE", ref_w=(c_mid[0], yc - 0.06, c_mid[1]),
            )
    return 8


def _emit_balcony(sc, bh, fk, fl, u_center, width, mat_slab="concrete_conc", mat_rail="GalvSteelDE", wall_mat="plaster_cream_de", variant=0):
    fr = bh.faces[fk]
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    tot_fl = max(1, int(getattr(bh, "floors", 1)))
    fl_h = (y_top - y_base) / float(tot_fl)
    y_s = y_base + fl * fl_h + 0.05
    d = 0.95
    u0, u1 = u_center - width * 0.5, u_center + width * 0.5

    def wpt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    yt = y_s + 0.15
    yb = y_s
    mid_in = (p0x + ux * u_center, y_s + 0.08, p0z + uz * u_center)
    below = (p0x + ux * u_center + nx * 0.45, yb - 1.0, p0z + uz * u_center + nz * 0.45)
    above = (p0x + ux * u_center + nx * 0.45, yt + 1.0, p0z + uz * u_center + nz * 0.45)
    _oriented_quad(sc, [wpt(u0, yt, 0.01), wpt(u1, yt, 0.01), wpt(u1, yt, d), wpt(u0, yt, d)], mat_slab, ref_w=below, force_up=True)
    _oriented_quad(sc, [wpt(u0, yb, 0.0), wpt(u1, yb, 0.0), wpt(u1, yb, d), wpt(u0, yb, d)], mat_slab, ref_w=above)
    _oriented_quad(sc, [wpt(u0, yb, d), wpt(u1, yb, d), wpt(u1, yt, d), wpt(u0, yt, d)], mat_slab, ref_w=mid_in)
    yr = yt + 1.02
    rin = (p0x + ux * u_center + nx * 0.25, yt + 0.5, p0z + uz * u_center + nz * 0.25)
    if variant % 2 == 0:
        # Plaster parapet balcony (wall colour, low solid parapet + coping + flower trough)
        yp_top = yt + 0.86
        pw = 0.14
        # Outer parapet wall
        _oriented_quad(sc, [wpt(u0, yt, d - pw), wpt(u1, yt, d - pw), wpt(u1, yp_top, d - pw), wpt(u0, yp_top, d - pw)], wall_mat, ref_w=rin)
        _oriented_quad(sc, [wpt(u0, yt, d), wpt(u1, yt, d), wpt(u1, yp_top, d), wpt(u0, yp_top, d)], wall_mat, ref_w=rin)
        _oriented_quad(sc, [wpt(u0, yp_top, d - pw), wpt(u1, yp_top, d - pw), wpt(u1, yp_top, d), wpt(u0, yp_top, d)], "granite_de", ref_w=rin, force_up=True)
        # Side parapet returns
        for ub in (u0, u1):
            ub0, ub1 = ub - 0.07, ub + 0.07
            _oriented_quad(sc, [wpt(ub0, yt, 0.05), wpt(ub0, yt, d - pw), wpt(ub0, yp_top, d - pw), wpt(ub0, yp_top, 0.05)], wall_mat, ref_w=rin)
            _oriented_quad(sc, [wpt(ub1, yt, 0.05), wpt(ub1, yt, d - pw), wpt(ub1, yp_top, d - pw), wpt(ub1, yp_top, 0.05)], wall_mat, ref_w=rin)
        y_rail_top = yp_top
    else:
        # Concrete/metal railing balcony
        _oriented_quad(sc, [wpt(u0, yt + 0.02, d - 0.02), wpt(u1, yt + 0.02, d - 0.02), wpt(u1, yr, d - 0.02), wpt(u0, yr, d - 0.02)], mat_rail, ref_w=rin)
        _oriented_quad(sc, [wpt(u0, yr, d - 0.03), wpt(u1, yr, d - 0.03), wpt(u1, yr, d + 0.05), wpt(u0, yr, d + 0.05)], mat_rail, ref_w=rin, force_up=True)
        for ub in (u0 + 0.08, u1 - 0.08):
            _oriented_quad(sc, [wpt(ub - 0.03, yt + 0.04, d - 0.01), wpt(ub + 0.03, yt + 0.04, d - 0.01), wpt(ub + 0.03, yr, d - 0.01), wpt(ub - 0.03, yr, d - 0.01)], mat_rail, ref_w=rin)
        y_rail_top = yr
    # Flower box trough + botanical foliage cards on outer rail/parapet
    fb_u0, fb_u1 = u0 + 0.18, u1 - 0.18
    if fb_u1 - fb_u0 > 0.5:
        yfb0, yfb1 = y_rail_top - 0.22, y_rail_top - 0.04
        _oriented_quad(sc, [wpt(fb_u0, yfb0, d - 0.14), wpt(fb_u1, yfb0, d - 0.14), wpt(fb_u1, yfb1, d - 0.14), wpt(fb_u0, yfb1, d - 0.14)], "plinth_dark_de", ref_w=rin)
        _oriented_quad(sc, [wpt(fb_u0, yfb0, d - 0.30), wpt(fb_u1, yfb0, d - 0.30), wpt(fb_u1, yfb1, d - 0.30), wpt(fb_u0, yfb1, d - 0.30)], "plinth_dark_de", ref_w=rin)
        _oriented_quad(sc, [wpt(fb_u0, yfb1, d - 0.30), wpt(fb_u1, yfb1, d - 0.30), wpt(fb_u1, yfb1, d - 0.14), wpt(fb_u0, yfb1, d - 0.14)], "BotanicalLeafMaskDE", ref_w=rin, force_up=True)
        for k, uf in enumerate((fb_u0 + 0.35, 0.5 * (fb_u0 + fb_u1), fb_u1 - 0.35)):
            cf = wpt(uf, yfb1 + 0.16, d - 0.20)
            ya = 0.9 * k + 0.35 * u_center + 0.7 * fl + 0.5 * variant
            u_vec = (math.cos(ya), math.sin(ya), 0.30)
            v_vec = (-math.sin(ya) * 0.55, math.cos(ya) * 0.55, 0.95)
            sc.add_foliage_card(
                sc.to_local(*cf), u_vec, v_vec, 0.22, 0.22,
                mat_name="BotanicalLeafMaskDE",
            )
    return 14


def _emit_bay_window(sc, bh, fk, u_center, width, wall_mat, frame_mat, floors, floor_h):
    """Projecting 3-sided stairwell bay / bay window across all floors on a facade."""
    fr = bh.faces[fk]
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    proj = 0.55
    hw = width * 0.5
    u0, u1 = u_center - hw, u_center + hw

    def wpt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    # Side walls and front glazing column
    for ub, ref_u in ((u0, u_center), (u1, u_center)):
        _oriented_quad(
            sc,
            [wpt(ub, y_base + 0.25, 0.02), wpt(ub, y_base + 0.25, proj), wpt(ub, y_top - 0.15, proj), wpt(ub, y_top - 0.15, 0.02)],
            wall_mat, ref_w=(p0x + ux * (ref_u + (0.8 if ub == u0 else -0.8)), 0.5 * (y_base + y_top), p0z + uz * (ref_u + (0.8 if ub == u0 else -0.8))),
        )
    # Under-bay soffit + top cap
    _oriented_quad(sc, [wpt(u0, y_base + 0.25, 0.02), wpt(u1, y_base + 0.25, 0.02), wpt(u1, y_base + 0.25, proj), wpt(u0, y_base + 0.25, proj)], "granite_de", ref_w=(p0x + ux * u_center + nx * 0.4, y_base - 1.0, p0z + uz * u_center + nz * 0.4), force_up=True)
    _oriented_quad(sc, [wpt(u0, y_top - 0.15, 0.02), wpt(u1, y_top - 0.15, 0.02), wpt(u1, y_top - 0.15, proj), wpt(u0, y_top - 0.15, proj)], "granite_de", ref_w=(p0x + ux * u_center + nx * 0.4, y_top + 1.0, p0z + uz * u_center + nz * 0.4), force_up=True)
    # Front glazing column with floor mullion bands
    _oriented_quad(sc, [wpt(u0 + 0.10, y_base + 0.30, proj + 0.01), wpt(u1 - 0.10, y_base + 0.30, proj + 0.01), wpt(u1 - 0.10, y_top - 0.20, proj + 0.01), wpt(u0 + 0.10, y_top - 0.20, proj + 0.01)], "THA7WindowAtlasDE", ref_w=(p0x + ux * u_center + nx * 0.1, 0.5 * (y_base + y_top), p0z + uz * u_center + nz * 0.1), uv_scale=1.6)
    _oriented_quad(sc, [wpt(u0, y_base + 0.22, proj + 0.025), wpt(u1, y_base + 0.22, proj + 0.025), wpt(u1, y_top - 0.12, proj + 0.025), wpt(u0, y_top - 0.12, proj + 0.025)], frame_mat, ref_w=(p0x + ux * u_center + nx * 0.1, 0.5 * (y_base + y_top), p0z + uz * u_center + nz * 0.1))
    # Re-emit the glass strip proud of the backing frame, with floor transoms
    for fl in range(max(1, floors)):
        yb0 = y_base + fl * floor_h + 0.55
        yb1 = y_base + fl * floor_h + floor_h - 0.35
        if yb1 - yb0 < 0.4:
            continue
        _oriented_quad(sc, [wpt(u0 + 0.12, yb0, proj + 0.035), wpt(u1 - 0.12, yb0, proj + 0.035), wpt(u1 - 0.12, yb1, proj + 0.035), wpt(u0 + 0.12, yb1, proj + 0.035)], "THA7WindowAtlasDE", ref_w=(p0x + ux * u_center + nx * 0.1, yb0 + 0.3, p0z + uz * u_center + nz * 0.1), uv_scale=1.6)
    return 8 + max(1, floors)


def _emit_side_shop(sc, bh, fk, floor_h, awning=None, sign_text=None, sign_scheme="dark"):
    """Glazed ground-floor storefront band + crisp fascia sign + optional awning on a secondary commercial face."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    y_base = float(fr["y_base"])

    def wpt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    m = min(1.1, L * 0.12)
    u0, u1 = m, L - m
    y0 = y_base - 0.38
    y1 = y_base + min(floor_h, 3.4) - 0.85
    if u1 - u0 < 2.4 or y1 - y0 < 1.1:
        return 0
    ref_in = (p0x + ux * 0.5 * (u0 + u1), 0.5 * (y0 + y1), p0z + uz * 0.5 * (u0 + u1))
    # Dark frame backing + glass strip
    _oriented_quad(sc, [wpt(u0, y0 - 0.08, 0.04), wpt(u1, y0 - 0.08, 0.04), wpt(u1, y1 + 0.10, 0.04), wpt(u0, y1 + 0.10, 0.04)], "DarkMetalFrameDE", ref_w=ref_in)
    _oriented_quad(sc, [wpt(u0 + 0.12, y0, 0.075), wpt(u1 - 0.12, y0, 0.075), wpt(u1 - 0.12, y1, 0.075), wpt(u0 + 0.12, y1, 0.075)], "THA7WindowAtlasDE", ref_w=ref_in, uv_scale=1.6)
    # 3 vertical dark storefront mullions dividing the glazing band
    nm = max(2, int(round((u1 - u0) / 2.4)))
    for k in range(1, nm):
        um = u0 + (u1 - u0) * k / float(nm)
        _oriented_quad(sc, [wpt(um - 0.055, y0, 0.085), wpt(um + 0.055, y0, 0.085), wpt(um + 0.055, y1, 0.085), wpt(um - 0.055, y1, 0.085)], "DarkMetalFrameDE", ref_w=ref_in)
    # bright retail display panels behind the mullions
    _emit_shop_display_panels(sc, fr, u0 + 0.12, u1 - 0.12, y0 + 0.10, y1 - 0.06, 0.082, nm, seed=(bh.floors + nm) % 3)
    # Fascia sign band above glazing (crisp PIL sign texture when sign_text given)
    yf0, yf1 = y1 + 0.14, y1 + 0.74
    _oriented_quad(sc, [wpt(u0, yf0, 0.08), wpt(u1, yf0, 0.08), wpt(u1, yf1, 0.08), wpt(u0, yf1, 0.08)], "DarkMetalFrameDE", ref_w=ref_in)
    if sign_text:
        skey = _ks_sign_key(sc, sign_text, sign_scheme)
        su0, su1 = u0 + 0.14, u1 - 0.14
        sy0, sy1 = yf0 + 0.07, yf1 - 0.07
        w_tot = su1 - su0
        n_pan = max(1, int(round(w_tot / 4.6)))
        pw = w_tot / float(n_pan)
        for pi_ in range(n_pan):
            p0_ = su0 + pi_ * pw + 0.10
            p1_ = su0 + (pi_ + 1) * pw - 0.10
            if p1_ - p0_ < 1.2:
                continue
            _add_tex_quad(
                sc,
                [wpt(p0_, sy0, 0.105), wpt(p1_, sy0, 0.105), wpt(p1_, sy1, 0.105), wpt(p0_, sy1, 0.105)],
                skey, (nx, nz),
                uv_pts=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            )
    # Optional fabric awning sloping out over the sidewalk (only if clear of asphalt)
    aw_ok = False
    if awning:
        ya = y1 + 0.12
        aw_d = 1.20
        aw_h = 0.32
        aw_ok = True
        for su in (0.0, 0.25, 0.5, 0.75, 1.0):
            uu = u0 + 0.15 + (u1 - u0 - 0.30) * su
            for dd in (0.30, 0.55, aw_d + 0.05):
                if sc.is_asphalt(p0x + ux * uu + nx * dd, p0z + uz * uu + nz * dd):
                    aw_ok = False
                    break
            if not aw_ok:
                break
        if aw_ok:
            asch = awning if isinstance(awning, str) else "red"
            amat = _ks_awning_key(sc, asch)
            reps = max(2.0, min(14.0, round((u1 - u0) / 1.55)))
            auv = [(0.0, 1.0), (reps, 1.0), (reps, 0.0), (0.0, 0.0)]
            ta, tb = wpt(u0 + 0.15, ya, 0.09), wpt(u1 - 0.15, ya, 0.09)
            ba, bb = wpt(u0 + 0.15, ya - aw_h, aw_d), wpt(u1 - 0.15, ya - aw_h, aw_d)
            ls = [sc.to_local(*p) for p in (ta, tb, bb, ba)]
            e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
            e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            if ny_ >= 0.0:
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in ls], amat, uvs=auv, smooth=False)
            else:
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (ls[0], ls[3], ls[2], ls[1])], amat,
                                 uvs=[auv[0], auv[3], auv[2], auv[1]], smooth=False)
            va, vb = wpt(u0 + 0.15, ya - aw_h - 0.16, aw_d), wpt(u1 - 0.15, ya - aw_h - 0.16, aw_d)
            _add_tex_quad(sc, [ba, bb, vb, va], amat, (nx, nz),
                          uv_pts=[(0.0, 0.22), (reps, 0.22), (reps, 0.0), (0.0, 0.0)])
    return 6 if not aw_ok else 8


def _bay_clear(sc, fr, u_center, width, depth, all_aabbs, self_tag):
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    for su in (-0.5, 0.0, 0.5):
        u = u_center + su * width
        for dd in (depth * 0.5, depth + 0.08):
            wx = p0x + ux * u + nx * dd
            wz = p0z + uz * u + nz * dd
            if sc.is_asphalt(wx, wz):
                return False
            for tag, (bx0, bx1, bz0, bz1) in all_aabbs:
                if tag == self_tag:
                    continue
                if bx0 - 0.15 <= wx <= bx1 + 0.15 and bz0 - 0.15 <= wz <= bz1 + 0.15:
                    return False
    return True


def _balcony_clear(sc, fr, u_center, width, all_aabbs, self_tag):
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
        u = u_center + su * width
        for dd in (0.55, 1.0, 1.18):
            wx = p0x + ux * u + nx * dd
            wz = p0z + uz * u + nz * dd
            if sc.is_asphalt(wx, wz):
                return False
            for tag, (bx0, bx1, bz0, bz1) in all_aabbs:
                if tag == self_tag:
                    continue
                if bx0 - 0.20 <= wx <= bx1 + 0.20 and bz0 - 0.20 <= wz <= bz1 + 0.20:
                    return False
    return True


def _emit_fg_stringcourses(sc, bh, wall_mat):
    """Horizontal plaster stringcourses (floor lines), stepped eave cornice, pale base
    plinth band and corner quoins on ALL 4 faces of a foreground street-edge building."""
    fl_h = (float(bh.eave_y) - float(bh.plinth_top_y)) / float(max(1, bh.floors))
    trim = "KS_CopingPaleDE"
    for i in range(bh.n_edges):
        fr = bh.faces.get(str(i))
        if fr is None:
            continue
        L = float(fr["L"])
        if L < 4.5:
            continue
        yb, yt = float(fr["y_base"]), float(fr["y_top"])
        # Pale stone base band across the plinth top
        _emit_face_band(sc, fr, yb - 0.06, yb + 0.24, 0.045, trim, uv_scale=2.0)
        _emit_face_band(sc, fr, yb + 0.24, yb + 0.29, 0.072, trim, uv_scale=2.0)
        # Floor stringcourses (thin proud plaster molding)
        for fl in range(1, bh.floors):
            ysc = yb + fl * fl_h
            _emit_face_band(sc, fr, ysc - 0.085, ysc + 0.085, 0.036, trim, uv_scale=2.0)
        # Subtle shadow groove just below each stringcourse (reads as moulding depth)
        for fl in range(1, bh.floors):
            ysc = yb + fl * fl_h
            _emit_face_band(sc, fr, ysc - 0.125, ysc - 0.085, 0.018, "plinth_dark_de", uv_scale=2.0)
        # Stepped eave cornice + fascia + shadow line
        _emit_face_band(sc, fr, yt - 0.36, yt - 0.17, 0.060, trim, uv_scale=2.0)
        _emit_face_band(sc, fr, yt - 0.19, yt + 0.035, 0.155, trim, uv_scale=2.0)
        # Corner pilaster / quoin strips
        _emit_face_band(sc, fr, yb + 0.29, yt - 0.36, 0.026, trim, uv_scale=2.0, u0=0.0, u1=0.20)
        _emit_face_band(sc, fr, yb + 0.29, yt - 0.36, 0.026, trim, uv_scale=2.0, u0=L - 0.20, u1=L)


def _emit_fg_shop_extras(sc, bh, fk, floor_h, text, scheme="red"):
    """Crisp PIL fascia sign panel, striped fabric awning and projecting double-sided
    blade lightbox on the SV-visible ground-floor shopfront of a foreground building."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    gh = min(floor_h + 0.35, 3.65)
    m = L * 0.06
    yg = y_base + 0.05 + gh - 0.60  # top edge of storefront glazing
    skey = _ks_sign_key(sc, text, "dark")
    # Dark fascia backing band with pale stone top/bottom fillets (Cycle 8: warm-bronze
    # frame instead of near-black so shaded near-camera shopfronts read brighter)
    fg_frame = "KS_FrameWarmDE"
    _emit_face_band(sc, fr, yg + 0.02, yg + 0.78, 0.082, fg_frame, uv_scale=2.0, u0=m, u1=L - m)
    _emit_face_band(sc, fr, yg + 0.76, yg + 0.84, 0.112, "KS_CopingPaleDE", uv_scale=2.0, u0=m - 0.04, u1=L - m + 0.04)
    _emit_face_band(sc, fr, yg - 0.04, yg + 0.04, 0.112, "KS_CopingPaleDE", uv_scale=2.0, u0=m - 0.04, u1=L - m + 0.04)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def W(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    su0, su1 = m + 0.18, L - m - 0.18
    if su1 - su0 >= 2.0:
        # split long facades into realistic 3.4-5.2 m shop-unit sign panels (aspect ~7:1)
        w_tot = su1 - su0
        n_pan = max(1, int(round(w_tot / 4.6)))
        pw = w_tot / float(n_pan)
        for pi_ in range(n_pan):
            p0_ = su0 + pi_ * pw + 0.10
            p1_ = su0 + (pi_ + 1) * pw - 0.10
            if p1_ - p0_ < 1.2:
                continue
            # narrow dark pier between shop units
            if pi_ > 0:
                up = su0 + pi_ * pw
                _emit_face_band(sc, fr, yg + 0.05, yg + 0.75, 0.118, "DarkMetalFrameDE", uv_scale=2.0, u0=up - 0.09, u1=up + 0.09)
            _add_tex_quad(
                sc,
                [W(p0_, yg + 0.09, 0.112), W(p1_, yg + 0.09, 0.112), W(p1_, yg + 0.71, 0.112), W(p0_, yg + 0.71, 0.112)],
                skey, (nx, nz), uv_pts=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            )
    # Bright shop-window display panels inset into each glazing bay (behind the dark
    # mullions at d=0.055, in front of the recessed THA7 glass at d=-0.14)
    w_shop = L - 2.0 * m
    n_bays = max(2, int(round(w_shop / 1.9)))
    _emit_shop_display_panels(sc, fr, m, L - m, y_base + 0.16, yg - 0.12, 0.048, n_bays, seed=int(abs(bh.eave_y * 3.0)) % 3)
    # Striped fabric awning just above the glazing head, sloping out over the sidewalk
    aw_y = yg - 0.05
    _emit_striped_awning(sc, fr, m + 0.10, L - m - 0.10, aw_y + 0.02, 1.25, 0.36, scheme=scheme)
    # Projecting double-sided blade lightbox near the shop corner (compact 2-line text)
    short = text if len(text) <= 12 else " ".join(text.split()[:2])
    bkey = _ks_blade_key(sc, short, "dark")
    u_blade = m + min(1.45, max(0.95, L * 0.10))
    _emit_blade_lightbox(sc, fr, u_blade, yg + 0.42, bkey)
    return True


CHURCH_BH_NAMES = {"b_12_000": "marien", "b_9_000": "kunig"}


def _emit_windows_and_doors(sc, bh, wall_mat, floors, floor_h, is_hero, area, sign, idx, pid, all_aabbs, self_tag, allow_shop):
    frame_mat = "WhiteFrameDE" if (wall_mat.startswith("plaster") or "brick" in wall_mat) else "DarkMetalFrameDE"
    # Cycle 5 hero churches: bespoke Gothic facade treatment (lancets, buttresses, bands, portal)
    ch = CHURCH_BH_NAMES.get(str(bh.name))
    if ch is not None:
        _emit_church_facades(sc, bh, ch, wall_mat, floor_h)
        return False, 0
    is_poly = bh.n_edges > 4
    fg_set = FG_BY_PID.get(pid, ())
    is_fg = (not is_poly) and (str(bh.name) in fg_set) and (bh.n_edges == 4)
    # Cycle 6: also give s3n / n2se corner blocks + rescued ZUBER annexes the
    # stringcourse / cornice / plinth-band / quoin treatment
    corner_trim = (not is_poly) and (bh.n_edges == 4) and (
        (pid == 12 and str(bh.name) in ("b_12_001", "b_12_002", "b_12_003", "b_12_004", "b_12_005"))
        or (pid == 4 and str(bh.name) in ("b_4_000", "b_4_001", "b_4_002"))
        or (str(bh.name) in ("b_9_038", "b_9_039", "b_9_040"))
    )
    fg_face = _pick_fg_face(bh) if is_fg else None
    fg_sign = FG_SIGNS.get(str(bh.name)) if is_fg else None
    faces = [str(i) for i in range(bh.n_edges)]
    ranked = sorted(faces, key=lambda fk: -float(bh.faces[fk]["L"]))
    longest = ranked[0] if ranked else "0"
    if fg_face is not None:
        longest = fg_face  # promote the SV-visible face to primary
    did_shop = False
    balc_n = 0
    if is_poly:
        # Rounded storage tanks are handled separately (windowless shells).
        # Large multi-facet commercial halls (way/94728041, 197713135, 1225388892 ...)
        # get fenestration on EVERY facet >= 4.0 m, with upper-story windows on the
        # secondary facets as well (not just ground floor).
        use = [fk for fk in ranked[:14] if float(bh.faces[fk]["L"]) >= 4.0]
    else:
        use = [fk for fk in ranked if float(bh.faces[fk]["L"]) >= 3.4]
    if is_fg or corner_trim:
        # foreground / corner-trim buildings: all 4 faces get stringcourses/cornices/plinth bands
        _emit_fg_stringcourses(sc, bh, wall_mat)
    side_shop_budget = 3
    for fk in use:
        L = float(bh.faces[fk]["L"])
        is_prim = (fk == longest)
        tall = rich = False
        if is_fg:
            # Cycle 5 foreground rhythm: ~3.15 m bay pitch, taller 3D recessed windows
            # with white stucco surrounds, pale carved sills, mullions & transoms.
            max_fl = floors
            bays = max(2, int(round(L / 3.35)))
            if not is_prim:
                bays = max(2, int(round(L / 3.90)))
                max_fl = min(floors, 3)
            bays = max(1, min(15, bays))
            tall = True
            rich = True
        elif is_poly:
            # Upper-story windows on secondary halls: full floors up to 3 on both primary
            # and secondary facets (denser bays along long warehouse walls).
            max_fl = floors if is_prim else min(floors, 3)
            if is_prim:
                bays = max(2 if L >= 8.0 else 1, min(5, int(round(L / 8.0))))
            else:
                bays = max(1, min(4, int(round(L / (8.5 if L >= 5.0 else 6.0)))))
            if (not is_prim) and L < 4.0:
                continue
        elif is_hero:
            max_fl = min(floors, 4)
            bays = max(1, min(4, int(round(L / (6.5 if is_prim else 8.5)))))
        elif area >= 900.0:
            max_fl = min(floors, 2)
            bays = max(1, min(3, int(round(L / 9.5)))) if is_prim else max(1, min(2, int(round(L / 11.5))))
        elif floors >= 2:
            max_fl = min(floors, 3)
            bays = max(2 if L >= 5.4 else 1, min(4, int(round(L / 7.0)))) if is_prim else max(1, min(2, int(round(L / 9.0))))
            if (not is_prim) and L < 5.0:
                bays = 1
        else:
            max_fl = 1
            bays = 2 if L >= 5.5 else 1
            if not is_prim:
                bays = min(bays, 1)
        # Historic residential stock density bonus
        hist_dense = (not is_poly) and (not is_hero) and bh.n_edges == 4 and floors >= 2 and 70.0 <= area <= 1100.0 and ("plaster" in wall_mat or "brick" in wall_mat)
        if hist_dense:
            max_fl = min(floors, 3)
            bays = max(bays, min(4, int(round(L / 6.0))) if is_prim else min(3, int(round(L / 7.5))))
        margin = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * margin)
        bay_w = span / float(max(1, bays))

        # Cycle 5: foreground SV-visible face gets a bespoke shopfront (fascia sign,
        # striped awning + blade lightbox added below in _emit_fg_shop_extras).
        if is_fg and is_prim and fg_sign and L >= 7.0 and bh.floors >= 2:
            try:
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=None, awning_color=None)
                _emit_fg_shop_extras(sc, bh, fk, floor_h, fg_sign[0], fg_sign[1])
                did_shop = True
                _emit_econ_windows(sc, bh, fk, max_fl, bays, skip_bays_ground=(), frame_mat=frame_mat, with_sill=False, start_fl=1, tall=True, rich=True)
                continue
            except Exception as ex:
                print(f"[KS-043] WARN fg shop {bh.name} {fk} failed: {ex}", flush=True)
        # Shopfront on primary face if sign text available & budget remains
        if is_prim and sign and allow_shop[0] > 0 and L >= 8.0 and floors >= 1 and (not is_poly or len(faces) <= 12):
            try:
                aw_col = (156, 34, 34) if ("LIDL" in sign or "BURGER" in sign or "BAECKEREI" in sign or "ZOLLAMT" in sign) else None
                bh.add_shopfront(
                    fk,
                    ground_h=min(floor_h + 0.35, 3.65),
                    sign_text=kbk._ascii_clean(sign, 26),
                    awning_color=aw_col,
                )
                did_shop = True
                allow_shop[0] -= 1
            except Exception:
                did_shop = False
        if is_prim and did_shop:
            _emit_econ_windows(sc, bh, fk, max_fl, bays, skip_bays_ground=(), frame_mat=frame_mat, with_sill=bool(is_hero and not is_poly), start_fl=1, tall=tall, rich=rich)
            continue

        # Secondary commercial face: add glazed storefront band + crisp fascia sign + optional awning
        did_side_shop = False
        if (
            (not is_prim) and (not is_poly) and (not is_hero) and side_shop_budget > 0
            and (area >= 500.0 or floors == 1 or (sign and L >= 6.5)) and floors <= 3
            and L >= 5.5 and (sign or ((idx + pid) % 2 == 0))
        ):
            try:
                sch = ["red", "green", "blue", "burgundy"][(idx + pid + len(fk)) % 4]
                aw = sch if (idx + pid) % 4 == 0 or (sign and (idx + pid) % 2 == 0) else None
                stxt = kbk._ascii_clean(sign, 24) if sign else None
                ns_ = _emit_side_shop(sc, bh, fk, floor_h, awning=aw, sign_text=stxt, sign_scheme="dark")
                if ns_ > 0:
                    did_side_shop = True
                    side_shop_budget -= 1
            except Exception as ex:
                print(f"[KS-043] WARN side shop {bh.name} {fk}: {ex}", flush=True)
                did_side_shop = False
        if did_side_shop:
            _emit_econ_windows(sc, bh, fk, max_fl, bays, skip_bays_ground=(), frame_mat=frame_mat, with_sill=False, start_fl=1, tall=tall, rich=rich)
            continue

        # Entry door in bay 0 on every face
        u_door = margin + 0.5 * bay_w
        canopy = bool(is_prim and (is_hero or ((idx + pid) % 3 == 0) or ((not is_poly) and area >= 120.0 and ((idx * 5 + pid) % 4 == 0))))
        _emit_door(sc, bh, fk, u_door, frame_mat=frame_mat, door_mat="plinth_dark_de", with_canopy=canopy)
        skip_ground = (0,) if bays >= 2 else (1,)
        _emit_econ_windows(sc, bh, fk, max_fl, bays, skip_bays_ground=skip_ground, frame_mat=frame_mat, with_sill=bool(is_hero and is_prim and not is_poly), start_fl=0, tall=tall, rich=rich)

        # Projecting balcony stack (alternating plaster parapet + flower boxes vs railing) on
        # primary face: 50% parity of eligible residential blocks (was 1/3 in Cycle 3).
        balc_ok = (
            is_prim and (not is_poly) and (not is_hero) and bh.n_edges == 4 and floors >= 2
            and L >= 6.0 and 55.0 <= area <= 1100.0 and (is_fg or ((idx * 3 + pid * 5) % 2 == 0))
            and ("plaster" in wall_mat or "brick" in wall_mat)
        )
        if balc_ok:
            bi = 1 if bays >= 2 else 0
            u_b = margin + (bi + 0.5) * bay_w
            bw = min(2.3, max(1.5, bay_w * 0.80))
            fr = bh.faces[fk]
            if _balcony_clear(sc, fr, u_b, bw, all_aabbs, self_tag):
                var = ((idx + pid) // 2) % 2
                for fl in range(1, min(floors, 4)):
                    _emit_balcony(sc, bh, fk, fl, u_b, bw, wall_mat=wall_mat, variant=var)
                    balc_n += 1

        # Historic residential stock: projecting stairwell bay / bay window on the
        # complementary parity class (remaining eligible primaries).
        if (
            is_prim and (not is_poly) and (not is_hero) and bh.n_edges == 4 and floors >= 2
            and L >= 6.6 and 60.0 <= area <= 1000.0 and ("plaster" in wall_mat or "brick" in wall_mat)
            and (not is_fg) and ((idx * 3 + pid * 5) % 2 == 1)
        ):
            u_bw = margin + (bays - 0.5) * bay_w
            bw_w = 1.85
            fr = bh.faces[fk]
            if 0.9 < u_bw < L - 0.9 and _bay_clear(sc, fr, u_bw, bw_w, 0.55, all_aabbs, self_tag):
                _emit_bay_window(sc, bh, fk, u_bw, bw_w, wall_mat, frame_mat, floors, floor_h)
                balc_n += 1
    return did_shop, balc_n


# ---------------------------------------------------------------------------
# Roof details
# ---------------------------------------------------------------------------
def _add_roof_details(sc, bh, b, roof, area, idx, pid, is_poly=False):
    fp = bh.footprint
    cx = sum(float(p[0]) for p in fp) / float(len(fp))
    cz = sum(float(p[1]) for p in fp) / float(len(fp))
    bx0, bx1, bz0, bz1 = _aabb_of(fp)
    hx = 0.5 * (bx1 - bx0)
    hz = 0.5 * (bz1 - bz0)
    eave = float(bh.eave_y)
    rh = float(bh.roof_h)
    if roof == "flat" or is_poly:
        # (Storage tanks never reach here: their branch emits custom banding/ladder/rail.)
        top = eave + rh
        deck_y = eave + 0.20
        # 1) Crisp pale parapet coping strips along every footprint edge (proud +0.05 m)
        n_ed = bh.n_edges
        for ei in range(n_ed):
            fr = bh.faces.get(str(ei))
            if fr is None:
                continue
            Le = float(fr["L"])
            if Le < 1.6:
                continue
            p0x, p0z = fr["p0"]
            ux, uz = fr["ux"], fr["uz"]
            nx, nz = fr["nx"], fr["nz"]
            ycop = eave + 0.55
            cw = 0.20
            # Top pale coping strip (outward flange) + thin front lip
            _oriented_quad(
                sc,
                [(p0x + nx * 0.04, ycop + 0.045, p0z + nz * 0.04),
                 (p0x + ux * Le + nx * 0.04, ycop + 0.045, p0z + uz * Le + nz * 0.04),
                 (p0x + ux * Le + nx * (0.04 + cw), ycop + 0.045, p0z + uz * Le + nz * (0.04 + cw)),
                 (p0x + nx * (0.04 + cw), ycop + 0.045, p0z + nz * (0.04 + cw))],
                "KS_CopingPaleDE", ref_w=(p0x + ux * 0.5 * Le, ycop - 1.0, p0z + uz * 0.5 * Le), force_up=True,
            )
            _oriented_quad(
                sc,
                [(p0x + nx * 0.04, ycop - 0.02, p0z + nz * 0.04),
                 (p0x + ux * Le + nx * 0.04, ycop - 0.02, p0z + uz * Le + nz * 0.04),
                 (p0x + ux * Le + nx * 0.04, ycop + 0.045, p0z + uz * Le + nz * 0.04),
                 (p0x + nx * 0.04, ycop + 0.045, p0z + nz * 0.04)],
                "KS_CopingPaleDE", ref_w=(p0x + ux * 0.5 * Le + nx * 1.0, ycop, p0z + uz * 0.5 * Le + nz * 1.0),
            )
        # 2) Rooftop HVAC / vent units
        n_hvac = 3 if area >= 900.0 else (2 if area >= 380.0 else (1 if area >= 160.0 else 0))
        for k in range(n_hvac):
            w = 2.2 if area >= 700.0 else 1.5
            ox = 0.0 if n_hvac == 1 else (-1.0 if k % 2 == 0 else 1.0) * min(2.8, hx * 0.42) * (0.45 if k == 2 else 1.0)
            oz = 0.0 if n_hvac == 1 else (0.8 if k == 0 else (-0.8 if k == 1 else 0.0)) * min(2.1, hz * 0.32)
            lx = min(w * 0.5, max(0.0, hx - abs(ox) - 0.55))
            lz = min(w * 0.38, max(0.0, hz - abs(oz) - 0.55))
            if lx < 0.40 or lz < 0.40:
                continue
            hb = 0.9 if area < 900.0 else 1.25
            _box_w(sc, cx + ox - lx, cx + ox + lx, deck_y, deck_y + 0.16 + hb, cz + oz - lz, cz + oz + lz, "concrete_conc")
        # 3) Vent stack / chimney pot on larger flat roofs
        if area >= 300.0 and hx > 2.2 and hz > 2.2:
            ox = min(2.2, hx * 0.52) * (1.0 if (idx + pid) % 2 == 0 else -1.0)
            oz = min(1.6, hz * 0.42) * (1.0 if (idx + pid) % 3 == 0 else -1.0)
            if hx - abs(ox) > 0.5 and hz - abs(oz) > 0.5:
                _box_w(sc, cx + ox - 0.34, cx + ox + 0.34, deck_y, deck_y + 1.05, cz + oz - 0.34, cz + oz + 0.34, "GalvSteelDE")
        # 4) Skylight strips on retail / commercial halls (>= 650 m2)
        if area >= 650.0 and hx > 3.0 and hz > 3.0:
            sl_l = min(9.0, hx * 0.62)
            sl_w = min(1.6, hz * 0.16)
            if sl_l > 2.0 and sl_w > 0.5:
                _box_w(sc, cx - sl_l, cx + sl_l, deck_y, deck_y + 0.34, cz - sl_w, cz + sl_w, "THA7WindowAtlasDE")
        # 5) Sedum green-roof trays on ~50% of eligible flat roofs (>= 240 m2)
        if area >= 240.0 and (idx + pid) % 2 == 0 and hx > 3.2 and hz > 2.6:
            gl = min(7.5, max(1.8, hx * 0.50))
            gw = min(5.5, max(1.4, hz * 0.44))
            gx = -min(hx * 0.30, hx - gl - 0.9) if (idx % 2 == 0) else min(hx * 0.30, hx - gl - 0.9)
            gz = min(hz * 0.28, hz - gw - 0.85)
            if hx - abs(gx) - gl > 0.35 and hz - abs(gz) - gw > 0.35:
                _box_w(sc, cx + gx - gl, cx + gx + gl, deck_y, deck_y + 0.26, cz + gz - gw, cz + gz + gw, "grass")
        return
    # Pitched roof: chimneys along ridge
    if len(fp) != 4:
        return
    L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    if L0 >= L1:
        ax_, az_ = 0.5 * (fp[3][0] + fp[0][0]), 0.5 * (fp[3][1] + fp[0][1])
        bx_, bz_ = 0.5 * (fp[1][0] + fp[2][0]), 0.5 * (fp[1][1] + fp[2][1])
        ridge_len = L0
    else:
        ax_, az_ = 0.5 * (fp[0][0] + fp[1][0]), 0.5 * (fp[0][1] + fp[1][1])
        bx_, bz_ = 0.5 * (fp[2][0] + fp[3][0]), 0.5 * (fp[2][1] + fp[3][1])
        ridge_len = L1
    if roof == "hip":
        ts = (0.5,)
    else:
        ts = (0.32, 0.68) if (ridge_len >= 8.5 and (idx + pid) % 2 == 0) else (0.36 if (idx + pid) % 2 == 0 else 0.64,)
    for t in ts:
        px = ax_ + (bx_ - ax_) * t
        pz = az_ + (bz_ - az_) * t
        yb = eave + rh * (0.60 if roof == "hip" else 0.45)
        _box_w(sc, px - 0.40, px + 0.40, yb, eave + rh + 0.85, pz - 0.40, pz + 0.40, "brick_red_de")

    # Eaves gutters + corner downpipes (thin GalvSteelDE strips along both eaves + 2 corner downpipes)
    if True:
        for fk_g in ("0", "2"):
            if fk_g in bh.faces:
                fr = bh.faces[fk_g]
                Lg = float(fr["L"])
                if Lg >= 3.0:
                    p0x, p0z = fr["p0"]
                    ux, uz = fr["ux"], fr["uz"]
                    nx, nz = fr["nx"], fr["nz"]
                    yg = eave - 0.06
                    d_g = 0.36
                    def wpt(u, y, dd):
                        # world coordinates (_oriented_quad applies sc.to_local)
                        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
                    _oriented_quad(sc, [wpt(0.0, yg - 0.12, d_g), wpt(Lg, yg - 0.12, d_g), wpt(Lg, yg, d_g), wpt(0.0, yg, d_g)], "GalvSteelDE", ref_w=(p0x + ux * 0.5 * Lg, eave + 1.0, p0z + uz * 0.5 * Lg))
                    _oriented_quad(sc, [wpt(0.0, yg - 0.12, d_g - 0.10), wpt(Lg, yg - 0.12, d_g - 0.10), wpt(Lg, yg - 0.12, d_g), wpt(0.0, yg - 0.12, d_g)], "GalvSteelDE", ref_w=(p0x + ux * 0.5 * Lg, eave - 1.0, p0z + uz * 0.5 * Lg), force_up=True)
                    # Corner downpipe at one end
                    ud = 0.18 if fk_g == "0" else Lg - 0.18
                    _oriented_quad(sc, [wpt(ud - 0.05, eave - 0.10, d_g - 0.05), wpt(ud + 0.05, eave - 0.10, d_g - 0.05), wpt(ud + 0.05, bh.plinth_top_y - 0.05, d_g - 0.05), wpt(ud - 0.05, bh.plinth_top_y - 0.05, d_g - 0.05)], "GalvSteelDE", ref_w=(p0x + ux * ud + nx * 0.1, eave - 2.0, p0z + uz * ud + nz * 0.1))

    # Gable dormers on ~50% of gable roofs (1 on medium, 2 on long ridges)
    if (
        roof == "gable" and (not is_poly) and bh.n_edges == 4 and (idx + pid) % 2 == 0
        and 45.0 <= area <= 800.0 and int(getattr(bh, "floors", 1)) >= 2
    ):
        hd = 0.5 * (L1 if L0 >= L1 else L0)
        if hd >= 2.6:
            fk_d = "0" if L0 >= L1 else "1"
            if fk_d in bh.faces:
                fr = bh.faces[fk_d]
                Lf = float(fr["L"])
                if Lf >= 4.5:
                    u_list = (0.34, 0.66) if Lf >= 9.5 else ((0.66 if (idx + pid) % 4 == 0 else 0.34),)
                    for ui, u_c in enumerate(u_list):
                        u_c = Lf * u_c
                        d0 = min(1.15, hd * 0.25)
                        dep = 0.9
                        if d0 + dep + 0.35 < hd:
                            y_s = eave + rh * (d0 + 0.32) / (hd + 0.32)
                            p0x, p0z = fr["p0"]
                            ux, uz = fr["ux"], fr["uz"]
                            nx, nz = fr["nx"], fr["nz"]
                            cwx = p0x + ux * u_c + nx * (d0 + dep * 0.5)
                            cwz = p0z + uz * u_c + nz * (d0 + dep * 0.5)
                            yaw = math.degrees(math.atan2(-uz, ux))
                            _add_box_prism(sc, cwx, cwz, 1.25, dep + 0.12, yaw, y_s - 0.34, y_s + 1.35, str(bh.wall_mat), top_mat="roof_slate_de")
                            od = d0 + dep + 0.05
                            y_w0 = y_s + 0.46
                            y_w1 = y_s + 1.18
                            fcx = p0x + ux * u_c + nx * od
                            fcz = p0z + uz * u_c + nz * od
                            u_a, u_b = u_c - 0.38, u_c + 0.38
                            pts = [
                                (p0x + ux * u_a + nx * (od + 0.03), y_w0, p0z + uz * u_a + nz * (od + 0.03)),
                                (p0x + ux * u_b + nx * (od + 0.03), y_w0, p0z + uz * u_b + nz * (od + 0.03)),
                                (p0x + ux * u_b + nx * (od + 0.03), y_w1, p0z + uz * u_b + nz * (od + 0.03)),
                                (p0x + ux * u_a + nx * (od + 0.03), y_w1, p0z + uz * u_a + nz * (od + 0.03)),
                            ]
                            _oriented_quad(sc, pts, "THA7WindowAtlasDE", ref_w=(fcx - nx * 0.4, y_w0 + 0.3, fcz - nz * 0.4), uv_scale=1.6)


# ---------------------------------------------------------------------------
# Building builders
# ---------------------------------------------------------------------------
def _add_building(sc, b, corners, idx, pid, scale, all_aabbs, self_tag, allow_shop):
    wall_mat, roof, roof_mat, floors, floor_h, sign = _style_for(b, idx, pid)
    area = float(b.get("area_m2") or 0.0)
    name = str(b.get("name") or "")
    bid = str(b.get("id") or "")
    is_hero = any(h.lower() in name.lower() for h in HERO_KEYS)
    if not sign:
        sign = SIGN_TEXT.get(bid.lower(), "")
    h_total = float(b.get("height_m") or 10.0)
    L0 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    L1 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    if roof in ("gable", "hip"):
        short_span = min(L0, L1)
        roof_est = min(3.6, max(1.6, short_span * 0.30)) if roof == "gable" else min(3.4, max(1.5, short_span * 0.28))
        fl_fit = int(round((h_total - roof_est - 0.55) / max(2.4, floor_h)))
        if is_hero:
            floors = max(1, min(4, fl_fit if fl_fit > 0 else floors))
        else:
            floors = max(1, min(4, fl_fit))
    else:
        fl_fit = int(round((h_total - 0.55) / max(2.4, floor_h)))
        if is_hero:
            floors = max(1, min(6, fl_fit if fl_fit > 0 else floors))
        elif area >= 900.0:
            floors = max(1, min(3, fl_fit))
        else:
            floors = max(1, min(5, fl_fit))
    if "babylon" in name.lower():
        floors = 6
    floors = max(1, min(6, int(floors)))
    bh = sc.add_building(
        corners,
        floors=floors,
        floor_h=floor_h,
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"b_{pid}_{idx:03d}",
    )
    ch_kind = CHURCH_IDS.get(bid.lower())
    if ch_kind is not None:
        _emit_church_facades(sc, bh, ch_kind, wall_mat, floor_h)
    else:
        _emit_windows_and_doors(sc, bh, wall_mat, floors, floor_h, is_hero, area, sign, idx, pid, all_aabbs, self_tag, allow_shop)
    bh.flush_faces()
    _add_roof_details(sc, bh, b, roof, area, idx, pid, is_poly=False)
    return bh


def _add_poly_building(sc, b, domain, pidx, pid, allow_shop, all_aabbs):
    bid = str(b["id"])
    bidl = bid.lower()
    poly = _trim_poly(sc, b.get("polygon_world") or [], domain, bidl)
    if poly is None or len(poly) < 3:
        return None
    area = kbk._poly_area_xz(poly)
    if area < 28.0:
        return None
    wall_mat, roof, roof_mat, floors, floor_h, sign = _style_for(b, pidx + 500, pid)
    name = str(b.get("name") or "")
    btype = str(b.get("building_type") or "").lower()
    is_tank = (btype == "storage_tank") or (len(poly) >= 12 and kbk._poly_area_xz(poly) in ()) or (bidl in ("way/203967827", "way/203967828", "way/203967829", "way/1042464795"))
    if not sign:
        sign = SIGN_TEXT.get(bidl, "")
    is_hero = bool(sign) or any(h.lower() in name.lower() for h in HERO_KEYS) or area >= 250.0
    h_total = float(b.get("height_m") or 10.0)
    fl_fit = int(round((h_total - 0.55) / max(2.4, floor_h)))
    floors = max(1, min(5, fl_fit if fl_fit > 0 else floors))
    if is_tank:
        # Real radial storage tanks are windowless steel shells with riveted horizontal
        # ring banding, a vertical caged safety ladder and a roof-rim walkway handrail.
        bh = sc.add_building(
            poly, floors=1, floor_h=max(3.0, h_total - 0.55), roof="flat",
            roof_mat="roof_metal_de", wall_mat="plaster_grey_de", plinth_h=0.65,
            mask=False, collider=False, name=f"bp_{pid}_{pidx:03d}",
        )
        bh.flush_faces()
        fp = bh.footprint
        cx = sum(float(p[0]) for p in fp) / float(len(fp))
        cz = sum(float(p[1]) for p in fp) / float(len(fp))
        eave = float(bh.eave_y)
        top = eave + float(bh.roof_h)
        deck_y = eave + 0.16
        rim_y = eave + 0.55
        bx0, bx1, bz0, bz1 = _aabb_of(fp)
        hx = 0.5 * (bx1 - bx0)
        hz = 0.5 * (bz1 - bz0)
        g_base = float(bh.plinth_top_y)
        wall_h = max(1.0, eave - g_base)
        # 1) Riveted steel ring banding (3 horizontal bands proud of the shell)
        for frac in (0.30, 0.56, 0.82):
            yb = g_base + wall_h * frac
            for ei in range(bh.n_edges):
                fr = bh.faces.get(str(ei))
                if fr is None:
                    continue
                Le = float(fr["L"])
                if Le < 1.0:
                    continue
                p0x, p0z = fr["p0"]
                ux, uz = fr["ux"], fr["uz"]
                nx, nz = fr["nx"], fr["nz"]
                d_out = 0.075
                ref_in = (p0x + ux * 0.5 * Le - nx * 0.6, yb, p0z + uz * 0.5 * Le - nz * 0.6)
                _oriented_quad(
                    sc,
                    [(p0x + nx * d_out, yb - 0.11, p0z + nz * d_out),
                     (p0x + ux * Le + nx * d_out, yb - 0.11, p0z + uz * Le + nz * d_out),
                     (p0x + ux * Le + nx * d_out, yb + 0.11, p0z + uz * Le + nz * d_out),
                     (p0x + nx * d_out, yb + 0.11, p0z + nz * d_out)],
                    "GalvSteelDE", ref_w=ref_in,
                )
        # 2) Roof-rim walkway handrail around the perimeter (top rail + posts every ~4 m)
        rail_y = rim_y + 0.92
        for ei in range(bh.n_edges):
            fr = bh.faces.get(str(ei))
            if fr is None:
                continue
            Le = float(fr["L"])
            if Le < 1.2:
                continue
            p0x, p0z = fr["p0"]
            ux, uz = fr["ux"], fr["uz"]
            nx, nz = fr["nx"], fr["nz"]
            d_in = -0.12
            a = (p0x + nx * d_in, rail_y, p0z + nz * d_in)
            b = (p0x + ux * Le + nx * d_in, rail_y, p0z + uz * Le + nz * d_in)
            _add_beam(sc, a, b, 0.028, "GalvSteelDE")
            npost = max(1, int(round(Le / 4.2)))
            for k in range(npost + 1):
                uu = Le * k / float(npost)
                px_ = p0x + ux * uu + nx * d_in
                pz_ = p0z + uz * uu + nz * d_in
                _add_beam(sc, (px_, rim_y - 0.15, pz_), (px_, rail_y + 0.03, pz_), 0.026, "GalvSteelDE")
        # 3) Vertical safety ladder + rungs on the longest facet, rising past the rim rail
        ranked = sorted(range(bh.n_edges), key=lambda ei: -float(bh.faces[str(ei)]["L"]))
        fr_l = bh.faces[str(ranked[0])]
        Ll = float(fr_l["L"])
        p0x, p0z = fr_l["p0"]
        ux, uz = fr_l["ux"], fr_l["uz"]
        nx, nz = fr_l["nx"], fr_l["nz"]
        ul = 0.5 * Ll
        d_lad = 0.17
        y_l0 = g_base - 0.55
        y_l1 = rail_y + 0.22
        for du in (-0.24, 0.24):
            wx = p0x + ux * (ul + du) + nx * d_lad
            wz = p0z + uz * (ul + du) + nz * d_lad
            _add_beam(sc, (wx, y_l0, wz), (wx, y_l1, wz), 0.030, "GalvSteelDE")
        nrung = max(6, int((y_l1 - y_l0 - 0.6) / 0.42))
        for k in range(nrung + 1):
            yr = y_l0 + 0.45 + k * 0.42
            if yr > y_l1 - 0.15:
                break
            wa = (p0x + ux * (ul - 0.24) + nx * d_lad, yr, p0z + uz * (ul - 0.24) + nz * d_lad)
            wb = (p0x + ux * (ul + 0.24) + nx * d_lad, yr, p0z + uz * (ul + 0.24) + nz * d_lad)
            _add_beam(sc, wa, wb, 0.020, "GalvSteelDE")
        # 4) Roof hatch / vent stacks seated on the roof deck
        for k in range(2):
            ox = (-1.0 if k == 0 else 1.0) * min(3.2, max(1.1, hx * 0.32))
            oz = 0.0 if k == 0 else min(1.1, hz * 0.22)
            lx = min(1.15, max(0.5, hx - abs(ox) - 0.35))
            lz = min(0.85, max(0.5, hz - abs(oz) - 0.35))
            if lx >= 0.4 and lz >= 0.4:
                _box_w(sc, cx + ox - lx, cx + ox + lx, deck_y, deck_y + 0.92, cz + oz - lz, cz + oz + lz, "concrete_conc")
        # Collision: OBB shrink loop (same as regular polys)
        gy = min(float(sc.fsb.hgt_at(p[0], p[1])) for p in fp)
        obb = _obb_from_poly(fp)
        if obb is not None:
            ocx, ocz, oln, owd, oyaw = obb
            chosen = None
            for s in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.30, 0.24, 0.18, 0.12):
                if oln * s < 3.0 or owd * s < 3.0:
                    break
                if not _obb_hits_asphalt(sc, ocx, ocz, oln * s, owd * s, oyaw):
                    chosen = s
                    break
            if chosen is not None and chosen >= 0.18:
                ln_, wd_ = max(2.0, oln * chosen), max(2.0, owd * chosen)
                fp_c = _rot_corners(ocx, ocz, ln_, wd_, oyaw)
                sc.register_collision_box(f"bpo_{pid}_{pidx:03d}", "building", ocx, ocz, ln_, wd_, oyaw, gy - 0.65, max(3.0, top - (gy - 0.65)), footprint_xz=fp_c)
        return bh
    bh = sc.add_building(
        poly,
        floors=floors,
        floor_h=floor_h,
        roof="flat",
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=False,
        name=f"bp_{pid}_{pidx:03d}",
    )
    self_tag = ("poly", pidx)
    _emit_windows_and_doors(sc, bh, wall_mat, floors, floor_h, is_hero, area, sign, pidx + 500, pid, all_aabbs, self_tag, allow_shop)
    bh.flush_faces()
    _add_roof_details(sc, bh, b, "flat", area, pidx + 500, pid, is_poly=True)

    fp = bh.footprint
    cx = sum(float(p[0]) for p in fp) / float(len(fp))
    cz = sum(float(p[1]) for p in fp) / float(len(fp))
    eave = float(bh.eave_y)
    rh = float(bh.roof_h)
    top = eave + rh
    bx0, bx1, bz0, bz1 = _aabb_of(fp)
    hx = 0.5 * (bx1 - bx0)
    hz = 0.5 * (bz1 - bz0)
    if len(fp) >= 10 and area > 400.0 and not (area >= 2500.0 and "salzmann" in name.lower()):
        # Tank / rounded hall rim vents
        for k in range(2):
            ox = (-1.0 if k == 0 else 1.0) * min(3.5, max(1.2, hx * 0.35))
            oz = 0.0 if k == 0 else min(1.2, hz * 0.25)
            lx = min(1.2, max(0.5, hx - abs(ox) - 0.3))
            lz = min(0.9, max(0.5, hz - abs(oz) - 0.3))
            if lx >= 0.4 and lz >= 0.4:
                _box_w(sc, cx + ox - lx, cx + ox + lx, top - 0.04, top + 0.95, cz + oz - lz, cz + oz + lz, "concrete_conc")
    elif len(fp) >= 10 and area >= 2000.0:
        # Industrial handler + roof lantern
        lx = min(6.0, max(1.5, hx * 0.35))
        lz = min(2.5, max(1.0, hz * 0.30))
        _box_w(sc, cx - lx, cx + lx, top - 0.04, top + 1.55, cz - lz, cz + lz, "concrete_conc")
        ox = min(4.0, max(1.5, hx * 0.30))
        _box_w(sc, cx + ox - 1.2, cx + ox + 1.2, top - 0.04, top + 3.2, cz - 1.2, cz + 1.2, "brick_red_de")

    # Collision OBB (shrink until asphalt-clear; add_building was called with collider=False)
    gy = min(float(sc.fsb.hgt_at(p[0], p[1])) for p in fp)
    obb = _obb_from_poly(fp)
    placed_coll = False
    if obb is not None:
        ocx, ocz, oln, owd, oyaw = obb
        chosen = None
        for s in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.30, 0.24, 0.18, 0.12):
            if oln * s < 3.0 or owd * s < 3.0:
                break
            if not _obb_hits_asphalt(sc, ocx, ocz, oln * s, owd * s, oyaw):
                chosen = s
                break
        if chosen is not None and chosen >= 0.18:
            ln_ = max(2.0, oln * chosen)
            wd_ = max(2.0, owd * chosen)
            fp_c = _rot_corners(ocx, ocz, ln_, wd_, oyaw)
            base_y = gy - 0.65
            sc.register_collision_box(
                f"bpo_{pid}_{pidx:03d}", "building", ocx, ocz, ln_, wd_, oyaw, base_y, max(3.0, top - base_y), footprint_xz=fp_c
            )
            placed_coll = True
    if not placed_coll:
        # Decompose complex footprint into axis-aligned interior-clear collision boxes
        bx0, bx1, bz0, bz1 = _aabb_of(fp)
        step = 8.0
        cells = []
        nx = int((bx1 - bx0) / step) + 1
        nz = int((bz1 - bz0) / step) + 1
        for ix in range(nx):
            for iz in range(nz):
                x = bx0 + (ix + 0.5) * step
                z = bz0 + (iz + 0.5) * step
                if not _pt_in_poly(x, z, fp):
                    continue
                ok = True
                for dx, dz in (
                    (-step * 0.5 + 0.5, -step * 0.5 + 0.5), (step * 0.5 - 0.5, -step * 0.5 + 0.5),
                    (step * 0.5 - 0.5, step * 0.5 - 0.5), (-step * 0.5 + 0.5, step * 0.5 - 0.5), (0.0, 0.0),
                ):
                    if (not _pt_in_poly(x + dx, z + dz, fp)) or sc.is_asphalt(x + dx, z + dz):
                        ok = False
                        break
                if ok:
                    cells.append((ix, iz))
        rows = {}
        for ix, iz in cells:
            rows.setdefault(iz, []).append(ix)
        runs = {}
        for iz, xs in rows.items():
            xs = sorted(xs)
            st = xs[0]
            pr = xs[0]
            for x in xs[1:]:
                if x == pr + 1:
                    pr = x
                else:
                    runs.setdefault((st, pr), []).append(iz)
                    st = x
                    pr = x
            runs.setdefault((st, pr), []).append(iz)
        boxes = []
        for (a, c), zs in runs.items():
            zs = sorted(zs)
            s0 = zs[0]
            p0 = zs[0]
            for z in zs[1:] + [None]:
                if z is not None and z == p0 + 1:
                    p0 = z
                    continue
                cx_ = bx0 + (a + c + 1) * 0.5 * step
                cz_ = bz0 + (s0 + p0 + 1) * 0.5 * step
                L_ = (c - a + 1) * step
                W_ = (p0 - s0 + 1) * step
                boxes.append((cx_, cz_, L_, W_))
                if z is not None:
                    s0 = z
                    p0 = z
        if not boxes:
            # fallback tiny clear box at centroid
            cx_ = sum(p[0] for p in fp) / float(len(fp))
            cz_ = sum(p[1] for p in fp) / float(len(fp))
            if not _obb_hits_asphalt(sc, cx_, cz_, 4.0, 4.0, 0.0):
                boxes.append((cx_, cz_, 4.0, 4.0))
        base_y = gy - 0.65
        for bk_i, (cx_, cz_, L_, W_) in enumerate(boxes):
            fp_c = _rot_corners(cx_, cz_, L_, W_, 0.0)
            sc.register_collision_box(
                f"bpo_{pid}_{pidx:03d}_{bk_i:02d}", "building", cx_, cz_, L_, W_, 0.0, base_y, max(3.0, top - base_y), footprint_xz=fp_c
            )
    return bh


# ---------------------------------------------------------------------------
# Towers / hero extras
# ---------------------------------------------------------------------------
def _add_tex_tri(sc, pts_w, mat, n_ref_xz, uvs=None):
    """Single-sided textured triangle in world coords with outward reference normal."""
    ls = [sc.to_local(*p) for p in pts_w]
    nx_l, ny_l = n_ref_xz[0], -n_ref_xz[1]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[2], ls[1]]
        qu = [uvs[0], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in q]
    sc.mesh.add_face(idxs, mat, uvs=qu, smooth=False)


def _emit_stone_sill(sc, fr, u0, u1, y_top, d_in, d_out, mat="KS_CopingPaleDE", thick=0.13):
    """Projecting carved stone sill block: top slab (+0.02 slope), front lip and underside."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def W(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    ref = (nx, nz)
    yb = y_top - thick
    # top face
    sc.mesh.add_quad_auto_uv(
        sc.to_local(*W(u0, y_top, d_in)), sc.to_local(*W(u1, y_top, d_in)),
        sc.to_local(*W(u1, y_top, d_out)), sc.to_local(*W(u0, y_top, d_out)),
        mat, uv_scale=2.0, force_up=True,
    )
    # front lip
    _add_tex_quad(sc, [W(u0, yb, d_out), W(u1, yb, d_out), W(u1, y_top, d_out), W(u0, y_top, d_out)], mat, ref,
                  uv_pts=[(0.0, 0.0), ((u1 - u0) * 0.5, 0.0), ((u1 - u0) * 0.5, thick * 0.5), (0.0, thick * 0.5)])
    # underside (facing down): use flipped orientation
    sc.mesh.add_quad_auto_uv(
        sc.to_local(*W(u0, yb, d_in)), sc.to_local(*W(u1, yb, d_in)),
        sc.to_local(*W(u1, yb, d_out)), sc.to_local(*W(u0, yb, d_out)),
        mat, uv_scale=2.0,
    )


def _emit_church_facades(sc, bh, ch, wall_mat, floor_h):
    """Bespoke Gothic facade treatment for Marienkirche & St. Kunigundis (all faces):
    stone plinth + eave bands, stepped corner & bay buttresses, tall pointed-arch lancet
    windows (THA7 glass with pale stone surrounds, sill blocks & mullions) and a carved
    pointed-arch portal with stone steps on the SV-visible main face."""
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    H = yt - yb
    faces = [str(i) for i in range(bh.n_edges) if float(bh.faces[str(i)]["L"]) >= 4.0]
    # main (entrance) face = most SV-visible, fallback longest
    main_fk = None
    best_sc = -1.0
    for fk in faces:
        scv = _fg_face_score(bh.faces[fk], bh)
        if scv > best_sc:
            best_sc = scv
            main_fk = fk
    if main_fk is None:
        main_fk = max(faces, key=lambda k: float(bh.faces[k]["L"])) if faces else "0"
    n_glass = 0
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]

        def W(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        # 1) Stone plinth base band + mid stringcourse + stepped eave cornice
        _emit_face_band(sc, fr, yb - 0.05, yb + 0.62, 0.085, "stone_wall_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yb + 0.62, yb + 0.74, 0.14, "granite_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yb + H * 0.52, yb + H * 0.52 + 0.20, 0.07, "granite_de", uv_scale=2.0)
        # Cycle 7: stone weathering / travertine bands at 20 % and 38 % height
        _emit_face_band(sc, fr, yb + H * 0.20, yb + H * 0.20 + 0.11, 0.042, "granite_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yb + H * 0.38, yb + H * 0.38 + 0.09, 0.036, "stone_wall_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yb + H * 0.68, yb + H * 0.68 + 0.10, 0.040, "stone_wall_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yt - 0.48, yt - 0.30, 0.09, "granite_de", uv_scale=2.0)
        _emit_face_band(sc, fr, yt - 0.32, yt + 0.06, 0.20, "granite_de", uv_scale=2.0)
        # 2) Stepped buttresses: corners + intermediate piers on long faces
        bt_u = [0.62, L - 0.62]
        if L >= 22.0:
            bt_u += [L * 0.36, L * 0.64]
        for ub in bt_u:
            # lower stage (wide, 0.42 proud)
            _emit_face_band(sc, fr, yb + 0.10, yb + H * 0.58, 0.42, "stone_wall_de", uv_scale=2.0, u0=ub - 0.40, u1=ub + 0.40)
            # sloped weather-cap (pale stone)
            _emit_face_band(sc, fr, yb + H * 0.58, yb + H * 0.60, 0.46, "KS_CopingPaleDE", uv_scale=2.0, u0=ub - 0.46, u1=ub + 0.46)
            # upper stage (narrower, 0.24 proud) to 84 % of eave height
            _emit_face_band(sc, fr, yb + H * 0.60, yb + H * 0.84, 0.24, "stone_wall_de", uv_scale=2.0, u0=ub - 0.28, u1=ub + 0.28)
            _emit_face_band(sc, fr, yb + H * 0.84, yb + H * 0.87, 0.28, "KS_CopingPaleDE", uv_scale=2.0, u0=ub - 0.34, u1=ub + 0.34)
        # 3) Pointed-arch lancet windows between buttresses
        n_bay = max(1, int(round((L - 2.4) / 3.6)))
        bay_w = (L - 2.4) / float(n_bay)
        is_main = (fk == main_fk)
        for b in range(n_bay):
            uc = 1.2 + (b + 0.5) * bay_w
            # leave the central bay of the main face for the portal
            if is_main and (abs(uc - L * 0.5) < bay_w * 0.62) and L >= 12.0:
                continue
            ww = min(1.05, bay_w * 0.42)
            y0 = yb + H * 0.25
            y1 = min(yt - 0.70, y0 + min(3.55, H * 0.44))
            apex_y = y1 + ww * 0.62
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            if u0 < 0.9 or u1 > L - 0.9:
                continue
            # pale stone surround panel (slightly proud) + glass rect + glass pointed head
            _emit_face_band(sc, fr, y0 - 0.16, apex_y + 0.16, 0.036, "KS_CopingPaleDE", uv_scale=2.0, u0=u0 - 0.17, u1=u1 + 0.17)
            _add_tex_quad(sc, [W(u0, y0, 0.055), W(u1, y0, 0.055), W(u1, y1, 0.055), W(u0, y1, 0.055)],
                          "THA7WindowAtlasDE", (nx, nz),
                          uv_pts=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            _add_tex_tri(sc, [W(u0, y1, 0.055), W(u1, y1, 0.055), W(uc, apex_y, 0.055)],
                        "THA7WindowAtlasDE", (nx, nz), uvs=[(0.05, 0.95), (0.45, 0.95), (0.25, 1.0)])
            # Cycle 6: leaded stained-glass panels inside each lancet (ruby / cobalt /
            # amber panes flanking the centre stone mullion) so lancets read as coloured
            # church glass instead of plain dark panes from diag_marienkirchen/diag_kunigundis.
            lead_cols = ("KS_LeadGlassRubyDE", "KS_LeadGlassBlueDE", "KS_LeadGlassAmberDE")
            lh = (y1 - y0)
            panel_w = ww * 0.42
            for side_i, (pu0, pu1) in enumerate(((u0 + 0.045, uc - 0.06), (uc + 0.06, u1 - 0.045))):
                if pu1 - pu0 < 0.12:
                    continue
                for seg in range(3):
                    sy0_ = y0 + lh * (0.05 + seg * 0.31)
                    sy1_ = sy0_ + lh * 0.26
                    cidx = (side_i + seg + b) % 3
                    _add_tex_quad(sc, [W(pu0, sy0_, 0.064), W(pu1, sy0_, 0.064), W(pu1, sy1_, 0.064), W(pu0, sy1_, 0.064)],
                                  lead_cols[cidx], (nx, nz))
                    # thin dark lead came frame line around each coloured pane
                    _emit_face_band(sc, fr, sy1_, sy1_ + 0.045, 0.070, "KS_BlindLineDE", uv_scale=2.0, u0=pu0, u1=pu1)
                _emit_face_band(sc, fr, y0 + lh * 0.05, y0 + lh * 0.98, 0.070, "KS_BlindLineDE", uv_scale=2.0, u0=pu0, u1=pu0 + 0.04)
                _emit_face_band(sc, fr, y0 + lh * 0.05, y0 + lh * 0.98, 0.070, "KS_BlindLineDE", uv_scale=2.0, u0=pu1 - 0.04, u1=pu1)
            # coloured rose pane in the pointed gable head
            _add_tex_tri(sc, [W(uc - ww * 0.26, y1 - 0.06, 0.064), W(uc + ww * 0.26, y1 - 0.06, 0.064), W(uc, y1 + ww * 0.34, 0.064)],
                        "KS_LeadGlassRubyDE" if (b % 2 == 0) else "KS_LeadGlassBlueDE", (nx, nz))
            # dark stone arch trim bars along the two gable slopes + pale mullion
            _emit_face_band(sc, fr, y0, y1, 0.062, "KS_CopingPaleDE", uv_scale=2.0, u0=uc - 0.035, u1=uc + 0.035)
            # Cycle 7: carved stone tracery (pointed sub-arch voussoir bars + quatrefoil
            # medallion in the spandrel above the lancet head)
            _emit_face_band(sc, fr, y1 + 0.04, y1 + 0.16, 0.060, "KS_CopingPaleDE", uv_scale=2.0, u0=u0 - 0.10, u1=u1 + 0.10)
            _add_tex_tri(sc, [W(u0 - 0.10, y1 + 0.16, 0.058), W(u1 + 0.10, y1 + 0.16, 0.058), W(uc, apex_y + 0.28, 0.058)],
                        "KS_CopingPaleDE", (nx, nz))
            _add_tex_tri(sc, [W(u0 + 0.08, y1 + 0.19, 0.064), W(u1 - 0.08, y1 + 0.19, 0.064), W(uc, apex_y + 0.16, 0.064)],
                        "granite_de", (nx, nz))
            # quatrefoil stone medallion centred above the arch
            for qdx in (-0.14, 0.14, 0.0):
                qdy = 0.0 if qdx != 0.0 else 0.15
                _emit_face_band(sc, fr, apex_y + 0.34 + qdy - 0.07, apex_y + 0.34 + qdy + 0.07, 0.066, "granite_de",
                                uv_scale=2.0, u0=uc + qdx - 0.075, u1=uc + qdx + 0.075)
            _emit_stone_sill(sc, fr, u0 - 0.22, u1 + 0.22, y0 - 0.02, 0.036, 0.22, "KS_CopingPaleDE", thick=0.14)
            # twin small arch spandrels: dark recess strip above surround header
            _emit_face_band(sc, fr, apex_y + 0.16, apex_y + 0.24, 0.045, "granite_de", uv_scale=2.0, u0=u0 - 0.17, u1=u1 + 0.17)
            n_glass += 1
        # 4) Carved pointed-arch portal + steps on the main entrance face
        if is_main and L >= 9.0:
            uc = L * 0.5
            pw = 1.30
            ph = min(3.25, H * 0.44)
            u0, u1 = uc - pw * 0.5 - 0.28, uc + pw * 0.5 + 0.28
            y_top_s = yb + 0.55 + ph + 0.85
            # projecting pale stone portal surround (outer order)
            _emit_face_band(sc, fr, yb + 0.55, y_top_s, 0.16, "stone_wall_de", uv_scale=2.0, u0=u0 - 0.34, u1=u1 + 0.34)
            _emit_face_band(sc, fr, yb + 0.55, y_top_s - 0.25, 0.20, "KS_CopingPaleDE", uv_scale=2.0, u0=u0 - 0.15, u1=u0 + 0.05)
            _emit_face_band(sc, fr, yb + 0.55, y_top_s - 0.25, 0.20, "KS_CopingPaleDE", uv_scale=2.0, u0=u1 - 0.05, u1=u1 + 0.15)
            # recessed dark doorway + pointed tympanum glass
            dj0, dj1 = uc - pw * 0.5, uc + pw * 0.5
            dy1 = yb + 0.55 + ph
            _add_tex_quad(sc, [W(dj0, yb + 0.58, 0.075), W(dj1, yb + 0.58, 0.075), W(dj1, dy1, 0.075), W(dj0, dy1, 0.075)],
                          "plinth_dark_de", (nx, nz))
            _add_tex_tri(sc, [W(dj0, dy1, 0.075), W(dj1, dy1, 0.075), W(uc, dy1 + pw * 0.72, 0.075)],
                        "THA7WindowAtlasDE", (nx, nz), uvs=[(0.05, 0.90), (0.45, 0.90), (0.25, 1.0)])
            # arched stone gable hood over the portal
            apt = yb + 0.55 + ph + pw * 0.72
            _add_tex_tri(sc, [W(u0 - 0.05, apt + 0.02, 0.19), W(u1 + 0.05, apt + 0.02, 0.19), W(uc, apt + 0.95, 0.19)],
                        "KS_CopingPaleDE", (nx, nz), uvs=[(0, 0), (2, 0), (1, 1)])
            # Cycle 8: rose-window medallion on the gable above the portal hood
            ry_ = apt + 1.55
            _emit_face_band(sc, fr, ry_ - 0.72, ry_ + 0.72, 0.045, "KS_CopingPaleDE", uv_scale=2.0, u0=uc - 0.72, u1=uc + 0.72)
            _add_tex_quad(sc, [W(uc - 0.52, ry_ - 0.52, 0.072), W(uc + 0.52, ry_ - 0.52, 0.072),
                               W(uc + 0.52, ry_ + 0.52, 0.072), W(uc - 0.52, ry_ + 0.52, 0.072)],
                          "THA7WindowAtlasDE", (nx, nz), uv_pts=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            # rose tracery: cross spokes + 2 diagonal spokes (stepped bands) + amber boss
            for (sa_, sb_, sy0_, sy1_) in (
                (uc - 0.035, uc + 0.035, ry_ - 0.52, ry_ + 0.52),
                (uc - 0.52, uc + 0.52, ry_ - 0.035, ry_ + 0.035),
            ):
                _emit_face_band(sc, fr, sy0_, sy1_, 0.082, "KS_CopingPaleDE", uv_scale=2.0, u0=sa_, u1=sb_)
            for (ua_, va_, ub_, vb_) in ((uc - 0.36, ry_ - 0.36, uc + 0.36, ry_ + 0.36),
                                          (uc - 0.36, ry_ + 0.36, uc + 0.36, ry_ - 0.36)):
                for kk_ in range(3):
                    t0_ = kk_ / 3.0; t1_ = (kk_ + 1) / 3.0
                    x0_ = ua_ + (ub_ - ua_) * t0_; x1_ = ua_ + (ub_ - ua_) * t1_
                    y0_ = va_ + (vb_ - va_) * t0_; y1_ = va_ + (vb_ - va_) * t1_
                    cx_ = 0.5 * (x0_ + x1_); cy_ = 0.5 * (y0_ + y1_)
                    _emit_face_band(sc, fr, cy_ - 0.035, cy_ + 0.035, 0.080, "KS_CopingPaleDE", uv_scale=2.0, u0=cx_ - 0.085, u1=cx_ + 0.085)
            _emit_face_band(sc, fr, ry_ - 0.11, ry_ + 0.11, 0.086, "KS_LeadGlassAmberDE", uv_scale=2.0, u0=uc - 0.11, u1=uc + 0.11)
            # stone steps (3 treads projecting up to 0.95 m; clamped if asphalt is near)
            proj = 0.95
            for pr in (0.95, 0.75, 0.55, 0.36):
                okp = True
                for su in (uc - 1.3, uc, uc + 1.3):
                    for dd in (0.3, pr):
                        wx, wz = p0x + ux * su + nx * dd, p0z + uz * su + nz * dd
                        if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                            okp = False
                            break
                    if not okp:
                        break
                if okp:
                    proj = pr
                    break
                proj = 0.30
            gy_p = float(sc.fsb.hgt_at(p0x + ux * uc + nx * 0.4, p0z + uz * uc + nz * 0.4))
            step_w = pw * 0.5 + 0.75
            top_step = yb + 0.34
            for k in range(3):
                y_step = min(top_step, gy_p + 0.46 - k * 0.15)
                d1 = proj * (1.0 - k * 0.28)
                d0 = 0.0
                ya = y_step - 0.16
                _add_tex_quad(sc, [W(uc - step_w, ya, d1), W(uc + step_w, ya, d1), W(uc + step_w, y_step, d1), W(uc - step_w, y_step, d1)],
                              "granite_de", (nx, nz),
                              uv_pts=[(0, 0), (3.0, 0), (3.0, 0.3), (0, 0.3)])
                sc.mesh.add_quad_auto_uv(
                    sc.to_local(*W(uc - step_w, y_step, d0)), sc.to_local(*W(uc + step_w, y_step, d0)),
                    sc.to_local(*W(uc + step_w, y_step, d1)), sc.to_local(*W(uc - step_w, y_step, d1)),
                    "granite_de", uv_scale=0.5, force_up=True,
                )
    return n_glass


def _add_tower(sc, cx, cz, size, height, spire_h, wall_mat, roof_mat, name):
    gy = sc.fsb.hgt_at(cx, cz)
    y0 = gy - 0.7
    y1 = gy + height
    hs = size * 0.5
    _add_box_prism(sc, cx, cz, size, size, 0.0, y0, y1, wall_mat)
    # Cycle 5: stone tower plinth, corner pilasters, moulded stringcourses
    _add_box_prism(sc, cx, cz, size + 0.55, size + 0.55, 0.0, y0, gy + 1.35, "stone_wall_de")
    _add_box_prism(sc, cx, cz, size + 0.72, size + 0.72, 0.0, gy + 1.30, gy + 1.62, "granite_de")
    for band_f in (0.40, 0.66, 0.83):
        yb_ = gy + height * band_f
        _add_box_prism(sc, cx, cz, size + 0.24, size + 0.24, 0.0, yb_ - 0.16, yb_ + 0.16, "granite_de")
    for sx_ in (-1.0, 1.0):
        for sz_ in (-1.0, 1.0):
            px = cx + sx_ * (hs - 0.10)
            pz = cz + sz_ * (hs - 0.10)
            _add_box_prism(sc, px, pz, 0.42, 0.42, 0.0, gy + 1.62, y1 - 0.45, wall_mat)
    # Helper: emit a rectangle on one of the 4 tower faces (dir: 0=S(+z),1=N(-z),2=E(+x),3=W(-x))
    def face_ref(face_i):
        return {0: (0.0, 1.0), 1: (0.0, -1.0), 2: (1.0, 0.0), 3: (-1.0, 0.0)}[face_i]

    def face_rect(face_i, u_off, y_lo, y_hi, half_w, proud, mat, uv_pts=None):
        if face_i == 0:
            p = [(cx + u_off - half_w, y_lo, cz + hs + proud), (cx + u_off + half_w, y_lo, cz + hs + proud),
                 (cx + u_off + half_w, y_hi, cz + hs + proud), (cx + u_off - half_w, y_hi, cz + hs + proud)]
        elif face_i == 1:
            p = [(cx + u_off + half_w, y_lo, cz - hs - proud), (cx + u_off - half_w, y_lo, cz - hs - proud),
                 (cx + u_off - half_w, y_hi, cz - hs - proud), (cx + u_off + half_w, y_hi, cz - hs - proud)]
        elif face_i == 2:
            p = [(cx + hs + proud, y_lo, cz + u_off + half_w), (cx + hs + proud, y_lo, cz + u_off - half_w),
                 (cx + hs + proud, y_hi, cz + u_off - half_w), (cx + hs + proud, y_hi, cz + u_off + half_w)]
        else:
            p = [(cx - hs - proud, y_lo, cz - u_off - half_w), (cx - hs - proud, y_lo, cz - u_off + half_w),
                 (cx - hs - proud, y_hi, cz - u_off + half_w), (cx - hs - proud, y_hi, cz - u_off - half_w)]
        if uv_pts is not None:
            _add_tex_quad(sc, p, mat, face_ref(face_i), uv_pts=uv_pts)
        else:
            _oriented_quad(sc, p, mat, ref_w=(cx, 0.5 * (y_lo + y_hi), cz))

    # Belfry louvre openings (2 per face) between the 66 % and 83 % stringcourses
    yb0 = gy + height * 0.66 + 0.25
    yb1 = gy + height * 0.83 - 0.22
    for fi in range(4):
        for uo in (-size * 0.24, size * 0.24):
            face_rect(fi, uo, yb0 - 0.10, yb1 + 0.10, 0.62, 0.045, "KS_CopingPaleDE")
            face_rect(fi, uo, yb0, yb1, 0.48, 0.062, "plinth_dark_de")
            # 4 louvre slats
            for k in range(4):
                ys = yb0 + 0.16 + (yb1 - yb0 - 0.32) * k / 3.0
                face_rect(fi, uo, ys - 0.055, ys + 0.055, 0.46, 0.085, "DarkMetalFrameDE")
        # clock face in the stage below (2 faces: S & E / N & W alternating) - all 4 for crispness
        yc = gy + height * 0.54
        face_rect(fi, 0.0, yc - 0.78, yc + 0.78, 0.78, 0.045, "plinth_dark_de")
        face_rect(fi, 0.0, yc - 0.68, yc + 0.68, 0.68, 0.066, "KS_CopingPaleDE")
        # clock hands (vertical + angled)
        face_rect(fi, 0.0, yc - 0.05, yc + 0.52, 0.055, 0.088, "DarkMetalFrameDE")
        face_rect(fi, 0.26, yc - 0.05, yc + 0.06, 0.30, 0.088, "DarkMetalFrameDE")
    # Cornice block, slate spire, corner pinnacles, lucarnes & cross
    _add_box_prism(sc, cx, cz, size + 0.45, size + 0.45, 0.0, y1 - 0.45, y1 + 0.25, "granite_de")
    yb = y1 + 0.25
    cs = _rot_corners(cx, cz, size + 0.15, size + 0.15, 0.0)
    apex = (cx, yb + spire_h, cz)
    for i in range(4):
        p0 = cs[i]
        p1 = cs[(i + 1) % 4]
        la = sc.to_local(p0[0], yb, p0[1])
        lb = sc.to_local(p1[0], yb, p1[1])
        lc = sc.to_local(apex[0], apex[1], apex[2])
        sc.mesh.add_tri_world(la, lb, lc, roof_mat)
    # 4 corner pinnacles (small octagonal spires with pale caps)
    for sx_ in (-1.0, 1.0):
        for sz_ in (-1.0, 1.0):
            px = cx + sx_ * (hs + 0.06)
            pz = cz + sz_ * (hs + 0.06)
            _add_box_prism(sc, px, pz, 0.58, 0.58, 0.0, yb - 0.16, yb + 0.24, "granite_de")
            pcs = _rot_corners(px, pz, 0.56, 0.56, 0.0)
            p_apex = (px, yb + 2.15, pz)
            for i in range(4):
                q0, q1 = pcs[i], pcs[(i + 1) % 4]
                sc.mesh.add_tri_world(sc.to_local(q0[0], yb + 0.24, q0[1]), sc.to_local(q1[0], yb + 0.24, q1[1]), sc.to_local(*p_apex), roof_mat)
            _add_beam(sc, (px, yb + 2.10, pz), (px, yb + 2.62, pz), 0.026, "GalvSteelDE")
    # Spire lucarnes (4 small slate dormers near the spire base)
    for i in range(4):
        a0 = cs[i]
        a1 = cs[(i + 1) % 4]
        mx, mz = 0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1])
        dx, dz = mx - cx, mz - cz
        dl = math.hypot(dx, dz) or 1.0
        ox, oz = dx / dl * 0.92, dz / dl * 0.92
        face_rect(i, 0.0, yb + 0.42, yb + 1.42, 0.42, 0.10, "plinth_dark_de")
        face_rect(i, 0.0, yb + 0.66, yb + 1.30, 0.24, 0.135, "THA7WindowAtlasDE")
    top = apex[1]
    _add_beam(sc, (cx, top - 0.3, cz), (cx, top + 2.15, cz), 0.065, "GalvSteelDE")
    _add_beam(sc, (cx - 0.62, top + 1.32, cz), (cx + 0.62, top + 1.32, cz), 0.050, "GalvSteelDE")
    _add_box_prism(sc, cx, cz, 0.34, 0.34, 0.0, top - 0.02, top + 0.24, "GalvSteelDE")
    fp = _rot_corners(cx, cz, size, size, 0.0)
    sc.register_collision_box(name, "building", cx, cz, size, size, 0.0, gy, (y1 - gy) + spire_h, footprint_xz=fp)
    return gy


def _add_minaret(sc, cx, cz, height, name):
    gy = sc.fsb.hgt_at(cx, cz)
    l0 = sc.to_local(cx, gy - 0.5, cz)
    lx, ly = l0[0], l0[1]
    zb = l0[2]
    z1 = sc.to_local(cx, gy + height, cz)[2]
    sc.mesh.add_cylinder_world(lx, ly, zb, z1, 0.90, "plaster_cream_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, sc.to_local(cx, gy + height - 2.8, cz)[2], sc.to_local(cx, gy + height - 2.4, cz)[2], 1.28, "granite_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z1, sc.to_local(cx, gy + height + 2.6, cz)[2], 0.55, "plaster_cream_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, sc.to_local(cx, gy + height + 2.6, cz)[2], sc.to_local(cx, gy + height + 4.6, cz)[2], 0.16, "GalvSteelDE", segs=6, cap_top=True)
    fp = _rot_corners(cx, cz, 1.8, 1.8, 0.0)
    sc.register_collision_box(name, "building", cx, cz, 1.8, 1.8, 0.0, gy, height + 4.6, footprint_xz=fp)


def _add_zuber_pavilion(sc, cx=8601.5, cz=-6021.5):
    """Cycle 7: modest 1-storey ZUBER corner kiosk/pavilion rebuilt off-axis (7.5 m
    south-west of the sv_commons_02 camera, 54 deg off its heading) so the masked
    stock-annex gap is architecturally closed without re-enclosing the street view."""
    gy = float(sc.fsb.hgt_at(cx, cz))
    hx, hz = 2.30, 1.70
    y0 = gy - 0.30
    y1 = gy + 6.90
    _add_box_prism(sc, cx, cz, 2 * hx, 2 * hz, 0.0, y0, y1, "plaster_warm_de")
    # flat roof deck + pale coping parapet, dark plinth band
    _add_box_prism(sc, cx, cz, 2 * hx + 0.16, 2 * hz + 0.16, 0.0, y1 - 0.10, y1 + 0.16, "KS_CopingPaleDE")
    _add_box_prism(sc, cx, cz, 2 * hx + 0.18, 2 * hz + 0.18, 0.0, gy - 0.05, gy + 0.32, "granite_de")
    cs = _rot_corners(cx, cz, 2 * hx, 2 * hz, 0.0)
    # roof surface quad
    lr = [sc.to_local(p[0], y1 + 0.165, p[1]) for p in cs]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lr], "roof_metal_de", smooth=False)

    def emit_wall(p0, p1, nx, nz, with_sign=False, with_awning=False):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        fr = {"p0": p0, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "y_base": gy, "y_top": y1}

        def W(u, y, d=0.0):
            return (p0[0] + ux * u + nx * d, y, p0[1] + uz * u + nz * d)

        # floor stringcourse + shadowline + eave band
        _emit_face_band(sc, fr, gy + 3.78, gy + 3.92, 0.045, "KS_CopingPaleDE", uv_scale=2.0)
        _emit_face_band(sc, fr, y1 - 0.30, y1 + 0.04, 0.115, "KS_CopingPaleDE", uv_scale=2.0)
        # glazing band with dark frame + mullions + bright display panels
        m = 0.42
        u0, u1 = m, L - m
        _add_tex_quad(sc, [W(u0 - 0.08, gy + 0.24, 0.03), W(u1 + 0.08, gy + 0.24, 0.03),
                           W(u1 + 0.08, gy + 3.02, 0.03), W(u0 - 0.08, gy + 3.02, 0.03)],
                      "DarkMetalFrameDE", (nx, nz))
        _add_tex_quad(sc, [W(u0, gy + 0.30, 0.046), W(u1, gy + 0.30, 0.046),
                           W(u1, gy + 2.94, 0.046), W(u0, gy + 2.94, 0.046)],
                      "THA7WindowAtlasDE", (nx, nz))
        nm = 3
        for k in range(nm + 1):
            um = u0 + (u1 - u0) * k / float(nm)
            _add_tex_quad(sc, [W(um - 0.045, gy + 0.28, 0.060), W(um + 0.045, gy + 0.28, 0.060),
                               W(um + 0.045, gy + 2.96, 0.060), W(um - 0.045, gy + 2.96, 0.060)],
                          "DarkMetalFrameDE", (nx, nz))
        _emit_shop_display_panels(sc, fr, u0, u1, gy + 0.38, gy + 2.86, 0.052, nm, seed=2)
        # projecting stone sill ledge under the glazing
        sc.mesh.add_quad_auto_uv(sc.to_local(*W(u0 - 0.12, gy + 0.24, 0.03)), sc.to_local(*W(u1 + 0.12, gy + 0.24, 0.03)),
                                 sc.to_local(*W(u1 + 0.12, gy + 0.24, 0.17)), sc.to_local(*W(u0 - 0.12, gy + 0.24, 0.17)),
                                 "KS_CopingPaleDE", uv_scale=2.0, force_up=True)
        # fascia band (with crisp ZUBER sign on the two camera-facing walls)
        _emit_face_band(sc, fr, gy + 3.06, gy + 3.70, 0.085, "KS_FrameWarmDE", uv_scale=2.0, u0=m, u1=L - m)
        _emit_face_band(sc, fr, gy + 3.68, gy + 3.78, 0.105, "KS_CopingPaleDE", uv_scale=2.0, u0=m - 0.04, u1=L - m + 0.04)
        if with_sign:
            skey = _ks_sign_key(sc, "ZUBER", "green")
            _add_tex_quad(sc, [W(u0 + 0.10, gy + 3.14, 0.115), W(u1 - 0.10, gy + 3.14, 0.115),
                               W(u1 - 0.10, gy + 3.64, 0.115), W(u0 + 0.10, gy + 3.64, 0.115)],
                          skey, (nx, nz))
        if with_awning:
            _emit_striped_awning(sc, fr, m + 0.06, L - m - 0.06, gy + 3.04, 1.15, 0.34, scheme="green")
        # upper window pair (dark recessed THA7 with white surround) on the first floor
        for uc in (L * 0.30, L * 0.70):
            _emit_face_band(sc, fr, gy + 4.55, gy + 6.35, 0.030, "KS_CopingPaleDE", uv_scale=2.0, u0=uc - 0.78, u1=uc + 0.78)
            _add_tex_quad(sc, [W(uc - 0.60, gy + 4.74, 0.048), W(uc + 0.60, gy + 4.74, 0.048),
                               W(uc + 0.60, gy + 6.16, 0.048), W(uc - 0.60, gy + 6.16, 0.048)],
                          "THA7WindowAtlasDE", (nx, nz), uv_pts=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            _add_tex_quad(sc, [W(uc - 0.025, gy + 4.74, 0.062), W(uc + 0.025, gy + 4.74, 0.062),
                               W(uc + 0.025, gy + 6.16, 0.062), W(uc - 0.025, gy + 6.16, 0.062)],
                          "WhiteFrameDE", (nx, nz))

    # corners order: [SW, SE, NE, NW] (rot_corners returns 4 CCW-ish corners)
    # Build all 4 wall strips from actual rotated corners so orientation is exact.
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        ex, ez = b[1] - a[1], -(b[0] - a[0])
        el = math.hypot(ex, ez) or 1.0
        nx, nz = ex / el, ez / el
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        facing_cam = (nx * 0.95 + nz * -0.31) > 0.2   # camera lies east/north of pavilion
        emit_wall(a, b, nx, nz, with_sign=facing_cam, with_awning=(nx > 0.7))
    fp = [(float(p[0]), float(p[1])) for p in cs]
    sc.register_collision_box("zuber_pavilion", "building", cx, cz, 2 * hx, 2 * hz, 0.0, gy, y1 - gy, footprint_xz=fp)


def _add_church_towers(sc, domain):
    if _in_domain(8812.5, -6008.5, domain):
        _add_tower(sc, 8812.5, -6008.5, 5.6, 16.4, 9.6, "plaster_cream_de", "roof_slate_de", "marienkirche_tower")
    if _in_domain(8552.5, -6163.5, domain):
        _add_tower(sc, 8552.5, -6163.5, 5.2, 15.5, 8.8, "plaster_cream_de", "roof_slate_de", "kunigundis_tower")
    if _in_domain(8872.0, -6164.0, domain):
        _add_minaret(sc, 8872.0, -6164.0, 15.0, "hosseinia_minaret")


def _add_hero_extras(sc, domain, hero_tops):
    if _in_domain(9144.9, -5611.5, domain) and "babylon musikbunker" in hero_tops:
        b = None
        for bb in ALL_BUILDINGS:
            if "Babylon" in str(bb.get("name") or ""):
                b = bb
                break
        if b is not None:
            cx, cz = float(b["cx"]), float(b["cz"])
            top = float(hero_tops["babylon musikbunker"])
            _add_beam(sc, (cx, top - 0.45, cz), (cx, top + 6.8, cz), 0.07, "GalvSteelDE")
            _add_beam(sc, (cx - 1.1, top + 2.4, cz), (cx + 1.1, top + 2.4, cz), 0.04, "GalvSteelDE")
            _box_w(sc, cx + 2.2 - 1.1, cx + 2.2 + 1.1, top - 0.06, top + 0.85, cz - 1.6 - 0.9, cz - 1.6 + 0.9, "concrete_conc")
    if _in_domain(8177.4, -5644.2, domain):
        gy = float(sc.fsb.hgt_at(8177.0, -5644.0))
        yaw = 39.7
        cx, cz = 8177.4, -5644.2
        _add_box_prism(sc, cx, cz, 12.0, 3.2, yaw, gy + 3.55, gy + 4.05, "granite_de")
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        for k in range(4):
            ox = -4.8 + k * 3.2
            lxw = cx + ox * ca + 1.45 * sa
            lzw = cz - ox * sa + 1.45 * ca
            _add_beam(sc, (lxw, gy - 0.9, lzw), (lxw, gy + 3.60, lzw), 0.20, "plaster_cream_de")
    if _in_domain(8951.4, -5471.0, domain) and "lidl" in hero_tops:
        b = None
        for bb in ALL_BUILDINGS:
            if str(bb.get("name") or "") == "Lidl":
                b = bb
                break
        if b is not None:
            cx, cz = float(b["cx"]), float(b["cz"])
            top = float(hero_tops["lidl"])
            _add_box_prism(sc, cx - 1.5, cz + 1.0, 16.0, 3.2, 38.0, top - 0.04, top + 0.72, "GalvSteelDE")
            _add_box_prism(sc, cx + 4.0, cz - 5.0, 5.0, 3.0, 38.0, top - 0.04, top + 1.05, "concrete_conc")
    # ---- Cycle 5: Zollamt Kassel street facade plaque + pilasters --------------------
    if _in_domain(8168.9, -5648.2, domain):
        try:
            bz = None
            for bb in ALL_BUILDINGS:
                if str(bb.get("id", "")).lower() == "building_dehe06180000xgdt":
                    bz = bb
                    break
            poly_z = [(float(p[0]), float(p[1])) for p in ((bz or {}).get("polygon_world") or [])]
            # longest SE-facing edge of the real Zollamt polygon
            best_e = None
            for i in range(len(poly_z)):
                p0 = poly_z[i]
                p1 = poly_z[(i + 1) % len(poly_z)]
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(dx, dz)
                nx, nz = dz / L, -dx / L
                mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                if (mx - 8168.9) * nx + (mz + 5648.0) * nz < 0:
                    nx, nz = -nx, -nz
                if nz > 0.3 and (best_e is None or L > best_e[0]):
                    best_e = (L, mx, mz, nx, nz, dx / L, dz / L)
            if best_e is not None:
                L, mx, mz, nx, nz, tx, tz = best_e
                gz = float(sc.fsb.hgt_at(mx, mz))
                yb = gz + 2.65
                sw = min(8.6, L * 0.24)
                skey = _ks_sign_key(sc, "ZOLLAMT KASSEL", "white")
                # backing steel frame + white fascia sign
                p_b = [(mx - tx * (sw * 0.5 + 0.18) + nx * 0.12, yb - 0.09, mz - tz * (sw * 0.5 + 0.18) + nz * 0.12),
                       (mx + tx * (sw * 0.5 + 0.18) + nx * 0.12, yb - 0.09, mz + tz * (sw * 0.5 + 0.18) + nz * 0.12),
                       (mx + tx * (sw * 0.5 + 0.18) + nx * 0.12, yb + 1.01, mz + tz * (sw * 0.5 + 0.18) + nz * 0.12),
                       (mx - tx * (sw * 0.5 + 0.18) + nx * 0.12, yb + 1.01, mz - tz * (sw * 0.5 + 0.18) + nz * 0.12)]
                _add_tex_quad(sc, p_b, "DarkMetalFrameDE", (nx, nz), uv_pts=[(0, 0), (1, 0), (1, 1), (0, 1)])
                p_f = [(mx - tx * sw * 0.5 + nx * 0.16, yb, mz - tz * sw * 0.5 + nz * 0.16),
                       (mx + tx * sw * 0.5 + nx * 0.16, yb, mz + tz * sw * 0.5 + nz * 0.16),
                       (mx + tx * sw * 0.5 + nx * 0.16, yb + 0.92, mz + tz * sw * 0.5 + nz * 0.16),
                       (mx - tx * sw * 0.5 + nx * 0.16, yb + 0.92, mz - tz * sw * 0.5 + nz * 0.16)]
                _add_tex_quad(sc, p_f, skey, (nx, nz), uv_pts=[(0, 0), (1, 0), (1, 1), (0, 1)])
                # classical pilasters flanking the eave at both ends of this facade
                for su in (-L * 0.42, L * 0.42):
                    px_, pz_ = mx + tx * su + nx * 0.16, mz + tz * su + nz * 0.16
                    _add_box_prism(sc, px_, pz_, 0.70, 0.34, math.degrees(math.atan2(-tz, tx)), gz + 0.65, gz + 9.4, "plaster_cream_de")
                    _add_box_prism(sc, px_, pz_, 0.92, 0.46, math.degrees(math.atan2(-tz, tx)), gz + 9.4, gz + 9.85, "granite_de")
        except Exception:
            pass
    # ---- Cycle 5: Alte Salzmannfabrik chimneys, roof monitors, crane davit & vents ----
    if _in_domain(8530.3, -6392.6, domain):
        try:
            bsz = None
            for bb in ALL_BUILDINGS:
                if str(bb.get("id", "")).lower() == "way/259516737":
                    bsz = bb
                    break
            if bsz is not None:
                spoly = _trim_poly(sc, bsz.get("polygon_world") or [], domain, "way/259516737")
                if spoly is not None and len(spoly) >= 5:
                    sz_area = kbk._poly_area_xz(spoly)
                    gs0 = min(float(sc.fsb.hgt_at(p[0], p[1])) for p in spoly)
                    y_roof = gs0 + 10.10
                    y_par = gs0 + 10.65
                    # twin tall brick chimney stacks with stone corbel caps & clay pots
                    for (px, pz) in ((8528.0, -6320.0), (8549.0, -6372.0)):
                        if not _pt_in_poly(px, pz, spoly):
                            cx0 = sum(p[0] for p in spoly) / len(spoly)
                            cz0 = sum(p[1] for p in spoly) / len(spoly)
                            px, pz = 0.6 * px + 0.4 * cx0, 0.6 * pz + 0.4 * cz0
                        if not _pt_in_poly(px, pz, spoly):
                            continue
                        _add_box_prism(sc, px, pz, 1.55, 1.55, 0.0, y_roof - 0.1, y_roof + 7.2, "brick_red_de")
                        _add_box_prism(sc, px, pz, 1.75, 1.75, 0.0, y_roof + 4.6, y_roof + 4.95, "granite_de")
                        _add_box_prism(sc, px, pz, 1.90, 1.90, 0.0, y_roof + 7.05, y_roof + 7.45, "granite_de")
                        _add_box_prism(sc, px, pz, 1.20, 1.20, 0.0, y_roof + 7.45, y_roof + 7.70, "plinth_dark_de")
                        l_c = sc.to_local(px - 0.34, y_roof + 7.7, pz)
                        sc.mesh.add_cylinder_world(l_c[0], l_c[1], l_c[2], sc.to_local(px - 0.34, y_roof + 8.45, pz)[2], 0.26, "plaster_warm_de", segs=8, cap_top=True)
                        l_c2 = sc.to_local(px + 0.34, y_roof + 7.7, pz)
                        sc.mesh.add_cylinder_world(l_c2[0], l_c2[1], l_c2[2], sc.to_local(px + 0.34, y_roof + 8.45, pz)[2], 0.26, "plaster_warm_de", segs=8, cap_top=True)
                    # 3 roof monitors (north-light ventilators) on the long roof deck
                    for (px, pz, yw) in ((8526.0, -6344.0, 12.0), (8536.0, -6364.0, 12.0), (8508.0, -6372.0, -22.0)):
                        if not _pt_in_poly(px, pz, spoly):
                            continue
                        _add_box_prism(sc, px, pz, 6.4, 2.1, yw, y_par - 0.05, y_par + 1.05, "roof_metal_de")
                        rad = math.radians(yw)
                        ca_, sa_ = math.cos(rad), math.sin(rad)
                        for sgn_ in (-1.0, 1.0):
                            # glazed monitor cheeks (THA7 strip, slightly proud)
                            mx_ = px + sgn_ * 1.08 * sa_
                            mz_ = pz + sgn_ * 1.08 * ca_
                            q = [(mx_ - ca_ * 2.9, y_par + 0.32, mz_ + sa_ * 2.9),
                                 (mx_ + ca_ * 2.9, y_par + 0.32, mz_ - sa_ * 2.9),
                                 (mx_ + ca_ * 2.9, y_par + 0.82, mz_ - sa_ * 2.9),
                                 (mx_ - ca_ * 2.9, y_par + 0.82, mz_ + sa_ * 2.9)]
                            _add_tex_quad(sc, q, "THA7WindowAtlasDE", (sgn_ * sa_, sgn_ * ca_),
                                          uv_pts=[(0.0, 0.1), (3.0, 0.1), (3.0, 0.42), (0.0, 0.42)])
                    # crane davit on the roof
                    cxn, czn = 8534.0, -6350.0
                    if _pt_in_poly(cxn, czn, spoly):
                        yb0, yt0 = y_par - 0.05, y_par + 6.4
                        _add_beam(sc, (cxn, yb0, czn), (cxn, yt0, czn), 0.16, "GalvSteelDE")
                        _add_box_prism(sc, cxn, czn, 1.1, 1.1, 0.0, yb0, yb0 + 0.55, "concrete_conc")
                        jx, jz = cxn - 4.6, czn - 2.6
                        _add_beam(sc, (cxn, yt0 - 0.25, czn), (jx, yt0 - 0.25, jz), 0.12, "GalvSteelDE")
                        _add_beam(sc, (cxn, yt0 + 0.95, czn), (jx, yt0 - 0.20, jz), 0.045, "GalvSteelDE")
                        _add_beam(sc, (jx, yt0 - 0.25, jz), (jx, yt0 - 2.6, jz), 0.035, "CatenaryWireDE")
                        _add_beam(sc, (jx, yt0 - 2.6, jz), (jx, yt0 - 2.95, jz), 0.14, "RedSteelDE")
                        _add_beam(sc, (jx - 0.35, yt0 - 2.95, jz), (jx + 0.35, yt0 - 2.95, jz), 0.062, "RedSteelDE")
                    # 3 galvanised roof vent cowls
                    for (vx, vz) in ((8512.0, -6330.0), (8550.0, -6392.0), (8488.0, -6388.0)):
                        if _pt_in_poly(vx, vz, spoly):
                            lv = sc.to_local(vx, y_par - 0.05, vz)
                            sc.mesh.add_cylinder_world(lv[0], lv[1], lv[2], sc.to_local(vx, y_par + 1.25, vz)[2], 0.34, "GalvSteelDE", segs=6, cap_top=True)
                            lv2 = sc.to_local(vx, y_par + 1.25, vz)
                            sc.mesh.add_cylinder_world(lv2[0], lv2[1], lv2[2], sc.to_local(vx, y_par + 1.48, vz)[2], 0.52, "plinth_dark_de", segs=6, cap_top=True)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Clearance helpers
# ---------------------------------------------------------------------------
def _spot_clear(sc, wx, wz, r, check_bbox=True):
    if check_bbox and not (BBOX[0] + 2.5 < wx < BBOX[1] - 2.5 and BBOX[2] + 2.5 < wz < BBOX[3] - 2.5):
        return False
    if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
        return False
    for k in range(12):
        a = k * math.pi / 6.0
        for rr in (r * 0.55, r):
            px, pz = wx + math.cos(a) * rr, wz + math.sin(a) * rr
            if sc.is_asphalt(px, pz) or _audit_asphalt(px, pz):
                return False
    for brec in sc.building_records:
        fp = brec.footprint
        xs = [float(p[0]) for p in fp]
        zs = [float(p[1]) for p in fp]
        if min(xs) - 1.0 <= wx <= max(xs) + 1.0 and min(zs) - 1.0 <= wz <= max(zs) + 1.0:
            return False
    return True


def _find_clear(sc, wx, wz, r, rmax=9.0):
    if _spot_clear(sc, wx, wz, r):
        return (wx, wz)
    best = None
    step = 1.5
    n = int(rmax / step)
    for ix in range(-n, n + 1):
        for iz in range(-n, n + 1):
            x = wx + ix * step
            z = wz + iz * step
            d = math.hypot(ix * step, iz * step)
            if _spot_clear(sc, x, z, r):
                if best is None or d < best[0]:
                    best = (d, x, z)
    if best is not None:
        return (best[1], best[2])
    return None


def _pt_in_poly(x, z, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x1, z1 = float(poly[i][0]), float(poly[i][1])
        x2, z2 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1):
            c = not c
    return c


def _shelter_ok(sc, cx, cz, yaw, L=5.3, D=1.65, pm=0.25):
    r = math.radians(yaw)
    ca, sa = math.cos(r), math.sin(r)
    for lx in (-L * 0.5, L * 0.5, 0.0):
        for lz in (-D * 0.5, D * 0.5):
            dls = (-pm, 0.0, pm) if abs(lx) > 1.0 else (0.0,)
            dws = (-pm, 0.0, pm) if abs(lz) > 0.5 else (0.0,)
            for dl in dls:
                for dw in dws:
                    px = cx + lx * ca + lz * sa + (dl * ca + dw * sa)
                    pz = cz - lx * sa + lz * ca + (-dl * sa + dw * ca)
                    if not (BBOX[0] + 2.0 < px < BBOX[1] - 2.0 and BBOX[2] + 2.0 < pz < BBOX[3] - 2.0):
                        return False
                    if sc.is_asphalt(px, pz):
                        return False
    cs = _rot_corners(cx, cz, L, D, yaw)
    sxs = [p[0] for p in cs]
    szs = [p[1] for p in cs]
    for brec in sc.building_records:
        fp = brec.footprint
        bxs = [float(p[0]) for p in fp]
        bzs = [float(p[1]) for p in fp]
        if not (max(sxs) + 0.30 < min(bxs) or min(sxs) - 0.30 > max(bxs) or max(szs) + 0.30 < min(bzs) or min(szs) - 0.30 > max(bzs)):
            return False
    return True


def _find_shelter(sc, sx, sz, syaw):
    best = None
    for L, D in ((5.3, 1.65), (4.8, 1.5), (4.3, 1.4)):
        for dyaw in (0.0, 6.0, -6.0, 12.0, -12.0, 18.0, -18.0, 24.0, -24.0, 30.0, -30.0, 45.0, -45.0, 90.0, -90.0):
            for rad_ in range(0, 17):
                step = 0.5
                for ix in range(-rad_, rad_ + 1):
                    for iz in range(-rad_, rad_ + 1):
                        if max(abs(ix), abs(iz)) != rad_:
                            continue
                        x = sx + ix * step
                        z = sz + iz * step
                        cost = math.hypot(x - sx, z - sz) + abs(dyaw) * 0.06 + abs(5.3 - L) * 1.5
                        if best is not None and cost >= best[0]:
                            continue
                        if _shelter_ok(sc, x, z, syaw + dyaw, L, D):
                            best = (cost, x, z, syaw + dyaw, L, D)
                if best is not None and best[0] < (rad_ + 1) * step * 0.4:
                    break
        if best is not None and best[0] < 2.0:
            break
    if best is None:
        return None
    return (best[1], best[2], best[3])


def _rect_spot_clear(sc, cx, cz, L, D, yaw_deg):
    cs = _rot_corners(cx, cz, L + 0.5, D + 0.5, yaw_deg)
    xs = [p[0] for p in cs]
    zs = [p[1] for p in cs]
    if not (BBOX[0] + 2 < min(xs) and max(xs) < BBOX[1] - 2 and BBOX[2] + 2 < min(zs) and max(zs) < BBOX[3] - 2):
        return False
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            cs2 = _rot_corners(cx + su * L, cz + sv * D, 0.6, 0.6, yaw_deg)
            if sc.is_asphalt(cs2[0][0], cs2[0][1]):
                return False
    for brec in sc.building_records:
        fp = brec.footprint
        bxs = [float(p[0]) for p in fp]
        bzs = [float(p[1]) for p in fp]
        if not (max(xs) < min(bxs) - 1.0 or min(xs) > max(bxs) + 1.0 or max(zs) < min(bzs) - 1.0 or min(zs) > max(bzs) + 1.0):
            return False
    return True


def _add_zebra(sc, p0, p1, width=3.2):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 5.0:
        return False
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    vx, vz = -uz, ux
    bar_w = 0.50
    gap = 0.50
    margin = 0.55
    usable = L - 2.0 * margin
    if usable < 2.0:
        return False
    n_bars = max(3, int(round((usable + gap) / (bar_w + gap))))
    pitch = usable / n_bars
    n_solid = 0
    for k in range(n_bars):
        uc = margin + (k + 0.5) * pitch
        ua = uc - bar_w * 0.5
        ub = uc + bar_w * 0.5
        pa = (x0 + ux * ua + vx * (-width * 0.5), z0 + uz * ua + vz * (-width * 0.5))
        pb = (x0 + ux * ua + vx * (width * 0.5), z0 + uz * ua + vz * (width * 0.5))
        pc = (x0 + ux * ub + vx * (width * 0.5), z0 + uz * ub + vz * (width * 0.5))
        pd = (x0 + ux * ub + vx * (-width * 0.5), z0 + uz * ub + vz * (-width * 0.5))
        if not all(sc.is_asphalt(p[0], p[1]) for p in (pa, pb, pc, pd)):
            continue
        locs = []
        for p in (pa, pb, pc, pd):
            ry = tm.sample_road_or_ground_y_safe(sc.fsb, p[0], p[1])
            locs.append(sc.to_local(p[0], ry + 0.018, p[1]))
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        sc.mesh.add_face(idxs, "RM_WireStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        n_solid += 1
    return n_solid > 0


# ---------------------------------------------------------------------------
# Tram 4 corridor: masts, cross-span portals, wires, platforms
# ---------------------------------------------------------------------------
def _add_catenary(sc, domain, all_masts):
    my = []
    for gi, m in enumerate(all_masts):
        if _in_domain(float(m[0]), float(m[1]), domain):
            my.append(gi)
    n_spans = 0
    for gi in my:
        mx, mz, topy, rx, rz, ry = [float(v) for v in all_masts[gi]]
        try:
            gy = float(sc.fsb.hgt_at(mx, mz))
            l0 = sc.to_local(mx, gy, mz)
            zb = sc.to_local(mx, gy - 0.55, mz)[2]
            zt = sc.to_local(mx, gy + 7.35, mz)[2]
            # Cycle 5: thicker galvanized mast (r 0.135), cast base collar, double-brace
            # cantilever arm and brown porcelain insulator collars at the cantilever root
            # and near the steady arm so the overhead-line hardware reads at street level.
            sc.mesh.add_cylinder_world(l0[0], l0[1], zb, zt, 0.135, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(l0[0], l0[1], sc.to_local(mx, gy - 0.1, mz)[2], sc.to_local(mx, gy + 0.62, mz)[2], 0.235, "plinth_dark_de", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(l0[0], l0[1], sc.to_local(mx, gy + 6.88, mz)[2], sc.to_local(mx, gy + 7.28, mz)[2], 0.092, "KS_InsulatorDE", segs=6, cap_top=True)
            _add_beam(sc, (mx, gy + 7.15, mz), (rx, gy + 6.15, rz), 0.078, "GalvSteelDE")
            _add_beam(sc, (mx, gy + 6.32, mz), (mx + (rx - mx) * 0.62, gy + 6.55, mz + (rz - mz) * 0.62), 0.046, "GalvSteelDE")
            _add_beam(sc, (rx, gy + 6.15, rz), (rx, gy + 5.90, rz), 0.045, "GalvSteelDE")
            lr = sc.to_local(rx, gy + 6.22, rz)
            sc.mesh.add_cylinder_world(lr[0], lr[1], sc.to_local(rx, gy + 6.04, rz)[2], sc.to_local(rx, gy + 6.42, rz)[2], 0.082, "KS_InsulatorDE", segs=6, cap_top=True)
        except Exception:
            continue
        for gj in range(gi + 1, len(all_masts)):
            ox_, oz_ = float(all_masts[gj][0]), float(all_masts[gj][1])
            d = math.hypot(ox_ - mx, oz_ - mz)
            if d < 10.5 or d > 38.0:
                continue
            # Only string a portal where the span actually crosses the tram tracks
            # with both masts standing outside the track bed (site masts may sit
            # closer to the rails: 1.0 m threshold, extra portals 2.0 m).
            if _rail_min_dist(mx, mz) < 1.0 or _rail_min_dist(ox_, oz_) < 1.0:
                continue
            mdx, mdz = 0.5 * (mx + ox_), 0.5 * (mz + oz_)
            if _rail_min_dist(mdx, mdz) > 5.0:
                continue
            if _seg_min_rail(mx, mz, ox_, oz_) > 1.6:
                continue
            try:
                gy2 = float(sc.fsb.hgt_at(ox_, oz_))
                ys = max(gy, gy2) + 7.0
                sag = min(0.34, 0.16 + d * 0.0055)
                # Mild natural gravity sag: 5-point polyline (portal drop at mid-span)
                # plus 2 thin vertical dropper hangers tying the span to the contact wire.
                pts_span = [
                    (mx, ys, mz),
                    (mx + (ox_ - mx) * 0.25, ys - sag * 0.78, mz + (oz_ - mz) * 0.25),
                    (mdx, ys - sag, mdz),
                    (mx + (ox_ - mx) * 0.75, ys - sag * 0.78, mz + (oz_ - mz) * 0.75),
                    (ox_, ys, oz_),
                ]
                for k in range(len(pts_span) - 1):
                    _add_beam(sc, pts_span[k], pts_span[k + 1], 0.042, "CatenaryWireDE")
                for frac in ((0.2, 0.4, 0.6, 0.8) if math.hypot(ox_ - mx, oz_ - mz) > 19.0 else (0.34, 0.66)):
                    hx = mx + (ox_ - mx) * frac
                    hz = mz + (oz_ - mz) * frac
                    hy_top = ys - sag * 0.92
                    hy_bot = (gy + gy2) * 0.5 + 5.95
                    if hy_top - hy_bot > 0.15:
                        _add_beam(sc, (hx, hy_top, hz), (hx, hy_bot, hz), 0.030, "CatenaryWireDE")
                # porcelain strain insulator collars near both span terminations
                for (px_, pz_, gy_) in ((mx, mz, gy), (ox_, oz_, gy2)):
                    sx_ = px_ + (mdx - px_) * 0.08
                    sz_ = pz_ + (mdz - pz_) * 0.08
                    li = sc.to_local(sx_, ys - 0.04, sz_)
                    sc.mesh.add_cylinder_world(li[0], li[1], sc.to_local(sx_, ys - 0.24, sz_)[2], sc.to_local(sx_, ys + 0.16, sz_)[2], 0.078, "KS_InsulatorDE", segs=6, cap_top=True)
                n_spans += 1
            except Exception:
                continue
    n_wires = 0
    for oldk, lst in (SITE_DATA.get("wires") or {}).items():
        for arr in lst:
            if len(arr) < 2:
                continue
            mid = arr[len(arr) // 2]
            if not _in_domain(float(mid[0]), float(mid[2]), domain):
                continue
            # Keep every interior point plus endpoints so block cuts re-join cleanly
            pts = list(arr)
            for i in range(len(pts) - 1):
                a = pts[i]
                b2 = pts[i + 1]
                ax, ay, az = float(a[0]), float(a[1]) + 5.85, float(a[2])
                bx, by, bz = float(b2[0]), float(b2[1]) + 5.85, float(b2[2])
                dx, dz = bx - ax, bz - az
                Lh = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / Lh * 0.052, dx / Lh * 0.052
                la = sc.to_local(ax - nx, ay, az - nz)
                lb = sc.to_local(ax + nx, ay, az + nz)
                lc = sc.to_local(bx + nx, by, bz + nz)
                ld = sc.to_local(bx - nx, by, bz - nz)
                ids = [sc.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
                sc.mesh.add_face(ids, "CatenaryWireDE", smooth=False)
            n_wires += 1
    # Short connector spans re-joining wire ends cut at block boundaries (drawn by
    # the block containing the segment midpoint so each seam is covered exactly once)
    for pa, pb in WIRE_SEAMS:
        smx = 0.5 * (float(pa[0]) + float(pb[0]))
        smz = 0.5 * (float(pa[2]) + float(pb[2]))
        if not _in_domain(smx, smz, domain):
            continue
        ax, ay, az = float(pa[0]), float(pa[1]) + 5.85, float(pa[2])
        bx, by, bz = float(pb[0]), float(pb[1]) + 5.85, float(pb[2])
        dx, dz = bx - ax, bz - az
        Lh = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / Lh * 0.052, dx / Lh * 0.052
        la = sc.to_local(ax - nx, ay, az - nz)
        lb = sc.to_local(ax + nx, ay, az + nz)
        lc = sc.to_local(bx + nx, by, bz + nz)
        ld = sc.to_local(bx - nx, by, bz - nz)
        ids = [sc.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
        sc.mesh.add_face(ids, "CatenaryWireDE", smooth=False)
    return len(my), n_spans, n_wires


def _emit_platform(sc, cx, cz, yaw, L, W, avoid_circles):
    r = math.radians(yaw)
    ox, oz = math.sin(r), math.cos(r)
    tx, tz = math.cos(r), -math.sin(r)
    cs = _rot_corners(cx, cz, L, W, yaw)
    ys = max(float(sc.fsb.hgt_at(p[0], p[1])) for p in cs)
    _add_box_prism(sc, cx, cz, L, W, yaw, ys - 0.50, ys + 0.10, "granite_de", top_mat="concrete_block_de")
    for sgn in (1.0, -1.0):
        off = sgn * (W * 0.5 - min(0.30, W * 0.26))
        tcx = cx + ox * off
        tcz = cz + oz * off
        _add_box_prism(sc, tcx, tcz, L * 0.86, 0.34, yaw, ys + 0.10, ys + 0.135, "KS_TactileYellowDE", top_mat="KS_TactileYellowDE")
    ex = cx + tx * (L * 0.5 - 0.45)
    ez = cz + tz * (L * 0.5 - 0.45)
    if _spot_clear(sc, ex, ez, 0.30, check_bbox=True):
        try:
            sc.add_stvo_sign((ex, ez), yaw, code="H", height=2.4)
        except Exception:
            pass
    avoid_circles.append((cx, cz, max(L * 0.5, W * 0.5) + 1.0))


def _add_tram_platforms(sc, domain, avoid_circles):
    n = 0
    for oldk, lst in (SITE_DATA.get("stops") or {}).items():
        for st in lst:
            sh = st.get("shelter")
            if not sh:
                continue
            sx, sz = float(sh[0]), float(sh[1])
            if not _in_domain(sx, sz, domain):
                continue
            plan = _match_stop_plan(sx, sz)
            if plan is None:
                continue
            pcx, pcz, pyaw, pL, pW, scx, scz, syaw, sbays = plan
            _emit_platform(sc, pcx, pcz, pyaw, pL, pW, avoid_circles)
            n += 1
    return n


# ---------------------------------------------------------------------------
# Crosswalks, sidewalks, lamps, parking
# ---------------------------------------------------------------------------
def _place_crosswalks(sc, domain):
    n = 0
    all_cw = []
    for oldk, lst in (SITE_DATA.get("crosswalks") or {}).items():
        for cw in lst:
            all_cw.append((cw[0], cw[1], 3.2))
    # SE zebra crossing (probed candidate near x=9038, z=-6239)
    all_cw.append(([9038.9, -6233.6], [9036.7, -6244.2], 3.2))
    for p0, p1, w in all_cw:
        mx = 0.5 * (float(p0[0]) + float(p1[0]))
        mz = 0.5 * (float(p0[1]) + float(p1[1]))
        if not _in_domain(mx, mz, domain):
            continue
        try:
            if _add_zebra(sc, p0, p1, width=w):
                n += 1
        except Exception:
            pass
    return n


def _gen_sidewalks(sc, domain, pid, max_keep=3):
    x0, x1, z0, z1 = domain
    cands = []
    for edge in FSB_EDGES:
        try:
            w = float(edge.get("width_m") or 0.0)
            if w < 4.0 or w > 22.0:
                continue
            pts = edge.get("pts") or []
            if len(pts) < 2:
                continue
            base = [(float(p[0]), float(p[2])) for p in pts]
            bb = [base[0]]
            for p in base[1:]:
                if math.hypot(p[0] - bb[-1][0], p[1] - bb[-1][1]) > 0.8:
                    bb.append(p)
            if len(bb) < 2:
                continue
            n = len(bb)
            normals = []
            for i in range(n):
                a = bb[max(0, i - 1)]
                b2 = bb[min(n - 1, i + 1)]
                dx = b2[0] - a[0]
                dz = b2[1] - a[1]
                Lh = math.hypot(dx, dz)
                if Lh < 1e-6:
                    normals.append((0.0, 0.0))
                else:
                    normals.append((-dz / Lh, dx / Lh))
            for side in (1, -1):
                off = w * 0.5 + 0.35
                op = [(bb[i][0] + normals[i][0] * side * off, bb[i][1] + normals[i][1] * side * off) for i in range(n)]
                res = [op[0]]
                for i in range(1, len(op)):
                    a = op[i - 1]
                    b2 = op[i]
                    seg = math.hypot(b2[0] - a[0], b2[1] - a[1])
                    if seg < 1e-6:
                        continue
                    nst = max(1, int(round(seg / 2.4)))
                    for k in range(1, nst + 1):
                        t = k / float(nst)
                        res.append((a[0] + (b2[0] - a[0]) * t, a[1] + (b2[1] - a[1]) * t))
                run = []

                def _flush(r):
                    if len(r) < 4:
                        return
                    # NEVER decimate a long curved run into a coarse 14-pt polyline: a 30+ m
                    # chord across a curved carriageway cuts straight into GM_ASPHALT.
                    # Keep the dense ~2.4 m resampled stations (cap 34 pts ~ 80 m centred on
                    # the run midpoint) so every curb chord stays faithful to the road curve.
                    if len(r) > 34:
                        mid_i = len(r) // 2
                        r = r[mid_i - 17:mid_i + 17]
                    L_ = sum(math.hypot(r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1]) for i in range(1, len(r)))
                    if L_ >= 8.0:
                        cands.append((L_, list(r), side))

                for p in res:
                    if (x0 + 2.4 <= p[0] <= x1 - 2.4 and z0 + 2.4 <= p[1] <= z1 - 2.4) and not sc.is_asphalt(p[0], p[1]) and not _audit_asphalt(p[0], p[1]):
                        run.append(p)
                    else:
                        _flush(run)
                        run = []
                _flush(run)
        except Exception:
            continue
    cands.sort(key=lambda t: -t[0])
    kept = []
    mids = []
    ends = []
    for L_, run, side in cands:
        if len(kept) >= max_keep:
            break
        mid = run[len(run) // 2]
        if any(math.hypot(mid[0] - m[0], mid[1] - m[1]) < 14.0 for m in mids):
            continue
        if any(math.hypot(run[0][0] - e[0], run[0][1] - e[1]) < 8.0 or math.hypot(run[-1][0] - e[0], run[-1][1] - e[1]) < 8.0 for e in ends):
            continue
        try:
            prof = tm.smooth_road_edge_y(sc.fsb, run, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
        except Exception:
            continue
        if float(prof.get("max_curv", 0.0)) > float(prof.get("max_curv_allowed", 0.015)) - 1e-4:
            continue
        pxz = prof["pts_xz"]
        yt = prof["y_top"]
        cum = [0.0]
        for i in range(1, len(pxz)):
            cum.append(cum[-1] + math.hypot(float(pxz[i][0]) - float(pxz[i - 1][0]), float(pxz[i][1]) - float(pxz[i - 1][1])))
        ms = 0.0
        for i in range(len(pxz)):
            for j in range(i + 1, len(pxz)):
                if cum[j] - cum[i] >= 1.0:
                    ms = max(ms, abs(float(yt[j]) - float(yt[i])))
                    break
        if ms > 0.030:
            continue
        # Dense chord + road-side margin check: every 0.6 m along the polyline, the
        # centerline AND a 0.45 m band on the road side must be off asphalt on BOTH the
        # block sampler and the whole-sector audit sampler (prevents curved-corner cuts).
        n_r = len(run)
        road_ok = True
        sgn_c = 1.0 if side >= 0 else -1.0
        for i in range(n_r - 1):
            ax_, az_ = run[i]
            bx_, bz_ = run[i + 1]
            seg = math.hypot(bx_ - ax_, bz_ - az_)
            if seg < 1e-6:
                continue
            tx_, tz_ = (bx_ - ax_) / seg, (bz_ - az_) / seg
            nx_, nz_ = -tz_ * sgn_c, tx_ * sgn_c
            nst = max(1, int(math.ceil(seg / 0.6)))
            for k_ in range(nst + 1):
                t_ = k_ / float(nst)
                px_ = ax_ + (bx_ - ax_) * t_
                pz_ = az_ + (bz_ - az_) * t_
                if not _in_domain(px_ - nx_ * 0.2, pz_ - nz_ * 0.2, (x0 + 0.5, x1 - 0.5, z0 + 0.5, z1 - 0.5)):
                    road_ok = False
                    break
                # centerline +/-0.18 m AND the full 2.0 m paver/curb band outward
                # along the sidewalk side (the band must never sweep over junction asphalt)
                for dd_ in (0.0, -0.18, 0.18):
                    qx, qz = px_ + nx_ * dd_, pz_ + nz_ * dd_
                    if sc.is_asphalt(qx, qz) or _audit_asphalt(qx, qz):
                        road_ok = False
                        break
                if road_ok:
                    for dd_ in (0.10, 0.55, 1.0, 1.45, 1.85, 2.08):
                        qx = px_ + nx_ * sgn_c * dd_
                        qz = pz_ + nz_ * sgn_c * dd_
                        if not _sp_in_domain(qx, qz, 0.2, domain):
                            road_ok = False
                            break
                        if sc.is_asphalt(qx, qz) or _audit_asphalt(qx, qz):
                            road_ok = False
                            break
                if not road_ok:
                    break
            if not road_ok:
                break
        if not road_ok:
            continue
        try:
            # Cycle 5: alternate precast / concrete-block paving per ribbon and enlarge
            # the paver tile from 2.0 m to 2.55 m so 0.5 m block joints read at eye level.
            paver = "concrete_block_de" if (len(kept) % 2 == 0) else "block_warm_de"
            old_uvm = float(sc.mesh.uv_meters)
            sc.mesh.uv_meters = 2.55
            try:
                sc.add_sidewalk(run, side=side, width=2.0, curb_h=0.12, paver=paver, sett_gutter=0.22, curb_style="granite_de", guard_asphalt=True)
            finally:
                sc.mesh.uv_meters = old_uvm
        except Exception:
            continue
        kept.append(run)
        mids.append(run[len(run) // 2])
        ends.append(run[0])
        ends.append(run[-1])
    return len(kept)


def _in_rot_box(x, z, cx, cz, L, W, yaw, pad=0.0):
    r = math.radians(yaw)
    ca, sa = math.cos(r), math.sin(r)
    dx, dz = x - cx, z - cz
    lx = dx * ca - dz * sa
    lz = dx * sa + dz * ca
    return abs(lx) <= L * 0.5 + pad and abs(lz) <= W * 0.5 + pad


def _place_lamps(sc, bk, domain, pid, avoid_circles):
    nl = 0

    def try_lamp(wx, wz, ax, az):
        nonlocal nl
        # keep the luminaire arm aimed toward the carriageway but flip if tip lands on asphalt
        if (sc.is_asphalt(wx + ax * 1.8, wz + az * 1.8) or _audit_asphalt(wx + ax * 1.8, wz + az * 1.8)) and not (
            sc.is_asphalt(wx - ax * 1.8, wz - az * 1.8) or _audit_asphalt(wx - ax * 1.8, wz - az * 1.8)
        ):
            ax, az = -ax, -az
        if not _lean_in_domain(sc, wx, wz, pad=2.0, domain=domain):
            return False
        # arm tip must stay off asphalt too (arm_len 1.45 m + luminaire 0.33 m)
        tipx, tipz = wx + ax * 1.80, wz + az * 1.80
        for tt in (0.5, 1.0):
            hx_, hz_ = wx + (tipx - wx) * tt, wz + (tipz - wz) * tt
            if not _lean_in_domain(sc, hx_, hz_, pad=0.4, domain=domain):
                return False
            if sc.is_asphalt(hx_, hz_) or _audit_asphalt(hx_, hz_):
                return False
        if any(math.hypot(wx - ax_, wz - az_) < r + 1.1 for ax_, az_, r in avoid_circles):
            return False
        if _spot_clear(sc, wx, wz, 0.85, check_bbox=False):
            if _add_lean_lamp(sc, wx, wz, height=8.0, axis=(ax, az)):
                nl += 1
                return True
        return False

    # Site-data lamp rows whose midpoint falls in this block (1-2 lean stations per row)
    for oldk, lst in (SITE_DATA.get("lamps") or {}).items():
        for poly in lst:
            if nl >= 5:
                break
            try:
                pts = [(float(p[0]), float(p[1])) for p in poly]
                if len(pts) < 2:
                    continue
                mx = sum(p[0] for p in pts) / len(pts)
                mz = sum(p[1] for p in pts) / len(pts)
                if not _in_domain(mx, mz, domain):
                    continue
                a, b = pts[0], pts[-1]
                Lrow = math.hypot(b[0] - a[0], b[1] - a[1])
                if Lrow < 2.0:
                    continue
                ux, uz = (b[0] - a[0]) / Lrow, (b[1] - a[1]) / Lrow
                n_st = max(1, int(round(Lrow / 22.0)))
                for k in range(n_st + 1):
                    if nl >= 6:
                        break
                    t = 0.12 + 0.76 * k / float(n_st)
                    try_lamp(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, -uz, ux)
            except Exception:
                pass
    # Extra probed 3-lamp rows (22 m spacing)
    for (rx, rz, ang) in EXTRA_LAMPS.get(bk, []):
        if nl >= 7:
            break
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for k in (-1, 0, 1):
            if nl >= 7:
                break
            try_lamp(rx + ca * 22.0 * k, rz + sa * 22.0 * k, -sa, ca)
    return nl


# Target parked cars per block (sum ~ 55; Leipziger Platz / Porsche / ne_tanks lots
# carry the highest density; further capped by the runtime vertex guard).
BLOCK_CARS = {
    "n1n": 4, "n1s": 4, "n2n": 6, "n2sw": 6, "n2se": 5, "n3s": 4, "n3n": 4,
    "s1w": 4, "s1e": 4, "s2w": 4, "s2e": 4, "s3s": 4, "s3n": 4,
    "s4w": 4, "s4e": 4, "s5s": 4, "s5n": 4,
}
# Cycle 5: allow 3-4 cars per lot in the previously sparse 2-car blocks
for _bk_sparse in ("n3s", "n3n", "s2w", "s3n", "s4e", "s5s", "s5n"):
    if _bk_sparse in EXTRA_PARK:
        EXTRA_PARK[_bk_sparse] = [(cx, cz, L, W, max(3, mc)) for (cx, cz, L, W, mc) in EXTRA_PARK[_bk_sparse]]


def _place_parking(sc, bk, domain, pid, avoid_circles, target_cars=4, vert_cap=24000):
    """Paved parking lots with crisp stall stripes (RM_WireStripeDE decals) and lean
    grounded parked cars/vans.  Every bay is densely re-validated against live asphalt
    on both the block FSB and the whole-sector audit FSB before emission."""
    cands = []
    for oldk, lst in (SITE_DATA.get("parking") or {}).items():
        for rect in lst:
            try:
                xa, za, xb, zb = [float(v) for v in rect]
                cxm = 0.5 * (xa + xb)
                czm = 0.5 * (za + zb)
                if _in_domain(cxm, czm, domain):
                    cands.append((cxm, czm, abs(xb - xa), abs(zb - za), 2))
            except Exception:
                pass
    for (cx, cz, L, W, mc) in EXTRA_PARK.get(bk, []):
        cands.append((cx, cz, L, W, mc))
    nb = 0
    ncars = 0
    cols = [(188, 192, 196), (44, 56, 74), (128, 34, 34), (238, 238, 234), (72, 88, 104),
            (200, 202, 204), (30, 44, 62), (156, 40, 38), (96, 104, 112), (224, 222, 214)]
    for ci, (cx, cz, L, W, mc) in enumerate(cands):
        if nb >= 3:
            break
        if not _lean_in_domain(sc, cx, cz, pad=0.5 * max(L, W) + 1.15, domain=domain):
            continue
        # dense 8x5 FSB validation (block sampler + audit sampler) including 0.15 m rim
        ok = True
        for iu in range(8):
            x = cx - L * 0.5 - 0.15 + (L + 0.30) * iu / 7.0
            for iv in range(5):
                z = cz - W * 0.5 - 0.15 + (W + 0.30) * iv / 4.0
                if sc.is_asphalt(x, z) or _audit_asphalt(x, z):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(cx - ax, cz - az) < r + 0.5 * max(L, W) + 0.3 for ax, az, r in avoid_circles):
            continue
        # building footprint clearance
        if not _rect_dense_clear(sc, cx, cz, L, W, 0.0, pad=0.10, check_build=True):
            continue
        try:
            _add_road_patch_walk(sc, cx, cz, L, W, 0.0, mat="cobble_cool_de", lift=0.016)
            n_bays = max(2, int(round(L / 2.9)))
            _emit_stall_stripes(sc, cx, cz, L, W, 0.0, n_bays)
        except Exception as ex:
            print(f"[KS-043] WARN parking lot failed: {ex}", flush=True)
            continue
        nb += 1
        want = min(int(mc), max(0, int(target_cars) - ncars))
        bay_w = L / float(n_bays)
        for k in (1, 3, 0, 2, 4):
            if want <= 0 or k >= n_bays:
                continue
            if len(sc.mesh.verts) > vert_cap:
                break
            lx = -L * 0.5 + bay_w * (k + 0.5)
            wx, wz = cx + lx, cz
            style = ("wagon", "sedan", "van", "sedan", "wagon")[(ci + k) % 5]
            yaw_car = 90.0 if (ci + k) % 2 == 0 else 270.0
            col = cols[(ci * 3 + k * 2) % len(cols)]
            try:
                if _add_visual_car(sc, wx, wz, yaw_deg=yaw_car, style=style, color=col, domain=domain, base_lift=0.016):
                    ncars += 1
                    want -= 1
            except Exception as ex:
                print(f"[KS-043] WARN car failed: {ex}", flush=True)
        avoid_circles.append((cx, cz, 0.5 * max(L, W) + 0.4))
    return nb, ncars


# ---------------------------------------------------------------------------
# Hedges, glass banks, lawn beds, props
# ---------------------------------------------------------------------------
def _place_bed(sc, block_key, domain, avoid_circles):
    """Low granite-edged lawn bed with shrubs (breaks up hard paved squares)."""
    L, W = 5.4, 2.0
    x0, x1, z0, z1 = domain
    cands = list(BED_SPOTS.get(block_key, []))
    for (cx, cz) in cands:
        if any(math.hypot(cx - ax, cz - az) < r + 2.2 for ax, az, r in avoid_circles):
            continue
        if not _rect_dense_clear(sc, cx, cz, L, W, 0.0, pad=0.15, check_build=True):
            continue
        ok = True
        for su in (-0.5, 0.0, 0.5):
            for sv in (-0.5, 0.5):
                if _audit_asphalt(cx + su * L, cz + sv * W):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        yaw = 0.0
        cs = _rot_corners(cx, cz, L, W, yaw)
        ys_lo = min(float(sc.fsb.hgt_at(p[0], p[1])) for p in cs)
        ys_hi = max(float(sc.fsb.hgt_at(p[0], p[1])) for p in cs)
        _add_box_prism(sc, cx, cz, L, W, yaw, ys_lo - 0.35, ys_hi + 0.125, "granite_de")
        _add_box_prism(sc, cx, cz, L - 0.18, W - 0.18, yaw, ys_lo + 0.04, ys_hi + 0.126, "granite_de", top_mat="grass")
        tx, tz = 1.0, 0.0
        wx_dir, wz_dir = 0.0, 1.0
        for k, u in enumerate((-1.65, 0.0, 1.65)):
            bxx = cx + tx * u
            bzz = cz + tz * u
            by = float(sc.fsb.hgt_at(bxx, bzz)) + 0.18
            for j in range(2):
                ox = (0.35 if j == 0 else -0.30)
                oz = (0.28 if j == 0 else -0.22)
                px = bxx + wx_dir * ox * 0.5 + tx * (0.15 if j == 0 else -0.2)
                pz = bzz + wz_dir * oz * 0.5 + tz * (0.15 if j == 0 else -0.2)
                ya = 0.9 * k + 1.3 * j + 0.4 * (cx % 7.0)
                u_vec = (math.cos(ya) * 0.88, 0.30, math.sin(ya) * 0.88)
                v_vec = (-math.sin(ya) * 0.55, 0.78, math.cos(ya) * 0.55)
                sc.add_foliage_card(
                    sc.to_local(px, by + 0.22, pz), u_vec, v_vec, 0.42, 0.42,
                    mat_name=("BotanicalLeafMaskDE" if (k + j) % 3 != 0 else "BotanicalLeafDarkDE"),
                )
        avoid_circles.append((cx, cz, 3.5))
        return 1
    # Fallback: coarse grid search across the block for any clear 5.4 x 2.0 m rectangle
    cx_c = 0.5 * (x0 + x1)
    cz_c = 0.5 * (z0 + z1)
    g = []
    x = x0 + 5.0
    while x <= x1 - 5.0:
        z = z0 + 4.0
        while z <= z1 - 4.0:
            g.append(((x - cx_c) ** 2 + (z - cz_c) ** 2, x, z))
            z += 3.0
        x += 4.0
    g.sort()
    for (d, cx, cz) in g:
        if any(math.hypot(cx - ax, cz - az) < r + 2.4 for ax, az, r in avoid_circles):
            continue
        if not (x0 + 3.0 <= cx <= x1 - 3.0 and z0 + 2.0 <= cz <= z1 - 2.0):
            continue
        if not _rect_dense_clear(sc, cx, cz, L, W, 0.0, pad=0.15, check_build=True):
            continue
        ok = True
        for su in (-0.5, 0.0, 0.5):
            for sv in (-0.5, 0.5):
                if _audit_asphalt(cx + su * L, cz + sv * W):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        yaw = 0.0
        cs = _rot_corners(cx, cz, L, W, yaw)
        ys_lo = min(float(sc.fsb.hgt_at(p[0], p[1])) for p in cs)
        ys_hi = max(float(sc.fsb.hgt_at(p[0], p[1])) for p in cs)
        _add_box_prism(sc, cx, cz, L, W, yaw, ys_lo - 0.35, ys_hi + 0.125, "granite_de")
        _add_box_prism(sc, cx, cz, L - 0.18, W - 0.18, yaw, ys_lo + 0.04, ys_hi + 0.126, "granite_de", top_mat="grass")
        for k, u in enumerate((-1.65, 0.0, 1.65)):
            bxx = cx + u
            bzz = cz
            by = float(sc.fsb.hgt_at(bxx, bzz)) + 0.18
            for j in range(2):
                px = bxx + (0.15 if j == 0 else -0.2)
                pz = bzz + (0.14 if j == 0 else -0.11)
                ya = 0.9 * k + 1.3 * j + 0.4 * (cx % 7.0)
                u_vec = (math.cos(ya) * 0.88, 0.30, math.sin(ya) * 0.88)
                v_vec = (-math.sin(ya) * 0.55, 0.78, math.cos(ya) * 0.55)
                sc.add_foliage_card(
                    sc.to_local(px, by + 0.22, pz), u_vec, v_vec, 0.42, 0.42,
                    mat_name=("BotanicalLeafMaskDE" if (k + j) % 3 != 0 else "BotanicalLeafDarkDE"),
                )
        avoid_circles.append((cx, cz, 3.5))
        return 1
    return 0

def _find_hedges(sc, domain, pid, avoid_circles, max_n=2):
    x0, x1, z0, z1 = domain
    brecs = []
    for brec in sc.building_records:
        bx0, bx1, bz0, bz1 = _aabb_of(brec.footprint)
        brecs.append((bx0, bx1, bz0, bz1))

    def in_bld(x, z, pad):
        for bx0, bx1, bz0, bz1 in brecs:
            if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                return True
        return False

    def in_avoid(x, z, pad=0.0):
        for cx, cz, r in avoid_circles:
            if math.hypot(x - cx, z - cz) < r + pad:
                return True
        return False

    def try_hedge(cx, cz, orient, half_w):
        if orient == 0:
            pts = [(cx - 4.0, cz), (cx, cz), (cx + 4.0, cz)]
        else:
            pts = [(cx, cz - 4.0), (cx, cz), (cx, cz + 4.0)]
        for (px, pz) in pts:
            if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                return False
            if in_avoid(px, pz, 2.0):
                return False
            if in_bld(px, pz, 2.4 + half_w):
                return False
        for s in range(-4, 5):
            wx = cx + (s * 1.0 if orient == 0 else 0.0)
            wz = cz + (s * 1.0 if orient == 1 else 0.0)
            if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                return False
        for s in range(-4, 5):
            for lat in (-half_w, half_w):
                wx = cx + (s * 1.0 if orient == 0 else lat)
                wz = cz + (lat if orient == 0 else s * 1.0)
                if not (x0 + 1.8 <= wx <= x1 - 1.8 and z0 + 1.8 <= wz <= z1 - 1.8):
                    return False
                if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                    return False
        return True

    cx_c = 0.5 * (x0 + x1)
    cz_c = 0.5 * (z0 + z1)
    grid = []
    x = x0 + 6.0
    while x <= x1 - 6.0:
        z = z0 + 6.0
        while z <= z1 - 5.0:
            d = (x - cx_c) ** 2 + (z - cz_c) ** 2
            grid.append((d, x, z))
            z += 8.0
        x += 10.0
    grid.sort()
    acc = []
    for half_w in (0.95, 0.80):
        for d, x, z in grid:
            if len(acc) >= max_n:
                break
            if any(math.hypot(x - ax, z - az) < 16.0 for ax, az in acc):
                continue
            for orient in (0, 1):
                if try_hedge(x, z, orient, half_w):
                    if orient == 0:
                        pts = [(x - 4.0, z), (x, z), (x + 4.0, z)]
                    else:
                        pts = [(x, z - 4.0), (x, z), (x, z + 4.0)]
                    try:
                        _add_lean_privet_row(sc, pts, height=1.15, width=0.76, seed=11 + pid * 7 + len(acc))
                        acc.append((x, z))
                        avoid_circles.append((x, z, 4.6))
                    except Exception:
                        pass
                    break
        if len(acc) >= max_n:
            break
    return acc


def _place_glass_bank(sc, bk, domain, pid, avoid_circles):
    bins = ("weiss", "gruen", "braun")
    for (bx, bz) in GLASS_SPOTS.get(bk, []):
        if any(math.hypot(bx - ax, bz - az) < r + 2.2 for ax, az, r in avoid_circles):
            continue
        if not _rect_dense_clear(sc, bx, bz, 3.84, 1.20, 0.0, pad=0.05, check_build=True):
            continue
        ok = True
        for su in (-1.85, -0.9, 0.0, 0.9, 1.85):
            for sv in (-0.55, 0.0, 0.55):
                if sc.is_asphalt(bx + su, bz + sv) or _audit_asphalt(bx + su, bz + sv):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        try:
            _add_lean_glass_bank(sc, bx, bz, yaw_deg=0.0, bins=bins)
            avoid_circles.append((bx, bz, 2.6))
            return len(bins)
        except Exception as ex:
            print(f"[KS-043] WARN bank failed: {ex}", flush=True)
    return 0


def _place_props(sc, domain, pid, avoid_circles, bk=None):
    n_shelter = 0
    n_pylon = 0
    # NVV stop shelters & pylons
    stops_all = []
    si = 0
    for oldk, lst in (SITE_DATA.get("stops") or {}).items():
        for st in lst:
            stops_all.append((si, st))
            si += 1
    for si, st in stops_all:
        sh = st.get("shelter")
        if sh:
            sx, sz, syaw = float(sh[0]), float(sh[1]), float(sh[2])
            if _in_domain(sx, sz, domain):
                plan = _match_stop_plan(sx, sz)
                spot = None
                bays = 2
                if plan is not None:
                    scx, scz, syaw_p, sbays = plan[5], plan[6], plan[7], int(plan[8])
                    if _rect_dense_clear(sc, scx, scz, 2.65 * sbays + 0.20, 2.00, syaw_p, pad=0.0, check_build=False):
                        spot = (scx, scz, syaw_p)
                        bays = sbays
                if spot is None:
                    if _rect_spot_clear(sc, sx, sz, 5.3, 1.7, syaw):
                        spot = (sx, sz, syaw)
                    else:
                        spot = _find_shelter(sc, sx, sz, syaw)
                if spot is not None:
                    try:
                        sc.add_bus_shelter((spot[0], spot[1]), yaw=spot[2], bays=bays, style="de_glass_dark")
                        n_shelter += 1
                        avoid_circles.append((spot[0], spot[1], 3.4))
                    except Exception:
                        pass
        py = st.get("pylon")
        if py and st.get("ok_py"):
            px, pz, pyaw = float(py[0]), float(py[1]), float(py[2])
            if _in_domain(px, pz, domain):
                spot = _find_clear(sc, px, pz, 0.60, rmax=7.0)
                if spot is not None and not _audit_asphalt(spot[0], spot[1]) and not any(
                    _audit_asphalt(spot[0] + rr * math.cos(aa), spot[1] + rr * math.sin(aa)) for rr in (0.22,) for aa in (0, 1.57, 3.14, 4.71)
                ):
                    try:
                        _add_lean_nvv_pylon(sc, spot[0], spot[1], yaw_deg=pyaw, with_timetable=(si in (0, 4, 6)), with_bin=True, domain=domain)
                        n_pylon += 1
                        avoid_circles.append((spot[0], spot[1], 1.2))
                    except Exception:
                        pass
    # s3 Marienkirche tram stop (site pylon flag was False): probed clear stop pole candidates
    if n_pylon == 0 and any(_in_domain(8738.1, -5978.3, domain) for _ in (0,)):
        for (px, pz) in S3_PYLON_CANDIDATES:
            if not _lean_in_domain(sc, px, pz, pad=1.5, domain=domain):
                continue
            if _in_rot_box(px, pz, 8736.37, -5985.74, 15.0, 1.25, 158.8, 0.35):
                continue
            if _in_rot_box(px, pz, 8739.1, -5978.3, 2.65 + 0.25, 1.95, 158.8, 0.35):
                continue
            if not _spot_clear(sc, px, pz, 0.45, check_bbox=False):
                continue
            if _audit_asphalt(px, pz):
                continue
            if any(_audit_asphalt(px + rr * math.cos(aa), pz + rr * math.sin(aa)) for rr in (0.22, 0.35) for aa in (0, 1.57, 3.14, 4.71)):
                continue
            try:
                _add_lean_nvv_pylon(sc, px, pz, yaw_deg=158.8, with_timetable=True, with_bin=True, domain=domain)
                n_pylon += 1
                avoid_circles.append((px, pz, 1.2))
                break
            except Exception:
                continue

    # Street furniture from site data filtered by coordinate containment
    n_planter = 0
    n_bollard = 0
    n_postbox = 0
    n_bench = 0
    heavy = len(sc.mesh.verts) > 31000
    cap_planter = 1 if heavy else 2
    cap_bench = 1 if heavy else 2
    cap_bollard = 1 if heavy else 2
    prop_items = []
    for oldk, pd in (SITE_DATA.get("props") or {}).items():
        for typ in ("planter", "bollard", "postbox", "bench"):
            for p in (pd.get(typ) or []):
                prop_items.append((typ, float(p[0]), float(p[1])))
    if bk is not None:
        for typ, p in EXTRA_PROPS.get(bk, []):
            prop_items.append((typ, float(p[0]), float(p[1])))
    for typ, x, z in prop_items:
        if not _in_domain(x, z, domain):
            continue
        if typ == "planter":
            if n_planter >= cap_planter:
                continue
            spot = _find_prop_spot(sc, x, z, 0.95, avoid_circles, rmax=5.0)
            if spot is None:
                continue
            try:
                _add_lean_planter(sc, spot[0], spot[1], seed=42 + n_planter)
                n_planter += 1
                avoid_circles.append((spot[0], spot[1], 1.3))
            except Exception:
                pass
        elif typ == "bollard":
            if n_bollard >= cap_bollard:
                continue
            spot = _find_prop_spot(sc, x, z, 0.40, avoid_circles, rmax=4.0)
            if spot is None:
                continue
            try:
                _add_lean_bollard(sc, spot[0], spot[1])
                n_bollard += 1
                avoid_circles.append((spot[0], spot[1], 0.6))
            except Exception:
                pass
        elif typ == "postbox":
            if n_postbox >= 1:
                continue
            spot = _find_prop_spot(sc, x, z, 0.55, avoid_circles, rmax=4.0)
            if spot is None:
                continue
            try:
                _add_lean_postbox(sc, spot[0], spot[1], yaw_deg=float((pid * 61 + 20) % 360))
                n_postbox += 1
                avoid_circles.append((spot[0], spot[1], 0.8))
            except Exception:
                pass
        elif typ == "bench":
            if n_bench >= cap_bench:
                continue
            spot = _find_prop_spot(sc, x, z, 1.05, avoid_circles, rmax=5.0)
            if spot is None:
                continue
            try:
                _add_lean_bench(sc, spot[0], spot[1], yaw_deg=float((pid * 37 + 15) % 180), length=1.80)
                n_bench += 1
                avoid_circles.append((spot[0], spot[1], 1.4))
            except Exception:
                pass
    # Guarantee core street furniture in every block: at least 1 planter, 1 bollard,
    # 1 bench and 1 postbox, seeded near the probed-clear glass bank / bed spots.
    seeds = list(GLASS_SPOTS.get(bk, [])) + list(BED_SPOTS.get(bk, []))
    if seeds and bk is not None:
        bx0_, bz0_ = seeds[0]
        if n_planter == 0:
            for (sx_, sz_) in ((bx0_ + 3.2, bz0_ + 2.2), (bx0_ - 3.2, bz0_ + 2.2), (bx0_ + 2.4, bz0_ - 2.6)):
                spot = _find_prop_spot(sc, sx_, sz_, 0.95, avoid_circles, rmax=5.0)
                if spot is not None and _lean_in_domain(sc, spot[0], spot[1], pad=1.4, domain=domain):
                    try:
                        _add_lean_planter(sc, spot[0], spot[1], seed=42 + n_planter)
                        n_planter += 1
                        avoid_circles.append((spot[0], spot[1], 1.3))
                        break
                    except Exception:
                        pass
        if n_bench == 0:
            for (sx_, sz_) in ((bx0_ - 2.8, bz0_ + 2.4), (bx0_ + 2.6, bz0_ - 2.8), (bx0_ - 2.6, bz0_ - 2.6)):
                spot = _find_prop_spot(sc, sx_, sz_, 1.05, avoid_circles, rmax=5.0)
                if spot is not None and _lean_in_domain(sc, spot[0], spot[1], pad=1.6, domain=domain):
                    try:
                        _add_lean_bench(sc, spot[0], spot[1], yaw_deg=float((pid * 37 + 15) % 180), length=1.80)
                        n_bench += 1
                        avoid_circles.append((spot[0], spot[1], 1.4))
                        break
                    except Exception:
                        pass
        if n_bollard == 0:
            for (sx_, sz_) in ((bx0_ + 2.2, bz0_ - 1.8), (bx0_ - 2.2, bz0_ + 1.8)):
                spot = _find_prop_spot(sc, sx_, sz_, 0.40, avoid_circles, rmax=4.5)
                if spot is not None and _lean_in_domain(sc, spot[0], spot[1], pad=0.9, domain=domain):
                    try:
                        _add_lean_bollard(sc, spot[0], spot[1])
                        n_bollard += 1
                        avoid_circles.append((spot[0], spot[1], 0.6))
                        break
                    except Exception:
                        pass
    # Guarantee at least one Deutsche Post mailbox per block (seeded near the glass bank)
    if n_postbox == 0 and bk is not None:
        for (bx, bz) in GLASS_SPOTS.get(bk, []):
            spot = _find_prop_spot(sc, bx + 2.9, bz + 2.3, 0.55, avoid_circles, rmax=6.0)
            if spot is not None and _lean_in_domain(sc, spot[0], spot[1], pad=1.2, domain=domain):
                try:
                    _add_lean_postbox(sc, spot[0], spot[1], yaw_deg=float((pid * 61 + 20) % 360))
                    n_postbox += 1
                    avoid_circles.append((spot[0], spot[1], 0.8))
                    break
                except Exception:
                    pass
    # Bike rack near the bank / first extra prop seed (1 per block when budget allows)
    if bk is not None and len(sc.mesh.verts) < 34000:
        seeds = []
        if GLASS_SPOTS.get(bk):
            seeds.append((GLASS_SPOTS[bk][0][0] - 2.6, GLASS_SPOTS[bk][0][1] - 2.1))
        for typ, p in EXTRA_PROPS.get(bk, []):
            seeds.append((p[0] + 1.9, p[1] + 1.6))
        for (sx_, sz_) in seeds:
            spot = _find_prop_spot(sc, sx_, sz_, 0.70, avoid_circles, rmax=4.0)
            if spot is not None and _lean_in_domain(sc, spot[0], spot[1], pad=1.2, domain=domain):
                try:
                    _add_bike_rack(sc, spot[0], spot[1], yaw_deg=float((pid * 23) % 180), n_hoops=2, with_bike=False)
                    avoid_circles.append((spot[0], spot[1], 1.0))
                    break
                except Exception:
                    pass
    return n_shelter, n_pylon, n_planter, n_bollard, n_postbox, n_bench


# Cycle 5: paved forecourt/plaza aprons covering the bare FSB grass in front of the
# Leipziger Strasse SV camera foregrounds (strictly off GM_ASPHALT, outside buildings).
FORECOURT_PAVE_BOX = {
    "s2w": (8568.0, 8611.2, -6068.0, -5976.0),
    "s2e": (8612.8, 8679.0, -6068.0, -5976.0),
}
# b_9_003 (built in s2w) protrudes across the s2w/s2e seam -> exclude its footprint in s2e
_FG_CROSS_POLY = [(8616.1, -5966.7), (8578.5, -5994.5), (8594.1, -6015.5), (8631.7, -5987.7)]


def _place_forecourt_paving(sc, bk, domain, pid):
    box = FORECOURT_PAVE_BOX.get(bk)
    if box is None:
        return 0
    x0, x1, z0, z1 = domain
    bx0, bx1, bz0, bz1 = box
    bx0 = max(bx0, x0 + 0.8)
    bx1 = min(bx1, x1 - 0.8)
    bz0 = max(bz0, z0 + 0.8)
    bz1 = min(bz1, z1 - 0.8)
    if bx1 - bx0 < 3.0 or bz1 - bz0 < 3.0:
        return 0
    cell = 3.0
    nx = int((bx1 - bx0) / cell)
    nz = int((bz1 - bz0) / cell)
    n = 0
    for ix in range(nx):
        for iz in range(nz):
            ax = bx0 + ix * cell
            az = bz0 + iz * cell
            ok = True
            for u in (0.0, 0.5, 1.0):
                for v in (0.0, 0.5, 1.0):
                    qx = ax + cell * u
                    qz = az + cell * v
                    if not (x0 + 0.4 <= qx <= x1 - 0.4 and z0 + 0.4 <= qz <= z1 - 0.4):
                        ok = False
                        break
                    if sc.is_asphalt(qx, qz) or _audit_asphalt(qx, qz):
                        ok = False
                        break
                    if _in_any_building(sc, qx, qz, 0.15):
                        ok = False
                        break
                    if bk == "s2e" and _pt_in_poly(qx, qz, _FG_CROSS_POLY):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                # finer edge check: still allow if centre is clear and pad 0.45 off asphalt
                continue
            mat = "concrete_block_de" if ((ix * 7 + iz * 13 + pid) % 5 != 0) else "block_warm_de"
            pts_w = [(ax, az), (ax + cell, az), (ax + cell, az + cell), (ax, az + cell)]
            loc_pts = []
            uvs = []
            for (qx, qz) in pts_w:
                gy = float(sc.fsb.hgt_at(qx, qz)) + 0.013
                loc_pts.append(sc.to_local(qx, gy, qz))
                uvs.append((qx / 2.55, qz / 2.55))
            e1 = (loc_pts[1][0] - loc_pts[0][0], loc_pts[1][1] - loc_pts[0][1], loc_pts[1][2] - loc_pts[0][2])
            e2 = (loc_pts[3][0] - loc_pts[0][0], loc_pts[3][1] - loc_pts[0][1], loc_pts[3][2] - loc_pts[0][2])
            # ensure upward-facing winding in Blender local Z-up
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_ >= 0.0:
                q, qu = loc_pts, uvs
            else:
                q, qu = [loc_pts[0], loc_pts[3], loc_pts[2], loc_pts[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [sc.mesh.add_vert(*p) for p in q]
            sc.mesh.add_face(idxs, mat, uvs=qu, smooth=False)
            n += 1
    return n


# Cycle 6: green verge street-tree sites along Leipziger Strasse (foreground blocks).
# Each gets a granite-kerbed 1.7 m grass tree pit (Baumscheibe) plus a native tree;
# spots were probed clear of GM_ASPHALT (both samplers), buildings (incl. rescued ZUBER
# annex way/1161717920 & way/253197210), existing trees >= 7.5 m, curbside bays & signs.
VERGE_TREES = {
    "s2w": [(8604.0, -6026.0), (8602.0, -6052.0), (8598.0, -6018.0), (8594.0, -6032.0), (8588.0, -6060.0)],
    "s2e": [(8672.0, -6056.0), (8672.0, -6000.0), (8664.0, -6072.0), (8668.0, -6018.0)],
}
_VERGE_ACTIVE = []


def _place_verge_pits(sc, bk, domain):
    """Low granite-kerbed grass tree pits (1.7 m squares, 0.07 m proud) at VERGE_TREES,
    and record the centre points so _place_trees places native trees inside them."""
    sites = VERGE_TREES.get(bk, [])
    if not sites:
        return 0
    x0, x1, z0, z1 = domain
    n = 0
    for (tx, tz) in sites:
        if not (x0 + 1.2 <= tx <= x1 - 1.2 and z0 + 1.2 <= tz <= z1 - 1.2):
            continue
        ok = True
        for su in (-0.85, 0.0, 0.85):
            for sv in (-0.85, 0.0, 0.85):
                qx, qz = tx + su, tz + sv
                if sc.is_asphalt(qx, qz) or _audit_asphalt(qx, qz):
                    ok = False
                    break
                if _in_any_building(sc, qx, qz, 0.25):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        gy = float(sc.fsb.hgt_at(tx, tz))
        # granite kerb frame + slightly proud grass/soil bed top
        _add_box_prism(sc, tx, tz, 1.74, 1.74, 0.0, gy - 0.20, gy + 0.055, "granite_de")
        _add_box_prism(sc, tx, tz, 1.50, 1.50, 0.0, gy + 0.01, gy + 0.070, "granite_de", top_mat="grass")
        _VERGE_ACTIVE.append((tx, tz))
        n += 1
    return n


# ---------------------------------------------------------------------------
# Cycle 5: curbside bays, landmark bike racks & StVO signs
# ---------------------------------------------------------------------------
_CAR_COLS = [
    (188, 192, 196), (44, 56, 74), (128, 34, 34), (238, 238, 234), (72, 88, 104),
    (200, 202, 204), (30, 44, 62), (156, 40, 38), (96, 104, 112), (224, 222, 214),
]


def _in_any_building(sc, x, z, pad=0.15):
    for brec in sc.building_records:
        try:
            fp = [(float(p[0]), float(p[1])) for p in brec.footprint]
        except Exception:
            continue
        if len(fp) < 3:
            continue
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        if min(xs) - pad <= x <= max(xs) + pad and min(zs) - pad <= z <= max(zs) + pad:
            if _pt_in_poly(x, z, fp):
                return True
    return False


def _place_curbside(sc, bk, domain, pid, avoid_circles):
    """Marked curbside parking bays along Leipziger Strasse & Leipziger Platz:
    cobble parking strip (_add_road_patch_walk) + white stall stripes (RM_WireStripeDE)
    + grounded lean cars (0 wheel_sink, 0 road_hits).  Fully re-validated at runtime."""
    bays = CURBSIDE_BAYS.get(bk, [])
    if not bays:
        return 0, 0
    x0, x1, z0, z1 = domain
    nb = 0
    ncars = 0
    for ci, (cx, cz, yaw, L, W, ncmax) in enumerate(bays):
        if not (x0 + 7.0 <= cx <= x1 - 7.0 and z0 + 7.0 <= cz <= z1 - 7.0):
            continue
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        ok = True
        nu, nv = 16, 4
        hx, hz = L * 0.5 + 0.15, W * 0.5 + 0.15
        for iu in range(nu + 1):
            lx = -hx + 2.0 * hx * iu / float(nu)
            for iv in range(nv + 1):
                lz = -hz + 2.0 * hz * iv / float(nv)
                wx = cx + lx * ca - lz * sa
                wz = cz + lx * sa + lz * ca
                if not (x0 + 0.8 <= wx <= x1 - 0.8 and z0 + 0.8 <= wz <= z1 - 0.8):
                    ok = False
                    break
                if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                    ok = False
                    break
                if _in_any_building(sc, wx, wz, 0.25):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(cx - ax, cz - az) < r + 0.5 * max(L, W) + 0.2 for ax, az, r in avoid_circles):
            continue
        try:
            _add_road_patch_walk(sc, cx, cz, L, W, yaw, mat="cobble_cool_de", lift=0.014)
            _emit_stall_stripes(sc, cx, cz, L, W, yaw, max(2, int(ncmax)))
        except Exception as ex:
            print(f"[KS-043] WARN curbside bay {bk} ({cx},{cz}) failed: {ex}", flush=True)
            continue
        nb += 1
        bay_w = L / float(max(2, int(ncmax)))
        for k in range(int(ncmax)):
            lx = -L * 0.5 + bay_w * (k + 0.5)
            wx = cx + lx * ca
            wz = cz + lx * sa
            style = ("sedan", "wagon", "van")[(ci + k) % 3]
            col = _CAR_COLS[(pid * 3 + ci * 5 + k * 2) % len(_CAR_COLS)]
            try:
                if _add_visual_car(sc, wx, wz, yaw_deg=yaw, style=style, color=col, domain=domain, base_lift=0.014):
                    ncars += 1
            except Exception as ex:
                print(f"[KS-043] WARN curbside car {bk} failed: {ex}", flush=True)
        avoid_circles.append((cx, cz, 0.5 * max(L, W) + 0.3))
    return nb, ncars


def _place_bike_racks(sc, bk, domain, pid, avoid_circles):
    """Landmark 3-hoop galvanized bike racks (first rack per block carries a bicycle)
    near Lidl, Porsche, Bahnhof, Leipziger Platz, Deutsche Post, Leipziger Str. & Marienkirche."""
    racks = LANDMARK_BIKES.get(bk, [])
    if not racks:
        return 0
    x0, x1, z0, z1 = domain
    n = 0
    for ri, (rx, rz, yaw) in enumerate(racks):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        ok = True
        # extents: local x (hoop normal) +/-0.55, local z (row) +/-1.20
        for lx in (-0.55, -0.25, 0.0, 0.25, 0.55):
            for lz in (-1.20, -0.6, 0.0, 0.6, 1.20):
                wx = rx + lx * ca - lz * sa
                wz = rz + lx * sa + lz * ca
                if not (x0 + 1.0 <= wx <= x1 - 1.0 and z0 + 1.0 <= wz <= z1 - 1.0):
                    ok = False
                    break
                if sc.is_asphalt(wx, wz) or _audit_asphalt(wx, wz):
                    ok = False
                    break
                if _in_any_building(sc, wx, wz, 0.30):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(rx - ax, rz - az) < r + 1.7 for ax, az, r in avoid_circles):
            continue
        try:
            _add_bike_rack(sc, rx, rz, yaw_deg=yaw, n_hoops=3, with_bike=(ri == 0))
            n += 1
            avoid_circles.append((rx, rz, 1.8))
        except Exception as ex:
            print(f"[KS-043] WARN bike rack {bk} ({rx},{rz}) failed: {ex}", flush=True)
    return n


def _place_stvo(sc, bk, domain, pid, avoid_circles=None):
    """StVO sign posts (Z286 restricted no-parking / Z283 absolute no-stopping / Z274-30)
    near forecourts and curbside bays."""
    items = STVO_SIGNS.get(bk, [])
    if not items:
        return 0
    x0, x1, z0, z1 = domain
    n = 0
    for (px, pz, tx, tz, code) in items:
        # spiral nudge search (0.4 m steps, max 2.4 m) for a 0.45 m clear non-asphalt spot
        px_use = pz_use = None
        for ring in range(0, 7):
            if px_use is not None:
                break
            for ix in range(-ring, ring + 1):
                if px_use is not None:
                    break
                for iz in range(-ring, ring + 1):
                    if ring > 0 and max(abs(ix), abs(iz)) != ring:
                        continue
                    qx0, qz0 = px + ix * 0.4, pz + iz * 0.4
                    if not (x0 + 1.2 <= qx0 <= x1 - 1.2 and z0 + 1.2 <= qz0 <= z1 - 1.2):
                        continue
                    ok = True
                    for rr in (0.0, 0.28, 0.45):
                        for aa in (0.0, 1.5708, 3.1416, 4.7124):
                            qx = qx0 + rr * math.cos(aa)
                            qz = qz0 + rr * math.sin(aa)
                            if sc.is_asphalt(qx, qz) or _audit_asphalt(qx, qz):
                                ok = False
                                break
                            if _in_any_building(sc, qx, qz, 0.30):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        px_use, pz_use = qx0, qz0
                        break
        if px_use is None:
            continue
        px, pz = px_use, pz_use
        # facing direction: props.add_stvo_sign yaw is in local (X=East, Y=North), so
        # world facing vector is (cos(yaw), -sin(yaw)).
        dx, dz = tx - px, tz - pz
        if math.hypot(dx, dz) < 1e-3:
            dx, dz = 0.0, -1.0
        yaw = math.degrees(math.atan2(-dz, dx))
        try:
            sc.add_stvo_sign((px, pz), yaw, code=code, height=2.25)
            n += 1
            if avoid_circles is not None:
                avoid_circles.append((px, pz, 0.7))
        except Exception as ex:
            print(f"[KS-043] WARN StVO sign {bk} ({px},{pz},{code}) failed: {ex}", flush=True)
    return n


# ---------------------------------------------------------------------------
# Native mixed-species trees (>= 7.0 m)
# ---------------------------------------------------------------------------
def _place_trees(sc, domain, pid, placed_trees, foreign_trees, avoid_circles, target=26):
    x0, x1, z0, z1 = domain
    species = ("linden", "oak", "birch", "conifer", "linden", "oak")
    cnt = 0
    ti = 0

    def attempt(wx, wz):
        nonlocal cnt, ti
        if not (BBOX[0] + 4 <= wx <= BBOX[1] - 4 and BBOX[2] + 4 <= wz <= BBOX[3] - 4):
            return False
        if not _in_domain(wx, wz, domain):
            return False
        if any(math.hypot(wx - ax, wz - az) < 7.5 for ax, az in placed_trees):
            return False
        if any(math.hypot(wx - ax, wz - az) < 7.0 for ax, az in foreign_trees):
            return False
        for (cx, cz, r) in avoid_circles:
            if math.hypot(wx - cx, wz - cz) < r + 1.6:
                return False
        if not _spot_clear(sc, wx, wz, 1.35, check_bbox=False):
            return False
        if _audit_asphalt(wx, wz):
            return False
        if any(_audit_asphalt(wx + 0.55 * math.cos(aa), wz + 0.55 * math.sin(aa)) for aa in (0, 1.57, 3.14, 4.71)):
            return False
        for brec in sc.building_records:
            bp = brec.footprint
            xs = [float(p[0]) for p in bp]
            zs = [float(p[1]) for p in bp]
            if min(xs) - 2.6 <= wx <= max(xs) + 2.6 and min(zs) - 2.6 <= wz <= max(zs) + 2.6:
                return False
        sp = species[(ti + pid) % len(species)]
        scl = round(0.78 + 0.025 * ((ti * 7 + pid * 3) % 5), 3)
        yaw = float((ti * 53 + pid * 29) % 360)
        try:
            ent = sc.add_tree((wx, wz), species=sp, scale=scl, yaw_deg=yaw)
            if isinstance(ent, dict):
                ent["species"] = sp
        except Exception:
            return False
        placed_trees.append((wx, wz))
        cnt += 1
        ti += 1
        return True

    site = []
    # Cycle 6: foreground green-verge tree pits first so trees land inside them
    for (vx, vz) in _VERGE_ACTIVE:
        if _in_domain(vx, vz, domain):
            site.append((vx, vz))
    for oldk, lst in (SITE_DATA.get("trees") or {}).items():
        for p in lst:
            try:
                wx, wz = float(p[0]), float(p[1])
                if _in_domain(wx, wz, domain):
                    site.append((wx, wz))
            except Exception:
                pass
    for (wx, wz) in site:
        if cnt >= target:
            break
        attempt(wx, wz)
    if cnt < target:
        # Organic jittered candidate lattice (deterministic phase per block so no
        # visible 7 m tree rows across courtyards)
        step = 7.2
        nx = int((x1 - x0 - 8) / step) + 2
        nz = int((z1 - z0 - 8) / step) + 2
        for iz in range(nz):
            if cnt >= target:
                break
            for ix in range(nx):
                if cnt >= target:
                    break
                h1 = math.sin((ix * 12.9898 + iz * 78.233 + pid * 37.719) * 1.7) * 43758.5453
                h1 = h1 - math.floor(h1)
                h2 = math.sin((ix * 39.346 + iz * 11.135 + pid * 13.13) * 1.3) * 24634.6345
                h2 = h2 - math.floor(h2)
                jx = (h1 - 0.5) * 4.6
                jz = (h2 - 0.5) * 4.6
                x = x0 + 4.0 + ix * step + jx
                z = z0 + 4.0 + iz * step + jz
                if not (x0 + 3.0 <= x <= x1 - 3.0 and z0 + 3.0 <= z <= z1 - 3.0):
                    continue
                # Streaked species assignment: occasional small clusters of birch/conifer
                attempt(x, z)
    return cnt


# ---------------------------------------------------------------------------
# Block builder
# ---------------------------------------------------------------------------
def build_block(block_idx, foreign_trees, placed_trees, all_masts):
    block_key, key, title, domain, pid = BLOCK_DEFS[block_idx]
    x0, x1, z0, z1 = domain
    anc_x = round(0.5 * (x0 + x1), 2)
    anc_z = round(0.5 * (z0 + z1), 2)
    radius = min(360.0, max(170.0, math.hypot(anc_x - x0, anc_z - z0) + 40.0))

    sc = MapScene(name=key, tiles=TILES, anchor_xz=(anc_x, anc_z), radius=radius, mask_bounds=domain)
    # Cycle 6: cut the stock FSB baked building walls that sit right in front of the
    # sv_commons_01 / sv_commons_02 cameras (ZUBER corner annexes way/1161717920 /
    # way/253197210) without rebuilding them, so those views open onto the street.
    for b in ALL_BUILDINGS:
        if str(b.get("id", "")).lower() in _SV_CORNER_SKIP:
            cx_b, cz_b = float(b.get("cx") or 0.0), float(b.get("cz") or 0.0)
            if _in_domain(cx_b, cz_b, domain):
                pw = b.get("polygon_world") or []
                if len(pw) >= 3:
                    xs_b = [float(p[0]) for p in pw]
                    zs_b = [float(p[1]) for p in pw]
                    sc.register_mask(min(xs_b) - 0.2, max(xs_b) + 0.2, min(zs_b) - 0.2, max(zs_b) + 0.2, label=str(b["id"]))
    _trim_textures(sc)
    sc.mat_bank.register_solid_mat("RM_WireStripeDE", (0.92, 0.92, 0.90), 0.72, 0.0, 0.30)
    sc.mat_bank.register_solid_mat("CatenaryWireDE", (0.10, 0.10, 0.11), 0.55, 0.35, 0.25)
    sc.mat_bank.register_solid_mat("KS_TactileYellowDE", (0.82, 0.65, 0.12), 0.70, 0.0, 0.30)
    sc.mat_bank.register_solid_mat("KS_CopingPaleDE", (0.80, 0.78, 0.73), 0.72, 0.0, 0.28)
    sc.mat_bank.register_solid_mat("KS_InsulatorDE", (0.36, 0.15, 0.08), 0.34, 0.0, 0.44)
    sc.mat_bank.register_solid_mat("KS_FrameWarmDE", (0.50, 0.47, 0.42), 0.46, 0.15, 0.36)
    sc.mat_bank.register_solid_mat("KS_CurtainDE", (0.86, 0.84, 0.78), 0.86, 0.0, 0.18)
    sc.mat_bank.register_solid_mat("KS_BlindCreamDE", (0.76, 0.71, 0.60), 0.66, 0.0, 0.28)
    sc.mat_bank.register_solid_mat("KS_BlindGreyDE", (0.50, 0.52, 0.54), 0.60, 0.0, 0.30)
    sc.mat_bank.register_solid_mat("KS_BlindLineDE", (0.22, 0.22, 0.23), 0.62, 0.0, 0.26)
    sc.mat_bank.register_solid_mat("KS_LeadGlassRubyDE", (0.42, 0.06, 0.08), 0.32, 0.0, 0.46)
    sc.mat_bank.register_solid_mat("KS_LeadGlassBlueDE", (0.08, 0.16, 0.42), 0.32, 0.0, 0.46)
    sc.mat_bank.register_solid_mat("KS_LeadGlassAmberDE", (0.58, 0.38, 0.08), 0.32, 0.0, 0.46)
    # Register all shared FurnDE_* furniture materials (solid + textured) on this scene's bank
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass

    allow_shop = [5]
    avoid_circles = []
    hero_tops = {}

    kept = _select_block_buildings(domain)
    polys = []
    for b in ALL_BUILDINGS:
        bidl = str(b["id"]).lower()
        if bidl not in POLY_SET:
            continue
        cx = float(b.get("cx") or 0.0)
        cz = float(b.get("cz") or 0.0)
        if _in_domain(cx, cz, domain):
            polys.append(b)
    # Drop regular OBB duplicates that sit inside a recovered polygon footprint
    if polys:
        kept2 = []
        for b, corners in kept:
            cx = float(b.get("cx") or 0.0)
            cz = float(b.get("cz") or 0.0)
            inside = False
            for pb in polys:
                if _pt_in_poly(cx, cz, pb.get("polygon_world") or []):
                    inside = True
                    break
            if not inside:
                kept2.append((b, corners))
        kept = kept2
    all_aabbs = []
    for ki, (b, corners) in enumerate(kept):
        all_aabbs.append((("obb", ki), _rect_aabb(corners)))
    polys = []
    for b in ALL_BUILDINGS:
        bidl = str(b["id"]).lower()
        if bidl not in POLY_SET:
            continue
        cx = float(b.get("cx") or 0.0)
        cz = float(b.get("cz") or 0.0)
        if _in_domain(cx, cz, domain):
            polys.append(b)
    for pi_, b in enumerate(polys):
        pfp = b.get("polygon_world") or []
        if len(pfp) >= 3:
            all_aabbs.append((("poly", pi_), _aabb_of(pfp)))

    # 1) Real LoD2 polygon buildings for this block (recovered dropped / over-shrunk footprints)
    DEBUG = os.environ.get("KS043_DEBUG", "0") == "1"
    n_poly = 0
    for pi_, b in enumerate(polys):
        try:
            bh = _add_poly_building(sc, b, domain, pi_, pid, allow_shop, all_aabbs)
            if bh is not None:
                n_poly += 1
        except Exception as ex:
            print(f"[KS-043] WARN poly {key} {b.get('id')} failed: {ex}", flush=True)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after polys ({n_poly}): verts={len(sc.mesh.verts)}", flush=True)

    # 2) Regular OBB buildings
    added = 0
    dropped = []
    for idx, (b, corners) in enumerate(kept):
        cr, scale = _shrink_or_scaled(sc, corners)
        if cr is None:
            dropped.append(str(b.get("id")))
            continue
        try:
            bh = _add_building(sc, b, cr, idx, pid, scale, all_aabbs, ("obb", idx), allow_shop)
            if bh is not None:
                added += 1
                nm = str(b.get("name") or "").lower()
                for hk in ("babylon musikbunker", "lidl"):
                    if hk in nm:
                        hero_tops[hk] = float(bh.eave_y + bh.roof_h)
        except Exception as ex:
            dropped.append(str(b.get("id")))
            print(f"[KS-043] WARN building {key} {b.get('id')} failed: {ex}", flush=True)

    # 3) Church towers, minaret, hero extras
    if DEBUG:
        print(f"[KS-043][DBG] {key} after OBB ({added}): verts={len(sc.mesh.verts)}", flush=True)
    _add_church_towers(sc, domain)
    _add_hero_extras(sc, domain, hero_tops)
    # Cycle 7: modest ZUBER corner pavilion rebuilt off-axis (7.5 m SW of sv_commons_02)
    if block_key == "s2w":
        _add_zuber_pavilion(sc)
        # green-strip furniture: bollards + bench beside the Leipziger Str. verge pits
        for (bx_, bz_) in ((8605.5, -6024.5), (8603.5, -6050.5), (8595.5, -6030.5), (8589.0, -6058.5)):
            if not sc.is_asphalt(bx_, bz_) and not _audit_asphalt(bx_, bz_) and not _in_any_building(sc, bx_, bz_, 0.5):
                _add_lean_bollard(sc, bx_, bz_)
        for (bx_, bz_, byaw_) in ((8603.4, -6050.6, 14.0), (8592.5, -5983.0, 195.0)):
            if not sc.is_asphalt(bx_, bz_) and not _audit_asphalt(bx_, bz_) and not _in_any_building(sc, bx_, bz_, 0.8):
                _add_lean_bench(sc, bx_, bz_, yaw_deg=byaw_, length=1.75)
        # Cycle 8: tactile guidance strip + curb cut + 2 bollards on the pavilion's E/S sides
        gy_pav = float(sc.fsb.hgt_at(8604.6, -6021.5))
        try:
            _add_box_prism(sc, 8604.35, -6021.5, 0.55, 2.70, 0.0, gy_pav - 0.02, gy_pav + 0.025, "KS_TactileYellowDE")
            _add_box_prism(sc, 8603.9, -6023.15, 2.10, 0.55, 0.0, gy_pav - 0.02, gy_pav + 0.025, "KS_TactileYellowDE")
            # low barrier-free ramp ramp-wedge to the south door
            _add_box_prism(sc, 8604.4, -6024.0, 1.45, 1.15, 0.0, gy_pav - 0.03, gy_pav + 0.055, "granite_de")
        except Exception:
            pass
        for (bx_, bz_) in ((8605.15, -6022.8), (8605.15, -6020.2), (8602.95, -6024.4)):
            if not sc.is_asphalt(bx_, bz_) and not _audit_asphalt(bx_, bz_) and not _in_any_building(sc, bx_, bz_, 0.4):
                _add_lean_bollard(sc, bx_, bz_)
    if block_key == "s2e":
        # Cycle 8: s2e green-strip furniture beside the 4 verge tree pits
        for (bx_, bz_) in ((8674.6, -6054.5), (8674.6, -6001.5), (8663.5, -6073.4), (8669.4, -6016.4)):
            if not sc.is_asphalt(bx_, bz_) and not _audit_asphalt(bx_, bz_) and not _in_any_building(sc, bx_, bz_, 0.5):
                _add_lean_bollard(sc, bx_, bz_)
        for (bx_, bz_, byaw_) in ((8674.0, -6058.0, 24.0), (8673.6, -5997.5, 24.0)):
            if not sc.is_asphalt(bx_, bz_) and not _audit_asphalt(bx_, bz_) and not _in_any_building(sc, bx_, bz_, 0.8):
                _add_lean_bench(sc, bx_, bz_, yaw_deg=byaw_, length=1.75)

    # 4) Tram 4 corridor
    n_masts, n_spans, n_wires = _add_catenary(sc, domain, all_masts)
    n_plat = _add_tram_platforms(sc, domain, avoid_circles)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after catenary+platforms: verts={len(sc.mesh.verts)} masts={n_masts} spans={n_spans} wires={n_wires}", flush=True)

    # 5) Crosswalks
    n_cw = _place_crosswalks(sc, domain)

    # 6) Smooth sidewalk + curb ribbons
    n_sw = _gen_sidewalks(sc, domain, pid, max_keep=3)
    # 6b) Cycle 5: paved forecourt/plaza apron over the bare foreground grass
    n_fc = _place_forecourt_paving(sc, block_key, domain, pid)
    # 6c) Cycle 6: granite-kerbed grass tree pits (Baumscheiben) for the Leipziger Str. verge
    n_vp = _place_verge_pits(sc, block_key, domain)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after sidewalks ({n_sw}) + forecourt paving ({n_fc}) + verge pits ({n_vp}): verts={len(sc.mesh.verts)}", flush=True)

    # 7) Paved parking lots with stall stripes + lean parked cars/vans
    nb, ncars = _place_parking(
        sc, block_key, domain, pid, avoid_circles,
        target_cars=BLOCK_CARS.get(block_key, 4), vert_cap=36000,
    )
    # 7b) Cycle 5: marked curbside bays + grounded street cars along Leipziger Strasse
    nb_cs, ncars_cs = _place_curbside(sc, block_key, domain, pid, avoid_circles)
    nb += nb_cs
    ncars += ncars_cs
    if DEBUG:
        print(f"[KS-043][DBG] {key} after park: verts={len(sc.mesh.verts)} bays={nb} cars={ncars} curbside={nb_cs}({ncars_cs}c)", flush=True)

    # 8) Street lamps (lean 58-vert masts)
    nl = _place_lamps(sc, block_key, domain, pid, avoid_circles)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after lamps ({nl}): verts={len(sc.mesh.verts)}", flush=True)

    # 9) Glass recycling bank first (so hedges avoid it)
    n_bank = _place_glass_bank(sc, block_key, domain, pid, avoid_circles)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after bank: verts={len(sc.mesh.verts)}", flush=True)

    # 10) Grounded alpha-MASK hedges + lawn bed
    hedges = _find_hedges(sc, domain, pid, avoid_circles, max_n=2)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after hedges ({len(hedges)}): verts={len(sc.mesh.verts)}", flush=True)
    n_bed = _place_bed(sc, block_key, domain, avoid_circles)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after bed: verts={len(sc.mesh.verts)}", flush=True)

    # 11) NVV stops, planters, bollards, postbox, bench, bike rack
    n_sh, n_py, n_pl, n_bo, n_pb, n_be = _place_props(sc, domain, pid, avoid_circles, bk=block_key)
    # 11b) Cycle 5: landmark 3-hoop bike racks + StVO sign posts
    n_br = _place_bike_racks(sc, block_key, domain, pid, avoid_circles)
    n_stvo = _place_stvo(sc, block_key, domain, pid, avoid_circles)
    if DEBUG:
        print(f"[KS-043][DBG] {key} after props: verts={len(sc.mesh.verts)} sh={n_sh} py={n_py} pl={n_pl} bo={n_bo} pb={n_pb} be={n_be} br={n_br} stvo={n_stvo}", flush=True)

    # 12) Native mixed-species trees
    nt = _place_trees(sc, domain, pid, placed_trees, foreign_trees, avoid_circles, target=13)
    if DEBUG:
        print(f"[KS-043][DBG] {key} final: verts={len(sc.mesh.verts)} lamps={nl} bank={n_bank} hedges={len(hedges)} bed={n_bed}", flush=True)

    glb_path = os.path.join(ASSETS_DIR, "landmarks", f"{key}.glb")
    manifest_path = os.path.join(SDIR, "exports", f"{key}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.16, out_manifest_json=manifest_path, raise_on_fail=False)
    tris = sc.mesh.triangle_count()
    sz = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else -1.0
    n_verts = len(sc.mesh.verts)
    print(
        f"[KS-043] {key}: ok={ok} poly={n_poly}/{len(polys)} blds={added}/{len(kept)} drop={len(dropped)} "
        f"trees={nt} lamps={nl} sw={n_sw} plat={n_plat} cw={n_cw} hedge={len(hedges)} bed={n_bed} bank={n_bank} "
        f"park={nb}({ncars}c) curbside={nb_cs} bikes={n_br} stvo={n_stvo} masts={n_masts} spans={n_spans} wires={n_wires} "
        f"shel={n_sh} pyl={n_py} pl={n_pl} bo={n_bo} pb={n_pb} be={n_be} "
        f"verts={n_verts} tris={tris} size={sz:.2f}MiB road_hits={rep.get('road_hits')} "
        f"lev={rep.get('max_levitation_m')} err={rep.get('errors')}",
        flush=True,
    )
    if dropped:
        print(f"[KS-043] {key} dropped: {dropped}", flush=True)
    if not ok:
        raise RuntimeError(f"KS-043 {key} verification failed: {rep.get('errors')}")
    met = {
        "key": key, "title": title, "domain": list(domain),
        "ok": bool(ok), "verts": n_verts, "tris": int(tris), "size_mib": round(sz, 3),
        "poly": n_poly, "polys_total": len(polys), "blds": added, "kept": len(kept), "dropped": dropped,
        "trees": nt, "lamps": nl, "sidewalks": n_sw, "platforms": n_plat, "crosswalks": n_cw,
        "hedges": len(hedges), "beds": n_bed, "glass_bank_bins": n_bank, "parking": nb, "car_bays": ncars,
        "curbside_bays": nb_cs, "bike_racks": n_br, "stvo_signs": n_stvo,
        "masts": n_masts, "spans": n_spans, "wires": n_wires,
        "shelters": n_sh, "pylons": n_py, "planters": n_pl, "bollards": n_bo, "postboxes": n_pb, "benches": n_be,
        "road_hits": rep.get("road_hits"),
        "levitation_m": rep.get("max_levitation_m"),
        "wheel_sink_m": rep.get("max_wheel_sink_m", rep.get("wheel_sink")),
        "curb_wavy": rep.get("curb_wavy"),
    }
    return {"scene": sc, "id": key, "name": title, "glb": glb_path, "report": rep}, met


def main():
    os.makedirs(os.path.join(SDIR, "exports"), exist_ok=True)
    # Foreign tree positions (other sectors) to avoid duplicate spacing
    foreign_trees = []
    try:
        _lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for _e in _lm.get("buildings", []):
            if str(_e.get("sectorId", "")).upper() == SECTOR_ID:
                continue
            if "_tree_" in str(_e.get("id", "")).lower() or "tree_" in os.path.basename(str(_e.get("glb", ""))).lower():
                foreign_trees.append((float(_e.get("x", 0.0) or 0.0), float(_e.get("z", 0.0) or 0.0)))
    except Exception:
        pass
    # Global tram mast list (6-tuples) across all old site groups
    all_masts = []
    for oldk in ("nw", "sw", "ctr", "ne", "se"):
        for m in ((SITE_DATA.get("masts") or {}).get(oldk) or []):
            try:
                all_masts.append([float(v) for v in m[:6]])
            except Exception:
                pass
    # Extra Leipziger Platz / Marienkirche portal masts (arm points toward nearest rail)
    for (mx, mz) in EXTRA_MASTS:
        try:
            best = None
            for (px, pz) in _RAIL_PTS_ALL:
                d = math.hypot(px - mx, pz - mz)
                if best is None or d < best[0]:
                    best = (d, px, pz)
            d, rx, rz = best
            if d > 4.2:
                arm = 3.4
                rx = mx + (rx - mx) / d * arm
                rz = mz + (rz - mz) / d * arm
            all_masts.append([mx, mz, 0.0, rx, rz, 0.0])
        except Exception:
            pass
    placed_trees = []
    specs = []
    metrics = []
    for bi in range(len(BLOCK_DEFS)):
        spec, met = build_block(bi, foreign_trees, placed_trees, all_masts)
        specs.append(spec)
        metrics.append(met)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    # Read back sector entries from landmarks.json for accurate counts
    tree_entries = 0
    sp_counts = {}
    other_entries = 0
    try:
        _lm2 = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for _e in _lm2.get("buildings", []):
            if str(_e.get("sectorId", "")).upper() != SECTOR_ID:
                continue
            g = os.path.basename(str(_e.get("glb", ""))).lower()
            if "_tree_" in str(_e.get("id", "")).lower() or g.startswith("tree_"):
                tree_entries += 1
                sp_counts[g] = sp_counts.get(g, 0) + 1
            else:
                other_entries += 1
    except Exception:
        pass
    # Remove superseded obsolete GLBs from disk (all retired C1/C2/C3 block files)
    for old in RETIRED_GLBS:
        p = os.path.join(ASSETS_DIR, "landmarks", f"{old}.glb")
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass
        pf = os.path.join(SDIR, "exports", f"{old}_manifest.json")
        if os.path.exists(pf):
            try:
                os.remove(pf)
            except Exception:
                pass
    summary = {
        "sector_id": SECTOR_ID,
        "cycle": 8,
        "blocks": metrics,
        "total_trees_placed": len(placed_trees),
        "total_tree_entries": tree_entries,
        "tree_species": sp_counts,
        "landmark_entries": other_entries,
        "total_verts": sum(m["verts"] for m in metrics),
        "total_tris": sum(m["tris"] for m in metrics),
        "total_blds": sum(m["blds"] + m["poly"] for m in metrics),
        "total_polys": sum(m["poly"] for m in metrics),
        "max_size_mib": max(m["size_mib"] for m in metrics),
    }
    with open(os.path.join(SDIR, "exports", "ks043_c8_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(
        f"[KS-043] DONE blocks={len(metrics)} entries={other_entries} tree_entries={tree_entries} species={sp_counts} "
        f"placed_trees={len(placed_trees)} total_verts={summary['total_verts']} "
        f"total_tris={summary['total_tris']} max_size={summary['max_size_mib']}MiB",
        flush=True,
    )


if __name__ == "__main__":
    main()

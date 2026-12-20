#!/usr/bin/env python3
"""
Definitive 100-Sector Partition Generator & Validator for Kassel (DriveSim 3.0.0).

Covers ALL 23 Stadtteile of Kassel (KS-001 .. KS-100) with non-overlapping,
density-adaptive axis-aligned world-coordinate rectangles, strictly excluding
Baunatal (Red-Zone + all Baunatal landmarks/masks/tiles).

Generates:
  - models/kassel_v400/kassel_100_sectors.json
  - models/kassel_v400/COVERAGE_LEDGER.md

Mathematical assertions enforced:
  1. Exactly 100 sectors KS-001..KS-100 (Tier 1: 25, Tier 2: 40, Tier 3: 35).
  2. 0 pairwise rectangle overlap between any two sectors.
  3. 0 overlap with Baunatal Red-Zone [-460..1260, -820..345], Baunatal Red-Zone
     tiles ix 399..402, iz 398..400, and ANY existing baunatal_*, bz_*, uf*,
     zob_*, theodor_heuss_allee_*, vw_werk*, mz*, park_*, z1_*..z7_* landmark
     or mask (nor any Baunatal-area tile/stop point).
  4. All 23 Kassel Stadtteile represented.
  5. Every sector carries full metadata: id, tier, district, name, bbox_world,
     bbox_latlon, anchor_xz, tiles, existing_landmark_ids, existing_model_dirs,
     neighbors, target_cycles=15, priority_rank, key_features.
"""

import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
MODELS_DIR = os.path.join(ROOT, "models")
LANDMARKS_JSON = os.path.join(ROOT, "docs/game_assets/landmarks.json")
MAP_DIR = "/home/user/.cache/drivesim-map"
REGION_MAP_JSON = os.path.join(MAP_DIR, "regions/he/map.json")
STOPS_JSON_GZ = os.path.join(MAP_DIR, "regions/he/stops.json.gz")
TILES_DIR = os.path.join(MAP_DIR, "tiles")
OUT_DIR = os.path.join(MODELS_DIR, "kassel_v400")
OUT_JSON = os.path.join(OUT_DIR, "kassel_100_sectors.json")
OUT_MD = os.path.join(OUT_DIR, "COVERAGE_LEDGER.md")

# ---------------------------------------------------------------------------
# Coordinate conversion (exact inverse of DriveSim ll_to_utm32_wxz)
# DriveSim world: wx = UTM32N_E - 528000, wz = 5678000 - UTM32N_N
# ---------------------------------------------------------------------------
def ll_to_wxz(lat_deg, lon_deg):
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    lon0 = math.radians(9.0)
    N = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    T = math.tan(lat) ** 2
    C = ep2 * math.cos(lat) ** 2
    A = math.cos(lat) * (lon - lon0)
    M = a * (
        (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * lat
        - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * lat)
        + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * lat)
        - (35 * e2 ** 3 / 3072) * math.sin(6 * lat)
    )
    E = 500000.0 + k0 * N * (
        A
        + (1 - T + C) * A ** 3 / 6
        + (5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * A ** 5 / 120
    )
    N_utm = k0 * (
        M
        + N * math.tan(lat) * (
            A ** 2 / 2
            + (5 - T + 9 * C + 4 * C ** 2) * A ** 4 / 24
            + (61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * A ** 6 / 720
        )
    )
    return E - 528000.0, 5678000.0 - N_utm


def wxz_to_ll(wx, wz):
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    E = wx + 528000.0
    N_utm = 5678000.0 - wz
    x = E - 500000.0
    M = N_utm / k0
    mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
        + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
        + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
        + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    )
    N1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2)
    T1 = math.tan(phi1) ** 2
    C1 = ep2 * math.cos(phi1) ** 2
    R1 = a * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    D = x / (N1 * k0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D ** 2 / 2
        - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24
        + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ep2 - 3 * C1 ** 2) * D ** 6 / 720
    )
    lon = math.radians(9.0) + (
        D
        - (1 + 2 * T1 + C1) * D ** 3 / 6
        + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120
    ) / math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)


# ---------------------------------------------------------------------------
# 100-Sector Definitions
# Format: (id, tier, district, name, xmin, xmax, zmin, zmax, anchor_xz, key_features)
# All coordinates in DriveSim world meters (UTM32N origin E=528000 N=5678000).
# North = more negative z, South = positive z, East = +x, West = -x.
# ---------------------------------------------------------------------------
SECTORS = [
    # ===================== TIER 1: HERO & CITY CORE (25) =====================
    ("KS-001", 1, "Mitte", "Königsplatz & City-Point",
     6500, 6900, -7280, -6910, [6700, -7058],
     ["Königsplatz (148m circular plaza)", "City-Point", "KVG Tram Hub", "Obere Königsstraße", "Kurfürstenstraße"]),
    ("KS-002", 1, "Mitte", "Scheidemannplatz / Treppenstraße / Lutherplatz",
     6180, 6500, -7280, -6910, [6312, -7118],
     ["Scheidemannplatz", "Treppenstraße", "Lutherplatz", "Ständeplatz", "Kasseler Bank"]),
    ("KS-003", 1, "Mitte", "Kulturbahnhof / Hauptbahnhof",
     5600, 6340, -7480, -7280, [6100, -7330],
     ["Kassel Hauptbahnhof", "Kulturbahnhof", "Bahnhofsplatz", "Grüner Weg", "ICE/IC Rail Corridor"]),
    ("KS-004", 1, "Mitte", "Am Stern & Druselturm",
     6340, 7300, -7480, -7280, [6868, -7316],
     ["Am Stern Tram Hub", "Druselturm", "Hoffmann-von-Fallersleben-Str.", "Kurt-Wolters-Straße"]),
    ("KS-005", 1, "Mitte", "Altmarkt / Brüderkirche / Martinskirche",
     6900, 7300, -7280, -6910, [7160, -7030],
     ["Altmarkt", "Brüderkirche", "Martinskirche", "Markthalle", "Fuldabrücke", "Rondell"]),
    ("KS-006", 1, "Mitte", "Friedrichsplatz / Fridericianum / Staatstheater",
     6500, 6900, -6910, -6520, [6610, -6800],
     ["Friedrichsplatz", "Fridericianum", "Documenta-Halle", "Staatstheater", "Du-Ry-Straße", "Ottoneum"]),
    ("KS-007", 1, "Mitte", "Rathaus / Obere Königsstraße / Brüder-Grimm-Platz",
     6080, 6500, -6910, -6520, [6338, -6659],
     ["Kassel Rathaus", "Obere Königsstraße", "Brüder-Grimm-Platz", "Friedrichsstraße", "Kassel City Hall"]),
    ("KS-008", 1, "Südstadt", "Weinberg / Grimmwelt / Sepulkralmuseum",
     5760, 6350, -6520, -6100, [6110, -6312],
     ["Grimmwelt Kassel", "Weinberg", "Museum für Sepulkralkultur", "Weinbergstraße", "Töpfenhof"]),
    ("KS-009", 1, "Südstadt", "Karlsaue West & Hessenkampfbahn",
     6350, 6800, -6520, -6100, [6575, -6310],
     ["Karlsaue Park West", "Hessenkampfbahn", "Kaskadenwirtschaft", "Auedamm", "Fulda Riverbank"]),
    ("KS-010", 1, "Südstadt", "Orangerie / Karlsaue East",
     6800, 7250, -6520, -6100, [6906, -6448],
     ["Orangerie Kassel", "Karlsaue", "Marmorbad", "Gärtnerhaus", "Schwaneninsel"]),
    ("KS-011", 1, "Unterneustadt", "Unterneustadt / Schillstraße & Fulda Riverfront",
     7300, 7850, -7150, -6700, [7445, -6850],
     ["Schillstraße", "Unterneustadt", "Fulda Riverfront", "Weserstraße", "MVZ MS Fulda barge"]),
    ("KS-012", 1, "Wesertor", "Wesertor Hafen & Fulda Quay",
     7850, 8350, -7480, -7150, [7960, -7310],
     ["Wesertor Hafen", "Fulda Quay", "Hafenbrücke", "Erlenstraße", "Barge MS Fulda"]),
    ("KS-013", 1, "Bettenhausen", "Altmarkt Leipziger Gateway / Platz der Einheit",
     7850, 8500, -7150, -6400, [7860, -6520],
     ["Leipziger Straße Gateway", "Platz der Einheit", "Salzmannshausen", "Unterneustadt East", "Klosterweg"]),
    ("KS-014", 1, "Vorderer Westen", "Bebelplatz / Vorderer Westen",
     4300, 4950, -7380, -6950, [4655, -7065],
     ["Bebelplatz", "Vorderer Westen", "Friedrich-Ebert-Straße", "Königsstraße West", "Bebelstraße"]),
    ("KS-015", 1, "Vorderer Westen", "Friedrich-Ebert / Vorderer Westen & Goethestern",
     4950, 5600, -7480, -6840, [5530, -6975],
     ["Friedrich-Ebert-Straße", "Goethestern", "Gewerkschaftshaus", "Kurfürstenstraße West"]),
    ("KS-016", 1, "Vorderer Westen", "Wilhelmshöher Allee Mid-East",
     5600, 6080, -6840, -6520, [5810, -6620],
     ["Wilhelmshöher Allee", "Motzberg", "Wildparkstraße", "Kasseler Allee Corridor"]),
    ("KS-017", 1, "Vorderer Westen", "Wilhelmshöher Allee Mid-West",
     4250, 4950, -6950, -6480, [4540, -6660],
     ["Wilhelmshöher Allee Mid-West", "Kaiserplatz", "Freiherr-vom-Stein-Straße", "Klinikum Kassel"]),
    ("KS-018", 1, "Wehlheiden", "Kongress Palais / Wehlheiden Nord",
     3850, 4300, -7380, -6950, [4145, -7080],
     ["Kongress Palais Kassel", "Heinrich-Plett-Straße", "Wehlheiden Nord", "Bismarckstraße"]),
    ("KS-019", 1, "Bad Wilhelmshöhe", "ICE-Bahnhof Wilhelmshöhe",
     2750, 3350, -7100, -6480, [3140, -6720],
     ["Kassel-Wilhelmshöhe ICE Bahnhof", "Tram 1/3/4/5/7 Hub", "Wilhelmshöher Allee East", "ICE Platforms"]),
    ("KS-020", 1, "Bad Wilhelmshöhe", "Wilhelmshöher Allee West / Wahlershausen",
     1900, 2750, -7100, -6480, [2390, -6830],
     ["Wilhelmshöher Allee West", "Wahlershausen", "Lange Straße", "Herkulesallee South"]),
    ("KS-021", 1, "Bad Wilhelmshöhe", "Bad Wilhelmshöhe / Kurhessen-Therme",
     1350, 1900, -7100, -6400, [1745, -6785],
     ["Kurhessen-Therme", "Bad Wilhelmshöhe Center", "Schlosspark South", "Heinrich-Schütz-Allee West"]),
    ("KS-022", 1, "Bad Wilhelmshöhe", "Schloss Wilhelmshöhe / Bergpark Core",
     600, 1350, -7100, -6400, [1015, -6935],
     ["Schloss Wilhelmshöhe", "Bergpark Core", "Eco-Path", "Fuchslöcher", "Gewächshaus"]),
    ("KS-023", 1, "Bad Wilhelmshöhe", "Löwenburg & Bergpark West",
     0, 600, -7100, -6400, [488, -6540],
     ["Löwenburg", "Bergpark West", "Aquädukt", "Steinhöfer Wasserfall", "Apolloberg"]),
    ("KS-024", 1, "Bad Wilhelmshöhe", "Herkules / Oktogon / Kaskaden",
     -820, 0, -7350, -6400, [-597.5, -7050],
     ["Herkules Monument", "Oktogon", "Große Kaskaden", "Neptunbecken", "Neuholland"]),
    ("KS-025", 1, "Nord-Holland", "Universität Kassel / Holländischer Platz",
     6700, 7450, -8060, -7480, [7130, -7750],
     ["Universität Kassel Holländischer Platz", "Mönchebergstraße", "Lutherstraße", "Uni Campus North"]),

    # ===================== TIER 2: DENSE URBAN & CORRIDORS (40) =====================
    ("KS-026", 2, "Mitte", "Karlsaue Fuchsbau / Fuldaufer",
     6900, 7250, -6910, -6520, [7100, -6700],
     ["Fulda Riverbank North", "Fuchsbau", "Du-Ry-Straße South", "Karlsaue North Entrance"]),
    ("KS-027", 2, "Vorderer Westen", "Schillerviertel / Kurt-Schumacher-Straße",
     5600, 6080, -7280, -6840, [5840, -7060],
     ["Schillerviertel", "Kurt-Schumacher-Straße", "Kölnische Straße", "Kulturbahnhof East"]),
    ("KS-028", 2, "Südstadt", "Südstadt Nord / Weinbergstraße",
     5100, 5760, -6480, -6000, [5430, -6240],
     ["Südstadt Nord", "Weinbergstraße", "Menzelstraße", "Schönfelder Straße East"]),
    ("KS-029", 2, "Vorderer Westen", "Park Schönfeld Nord / Teichwiesen",
     4950, 5600, -6840, -6480, [5275, -6660],
     ["Park Schönfeld North", "Vorderer Westen Süd", "Kronprinzenstraße", "Hohenzollernstraße"]),
    ("KS-030", 2, "Wehlheiden", "Wehlheiden Nord / Kirchweg",
     3500, 4250, -6950, -6400, [3875, -6675],
     ["Wehlheiden Nord", "Kirchweg", "Frankfurter Straße North", "Schönfelder Straße"]),
    ("KS-031", 2, "Wehlheiden", "Wehlheiden Zentrum / Schönfelder Straße",
     3500, 4450, -6400, -5850, [3975, -6125],
     ["Wehlheiden Center", "Schönfelder Straße", "Wehlheider Kirche", "Kurfürstenstraße South"]),
    ("KS-032", 2, "Wehlheiden", "Wehlheiden Süd / Wehlheider Kreuz",
     4450, 5100, -6400, -5850, [4775, -6125],
     ["Wehlheider Kreuz", "Wehlheiden South", "Bockenstraße", "Ludwig-Mond-Straße"]),
    ("KS-033", 2, "Südstadt", "Frankfurter Straße Nord",
     5100, 5800, -6000, -5450, [5450, -5725],
     ["Frankfurter Straße B3", "Südstadt Commercial Corridor", "Tischbeinstraße", "Körnerstraße"]),
    ("KS-034", 2, "Südstadt", "Auestadion / Eissporthalle / Damaschke",
     5300, 6000, -5450, -4850, [5650, -5150],
     ["Auestadion", "Eissporthalle Kassel", "Damaschkestraße", "Auestadion Tram Hub", "Hessenkampfbahn South"]),
    ("KS-035", 2, "Wehlheiden", "Schloss Schönfeld / Botanischer Garten",
     4650, 5300, -5450, -4850, [5135, -5010],
     ["Schloss Schönfeld", "Botanischer Garten", "Auefeld", "Schönfeldpark"]),
    ("KS-036", 2, "Südstadt", "TÜV Hessen / Auefeld",
     4700, 5400, -4850, -4250, [5050, -4550],
     ["TÜV Hessen Prüfstelle", "Auefeld", "Leuschnerstraße", "Heinrich-Schütz-Allee East"]),
    ("KS-037", 2, "Niederzwehren", "DEZ Einkaufszentrum / Niederzwehren Nord",
     4400, 5350, -4250, -3700, [4950, -3975],
     ["DEZ Einkaufszentrum", "Leuschnerstraße", "Frankfurter Straße B3", "Niederzwehren North"]),
    ("KS-038", 2, "Waldau", "Bugasee / Fuldaaue",
     6600, 7500, -4850, -4250, [7215, -4475],
     ["Bugasee", "Fuldaaue", "Sandershäuser Straße West", "Fuldaseen"]),
    ("KS-039", 2, "Südstadt", "Damaschkestraße / A49 Corridor",
     5400, 6600, -4850, -4250, [6000, -4550],
     ["Damaschkestraße", "Damaschkebrücke", "A49 Feeder", "Giesewiesen"]),
    ("KS-040", 2, "Waldau", "Messe Kassel / Hallen & Haupteingang",
     5400, 6800, -4250, -3500, [6430, -3960],
     ["Messe Kassel Hall 12", "Messe Haupteingang", "Messehallen Ost", "Parkplatz Verge", "Railway Viaduct"]),
    ("KS-041", 2, "Waldau", "Damaschkestraße / Messe Südost",
     6800, 7600, -4250, -3500, [6920, -3840],
     ["Damaschkestraße Messe Surroundings", "Messe Südost", "Waldauer Weg", "Falderbaumstraße"]),
    ("KS-042", 2, "Waldau", "Waldau Dorf / Wahlebach",
     7600, 9100, -4550, -3600, [8100, -4080],
     ["Waldau Historic Village", "Eastbank Waldau Village Park", "Breslauer Straße", "Liegnitzer Straße"]),
    ("KS-043", 2, "Bettenhausen", "Bettenhausen / Leipziger Straße",
     7950, 9200, -6400, -5450, [8600, -5925],
     ["Leipziger Straße Tram 4", "Eastbank Bettenhausen", "Bettenhausen Center", "Wahlebach"]),
    ("KS-044", 2, "Bettenhausen", "Bettenhausen Nord / Sandershausen Corridor",
     8500, 9600, -7150, -6400, [9000, -6750],
     ["Eastbank Sandershausen Corridor", "Bettenhausen North", "Gobietstraße", "Rastebergweg"]),
    ("KS-045", 2, "Unterneustadt", "Unterneustadt Ost / Fuldainsel",
     7250, 7850, -6700, -6100, [7550, -6400],
     ["Eastbank Unterneustadt Fulda", "Fuldainsel", "Weserufer", "Klosterweg"]),
    ("KS-046", 2, "Niederzwehren", "Brückenhof / Heinrich-Plett-Straße",
     2600, 3600, -3450, -2850, [3100, -3150],
     ["Brückenhof Crossing", "Brückenhof Surroundings", "Heinrich-Plett-Straße", "Hallenbad Süd"]),
    ("KS-047", 2, "Niederzwehren", "Niederzwehren Nordwest / Korbacher Straße",
     3600, 4400, -4300, -3450, [4100, -3875],
     ["Korbacher Straße Universität", "Am Kranichholz", "Am Rosengarten", "Westliche Ernteweg"]),
    ("KS-048", 2, "Niederzwehren", "Niederzwehren Zentrum / Märchenviertel",
     4400, 5400, -3700, -3050, [4760, -3380],
     ["Niederzwehren Center", "Niederzwehren South B3", "Dennhäuser Straße", "Märchenviertel", "Brüder-Grimm-Straße"]),
    ("KS-049", 2, "Oberzwehren", "Oberzwehren West / Zentrum & Tram Hub",
     2950, 3550, -2850, -1650, [3270, -2350],
     ["Oberzwehren Tram Hub", "Oberzwehren Mitte", "Altenbaunaer Straße", "Thomaskirche", "Hügelweg"]),
    ("KS-050", 2, "Oberzwehren", "Oberzwehren Ost / Keilsberg",
     3550, 4450, -2850, -2150, [3920, -2650],
     ["Oberzwehren East Keilsberg", "Bahnhof Oberzwehren", "Simmedenweg", "An den Rehäckern", "Bereitschaftspolizei"]),
    ("KS-051", 2, "Oberzwehren", "Mattenberg / Kronenacker",
     1800, 2950, -2500, -1650, [2500, -2150],
     ["Mattenberg Tram 3", "Kronenacker", "Mattenberg Siedlung", "Waldmannstraße", "Unter dem Riedweg"]),
    ("KS-052", 2, "Wesertor", "Wesertor / Josephplatz",
     7450, 7900, -8060, -7480, [7600, -7815],
     ["Wesertor", "Josephplatz", "Schillerstraße", "Fuldatalstraße"]),
    ("KS-053", 2, "Nord-Holland", "Universität Nord / Nord-Holland",
     6700, 7450, -8600, -8060, [7075, -8330],
     ["North Uni Holländischer Platz", "Möncheberg", "Universität Nord Campus"]),
    ("KS-054", 2, "Fasanenhof", "Klinikum Möncheberg / Fasanenhof Süd",
     7450, 8350, -8600, -8060, [7750, -8330],
     ["Klinikum Kassel Möncheberg", "Fasanenhof South", "Mönchebergstraße East"]),
    ("KS-055", 2, "Nord-Holland", "Nord-Holland / Schillerstraße",
     6000, 6700, -8400, -7480, [6350, -7940],
     ["Nord-Holland Center", "Schillerstraße", "Holländische Straße", "Schillerviertel North"]),
    ("KS-056", 2, "Rothenditmold", "Rothenditmold / Henschel & St. Joseph",
     5200, 5800, -8700, -7900, [5500, -8300],
     ["Rothenditmold Henschel", "St. Joseph Kirche", "Henschelstraße", "Wolfhager Straße East"]),
    ("KS-057", 2, "Rothenditmold", "Rothenditmold West / Wolfhager Straße",
     4400, 5200, -8600, -7900, [4805, -8210],
     ["North Rothenditmold Wolfhager", "Wolfhager Straße", "Rothenditmold West"]),
    ("KS-058", 2, "Nord-Holland", "Nord-Holland Nord / Holländische Straße",
     5800, 6700, -9400, -8400, [6250, -8900],
     ["Nord-Holländische Vellmar", "Holländische Straße", "Nord-Holland North"]),
    ("KS-059", 2, "Nord-Holland", "Nordstadt / Nordstadt-Höfe",
     6700, 7500, -9350, -8600, [7050, -8975],
     ["North Nordstadt Höfe", "Nordstadt", "Holländische Straße South"]),
    ("KS-060", 2, "Fasanenhof", "Fasanenhof / Erlöserkirche",
     7500, 8350, -9350, -8600, [7800, -8955],
     ["Fasanenhof Erlöserkirche", "Fasanenhof Center", "Bossental"]),
    ("KS-061", 2, "Süsterfeld-Helleböhn", "Süsterfeld / documenta urbana",
     2200, 3600, -5650, -4300, [3000, -4900],
     ["Süsterfeld-Helleböhn", "documenta urbana", "Heiligenbergstraße", "Helleböhn"]),
    ("KS-062", 2, "Bad Wilhelmshöhe", "Wahlershausen / Bad Wilhelmshöhe Süd",
     1900, 3350, -6480, -5650, [2600, -6060],
     ["Wahlershausen", "Bad Wilhelmshöhe South", "Marbachshöhe", "Flüsseviertel"]),
    ("KS-063", 2, "Kirchditmold", "Kirchditmold / Tram 4 & Zentrum",
     2400, 3350, -8250, -7100, [2950, -7750],
     ["Kirchditmold Tram 4", "Kirchditmold Center", "Wahlershäuser Straße"]),
    ("KS-064", 2, "Kirchditmold", "Kirchditmold Ost / Rothenditmold Süd",
     3350, 3850, -8250, -6950, [3600, -7600],
     ["Kirchditmold East", "Rothenditmold South", "Daspel Border"]),
    ("KS-065", 2, "Kirchditmold", "Kirchditmold West / Wahlershausen Nord",
     1500, 2400, -8250, -7100, [1950, -7675],
     ["Kirchditmold West", "Wahlershausen North", "Kaffeemühle Direction"]),

    # ===================== TIER 3: OUTER URBAN, INDUSTRIAL, PARKS & VILLAGES (35) =====================
    ("KS-066", 3, "Bad Wilhelmshöhe", "Mulang / Druseltal Nord",
     400, 1900, -6400, -5650, [1150, -6025],
     ["Mulang", "Dorf Mulang", "Druseltal North", "Bad Wilhelmshöhe South Edge"]),
    ("KS-067", 3, "Bad Wilhelmshöhe", "Habichtswald / Dörnberg Foothills",
     -820, 400, -6400, -4300, [-210, -5350],
     ["Habichtswald Forest Edge", "Apolloberg", "Dörnberg Direction", "Bergpark South Forest"]),
    ("KS-068", 3, "Brasselsberg", "Brasselsberg Druseltal",
     400, 2200, -5650, -4350, [1200, -5000],
     ["Brasselsberg Druseltal", "Alte Drusel", "Neue Drusel", "Druselbach Valley"]),
    ("KS-069", 3, "Brasselsberg", "Brasselsberg Dorf & Emmauskirche",
     400, 2200, -4350, -3500, [1300, -3925],
     ["Brasselsberg", "Emmauskirche", "Bilsteiner Born", "Sandbuschweg", "Kaffeemühle"]),
    ("KS-070", 3, "Nordshausen", "Nordshausen / Klosterkirche",
     400, 2600, -3500, -2500, [1500, -3000],
     ["Nordshausen Klosterkirche", "Nordshausen", "Nordshausen Linde", "Bühlchenweg"]),
    ("KS-071", 3, "Harleshausen", "Harleshausen / Erlöserkirche",
     1500, 3600, -9050, -8250, [2550, -8650],
     ["Harleshausen Erlöserkirche", "Harleshausen Center", "Zentgrafenstraße"]),
    ("KS-072", 3, "Harleshausen", "Harleshausen Nord / Höfe & Jungfernkopf West",
     1500, 3600, -9550, -9050, [2550, -9300],
     ["North Harleshausen Höfe", "Harleshausen West Jungfernkopf", "Rhönstraße", "Dörnbergstraße"]),
    ("KS-073", 3, "Jungfernkopf", "Jungfernkopf / Zentrum & Rothenberg",
     3600, 5200, -10100, -8600, [4100, -9550],
     ["Jungfernkopf Center", "Philippinenhof-Jungfernkopf", "Rothenberg", "Drei Brücken"]),
    ("KS-074", 3, "Jungfernkopf", "Jungfernkopf Nord / Am Kirschrain",
     2600, 4200, -10700, -10100, [3400, -10400],
     ["Am Kirschrain", "Goldsternweg", "Fingerhutweg", "Erlenloch"]),
    ("KS-075", 3, "Philippinenhof-Warteberg", "Philippinenhof West / Berliner Straße",
     4200, 5700, -10700, -10100, [4950, -10400],
     ["Berliner Straße", "Staufenbergstraße", "Philippinenhof West"]),
    ("KS-076", 3, "Philippinenhof-Warteberg", "Philippinenhof-Warteberg / Warteberg",
     5800, 7400, -10850, -9400, [6550, -10125],
     ["Philippinenhof-Warteberg", "Warteberg", "Alt Philippinenhof", "Udenhäuser Straße", "Schwedenweg"]),
    ("KS-077", 3, "Jungfernkopf", "Jungfernkopf Ost / Rothenberg South",
     5200, 5800, -10100, -9400, [5500, -9750],
     ["Rothenberg South", "Jungfernkopf East", "Steinäcker"]),
    ("KS-078", 3, "Fasanenhof", "Fasanenhof Nord / Ihringshausen Edge",
     7400, 8350, -10050, -9350, [7900, -9700],
     ["Fasanenhof Ihringshausen", "Ihringshausen Edge", "Fasanenhof North"]),
    ("KS-079", 3, "Wolfsanger-Hasenhecke", "Wolfsanger / Fulda & Ortskern",
     8350, 10400, -9100, -8000, [9375, -8550],
     ["Wolfsanger Fulda", "Wolfsanger Center", "Fuldatalstraße South"]),
    ("KS-080", 3, "Wolfsanger-Hasenhecke", "Wolfsanger-Hasenhecke / Hasenhecke",
     8350, 10400, -10200, -9100, [9375, -9650],
     ["Wolfsanger-Hasenhecke", "Hasenhecke", "Wolfsanger North"]),
    ("KS-081", 3, "Nord-Holland", "Nordstadt West / Wolfhager Straße Süd",
     5100, 6000, -7900, -7480, [5550, -7690],
     ["Wolfhager Straße South", "Nordstadt West", "Ysenburgstraße"]),
    ("KS-082", 3, "Waldau", "Waldau Gewerbe / GVZ & IKEA",
     7800, 9100, -3600, -2200, [8450, -2900],
     ["GVZ Kassel", "IKEA Kassel", "Dieselstraße", "Heinrich-Hertz-Straße", "Auf dem Kampe"]),
    ("KS-083", 3, "Niederzwehren", "Industriepark West / Kraftwerk & Neue Mühle",
     5400, 6800, -3500, -2350, [6150, -3025],
     ["Kraftwerk Kassel", "Neue Mühle", "Werner-Heisenberg-Straße", "Bildungszentrum", "Udet-Haus"]),
    ("KS-084", 3, "Niederzwehren", "Industriepark Ost / Linde & Briefpostzentrum",
     6800, 7800, -3500, -2400, [7350, -2975],
     ["Linde Kühlhaus", "Elektro-Bergmann", "Briefpostzentrum", "Otto-Hahn-Straße"]),
    ("KS-085", 3, "Niederzwehren", "Niederzwehren Ost / Gleisachse",
     4450, 5400, -3050, -2350, [4925, -2700],
     ["Niederzwehren East", "Feldlager", "Rail Freight Axis", "Unternehmenspark South"]),
    ("KS-086", 3, "Oberzwehren", "Oberzwehren Gewerbe Süd / Hügelweg",
     3550, 4450, -2150, -1650, [4000, -1900],
     ["Oberzwehren Gewerbe", "Am Goldbach", "Wintertalstraße"]),
    ("KS-087", 3, "Oberzwehren", "Oberzwehren Süd / Hannoversche Straße",
     4450, 5800, -2350, -1650, [5125, -2000],
     ["Hannoversche Straße", "Potsdamer Straße", "Stuttgarter Straße", "Gewerbe Oberzwehren Süd"]),
    ("KS-088", 3, "Bettenhausen", "Bettenhausen Ost / Gartenstadt Eichwald",
     9600, 11100, -6700, -5300, [10150, -6000],
     ["Gartenstadt Eichwald", "Dahlheimer Weg", "Welleroder Straße", "Eichwald"]),
    ("KS-089", 3, "Forstfeld", "Forstfeld / Lindenberg & Fuldaauen",
     9100, 10800, -5300, -3650, [9950, -4475],
     ["Eastbank Forstfeld Lindenberg", "Forstfeld Lindenberg", "Wahlebach-Siedlung", "Steinbruchweg"]),
    ("KS-090", 3, "Harleshausen", "Habichtswald Ost / Dörnberg Foothills",
     200, 1500, -8250, -7100, [850, -7675],
     ["Habichtswald East Forest Edge", "Daspel", "Dörnberg Foothills"]),
    ("KS-091", 3, "Harleshausen", "Harleshausen West / Daspel",
     200, 1500, -9350, -8250, [850, -8800],
     ["Harleshausen West", "Daspel", "Habichtswald East Fringe"]),
    ("KS-092", 3, "Harleshausen", "Daspel / Ahnatal Forest Edge",
     -820, 1500, -10700, -9350, [340, -10025],
     ["Daspel North", "Ahnatal Forest Edge", "Roter Pfahl"]),
    ("KS-093", 3, "Bad Wilhelmshöhe", "Bergpark / Habichtswald West Forest Edge",
     -820, 200, -9350, -7350, [-310, -8350],
     ["Bergpark West Outer Forest", "Habichtswald Tram Edge", "Silberborn Approach"]),
    ("KS-094", 3, "Jungfernkopf", "Jungfernkopf West / Erlenloch",
     1500, 2600, -10700, -9550, [2050, -10125],
     ["Jungfernkopf West", "Erlenloch", "Am Kirschrain West"]),
    ("KS-095", 3, "Philippinenhof-Warteberg", "Warteberg Nord / Rothwesten Edge",
     5800, 7400, -11900, -10850, [6600, -11375],
     ["Warteberg North", "Rothwesten Edge", "Udenhäuser Straße North"]),
    ("KS-096", 3, "Fasanenhof", "Fasanenhof Nord / Ihringshausen Outer",
     7400, 8350, -10850, -10050, [7875, -10450],
     ["Fasanenhof North Outer", "Ihringshausen Approach"]),
    ("KS-097", 3, "Wolfsanger-Hasenhecke", "Wolfsanger Ost / Fulda Valley",
     10400, 11800, -10200, -8800, [11100, -9500],
     ["Wolfsanger East", "Fulda Valley", "Hasenhecke East"]),
    ("KS-098", 3, "Wolfsanger-Hasenhecke", "Wolfsanger Süd / Sandershausen Edge",
     10400, 11800, -8800, -7800, [11100, -8300],
     ["Wolfsanger South", "Sandershausen West Approach", "Fulda Meadow"]),
    ("KS-099", 3, "Bettenhausen", "Bettenhausen Ost / Eichwald Nord",
     9600, 11100, -7150, -6700, [10350, -6925],
     ["Bettenhausen East", "Eichwald North", "Sandershausen South"]),
    ("KS-100", 3, "Waldau", "Waldau Ost / Wahlebach Logistics Strip",
     9100, 9715, -3600, -2200, [9407, -2900],
     ["Waldau East Logistics", "Wahlebach Corridor", "Lohfelden West Boundary"]),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def rect_overlap(a, b):
    """Return overlap area (>0 if overlapping) for [xmin, xmax, zmin, zmax]."""
    ox = min(a[1], b[1]) - max(a[0], b[0])
    oz = min(a[3], b[3]) - max(a[2], b[2])
    if ox > 1e-9 and oz > 1e-9:
        return ox * oz
    return 0.0


def rects_touch(a, b, eps=0.01):
    """True if two rectangles share an edge or corner (0 overlap, within eps)."""
    ox = min(a[1], b[1]) - max(a[0], b[0])
    oz = min(a[3], b[3]) - max(a[2], b[2])
    return (ox >= -eps and oz >= -eps) and (abs(ox) <= eps or abs(oz) <= eps) and ox >= -eps and oz >= -eps


def bbox_to_tiles(xmin, xmax, zmin, zmax, tile_size=500):
    """All 500m tile indices (ix, iz) whose cell overlaps bbox with positive area."""
    # Tile ix has world x in [(ix-400)*500, (ix-399)*500)
    ix0 = int(math.floor(xmin / tile_size)) + 400
    ix1 = int(math.floor(xmax / tile_size)) + 400
    iz0 = int(math.floor(zmin / tile_size)) + 400
    iz1 = int(math.floor(zmax / tile_size)) + 400
    if xmax % tile_size == 0 and xmax > xmin:
        ix1 -= 1
    if zmax % tile_size == 0 and zmax > zmin:
        iz1 -= 1
    tiles = []
    for ix in range(ix0, ix1 + 1):
        for iz in range(iz0, iz1 + 1):
            tiles.append([ix, iz])
    return tiles


def extract_boxes(b):
    """All rectangular masks/clearTrees boxes attached to a landmark entry."""
    boxes = []
    if isinstance(b.get("mask"), dict):
        m = b["mask"]
        boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
    if isinstance(b.get("groundMask"), dict):
        m = b["groundMask"]
        boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
    if isinstance(b.get("masks"), list):
        for m in b["masks"]:
            if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
    if isinstance(b.get("clearTrees"), list):
        for m in b["clearTrees"]:
            if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                boxes.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
    return boxes


def scan_existing_kassel_dirs():
    """Map each kassel_* model dir to landmark/place names referenced inside it."""
    dir_refs = {}
    landmark_ids = set()
    for d in sorted(os.listdir(MODELS_DIR)):
        if not d.startswith("kassel_") or d in ("kassel_v400",):
            continue
        p = os.path.join(MODELS_DIR, d)
        if not os.path.isdir(p):
            continue
        ids = set()
        for fn in os.listdir(p):
            if fn.endswith(".py"):
                try:
                    txt = open(os.path.join(p, fn), errors="ignore").read()
                except Exception:
                    continue
                for m in re.findall(r'["\']((?:kassel|baunatal|z\d|bz|zob|uf|theodor|rudolf|vw)_[a-z0-9_]+)["\']', txt):
                    ids.add(m)
            elif fn.endswith(".json"):
                try:
                    with open(os.path.join(p, fn)) as f:
                        j = json.load(f)
                except Exception:
                    continue

                def walk(o):
                    if isinstance(o, dict):
                        if isinstance(o.get("id"), str) and o["id"].startswith(
                            ("kassel_", "baunatal_", "bz_", "zob_", "z1_", "z2_", "z3_", "z4_", "z6_", "z7_")
                        ):
                            ids.add(o["id"])
                        for v in o.values():
                            walk(v)
                    elif isinstance(o, list):
                        for x in o[:400]:
                            walk(x)

                walk(j)
        dir_refs[d] = sorted(ids)
        landmark_ids.update(ids)
    return dir_refs


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Load landmarks.json and identify Baunatal exclusion set
    # ------------------------------------------------------------------
    with open(LANDMARKS_JSON) as f:
        lm = json.load(f)
    buildings = lm["buildings"]

    # Baunatal / Red-Zone exclusion prefixes
    baun_prefixes = (
        "baunatal_", "bz_", "z1_", "z2_", "z3_", "z4_", "z5_", "z6_", "z7_",
        "zob_", "park_", "mz", "uf1_", "uf2_", "uf3_", "theodor_heuss_allee",
        "theodor_", "rudolf_", "vw_werk", "vw_",
    )

    def is_baunatal_id(lid):
        return lid.startswith(baun_prefixes)

    baun_entries = [b for b in buildings if is_baunatal_id(b["id"])]
    kassel_entries = [b for b in buildings if b["id"].startswith("kassel_")]

    # Neighbor towns (non-Kassel, non-Baunatal)
    neighbor_prefixes = (
        "vellmar_", "fuldabrueck_", "lohfelden_", "kaufungen_", "niestetal_",
        "ahnatal_", "habichtswald_", "schauenburg_", "edermuende_", "fuldatal_",
    )

    # Baunatal Red-Zone exclusion bbox + tiles
    REDZONE_BBOX = [-460.0, 1260.0, -820.0, 345.0]
    REDZONE_TILE_BBOX = [-500.0, 1500.0, -1000.0, 500.0]  # tiles ix 399..402, iz 398..400

    # Collect all Baunatal exclusion boxes (masks + clearTrees + anchor points)
    baun_boxes = []
    for b in baun_entries:
        for bx in extract_boxes(b):
            baun_boxes.append((bx, b["id"]))
        # also protect point within 30m radius for anchor-only sea of markers (z1_..mz*)
        ax, az = float(b["x"]), float(b["z"])
        baun_boxes.append(((ax - 30.0, ax + 30.0, az - 30.0, az + 30.0), b["id"]))

    # Neighbor town boxes (excluding far-away obvious ones, check all)
    neighbor_boxes = []
    for b in buildings:
        if b["id"].startswith("kassel_") or is_baunatal_id(b["id"]):
            continue
        if b["id"].startswith(neighbor_prefixes):
            for bx in extract_boxes(b):
                neighbor_boxes.append((bx, b["id"]))

    # ------------------------------------------------------------------
    # 2. Validate sector list count, uniqueness, non-overlap, exclusion
    # ------------------------------------------------------------------
    assert len(SECTORS) == 100, f"Expected 100 sectors, got {len(SECTORS)}"
    ids = [s[0] for s in SECTORS]
    assert ids == [f"KS-{i:03d}" for i in range(1, 101)], "IDs must be KS-001..KS-100 in order"

    tiers = Counter(s[1] for s in SECTORS)
    assert tiers[1] == 25, f"Tier 1 must have 25 sectors, got {tiers[1]}"
    assert tiers[2] == 40, f"Tier 2 must have 40 sectors, got {tiers[2]}"
    assert tiers[3] == 35, f"Tier 3 must have 35 sectors, got {tiers[3]}"

    # Pairwise overlap check
    overlaps = []
    for i in range(len(SECTORS)):
        a = SECTORS[i]
        ra = [a[4], a[5], a[6], a[7]]
        assert ra[0] < ra[1] and ra[2] < ra[3], f"Degenerate bbox for {a[0]}: {ra}"
        for j in range(i + 1, len(SECTORS)):
            b = SECTORS[j]
            rb = [b[4], b[5], b[6], b[7]]
            if rect_overlap(ra, rb) > 0:
                overlaps.append((a[0], b[0], ra, rb))
    if overlaps:
        print("OVERLAPS FOUND:")
        for o in overlaps:
            print(" ", o)
        raise AssertionError(f"{len(overlaps)} pairwise sector overlaps found!")

    # Baunatal exclusion checks
    redzone_hits = []
    tile_hits = []
    baun_hits = []
    neighbor_hits = []
    for s in SECTORS:
        sid = s[0]
        r = [s[4], s[5], s[6], s[7]]
        if rect_overlap(r, REDZONE_BBOX) > 0:
            redzone_hits.append((sid, r))
        if rect_overlap(r, REDZONE_TILE_BBOX) > 0:
            tile_hits.append((sid, r))
        for bx, bid in baun_boxes:
            if rect_overlap(r, list(bx)) > 0:
                baun_hits.append((sid, bid, bx, r))
        for bx, bid in neighbor_boxes:
            if rect_overlap(r, list(bx)) > 0:
                neighbor_hits.append((sid, bid, bx, r))

    if redzone_hits:
        print("REDZONE OVERLAPS:", redzone_hits)
        raise AssertionError("Baunatal Red-Zone overlap!")
    if tile_hits:
        print("REDZONE TILE OVERLAPS:", tile_hits)
        raise AssertionError("Baunatal Red-Zone tile overlap!")
    if baun_hits:
        print("BAUNATAL LANDMARK OVERLAPS (first 20):")
        for h in baun_hits[:20]:
            print(" ", h)
        raise AssertionError(f"{len(baun_hits)} Baunatal landmark mask/dot overlaps!")
    if neighbor_hits:
        print("WARNING: neighbor-town landmark overlaps (first 10):")
        for h in neighbor_hits[:10]:
            print(" ", h)

    # ------------------------------------------------------------------
    # 3. Scan existing model directories & associate
    # ------------------------------------------------------------------
    dir_refs = scan_existing_kassel_dirs()
    lm_by_id = {b["id"]: b for b in buildings}

    def find_model_dirs_for_landmarks(lm_ids):
        found = set()
        for d, refs in dir_refs.items():
            ref_set = set(refs)
            # direct match or prefix match (e.g. kassel_messe_*)
            for lid in lm_ids:
                if lid in ref_set:
                    found.add(d)
                    break
                # match if dir name stem appears in landmark id
                stem = re.sub(r"_v\d+$|_v\d+_.*$", "", d)
                stem = stem.replace("kassel_", "")
                if stem and stem in lid:
                    found.add(d)
                    break
        return sorted(found)

    # ------------------------------------------------------------------
    # 4. Build sector records
    # ------------------------------------------------------------------
    records = []
    sector_boxes = []
    for s in SECTORS:
        sid, tier, district, name, xmin, xmax, zmin, zmax, anchor, features = s
        r = [xmin, xmax, zmin, zmax]
        sector_boxes.append(r)

        # Tiles (500m grid)
        tiles = bbox_to_tiles(xmin, xmax, zmin, zmax)

        # Lat/lon corners
        lat_min, lon_min = wxz_to_ll(xmin, zmin)  # north-west (zmin = north)
        lat_max, lon_max = wxz_to_ll(xmax, zmax)  # south-east (zmax = south)
        if lat_min > lat_max:
            lat_min, lat_max = lat_max, lat_min
        if lon_min > lon_max:
            lon_min, lon_max = lon_max, lon_min
        # Use exact corners for north/south bounds
        lat_nw, lon_nw = wxz_to_ll(xmin, zmin)
        lat_se, lon_se = wxz_to_ll(xmax, zmax)
        lat_sw, lon_sw = wxz_to_ll(xmin, zmax)
        lat_ne, lon_ne = wxz_to_ll(xmax, zmin)
        lats = [lat_nw, lat_se, lat_sw, lat_ne]
        lons = [lon_nw, lon_se, lon_sw, lon_ne]
        bbox_latlon = [
            round(min(lats), 6),
            round(max(lats), 6),
            round(min(lons), 6),
            round(max(lons), 6),
        ]

        # Existing kassel_* landmarks anchored inside sector
        lm_ids = []
        for b in kassel_entries:
            bx, bz = float(b["x"]), float(b["z"])
            if xmin <= bx <= xmax and zmin <= bz <= zmax:
                lm_ids.append(b["id"])
        lm_ids = sorted(lm_ids)

        model_dirs = find_model_dirs_for_landmarks(lm_ids)

        records.append({
            "id": sid,
            "tier": tier,
            "district": district,
            "name": name,
            "bbox_world": [xmin, xmax, zmin, zmax],
            "bbox_latlon": bbox_latlon,
            "anchor_xz": anchor,
            "tiles": tiles,
            "existing_landmark_ids": lm_ids,
            "existing_model_dirs": model_dirs,
            "neighbors": [],
            "target_cycles": 15,
            "priority_rank": 0,  # assigned below
            "key_features": features,
            "_size_m": [xmax - xmin, zmax - zmin],
            "_area_m2": (xmax - xmin) * (zmax - zmin),
        })

    # ------------------------------------------------------------------
    # 5. Compute neighbors (sharing edge or corner)
    # ------------------------------------------------------------------
    for i, rec in enumerate(records):
        ri = sector_boxes[i]
        nbs = []
        for j, rec2 in enumerate(records):
            if i == j:
                continue
            rj = sector_boxes[j]
            ox = min(ri[1], rj[1]) - max(ri[0], rj[0])
            oz = min(ri[3], rj[3]) - max(ri[2], rj[2])
            # sharing edge: one axis touches (abs <= 0.01), other overlaps positively
            edge = (abs(ox) <= 0.01 and oz > 0.01) or (abs(oz) <= 0.01 and ox > 0.01)
            if edge:
                nbs.append(rec2["id"])
        rec["neighbors"] = sorted(nbs)

    # ------------------------------------------------------------------
    # 6. Assign priority ranks:
    #    Tier 1 hero core first (KS-001..025), then Tier 2 by landmark density
    #    & centrality, then Tier 3.
    # ------------------------------------------------------------------
    def rank_key(rec):
        cx = 0.5 * (rec["bbox_world"][0] + rec["bbox_world"][1])
        cz = 0.5 * (rec["bbox_world"][2] + rec["bbox_world"][3])
        # distance to Königsplatz (6700, -7058)
        dist_core = math.hypot(cx - 6700.0, cz - (-7058.0))
        return (rec["tier"], -len(rec["existing_landmark_ids"]), dist_core, rec["id"])

    ordered = sorted(records, key=rank_key)
    for rank, rec in enumerate(ordered, 1):
        rec["priority_rank"] = rank

    # District coverage assertion
    expected_districts = {
        "Mitte", "Vorderer Westen", "Wehlheiden", "Südstadt", "Bad Wilhelmshöhe",
        "Kirchditmold", "Rothenditmold", "Harleshausen", "Jungfernkopf",
        "Nord-Holland", "Wesertor", "Unterneustadt", "Bettenhausen", "Forstfeld",
        "Waldau", "Süsterfeld-Helleböhn", "Brasselsberg", "Niederzwehren",
        "Oberzwehren", "Nordshausen", "Philippinenhof-Warteberg", "Fasanenhof",
        "Wolfsanger-Hasenhecke",
    }
    present_districts = set(r["district"] for r in records)
    missing = expected_districts - present_districts
    assert not missing, f"Missing Kassel Stadtteile: {missing}"

    # Compute total Kassel coverage area & overlap with all 93/92 Kassel landmarks
    total_area_km2 = sum(r["_area_m2"] for r in records) / 1e6
    covered_lm = set()
    for r in records:
        covered_lm.update(r["existing_landmark_ids"])
    kassel_city_lms = [b for b in kassel_entries if b["z"] > -15000]  # exclude Calden Airport outlier
    uncovered_lms = [b["id"] for b in kassel_city_lms if b["id"] not in covered_lm]

    # Compact JSON output (keep _size_m? strip internal underscore keys or keep clean)
    out_records = []
    for r in records:
        out_records.append({
            "id": r["id"],
            "tier": r["tier"],
            "district": r["district"],
            "name": r["name"],
            "bbox_world": r["bbox_world"],
            "bbox_latlon": r["bbox_latlon"],
            "anchor_xz": r["anchor_xz"],
            "tiles": r["tiles"],
            "existing_landmark_ids": r["existing_landmark_ids"],
            "existing_model_dirs": r["existing_model_dirs"],
            "neighbors": r["neighbors"],
            "target_cycles": r["target_cycles"],
            "priority_rank": r["priority_rank"],
            "key_features": r["key_features"],
        })

    payload = {
        "version": "4.0.0",
        "city": "Kassel",
        "region": "Nordhessen – Kassel und Umgebung",
        "coordinate_system": {
            "units": "meters",
            "utm_zone": "32N",
            "origin_easting": 528000,
            "origin_northing": 5678000,
            "formula": "wx = UTM32N_E - 528000; wz = 5678000 - UTM32N_N",
            "tile_size_m": 500,
            "tile_index_formula": "ix = floor(wx/500)+400; iz = floor(wz/500)+400",
            "north_direction": "more negative wz (e.g. Warteberg wz=-10450 is north of Königsplatz wz=-7058)",
        },
        "exclusions": {
            "municipality": "Baunatal",
            "redzone_bbox": REDZONE_BBOX,
            "redzone_tiles": {"ix": [399, 402], "iz": [398, 400], "bbox_world": REDZONE_TILE_BBOX},
            "baunatal_northernmost_mask_edge_z": -1558.2,
            "kassel_southern_boundary_z": {
                "x_1800_4500": -1650.0,
                "x_4500_6600": -1650.0,
                "x_6600_9300": -2200.0,
                "x_9300_11100": -3650.0,
                "x_400_1800": -2500.0,
            },
            "excluded_outlier_landmark": "kassel_calden_airport_ksf (x=-540, z=-18280, Calden municipal area)",
        },
        "summary": {
            "total_sectors": len(out_records),
            "tier_counts": {"1": tiers[1], "2": tiers[2], "3": tiers[3]},
            "districts_covered": len(present_districts),
            "total_area_km2": round(total_area_km2, 3),
            "existing_kassel_landmarks_anchored": len(covered_lm),
            "kassel_city_landmarks_within_box": len(kassel_city_lms),
            "kassel_city_landmarks_uncovered": sorted(uncovered_lms),
            "pairwise_overlaps": 0,
            "baunatal_redzone_overlaps": 0,
            "baunatal_tile_overlaps": 0,
            "baunatal_landmark_mask_overlaps": 0,
            "neighbor_town_mask_overlaps": len(neighbor_hits),
        },
        "sectors": out_records,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    # 7. Write COVERAGE_LEDGER.md
    # ------------------------------------------------------------------
    by_district = defaultdict(list)
    by_tier = defaultdict(list)
    for r in out_records:
        by_district[r["district"]].append(r)
        by_tier[r["tier"]].append(r)

    lines = []
    lines.append("# Kassel 100-Sector Master Coverage Ledger (DriveSim 3.0.0 / kassel_v400)")
    lines.append("")
    lines.append("Generated deterministically by `models/kassel_v400/generate_100_sectors.py`.")
    lines.append("")
    lines.append("## Validation Summary")
    lines.append("")
    lines.append("| Check | Result |")
    lines.append("|---|---|")
    lines.append(f"| Total sectors | **{len(out_records)}** (`KS-001` .. `KS-100`) |")
    lines.append(f"| Tier split | **T1={tiers[1]}** (Hero Core 300–950m), **T2={tiers[2]}** (Dense Urban 350–1450m), **T3={tiers[3]}** (Outer/Industrial/Parks/Villages) |")
    lines.append(f"| Pairwise sector overlaps | **0** |")
    lines.append(f"| Baunatal Red-Zone `[-460..1260, -820..345]` overlaps | **0** |")
    lines.append(f"| Baunatal Red-Zone tiles `ix 399..402, iz 398..400` overlaps | **0** |")
    lines.append(f"| Baunatal landmark masks/dots overlaps (`baunatal_*`, `bz_*`, `z1..z7`, `zob_*`, `park_*`, `mz*`, `uf*`, `vw_werk*`, `theodor_*`, `rudolf_*`) | **0** |")
    lines.append(f"| Neighboring town landmark mask overlaps | **{len(neighbor_hits)}** |")
    lines.append(f"| Kassel Stadtteile covered | **{len(present_districts)} / 23** |")
    lines.append(f"| Total partitioned area | **{total_area_km2:.2f} km²** |")
    lines.append(f"| Existing `kassel_*` landmarks anchored in sectors | **{len(covered_lm)} / {len(kassel_city_lms)}** in-city (+ `kassel_calden_airport_ksf` excluded in Calden) |")
    lines.append("")
    if uncovered_lms:
        lines.append("### Kassel landmarks not anchored inside any sector bbox")
        lines.append("")
        for u in sorted(uncovered_lms):
            b = lm_by_id[u]
            lines.append(f"- `{u}` at `({b['x']}, {b['z']})` (radius {b['radius']}m)")
        lines.append("")

    lines.append("## Exact Baunatal Exclusion Boundary")
    lines.append("")
    lines.append("- **Baunatal Red-Zone bbox**: `x ∈ [-460, 1260]`, `z ∈ [-820, 345]`")
    lines.append("- **Baunatal Red-Zone tiles**: `ix ∈ [399..402]`, `iz ∈ [398..400]` → world `x ∈ [-500, 1500]`, `z ∈ [-1000, 500]`")
    lines.append("- **Northernmost Baunatal landmark mask edge**: `kassel`-side border at `z = -1558.2` (`baunatal_altenbauna_north_corridor` mask `[1341, 1677] × [-1558.2, -1212]`, anchor `(1510, -1355)`)")
    lines.append("- **Northernmost Baunatal transit stops**: `Buchenweg (1308.2, -1619.1)`, `Lindenallee (1551.9, -1608.7)`, `Birkenallee (1724.9, -1567.2)`, `Finkenstraße (-105.3, -1826.6)`, `Am Brand (-123.1, -2479.9)`")
    lines.append("- **Kassel southernmost Mattenberg/Oberzwehren stops**: `Hannoversche Straße (5030.6, -1670.6)`, `Mattenberg Siedlung (2403.2, -1739.4)`, `Im Füllchen (2123.7, -1854.2)`, `Unter dem Riedweg (2510.4, -1909.1)`")
    lines.append("- **Stepped Kassel southern exclusion limit (`zmax`)**:")
    lines.append("  - `x ∈ [1800, 6600]`: `zmax = -1650` (72m north of Altenbauna North mask `-1558.2`; includes `Hannoversche Str -1670.6` and Mattenberg `-1739.4`)")
    lines.append("  - `x ∈ [6600, 9300]`: `zmax = -2200` (avoids Fuldabrück `Daimlerstraße -2046`, `Röthestraße -2177`, Crumbach `-2155`; includes `GVZ -2440` & `Dieselstraße -2311`)")
    lines.append("  - `x ∈ [9300, 11100]`: `zmax = -3650` (avoids Lohfelden `-2875..-2565`; includes Forstfeld/Lindenberg `-3909..-4540`)")
    lines.append("  - `x ∈ [400, 1800]`: `zmax = -2500` (avoids Baunatal `Am Brand -2479.9` / Schauenburg `Elgershausen -2245`; covers Nordshausen `-3110`)")
    lines.append("")
    lines.append("## Summary Table by District")
    lines.append("")
    lines.append("| District (Stadtteil) | Sectors | IDs | Area (km²) | Landmarks |")
    lines.append("|---|---:|---|---:|---:|")
    for dist in sorted(by_district.keys()):
        rs = sorted(by_district[dist], key=lambda r: r["id"])
        area = sum((r["bbox_world"][1] - r["bbox_world"][0]) * (r["bbox_world"][3] - r["bbox_world"][2]) for r in rs) / 1e6
        nlm = sum(len(r["existing_landmark_ids"]) for r in rs)
        ids_str = ", ".join(r["id"] for r in rs)
        lines.append(f"| {dist} | {len(rs)} | {ids_str} | {area:.2f} | {nlm} |")
    lines.append("")
    lines.append("## Summary by Tier")
    lines.append("")
    lines.append("| Tier | Sectors | Avg Cell Size | Min/Max Width | Min/Max Height | Landmarks |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for t in (1, 2, 3):
        rs = by_tier[t]
        ws = [r["bbox_world"][1] - r["bbox_world"][0] for r in rs]
        hs = [r["bbox_world"][3] - r["bbox_world"][2] for r in rs]
        avg_a = sum(w * h for w, h in zip(ws, hs)) / len(rs)
        nlm = sum(len(r["existing_landmark_ids"]) for r in rs)
        lines.append(f"| Tier {t} | {len(rs)} | {avg_a/1e6:.3f} km² | {min(ws):.0f}–{max(ws):.0f} m | {min(hs):.0f}–{max(hs):.0f} m | {nlm} |")
    lines.append("")
    lines.append("## All 100 Sectors (KS-001 .. KS-100)")
    lines.append("")
    lines.append("| ID | Tier | District | Name | World bbox `[xmin,xmax]×[zmin,zmax]` | Center (m) | Size (m) | Tiles | Existing Landmarks | Existing Model Dirs |")
    lines.append("|---|---:|---|---|---|---|---|---:|---|---|")
    for r in out_records:
        x0, x1, z0, z1 = r["bbox_world"]
        w, h = x1 - x0, z1 - z0
        lms = ", ".join(r["existing_landmark_ids"]) if r["existing_landmark_ids"] else "—"
        dirs = ", ".join(r["existing_model_dirs"]) if r["existing_model_dirs"] else "—"
        lines.append(
            f"| {r['id']} | T{r['tier']} | {r['district']} | {r['name']} | `[{x0},{x1}]×[{z0},{z1}]` | "
            f"({r['anchor_xz'][0]:.0f}, {r['anchor_xz'][1]:.0f}) | {w:.0f}×{h:.0f} | "
            f"{len(r['tiles'])} | {lms} | {dirs} |"
        )
    lines.append("")
    lines.append("## Existing Kassel Model Directory Audit (84 dirs in `models/kassel_*`)")
    lines.append("")
    lines.append("| Model Dir | Referenced Landmark IDs |")
    lines.append("|---|---|")
    for d in sorted(dir_refs.keys()):
        refs = [x for x in dir_refs[d] if x.startswith("kassel_") or x.startswith("baunatal_")]
        lines.append(f"| `{d}` | {', '.join(refs[:12]) if refs else '—'} |")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # ------------------------------------------------------------------
    # 8. Print verification summary
    # ------------------------------------------------------------------
    print("=== KASSEL 100-SECTOR GENERATOR: ALL ASSERTIONS PASSED ===")
    print(f"Total sectors: {len(out_records)} (T1={tiers[1]}, T2={tiers[2]}, T3={tiers[3]})")
    print("Pairwise overlaps: 0")
    print("Baunatal Red-Zone overlaps: 0")
    print("Baunatal Red-Zone tile overlaps: 0")
    print("Baunatal landmark mask overlaps: 0")
    print(f"Neighbor town mask overlaps: {len(neighbor_hits)}")
    print(f"Stadtteile covered: {len(present_districts)}/23")
    print(f"Total area: {total_area_km2:.2f} km²")
    print(f"Kassel in-city landmarks anchored: {len(covered_lm)}/{len(kassel_city_lms)}")
    if uncovered_lms:
        print("Uncovered in-city Kassel landmarks:")
        for u in sorted(uncovered_lms):
            b = lm_by_id[u]
            print(f"  {u}: ({b['x']}, {b['z']}) r={b['radius']}")
    print(f"Wrote: {OUT_JSON}")
    print(f"Wrote: {OUT_MD}")


if __name__ == "__main__":
    main()

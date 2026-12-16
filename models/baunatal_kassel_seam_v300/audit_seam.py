#!/usr/bin/env python3
"""
Audit script for Baunatal-Kassel Seam Corridor (Altenbauna North, A49 Crossing,
Oberzwehren / Mattenberg, Brueckenhof Surroundings, Niederzwehren South / B3).
"""
import glob
import gzip
import json
import math
import os
import struct
from collections import defaultdict, deque
import numpy as np

MAP_DIR = "/home/user/.cache/drivesim-map"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"

with open(os.path.join(MAP_DIR, "map.json"), "r", encoding="utf-8") as f:
    mdata = json.load(f)

print("=== PLACES IN CORRIDOR (x: -1000..6500, z: -5000..1500) ===")
for pl in mdata.get("places", []):
    if -1000 <= pl["x"] <= 6500 and -5000 <= pl["z"] <= 1500:
        print(f"  {pl['name']:28s} ({pl['kind']:12s})  x={pl['x']:6.0f}  z={pl['z']:6.0f}")

print("\n=== STOPS IN CORRIDOR (x: 0..6000, z: -4500..600) ===")
with gzip.open(os.path.join(MAP_DIR, "stops.json.gz"), "rt", encoding="utf-8") as f:
    stops = json.load(f)
if isinstance(stops, dict):
    stops_list = stops.get("stops", list(stops.values()))
else:
    stops_list = stops
for st in stops_list:
    if isinstance(st, dict) and "x" in st and "z" in st:
        if 0 <= st["x"] <= 6000 and -4500 <= st["z"] <= 600:
            name = st.get("name", st.get("n", ""))
            if any(k in name.lower() for k in ["altenbauna", "kasseler", "oberzwehren", "mattenberg", "brückenhof", "brueckenhof", "niederzwehren", "frankfurter", "kronenacker", "korbacher", "park", "keilsberg", "stadtmitte", "leuschner", "baunatal", "am grünen", "dönche", "hellen"]):
                print(f"  {name:36s} x={st['x']:7.1f} z={st['z']:7.1f} kind={st.get('kind', st.get('t', ''))}")

print("\n=== TARGET STREETS IN CORRIDOR ===")
target_names = [
    "kasseler straße", "altenbaunaer straße", "korbacher straße",
    "kronenackerstraße", "mattenbergstraße", "frankfurter straße",
    "brückenhofstraße", "oberzwehrener straße", "am grünen weg",
    "am keilsberg", "leuschnerstraße", "am mattenberg", "baunataler straße",
    "kirchbaunaer straße", "a 49"
]
street_pts = defaultdict(list)
for wf in sorted(glob.glob(os.path.join(MAP_DIR, "w", "*.json.gz"))):
    with gzip.open(wf, "rt", encoding="utf-8") as f:
        d = json.load(f)
    nodes = {nid: nd for nid, nd in d["nodes"]}
    for eid, ed in d["edges"]:
        nm = (ed.get("n") or "").strip()
        ref = (ed.get("r") or "").strip()
        low = nm.lower()
        key = None
        for tn in target_names:
            if tn in low or (tn == "a 49" and "a 49" in ref.lower()):
                key = nm or ref
                break
        if not key:
            continue
        na = nodes.get(ed["a"]); nb = nodes.get(ed["b"])
        if not na or not nb:
            continue
        for nd in (na, nb):
            if -500 <= nd["x"] <= 6500 and -5000 <= nd["z"] <= 1200:
                street_pts[key].append((nd["x"], nd["z"]))

for nm, pts in sorted(street_pts.items()):
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
    print(f"  {nm:30s} n={len(pts):4d}  x=[{min(xs):7.1f}, {max(xs):7.1f}]  z=[{min(zs):7.1f}, {max(zs):7.1f}]")

print("\n=== EXISTING LANDMARKS IN CORRIDOR (x: 0..6000, z: -4500..600) ===")
with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
    lm = json.load(f)
print(f"Total landmarks in landmarks.json: {len(lm['buildings'])}")
in_corr = []
for b in lm["buildings"]:
    x, z = b["x"], b["z"]
    if 0 <= x <= 6000 and -4500 <= z <= 600:
        in_corr.append(b)
for b in sorted(in_corr, key=lambda item: (item["z"], item["x"])):
    n_masks = len(b.get("masks", [])) + (1 if "mask" in b else 0)
    m_desc = ""
    if "mask" in b:
        m = b["mask"]
        m_desc = f"mask=[{m['minX']:.0f}..{m['maxX']:.0f}, {m['minZ']:.0f}..{m['maxZ']:.0f}]"
    elif "masks" in b and b["masks"]:
        xs0 = [m["minX"] for m in b["masks"]]; xs1 = [m["maxX"] for m in b["masks"]]
        zs0 = [m["minZ"] for m in b["masks"]]; zs1 = [m["maxZ"] for m in b["masks"]]
        m_desc = f"masks({len(b['masks'])})=[{min(xs0):.0f}..{max(xs1):.0f}, {min(zs0):.0f}..{max(zs1):.0f}]"
    print(f"  {b['id']:42s} x={x:7.1f} z={z:7.1f} r={b.get('radius',0):5.0f} {m_desc}")

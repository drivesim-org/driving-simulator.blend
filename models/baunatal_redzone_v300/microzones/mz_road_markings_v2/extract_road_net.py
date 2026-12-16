#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract exact Baunatal red-zone road edges (with lane widths, turn:lanes, signals,
roundabouts, and decoded x,y,z polylines) from world chunks 49_49, 49_50, 50_49, 50_50.
Strictly ASCII / English.
"""
import gzip
import json
import math
import os
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(BASE_DIR, "road_net_cache.json")

def decode_q(q):
    x = y = z = 0
    pts = []
    for i in range(0, len(q) - 2, 3):
        x += q[i]; y += q[i+1]; z += q[i+2]
        pts.append([round(x / 100.0, 3), round(y / 100.0, 3), round(z / 100.0, 3)])
    return pts

def main():
    nodes = {}
    edges = {}
    signals = []
    for fn in ("49_49.json.gz", "49_50.json.gz", "50_49.json.gz", "50_50.json.gz"):
        p = "/home/user/.cache/drivesim-map/w/" + fn
        d = json.load(gzip.open(p, "rt"))
        for nid, nd in d["nodes"]:
            nodes[nid] = nd
        for eid, ed in d["edges"]:
            edges[eid] = ed
        for sid, sd in d.get("signals", []):
            signals.append([sid, sd])

    # Keep edges whose polyline or endpoints are in red-zone bbox
    x0, x1, z0, z1 = -470.0, 1275.0, -830.0, 350.0
    out_edges = []
    for eid, ed in edges.items():
        q = ed.get("q", [])
        pts = decode_q(q)
        if not pts:
            na = nodes.get(ed.get("a"), {})
            nb = nodes.get(ed.get("b"), {})
            if na and nb:
                pts = [[na["x"], na["y"], na["z"]], [nb["x"], nb["y"], nb["z"]]]
        if not pts:
            continue
        xs = [p[0] for p in pts]; zs = [p[2] for p in pts]
        if max(xs) < x0 or min(xs) > x1 or max(zs) < z0 or min(zs) > z1:
            continue
        na = nodes.get(ed.get("a"), {})
        nb = nodes.get(ed.get("b"), {})
        out_edges.append({
            "id": int(eid),
            "n": ed.get("n", ""),
            "a": ed.get("a"), "b": ed.get("b"),
            "ca": ed.get("ca", 0.0), "cb": ed.get("cb", 0.0),
            "lf": ed.get("lf", 0), "lb": ed.get("lb", 0),
            "lw": ed.get("lw", 0.0), "w": ed.get("w", 0.0),
            "f": ed.get("f", 0),
            "tf": ed.get("tf", ""), "tb": ed.get("tb", ""),
            "pts": pts,
            "node_a": {"id": ed.get("a"), "arms": len(na.get("arms", [])), "s": na.get("s", 0), "x": na.get("x"), "z": na.get("z")},
            "node_b": {"id": ed.get("b"), "arms": len(nb.get("arms", [])), "s": nb.get("s", 0), "x": nb.get("x"), "z": nb.get("z")},
        })

    out_signals = []
    for sid, sd in signals:
        sx, sz = sd.get("x", 0), sd.get("z", 0)
        if x0 <= sx <= x1 and z0 <= sz <= z1:
            out_signals.append({"id": sid, "x": sx, "z": sz})
    out_signals.sort(key=lambda s: s["id"])

    data = {
        "nodes_count": len(nodes),
        "edges_count": len(out_edges),
        "signals": out_signals,
        "edges": out_edges,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=True)
    print(f"Saved {OUT_JSON}: edges={len(out_edges)} signals={len(out_signals)}")

    arterials = (
        "Friedrich-Ebert-Allee", "Altenritter Straße", "Kirchbaunaer Straße",
        "Heinrich-Nordhoff-Straße", "Theodor-Heuss-Allee", "Rudolf-Diesel-Straße",
        "Schulze-Delitzsch-Straße",
    )
    for nm in arterials:
        es = [e for e in out_edges if e["n"] == nm]
        tf_cnt = sum(1 for e in es if e["tf"] or e["tb"])
        tot_len = sum(e["ca"] + e["cb"] for e in es)
        print(f"\n=== {nm}: edges={len(es)} turnlane_edges={tf_cnt} total_poly_len={tot_len:.0f}m ===")
        for e in es:
            if e["tf"] or e["tb"] or (e["lf"] + e["lb"]) >= 3:
                p0, p1 = e["pts"][0], e["pts"][-1]
                print(f"  e={e['id']} ({p0[0]:.1f},{p0[2]:.1f})->({p1[0]:.1f},{p1[2]:.1f}) lf={e['lf']} lb={e['lb']} lw={e['lw']} w={e['w']} tf={e['tf']!r} tb={e['tb']!r} f={e['f']} arms={e['node_a']['arms']},{e['node_b']['arms']}")

    # Also list roundabout edges (f & 4)
    rbs = [e for e in out_edges if (e["f"] & 4)]
    print(f"\nRoundabout edges (EF_ROUNDABOUT): {len(rbs)}")
    for e in rbs[:25]:
        p0 = e["pts"][0]
        print(f"  e={e['id']} n={e['n']!r} start=({p0[0]:.1f},{p0[2]:.1f}) w={e['w']} lf={e['lf']} lb={e['lb']} f={e['f']}")

if __name__ == "__main__":
    main()

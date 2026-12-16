#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, KVG tram tracks, stops, signs, and house addresses for Wave 5 Kassel City Center:
  1. Friedrichsplatz + Museum Fridericianum + Zwehrenturm + 7000 Eichen
  2. Staatstheater Kassel + Documenta-Halle + Ottoneum
  3. Koenigsplatz Circular KVG Tram Hub + City-Point + Obere Koenigsstrasse
"""
import os
import sys
import json
import math

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_city_center_preview"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)


def main():
    # Tiles covering X=[6300..7050], Z=[-7260..-6540]: ix in (412,413,414), iz in (385,386,387)
    tiles = [(ix, iz) for ix in (412, 413, 414) for iz in (385, 386, 387)]
    samp = ext.TerrainSampler(tiles)
    print(f"[CITY] Loaded {len(samp.tiles)} FSB tiles")

    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, "city_center_terrain_grid.json"), 6300.0, 7040.0, -7260.0, -6540.0, step=2.0)
    d_box = (6340.0, 6980.0, -7220.0, -6560.0)
    bldgs = samp.extract_buildings(*d_box)
    roads, sigs = ext.extract_roads_in_bbox(*d_box)
    rails = ext.extract_rails_in_bbox(*d_box)
    extra = ext.extract_stops_signs_addrs(*d_box)
    extra["signs"].extend(samp.extract_tile_signs(*d_box))
    for b in bldgs:
        best_a = None; best_d = 24.0
        for a in extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d; best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"

    print(f"[CITY] Extracted {len(bldgs)} LoD2 buildings, {len(roads)} roads, {len(rails)} rail segs, {len(sigs)} signals, {len(extra['signs'])} signs, {len(extra['addrs'])} addrs, {len(extra['places'])} stops")
    for p in extra["places"]:
        print(f"  STOP: {p}")
    for i, b in enumerate(sorted(bldgs, key=lambda x: -(x["len"] * x["wid"]))[:36]):
        print(f"  TOP B{i:2d} | {b.get('addr','?'):30s} | ({b['cx']:7.1f},{b['cz']:7.1f}) | {b['len']:5.1f}x{b['wid']:4.1f}m | yaw={math.degrees(b['yaw']):6.1f} | eave={b['eave_h']:4.1f} ridge={b['ridge_h']:3.1f} | ymin={b['ymin']:.1f}")

    with open(os.path.join(OUT_DIR, "city_center_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"buildings": bldgs, "roads": roads, "rails": rails, "signals": sigs, **extra}, f)

    ext.draw_blueprint("Friedrichsplatz, Fridericianum, Staatstheater, Documenta-Halle & Ottoneum",
                       os.path.join(PREV_DIR, "blueprint_friedrichsplatz.png"),
                       6520.0, 6960.0, -6960.0, -6580.0, bldgs, roads, rails, extra, sigs)
    ext.draw_blueprint("Koenigsplatz Circular KVG Tram Hub, City-Point & Obere Koenigsstrasse",
                       os.path.join(PREV_DIR, "blueprint_koenigsplatz.png"),
                       6380.0, 6780.0, -7200.0, -6860.0, bldgs, roads, rails, extra, sigs)


if __name__ == "__main__":
    main()

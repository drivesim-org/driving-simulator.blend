#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, KVG tram tracks, stops, signs, and addresses for:
  1. Kassel Auestadion & KVG Auestadion Tram Hub (wx~5700, wz~-5353)
  2. Nordhessen Arena / Eissporthalle Kassel & Auebad (wx~5855..6045, wz~-5088..-4922)
  3. Schloss Orangerie, Marmorbad & Karlsaue Park (wx~6955, wz~-6441)
"""
import os
import sys
import json
import math

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_auestadion_karlsaue_preview"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)


def extract_zone(tag, tiles, g_box, d_box, blueprints):
    samp = ext.TerrainSampler(tiles)
    print(f"\n[{tag}] Loaded {len(samp.tiles)} FSB tiles")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"{tag}_terrain_grid.json"), *g_box, step=2.0)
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
    print(f"[{tag}] Extracted {len(bldgs)} LoD2 buildings, {len(roads)} roads, {len(rails)} rail segs, {len(sigs)} signals, {len(extra['signs'])} signs, {len(extra['addrs'])} addrs, {len(extra['places'])} stops")
    for p in extra["places"]:
        print(f"  STOP: {p}")
    for i, b in enumerate(sorted(bldgs, key=lambda x: -(x["len"] * x["wid"]))[:26]):
        print(f"  TOP B{i:2d} | {b.get('addr','?'):30s} | ({b['cx']:7.1f},{b['cz']:7.1f}) | {b['len']:5.1f}x{b['wid']:4.1f}m | yaw={math.degrees(b['yaw']):6.1f} | eave={b['eave_h']:4.1f} ridge={b['ridge_h']:3.1f} | ymin={b['ymin']:.1f}")
    with open(os.path.join(OUT_DIR, f"{tag}_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"buildings": bldgs, "roads": roads, "rails": rails, "signals": sigs, **extra}, f)
    for title, fname, bx0, bx1, bz0, bz1 in blueprints:
        ext.draw_blueprint(title, os.path.join(PREV_DIR, fname), bx0, bx1, bz0, bz1, bldgs, roads, rails, extra, sigs)


def main():
    # Zone 1: Auestadion + Eissporthalle + Auebad (tiles 410..412 x 388..390)
    aue_tiles = [(ix, iz) for ix in (410, 411, 412) for iz in (388, 389, 390)]
    extract_zone(
        "auestadion",
        aue_tiles,
        g_box=(5380.0, 6240.0, -5620.0, -4780.0),
        d_box=(5420.0, 6200.0, -5580.0, -4820.0),
        blueprints=[
            ("Auestadion & KVG Tram Hub (Frankfurter Str. / Damaschkestr.)", "blueprint_auestadion.png", 5480.0, 5920.0, -5560.0, -5140.0),
            ("Nordhessen Arena (Eissporthalle) & Auebad & Damaschkestr.", "blueprint_eissporthalle.png", 5600.0, 6160.0, -5220.0, -4820.0),
        ],
    )

    # Zone 2: Schloss Orangerie, Marmorbad & Karlsaue Park (tiles 412..414 x 385..388)
    ora_tiles = [(ix, iz) for ix in (412, 413, 414) for iz in (385, 386, 387, 388)]
    extract_zone(
        "orangerie",
        ora_tiles,
        g_box=(6540.0, 7360.0, -6820.0, -6060.0),
        d_box=(6580.0, 7320.0, -6780.0, -6100.0),
        blueprints=[
            ("Schloss Orangerie, Marmorbad & Karlsaue Bowlinggreen", "blueprint_orangerie.png", 6640.0, 7220.0, -6740.0, -6140.0),
        ],
    )


if __name__ == "__main__":
    main()

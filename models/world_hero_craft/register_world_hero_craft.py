#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomically registers standalone World Hero Craft landmarks in docs/game_assets/landmarks.json
under flock /tmp/drivesim_landmarks.lock.

Registers:
  - kassel_barge_ms_fulda            (Hafen Kassel Fulda river berth, exact wave15 coords)
  - reinhardshagen_weser_ferry_boat  (Weserfaehre Veckerhagen-Hemeln, exact wave37 river coords)

Strictly English/German strings (ZERO Cyrillic).
"""

import os
import json
import fcntl

LM_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_FILE = "/tmp/drivesim_landmarks.lock"

NEW_ENTRIES = [
    {
        "id": "kassel_barge_ms_fulda",
        "name": "MS Fulda Kassel (52 m German Inland River Cargo Barge)",
        "glb": "landmarks/kassel_barge_ms_fulda.glb",
        "x": 8139.985,
        "z": -7289.420,
        "groundAnchor": [8139.985, -7289.420],
        "yOffset": 0.0,
        "yawDeg": 14.0,
        "scale": 1.0,
        "radius": 450.0,
    },
    {
        "id": "reinhardshagen_weser_ferry_boat",
        "name": "Weserfaehre Veckerhagen-Hemeln (29 m Cable Car Ferry)",
        "glb": "landmarks/reinhardshagen_weser_ferry_boat.glb",
        "x": 14122.0,
        "z": -26880.5,
        "groundAnchor": [14122.0, -26880.5],
        "yOffset": 0.0,
        "yawDeg": -24.0,
        "scale": 1.0,
        "radius": 520.0,
    },
]


def register_entries():
    with open(LOCK_FILE, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        with open(LM_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        blds = data["buildings"]
        by_id = {b.get("id"): idx for idx, b in enumerate(blds)}
        for entry in NEW_ENTRIES:
            eid = entry["id"]
            if eid in by_id:
                blds[by_id[eid]] = entry
                print(f"[LANDMARKS] Updated existing entry: {eid}")
            else:
                blds.append(entry)
                print(f"[LANDMARKS] Added new entry: {eid}")
        tmp_path = LM_JSON + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=True)
            f.write("\n")
        os.replace(tmp_path, LM_JSON)
        print(f"[LANDMARKS] Saved cleanly ({len(blds)} total buildings in landmarks.json)")
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    register_entries()

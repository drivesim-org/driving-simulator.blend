#!/usr/bin/env python3
"""
Atomically register `kassel_tuev_hessen_pruefstelle` in
`/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json`
strictly under `flock /tmp/drivesim_landmarks.lock`.
- English/German metadata only (0 Cyrillic).
- 0 groundMask (live public streets Knorrstrasse & Raiffeisenstrasse 100% intact).
- Exact tight per-building masks & clearTrees matching our 6 modeled TUEV campus structures.
"""
import os
import json
import fcntl

LM_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"


def main():
    entry = {
        "id": "kassel_tuev_hessen_pruefstelle",
        "name": "TUEV Hessen Service-Center & Pruefstelle Kassel",
        "glb": "landmarks/kassel_tuev_hessen_pruefstelle.glb",
        "x": 5395.0,
        "z": -4415.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "scale": 1.0,
        "groundAnchor": [5395.0, -4415.0],
        "radius": 520.0,
        "mask": {"minX": 5422.5, "maxX": 5462.5, "minZ": -4501.5, "maxZ": -4464.5},
        "masks": [
            {"minX": 5422.5, "maxX": 5462.5, "minZ": -4501.5, "maxZ": -4464.5},
            {"minX": 5318.5, "maxX": 5373.5, "minZ": -4402.5, "maxZ": -4327.0},
            {"minX": 5366.0, "maxX": 5422.0, "minZ": -4424.0, "maxZ": -4362.5},
        ],
        "clearTrees": [
            {"minX": 5406.0, "maxX": 5472.0, "minZ": -4509.0, "maxZ": -4463.0},
            {"minX": 5318.5, "maxX": 5374.5, "minZ": -4414.0, "maxZ": -4327.0},
            {"minX": 5366.0, "maxX": 5422.5, "minZ": -4424.0, "maxZ": -4362.0},
        ],
    }

    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            with open(LM_PATH, "r", encoding="utf-8") as f:
                lm = json.load(f)
            bldgs = lm["buildings"]
            out = []
            replaced = False
            for b in bldgs:
                if b.get("id") == entry["id"]:
                    if not replaced:
                        out.append(entry)
                        replaced = True
                else:
                    out.append(b)
            if not replaced:
                out.append(entry)
            lm["buildings"] = out
            tmp_p = LM_PATH + ".tmp.tuev_kassel"
            with open(tmp_p, "w", encoding="utf-8") as f:
                json.dump(lm, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp_p, LM_PATH)
            print(f"[MANIFEST] Atomically updated {LM_PATH}: {len(out)} buildings | registered {entry['id']} (radius=520, 0 groundMask)!", flush=True)
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()

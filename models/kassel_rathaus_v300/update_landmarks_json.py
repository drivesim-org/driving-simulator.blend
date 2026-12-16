#!/usr/bin/env python3
"""
Atomically update `/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json`
under `flock /tmp/drivesim_landmarks.lock`:
  1. Register `kassel_rathaus_main` (NO groundMask, tight Rathaus mask + clearTrees)
  2. Register `kassel_rathaus_plaza_junction` (NO groundMask, surgical clearStruct along rails, clearStops, clearTrees)
  3. Register `kassel_rathaus_surroundings` (NO groundMask, exact per-building masks + clearTrees)
  4. Update `kassel_rathaus_brueder_grimm_platz` (REMOVE destructive groundMask, tighten mask to Landesmuseum/Torwache/Grimmwelt)
"""
import os
import json
import fcntl

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
LM_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"

SURR_KEYS = [
    "ok7_corner", "ok9_backfactory", "ok11_euroshop", "ok13_woolworth",
    "ok15_rossmann", "ok17_dm", "ok19_24colours", "ok21_engel_apo", "wilh10_corner",
    "ff9a_assko", "ff9_1010", "ff7_anadolu",
    "ok3_victoria", "ok3_victoria_low", "ok1_tietje",
    "ff14_sw", "ff12_sw", "ff10_sw", "ff8_sw",
    "ok4_eckstein", "ok4_annex", "ok2_hessenland",
    "ok10_telekom", "ok12_footlocker", "ok14_neusehland",
    "wilh27_juwelier", "wilh29_hotel", "okarl13_corner",
]


def main():
    with open(os.path.join(SCRIPT_DIR, "rathaus_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)

    # Exact per-building masks for kassel_rathaus_surroundings
    surr_masks = []
    for k in SURR_KEYS:
        entry = sdata["surroundings"].get(k)
        if not entry:
            continue
        x0, x1, z0, z1 = entry["bbox"]
        surr_masks.append({
            "minX": round(x0 - 0.8, 1),
            "maxX": round(x1 + 0.8, 1),
            "minZ": round(z0 - 0.8, 1),
            "maxZ": round(z1 + 0.8, 1),
        })

    new_entries = {
        "kassel_rathaus_main": {
            "id": "kassel_rathaus_main",
            "glb": "landmarks/kassel_rathaus_main.glb",
            "x": 6337.73,
            "z": -6659.29,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6337.73, -6659.29],
            "radius": 950.0,
            "mask": {"minX": 6278.0, "maxX": 6444.0, "minZ": -6718.0, "maxZ": -6552.0},
            "clearTrees": [
                {"minX": 6280.0, "maxX": 6442.0, "minZ": -6716.0, "maxZ": -6554.0},
            ],
        },
        "kassel_rathaus_plaza_junction": {
            "id": "kassel_rathaus_plaza_junction",
            "glb": "landmarks/kassel_rathaus_plaza_junction.glb",
            "x": 6280.0,
            "z": -6660.0,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6280.0, -6660.0],
            "radius": 900.0,
            "mask": {"minX": 6296.0, "maxX": 6303.0, "minZ": -6655.0, "maxZ": -6648.5},
            "masks": [
                {"minX": 6296.0, "maxX": 6303.0, "minZ": -6655.0, "maxZ": -6648.5},
                {"minX": 6226.0, "maxX": 6231.0, "minZ": -6651.0, "maxZ": -6646.0},
            ],
            "clearStruct": sdata["clear_struct_boxes"],
            "clearStops": [
                {"minX": 6282.0, "maxX": 6362.0, "minZ": -6720.0, "maxZ": -6654.0},
                {"minX": 6184.0, "maxX": 6254.0, "minZ": -6708.0, "maxZ": -6642.0},
            ],
            "clearTrees": [
                {"minX": 6284.0, "maxX": 6364.0, "minZ": -6718.0, "maxZ": -6642.0},
                {"minX": 6186.0, "maxX": 6252.0, "minZ": -6706.0, "maxZ": -6644.0},
            ],
        },
        "kassel_rathaus_surroundings": {
            "id": "kassel_rathaus_surroundings",
            "glb": "landmarks/kassel_rathaus_surroundings.glb",
            "x": 6295.0,
            "z": -6680.0,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6295.0, -6680.0],
            "radius": 900.0,
            "mask": {"minX": 6242.0, "maxX": 6270.0, "minZ": -6616.0, "maxZ": -6588.0},
            "masks": surr_masks,
            "clearTrees": surr_masks,
        },
    }

    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            with open(LM_PATH, "r", encoding="utf-8") as f:
                lm = json.load(f)
            bldgs = lm["buildings"]
            out_bldgs = []
            seen = set()
            for b in bldgs:
                bid = b.get("id")
                if bid == "kassel_rathaus_brueder_grimm_platz":
                    # Remove destructive groundMask and tighten mask/clearTrees cleanly to Landesmuseum/Torwache/GRIMMWELT!
                    b.pop("groundMask", None)
                    b["mask"] = {"minX": 6068.0, "maxX": 6202.0, "minZ": -6594.0, "maxZ": -6288.0}
                    b["masks"] = [
                        {"minX": 6102.0, "maxX": 6190.0, "minZ": -6516.0, "maxZ": -6454.0},
                        {"minX": 6110.0, "maxX": 6142.0, "minZ": -6592.0, "maxZ": -6528.0},
                        {"minX": 6070.0, "maxX": 6155.0, "minZ": -6340.0, "maxZ": -6288.0},
                    ]
                    b["clearTrees"] = [
                        {"minX": 6095.0, "maxX": 6205.0, "minZ": -6594.0, "maxZ": -6460.0},
                        {"minX": 6070.0, "maxX": 6155.0, "minZ": -6340.0, "maxZ": -6290.0},
                    ]
                    out_bldgs.append(b)
                    # Insert our 3 new Rathaus GLBs cleanly right after Brueder-Grimm-Platz!
                    for nk, nv in new_entries.items():
                        out_bldgs.append(nv)
                        seen.add(nk)
                elif bid in new_entries:
                    # Replace existing copy if already present
                    if bid not in seen:
                        out_bldgs.append(new_entries[bid])
                        seen.add(bid)
                else:
                    out_bldgs.append(b)
            for nk, nv in new_entries.items():
                if nk not in seen:
                    out_bldgs.append(nv)
            lm["buildings"] = out_bldgs
            tmp_p = LM_PATH + ".tmp.rathaus"
            with open(tmp_p, "w", encoding="utf-8") as f:
                json.dump(lm, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp_p, LM_PATH)
            print(f"[MANIFEST] Atomically updated {LM_PATH}: {len(out_bldgs)} total buildings | "
                  f"registered 3 new Rathaus GLBs + trimmed kassel_rathaus_brueder_grimm_platz (0 groundMask)!")
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()

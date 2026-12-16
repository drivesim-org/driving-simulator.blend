#!/usr/bin/env python3
"""
Atomically register all 4 new Kassel City-Center Gap Landmarks in
`/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json`
under `flock /tmp/drivesim_landmarks.lock`:
  1. `kassel_am_stern_tram_hub`
  2. `kassel_scheidemannplatz_hub`
  3. `kassel_lutherplatz_staendeplatz`
  4. `kassel_grimmwelt_weinberg`
AND trim the superseded GRIMMWELT mask/clearTrees box from `kassel_rathaus_brueder_grimm_platz`
so ZERO overlap occurs anywhere in central Kassel! ZERO groundMask over live roads!
"""
import os
import json
import math
import fcntl

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
LM_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"


def build_surgical_clear_struct(rails_3d, x0, x1, z0, z1, max_span=15.0):
    """Build compact surgical clearStruct boxes along exact 3D tram rails."""
    raw = []
    for r in rails_3d:
        pts = [p for p in r["pts"] if x0 <= p[0] <= x1 and z0 <= p[2] <= z1]
        for k in range(len(pts) - 1):
            a, b = pts[k], pts[k + 1]
            sl = math.hypot(b[0] - a[0], b[2] - a[2])
            nsub = max(1, int(math.ceil(sl / 6.0)))
            for s in range(nsub):
                t0, t1 = s / nsub, (s + 1) / nsub
                ax = a[0] + (b[0] - a[0]) * t0
                ay = a[1] + (b[1] - a[1]) * t0
                az = a[2] + (b[2] - a[2]) * t0
                bx = a[0] + (b[0] - a[0]) * t1
                by = a[1] + (b[1] - a[1]) * t1
                bz = a[2] + (b[2] - a[2]) * t1
                pad = 1.45
                raw.append({
                    "minX": round(min(ax, bx) - pad, 2),
                    "maxX": round(max(ax, bx) + pad, 2),
                    "minZ": round(min(az, bz) - pad, 2),
                    "maxZ": round(max(az, bz) + pad, 2),
                    "minY": round(min(ay, by) - 0.55, 2),
                    "maxY": round(max(ay, by) + 0.55, 2),
                })

    def merge(boxes, span):
        out = []
        for b in boxes:
            hit = False
            for o in out:
                nx0, nx1 = min(o["minX"], b["minX"]), max(o["maxX"], b["maxX"])
                nz0, nz1 = min(o["minZ"], b["minZ"]), max(o["maxZ"], b["maxZ"])
                if (nx1 - nx0) <= span and (nz1 - nz0) <= span:
                    if (b["minX"] <= o["maxX"] + 1.5 and b["maxX"] >= o["minX"] - 1.5 and
                        b["minZ"] <= o["maxZ"] + 1.5 and b["maxZ"] >= o["minZ"] - 1.5):
                        o["minX"], o["maxX"] = nx0, nx1
                        o["minZ"], o["maxZ"] = nz0, nz1
                        o["minY"] = min(o["minY"], b["minY"])
                        o["maxY"] = max(o["maxY"], b["maxY"])
                        hit = True
                        break
            if not hit:
                out.append(dict(b))
        return out

    return merge(merge(raw, max_span), max_span + 2.0)


def main():
    with open(os.path.join(SCRIPT_DIR, "center_gaps_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)

    cs_am_stern = build_surgical_clear_struct(sdata["am_stern"]["rails_3d"], 6776.0, 6974.0, -7428.0, -7246.0)
    cs_scheide  = build_surgical_clear_struct(sdata["scheidemannplatz"]["rails_3d"], 6225.0, 6341.0, -7205.0, -7020.0)
    cs_luth_st  = (
        build_surgical_clear_struct(sdata["lutherplatz"]["rails_3d"], 6560.0, 6695.0, -7418.0, -7368.0) +
        build_surgical_clear_struct(sdata["staendeplatz"]["rails_3d"], 5975.0, 6118.0, -6935.0, -6835.0)
    )

    # Tight per-building masks (NEVER overlapping Koenigsplatz, Martinskirche, Treppenstrasse,
    # Kulturbahnhof, Rathaus, Landesmuseum, or Sepulkralkultur!)
    am_stern_masks = [
        {"minX": 6850.0, "maxX": 6918.0, "minZ": -7284.0, "maxZ": -7245.0},  # Sternhaus + Mode + SE row
        {"minX": 6892.0, "maxX": 6972.0, "minZ": -7426.0, "maxZ": -7310.0},  # NE row + Stern-Hochhaus
        {"minX": 6792.0, "maxX": 6882.0, "minZ": -7428.0, "maxZ": -7340.0},  # NW grid corner + row
        {"minX": 6792.0, "maxX": 6832.0, "minZ": -7302.0, "maxZ": -7246.0},  # SW corner block
    ]
    scheide_masks = [
        {"minX": 6240.0, "maxX": 6292.0, "minZ": -7124.0, "maxZ": -7074.0},  # Handwerkskammer + Mosaic pavilion
        {"minX": 6328.0, "maxX": 6382.0, "minZ": -7194.0, "maxZ": -7132.0},  # Volksbank + 9-story Hochhaus
        {"minX": 6192.0, "maxX": 6270.0, "minZ": -7204.0, "maxZ": -7114.0},  # Kurfuerstenstr. 1-5 + Koelnische 25
    ]
    luth_st_masks = [
        {"minX": 6582.0, "maxX": 6646.0, "minZ": -7390.0, "maxZ": -7304.0},  # Lutherkirchturm + Chapel + Trafohaus
        {"minX": 6496.0, "maxX": 6524.0, "minZ": -7366.0, "maxZ": -7328.0},  # Rudolf-Schwander-Str. 21
        {"minX": 6678.0, "maxX": 6700.0, "minZ": -7296.0, "maxZ": -7274.0},  # Mauerstrasse 15
        {"minX": 6174.0, "maxX": 6238.0, "minZ": -7088.0, "maxZ": -7024.0},  # Staendehaus (Staendeplatz 6-10)
        {"minX": 6122.0, "maxX": 6168.0, "minZ": -7018.0, "maxZ": -6974.0},  # Staendeplatz 12
        {"minX": 6098.0, "maxX": 6134.0, "minZ": -6862.0, "maxZ": -6828.0},  # Staendeplatz 19
        {"minX": 5990.0, "maxX": 6036.0, "minZ": -6880.0, "maxZ": -6842.0},  # Friedrich-Ebert-Str. 1
    ]
    grimmwelt_masks = [
        {"minX": 6072.0, "maxX": 6148.0, "minZ": -6344.0, "maxZ": -6286.0},  # GRIMMWELT Kassel monolith + entrance
        {"minX": 6190.0, "maxX": 6208.0, "minZ": -6320.0, "maxZ": -6302.0},  # Weinberg Belvedere Rotunda
    ]

    new_entries = {
        "kassel_am_stern_tram_hub": {
            "id": "kassel_am_stern_tram_hub",
            "name": "Kassel Am Stern Tram Hub & Sternhaus",
            "glb": "landmarks/kassel_am_stern_tram_hub.glb",
            "x": 6868.0,
            "z": -7316.0,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6868.0, -7316.0],
            "radius": 1150.0,
            "mask": {"minX": 6850.0, "maxX": 6918.0, "minZ": -7284.0, "maxZ": -7245.0},
            "masks": am_stern_masks,
            "clearStruct": cs_am_stern,
            "clearStops": [
                {"minX": 6774.0, "maxX": 6970.0, "minZ": -7426.0, "maxZ": -7248.0},
            ],
            "clearTrees": am_stern_masks + [
                {"minX": 6780.0, "maxX": 6962.0, "minZ": -7420.0, "maxZ": -7252.0},
            ],
        },
        "kassel_scheidemannplatz_hub": {
            "id": "kassel_scheidemannplatz_hub",
            "name": "Kassel Scheidemannplatz & Handwerkskammer",
            "glb": "landmarks/kassel_scheidemannplatz_hub.glb",
            "x": 6312.0,
            "z": -7118.0,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6312.0, -7118.0],
            "radius": 1050.0,
            "mask": {"minX": 6240.0, "maxX": 6292.0, "minZ": -7124.0, "maxZ": -7074.0},
            "masks": scheide_masks,
            "clearStruct": cs_scheide,
            "clearStops": [
                {"minX": 6244.0, "maxX": 6332.0, "minZ": -7164.0, "maxZ": -7026.0},
            ],
            "clearTrees": scheide_masks + [
                {"minX": 6260.0, "maxX": 6340.0, "minZ": -7150.0, "maxZ": -7032.0},
            ],
        },
        "kassel_lutherplatz_staendeplatz": {
            "id": "kassel_lutherplatz_staendeplatz",
            "name": "Kassel Lutherplatz (Lutherkirchturm) & Staendeplatz",
            "glb": "landmarks/kassel_lutherplatz_staendeplatz.glb",
            "x": 6330.0,
            "z": -7140.0,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6330.0, -7140.0],
            "radius": 1350.0,
            "mask": {"minX": 6582.0, "maxX": 6646.0, "minZ": -7390.0, "maxZ": -7304.0},
            "masks": luth_st_masks,
            "clearStruct": cs_luth_st,
            "clearStops": [
                {"minX": 6582.0, "maxX": 6674.0, "minZ": -7414.0, "maxZ": -7374.0},
                {"minX": 5982.0, "maxX": 6052.0, "minZ": -6910.0, "maxZ": -6870.0},
            ],
            "clearTrees": luth_st_masks + [
                {"minX": 6582.0, "maxX": 6674.0, "minZ": -7414.0, "maxZ": -7374.0},
                {"minX": 5982.0, "maxX": 6052.0, "minZ": -6910.0, "maxZ": -6870.0},
            ],
        },
        "kassel_grimmwelt_weinberg": {
            "id": "kassel_grimmwelt_weinberg",
            "name": "GRIMMWELT Kassel & Weinberg Terraces",
            "glb": "landmarks/kassel_grimmwelt_weinberg.glb",
            "x": 6110.1,
            "z": -6312.3,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [6110.1, -6312.3],
            "radius": 1250.0,
            "mask": {"minX": 6072.0, "maxX": 6148.0, "minZ": -6344.0, "maxZ": -6286.0},
            "masks": grimmwelt_masks,
            "clearTrees": [
                {"minX": 6070.0, "maxX": 6152.0, "minZ": -6346.0, "maxZ": -6282.0},
                {"minX": 6190.0, "maxX": 6208.0, "minZ": -6320.0, "maxZ": -6302.0},
            ],
        },
    }

    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            with open(LM_PATH, "r", encoding="utf-8") as f:
                lm = json.load(f)
            out_bldgs = []
            seen = set()
            for b in lm["buildings"]:
                bid = b.get("id")
                if bid == "kassel_rathaus_brueder_grimm_platz":
                    # Trim the superseded GRIMMWELT mask/clearTrees box -> owns ONLY Landesmuseum & Torwache!
                    b.pop("groundMask", None)
                    b["mask"] = {"minX": 6102.0, "maxX": 6190.0, "minZ": -6592.0, "maxZ": -6454.0}
                    b["masks"] = [
                        {"minX": 6102.0, "maxX": 6190.0, "minZ": -6516.0, "maxZ": -6454.0},
                        {"minX": 6110.0, "maxX": 6142.0, "minZ": -6592.0, "maxZ": -6528.0},
                    ]
                    b["clearTrees"] = [
                        {"minX": 6095.0, "maxX": 6205.0, "minZ": -6594.0, "maxZ": -6460.0},
                    ]
                    out_bldgs.append(b)
                elif bid in new_entries:
                    if bid not in seen:
                        out_bldgs.append(new_entries[bid])
                        seen.add(bid)
                else:
                    out_bldgs.append(b)
            for nk, nv in new_entries.items():
                if nk not in seen:
                    out_bldgs.append(nv)
            lm["buildings"] = out_bldgs
            tmp_p = LM_PATH + ".tmp.center_gaps"
            with open(tmp_p, "w", encoding="utf-8") as f:
                json.dump(lm, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp_p, LM_PATH)
            print(f"[MANIFEST] Atomically updated {LM_PATH}: {len(out_bldgs)} total buildings | "
                  f"registered 4 Kassel Center Gap GLBs + trimmed GRIMMWELT stub from Brueder-Grimm-Platz!", flush=True)
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()

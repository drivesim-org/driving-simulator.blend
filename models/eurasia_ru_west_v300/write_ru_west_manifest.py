#!/usr/bin/env python3
"""
Generate `/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_west_landmarks.json`
with exact pan-Eurasian `lcc_eurasia` world coordinates (exact parity with tools/germany/projection.mjs).

ZERO literal Cyrillic characters (strict EN/DE compliance).
"""
import json
import math
import os

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)
WGS84_E = math.sqrt(WGS84_E2)

PHI1 = math.radians(47.0)
PHI2 = math.radians(60.0)
PHI0 = math.radians(51.2535)
LAM0 = math.radians(9.4000)


def _m_of(phi):
    s = math.sin(phi)
    return math.cos(phi) / math.sqrt(1.0 - WGS84_E2 * s * s)


def _t_of(phi):
    es = WGS84_E * math.sin(phi)
    return math.tan(math.pi * 0.25 - phi * 0.5) / (((1.0 - es) / (1.0 + es)) ** (WGS84_E * 0.5))


_M1, _M2 = _m_of(PHI1), _m_of(PHI2)
_T1, _T2, _T0 = _t_of(PHI1), _t_of(PHI2), _t_of(PHI0)
_N = (math.log(_M1) - math.log(_M2)) / (math.log(_T1) - math.log(_T2))
_F = _M1 / (_N * (_T1 ** _N))
_RHO0 = WGS84_A * _F * (_T0 ** _N)


def lcc_eurasia_latlon_to_world(lat_deg: float, lon_deg: float):
    phi = math.radians(lat_deg)
    dlam = math.radians(lon_deg) - LAM0
    while dlam > math.pi:
        dlam -= 2.0 * math.pi
    while dlam < -math.pi:
        dlam += 2.0 * math.pi
    rho = WGS84_A * _F * (_t_of(phi) ** _N)
    theta = _N * dlam
    x = rho * math.sin(theta)
    north = _RHO0 - rho * math.cos(theta)
    return round(x, 2), round(-north, 2)


def main():
    out_path = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_west_landmarks.json"
    glb_dir = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_west"

    entries = [
        {
            "id": "ru_moscow_city_kutuzovsky_hub",
            "name": "Moscow-City Skyscrapers, Bagration Bridge & Kutuzovsky Prospekt Hub",
            "city": "Moscow",
            "country": "RU",
            "shard": "world-ru-west",
            "lat": 55.7478,
            "lon": 37.5416,
            "glb": "landmarks_eurasia/ru_west/ru_moscow_city_kutuzovsky_hub.glb",
            "yawDeg": 24.0,
            "scale": 1.0,
            "radius": 2400.0,
            "maskHalfX": 108.0,
            "maskHalfZ": 135.0,
        },
        {
            "id": "ru_moscow_kremlin_embankment",
            "name": "Moscow Kremlin, Spasskaya Tower, Saint Basil Cathedral & Bolshoy Moskvoretsky Bridge",
            "city": "Moscow",
            "country": "RU",
            "shard": "world-ru-west",
            "lat": 55.7512,
            "lon": 37.6226,
            "glb": "landmarks_eurasia/ru_west/ru_moscow_kremlin_embankment.glb",
            "yawDeg": 12.0,
            "scale": 1.0,
            "radius": 1800.0,
            "maskHalfX": 105.0,
            "maskHalfZ": 98.0,
        },
        {
            "id": "ru_kazan_kremlin_millennium_bridge",
            "name": "Kazan Kremlin, Kul Sharif Mosque, Suyumbike Leaning Tower & Millennium Bridge",
            "city": "Kazan",
            "country": "RU",
            "shard": "world-ru-west",
            "lat": 55.8004,
            "lon": 49.1192,
            "glb": "landmarks_eurasia/ru_west/ru_kazan_kremlin_millennium_bridge.glb",
            "yawDeg": -15.0,
            "scale": 1.0,
            "radius": 2000.0,
            "maskHalfX": 115.0,
            "maskHalfZ": 105.0,
        },
    ]

    buildings = []
    for e in entries:
        wx, wz = lcc_eurasia_latlon_to_world(e["lat"], e["lon"])
        glb_abs = os.path.join(glb_dir, os.path.basename(e["glb"]))
        size_kb = round(os.path.getsize(glb_abs) / 1024.0, 1) if os.path.exists(glb_abs) else 0.0
        buildings.append({
            "id": e["id"],
            "name": e["name"],
            "city": e["city"],
            "country": e["country"],
            "shard": e["shard"],
            "lat": e["lat"],
            "lon": e["lon"],
            "glb": e["glb"],
            "sizeKB": size_kb,
            "x": wx,
            "z": wz,
            "yOffset": 0.0,
            "yawDeg": e["yawDeg"],
            "scale": e["scale"],
            "radius": e["radius"],
            "mask": {
                "minX": round(wx - e["maskHalfX"], 2),
                "maxX": round(wx + e["maskHalfX"], 2),
                "minZ": round(wz - e["maskHalfZ"], 2),
                "maxZ": round(wz + e["maskHalfZ"], 2),
            },
        })

    manifest = {
        "version": 2,
        "projection": "lcc_eurasia",
        "shard": "world-ru-west",
        "country": "RU",
        "region": "european_russia_smolensk_moscow_nizhny_kazan",
        "buildings": buildings,
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"[MANIFEST] Wrote {out_path} ({len(buildings)} European Russia landmarks)")
    for b in buildings:
        print(f"  - {b['id']:38s} @ lcc_eurasia ({b['x']:.1f}, {b['z']:.1f})  {b['sizeKB']} KB")


if __name__ == "__main__":
    main()

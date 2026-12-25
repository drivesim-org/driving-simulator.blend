#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Build `game_assets/manifest.json` and paired alias LOD files by inspecting all
exported GLB 2.0 binaries directly (no Blender dependency required).
"""
import json
import os
import shutil
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO, "docs", "game_assets")

ASSETS = [
    ("passat3bg", "vw_passat_b5_gp_3bg/VW_Passat_B5_GP_3BG_19TDI_Highline.blend", "car"),
    ("passat3b", "vw_passat_b5_3b/VW_Passat_B5_3B_1998_19TDI.blend", "car"),
    ("golf4v", "vw_golf_iv_variant_1j5/VW_Golf_IV_Variant_1999_19TDI.blend", "car"),
    ("bora", "vw_bora_1j2/VW_Bora_1J2_1999_19TDI.blend", "car"),
    ("polo3", "vw_polo_iii_6n2/VW_Polo_III_6N2_2000_14TDI.blend", "car"),
    ("lupo", "vw_lupo_6x/VW_Lupo_6X_1998_14TDI.blend", "car"),
    ("t4", "vw_t4_1995/VW_T4_1995_Multivan_25TDI.blend", "car"),
    ("sharan", "vw_sharan_7m/VW_Sharan_I_7M_1997_19TDI.blend", "car"),
    ("a3", "audi_a3_8l/Audi_A3_8L_1999_19TDI.blend", "car"),
    ("a4avant", "audi_a4_b5_avant/Audi_A4_B5_Avant_1999_19TDI.blend", "car"),
    ("e39t", "bmw_e39_touring/BMW_E39_Touring_2000_530d.blend", "car"),
    ("e38", "bmw_e38/BMW_E38_1998_740i.blend", "car"),
    ("w202", "mb_w202/MB_W202_1997_C220CDI.blend", "car"),
    ("w210", "mb_w210/MB_W210_1999_E270CDI.blend", "car"),
    ("w140", "mb_w140/MB_W140_1998_S500.blend", "car"),
    ("astragc", "opel_astra_g_caravan/Opel_Astra_G_Caravan_1998_20DTI.blend", "car"),
    ("zafira", "opel_zafira_a/Opel_Zafira_A_1999_20DTI.blend", "car"),
    ("vectrab", "opel_vectra_b/Opel_Vectra_B_1999_20DTI.blend", "car"),
    ("corsab", "opel_corsa_b/Opel_Corsa_B_1997_15TD.blend", "car"),
    ("omegab", "opel_omega_b/Opel_Omega_B_1999_25V6.blend", "car"),
    ("em_police_passat_3bg", "em_police_passat_3bg/export/em_police_passat_3bg.glb", "emergency"),
    ("em_doctor_nef", "em_doctor_nef/export/em_doctor_nef.glb", "emergency"),
    ("em_ambulance_rtw", "em_ambulance_rtw/export/em_ambulance_rtw.glb", "emergency"),
    ("em_fire_hlf", "em_fire_hlf/export/em_fire_hlf.glb", "emergency"),
    ("semi_tractor", "mb_actros_mp1/MB_Actros_MP1_1996_1843.blend", "fleet"),
    ("box_truck_7t5", "mb_actros_box_trucks/export/box_truck_7t5.glb", "fleet"),
    ("box_truck_12t", "mb_actros_box_trucks/export/box_truck_12t.glb", "fleet"),
    ("box_truck_26t", "mb_actros_box_trucks/export/box_truck_26t.glb", "fleet"),
    ("car_trailer", "generic_trailers/export/car_trailer.glb", "fleet"),
    ("drawbar_trailer", "generic_trailers/export/drawbar_trailer.glb", "fleet"),
    ("semi_trailer", "generic_trailers/export/semi_trailer.glb", "fleet"),
    ("bus_citaro", "mb_citaro_o530/MB_Citaro_O530_1998.blend", "fleet"),
    ("bus_setra", "setra_s315nf/Setra_S315NF_1996.blend", "fleet"),
    ("tram_ngt6c", "duewag_ngt6c/DUEWAG_NGT6C_1996_Tram.blend", "fleet"),
    ("tram_n8c", "duewag_n8c/DUEWAG_N8C_1986_Tram.blend", "fleet"),
    ("tram_trailer", "duewag_nb4_trailer/DUEWAG_NB4_1998_Trailer.blend", "fleet"),
    ("motorcycle_650", "generic_motorcycle/Generic_Road_Motorcycle_650.blend", "fleet"),
    ("tractor_fendt", "generic_tractor_trailer/Generic_Tractor_Trailer.blend", "fleet"),
    ("plane_c172", "generic_aircraft/Generic_Light_Aircraft.blend", "fleet"),
    ("forklift_25", "generic_forklift/Generic_Forklift_25t.blend", "fleet"),
    ("mobile_crane", "generic_mobile_crane/Generic_Mobile_Crane_50t.blend", "fleet"),
    ("loader_crane_truck", "generic_cranes_extra/export/loader_crane_truck.glb", "fleet"),
    ("tower_crane", "generic_cranes_extra/export/tower_crane.glb", "fleet"),
    ("mini_excavator", "roadwork_machinery/export/mini_excavator.glb", "fleet"),
    ("road_roller", "roadwork_machinery/export/road_roller.glb", "fleet"),
    ("bauwagen", "roadwork_machinery/export/bauwagen.glb", "fleet"),
    ("pallet_jack", "roadwork_machinery/export/pallet_jack.glb", "fleet"),
    ("human_male_jacket", "humans_european/export/human_male_jacket.glb", "human"),
    ("human_male_casual", "humans_european/export/human_male_casual.glb", "human"),
    ("human_female_coat", "humans_european/export/human_female_coat.glb", "human"),
    ("human_female_dress", "humans_european/export/human_female_dress.glb", "human"),
    ("human_senior_coat", "humans_european/export/human_senior_coat.glb", "human"),
    ("human_child_hoodie", "humans_european/export/human_child_hoodie.glb", "human"),
    ("human_worker_hivis", "humans_european/export/human_worker_hivis.glb", "human"),
    ("umbrella_3d", "humans_european/export/umbrella_3d.glb", "single"),
    ("cutaway_manual", "drivetrain_cutaways/export/cutaway_manual.glb", "single"),
    ("cutaway_auto", "drivetrain_cutaways/export/cutaway_auto.glb", "single"),
]

ALIASES = {
    "golf4": "golf4v",
    "a4": "a4avant",
    "e39": "e39t",
    "astrag": "astragc",
    "omegabc": "omegab",
    "minibus_sprinter": "t4",
}

PIVOT_PREFIXES = (
    "door_", "hood", "trunk", "tailgate", "reardoor", "landinglegs",
    "wheel_", "steeringwheel", "navscreen", "pantograph", "turret",
    "boom", "innerboom", "outerboom", "trolley", "anemometer",
    "outrigger", "jack_", "mast", "forks", "propeller", "flap_",
    "aileron_", "elevator", "rudder", "lightbar", "bluebeacon",
    "stopsign", "pelvis", "torso", "head", "upperarm_", "forearm_",
    "thigh_", "shin_", "foot_", "umbrellapivot", "crankshaft",
    "camshaft", "piston_", "rod_", "glow_", "flywheel", "clutch",
    "pressureplate", "throwout", "inputshaft", "layshaft", "outputshaft",
    "synchro_", "torqueconverter", "planetary_", "drum_", "articulation",
    "tiller", "arm", "bucket",
)


def inspect_glb(path):
    sz = os.path.getsize(path)
    with open(path, "rb") as f:
        hdr = f.read(20)
        if len(hdr) < 20:
            raise ValueError(f"Truncated GLB header: {path}")
        magic, version, total_len, chunk_len, chunk_type = struct.unpack("<IIIII", hdr)
        if magic != 0x46546C67 or version != 2 or chunk_type != 0x4E4F534A:
            raise ValueError(f"Invalid GLB2 header in {path}")
        doc = json.loads(f.read(chunk_len).decode("utf-8"))

    accessors = doc.get("accessors", [])
    meshes = doc.get("meshes", [])
    nodes = doc.get("nodes", [])
    tris = 0
    for m in meshes:
        for prim in m.get("primitives", []):
            mode = prim.get("mode", 4)
            if mode != 4:
                continue
            if "indices" in prim:
                tris += accessors[prim["indices"]].get("count", 0) // 3
            else:
                pos = prim.get("attributes", {}).get("POSITION")
                if pos is not None:
                    tris += accessors[pos].get("count", 0) // 3

    pivots = sorted({
        n.get("name", "")
        for n in nodes
        if n.get("name", "").lower().startswith(PIVOT_PREFIXES)
    })
    return {
        "bytes": sz,
        "meshes": len(meshes),
        "tris": tris,
        "pivots": pivots,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for fn in os.listdir(OUT_DIR):
        if fn.startswith(".part_") and fn.endswith(".json"):
            os.remove(os.path.join(OUT_DIR, fn))

    manifest_assets = {}
    missing = []
    for asset_id, rel_src, category in ASSETS:
        entry = {"id": asset_id, "category": category, "source": rel_src, "lods": {}}
        if category == "single":
            fname = f"{asset_id}.glb"
            p = os.path.join(OUT_DIR, fname)
            if not os.path.exists(p):
                missing.append(fname)
                continue
            meta = inspect_glb(p)
            entry["pivots"] = meta["pivots"]
            entry["lods"]["0"] = {
                "file": fname,
                "bytes": meta["bytes"],
                "meshes": meta["meshes"],
                "tris": meta["tris"],
            }
        else:
            ok_all = True
            for lod_i in (0, 1, 2):
                fname = f"{asset_id}_lod{lod_i}.glb"
                p = os.path.join(OUT_DIR, fname)
                if not os.path.exists(p):
                    missing.append(fname)
                    ok_all = False
                    continue
                meta = inspect_glb(p)
                if lod_i == 0:
                    entry["pivots"] = meta["pivots"]
                entry["lods"][str(lod_i)] = {
                    "file": fname,
                    "bytes": meta["bytes"],
                    "meshes": meta["meshes"],
                    "tris": meta["tris"],
                }
            if not ok_all:
                continue
        manifest_assets[asset_id] = entry

    for alias_id, target_id in ALIASES.items():
        if target_id not in manifest_assets:
            missing.append(f"alias:{alias_id}->{target_id}")
            continue
        entry = json.loads(json.dumps(manifest_assets[target_id]))
        entry["id"] = alias_id
        entry["aliasOf"] = target_id
        for lod_k, lod_info in entry["lods"].items():
            src_f = os.path.join(OUT_DIR, lod_info["file"])
            dst_name = f"{alias_id}_lod{lod_k}.glb"
            dst_f = os.path.join(OUT_DIR, dst_name)
            shutil.copy2(src_f, dst_f)
            lod_info["file"] = dst_name
        manifest_assets[alias_id] = entry

    total_bytes = sum(
        lod["bytes"]
        for item in manifest_assets.values()
        for lod in item["lods"].values()
    )
    lod2_bytes = sum(
        item["lods"]["2"]["bytes"]
        for item in manifest_assets.values()
        if "2" in item["lods"]
    )
    manifest = {
        "version": "2.7.0",
        "assetCount": len(manifest_assets),
        "baseAssetCount": len(ASSETS),
        "aliasCount": len(ALIASES),
        "totalBytes": total_bytes,
        "lod2TotalBytes": lod2_bytes,
        "assets": manifest_assets,
    }
    mpath = os.path.join(OUT_DIR, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(
        f"[MANIFEST] {len(manifest_assets)} assets "
        f"({len(ASSETS)} base + {len(ALIASES)} aliases), "
        f"total={total_bytes / (1024*1024):.1f} MB, "
        f"LOD2 pack={lod2_bytes / (1024*1024):.1f} MB"
    )
    if missing:
        print(f"[MISSING] {len(missing)} file(s): {missing}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

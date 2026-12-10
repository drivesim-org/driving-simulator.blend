# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Automated verification audit for `cutaway_manual` and `cutaway_auto`:
  1. Verifies every required named pivot exists in both `.blend` and exported `.glb`.
  2. Verifies rest rotations on animated pivots are zero (clean glTF Z-axis articulation).
  3. Verifies dedicated live C++ highlight materials exist in the exported `.glb` JSON
     and that `CombustionGlow_1..4` carry non-zero `emissiveFactor`.
  4. Runs world-space BVH connectivity audit confirming 0 unintended floating parts.
  5. Verifies clean bounds and triangle counts (~18,000 - 35,000 tris each).

Usage:
  blender --background --python audit_all.py
"""

import math
import os
import sys

import bpy

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import gear_utils as G

SHARED_ENGINE_PIVOTS = [
    "Crankshaft",
    "Camshaft",
    "Piston_1", "Piston_2", "Piston_3", "Piston_4",
    "Rod_1", "Rod_2", "Rod_3", "Rod_4",
    "Glow_1", "Glow_2", "Glow_3", "Glow_4",
]

MANUAL_PIVOTS = SHARED_ENGINE_PIVOTS + [
    "Flywheel",
    "ClutchDisc",
    "PressurePlate",
    "ThrowoutBearing",
    "InputShaft",
    "LayShaft",
    "OutputShaft",
    "Synchro_12",
    "Synchro_34",
    "Synchro_56",
    "Synchro_R",
]

AUTO_PIVOTS = SHARED_ENGINE_PIVOTS + [
    "TorqueConverter_Impeller",
    "TorqueConverter_Stator",
    "TorqueConverter_Turbine",
    "Planetary_Sun",
    "Planetary_Carrier",
    "Planetary_Ring",
    "ClutchBand_1",
    "ClutchBand_2",
    "ClutchBand_3",
    "OutputShaft",
]

MANUAL_MATS = [
    "CutawayRed",
    "CombustionGlow_1", "CombustionGlow_2", "CombustionGlow_3", "CombustionGlow_4",
    "ClutchFriction_Active",
    "SynchroBrass_12", "SynchroBrass_34", "SynchroBrass_56", "SynchroBrass_R",
]

AUTO_MATS = [
    "CutawayRed",
    "CombustionGlow_1", "CombustionGlow_2", "CombustionGlow_3", "CombustionGlow_4",
    "StatorFluid_Active",
    "ClutchBand_Active_1", "ClutchBand_Active_2", "ClutchBand_Active_3",
]

MODELS = [
    ("cutaway_manual", "cutaway_manual.blend", "cutaway_manual.glb", MANUAL_PIVOTS, MANUAL_MATS),
    ("cutaway_auto",   "cutaway_auto.blend",   "cutaway_auto.glb",   AUTO_PIVOTS,   AUTO_MATS),
]


def _verify_glb(glb_path, required_pivots, required_mats):
    """Parse exported GLB JSON directly to confirm node names and highlight materials."""
    data = G.parse_glb_json(glb_path)
    node_names = {nd.get("name", "") for nd in data.get("nodes", [])}
    missing_glb_nodes = [p for p in required_pivots if p not in node_names]

    mats_by_name = {m.get("name", ""): m for m in data.get("materials", [])}
    missing_glb_mats = [m for m in required_mats if m not in mats_by_name]

    bad_emissive = []
    for i in range(1, 5):
        mn = f"CombustionGlow_{i}"
        m = mats_by_name.get(mn)
        if not m:
            bad_emissive.append(mn)
            continue
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(ef) <= 0.15:
            bad_emissive.append(f"{mn}(ef={ef})")

    # Verify metallic factors remain < 0.99 for C++ VehicleStream PBR compatibility
    bad_metallic = []
    for mn, m in mats_by_name.items():
        pbr = m.get("pbrMetallicRoughness", {})
        if "metallicFactor" in pbr and pbr["metallicFactor"] >= 0.999:
            bad_metallic.append(mn)

    return missing_glb_nodes, missing_glb_mats, bad_emissive, bad_metallic


def main():
    any_fail = False
    summary = []

    for label, blend_file, glb_file, req_pivots, req_mats in MODELS:
        blend_path = os.path.join(BASE_DIR, blend_file)
        glb_path = os.path.join(G.EXPORT_DIR, glb_file)

        bpy.ops.wm.open_mainfile(filepath=blend_path)
        missing_blend = [p for p in req_pivots if p not in bpy.data.objects]

        nonzero_rot = []
        for p in req_pivots:
            obj = bpy.data.objects.get(p)
            if obj is None:
                continue
            r = obj.rotation_euler
            if max(abs(r.x), abs(r.y), abs(r.z)) > 1e-4:
                nonzero_rot.append(p)

        floating, components, stats = G.run_world_space_bvh_audit(label, threshold=0.010)
        miss_glb_nodes, miss_glb_mats, bad_emissive, bad_metallic = _verify_glb(
            glb_path, req_pivots, req_mats
        )

        tri_ok = 18000 <= stats["tris"] <= 35000
        glb_kb = os.path.getsize(glb_path) / 1024.0
        passed = (
            not missing_blend
            and not nonzero_rot
            and not floating
            and not miss_glb_nodes
            and not miss_glb_mats
            and not bad_emissive
            and not bad_metallic
            and tri_ok
        )
        if not passed:
            any_fail = True

        summary.append((
            label, stats, glb_kb, len(floating), len(components),
            missing_blend, nonzero_rot, miss_glb_nodes, miss_glb_mats,
            bad_emissive, bad_metallic, passed
        ))

    print("\n================ DRIVETRAIN CUTAWAYS AUDIT SUMMARY ================")
    for (label, stats, glb_kb, n_fl, n_comp,
         m_b, nz_r, m_gn, m_gm, b_em, b_mt, ok) in summary:
        status = "PASS" if ok else "FAIL"
        print(
            f"  [{status}] {label:16s} | meshes={stats['meshes']:3d} | tris={stats['tris']:6,d} | "
            f"glb={glb_kb:6.1f} KB | floating={n_fl} | islands={n_comp}"
        )
        if m_b:
            print(f"         missing_blend_pivots={m_b}")
        if nz_r:
            print(f"         nonzero_rest_rot={nz_r}")
        if m_gn:
            print(f"         missing_glb_nodes={m_gn}")
        if m_gm:
            print(f"         missing_glb_mats={m_gm}")
        if b_em:
            print(f"         bad_combustion_emissive={b_em}")
        if b_mt:
            print(f"         bad_metallic_1.0={b_mt}")
    print("===================================================================\n")
    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()

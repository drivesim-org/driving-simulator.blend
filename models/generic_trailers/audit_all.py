# SPDX-License-Identifier: AGPL-3.0-only
"""
Automated world-space BVH floating-part audit, exact physics dimension & wheel-position check,
ground-plane contact check (Z_min ~= 0), ExpVehicleRig material check, and pivot verification
across all 3 saved `.blend` models in `generic_trailers`.
"""

import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C

REQUIRED_LAMP_MATS = ["Paint", "TailLight", "BrakeLight", "Blinker_L", "Blinker_R", "ReverseLight"]

SPECS = [
    {
        "label": "car_trailer",
        "blend": "car_trailer.blend",
        "glb": "car_trailer.glb",
        "pivots": {
            "Tailgate": (0.000, -1.750, 0.520),
            "Wheel_L1": (-0.875, +0.400, 0.300),
            "Wheel_R1": (+0.875, +0.400, 0.300),
            "Wheel_L2": (-0.875, -0.400, 0.300),
            "Wheel_R2": (+0.875, -0.400, 0.300),
        },
        "expected_bounds": {
            "w": (2.05, 0.10),
            "y_min": (-1.75, 0.08),
            "y_max": (+3.10, 0.06),
            "z_max": (2.10, 0.03),
        },
    },
    {
        "label": "drawbar_trailer",
        "blend": "drawbar_trailer.blend",
        "glb": "drawbar_trailer.glb",
        "pivots": {
            "RearDoor_L": (-1.240, -2.500, 1.150),
            "RearDoor_R": (+1.240, -2.500, 1.150),
            "LandingLegs": (0.000, +3.450, 0.850),
            "Wheel_L1": (-1.020, +0.650, 0.400),
            "Wheel_R1": (+1.020, +0.650, 0.400),
            "Wheel_L2": (-1.020, -0.650, 0.400),
            "Wheel_R2": (+1.020, -0.650, 0.400),
        },
        "expected_bounds": {
            "w": (2.50, 0.10),
            "y_min": (-2.50, 0.09),
            "y_max": (+5.40, 0.06),
            "z_max": (3.60, 0.03),
        },
    },
    {
        "label": "semi_trailer",
        "blend": "semi_trailer.blend",
        "glb": "semi_trailer.glb",
        "pivots": {
            "RearDoor_L": (-1.260, -4.250, 1.380),
            "RearDoor_R": (+1.260, -4.250, 1.380),
            "LandingLegs": (0.000, +5.450, 0.850),
            "Wheel_L1": (-1.020, +1.310, 0.480),
            "Wheel_R1": (+1.020, +1.310, 0.480),
            "Wheel_L2": (-1.020,  0.000, 0.480),
            "Wheel_R2": (+1.020,  0.000, 0.480),
            "Wheel_L3": (-1.020, -1.310, 0.480),
            "Wheel_R3": (+1.020, -1.310, 0.480),
        },
        "expected_bounds": {
            "w": (2.55, 0.10),
            "y_min": (-4.25, 0.09),
            "y_max": (+9.35, 0.14),
            "z_max": (4.00, 0.03),
        },
    },
]


def main():
    summary = []
    any_fail = False

    for spec in SPECS:
        label = spec["label"]
        blend_path = os.path.join(BASE_DIR, spec["blend"])
        glb_path = os.path.join(C.EXPORT_DIR, spec["glb"])
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        bpy.context.view_layer.update()

        floating, components, stats = C.run_world_space_bvh_audit(label)

        # Verify required pivots and their exact world positions
        pivot_errors = []
        for pname, exp_pos in spec["pivots"].items():
            obj = bpy.data.objects.get(pname)
            if obj is None:
                pivot_errors.append(f"MISSING:{pname}")
                continue
            actual = obj.matrix_world.translation
            err = (actual - Vector(exp_pos)).length
            if err > 0.005:
                pivot_errors.append(
                    f"OFFSET:{pname} got=({actual.x:.3f},{actual.y:.3f},{actual.z:.3f}) "
                    f"exp=({exp_pos[0]:.3f},{exp_pos[1]:.3f},{exp_pos[2]:.3f})"
                )

        # Verify ExpVehicleRig lamp & paint materials
        missing_mats = [m for m in REQUIRED_LAMP_MATS if m not in bpy.data.materials]

        # Verify ground contact (Z_min ~= 0) and exact physics bounds
        eb = spec["expected_bounds"]
        ground_ok = abs(stats["bbox_min"].z) <= 0.005
        bound_errors = []
        if abs(stats["size"].x - eb["w"][0]) > eb["w"][1]:
            bound_errors.append(f"W={stats['size'].x:.3f}m (exp {eb['w'][0]:.2f}m)")
        if abs(stats["bbox_min"].y - eb["y_min"][0]) > eb["y_min"][1]:
            bound_errors.append(f"Y_min={stats['bbox_min'].y:.3f}m (exp {eb['y_min'][0]:.2f}m)")
        if abs(stats["bbox_max"].y - eb["y_max"][0]) > eb["y_max"][1]:
            bound_errors.append(f"Y_max={stats['bbox_max'].y:.3f}m (exp {eb['y_max'][0]:.2f}m)")
        if abs(stats["bbox_max"].z - eb["z_max"][0]) > eb["z_max"][1]:
            bound_errors.append(f"Z_max={stats['bbox_max'].z:.3f}m (exp {eb['z_max'][0]:.2f}m)")

        glb_ok = os.path.isfile(glb_path) and os.path.getsize(glb_path) > 10_000

        passed = (
            len(floating) == 0
            and len(components) == 1
            and not pivot_errors
            and not missing_mats
            and ground_ok
            and not bound_errors
            and glb_ok
        )
        if not passed:
            any_fail = True

        summary.append({
            "label": label,
            "stats": stats,
            "floating": len(floating),
            "islands": len(components),
            "pivot_errors": pivot_errors,
            "missing_mats": missing_mats,
            "ground_ok": ground_ok,
            "bound_errors": bound_errors,
            "glb_kb": os.path.getsize(glb_path) / 1024.0 if glb_ok else 0.0,
            "passed": passed,
        })

    print("\n==================== GENERIC TRAILERS AUDIT SUMMARY ====================")
    for row in summary:
        st = row["stats"]
        status = "PASS" if row["passed"] else "FAIL"
        print(
            f"  [{status}] {row['label']:16s} | meshes={st['meshes']:3d} | tris={st['tris']:6,d} | "
            f"GLB={row['glb_kb']:6.1f} KB | Z_min={st['bbox_min'].z:+.4f}m | "
            f"W={st['size'].x:.2f}m L={st['size'].y:.2f}m H={st['size'].z:.2f}m | "
            f"floating={row['floating']} | islands={row['islands']}"
        )
        if row["pivot_errors"]:
            print(f"         pivot_errors: {row['pivot_errors']}")
        if row["missing_mats"]:
            print(f"         missing_mats: {row['missing_mats']}")
        if row["bound_errors"]:
            print(f"         bound_errors: {row['bound_errors']}")
    print("========================================================================\n")

    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()

# SPDX-License-Identifier: AGPL-3.0-only
"""
Build the German heavy loader crane truck (`loader_crane_truck`):
  - Reuses the sculpted Mercedes-Benz Actros MP1 cab, interior, door cards,
    opening doors, mirrors, front lighting, steering linkage, front axle, and
    22.5" wheels from `MB_Actros_MP1_1996_1843.blend`, converted cleanly into
    a Day-Cab (S-Cab) positioned at Y = +2.35..+3.90 m, width 2.50 m.
  - Extended 2-axle heavy ladder chassis (front axle Y = +2.40 m, rear dual
    axle Y = -2.40 m, tire radius 0.50 m, Z_min = 0.000 m).
  - Flatbed (`LOADER_BED`: Y = -5.20..+0.85 m, hw = 1.22 m, timber plank deck
    top Z = 1.28 m) with 0.40 m galvanized fold-down side/rear drop-boards,
    1.10 m front headache rack, underframe, mudguards, underrun bar, and
    rear lamp clusters (`TailLight`, `BrakeLight`, `Blinker_L`, `Blinker_R`).
  - Behind-cab HIAB / Palfinger 14 tm hydraulic knuckle-boom loader crane at
    Y = +1.45 m with exact articulated pivots matching `src/sim/crane.h` &
    `src/render/expvehicle.cpp`:
      `Outrigger_L`, `Outrigger_R`, `Jack_L`, `Jack_R`,
      `Turret`, `InnerBoom`, `OuterBoom`, `BoomExt_1`, `BoomExt_2`, `BoomExt_3`,
      `Wheel_FL_Steer`, `Wheel_FR_Steer`, `Wheel_FL_Spin`, `Wheel_FR_Spin`,
      `Wheel_RL_Spin`, `Wheel_RR_Spin`, `Door_FL`, `Door_FR`, `SteeringWheel`.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import crane_common as C

ACTROS_BLEND = "/home/user/Documents/driving-simulator.blend/models/mb_actros_mp1/MB_Actros_MP1_1996_1843.blend"

# Exact game physics coordinates (Blender frame: +Y forward, +X right, +Z up)
CAB_FRONT_Y = 3.900
CAB_REAR_Y = 2.350
AXLE_F_Y = 2.400
AXLE_R_Y = -2.400
TRACK_F = 0.950
TRACK_R = 0.900
WHEEL_R = 0.500

BED_Y_FRONT = 0.850    # LOADER_BED.z0 = -0.85
BED_Y_REAR = -5.200    # LOADER_BED.z1 = +5.20
BED_HW = 1.220         # LOADER_BED.hw = 1.22
BED_DECK_Z = 1.280     # LOADER_BED.y = 1.28
BOARD_H = 0.400
RACK_H = 1.100

CRANE_Y = 1.450        # LOADER_CRANE.slewZ = -1.45
OUTRIG_PAD_IN = 1.200
OUTRIG_Z = 0.850
JACK_CLEARANCE = 0.500

PIN_A = 0.150          # LOADER_GEOMETRY.pinA
PIN_Z = 1.950          # LOADER_GEOMETRY.pinY
INNER_LEN = 2.150      # LOADER_GEOMETRY.inner
OUTER_LEN = 2.700      # LOADER_GEOMETRY.outer0


# ---------------------------------------------------------------------------
# Helpers for adapting the imported Actros MP1 cab & wheels
# ---------------------------------------------------------------------------

def _remove_object_and_children(obj):
    if obj is None:
        return
    for ch in list(obj.children):
        _remove_object_and_children(ch)
    if obj.name in bpy.data.objects:
        bpy.data.objects.remove(obj, do_unlink=True)


def _remove_collection(col_name):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(col)


def _clip_mesh_world_y_min(obj, y_min_world):
    """Clamp any mesh vertex behind y_min_world cleanly onto the y_min_world plane."""
    if obj is None or obj.type != "MESH":
        return
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    mwi = mw.inverted()
    me = obj.data
    changed = False
    for v in me.vertices:
        w = mw @ v.co
        if w.y < y_min_world:
            w.y = y_min_world
            v.co = mwi @ w
            changed = True
    if changed:
        me.update()


def _transform_mesh_vertices(obj, mat):
    """Bake a 4x4 transformation matrix directly into mesh vertex positions."""
    if obj is None or obj.type != "MESH":
        return
    me = obj.data
    me.transform(mat)
    me.update()


def _reparent_keep_world(obj, new_parent):
    """Reparent an object while preserving its exact world transform."""
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = new_parent
    obj.matrix_parent_inverse = new_parent.matrix_world.inverted() if new_parent else Matrix.Identity(4)
    obj.matrix_world = mw


def _assign_mat(obj, mat_name):
    if obj is None or obj.type != "MESH":
        return
    mat = C.get_material(mat_name)
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def adapt_actros_cab_and_wheels():
    """Open the Actros MP1 .blend, remove tractor/sleeper/studio parts, and adapt cab + wheels."""
    bpy.ops.wm.open_mainfile(filepath=ACTROS_BLEND)

    # Clear all legacy animation drivers so pivots are clean and free
    for o in bpy.data.objects:
        if o.animation_data:
            o.animation_data_clear()

    # Remove studio and heavy hidden engine/drivetrain collections
    for cname in (
        "00_Studio_Lighting_Cameras",
        "06_Engine_V6_OM501LA",
        "07_EngineBay_Turbo_Radiator",
        "08_Drivetrain_Gearbox_Telligent",
    ):
        _remove_collection(cname)

    # Remove sleeper, driving-school roof sign, fifth-wheel tractor decals, and 90k-tri 1843 text badges
    drop_prefixes = (
        "Door_RL", "Door_RR", "SleeperLocker_", "Cab_Sleeper", "Cab_LockerBox_",
        "Locker_", "SleeperBunk_", "Sleeper_",
        "Cab_RearWall_", "Cab_RearWindow_Seal_", "Cab_RearLockCross_", "Cab_AirIntake_",
        "RoofSign_", "Decal_Door_", "Decal_FrontPanel_", "Decal_RearCab_",
        "Badge_Grille_", "Badge_Door_",
        "Taillight_", "LicensePlate_Rear_", "PlateFrame_Rear", "PlateHolderStrip_Rear",
        "PlateMount_RearTie",
    )
    for name in [o.name for o in bpy.data.objects]:
        if name.startswith(drop_prefixes):
            _remove_object_and_children(bpy.data.objects.get(name))

    # Filter 02_Chassis_Frame_Suspension: keep ONLY front axle, springs, shocks, steering, cab-tilt brackets
    keep_chassis_prefixes = (
        "FrontAxle_", "FrontSpring_", "FrontShock_", "Front_AntiRollBar",
        "Steering_", "CabTilt_FrameBracket_", "CabTilt_HingePin_",
        "Crossmember_1_FrontBumper", "Crossmember_2_Radiator",
    )
    col_ch = bpy.data.collections.get("02_Chassis_Frame_Suspension")
    if col_ch:
        for name in [o.name for o in col_ch.objects]:
            if not name.startswith(keep_chassis_prefixes):
                _remove_object_and_children(bpy.data.objects.get(name))

    # Purge deleted Actros tractor/engine/sleeper orphan meshes & materials cleanly
    bpy.ops.outliner.orphans_purge(do_recursive=True)

    # Rename root empty cleanly
    root = bpy.data.objects.get("MB_Actros_MP1_Root")
    if root is None:
        root = C.make_empty("LoaderCrane_Root", location=(0.0, 0.0, 0.0))
    else:
        root.name = "LoaderCrane_Root"
        root.location = (0.0, 0.0, 0.0)
        root.rotation_euler = (0.0, 0.0, 0.0)

    # Rename root collection
    actros_col = bpy.data.collections.get("MB_Actros_MP1_1996_1843")
    if actros_col:
        actros_col.name = "LoaderCrane_Truck"

    # ---- Shift cab, front bumper, entry steps, front lamps forward by DY_CAB = +0.910 m ----
    # Original front bumper max Y = +2.990 -> +3.900 exact!
    dy_cab = 0.910
    dy_axle_f = AXLE_F_Y - 1.550  # +0.850 (exact Y = +2.400)

    cab_pivot = bpy.data.objects.get("Cab_Tilt_Pivot")
    if cab_pivot:
        cab_pivot.location.y += dy_cab

    # Shift direct children of root by category
    front_axle_prefixes = (
        "FrontAxle_", "FrontSpring_", "FrontShock_", "Front_AntiRollBar",
        "Steering_", "FrontWheelArch_Liner_",
    )
    front_arch_rear_prefixes = (
        "FrontArch_RearWall_", "FrontArch_Mudflap_", "FrontArch_FrameTie_",
    )
    wheel_pivot_prefixes = ("Wheel_FL_", "Wheel_FR_", "Wheel_RL_", "Wheel_RR_")

    for o in list(root.children):
        if o == cab_pivot:
            continue
        if o.name.startswith(wheel_pivot_prefixes):
            continue
        if o.name.startswith(front_axle_prefixes):
            o.location.y += dy_axle_f
            # Lower axle beam/knuckles/tie-rod by 35 mm to match R = 0.500 m wheel hub height
            if o.name.startswith(("FrontAxle_", "Steering_Knuckle", "Steering_TieRod", "Steering_DragLink", "FrontSpring_Seat")):
                o.location.z -= 0.035
            if o.name.startswith("FrontAxle_"):
                # Narrow front axle track slightly from +/-1.07 to +/-0.95
                _transform_mesh_vertices(o, Matrix.Diagonal((TRACK_F / 1.070, 1.0, 1.0, 1.0)))
            if o.name == "Steering_TieRod":
                _transform_mesh_vertices(o, Matrix.Diagonal((TRACK_F / 1.070, 1.0, 1.0, 1.0)))
            if o.name.startswith("Steering_KnuckleArm_"):
                sx = -1.0 if o.name.endswith("_L") else 1.0
                o.location.x += sx * (TRACK_F - 1.070)
        elif o.name.startswith(front_arch_rear_prefixes):
            # Position rear front-fender wall & mudflap cleanly at Y ~ 1.80..1.88 (clear of crane at 1.63)
            o.location.y += 0.990
        else:
            o.location.y += dy_cab

    bpy.context.view_layer.update()

    # ---- Trim sleeper length of cab meshes cleanly to Day-Cab rear at Y = +2.350 ----
    for mname, ycut in (
        ("Cab_MainFloor", CAB_REAR_Y),
        ("Cab_HighRoof_Main", CAB_REAR_Y),
        ("Cab_Headliner_Main", CAB_REAR_Y + 0.02),
        ("Cab_EngineTunnel", CAB_REAR_Y + 0.01),
        ("Cab_BPillar_L", CAB_REAR_Y - 0.01),
        ("Cab_BPillar_R", CAB_REAR_Y - 0.01),
        ("Cab_RoofSideHeader_L", CAB_REAR_Y),
        ("Cab_RoofSideHeader_R", CAB_REAR_Y),
    ):
        _clip_mesh_world_y_min(bpy.data.objects.get(mname), ycut)

    # Shift cab roof hatch forward onto the day-cab roof
    hatch = bpy.data.objects.get("Cab_RoofHatch")
    if hatch:
        hatch.location.y += 0.42
    # Center upper fender flares neatly over front axle Y = +2.40
    for fn in ("Cab_UpperFenderFlare_L", "Cab_UpperFenderFlare_R"):
        fo = bpy.data.objects.get(fn)
        if fo:
            fo.location.y -= 0.06
    # Raise front mudflap bottom slightly so Z_min is strictly tire contact Z = 0.0
    for fn in ("FrontArch_Mudflap_L", "FrontArch_Mudflap_R"):
        fo = bpy.data.objects.get(fn)
        if fo:
            fo.location.z += 0.05

    # ---- Rename Door & SteeringWheel pivots to match exact specification & ExpVehicleRig ----
    for old_n, new_n in (
        ("Door_FL_Pivot", "Door_FL"),
        ("Door_FR_Pivot", "Door_FR"),
        ("SteeringWheel_Pivot", "SteeringWheel"),
    ):
        obj = bpy.data.objects.get(old_n)
        if obj:
            obj.name = new_n

    # ---- Assign game-recognized lamp materials & crisp crane truck plate ----
    for n in ("Headlight_Bulb_L_In", "Headlight_Bulb_L_Out", "Headlight_Bulb_R_In", "Headlight_Bulb_R_Out"):
        _assign_mat(bpy.data.objects.get(n), "HeadLight")
    for n in ("UpperTurn_AmberLens_L", "SideRepeater_Amber_L"):
        _assign_mat(bpy.data.objects.get(n), "Blinker_L")
    for n in ("UpperTurn_AmberLens_R", "SideRepeater_Amber_R"):
        _assign_mat(bpy.data.objects.get(n), "Blinker_R")
    fp = bpy.data.objects.get("LicensePlate_Front_SMB184")
    if fp:
        fp.name = "LicensePlate_Front"
        _assign_mat(fp, "plate_rear_de")
        C.assign_planar_uv(fp.data, axis="Y", flip_x=False)

    # ---- Adapt Actros 22.5" wheels to exact loader crane axles & R = 0.500 m ----
    col_wh = bpy.data.collections.get("03_Wheels_Brakes_225")
    r_scale = WHEEL_R / 0.535  # 0.93458

    def _rescale_wheel_subtree(pivot_obj, x_shift=0.0):
        """Scale Y/Z of all meshes under pivot_obj to R = 0.500 m and bake cleanly."""
        bpy.context.view_layer.update()
        piv_w = pivot_obj.matrix_world.translation.copy()
        stack = list(pivot_obj.children)
        meshes = []
        while stack:
            ch = stack.pop()
            if ch.type == "MESH":
                meshes.append(ch)
            stack.extend(ch.children)
        for m in meshes:
            # Move into pivot local frame, apply x_shift and YZ radius scale
            p_world = m.parent.matrix_world
            m_local_loc = m.location.copy()
            # Transform vertices in object local space around pivot
            # First bake m.location into vertices so every wheel part sits at origin of its pivot
            mat_to_piv = m.parent.matrix_world.inverted() @ m.matrix_world
            _transform_mesh_vertices(m, mat_to_piv)
            m.location = (0.0, 0.0, 0.0)
            m.rotation_euler = (0.0, 0.0, 0.0)
            m.scale = (1.0, 1.0, 1.0)
            m.matrix_parent_inverse = Matrix.Identity(4)
            # Apply uniform YZ radius scale and X offset
            tf = Matrix.Translation(Vector((x_shift, 0.0, 0.0))) @ Matrix.Diagonal((1.0, r_scale, r_scale, 1.0))
            _transform_mesh_vertices(m, tf)
        # Fine-align Z so lowest tire vertex touches Z = 0.0000 exactly
        bpy.context.view_layer.update()
        min_z = 1e9
        for m in meshes:
            if "Tire_" in m.name:
                mw = m.matrix_world
                for v in m.data.vertices:
                    min_z = min(min_z, (mw @ v.co).z)
        if min_z < 1e8 and abs(min_z) > 1e-5:
            dz_mat = Matrix.Translation(Vector((0.0, 0.0, -min_z)))
            for m in meshes:
                _transform_mesh_vertices(m, dz_mat)

    # Front left & right steering + spinning wheels:
    # Hierarchy: Wheel_FL_Steer -> Wheel_FL_Steer_Pivot -> Wheel_FL_Spin -> Wheel_FL_Spin_Pivot
    # Satisfies BOTH prompt names (`Wheel_FL_Steer`, `Wheel_FL_Spin`) AND ExpVehicleRig (`Wheel_FL_Steer_Pivot`, `Wheel_FL_Spin_Pivot`)!
    for tag, sx in (("FL", -1.0), ("FR", 1.0)):
        old_steer = bpy.data.objects.get(f"Wheel_{tag}_Steer_Pivot")
        old_spin = bpy.data.objects.get(f"Wheel_{tag}_Spin_Pivot")
        new_steer = C.make_empty(f"Wheel_{tag}_Steer", location=(sx * TRACK_F, AXLE_F_Y, WHEEL_R), col=col_wh, parent=root)
        old_steer.parent = new_steer
        old_steer.location = (0.0, 0.0, 0.0)
        old_steer.rotation_euler = (0.0, 0.0, 0.0)
        old_steer.matrix_parent_inverse = Matrix.Identity(4)
        new_spin = C.make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0), col=col_wh, parent=old_steer)
        old_spin.parent = new_spin
        old_spin.location = (0.0, 0.0, 0.0)
        old_spin.rotation_euler = (0.0, 0.0, 0.0)
        old_spin.matrix_parent_inverse = Matrix.Identity(4)
        _rescale_wheel_subtree(old_steer, x_shift=0.0)

    # Rear left & right dual wheels:
    # Static brake assembly under root at rear axle; Wheel_RL_Spin -> Wheel_RL_Spin_Pivot at (+/-0.90, -2.40, 0.50)
    for tag, sx in (("RL", -1.0), ("RR", 1.0)):
        old_static = bpy.data.objects.get(f"Wheel_{tag}_Static_Pivot")
        old_spin = bpy.data.objects.get(f"Wheel_{tag}_Spin_Pivot")
        # Original Actros outer tire was at +/-1.075, inner at +/-0.715 (center +/-0.895).
        # Shift local X by +sx*0.175 so center is at +/-0.900 (outer +/-1.075, inner +/-0.715 -> outer flank +/-1.23)
        old_static.location = (sx * TRACK_R, AXLE_R_Y, WHEEL_R)
        old_static.rotation_euler = (0.0, 0.0, 0.0)
        old_static.matrix_parent_inverse = Matrix.Identity(4)
        new_spin = C.make_empty(f"Wheel_{tag}_Spin", location=(0.0, 0.0, 0.0), col=col_wh, parent=old_static)
        old_spin.parent = new_spin
        old_spin.location = (0.0, 0.0, 0.0)
        old_spin.rotation_euler = (0.0, 0.0, 0.0)
        old_spin.matrix_parent_inverse = Matrix.Identity(4)
        _rescale_wheel_subtree(old_static, x_shift=sx * 0.175)

    # ---- Add Day-Cab Rear Wall, Cab Glass, Roof Beacons, & Crane-Truck Door Accent ----
    col_cab = bpy.data.collections.get("01_Body_Cab_ActrosMP1")
    col_ext = bpy.data.collections.get("04_Exterior_Lighting_Details")
    bpy.context.view_layer.update()
    cab_w = cab_pivot.matrix_world.translation

    def _to_cab(pt):
        return Vector(pt) - cab_w

    # Day-cab solid rear bulkhead with recessed rear observation window
    p_white = bpy.data.materials.get("paint_polar_white") or C.get_material("cab_white")
    r_black = bpy.data.materials.get("rubber_black") or C.get_material("rubber_black")

    C.make_box_bounds(
        "DayCab_RearWall_Lower", -1.21, 1.21,
        CAB_REAR_Y - cab_w.y, CAB_REAR_Y + 0.08 - cab_w.y,
        1.24 - cab_w.z, 2.34 - cab_w.z,
        bevel=0.012, mat_name=p_white, col=col_cab, parent=cab_pivot
    )
    C.make_box_bounds(
        "DayCab_RearWall_Upper", -1.19, 1.19,
        CAB_REAR_Y - cab_w.y, CAB_REAR_Y + 0.08 - cab_w.y,
        2.78 - cab_w.z, 3.37 - cab_w.z,
        bevel=0.012, mat_name=p_white, col=col_cab, parent=cab_pivot
    )
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        x0, x1 = (sx * 1.21, sx * 0.50) if sx < 0 else (0.50, 1.21)
        C.make_box_bounds(
            f"DayCab_RearWall_Side_{stag}", x0, x1,
            CAB_REAR_Y - cab_w.y, CAB_REAR_Y + 0.08 - cab_w.y,
            2.32 - cab_w.z, 2.80 - cab_w.z,
            bevel=0.008, mat_name=p_white, col=col_cab, parent=cab_pivot
        )
        # Rear cab corner trim pillar
        cx0, cx1 = (-1.22, -1.13) if sx < 0 else (1.13, 1.22)
        C.make_box_bounds(
            f"DayCab_RearCorner_{stag}", cx0, cx1,
            CAB_REAR_Y - 0.01 - cab_w.y, CAB_REAR_Y + 0.10 - cab_w.y,
            1.24 - cab_w.z, 3.36 - cab_w.z,
            bevel=0.016, mat_name=p_white, col=col_cab, parent=cab_pivot
        )
        # Rear cab mounting lock towers tying cab rear floor cleanly down to chassis frame rails
        rx0, rx1 = (-0.49, -0.36) if sx < 0 else (0.36, 0.49)
        C.make_box_bounds(
            f"DayCab_RearMountTower_{stag}", rx0, rx1,
            CAB_REAR_Y + 0.04, CAB_REAR_Y + 0.20,
            0.98, 1.46,
            bevel=0.008, mat_name="chassis_steel", col=col_ch, parent=root
        )

    # Rear observation window rubber seal + clear glass
    C.make_box_bounds("DayCab_RearWin_SealTop", -0.52, 0.52, CAB_REAR_Y - 0.01 - cab_w.y, CAB_REAR_Y + 0.04 - cab_w.y, 2.76 - cab_w.z, 2.80 - cab_w.z, mat_name=r_black, col=col_cab, parent=cab_pivot)
    C.make_box_bounds("DayCab_RearWin_SealBot", -0.52, 0.52, CAB_REAR_Y - 0.01 - cab_w.y, CAB_REAR_Y + 0.04 - cab_w.y, 2.31 - cab_w.z, 2.35 - cab_w.z, mat_name=r_black, col=col_cab, parent=cab_pivot)
    C.make_box_bounds("DayCab_RearWin_SealL", -0.53, -0.49, CAB_REAR_Y - 0.01 - cab_w.y, CAB_REAR_Y + 0.04 - cab_w.y, 2.32 - cab_w.z, 2.79 - cab_w.z, mat_name=r_black, col=col_cab, parent=cab_pivot)
    C.make_box_bounds("DayCab_RearWin_SealR",  0.49,  0.53, CAB_REAR_Y - 0.01 - cab_w.y, CAB_REAR_Y + 0.04 - cab_w.y, 2.32 - cab_w.z, 2.79 - cab_w.z, mat_name=r_black, col=col_cab, parent=cab_pivot)
    C.make_box_bounds("DayCab_RearWin_Glass", -0.50, 0.50, CAB_REAR_Y + 0.01 - cab_w.y, CAB_REAR_Y + 0.025 - cab_w.y, 2.34 - cab_w.z, 2.77 - cab_w.z, mat_name="cab_glass", col=col_cab, parent=cab_pivot, smooth=False)

    # Subtle tinted panoramic windshield & side door glass (keeps Actros interior clearly visible!)
    bm_ws = bmesh.new()
    ws_pts = [
        _to_cab((-1.12, 3.745, 2.175)),
        _to_cab(( 1.12, 3.745, 2.175)),
        _to_cab(( 1.09, 3.555, 3.035)),
        _to_cab((-1.09, 3.555, 3.035)),
    ]
    ws_back = [p + Vector((0, -0.012, 0)) for p in ws_pts]
    vf = [bm_ws.verts.new(p) for p in ws_pts]
    vb = [bm_ws.verts.new(p) for p in ws_back]
    bm_ws.faces.new(vf)
    bm_ws.faces.new(list(reversed(vb)))
    for k in range(4):
        k2 = (k + 1) % 4
        bm_ws.faces.new((vf[k], vf[k2], vb[k2], vb[k]))
    C.create_mesh_object("Cab_Windshield_Glass", bm_ws, mat_name="cab_glass", col=col_cab, parent=cab_pivot, smooth=False, edge_split_deg=None)

    for dtag, sx in (("FL", -1.0), ("FR", 1.0)):
        d_piv = bpy.data.objects.get(f"Door_{dtag}")
        if d_piv:
            dw = d_piv.matrix_world.translation
            # Stepped Actros side window glass fitting cleanly inside door window seal
            x_g = sx * 1.202 - dw.x
            C.make_box_bounds(
                f"Door_{dtag}_WindowGlass",
                x_g - 0.006, x_g + 0.006,
                (1.48 + dy_cab) - dw.y, (2.45 + dy_cab) - dw.y,
                2.25 - dw.z, 2.98 - dw.z,
                mat_name="cab_glass", col=col_cab, parent=d_piv, smooth=False
            )
            # Crisp orange-yellow crane fleet stripe along lower door
            x_s = sx * 1.236 - dw.x
            C.make_box_bounds(
                f"Door_{dtag}_CraneStripe",
                x_s - 0.005, x_s + 0.005,
                (1.48 + dy_cab) - dw.y, (2.46 + dy_cab) - dw.y,
                1.42 - dw.z, 1.54 - dw.z,
                mat_name="crane_orange_yellow", col=col_cab, parent=d_piv, smooth=False
            )

    # Compact passenger-side air intake snorkel behind day-cab (clear of crane boom!)
    C.make_box_bounds(
        "DayCab_AirIntake_Duct", 0.86, 1.08,
        CAB_REAR_Y - 0.11 - cab_w.y, CAB_REAR_Y + 0.03 - cab_w.y,
        1.48 - cab_w.z, 3.12 - cab_w.z,
        bevel=0.015, mat_name="black_plastic", col=col_cab, parent=cab_pivot
    )
    C.make_box_bounds(
        "DayCab_AirIntake_Cap", 0.84, 1.10,
        CAB_REAR_Y - 0.13 - cab_w.y, CAB_REAR_Y + 0.04 - cab_w.y,
        3.08 - cab_w.z, 3.24 - cab_w.z,
        bevel=0.014, mat_name="black_plastic", col=col_cab, parent=cab_pivot
    )

    # Roof warning lightbar with twin German amber rotating beacons
    bar_y = 3.18 - cab_w.y
    bar_z = 3.44 - cab_w.z
    C.make_box("Cab_BeaconBar", size=(1.72, 0.10, 0.055), location=(0.0, bar_y, bar_z + 0.03),
               bevel=0.008, mat_name="galvanized_steel", col=col_ext, parent=cab_pivot)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Cab_BeaconBarFoot_{stag}", size=(0.12, 0.14, 0.06),
                   location=(sx * 0.72, bar_y, bar_z - 0.005), bevel=0.006,
                   mat_name="crane_charcoal", col=col_ext, parent=cab_pivot)
        C.make_cylinder(f"Cab_BeaconBase_{stag}", radius=0.082, depth=0.055, segments=20, axis="Z",
                        location=(sx * 0.76, bar_y, bar_z + 0.075), bevel=0.006,
                        mat_name="black_plastic", col=col_ext, parent=cab_pivot)
        C.make_cylinder(f"Cab_BeaconDome_{stag}", radius=0.074, r_top=0.064, depth=0.135, segments=20, axis="Z",
                        location=(sx * 0.76, bar_y, bar_z + 0.165), bevel=0.018,
                        mat_name="beacon_amber", col=col_ext, parent=cab_pivot)

    return root


# ---------------------------------------------------------------------------
# Heavy 2-Axle Chassis Frame, Rear Axle, Tanks, & Flatbed (`LOADER_BED`)
# ---------------------------------------------------------------------------

def build_chassis_and_flatbed(root):
    """Build the full-length ladder chassis, rear axle/suspension, hydraulic/fuel tanks, and flatbed."""
    col_ch = C.get_or_create_collection("02_Chassis_Frame_Suspension")
    col_bed = C.get_or_create_collection("05_Flatbed_Cargo_Body")

    # ---- Ladder Frame Main C-Channel Longitudinal Rails (Y = -5.20 .. +3.77, Z = 0.72 .. 1.02) ----
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        x_out = sx * 0.430
        x_in = sx * 0.340
        xa, xb = (x_out, x_in) if sx < 0 else (x_in, x_out)
        # Main rail web & flanges
        C.make_box_bounds(f"Chassis_MainRail_{stag}", xa, xb, BED_Y_REAR, 3.770, 0.720, 1.020,
                          bevel=0.008, mat_name="chassis_steel", col=col_ch, parent=root)
        # Heavy crane + flatbed mounting subframe rail sitting atop main rails
        C.make_box_bounds(f"Chassis_SubframeRail_{stag}", xa, xb, BED_Y_REAR + 0.02, 2.020, 1.015, 1.150,
                          bevel=0.006, mat_name="crane_charcoal", col=col_ch, parent=root)

    # Structural crossmembers along entire chassis
    for idx, cy in enumerate((3.45, 2.40, 1.85, 1.05, 0.05, -1.10, -2.40, -3.75, -5.08)):
        C.make_box_bounds(f"Chassis_Crossmember_{idx+1}", -0.40, 0.40, cy - 0.075, cy + 0.075,
                          0.75, 0.99, bevel=0.006, mat_name="chassis_steel", col=col_ch, parent=root)

    # Lightweight under-cab radiator core, engine sump, gearbox & driveshaft (solid underside, low poly)
    C.make_box_bounds("UnderCab_RadiatorCore", -0.44, 0.44, 3.30, 3.46, 0.62, 1.38,
                      bevel=0.010, mat_name="dark_steel", col=col_ch, parent=root)
    C.make_box_bounds("UnderCab_EngineBlock", -0.34, 0.34, 2.28, 3.32, 0.56, 1.36,
                      bevel=0.015, mat_name="crane_charcoal", col=col_ch, parent=root)
    C.make_box_bounds("UnderCab_GearboxCase", -0.25, 0.25, 1.28, 2.30, 0.58, 1.02,
                      bevel=0.014, mat_name="aluminum_tank", col=col_ch, parent=root)
    C.make_rod("Drivetrain_PropShaft_1", (0.0, 1.30, 0.72), (0.0, -0.55, 0.62),
               radius=0.052, segments=14, mat_name="dark_steel", col=col_ch, parent=root)
    C.make_box_bounds("Drivetrain_CenterBearing", -0.36, 0.36, -0.64, -0.48, 0.56, 0.80,
                      mat_name="chassis_steel", col=col_ch, parent=root)
    C.make_rod("Drivetrain_PropShaft_2", (0.0, -0.55, 0.62), (0.0, AXLE_R_Y + 0.20, WHEEL_R + 0.04),
               radius=0.052, segments=14, mat_name="dark_steel", col=col_ch, parent=root)

    # ---- Heavy Rear Drive Axle, Differential & Parabolic Leaf / Air Suspension at Y = -2.40 ----
    C.make_box_bounds("RearAxle_HousingBeam", -0.82, 0.82, AXLE_R_Y - 0.11, AXLE_R_Y + 0.11,
                      WHEEL_R - 0.10, WHEEL_R + 0.10, bevel=0.018, mat_name="chassis_steel", col=col_ch, parent=root)
    C.make_cylinder("RearAxle_DiffPumpkin", radius=0.23, depth=0.38, segments=20, axis="Y",
                    location=(0.0, AXLE_R_Y + 0.04, WHEEL_R), bevel=0.025,
                    mat_name="crane_charcoal", col=col_ch, parent=root)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        # Parabolic leaf spring pack + frame hangers
        C.make_box_bounds(f"RearSpring_Pack_{stag}", sx * 0.43 - 0.045, sx * 0.43 + 0.045,
                          AXLE_R_Y - 0.86, AXLE_R_Y + 0.86, 0.56, 0.68,
                          bevel=0.008, mat_name="forged_steel", col=col_ch, parent=root)
        C.make_box_bounds(f"RearSpring_Clamp_{stag}", sx * 0.43 - 0.06, sx * 0.43 + 0.06,
                          AXLE_R_Y - 0.10, AXLE_R_Y + 0.10, 0.46, 0.74,
                          mat_name="dark_steel", col=col_ch, parent=root)
        for hy, htag in ((AXLE_R_Y + 0.82, "F"), (AXLE_R_Y - 0.82, "R")):
            C.make_box_bounds(f"RearSpring_Hanger_{stag}_{htag}", sx * 0.43 - 0.055, sx * 0.43 + 0.055,
                              hy - 0.08, hy + 0.08, 0.55, 0.82,
                              mat_name="chassis_steel", col=col_ch, parent=root)
        # Rear hydraulic shock absorber
        C.make_rod(f"RearShock_{stag}", (sx * 0.52, AXLE_R_Y + 0.16, 0.52),
                   (sx * 0.46, AXLE_R_Y + 0.24, 0.96), radius=0.036, segments=12,
                   mat_name="crane_signal_red", col=col_ch, parent=root)

    # ---- Under-Chassis Equipment Between Axles (Y = -1.45 .. +0.78) ----
    # Right side (+X): 300 L aluminum diesel tank + exhaust muffler + side cyclist underrun guard
    C.make_box_bounds("DieselTank_Body", 0.43, 1.08, -0.58, 0.64, 0.48, 0.98,
                      bevel=0.045, mat_name="aluminum_tank", col=col_ch, parent=root)
    for sy in (-0.34, 0.38):
        C.make_box_bounds(f"DieselTank_Strap_{sy:+.2f}", 0.40, 1.10, sy - 0.03, sy + 0.03, 0.46, 1.00,
                          mat_name="chassis_steel", col=col_ch, parent=root)
    C.make_cylinder("DieselTank_FillerCap", radius=0.048, depth=0.06, segments=16, axis="Z",
                    location=(0.88, 0.46, 1.00), mat_name="black_plastic", col=col_ch, parent=root)
    C.make_box_bounds("Exhaust_SilencerBox", 0.43, 0.92, -1.35, -0.72, 0.50, 0.92,
                      bevel=0.020, mat_name="forged_steel", col=col_ch, parent=root)
    C.make_rod("Exhaust_TailPipe", (0.76, -1.30, 0.56), (1.02, -1.52, 0.44),
               radius=0.048, segments=14, mat_name="galvanized_steel", col=col_ch, parent=root)

    # Left side (-X): Crane Hydraulic Oil Reservoir Tank + Battery/Air Tanks + Steel Tool Locker
    C.make_box_bounds("HydraulicOil_Tank", -1.08, -0.43, 0.10, 0.78, 0.50, 0.98,
                      bevel=0.025, mat_name="crane_charcoal", col=col_ch, parent=root)
    C.make_cylinder("HydraulicOil_FilterCap", radius=0.062, depth=0.11, segments=16, axis="Z",
                    location=(-0.78, 0.58, 1.02), mat_name="crane_signal_red", col=col_ch, parent=root)
    C.make_box_bounds("HydraulicOil_SightGlass", -1.10, -1.06, 0.34, 0.42, 0.62, 0.88,
                      mat_name="galvanized_steel", col=col_ch, parent=root)
    # Braided hydraulic feed line from tank up into crane base
    C.make_tube_path(
        "HydraulicOil_FeedHose",
        [(-0.74, 0.76, 0.88), (-0.74, 0.98, 0.90), (-0.56, 1.15, 1.08)],
        radius=0.024, segments=8, mat_name="hydraulic_hose", col=col_ch, parent=root
    )
    # Lockable steel chain/sling tool box + twin air-brake tanks
    C.make_box_bounds("Chassis_ToolLocker_L", -1.10, -0.44, -1.38, -0.68, 0.48, 0.98,
                      bevel=0.015, mat_name="crane_charcoal", col=col_ch, parent=root)
    C.make_box_bounds("Chassis_ToolLocker_Latch", -1.12, -1.08, -1.08, -0.96, 0.70, 0.78,
                      mat_name="galvanized_steel", col=col_ch, parent=root)
    for iz, az in ((1, 0.84), (2, 0.58)):
        C.make_cylinder(f"AirBrake_Tank_{iz}", radius=0.115, depth=0.66, segments=18, axis="Y",
                        location=(-0.62, -0.32, az), bevel=0.020,
                        mat_name="winch_motor_blue", col=col_ch, parent=root)
        C.make_box_bounds(f"AirBrake_TankMount_{iz}", -0.66, -0.38, -0.44, -0.20, az - 0.04, az + 0.14,
                          mat_name="chassis_steel", col=col_ch, parent=root)

    # Aluminum side cyclist underrun guard rails (both sides between axles)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        gx = sx * 1.16
        for gz, gtag in ((0.46, "Bot"), (0.68, "Top")):
            C.make_box(f"SideGuard_Rail_{stag}_{gtag}", size=(0.035, 2.30, 0.085),
                       location=(gx, -0.30, gz), bevel=0.005,
                       mat_name="aluminum_tank", col=col_ch, parent=root)
        for py in (-1.20, 0.55):
            C.make_beam(f"SideGuard_Strut_{stag}_{py:+.2f}",
                        (sx * 0.43, py, 0.78), (gx, py, 0.57),
                        width=0.045, height=0.045, mat_name="chassis_steel", col=col_ch, parent=root)
            C.make_box(f"SideGuard_Vert_{stag}_{py:+.2f}", size=(0.04, 0.045, 0.30),
                       location=(gx - sx * 0.025, py, 0.57), mat_name="chassis_steel", col=col_ch, parent=root)

    # ---- Flatbed Cargo Body (`LOADER_BED`: Y = -5.20..+0.85, hw = 1.22, floor top Z = 1.28) ----
    # Perimeter steel raves & cross-bearers
    C.make_box_bounds("Flatbed_Underframe_Core", -BED_HW, BED_HW, BED_Y_REAR, BED_Y_FRONT,
                      1.120, 1.210, bevel=0.008, mat_name="galvanized_steel", col=col_bed, parent=root)
    for idx in range(11):
        by = BED_Y_REAR + 0.10 + idx * ((BED_Y_FRONT - BED_Y_REAR - 0.20) / 10.0)
        C.make_box_bounds(f"Flatbed_CrossBearer_{idx+1}", -BED_HW + 0.04, BED_HW - 0.04,
                          by - 0.04, by + 0.04, 1.08, 1.14,
                          mat_name="crane_charcoal", col=col_bed, parent=root)

    # Timber plank deck floor (exact top surface Z = 1.280 m)
    deck = C.make_box_bounds("Flatbed_TimberDeck", -BED_HW + 0.025, BED_HW - 0.025,
                             BED_Y_REAR + 0.025, BED_Y_FRONT - 0.025,
                             1.205, BED_DECK_Z,
                             bevel=0.004, mat_name="timber_deck", col=col_bed, parent=root)
    C.assign_planar_uv(deck.data, axis="Z", u_scale=1.0, v_scale=2.2)

    # Galvanized steel perimeter deck edge rail + lashing D-ring pockets
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        x0, x1 = (-BED_HW, -BED_HW + 0.04) if sx < 0 else (BED_HW - 0.04, BED_HW)
        C.make_box_bounds(f"Flatbed_SideRave_{stag}", x0, x1, BED_Y_REAR, BED_Y_FRONT,
                          1.12, BED_DECK_Z + 0.005, bevel=0.004,
                          mat_name="galvanized_steel", col=col_bed, parent=root)
    C.make_box_bounds("Flatbed_RearRave", -BED_HW, BED_HW, BED_Y_REAR, BED_Y_REAR + 0.045,
                      1.12, BED_DECK_Z + 0.005, bevel=0.004,
                      mat_name="galvanized_steel", col=col_bed, parent=root)

    # Tall Front Headache Rack / Load Guard (height = 1.10 m -> Z = 1.28 .. 2.38, Y = +0.85)
    rack_z0 = BED_DECK_Z
    rack_z1 = BED_DECK_Z + RACK_H  # 2.380 m
    C.make_box_bounds("HeadacheRack_LowerPanel", -BED_HW, BED_HW, BED_Y_FRONT - 0.055, BED_Y_FRONT,
                      rack_z0, rack_z0 + 0.56, bevel=0.006,
                      mat_name="galvanized_steel", col=col_bed, parent=root)
    C.make_box_bounds("HeadacheRack_TopRail", -BED_HW, BED_HW, BED_Y_FRONT - 0.065, BED_Y_FRONT + 0.005,
                      rack_z1 - 0.065, rack_z1, bevel=0.006,
                      mat_name="galvanized_steel", col=col_bed, parent=root)
    C.make_box_bounds("HeadacheRack_MidRail", -BED_HW, BED_HW, BED_Y_FRONT - 0.055, BED_Y_FRONT,
                      rack_z0 + 0.80, rack_z0 + 0.845, bevel=0.004,
                      mat_name="galvanized_steel", col=col_bed, parent=root)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        px0, px1 = (-BED_HW, -BED_HW + 0.07) if sx < 0 else (BED_HW - 0.07, BED_HW)
        C.make_box_bounds(f"HeadacheRack_Post_{stag}", px0, px1, BED_Y_FRONT - 0.065, BED_Y_FRONT + 0.005,
                          rack_z0 - 0.06, rack_z1, bevel=0.006,
                          mat_name="galvanized_steel", col=col_bed, parent=root)
        # Side diagonal gusset bracing rack onto side rave
        C.make_beam(f"HeadacheRack_Gusset_{stag}",
                    (sx * (BED_HW - 0.035), BED_Y_FRONT - 0.03, rack_z0 + 0.52),
                    (sx * (BED_HW - 0.035), BED_Y_FRONT - 0.34, rack_z0 + 0.02),
                    width=0.04, height=0.04, mat_name="galvanized_steel", col=col_bed, parent=root)
    # Vertical steel load-guard bars across upper rack window
    for i in range(9):
        bx = -0.96 + i * 0.24
        C.make_box_bounds(f"HeadacheRack_Bar_{i+1}", bx - 0.016, bx + 0.016,
                          BED_Y_FRONT - 0.045, BED_Y_FRONT - 0.010,
                          rack_z0 + 0.54, rack_z1 - 0.05,
                          mat_name="galvanized_steel", col=col_bed, parent=root)

    # Galvanized Fold-Down Side & Rear Drop-Boards (height = 0.40 m -> Z = 1.28 .. 1.68)
    b_top = BED_DECK_Z + BOARD_H  # 1.680 m
    mid_post_y = -2.18
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        x_in = sx * (BED_HW - 0.035)
        x_out = sx * (BED_HW + 0.005)
        xa, xb = (x_out, x_in) if sx < 0 else (x_in, x_out)
        # Front & rear split drop-board panels
        for sec, (ya, yb) in (("Front", (mid_post_y + 0.035, BED_Y_FRONT - 0.05)),
                              ("Rear",  (BED_Y_REAR + 0.05, mid_post_y - 0.035))):
            C.make_box_bounds(f"DropBoard_{stag}_{sec}", xa, xb, ya, yb,
                              BED_DECK_Z, b_top, bevel=0.005,
                              mat_name="galvanized_steel", col=col_bed, parent=root)
            # Horizontal stiffening ribs on exterior face
            rx = sx * (BED_HW + 0.008)
            for rz in (BED_DECK_Z + 0.13, BED_DECK_Z + 0.27):
                C.make_box(f"DropBoard_Rib_{stag}_{sec}_{rz:.2f}",
                           size=(0.014, abs(yb - ya) - 0.08, 0.026),
                           location=(rx, 0.5 * (ya + yb), rz),
                           mat_name="galvanized_steel", col=col_bed, parent=root)
            # Bottom fold hinges
            for hy in (ya + 0.35, 0.5 * (ya + yb), yb - 0.35):
                C.make_cylinder(f"DropBoard_Hinge_{stag}_{sec}_{hy:+.2f}",
                                radius=0.018, depth=0.09, segments=10, axis="Y",
                                location=(sx * (BED_HW + 0.012), hy, BED_DECK_Z - 0.01),
                                mat_name="dark_steel", col=col_bed, parent=root)
        # Center & rear vertical Kinnegrip stanchion posts + latch handles
        for py, ptag in ((mid_post_y, "Mid"), (BED_Y_REAR + 0.025, "Rear")):
            C.make_box_bounds(f"DropBoard_Post_{stag}_{ptag}", xa - sx * 0.006, xb + sx * 0.006,
                              py - 0.035, py + 0.035, BED_DECK_Z - 0.04, b_top + 0.02,
                              bevel=0.005, mat_name="galvanized_steel", col=col_bed, parent=root)
            C.make_box(f"DropBoard_Latch_{stag}_{ptag}", size=(0.025, 0.032, 0.14),
                       location=(sx * (BED_HW + 0.018), py, BED_DECK_Z + 0.22),
                       mat_name="crane_charcoal", col=col_bed, parent=root)

    # Rear fold-down drop-board
    C.make_box_bounds("DropBoard_Rear", -BED_HW + 0.04, BED_HW - 0.04,
                      BED_Y_REAR - 0.005, BED_Y_REAR + 0.035, BED_DECK_Z, b_top,
                      bevel=0.005, mat_name="galvanized_steel", col=col_bed, parent=root)
    for rz in (BED_DECK_Z + 0.13, BED_DECK_Z + 0.27):
        C.make_box(f"DropBoard_RearRib_{rz:.2f}", size=(2.28, 0.014, 0.026),
                   location=(0.0, BED_Y_REAR - 0.008, rz),
                   mat_name="galvanized_steel", col=col_bed, parent=root)
    for hx in (-0.85, 0.0, 0.85):
        C.make_cylinder(f"DropBoard_RearHinge_{hx:+.2f}", radius=0.018, depth=0.09, segments=10, axis="X",
                        location=(hx, BED_Y_REAR - 0.012, BED_DECK_Z - 0.01),
                        mat_name="dark_steel", col=col_bed, parent=root)

    # ---- Rear Dual-Axle Mudguards & Mudflaps (Y = -3.05..-1.75) ----
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        mx0, mx1 = (-1.245, -0.575) if sx < 0 else (0.575, 1.245)
        # Arched top fender + front & rear vertical drop skirts
        C.make_box_bounds(f"RearMudguard_Top_{stag}", mx0, mx1,
                          AXLE_R_Y - 0.62, AXLE_R_Y + 0.62, 1.045, 1.095,
                          bevel=0.012, mat_name="black_plastic", col=col_bed, parent=root)
        C.make_box_bounds(f"RearMudguard_FrontDrop_{stag}", mx0, mx1,
                          AXLE_R_Y + 0.58, AXLE_R_Y + 0.64, 0.52, 1.07,
                          bevel=0.010, mat_name="black_plastic", col=col_bed, parent=root)
        C.make_box_bounds(f"RearMudguard_RearDrop_{stag}", mx0, mx1,
                          AXLE_R_Y - 0.64, AXLE_R_Y - 0.58, 0.52, 1.07,
                          bevel=0.010, mat_name="black_plastic", col=col_bed, parent=root)
        C.make_box_bounds(f"RearMudflap_{stag}", mx0 + 0.02, mx1 - 0.02,
                          AXLE_R_Y - 0.63, AXLE_R_Y - 0.60, 0.24, 0.54,
                          mat_name="rubber_black", col=col_bed, parent=root)
        # Support brackets tying mudguards to chassis frame rails
        for by in (AXLE_R_Y - 0.56, AXLE_R_Y + 0.56):
            C.make_beam(f"RearMudguard_Stay_{stag}_{by:+.2f}",
                        (sx * 0.43, by, 0.88), (sx * 0.92, by, 1.05),
                        width=0.036, height=0.036, mat_name="chassis_steel", col=col_bed, parent=root)

    # ---- Rear Underrun Protection Bar, ECE Chevron Plates, License Plate & Lamp Clusters ----
    C.make_box_bounds("RearUnderrun_Beam", -1.18, 1.18, BED_Y_REAR + 0.02, BED_Y_REAR + 0.14,
                      0.48, 0.60, bevel=0.008, mat_name="galvanized_steel", col=col_bed, parent=root)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(f"RearUnderrun_Bracket_{stag}",
                    (sx * 0.42, BED_Y_REAR + 0.18, 0.78),
                    (sx * 0.48, BED_Y_REAR + 0.08, 0.54),
                    width=0.075, height=0.095, mat_name="chassis_steel", col=col_bed, parent=root)
        C.make_beam(f"RearUnderrun_Brace_{stag}",
                    (sx * 0.42, BED_Y_REAR + 0.56, 0.78),
                    (sx * 0.48, BED_Y_REAR + 0.10, 0.54),
                    width=0.055, height=0.055, mat_name="chassis_steel", col=col_bed, parent=root)
        # Rear lamp cluster mounting channel
        C.make_box_bounds(f"RearLamp_MountBar_{stag}",
                          sx * 0.42 if sx > 0 else -1.18,
                          1.18 if sx > 0 else sx * 0.42,
                          BED_Y_REAR + 0.02, BED_Y_REAR + 0.12, 0.74, 0.90,
                          mat_name="chassis_steel", col=col_bed, parent=root)
        # Rear lamp housing (X centered at +/-0.92, Y = -5.20, Z = 0.80)
        cx = sx * 0.92
        C.make_box(f"RearLamp_Housing_{stag}", size=(0.48, 0.09, 0.155),
                   location=(cx, BED_Y_REAR + 0.02, 0.80), bevel=0.008,
                   mat_name="black_plastic", col=col_bed, parent=root)
        # Distinct multi-chamber lenses with exact game lamp materials:
        # Outer -> Inner: Blinker, BrakeLight, TailLight, ReverseLight
        C.make_box(f"Blinker_{stag}", size=(0.105, 0.028, 0.122),
                   location=(cx + sx * 0.165, BED_Y_REAR - 0.022, 0.80), bevel=0.004,
                   mat_name=f"Blinker_{stag}", col=col_bed, parent=root)
        C.make_box(f"BrakeLight_{stag}", size=(0.115, 0.028, 0.122),
                   location=(cx + sx * 0.048, BED_Y_REAR - 0.022, 0.80), bevel=0.004,
                   mat_name="BrakeLight", col=col_bed, parent=root)
        C.make_box(f"TailLight_{stag}", size=(0.115, 0.028, 0.122),
                   location=(cx - sx * 0.072, BED_Y_REAR - 0.022, 0.80), bevel=0.004,
                   mat_name="TailLight", col=col_bed, parent=root)
        C.make_box(f"ReverseLight_{stag}", size=(0.085, 0.028, 0.122),
                   location=(cx - sx * 0.175, BED_Y_REAR - 0.022, 0.80), bevel=0.004,
                   mat_name="ReverseLight", col=col_bed, parent=root)
        # Red/white DIN 30710 reflective chevron plate on rear underrun/frame
        C.make_sign_plate(f"RearChevron_{stag}", width=0.52, height=0.12, thickness=0.012,
                          facing="-Y", location=(sx * 0.86, BED_Y_REAR + 0.015, 0.54),
                          mat_name="warning_red_white", col=col_bed, parent=root)

    # Rear German license plate centered between frame rails
    C.make_box("RearPlate_Backing", size=(0.56, 0.03, 0.15),
               location=(0.0, BED_Y_REAR + 0.04, 0.81), mat_name="chassis_steel", col=col_bed, parent=root)
    C.make_sign_plate("LicensePlate_Rear", width=0.52, height=0.115, thickness=0.010,
                      facing="-Y", location=(0.0, BED_Y_REAR + 0.022, 0.81),
                      mat_name="plate_rear_de", col=col_bed, parent=root)


# ---------------------------------------------------------------------------
# Behind-Cab HIAB / Palfinger Hydraulic Knuckle-Boom Loader Crane (Y = +1.45)
# ---------------------------------------------------------------------------

def build_loader_crane_assembly(root):
    """Build the behind-cab loader crane with exact articulated pivots and hydraulics."""
    col_cr = C.get_or_create_collection("06_Loader_Crane_KnuckleBoom")

    # ---- Fixed Crane Base Pedestal & Transverse Outrigger Housing (Y = +1.45) ----
    # Main bolted steel crane base box sitting on subframe rails (Z = 1.02 .. 1.52)
    C.make_box_bounds("CraneBase_MainFrame", -0.60, 0.60, CRANE_Y - 0.36, CRANE_Y + 0.36,
                      1.02, 1.52, bevel=0.016, mat_name="crane_charcoal", col=col_cr, parent=root)
    # Bolted side mounting wings & diagonal gussets onto chassis rails
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box_bounds(f"CraneBase_MountFlange_{stag}",
                          sx * 0.43 - 0.06, sx * 0.43 + 0.06,
                          CRANE_Y - 0.48, CRANE_Y + 0.48, 0.98, 1.16,
                          bevel=0.008, mat_name="crane_signal_red", col=col_cr, parent=root)
        # Twin hydraulic rack-and-pinion slewing cylinder housings integrated into lower base
        C.make_cylinder(f"CraneBase_SlewCyl_{stag}", radius=0.095, depth=0.92, segments=16, axis="X",
                        location=(0.0, CRANE_Y + sx * 0.24, 1.24), bevel=0.010,
                        mat_name="crane_charcoal", col=col_cr, parent=root)

    # Transverse square-tube outrigger beam housing (X = -1.20..+1.20, Y = 1.45 +/- 0.18, Z = 0.68..1.04)
    C.make_box_bounds("CraneBase_OutriggerHousing", -1.20, 1.20,
                      CRANE_Y - 0.18, CRANE_Y + 0.18, 0.68, 1.04,
                      bevel=0.012, mat_name="crane_charcoal", col=col_cr, parent=root)
    # Signal-red collar frames & DIN red/white hazard stripes at housing ends
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        hx = sx * 1.17
        C.make_box(f"OutrigHousing_Collar_{stag}", size=(0.07, 0.38, 0.38),
                   location=(hx, CRANE_Y, 0.86), bevel=0.008,
                   mat_name="crane_signal_red", col=col_cr, parent=root)
        C.make_sign_plate(f"OutrigHousing_Stripe_{stag}", width=0.28, height=0.26, thickness=0.010,
                          facing="+Y", location=(sx * 0.94, CRANE_Y + 0.184, 0.86),
                          mat_name="warning_red_white", col=col_cr, parent=root)

    # Dual Side Hydraulic Control Valve Banks + 4 Control Levers + Emergency Stop (L & R)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        vx = sx * 1.16
        # Support pedestal tying valve bank to outrigger housing
        C.make_box(f"ValveBank_Pedestal_{stag}", size=(0.14, 0.38, 0.32),
                   location=(vx, CRANE_Y, 1.12), bevel=0.010,
                   mat_name="crane_charcoal", col=col_cr, parent=root)
        # Cast-iron multi-spool valve block
        C.make_box(f"ValveBank_Manifold_{stag}", size=(0.16, 0.44, 0.16),
                   location=(vx + sx * 0.04, CRANE_Y, 1.30), bevel=0.008,
                   mat_name="forged_steel", col=col_cr, parent=root)
        # Protective steel guard hoop over controls
        C.make_box(f"ValveBank_GuardTop_{stag}", size=(0.04, 0.50, 0.03),
                   location=(vx + sx * 0.14, CRANE_Y, 1.56), mat_name="crane_signal_red", col=col_cr, parent=root)
        for dy_g in (-0.24, 0.24):
            C.make_box(f"ValveBank_GuardPost_{stag}_{dy_g:+.2f}", size=(0.18, 0.03, 0.30),
                       location=(vx + sx * 0.06, CRANE_Y + dy_g, 1.43),
                       mat_name="crane_signal_red", col=col_cr, parent=root)
        # 4 distinct hydraulic spool control levers with ergonomic black knobs
        for k in range(4):
            ly = CRANE_Y - 0.15 + k * 0.10
            C.make_rod(f"ControlLever_{stag}_{k+1}",
                       (vx + sx * 0.08, ly, 1.34),
                       (vx + sx * 0.16, ly, 1.52),
                       radius=0.009, segments=8, mat_name="chrome", col=col_cr, parent=root)
            C.make_cylinder(f"ControlKnob_{stag}_{k+1}", radius=0.019, depth=0.036, segments=12, axis="Z",
                            location=(vx + sx * 0.16, ly, 1.53), bevel=0.008,
                            mat_name="black_plastic", col=col_cr, parent=root)
        # Red emergency-stop mushroom button + pressure gauge dial
        C.make_cylinder(f"EStop_Button_{stag}", radius=0.026, depth=0.032, segments=14, axis="X",
                        location=(vx + sx * 0.13, CRANE_Y + 0.18, 1.32), bevel=0.006,
                        mat_name="lever_red", col=col_cr, parent=root)
        C.make_cylinder(f"HydGauge_{stag}", radius=0.032, depth=0.025, segments=14, axis="X",
                        location=(vx + sx * 0.13, CRANE_Y - 0.18, 1.32),
                        mat_name="galvanized_steel", col=col_cr, parent=root)
        # Load chart plaque on side of crane base
        C.make_sign_plate(f"CraneBase_Chart_{stag}", width=0.38, height=0.20, thickness=0.010,
                          facing="-X" if sx < 0 else "+X",
                          location=(sx * 0.608, CRANE_Y, 1.34),
                          mat_name="sign_14tm", col=col_cr, parent=root)

    # ---- Articulated Outriggers (`Outrigger_L`, `Outrigger_R`) & Jacks (`Jack_L`, `Jack_R`) ----
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        # Outrigger beam pivot sits at padIn = +/-1.20, Y = +1.45, Z = 0.85
        outrig = C.make_empty(f"Outrigger_{stag}", location=(sx * OUTRIG_PAD_IN, CRANE_Y, OUTRIG_Z),
                              col=col_cr, parent=root, size=0.22)
        # Telescoping rectangular steel beam reaching inward into housing (+1.35 m for L, -1.35 m for R)
        bx0, bx1 = (0.0, 1.35) if sx < 0 else (-1.35, 0.0)
        beam_obj = C.make_box_bounds(
            f"OutriggerBeam_{stag}", bx0, bx1, -0.115, 0.115, -0.125, 0.125,
            bevel=0.010, mat_name="crane_orange_yellow", col=col_cr, parent=outrig
        )
        # Hazard stripe panel along outer face of beam
        C.make_sign_plate(f"OutriggerBeam_Hazard_{stag}", width=0.95, height=0.18, thickness=0.008,
                          facing="+Y", location=(-sx * 0.58, 0.118, 0.0),
                          mat_name="hazard_yellow_black", col=col_cr, parent=outrig, u_scale=2.0)
        # Outer welded stabilizer leg housing barrel at local X = 0
        C.make_box_bounds(f"OutriggerHead_{stag}", -0.13, 0.13, -0.14, 0.14, -0.15, 0.22,
                          bevel=0.012, mat_name="crane_charcoal", col=col_cr, parent=outrig)
        C.make_cylinder(f"OutriggerLegBarrel_{stag}", radius=0.095, depth=0.62, segments=20, axis="Z",
                        location=(0.0, 0.0, 0.02), bevel=0.010,
                        mat_name="crane_orange_yellow", col=col_cr, parent=outrig)
        C.make_cylinder(f"OutriggerLegCap_{stag}", radius=0.105, depth=0.06, segments=20, axis="Z",
                        location=(0.0, 0.0, 0.34), bevel=0.008,
                        mat_name="crane_signal_red", col=col_cr, parent=outrig)
        C.make_cylinder(f"OutriggerLegCollar_{stag}", radius=0.102, depth=0.05, segments=20, axis="Z",
                        location=(0.0, 0.0, -0.28), bevel=0.006,
                        mat_name="crane_charcoal", col=col_cr, parent=outrig)

        # Vertical Hydraulic Stabilizer Jack (`Jack_L`, `Jack_R`) — child of `Outrigger_*`!
        # Positioned at local Z = -(OUTRIG_Z - JACK_CLEARANCE) = -0.35 -> world Z = 0.50 m (exact clearance!)
        jack = C.make_empty(f"Jack_{stag}", location=(0.0, 0.0, -(OUTRIG_Z - JACK_CLEARANCE)),
                            col=col_cr, parent=outrig, size=0.16)
        # Thick polished chrome piston rod extending UP inside the barrel (local Z = 0.06 .. 0.88)
        C.make_cylinder(f"JackRod_{stag}", radius=0.058, depth=0.82, segments=18, axis="Z",
                        location=(0.0, 0.0, 0.47), mat_name="chrome", col=col_cr, parent=jack)
        # Forged ball-socket ankle joint
        C.make_cylinder(f"JackAnkle_{stag}", radius=0.082, depth=0.075, segments=16, axis="Z",
                        location=(0.0, 0.0, 0.085), bevel=0.012,
                        mat_name="forged_steel", col=col_cr, parent=jack)
        # Heavy square ground stabilizer footpad (sole at local Z = 0.000 -> world Z = 0.50 m retracted, 0.00 m extended!)
        C.make_box_bounds(f"JackPad_{stag}", -0.22, 0.22, -0.22, 0.22, 0.000, 0.062,
                          bevel=0.010, mat_name="pad_steel_black", col=col_cr, parent=jack)
        C.make_box_bounds(f"JackPad_TopRib_{stag}", -0.16, 0.16, -0.16, 0.16, 0.055, 0.082,
                          bevel=0.005, mat_name="crane_orange_yellow", col=col_cr, parent=jack)

    # ---- Slewing Column (`Turret`) at (0, +1.45, 0), rotating about +Z ----
    turret = C.make_empty("Turret", location=(0.0, CRANE_Y, 0.0), col=col_cr, parent=root, size=0.28)

    # Heavy slewing bearing ring & bolted turret flange (Z = 1.48 .. 1.64)
    C.make_cylinder("Turret_SlewRing", radius=0.41, depth=0.14, segments=28, axis="Z",
                    location=(0.0, 0.0, 1.56), bevel=0.010,
                    mat_name="forged_steel", col=col_cr, parent=turret)
    C.make_cylinder("Turret_ColumnBase", radius=0.33, r_top=0.29, depth=0.34, segments=24, axis="Z",
                    location=(0.0, 0.0, 1.76), bevel=0.012,
                    mat_name="crane_charcoal", col=col_cr, parent=turret)
    # Main welded box-section crane slewing column rising to inner-boom pivot (Z = 1.62 .. 2.22)
    C.make_box_bounds("Turret_ColumnMast", -0.26, 0.26, -0.26, 0.24, 1.62, 2.22,
                      bevel=0.018, mat_name="crane_orange_yellow", col=col_cr, parent=turret)
    # Twin heavy clevis ears holding InnerBoom pin at (0, +0.15, 1.95)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        ex0, ex1 = (-0.28, -0.19) if sx < 0 else (0.19, 0.28)
        C.make_box_bounds(f"Turret_PivotEar_{stag}", ex0, ex1, -0.12, PIN_A + 0.16, PIN_Z - 0.22, PIN_Z + 0.22,
                          bevel=0.014, mat_name="crane_orange_yellow", col=col_cr, parent=turret)
    # Hardened main boom pivot pin + retainer caps
    C.make_cylinder("Turret_MainPivotPin", radius=0.068, depth=0.60, segments=20, axis="X",
                    location=(0.0, PIN_A, PIN_Z), bevel=0.008,
                    mat_name="forged_steel", col=col_cr, parent=turret)
    # Lower lift-cylinder clevis lug jutting forward from column base at (0, +0.36, 1.48)
    C.make_box_bounds("Turret_LiftCylClevis", -0.17, 0.17, 0.16, 0.44, 1.38, 1.62,
                      bevel=0.010, mat_name="crane_charcoal", col=col_cr, parent=turret)
    C.make_cylinder("Turret_LiftCylPin", radius=0.048, depth=0.38, segments=16, axis="X",
                    location=(0.0, 0.36, 1.48), bevel=0.006,
                    mat_name="forged_steel", col=col_cr, parent=turret)
    # Rear hydraulic rotary manifold & flexible hose loop up column
    C.make_box_bounds("Turret_HydManifold", -0.16, 0.16, -0.34, -0.22, 1.68, 2.02,
                      bevel=0.008, mat_name="crane_charcoal", col=col_cr, parent=turret)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_tube_path(
            f"Turret_HydHose_{stag}",
            [(sx * 0.11, -0.28, 1.72), (sx * 0.26, -0.20, 1.88), (sx * 0.24, 0.08, 2.05)],
            radius=0.017, segments=8, mat_name="hydraulic_hose", col=col_cr, parent=turret
        )

    # Articulated Main Lift Hydraulic Cylinder (`LiftCyl_Pivot` + `LiftCyl_Rod`)
    # Built along local +Z from lower clevis (0, 0.36, 1.48) toward InnerBoom lug (0, 0.92, 1.72) at rest!
    lift_a = Vector((0.0, 0.36, 1.48))
    lift_b = Vector((0.0, 0.92, 1.72))
    lift_dir = (lift_b - lift_a).normalized()
    lift_rot = lift_dir.to_track_quat("Z", "X").to_euler()
    lift_piv = C.make_empty("LiftCyl_Pivot", location=lift_a, rotation=lift_rot, col=col_cr, parent=turret, size=0.14)
    C.make_cylinder("LiftCyl_Barrel", radius=0.095, depth=0.58, segments=20, axis="Z",
                    location=(0.0, 0.0, 0.29), bevel=0.010,
                    mat_name="crane_signal_red", col=col_cr, parent=lift_piv)
    C.make_cylinder("LiftCyl_Gland", radius=0.104, depth=0.055, segments=20, axis="Z",
                    location=(0.0, 0.0, 0.57), bevel=0.006,
                    mat_name="crane_charcoal", col=col_cr, parent=lift_piv)
    lift_rod = C.make_empty("LiftCyl_Rod", location=(0.0, 0.0, (lift_b - lift_a).length), col=col_cr, parent=lift_piv, size=0.10)
    C.make_cylinder("LiftCyl_PistonRod", radius=0.056, depth=0.56, segments=18, axis="Z",
                    location=(0.0, 0.0, -0.28), mat_name="chrome", col=col_cr, parent=lift_rod)
    C.make_cylinder("LiftCyl_RodEye", radius=0.068, depth=0.16, segments=16, axis="X",
                    location=(0.0, 0.0, 0.0), bevel=0.006,
                    mat_name="crane_charcoal", col=col_cr, parent=lift_rod)

    # ---- `InnerBoom` (child of `Turret`, pivoted at (0, +0.15, +1.95), extending +Y length 2.15 m) ----
    inner = C.make_empty("InnerBoom", location=(0.0, PIN_A, PIN_Z), col=col_cr, parent=turret, size=0.24)
    # Tapered welded box-section inner boom arm (Y = -0.18 .. +2.15)
    C.make_tapered_box("InnerBoom_MainBox", y0=-0.18, y1=INNER_LEN + 0.06,
                       w0=0.35, h0=0.42, w1=0.30, h1=0.35,
                       bevel=0.016, mat_name="crane_orange_yellow", col=col_cr, parent=inner)
    # Side reinforcement plates + HIAB/Palfinger black/red branding decal
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_sign_plate(f"InnerBoom_LogoPlate_{stag}", width=1.15, height=0.22, thickness=0.008,
                          facing="-X" if sx < 0 else "+X",
                          location=(sx * 0.168, 1.05, 0.01),
                          mat_name="sign_kran_brand", col=col_cr, parent=inner)
        # Side hydraulic steel pipes & flexible hoses clamped along InnerBoom
        C.make_tube_path(
            f"InnerBoom_HydLine_{stag}",
            [(sx * 0.185, 0.05, 0.10), (sx * 0.185, 1.05, 0.10), (sx * 0.175, INNER_LEN - 0.10, 0.14)],
            radius=0.015, segments=8, mat_name="hydraulic_hose", col=col_cr, parent=inner
        )
    # Lower lift-cylinder anchor clevis under InnerBoom at local (0, 0.77, -0.23)
    C.make_box_bounds("InnerBoom_LiftLug", -0.14, 0.14, 0.65, 0.90, -0.32, -0.16,
                      bevel=0.008, mat_name="crane_charcoal", col=col_cr, parent=inner)
    C.make_cylinder("InnerBoom_LiftLugPin", radius=0.042, depth=0.32, segments=14, axis="X",
                    location=(0.0, 0.77, -0.23), mat_name="forged_steel", col=col_cr, parent=inner)
    # Underside folding-cylinder anchor clevis on InnerBoom at local (0, 0.65, -0.25)
    # (Underside HIAB/Palfinger kinematics: retracts cleanly inside fold at -166 deg without crossing steel!)
    C.make_box_bounds("InnerBoom_FoldLug", -0.13, 0.13, 0.54, 0.76, -0.32, -0.16,
                      bevel=0.008, mat_name="crane_charcoal", col=col_cr, parent=inner)
    C.make_cylinder("InnerBoom_FoldLugPin", radius=0.038, depth=0.30, segments=14, axis="X",
                    location=(0.0, 0.65, -0.25), mat_name="forged_steel", col=col_cr, parent=inner)
    # Heavy knuckle-joint pin & cheek bosses at InnerBoom tip (0, +2.15, 0)
    C.make_cylinder("InnerBoom_KnucklePin", radius=0.072, depth=0.46, segments=20, axis="X",
                    location=(0.0, INNER_LEN, 0.0), bevel=0.008,
                    mat_name="forged_steel", col=col_cr, parent=inner)

    # Articulated Folding Hydraulic Cylinder (`FoldCyl_Pivot` + `FoldCyl_Rod`) on underside of InnerBoom
    # Connects InnerBoom underside lug (0, 0.65, -0.25) to OuterBoom underside lug (0, 2.15 + 0.52, -0.08)
    fold_a = Vector((0.0, 0.65, -0.25))
    fold_b = Vector((0.0, INNER_LEN + 0.52, -0.08))
    fold_dir = (fold_b - fold_a).normalized()
    fold_rot = fold_dir.to_track_quat("Z", "X").to_euler()
    fold_piv = C.make_empty("FoldCyl_Pivot", location=fold_a, rotation=fold_rot, col=col_cr, parent=inner, size=0.14)
    C.make_cylinder("FoldCyl_Barrel", radius=0.078, depth=1.08, segments=20, axis="Z",
                    location=(0.0, 0.0, 0.54), bevel=0.010,
                    mat_name="crane_signal_red", col=col_cr, parent=fold_piv)
    C.make_cylinder("FoldCyl_Gland", radius=0.086, depth=0.05, segments=20, axis="Z",
                    location=(0.0, 0.0, 1.07), bevel=0.006,
                    mat_name="crane_charcoal", col=col_cr, parent=fold_piv)
    fold_rod = C.make_empty("FoldCyl_Rod", location=(0.0, 0.0, (fold_b - fold_a).length), col=col_cr, parent=fold_piv, size=0.10)
    C.make_cylinder("FoldCyl_PistonRod", radius=0.046, depth=1.00, segments=18, axis="Z",
                    location=(0.0, 0.0, -0.50), mat_name="chrome", col=col_cr, parent=fold_rod)
    C.make_cylinder("FoldCyl_RodEye", radius=0.056, depth=0.16, segments=16, axis="X",
                    location=(0.0, 0.0, 0.0), bevel=0.006,
                    mat_name="crane_charcoal", col=col_cr, parent=fold_rod)

    # ---- `OuterBoom` (child of `InnerBoom`, pivoted at (0, +2.15, 0), base length 2.70 m along +Y) ----
    outer = C.make_empty("OuterBoom", location=(0.0, INNER_LEN, 0.0), col=col_cr, parent=inner, size=0.24)
    # Heavy welded rectangular outer boom sleeve (Y = -0.32 .. +2.70)
    C.make_tapered_box("OuterBoom_MainSleeve", y0=-0.32, y1=OUTER_LEN,
                       w0=0.33, h0=0.38, w1=0.31, h1=0.35,
                       bevel=0.014, mat_name="crane_orange_yellow", col=col_cr, parent=outer)
    # Underside folding-cylinder anchor clevis on OuterBoom at local (0, +0.52, -0.08)
    C.make_box_bounds("OuterBoom_FoldLug", -0.14, 0.14, 0.40, 0.64, -0.24, -0.02,
                      bevel=0.008, mat_name="crane_charcoal", col=col_cr, parent=outer)
    C.make_cylinder("OuterBoom_FoldLugPin", radius=0.038, depth=0.32, segments=14, axis="X",
                    location=(0.0, 0.52, -0.08), mat_name="forged_steel", col=col_cr, parent=outer)
    # Twin knuckle straddle cheek plates around (0, 0, 0)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        cx0, cx1 = (-0.21, -0.15) if sx < 0 else (0.15, 0.21)
        C.make_box_bounds(f"OuterBoom_KnuckleCheek_{stag}", cx0, cx1, -0.18, 0.22, -0.18, 0.18,
                          bevel=0.010, mat_name="crane_orange_yellow", col=col_cr, parent=outer)
    # Front sleeve reinforcement collar with bronze wear-pads & red accent ring
    C.make_box_bounds("OuterBoom_TipCollar", -0.175, 0.175, OUTER_LEN - 0.18, OUTER_LEN + 0.01,
                      -0.195, 0.195, bevel=0.008, mat_name="crane_signal_red", col=col_cr, parent=outer)
    C.make_box_bounds("OuterBoom_WearPad", -0.145, 0.145, OUTER_LEN - 0.06, OUTER_LEN + 0.025,
                      -0.172, 0.172, mat_name="bronze_wear_pad", col=col_cr, parent=outer)
    # External telescopic hydraulic extension cylinder mounted cleanly along side of OuterBoom
    C.make_cylinder("OuterBoom_ExtHydCyl", radius=0.038, depth=2.00, segments=14, axis="Y",
                    location=(0.0, 1.45, 0.205), bevel=0.006,
                    mat_name="crane_charcoal", col=col_cr, parent=outer)
    for my in (0.55, 2.35):
        C.make_box(f"OuterBoom_ExtCylBracket_{my:.2f}", size=(0.14, 0.08, 0.09),
                   location=(0.0, my, 0.18), mat_name="crane_charcoal", col=col_cr, parent=outer)
    # High-visibility capacity & brand plates on OuterBoom sides
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_sign_plate(f"OuterBoom_CapPlate_{stag}", width=0.58, height=0.22, thickness=0.008,
                          facing="-X" if sx < 0 else "+X",
                          location=(sx * 0.165, 1.35, 0.0),
                          mat_name="sign_14tm", col=col_cr, parent=outer)

    # ---- Nested Telescopic Extensions (`BoomExt_1`, `BoomExt_2`, `BoomExt_3`) ----
    # ALL 3 are direct children of `OuterBoom` (exact match to `ExpVehicleRig::setCraneState("loader")`:
    #   boomExts_[i].position.z = basePos.z - p.ext * 1.75 * (i + 1)  in glTF -> +Y in Blender!)
    ext_specs = [
        ("BoomExt_1", OUTER_LEN - 0.20, 0.255, 0.295, "crane_orange_yellow"),
        ("BoomExt_2", OUTER_LEN - 0.10, 0.205, 0.238, "crane_orange_yellow"),
        ("BoomExt_3", OUTER_LEN - 0.00, 0.155, 0.182, "crane_signal_red"),
    ]
    ext_len = OUTER_LEN - 0.35  # 2.35 m telescoping tube length (stays overlapping even at full 1.75 m stroke!)
    for idx, (ename, base_y, bw, bh, mat_n) in enumerate(ext_specs):
        epiv = C.make_empty(ename, location=(0.0, base_y, 0.0), col=col_cr, parent=outer, size=0.16)
        C.make_box_bounds(f"{ename}_Tube", -bw * 0.5, bw * 0.5, -ext_len, 0.0,
                          -bh * 0.5, bh * 0.5, bevel=0.009,
                          mat_name=mat_n, col=col_cr, parent=epiv)
        # Front collar band & bronze wear pad
        C.make_box_bounds(f"{ename}_TipBand", -bw * 0.5 - 0.008, bw * 0.5 + 0.008, -0.09, 0.01,
                          -bh * 0.5 - 0.008, bh * 0.5 + 0.008, bevel=0.005,
                          mat_name="crane_charcoal", col=col_cr, parent=epiv)

        if idx == 2:
            # BoomExt_3 tip head: welded steel hook clevis, cross-pin, forged bow shackle & safety hook!
            C.make_box_bounds("BoomTip_HeadCap", -0.088, 0.088, -0.04, 0.08, -0.10, 0.10,
                              bevel=0.008, mat_name="crane_charcoal", col=col_cr, parent=epiv)
            for sx, stag in ((-1.0, "L"), (1.0, "R")):
                C.make_box_bounds(f"BoomTip_HookEar_{stag}",
                                  sx * 0.068 - 0.016, sx * 0.068 + 0.016,
                                  -0.08, 0.08, -0.24, -0.06,
                                  bevel=0.005, mat_name="forged_steel", col=col_cr, parent=epiv)
            C.make_cylinder("BoomTip_ShacklePin", radius=0.022, depth=0.20, segments=14, axis="X",
                            location=(0.0, 0.0, -0.19), mat_name="chrome", col=col_cr, parent=epiv)
            # Forged bow shackle + compact swivel hook eye hanging cleanly at boom tip
            C.make_tube_path(
                "BoomTip_BowShackle",
                [(-0.042, 0.0, -0.19), (-0.056, 0.0, -0.25), (-0.036, 0.0, -0.31),
                 (0.0, 0.0, -0.33), (0.036, 0.0, -0.31), (0.056, 0.0, -0.25), (0.042, 0.0, -0.19)],
                radius=0.016, segments=10, mat_name="crane_signal_red", col=col_cr, parent=epiv
            )
            C.make_cylinder("BoomTip_SwivelCollar", radius=0.032, depth=0.055, segments=14, axis="Z",
                            location=(0.0, 0.0, -0.345), bevel=0.005,
                            mat_name="forged_steel", col=col_cr, parent=epiv)
            # Forged C-hook body + spring safety latch
            C.make_tube_path(
                "BoomTip_HookCurve",
                [(0.0, 0.0, -0.365), (0.0, 0.0, -0.41), (0.0, -0.055, -0.46),
                 (0.0, -0.045, -0.535), (0.0, 0.020, -0.560), (0.0, 0.072, -0.525),
                 (0.0, 0.080, -0.468)],
                radius=0.020, segments=10, mat_name="crane_orange_yellow", col=col_cr, parent=epiv
            )
            C.make_beam("BoomTip_SafetyLatch", (0.0, -0.008, -0.412), (0.0, 0.070, -0.472),
                        width=0.012, height=0.014, mat_name="crane_signal_red", col=col_cr, parent=epiv)


# ---------------------------------------------------------------------------
# Build Entrypoint
# ---------------------------------------------------------------------------

def build():
    root = adapt_actros_cab_and_wheels()
    build_chassis_and_flatbed(root)
    build_loader_crane_assembly(root)
    bpy.context.view_layer.update()

    # Export clean GLB BEFORE adding studio floor/lights/cameras!
    C.export_clean_glb("loader_crane_truck.glb")

    # Attach studio lighting & camera for standalone Blender preview & render_checks.py
    C.setup_studio(
        cam_loc=(-10.8, 7.6, 3.8),
        cam_tgt=(0.0, -0.3, 1.75),
        lens=36.0,
        floor_size=48.0,
        light_scale=1.25,
        clip_end=180.0,
        sky_mode="studio",
    )
    C.save_blend("loader_crane_truck.blend")

    # Run immediate BVH + bounds check
    C.run_world_space_bvh_audit("loader_crane_truck")


if __name__ == "__main__":
    build()

# SPDX-License-Identifier: AGPL-3.0-only
"""
Build the classic German Liebherr EC-B / Wolff top-slewing lattice tower crane
(`tower_crane`), 50 m jib, 30 m lattice mast, 6 t capacity, matching
`TOWER_GEOMETRY` and `TOWER_CRANE` (`src/sim/crane.h` / `src/render/crane.cpp`):
  - 4 precast concrete foundation pad blocks at (+/-2.5, +/-2.5), Z = 0.00..0.30 m
  - Heavy welded steel X-cross undercarriage base (Z = 0.30..0.85 m) + two layers
    of stacked central concrete ballast blocks (Z = 0.85..2.60 m, +/-2.45 m) with
    forged lifting eyes
  - Yellow steel lattice mast (1.70 x 1.70 m, Z = 0.85..30.00 m): foot section +
    9 bolted lattice sections with alternating K/diagonal bracing, dark bolted
    flange joints, internal galvanized vertical ladder with safety hoops & rest
    platforms every 3 sections
  - Slewing ring at Z = 30.00..30.34 m
  - Articulated pivots matching `src/render/expvehicle.cpp`:
      `Turret` (pivoted at (0, 0, 0), rotates about +Z)
        -> upper slewing platform, panoramic glazed operator cab on the RIGHT
           (X = +0.95..+2.45, Y = +0.30..+2.60, Z = 29.80..32.15, cabEye at
           (+1.75, +1.60, 31.30)) with visible interior seat, dual joysticks &
           LMI display, A-frame cathead (Z = 30.85..39.20) with steel pendant
           tie-rods to jib (Y = +22, +38) and counter-jib (Y = -14.4), 50 m
           triangular lattice jib (+Y) with load capacity sign plates & red
           aviation obstruction lights, counter-jib (-Y to -15.0 m) with
           galvanized mesh walkway, safety handrails, hoist winch/motor/gearbox,
           and 4 red-striped concrete counterweight slabs
      `Trolley` (child of `Turret`, pivoted at (0, 0, 0), slides along +Y)
      `Anemometer` (child of `Turret`, pivoted at (0, 0, 40.60), rotates about +Z)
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

# Exact game physics constants (Blender frame: +Y = jib forward, +X = right, +Z = up)
FOOT_XY = 2.500
MAST_HALF = 0.850        # TOWER_GEOMETRY.mastWidth / 2 = 1.70 / 2
MAST_TOP = 30.000        # TOWER_GEOMETRY.mastTop
SHEAVE_Z = 31.000        # TOWER_GEOMETRY.sheave
JIB_Z = 31.300           # JIB_Y = sheave + 0.30
JIB_TOP = 32.900         # JIB_Y + 1.60
JIB_HALF = 0.600         # JIB_HALF
JIB_LEN = 50.000         # TOWER_GEOMETRY.jibLength
CJ_LEN = 15.000          # TOWER_GEOMETRY.counterJib
APEX_Z = 39.200          # Cathead apex
ANEMO_Z = 40.600         # APEX + 1.40


# ---------------------------------------------------------------------------
# 1. Foundation Pads, Steel X-Cross Undercarriage & Stacked Central Ballast
# ---------------------------------------------------------------------------

def build_foundation_and_ballast(root, col):
    """Build 4 concrete foundation pads (Z=0..0.30), X-cross steel base, and central ballast."""
    # 4 concrete foundation pads at (+/-2.5, +/-2.5), Z = 0.000 .. 0.300 m
    pad_steel = C.MeshBatch()
    for idx, (fx, fy) in enumerate(((-FOOT_XY, -FOOT_XY), (FOOT_XY, -FOOT_XY),
                                    (FOOT_XY, FOOT_XY), (-FOOT_XY, FOOT_XY))):
        C.make_box_bounds(
            f"FoundationPad_{idx+1}", fx - 0.75, fx + 0.75, fy - 0.75, fy + 0.75,
            0.000, 0.300, bevel=0.024, bevel_segs=2,
            mat_name="concrete_ballast", col=col, parent=root, box_uv_scale=0.55
        )
        # Heavy steel anchor baseplate & 4 corner anchor bolt studs + jacking foot
        pad_steel.add_box(fx - 0.42, fx + 0.42, fy - 0.42, fy + 0.42, 0.295, 0.345)
        for bx in (-0.32, 0.32):
            for by in (-0.32, 0.32):
                pad_steel.add_cyl((fx + bx, fy + by, 0.365), 0.028, 0.06, axis="Z", segments=6)
        # Ballast retention corner guide posts
        pad_steel.add_cyl((fx * 0.90, fy * 0.90, 0.94), 0.065, 0.48, axis="Z", segments=10)
    pad_steel.build("Foundation_AnchorHardware", mat_name="dark_steel", col=col, parent=root)

    # Heavy steel X-cross undercarriage girders (Z = 0.30 .. 0.85)
    cross_steel = C.MeshBatch()
    for (ax, ay, bx, by) in ((-FOOT_XY, -FOOT_XY, FOOT_XY, FOOT_XY),
                             (-FOOT_XY, FOOT_XY, FOOT_XY, -FOOT_XY)):
        # Main welded I-girder web + top/bottom flanges
        cross_steel.add_bar((ax, ay, 0.575), (bx, by, 0.575), width=0.22, height=0.48)
        cross_steel.add_bar((ax, ay, 0.820), (bx, by, 0.820), width=0.52, height=0.065)
        cross_steel.add_bar((ax, ay, 0.335), (bx, by, 0.335), width=0.52, height=0.065)
        # Side web stiffener ribs along each diagonal arm
        d = Vector((bx - ax, by - ay, 0.0))
        length = d.length
        u = d.normalized()
        perp = Vector((-u.y, u.x, 0.0))
        for t in (0.14, 0.26, 0.74, 0.86):
            pt = Vector((ax, ay, 0.575)) + u * (t * length)
            cross_steel.add_bar(pt - perp * 0.24, pt + perp * 0.24, width=0.05, height=0.46)
    # Central welded box plinth & diagonal mast-foot gussets
    cross_steel.add_box(-1.12, 1.12, -1.12, 1.12, 0.30, 0.86)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cross_steel.add_bar((sx * 1.45, sy * 1.45, 0.82), (sx * 0.85, sy * 0.85, 1.42),
                                width=0.14, height=0.14)
    cross_steel.build("Undercarriage_XCross_Steel", mat_name="dark_steel", col=col, parent=root)

    # Stacked concrete central ballast blocks (2 layers, Z = 0.85 .. 2.60, +/-2.45 m)
    bl = 2.45
    eye_batch = C.MeshBatch()
    shim_batch = C.MeshBatch()
    for layer_idx, (z0, z1) in enumerate(((0.85, 1.71), (1.725, 2.59))):
        blocks = [
            (f"Ballast_L{layer_idx+1}_Front", -bl, bl, 1.15, bl),
            (f"Ballast_L{layer_idx+1}_Rear",  -bl, bl, -bl, -1.15),
            (f"Ballast_L{layer_idx+1}_Left",  -bl, -1.15, -1.14, 1.14),
            (f"Ballast_L{layer_idx+1}_Right",  1.15, bl, -1.14, 1.14),
        ]
        for bname, x0, x1, y0, y1 in blocks:
            C.make_box_bounds(
                bname, x0, x1, y0, y1, z0, z1, bevel=0.025, bevel_segs=2,
                mat_name="concrete_ballast", col=col, parent=root, box_uv_scale=0.50
            )
            cx = 0.5 * (x0 + x1)
            cy = 0.5 * (y0 + y1)
            # Inter-layer steel bearing shims so upper blocks contact lower blocks cleanly (0 floating!)
            if layer_idx == 1:
                for ox in (-0.45, 0.45):
                    sx_p = cx + (ox if abs(x1 - x0) > 2.0 else 0.0)
                    sy_p = cy + (ox if abs(y1 - y0) > 2.0 else 0.0)
                    shim_batch.add_box(sx_p - 0.14, sx_p + 0.14, sy_p - 0.14, sy_p + 0.14, 1.69, 1.75)
            # Forged steel lifting eye loops on top of upper ballast slabs
            if layer_idx == 1:
                for off in (-0.55, 0.55):
                    ex = cx + (off if abs(x1 - x0) > 2.0 else 0.0)
                    ey = cy + (off if abs(y1 - y0) > 2.0 else 0.0)
                    eye_batch.add_box(ex - 0.07, ex + 0.07, ey - 0.025, ey + 0.025, z1 - 0.03, z1 + 0.09)
                    eye_batch.add_box(ex - 0.07, ex - 0.035, ey - 0.025, ey + 0.025, z1 + 0.07, z1 + 0.15)
                    eye_batch.add_box(ex + 0.035, ex + 0.07, ey - 0.025, ey + 0.025, z1 + 0.07, z1 + 0.15)
                    eye_batch.add_box(ex - 0.07, ex + 0.07, ey - 0.025, ey + 0.025, z1 + 0.12, z1 + 0.16)
    shim_batch.build("Ballast_InterLayerShims", mat_name="dark_steel", col=col, parent=root)
    eye_batch.build("Ballast_LiftingEyes", mat_name="forged_steel", col=col, parent=root)

    # Corner DIN red/white hazard bumper plates on ballast stack
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_sign_plate(
            f"Ballast_WarningFront_{stag}", width=1.10, height=0.22, thickness=0.014,
            facing="+Y", location=(sx * 1.75, bl + 0.012, 1.28),
            mat_name="warning_red_white", col=col, parent=root, u_scale=2.0
        )


# ---------------------------------------------------------------------------
# 2. Yellow Steel Lattice Mast (1.70 x 1.70 m, Z = 0.85 .. 30.00 m)
# ---------------------------------------------------------------------------

def build_lattice_mast(root, col):
    """Build 9-section bolted lattice mast with K/diagonal bracing, internal ladder, hoops & rest decks."""
    mw = MAST_HALF   # 0.85 m
    c = 0.078        # corner chord half-size (156 mm square)
    sections = 9
    z_base = 2.850
    sh = (MAST_TOP - z_base) / sections  # 3.0167 m per section

    mast_yellow = C.MeshBatch()
    flanges_steel = C.MeshBatch()
    ladder_galv = C.MeshBatch()

    # Solid reinforced mast foot section (Z = 0.85 .. 2.85 m)
    mast_yellow.add_box(-mw, mw, -mw, mw, 0.85, z_base)
    # Heavy corner column extensions on foot box
    corners = ((-mw, -mw), (mw, -mw), (mw, mw), (-mw, mw))
    for cx, cy in corners:
        mast_yellow.add_box(cx - c - 0.01, cx + c + 0.01, cy - c - 0.01, cy + c + 0.01, 0.85, z_base + 0.04)

    faces = (
        (-mw, -mw,  mw, -mw),
        ( mw, -mw,  mw,  mw),
        ( mw,  mw, -mw,  mw),
        (-mw,  mw, -mw, -mw),
    )

    for i in range(sections):
        z0 = z_base + i * sh
        z1 = z0 + sh
        zm = 0.5 * (z0 + z1)

        # 4 corner chords for this mast section
        for cx, cy in corners:
            mast_yellow.add_box(cx - c, cx + c, cy - c, cy + c, z0, z1)
            # Bolted dark-steel section flange collar + 4 hex splice bolt heads at section bottom
            flanges_steel.add_box(cx - 0.115, cx + 0.115, cy - 0.115, cy + 0.115, z0 - 0.11, z0 + 0.11)
            for bdx in (-0.115, 0.115):
                flanges_steel.add_cyl((cx + bdx, cy, z0 - 0.045), 0.020, 0.045, axis="X", segments=6)
                flanges_steel.add_cyl((cx + bdx, cy, z0 + 0.045), 0.020, 0.045, axis="X", segments=6)
            for bdy in (-0.115, 0.115):
                flanges_steel.add_cyl((cx, cy + bdy, z0 - 0.045), 0.020, 0.045, axis="Y", segments=6)
                flanges_steel.add_cyl((cx, cy + bdy, z0 + 0.045), 0.020, 0.045, axis="Y", segments=6)

        # Horizontal frame collars + alternating main diagonal & K-brace on all 4 faces
        for kf, (ax, ay, bx, by) in enumerate(faces):
            mast_yellow.add_bar((ax, ay, z0 + 0.05), (bx, by, z0 + 0.05), width=0.074)
            flip = ((i + kf) % 2 == 0)
            p_start = (ax, ay) if flip else (bx, by)
            p_end = (bx, by) if flip else (ax, ay)
            p_mid = (0.5 * (ax + bx), 0.5 * (ay + by))
            # Full bay main diagonal
            mast_yellow.add_bar((p_start[0], p_start[1], z0 + 0.08),
                                (p_end[0], p_end[1], z1 - 0.05), width=0.062)
            # Authentic Liebherr/Wolff half-bay K-brace strut
            mast_yellow.add_bar((p_mid[0], p_mid[1], z0 + 0.08),
                                (p_end[0], p_end[1], zm), width=0.046)
            mast_yellow.add_bar((p_mid[0], p_mid[1], z1 - 0.05),
                                (p_start[0], p_start[1], zm), width=0.046)

    # Top mast ring beams at Z = 30.00 m + gusset legs flaring to slewing ring (R = 1.12)
    for ax, ay, bx, by in faces:
        mast_yellow.add_bar((ax, ay, MAST_TOP - 0.05), (bx, by, MAST_TOP - 0.05), width=0.095)
    for cx, cy in corners:
        flanges_steel.add_box(cx - 0.12, cx + 0.12, cy - 0.12, cy + 0.12, MAST_TOP - 0.14, MAST_TOP + 0.02)
        mast_yellow.add_bar((cx * 0.98, cy * 0.98, MAST_TOP - 0.90),
                            (cx * 1.02, cy * 1.02, MAST_TOP + 0.02), width=0.14)

    # ---- Internal Galvanized Vertical Access Ladder + Safety Cage Hoops + Rest Platforms ----
    lx = 0.24
    ly = mw - 0.32  # +0.53 m inside mast
    # Continuous vertical stiles + rungs every 0.30 m
    ladder_galv.add_box(-lx - 0.032, -lx, ly - 0.018, ly + 0.018, z_base - 0.05, MAST_TOP + 0.08)
    ladder_galv.add_box( lx, lx + 0.032, ly - 0.018, ly + 0.018, z_base - 0.05, MAST_TOP + 0.08)
    z_rung = z_base + 0.20
    while z_rung < MAST_TOP:
        ladder_galv.add_box(-lx, lx, ly - 0.014, ly + 0.014, z_rung, z_rung + 0.024)
        z_rung += 0.30
    # Ladder tie-brackets connecting stiles cleanly to front mast horizontal struts every section
    for i in range(sections):
        zt = z_base + i * sh + 0.05
        ladder_galv.add_bar((-lx, ly, zt), (-lx, mw, zt), width=0.032)
        ladder_galv.add_bar(( lx, ly, zt), ( lx, mw, zt), width=0.032)

    # Galvanized tubular safety hoops around ladder every 1.5 m (clean octagonal arcs!) + vertical cage bars
    hoop_r = 0.36
    hoop_cy = ly - 0.30
    n_arc = 7
    z_hoop = z_base + 1.50
    while z_hoop < MAST_TOP - 0.60:
        pts = []
        for k in range(n_arc + 1):
            ang = math.radians(-10.0 + 200.0 * k / n_arc)  # wraps rear/sides of climber
            pts.append((hoop_r * math.cos(ang), hoop_cy - hoop_r * math.sin(ang), z_hoop))
        for k in range(n_arc):
            ladder_galv.add_bar(pts[k], pts[k + 1], width=0.022, height=0.028)
        # Connect hoop ends directly to ladder stiles
        ladder_galv.add_bar((-lx, ly, z_hoop), pts[-1], width=0.022)
        ladder_galv.add_bar(( lx, ly, z_hoop), pts[0], width=0.022)
        z_hoop += 1.50
    # 3 vertical safety-cage longitudinal straps connecting all hoops
    for ang_deg in (35.0, 90.0, 145.0):
        ang = math.radians(ang_deg)
        sx_c = hoop_r * math.cos(ang)
        sy_c = hoop_cy - hoop_r * math.sin(ang)
        ladder_galv.add_box(sx_c - 0.014, sx_c + 0.014, sy_c - 0.014, sy_c + 0.014,
                            z_base + 1.48, MAST_TOP - 0.50)

    # Rest platforms every 3 sections (sections 3, 6) + top maintenance deck
    for sec_i in (3, 6):
        zp = z_base + sec_i * sh
        C.make_box_bounds(
            f"Mast_RestPlatform_{sec_i}", -mw + 0.04, mw - 0.04, -mw + 0.04, ly - 0.08,
            zp - 0.055, zp + 0.005, mat_name="galvanized_grating", col=col, parent=root,
            box_uv_scale=1.6, smooth=False
        )
        # Toe-board rim
        ladder_galv.add_box(-mw + 0.05, mw - 0.05, -mw + 0.05, -mw + 0.08, zp, zp + 0.14)

    # Vertical armored high-voltage power cable up inside mast corner
    C.make_cylinder("Mast_PowerCable", radius=0.032, depth=MAST_TOP - 0.85, segments=8, axis="Z",
                    location=(-mw + 0.11, -mw + 0.11, 0.5 * (0.85 + MAST_TOP)),
                    mat_name="rubber_black", col=col, parent=root)

    mast_yellow.build("Mast_Lattice_Yellow", mat_name="tower_yellow", col=col, parent=root)
    flanges_steel.build("Mast_Flanges_Steel", mat_name="dark_steel", col=col, parent=root)
    ladder_galv.build("Mast_LadderCage_Galv", mat_name="galvanized_steel", col=col, parent=root)

    # Slewing Ring Lower Half (Z = 29.96 .. 30.22 m) + machined external gear tooth ring + bolt circle
    C.make_cylinder("SlewingRing_LowerRace", radius=1.12, depth=0.22, segments=36, axis="Z",
                    location=(0.0, 0.0, MAST_TOP + 0.11), bevel=0.014,
                    mat_name="dark_steel", col=col, parent=root)
    gear_batch = C.MeshBatch()
    gear_batch.add_cyl((0.0, 0.0, MAST_TOP + 0.13), 1.145, 0.11, axis="Z", segments=36)
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(ang), math.sin(ang)
        gear_batch.add_bar((ca * 1.12, sa * 1.12, MAST_TOP + 0.13),
                           (ca * 1.185, sa * 1.185, MAST_TOP + 0.13), width=0.045, height=0.10)
        # Mounting flange bolt studs around lower race
        gear_batch.add_cyl((ca * 1.02, sa * 1.02, MAST_TOP + 0.01), 0.022, 0.06, axis="Z", segments=6)
    gear_batch.build("SlewingRing_GearTeethBand", mat_name="forged_steel", col=col, parent=root)


# ---------------------------------------------------------------------------
# 3. Slewing Superstructure (`Turret`) + Cab + Cathead + Jib + Counter-Jib
# ---------------------------------------------------------------------------

def build_operator_cab(turret, col):
    """
    Build the panoramic glazed operator cab on the RIGHT:
      X = +0.95 .. +2.45, Y = +0.30 .. +2.60, Z = 29.80 .. 32.15 m
      (`cabEye` at Blender (+1.75, +1.60, 31.30))
    Includes clear glass (front, right, upper left, floor viewport) and visible
    interior seat, dual joystick consoles, LMI digital display & HVAC roof unit.
    """
    cx0, cx1 = 0.95, 2.45
    cy0, cy1 = 0.30, 2.60
    cz0, cz1 = 29.80, 32.15

    # Heavy yellow cantilevered steel mounting arms connecting cab to slewing platform
    for ay in (0.48, 1.05):
        C.make_box_bounds(f"Cab_MountArm_{ay:.2f}", 0.72, cx0 + 0.14, ay - 0.10, ay + 0.10,
                          cz0 + 0.02, 30.78, bevel=0.012,
                          mat_name="tower_yellow", col=col, parent=turret)
    # Cab rear entry access walkway grate & yellow handrail from slewing platform
    C.make_box_bounds("Cab_AccessBridge", 0.78, 1.40, 0.10, 0.42, 30.34, 30.40,
                      mat_name="galvanized_grating", col=col, parent=turret, box_uv_scale=2.0, smooth=False)
    C.make_beam("Cab_AccessRailTop", (0.86, 0.12, 31.35), (1.38, 0.12, 31.35),
                width=0.035, height=0.035, mat_name="galvanized_steel", col=col, parent=turret)
    C.make_beam("Cab_AccessRailPost", (1.38, 0.12, 30.36), (1.38, 0.12, 31.36),
                width=0.035, height=0.035, mat_name="galvanized_steel", col=col, parent=turret)

    # White insulated cab shell: floor with recessed glazed front viewport cutout, roof, rear wall, lower inner wall
    # Rear solid floor under seat (Y = 0.30..1.90) + perimeter frame around floor viewport (Y = 1.90..2.60)
    C.make_box_bounds("Cab_FloorMain", cx0, cx1, cy0, 1.92, cz0, cz0 + 0.16,
                      bevel=0.012, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_FloorFrontLip", cx0, cx1, 2.48, cy1, cz0, cz0 + 0.16,
                      bevel=0.010, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_FloorSideL", cx0, cx0 + 0.16, 1.90, 2.50, cz0, cz0 + 0.16,
                      mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_FloorSideR", cx1 - 0.16, cx1, 1.90, 2.50, cz0, cz0 + 0.16,
                      mat_name="cab_white", col=col, parent=turret)
    # Protective steel anti-slip grille bars across floor observation window
    for fx in (1.42, 1.70, 1.98):
        C.make_box_bounds(f"Cab_FloorBar_{fx:.2f}", fx - 0.012, fx + 0.012, 1.90, 2.50,
                          cz0 + 0.135, cz0 + 0.155, mat_name="dark_steel", col=col, parent=turret)

    # Cab roof + slight front rain brow + HVAC air conditioning unit
    C.make_box_bounds("Cab_RoofShell", cx0 - 0.02, cx1 + 0.02, cy0 - 0.02, cy1 + 0.06,
                      cz1 - 0.14, cz1, bevel=0.016, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_RoofSunVisor", cx0 + 0.02, cx1 - 0.02, cy1 - 0.02, cy1 + 0.24,
                      cz1 - 0.14, cz1 - 0.06, bevel=0.008, mat_name="crane_charcoal", col=col, parent=turret)
    C.make_box_bounds("Cab_RoofHVAC", cx0 + 0.25, cx1 - 0.25, cy0 + 0.16, cy0 + 0.96,
                      cz1 - 0.01, cz1 + 0.28, bevel=0.022, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_RoofHVAC_Grille", cx0 + 0.38, cx1 - 0.38, cy0 + 0.14, cy0 + 0.18,
                      cz1 + 0.05, cz1 + 0.22, mat_name="crane_charcoal", col=col, parent=turret)

    # Rear insulated bulkhead + exterior electrical switch box
    C.make_box_bounds("Cab_RearWall", cx0, cx1, cy0, cy0 + 0.11, cz0 + 0.12, cz1 - 0.10,
                      bevel=0.012, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_RearElecBox", cx0 + 0.35, cx1 - 0.25, cy0 - 0.24, cy0 + 0.02,
                      cz0 + 0.45, cz0 + 1.55, bevel=0.014, mat_name="galvanized_steel", col=col, parent=turret)
    # Lower inner wall beside mast + yellow accent livery stripe along lower sill
    C.make_box_bounds("Cab_InnerLowerWall", cx0, cx0 + 0.09, cy0 + 0.08, cy1 - 0.06,
                      cz0 + 0.14, cz0 + 0.78, bevel=0.008, mat_name="cab_white", col=col, parent=turret)
    C.make_box_bounds("Cab_YellowStripe_R", cx1 - 0.01, cx1 + 0.012, cy0 + 0.02, cy1 - 0.02,
                      cz0 + 0.04, cz0 + 0.14, mat_name="tower_yellow", col=col, parent=turret)

    # Slim dark steel window mullions (4 corners + mid horizontal transom bar on right side)
    mull = C.MeshBatch()
    for mx, my in ((cx0 + 0.03, cy1 - 0.03), (cx1 - 0.03, cy1 - 0.03),
                   (cx0 + 0.03, cy0 + 0.05), (cx1 - 0.03, cy0 + 0.05)):
        mull.add_box(mx - 0.036, mx + 0.036, my - 0.036, my + 0.036, cz0 + 0.12, cz1 - 0.10)
    # Mid side vertical mullion on right & front lower sill bar
    mull.add_box(cx1 - 0.055, cx1 + 0.005, 1.48, 1.54, cz0 + 0.14, cz1 - 0.12)
    mull.add_box(cx0 + 0.03, cx1 - 0.03, cy1 - 0.05, cy1 + 0.01, cz0 + 0.68, cz0 + 0.72)
    # Windshield wiper on front glass
    mull.add_bar((1.70, cy1 + 0.02, cz1 - 0.14), (1.70, cy1 + 0.02, cz1 - 0.72), width=0.016, height=0.016)
    mull.add_bar((1.48, cy1 + 0.025, cz1 - 0.72), (1.92, cy1 + 0.025, cz1 - 0.72), width=0.012, height=0.020)
    mull.build("Cab_WindowMullions", mat_name="crane_charcoal", col=col, parent=turret)

    # Twin front LED work floodlights under cab brow
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        fx = 1.70 + sx * 0.56
        C.make_box(f"Cab_WorkLightHousing_{stag}", size=(0.16, 0.10, 0.10),
                   location=(fx, cy1 + 0.06, cz1 - 0.18), bevel=0.008,
                   mat_name="crane_charcoal", col=col, parent=turret)
        C.make_box(f"Cab_WorkLightLens_{stag}", size=(0.13, 0.02, 0.075),
                   location=(fx, cy1 + 0.105, cz1 - 0.18),
                   mat_name="work_floodlight", col=col, parent=turret)

    # Crystal-clear panoramic glazing (front, right, upper left, floor viewport)
    gl = C.MeshBatch()
    gl.add_box(cx0 + 0.05, cx1 - 0.05, cy1 - 0.025, cy1 - 0.005, cz0 + 0.15, cz1 - 0.13)
    gl.add_box(cx1 - 0.025, cx1 - 0.005, cy0 + 0.09, cy1 - 0.05, cz0 + 0.15, cz1 - 0.13)
    gl.add_box(cx0 + 0.015, cx0 + 0.035, cy0 + 0.09, cy1 - 0.05, cz0 + 0.77, cz1 - 0.13)
    gl.add_box(cx0 + 0.15, cx1 - 0.15, 1.91, 2.49, cz0 + 0.09, cz0 + 0.115)
    gl.build("Cab_PanoramicGlass", mat_name="cab_glass", col=col, parent=turret, smooth=False)

    # ---- Detailed Visible Cab Interior: Operator Seat, Dual Master Joysticks & LMI Display ----
    seat_loc = (1.70, 1.38, cz0 + 0.15)
    C.make_operator_seat("TowerCab_Seat", location=seat_loc, col=col, parent=turret, scale=1.08)

    # Left & right ergonomic armrest joystick consoles (classic Liebherr/Wolff master switches!)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        jx = 1.70 + sx * 0.42
        # Vertical console pedestal column bolted to cab floor
        C.make_box_bounds(f"Cab_ConsoleStand_{stag}", jx - 0.07, jx + 0.07, 1.48, 1.66,
                          cz0 + 0.14, cz0 + 0.72, bevel=0.008,
                          mat_name="crane_charcoal", col=col, parent=turret)
        # Sloped armrest pod
        C.make_box(f"Cab_JoystickPod_{stag}", size=(0.20, 0.48, 0.12),
                   location=(jx, 1.66, cz0 + 0.74), bevel=0.015,
                   mat_name="black_plastic", col=col, parent=turret)
        # Rubber accordion boot + tall master joystick stalk + ergonomic grip handle
        C.make_cylinder(f"Cab_JoystickBoot_{stag}", radius=0.045, r_top=0.024, depth=0.06,
                        segments=12, axis="Z", location=(jx, 1.79, cz0 + 0.82),
                        mat_name="rubber_black", col=col, parent=turret)
        C.make_cylinder(f"Cab_JoystickStalk_{stag}", radius=0.012, depth=0.22,
                        segments=10, axis="Z", location=(jx, 1.79, cz0 + 0.94),
                        mat_name="chrome", col=col, parent=turret)
        C.make_cylinder(f"Cab_JoystickKnob_{stag}", radius=0.026, depth=0.09,
                        segments=12, axis="Z", location=(jx, 1.79, cz0 + 1.04), bevel=0.012,
                        mat_name="black_plastic", col=col, parent=turret)
        # Red dead-man / emergency stop button on console top
        C.make_cylinder(f"Cab_ConsoleEStop_{stag}", radius=0.022, depth=0.028,
                        segments=12, axis="Z", location=(jx, 1.56, cz0 + 0.81), bevel=0.005,
                        mat_name="lever_red", col=col, parent=turret)

    # Digital LMI Load-Moment Monitor mounted cleanly on a swivel stalk from the right joystick console
    C.make_beam("Cab_LMIMountArm", (2.12, 1.86, cz0 + 0.74),
                (2.00, 2.26, cz0 + 1.08), width=0.032, height=0.032,
                mat_name="dark_steel", col=col, parent=turret)
    C.make_box("Cab_LMIBezel", size=(0.32, 0.06, 0.24),
               location=(2.00, 2.26, cz0 + 1.08), rotation=(math.radians(-10.0), 0.0, math.radians(28.0)),
               bevel=0.010, mat_name="black_plastic", col=col, parent=turret)
    C.make_sign_plate("Cab_LMIScreen", width=0.28, height=0.20, thickness=0.010,
                      facing="-Y", location=(1.984, 2.230, cz0 + 1.08),
                      rotation=(math.radians(-10.0), 0.0, math.radians(28.0)),
                      mat_name="lmi_screen", col=col, parent=turret)
    # Interior red fire extinguisher clipped onto cab rear bulkhead + yellow safety grab handle
    C.make_cylinder("Cab_FireExtinguisher", radius=0.058, depth=0.38, segments=14, axis="Z",
                    location=(1.22, cy0 + 0.17, cz0 + 0.45), bevel=0.015,
                    mat_name="crane_signal_red", col=col, parent=turret)
    C.make_box("Cab_FireExtBracket", size=(0.14, 0.10, 0.08),
               location=(1.22, cy0 + 0.13, cz0 + 0.45), mat_name="dark_steel", col=col, parent=turret)
    # Slewing brake foot pedal near operator right foot
    C.make_box("Cab_SlewPedal", size=(0.12, 0.18, 0.04),
               location=(1.88, 1.84, cz0 + 0.18), rotation=(math.radians(22.0), 0.0, 0.0),
               mat_name="dark_steel", col=col, parent=turret)


def build_turret_superstructure(root, col_head, col_jib):
    """Build `Turret` (at (0,0,0)), slewing platform, cab, cathead, 50m jib, counter-jib, trolley & anemometer."""
    turret = C.make_empty("Turret", location=(0.0, 0.0, 0.0), col=col_head, parent=root, size=0.60)

    plat_z = MAST_TOP + 0.25  # 30.25 m

    # ---- Slewing Ring Upper Half, Twin Slewing Drives & Upper Turntable Deck ----
    C.make_cylinder("SlewingRing_UpperRace", radius=1.14, depth=0.16, segments=32, axis="Z",
                    location=(0.0, 0.0, MAST_TOP + 0.28), bevel=0.012,
                    mat_name="dark_steel", col=col_head, parent=turret)
    C.make_box_bounds("Turret_SlewingPlatform", -1.22, 1.22, -1.22, 1.22,
                      plat_z + 0.10, plat_z + 0.62, bevel=0.020,
                      mat_name="tower_yellow", col=col_head, parent=turret)
    # Twin vertical electric slewing drive motors + planetary gearboxes
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_cylinder(f"SlewDrive_Gearbox_{stag}", radius=0.19, depth=0.42, segments=16, axis="Z",
                        location=(sx * 0.84, -0.82, plat_z + 0.44), bevel=0.012,
                        mat_name="dark_steel", col=col_head, parent=turret)
        C.make_cylinder(f"SlewDrive_Motor_{stag}", radius=0.16, depth=0.46, segments=16, axis="Z",
                        location=(sx * 0.84, -0.82, plat_z + 0.86), bevel=0.015,
                        mat_name="winch_motor_blue", col=col_head, parent=turret)

    # ---- Panoramic Glazed Operator Cab on the RIGHT ----
    build_operator_cab(turret, col_head)

    # ---- A-Frame Cathead / Tower Head (Z = 30.85 .. 39.20 m) ----
    cat_yellow = C.MeshBatch()
    cat_steel = C.MeshBatch()
    z_cat0 = plat_z + 0.60  # 30.85 m
    for lx, ly in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
        cat_yellow.add_bar((lx, ly, z_cat0), (lx * 0.18, ly * 0.18, APEX_Z), width=0.15)
    # 4 tiers of horizontal bracing + diagonal X/K struts on all 4 cathead sides
    n_tiers = 4
    prev_z = z_cat0
    prev_w = 1.0
    for kk in range(n_tiers):
        frac = (kk + 1) / 5.0
        z_t = z_cat0 + (APEX_Z - z_cat0) * frac
        w_t = 1.0 - 0.82 * frac
        ring = ((-w_t, -w_t), (w_t, -w_t), (w_t, w_t), (-w_t, w_t))
        pring = ((-prev_w, -prev_w), (prev_w, -prev_w), (prev_w, prev_w), (-prev_w, prev_w))
        for f_i in range(4):
            a = ring[f_i]
            b = ring[(f_i + 1) % 4]
            pa = pring[f_i]
            pb = pring[(f_i + 1) % 4]
            cat_yellow.add_bar((a[0], a[1], z_t), (b[0], b[1], z_t), width=0.065)
            # Alternating diagonal brace on each face
            if (kk + f_i) % 2 == 0:
                cat_yellow.add_bar((pa[0], pa[1], prev_z), (b[0], b[1], z_t), width=0.048)
            else:
                cat_yellow.add_bar((pb[0], pb[1], prev_z), (a[0], a[1], z_t), width=0.048)
        prev_z = z_t
        prev_w = w_t
    # Cathead rear maintenance ladder rungs climbing up the rear face
    for step_i in range(20):
        frac = 0.08 + step_i * 0.044
        zl = z_cat0 + (APEX_Z - z_cat0) * frac
        wl = 1.0 - 0.82 * frac
        cat_steel.add_bar((-0.20, -wl - 0.03, zl), (0.20, -wl - 0.03, zl), width=0.022)
    cat_steel.add_bar((-0.20, -0.96, z_cat0 + 0.5), (-0.20, -0.22, APEX_Z - 0.3), width=0.028)
    cat_steel.add_bar(( 0.20, -0.96, z_cat0 + 0.5), ( 0.20, -0.22, APEX_Z - 0.3), width=0.028)

    # Heavy steel apex crown clevis block + crown hoist rope sheave + anemometer mast pole
    cat_steel.add_box(-0.34, 0.34, -0.34, 0.34, APEX_Z - 0.22, APEX_Z + 0.18)
    cat_steel.add_box(-0.028, 0.028, -0.028, 0.028, APEX_Z + 0.16, ANEMO_Z + 0.02)
    cat_yellow.build("Cathead_Lattice_Yellow", mat_name="tower_yellow", col=col_head, parent=turret)
    cat_steel.build("Cathead_Apex_Steel", mat_name="dark_steel", col=col_head, parent=turret)

    C.make_cylinder("Cathead_CrownSheave", radius=0.28, depth=0.09, segments=20, axis="X",
                    location=(0.0, -0.25, APEX_Z - 0.45), bevel=0.008,
                    mat_name="forged_steel", col=col_head, parent=turret)

    # ---- Steel Pendant Tie-Rods (Apex -> Jib Y=+22, +38 & Counter-Jib Y=-14.4) with forged turnbuckles ----
    pend = C.MeshBatch()
    for a_pos in (22.0, 38.0):
        for sx in (-1.0, 1.0):
            p0 = Vector((sx * 0.14, 0.14, APEX_Z - 0.02))
            p1 = Vector((sx * 0.06, a_pos, JIB_TOP - 0.02))
            pend.add_rod(p0, p1, radius=0.044, segments=8)
            # Intermediate pinned link sleeves along pendant tie-rods
            for frac in (0.33, 0.67):
                pm = p0.lerp(p1, frac)
                d_dir = (p1 - p0).normalized()
                pend.add_rod(pm - d_dir * 0.22, pm + d_dir * 0.22, radius=0.068, segments=8)
            # Pinned anchor clevis on jib top chord
            pend.add_box(sx * 0.06 - 0.05, sx * 0.06 + 0.05, a_pos - 0.24, a_pos + 0.24,
                         JIB_TOP - 0.16, JIB_TOP + 0.14)
            pend.add_cyl((sx * 0.06, a_pos, JIB_TOP + 0.05), 0.052, 0.18, axis="X", segments=10)
    # Rear pendant pair to counter-jib end (Y = -14.4 m) with forged link sleeves
    for sx in (-1.0, 1.0):
        p0 = Vector((sx * 0.18, -0.14, APEX_Z - 0.02))
        p1 = Vector((sx * 0.88, -(CJ_LEN - 0.60), JIB_Z + 0.48))
        pend.add_rod(p0, p1, radius=0.048, segments=8)
        for frac in (0.35, 0.70):
            pm = p0.lerp(p1, frac)
            d_dir = (p1 - p0).normalized()
            pend.add_rod(pm - d_dir * 0.22, pm + d_dir * 0.22, radius=0.072, segments=8)
        pend.add_box(sx * 0.88 - 0.08, sx * 0.88 + 0.08, -(CJ_LEN - 0.35), -(CJ_LEN - 0.85),
                     JIB_Z + 0.35, JIB_Z + 0.68)
        pend.add_cyl((sx * 0.88, -(CJ_LEN - 0.60), JIB_Z + 0.56), 0.055, 0.24, axis="X", segments=10)
    pend.build("Cathead_PendantTies_Steel", mat_name="forged_steel", col=col_head, parent=turret)

    # ---- Triangular Steel Lattice Main Jib (Y = +0.60 .. +50.00 m along +Y) ----
    jib_yellow = C.MeshBatch()
    jib_steel = C.MeshBatch()

    # Jib root transition frame on slewing platform (Y = +0.55 .. +1.30)
    jib_yellow.add_box(-1.02, 1.02, 0.55, 1.28, plat_z + 0.58, JIB_Z + 0.20)
    # Two continuous bottom chords (trolley rails at X = +/-0.60, Z = 31.30..31.48)
    jib_yellow.add_box(-JIB_HALF - 0.08, -JIB_HALF + 0.08, 0.55, JIB_LEN, JIB_Z, JIB_Z + 0.18)
    jib_yellow.add_box( JIB_HALF - 0.08,  JIB_HALF + 0.08, 0.55, JIB_LEN, JIB_Z, JIB_Z + 0.18)
    # Dark machined steel top rail running strips for trolley rollers
    jib_steel.add_box(-JIB_HALF - 0.04, -JIB_HALF + 0.04, 0.90, JIB_LEN, JIB_Z + 0.175, JIB_Z + 0.20)
    jib_steel.add_box( JIB_HALF - 0.04,  JIB_HALF + 0.04, 0.90, JIB_LEN, JIB_Z + 0.175, JIB_Z + 0.20)
    # Single continuous top apex chord (X = 0, Z = 32.74..32.90) + root braces to cathead
    jib_yellow.add_box(-0.085, 0.085, 0.90, JIB_LEN - 0.35, JIB_TOP - 0.16, JIB_TOP)
    jib_yellow.add_bar((-0.78, 0.78, JIB_TOP + 0.10), (0.0, 1.00, JIB_TOP - 0.08), width=0.11)
    jib_yellow.add_bar(( 0.78, 0.78, JIB_TOP + 0.10), (0.0, 1.00, JIB_TOP - 0.08), width=0.11)

    # 25 Triangular Lattice Bays (step = 2.0 m from Y = 1.0 to 50.0 m)
    a = 1.0
    bay_idx = 0
    while a < JIB_LEN - 0.01:
        b = min(JIB_LEN, a + 2.0)
        mid = 0.5 * (a + b)
        # Left & right triangular diagonal web struts
        jib_yellow.add_bar((-JIB_HALF, a, JIB_Z + 0.10), (0.0, mid, JIB_TOP - 0.08), width=0.068)
        jib_yellow.add_bar((0.0, mid, JIB_TOP - 0.08), (-JIB_HALF, b, JIB_Z + 0.10), width=0.068)
        jib_yellow.add_bar(( JIB_HALF, a, JIB_Z + 0.10), (0.0, mid, JIB_TOP - 0.08), width=0.068)
        jib_yellow.add_bar((0.0, mid, JIB_TOP - 0.08), ( JIB_HALF, b, JIB_Z + 0.10), width=0.068)
        # Bottom transverse cross-tie & alternating plan diagonal
        jib_yellow.add_bar((-JIB_HALF, a, JIB_Z + 0.06), (JIB_HALF, a, JIB_Z + 0.06), width=0.056)
        if bay_idx % 2 == 0:
            jib_yellow.add_bar((-JIB_HALF, a, JIB_Z + 0.06), (JIB_HALF, b, JIB_Z + 0.06), width=0.044)
        else:
            jib_yellow.add_bar(( JIB_HALF, a, JIB_Z + 0.06), (-JIB_HALF, b, JIB_Z + 0.06), width=0.044)
        a = b
        bay_idx += 1

    # Pinned section splice joints every 10 m + top rope guide rollers + jib nose bulkhead
    for a_joint in (10.0, 20.0, 30.0, 40.0):
        for sx in (-1.0, 1.0):
            jib_steel.add_box(sx * JIB_HALF - 0.11, sx * JIB_HALF + 0.11,
                              a_joint - 0.14, a_joint + 0.14, JIB_Z - 0.04, JIB_Z + 0.22)
            jib_steel.add_cyl((sx * JIB_HALF, a_joint, JIB_Z + 0.09), 0.042, 0.28, axis="X", segments=10)
        jib_steel.add_box(-0.12, 0.12, a_joint - 0.14, a_joint + 0.14, JIB_TOP - 0.20, JIB_TOP + 0.04)
        jib_steel.add_cyl((0.0, a_joint, JIB_TOP - 0.08), 0.044, 0.30, axis="X", segments=10)
        # Overhead cable support roller bracket at every 10 m splice
        jib_steel.add_bar((-JIB_HALF, a_joint, JIB_Z + 0.12), (0.0, a_joint, JIB_TOP - 0.08), width=0.048)
        jib_steel.add_bar(( JIB_HALF, a_joint, JIB_Z + 0.12), (0.0, a_joint, JIB_TOP - 0.08), width=0.048)
    # Bolted hex hardware on slewing platform & counter-jib girder web stiffeners
    for y_st in (-2.0, -4.0, -6.0, -8.0, -10.0, -12.0, -14.0):
        for sx in (-1.0, 1.0):
            jib_steel.add_box(sx * 0.90 - 0.17, sx * 0.90 + 0.17,
                              y_st - 0.03, y_st + 0.03, JIB_Z - 0.18, JIB_Z + 0.44)
    # Jib tip nose head frame (Y = 49.85..50.15)
    jib_yellow.add_box(-JIB_HALF - 0.10, JIB_HALF + 0.10, JIB_LEN - 0.15, JIB_LEN + 0.10,
                       JIB_Z - 0.06, JIB_TOP - 0.15)
    jib_steel.add_cyl((0.0, JIB_LEN - 0.08, JIB_Z + 0.12), 0.20, 0.10, axis="X", segments=16)

    jib_yellow.build("Jib_Lattice_Yellow", mat_name="tower_yellow", col=col_jib, parent=turret)
    jib_steel.build("Jib_RailsJoints_Steel", mat_name="dark_steel", col=col_jib, parent=turret)

    # Trolley drive winch at jib root (Y = +2.20) & root hoist sheave (Y = +1.25)
    C.make_box_bounds("Jib_TrolleyWinchFrame", -JIB_HALF - 0.04, JIB_HALF + 0.04,
                      1.88, 2.52, JIB_Z + 0.14, JIB_Z + 0.30,
                      mat_name="tower_yellow", col=col_jib, parent=turret)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box_bounds(f"Jib_TrolleyWinchStand_{stag}", sx * 0.42 - 0.04, sx * 0.42 + 0.04,
                          1.96, 2.44, JIB_Z + 0.28, JIB_Z + 0.68,
                          mat_name="dark_steel", col=col_jib, parent=turret)
    C.make_cylinder("Jib_TrolleyWinchDrum", radius=0.23, depth=0.80, segments=18, axis="X",
                    location=(0.0, 2.20, JIB_Z + 0.56), bevel=0.010,
                    mat_name="steel_wire_rope", col=col_jib, parent=turret)
    C.make_cylinder("Jib_TrolleyWinchMotor", radius=0.15, depth=0.32, segments=14, axis="X",
                    location=(-0.56, 2.20, JIB_Z + 0.56), bevel=0.012,
                    mat_name="winch_motor_blue", col=col_jib, parent=turret)
    C.make_cylinder("Jib_RootHoistSheave", radius=0.22, depth=0.09, segments=18, axis="X",
                    location=(0.0, 1.25, JIB_Z + 0.06), bevel=0.008,
                    mat_name="forged_steel", col=col_jib, parent=turret)

    # Load capacity sign plates mounted cleanly on BOTH sides of the jib (6.0 t at 16 m, 1.6 t at 47.5 m)
    for y_pos, mat_sign, tag in ((16.0, "sign_6t", "6t"), (47.5, "sign_1_6t", "1_6t")):
        for sx, stag in ((-1.0, "L"), (1.0, "R")):
            px = sx * (JIB_HALF + 0.06)
            C.make_sign_plate(
                f"Jib_LoadSign_{tag}_{stag}", width=1.65, height=0.82, thickness=0.025,
                facing="-X" if sx < 0 else "+X",
                location=(px, y_pos, JIB_Z + 0.62),
                mat_name=mat_sign, col=col_jib, parent=turret
            )
            # Steel mounting clips tying sign plate cleanly onto jib bottom chord
            for dy_c in (-0.60, 0.60):
                C.make_box(f"Jib_SignClip_{tag}_{stag}_{dy_c:+.1f}", size=(0.14, 0.06, 0.55),
                           location=(sx * JIB_HALF, y_pos + dy_c, JIB_Z + 0.32),
                           mat_name="dark_steel", col=col_jib, parent=turret)

    # ---- Counter-Jib (Y = -0.60 .. -15.00 m along -Y) ----
    cj_yellow = C.MeshBatch()
    cj_galv = C.MeshBatch()

    # Twin heavy yellow I-beam side girders (X = +/-0.90, Z = 31.10..31.76)
    for sx in (-1.0, 1.0):
        gx = sx * 0.90
        cj_yellow.add_box(gx - 0.13, gx + 0.13, -CJ_LEN, -0.58, JIB_Z - 0.20, JIB_Z + 0.46)
        # Top & bottom wide flange lips
        cj_yellow.add_box(gx - 0.18, gx + 0.18, -CJ_LEN, -0.58, JIB_Z + 0.40, JIB_Z + 0.48)
        cj_yellow.add_box(gx - 0.18, gx + 0.18, -CJ_LEN, -0.58, JIB_Z - 0.22, JIB_Z - 0.14)
    # Crossbeams every 1.50 m + diagonal plan ties + root tie-back beams into turntable
    y_cb = -1.0
    while y_cb >= -CJ_LEN + 0.1:
        cj_yellow.add_box(-0.90, 0.90, y_cb - 0.08, y_cb + 0.08, JIB_Z - 0.16, JIB_Z + 0.04)
        y_cb -= 1.50
    cj_yellow.add_box(-1.05, 1.05, -1.25, -0.55, plat_z + 0.56, JIB_Z + 0.20)
    cj_yellow.build("CounterJib_Girders_Yellow", mat_name="tower_yellow", col=col_jib, parent=turret)

    # Galvanized perforated mesh walkway catwalk (Y = -0.75 .. -12.10) + full tubular handrails
    C.make_box_bounds("CounterJib_WalkwayDeck", -0.84, 0.84, -(CJ_LEN - 2.90), -0.75,
                      JIB_Z + 0.45, JIB_Z + 0.51, mat_name="galvanized_grating",
                      col=col_jib, parent=turret, box_uv_scale=1.6, smooth=False)
    for sx in (-1.0, 1.0):
        rx = sx * 0.96
        y_p = -0.85
        while y_p >= -(CJ_LEN - 2.95):
            cj_galv.add_box(rx - 0.022, rx + 0.022, y_p - 0.022, y_p + 0.022, JIB_Z + 0.46, JIB_Z + 1.60)
            y_p -= 1.60
        # Top handrail, mid knee-rail & kick toe-board
        cj_galv.add_box(rx - 0.026, rx + 0.026, -(CJ_LEN - 2.90), -0.80, JIB_Z + 1.55, JIB_Z + 1.61)
        cj_galv.add_box(rx - 0.020, rx + 0.020, -(CJ_LEN - 2.90), -0.80, JIB_Z + 1.02, JIB_Z + 1.06)
        cj_galv.add_box(rx - 0.018, rx + 0.018, -(CJ_LEN - 2.90), -0.80, JIB_Z + 0.50, JIB_Z + 0.62)
    cj_galv.build("CounterJib_Handrails_Galv", mat_name="galvanized_steel", col=col_jib, parent=turret)

    # Side crane brand signboard plates mounted flush onto counter-jib girders
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_sign_plate(f"CounterJib_BrandPlate_{stag}", width=2.80, height=0.58, thickness=0.024,
                          facing="-X" if sx < 0 else "+X",
                          location=(sx * 1.032, -5.60, JIB_Z + 0.14),
                          mat_name="sign_kran_brand", col=col_jib, parent=turret)

    # ---- Hoist Winch Drum, Grooved Cable Wraps, Ribbed Motor, Gearbox & Electrical Cabinet ----
    wy = -8.80
    wz = JIB_Z + 0.96  # 32.26 m
    # Steel winch mounting base & twin A-frame pillow-block cheek frames
    C.make_box_bounds("HoistWinch_BaseBed", -1.10, 1.10, wy - 0.68, wy + 0.68,
                      JIB_Z + 0.48, JIB_Z + 0.62, bevel=0.010,
                      mat_name="dark_steel", col=col_head, parent=turret)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box_bounds(f"HoistWinch_SideFrame_{stag}", sx * 0.66 - 0.04, sx * 0.66 + 0.04,
                          wy - 0.56, wy + 0.56, JIB_Z + 0.58, wz + 0.28, bevel=0.010,
                          mat_name="tower_yellow", col=col_head, parent=turret)
    # Main hoist drum + wound steel wire-rope rib coils
    drum_batch = C.MeshBatch()
    drum_batch.add_cyl((0.0, wy, wz), 0.44, 1.22, axis="X", segments=28)
    for k in range(18):
        rx_c = -0.54 + k * (1.08 / 17.0)
        drum_batch.add_cyl((rx_c, wy, wz), 0.462, 0.036, axis="X", segments=24)
    drum_batch.build("HoistWinch_Drum", mat_name="steel_wire_rope", col=col_head, parent=turret, smooth=True, edge_split_deg=45.0)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_cylinder(f"HoistWinch_Flange_{stag}", radius=0.56, depth=0.055, segments=28, axis="X",
                        location=(sx * 0.61, wy, wz), bevel=0.008,
                        mat_name="dark_steel", col=col_head, parent=turret)
    # Industrial blue-grey ribbed electric hoist motor on -X side + cooling fins & terminal box
    motor_batch = C.MeshBatch()
    motor_batch.add_cyl((-0.98, wy, wz), 0.31, 0.62, axis="X", segments=22)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        dy_f = math.cos(ang) * 0.315
        dz_f = math.sin(ang) * 0.315
        motor_batch.add_bar((-1.26, wy + dy_f, wz + dz_f), (-0.70, wy + dy_f, wz + dz_f), width=0.025, height=0.042)
    motor_batch.build("HoistWinch_Motor", mat_name="winch_motor_blue", col=col_head, parent=turret, smooth=True, edge_split_deg=40.0)
    C.make_box("HoistWinch_MotorTerminal", size=(0.24, 0.24, 0.16),
               location=(-0.96, wy, wz + 0.34), bevel=0.010,
               mat_name="dark_steel", col=col_head, parent=turret)
    # Planetary gearbox & ventilated disc brake on +X side
    C.make_box_bounds("HoistWinch_Gearbox", 0.68, 1.12, wy - 0.44, wy + 0.44,
                      JIB_Z + 0.58, wz + 0.42, bevel=0.022,
                      mat_name="dark_steel", col=col_head, parent=turret)
    C.make_cylinder("HoistWinch_BrakeDisc", radius=0.28, depth=0.06, segments=20, axis="X",
                    location=(1.15, wy, wz), mat_name="forged_steel", col=col_head, parent=turret)
    # Weatherproof electrical control cabinet on counter-jib walkway
    C.make_box_bounds("CounterJib_ElecCabinet", -0.82, -0.20, -4.85, -3.55,
                      JIB_Z + 0.48, JIB_Z + 1.62, bevel=0.016,
                      mat_name="galvanized_steel", col=col_head, parent=turret)

    # Static hoist wire rope segments: Winch drum -> Apex crown sheave -> Jib root sheave
    C.make_rod("HoistRope_WinchToApex", (0.0, wy, wz + 0.44), (0.0, -0.25, APEX_Z - 0.20),
               radius=0.022, segments=6, mat_name="steel_wire_rope", col=col_head, parent=turret)
    C.make_rod("HoistRope_ApexToRoot", (0.0, -0.22, APEX_Z - 0.72), (0.0, 1.25, JIB_Z + 0.28),
               radius=0.022, segments=6, mat_name="steel_wire_rope", col=col_head, parent=turret)

    # ---- 4 Precast Concrete Counterweight Slabs with Bold Red Safety Stripes (Y = -12.2..-14.95) ----
    cw_hanger = C.MeshBatch()
    for kk in range(4):
        y1 = -(CJ_LEN - 2.80 + kk * 0.70)
        y0 = y1 - 0.64
        C.make_box_bounds(
            f"Counterweight_Slab_{kk+1}", -1.10, 1.10, y0, y1,
            JIB_Z - 2.30, JIB_Z + 0.34, bevel=0.025, bevel_segs=2,
            mat_name="concrete_ballast", col=col_jib, parent=turret, box_uv_scale=0.45
        )
        # Bold signal-red warning stripe wrapping each concrete slab
        C.make_box_bounds(
            f"Counterweight_RedStripe_{kk+1}", -1.115, 1.115, y0 - 0.008, y1 + 0.008,
            JIB_Z - 1.14, JIB_Z - 0.88,
            mat_name="crane_signal_red", col=col_jib, parent=turret, smooth=False
        )
        # Galvanized steel top hanger brackets hooking cleanly over the counter-jib girders
        ym = 0.5 * (y0 + y1)
        for sx in (-1.0, 1.0):
            cw_hanger.add_box(sx * 0.90 - 0.20, sx * 0.90 + 0.20, ym - 0.14, ym + 0.14,
                              JIB_Z + 0.30, JIB_Z + 0.56)
    cw_hanger.build("Counterweight_Hangers_Galv", mat_name="galvanized_steel", col=col_jib, parent=turret)

    # ---- 3 Red Aviation Obstruction Lights (Apex, Jib Tip, Counter-Jib Tail) ----
    beacons = [
        ("Apex", (0.0, 0.0, APEX_Z + 0.32), (0.0, 0.0, APEX_Z + 0.14)),
        ("JibTip", (0.0, JIB_LEN - 0.05, JIB_TOP + 0.18), (0.0, JIB_LEN - 0.05, JIB_TOP - 0.25)),
        ("Tail", (0.0, -(CJ_LEN - 0.25), JIB_Z + 0.68), (0.0, -(CJ_LEN - 0.25), JIB_Z + 0.25)),
    ]
    for btag, bpos, bbase in beacons:
        C.make_rod(f"ObstructionLight_Stalk_{btag}", bbase, bpos, radius=0.032, segments=8,
                   mat_name="dark_steel", col=col_head, parent=turret)
        C.make_cylinder(f"ObstructionLight_Globe_{btag}", radius=0.115, r_top=0.085, depth=0.18,
                        segments=14, axis="Z", location=bpos, bevel=0.030,
                        mat_name="aviation_beacon_red", col=col_head, parent=turret)

    # ---- `Trolley` (child of `Turret`, pivoted at (0, 0, 0), slides along +Y!) ----
    trolley = C.make_empty("Trolley", location=(0.0, 0.0, 0.0), col=col_jib, parent=turret, size=0.40)
    # Underslung carriage plate below bottom chords (Z = 30.76 .. 30.92)
    C.make_box_bounds("Trolley_MainFrame", -JIB_HALF - 0.16, JIB_HALF + 0.16, -0.72, 0.72,
                      SHEAVE_Z - 0.24, SHEAVE_Z - 0.08, bevel=0.012,
                      mat_name="tower_yellow", col=col_jib, parent=trolley)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        # Outer side roller carriage cheeks straddling the jib bottom rails (X = +/-0.72)
        cx_w = sx * (JIB_HALF + 0.12)
        C.make_box_bounds(f"Trolley_SideCheek_{stag}", cx_w - 0.045, cx_w + 0.045, -0.68, 0.68,
                          SHEAVE_Z - 0.24, JIB_Z + 0.34, bevel=0.008,
                          mat_name="tower_yellow", col=col_jib, parent=trolley)
        # 2 flanged steel rail rollers per side riding directly on top of bottom rail (Z = 31.50)
        for ry, rtag in ((-0.46, "R"), (0.46, "F")):
            C.make_cylinder(f"Trolley_Roller_{stag}_{rtag}", radius=0.105, depth=0.075, segments=16, axis="X",
                            location=(sx * JIB_HALF, ry, JIB_Z + 0.28), bevel=0.006,
                            mat_name="forged_steel", col=col_jib, parent=trolley)
            C.make_cylinder(f"Trolley_RollerAxle_{stag}_{rtag}", radius=0.036, depth=0.26, segments=10, axis="X",
                            location=(sx * (JIB_HALF + 0.04), ry, JIB_Z + 0.28),
                            mat_name="dark_steel", col=col_jib, parent=trolley)
        # Twin grooved hoist rope sheaves centered at exact TOWER_GEOMETRY.sheave = 31.00 m
        C.make_cylinder(f"Trolley_HoistSheave_{stag}", radius=0.22, depth=0.075, segments=20, axis="X",
                        location=(sx * 0.16, 0.0, SHEAVE_Z), bevel=0.008,
                        mat_name="forged_steel", col=col_jib, parent=trolley)
        # Sheave cheek guard plates
        C.make_box_bounds(f"Trolley_SheavePlate_{stag}", sx * 0.24 - 0.02, sx * 0.24 + 0.02, -0.26, 0.26,
                          SHEAVE_Z - 0.24, SHEAVE_Z + 0.22,
                          mat_name="dark_steel", col=col_jib, parent=trolley)
        # Black rubber end-stop bumpers mounted directly into front & rear ends of trolley side cheeks
        for by, btag in ((-0.70, "R"), (0.70, "F")):
            C.make_cylinder(f"Trolley_Bumper_{stag}_{btag}", radius=0.048, depth=0.09, segments=10, axis="Y",
                            location=(cx_w, by, JIB_Z + 0.08),
                            mat_name="rubber_black", col=col_jib, parent=trolley)
    # Cross-axle uniting both hoist sheaves cleanly to the trolley frame
    C.make_cylinder("Trolley_SheaveShaft", radius=0.048, depth=0.58, segments=14, axis="X",
                    location=(0.0, 0.0, SHEAVE_Z), mat_name="chrome", col=col_jib, parent=trolley)

    # ---- `Anemometer` (child of `Turret`, pivoted at (0, 0, 40.60), spins about +Z) ----
    anemo = C.make_empty("Anemometer", location=(0.0, 0.0, ANEMO_Z), col=col_head, parent=turret, size=0.20)
    C.make_cylinder("Anemometer_Hub", radius=0.048, depth=0.09, segments=14, axis="Z",
                    location=(0.0, 0.0, 0.0), bevel=0.008,
                    mat_name="galvanized_steel", col=col_head, parent=anemo)
    for kk in range(3):
        ang = kk * (2.0 * math.pi / 3.0)
        ca, sa = math.cos(ang), math.sin(ang)
        tip = (ca * 0.32, sa * 0.32, 0.0)
        C.make_rod(f"Anemometer_Arm_{kk+1}", (0.0, 0.0, 0.0), tip, radius=0.012, segments=8,
                   mat_name="galvanized_steel", col=col_head, parent=anemo)
        # Tangential hemispherical wind cup
        bm_cup = bmesh.new()
        bmesh.ops.create_uvsphere(bm_cup, u_segments=12, v_segments=8, radius=0.064)
        # Keep hemisphere oriented along tangent direction
        tang_rot = Matrix.Rotation(ang + math.pi * 0.5, 3, "Z")
        bmesh.ops.scale(bm_cup, vec=Vector((0.75, 1.0, 1.0)), verts=bm_cup.verts)
        bmesh.ops.rotate(bm_cup, matrix=tang_rot, verts=bm_cup.verts)
        C.create_mesh_object(f"Anemometer_Cup_{kk+1}", bm_cup, mat_name="crane_signal_red",
                             col=col_head, parent=anemo, smooth=True, edge_split_deg=45.0,
                             location=tip)


# ---------------------------------------------------------------------------
# Build Entrypoint
# ---------------------------------------------------------------------------

def build():
    C.reset_scene()
    col_root = C.get_or_create_collection("TowerCrane_50m")
    col_base = C.get_or_create_collection("01_Foundation_Base_Mast", parent=col_root)
    col_head = C.get_or_create_collection("02_SlewingHead_Cab_Winch", parent=col_root)
    col_jib = C.get_or_create_collection("03_Jib_CounterJib_Trolley", parent=col_root)

    root = C.make_empty("TowerCrane_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.80)

    build_foundation_and_ballast(root, col_base)
    build_lattice_mast(root, col_base)
    build_turret_superstructure(root, col_head, col_jib)
    bpy.context.view_layer.update()

    # Export clean GLB BEFORE adding studio floor/lights/cameras!
    C.export_clean_glb("tower_crane.glb")

    # Attach bright outdoor daylight studio environment for 50 m tall crane
    C.setup_studio(
        cam_loc=(-58.0, 56.0, 23.0),
        cam_tgt=(0.0, 18.0, 20.5),
        lens=28.0,
        floor_size=280.0,
        light_scale=5.0,
        clip_end=500.0,
        sky_mode="outdoor",
    )
    C.save_blend("tower_crane.blend")

    # Run immediate BVH + bounds check
    C.run_world_space_bvh_audit("tower_crane")


if __name__ == "__main__":
    build()

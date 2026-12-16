#!/usr/bin/env python3
"""
Build 1:1 Photorealistic Landmark #1 for DriveSim 3.0.0 (`world-ru-west`):
  ru_moscow_city_kutuzovsky_hub.glb
  - Moscow-City iconic skyscrapers (1:1 real heights):
      * Federation Tower Vostok (374 m) & Zapad (242 m) curved twin glass sails
      * Evolution Tower (246 m) DNA double-helix twisted tower with white corner ribbons & crown arch
      * Mercury City Tower (339 m) copper-golden stepped skyscraper with bold silver exoskeleton frames
      * Imperia Tower (239 m) teal-blue glass tower with elliptical riverside facade arch
  - Bagration Bridge: tubular curved-glass pedestrian gallery with blue LED fascia,
    overhead V-truss steel beam & flared white concrete Y-piers over the Moskva River
  - Kutuzovsky Prospekt & Presnenskaya Embankment: drivable multi-lane avenue,
    2 Russian GOST overhead highway gantries (blue + green), yellow-bordered 5.19.1
    crosswalk signs, dark-glass Moscow Mosgortrans transit shelter & modern Moscow lamps.

ZERO baked geometric trees. ZERO literal Cyrillic characters. PolyHaven PBR baseline JPEGs.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python build_moscow_city_kutuzovsky.py
"""
import math
import os
import sys
import bpy
from mathutils import Matrix, Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import ru_west_common as rc

UV_MC = {
    "gantry_blue": rc.uv_rect(0, 0, 1024, 256, 1024, 1024, 2),
    "gantry_green": rc.uv_rect(0, 256, 1024, 512, 1024, 1024, 2),
    "gost_5191": rc.uv_rect(0, 512, 256, 768, 1024, 1024, 2),
    "speed_80": rc.uv_rect(256, 512, 512, 768, 1024, 1024, 2),
    "shelter_board": rc.uv_rect(512, 512, 1024, 768, 1024, 1024, 2),
    "bagration_gal": rc.uv_rect(0, 768, 1024, 962, 1024, 1024, 2),
    "bagration_hdr": rc.uv_rect(0, 964, 1024, 1024, 1024, 1024, 2),
}


def build_materials():
    mats = [
        rc.make_pbr_mat("MC_Asphalt", "ru_asphalt.jpg", "ru_asphalt_nor.jpg", normal_str=0.45, rough_val=0.86, spec=0.20),              # 0
        rc.make_pbr_mat("MC_Granite", "ru_pink_granite.jpg", "ru_pink_granite_nor.jpg", normal_str=0.55, rough_val=0.72, spec=0.32),   # 1
        rc.make_pbr_mat("MC_Concrete", "ru_arch_concrete.jpg", "ru_white_limestone_nor.jpg", normal_str=0.35, rough_val=0.82),         # 2
        rc.make_pbr_mat("MC_Steel", "ru_brushed_steel.jpg", "ru_brushed_steel_nor.jpg", normal_str=0.35, rough_val=0.34, metallic=0.82), # 3
        rc.make_pbr_mat("MC_Glass_Fed", "ru_glass_federation.jpg", None, rough_val=0.14, metallic=0.58, spec=0.85),                    # 4
        rc.make_pbr_mat("MC_Glass_Mercury", "ru_glass_mercury.jpg", None, rough_val=0.14, metallic=0.72, spec=0.90),                   # 5
        rc.make_pbr_mat("MC_Glass_Evo", "ru_glass_evolution.jpg", None, rough_val=0.15, metallic=0.55, spec=0.85),                     # 6
        rc.make_pbr_mat("MC_Glass_Imperia", "ru_glass_imperia.jpg", None, rough_val=0.15, metallic=0.58, spec=0.85),                   # 7
        rc.make_pbr_mat("MC_Atlas", "atlas_moscow_city.jpg", None, rough_val=0.42, spec=0.40, emission_str=0.12),                      # 8
        rc.make_solid_mat("MC_Water", (0.04, 0.13, 0.21), roughness=0.12, metallic=0.12, spec=0.88),                                   # 9
        rc.make_solid_mat("MC_PaintWhite", (0.92, 0.93, 0.94), roughness=0.78, spec=0.15),                                             # 10
        rc.make_solid_mat("MC_PaintYellow", (0.92, 0.78, 0.08), roughness=0.76, spec=0.18),                                            # 11
        rc.make_solid_mat("MC_DarkMetal", (0.09, 0.11, 0.14), roughness=0.36, metallic=0.78, spec=0.55),                               # 12
        rc.make_solid_mat("MC_ShelterGlass", (0.08, 0.16, 0.24), roughness=0.10, metallic=0.22, spec=0.85, alpha=0.68),                # 13
        rc.make_solid_mat("MC_BenchWood", (0.42, 0.26, 0.14), roughness=0.72, spec=0.22),                                              # 14
        rc.make_solid_mat("MC_WhiteRibbon", (0.90, 0.92, 0.95), roughness=0.28, metallic=0.45, spec=0.68),                             # 15
        rc.make_solid_mat("MC_LampGlow", (1.0, 0.94, 0.78), roughness=0.20, emission_rgb=(1.0, 0.92, 0.72), emission_str=2.2),         # 16
    ]
    return mats


def build_evolution_tower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float, height: float = 246.0):
    """
    DNA double-helix twisted skyscraper (246 m, 44 stages, 152 deg total twist)
    with sculpted continuous white corner ribbons and crowning circular white arch.
    """
    n_stages = 44
    hw = 17.8  # 35.6 m square footprint
    total_twist = math.radians(152.0)

    def ring_pts(z_h, half_w, twist):
        c, s = math.cos(twist), math.sin(twist)
        corners = [(-half_w, -half_w), (half_w, -half_w), (half_w, half_w), (-half_w, half_w)]
        return [Vector((cx + x * c - y * s, cy + x * s + y * c, z_h)) for x, y in corners]

    prev_pts = ring_pts(z0, hw, 0.0)
    prev_rib = ring_pts(z0, hw + 0.85, 0.0)
    for st in range(1, n_stages + 1):
        t = st / n_stages
        z_cur = z0 + t * height
        tw = t * total_twist
        cur_pts = ring_pts(z_cur, hw, tw)
        cur_rib = ring_pts(z_cur, hw + 0.85, tw)

        # Twisted reflective curtain wall faces (4 sides)
        for i in range(4):
            ni = (i + 1) % 4
            v0 = (st - 1) * 0.42
            v1 = st * 0.42
            mb.add_quad(prev_pts[i], prev_pts[ni], cur_pts[ni], cur_pts[i],
                        [(0.0, v0), (3.0, v0), (3.0, v1), (0.0, v1)], 6, smooth=False)
            # Bold twisting white-silver DNA corner ribbons on all 4 vertical corners
            mb.add_cyl(prev_rib[i], cur_rib[i], 0.95, 0.95, 6, 15, cap0=False, cap1=False, smooth=True)
            # Crisp horizontal white floor louver ring every 2nd stage
            if st % 2 == 0:
                mb.add_cyl(cur_rib[i], cur_rib[ni], 0.36, 0.36, 4, 15, cap0=False, cap1=False, smooth=False)
        prev_pts = cur_pts
        prev_rib = cur_rib

    # Rooftop helipad & signature crowning twin white sculptural arches (matching ref_moscow_city_towers.jpg!)
    mb.add_poly(prev_pts, [(0, 0), (1, 0), (1, 1), (0, 1)], 2)
    mb.add_cyl(Vector((cx, cy, z0 + height)), Vector((cx, cy, z0 + height + 1.2)), 12.5, 12.5, 20, 2)
    for diag in (0, 1):
        p_a = prev_rib[diag]
        p_b = prev_rib[diag + 2]
        n_arc = 12
        arch_pts = []
        for k in range(n_arc + 1):
            u = k / n_arc
            pt = p_a.lerp(p_b, u)
            pt.z += math.sin(u * math.pi) * 16.5
            arch_pts.append(pt)
        for k in range(n_arc):
            mb.add_cyl(arch_pts[k], arch_pts[k + 1], 0.92, 0.92, 8, 15)


def build_federation_towers(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Federation Tower twin curved-sail skyscrapers:
      - Vostok (East): 374 m tall (tallest building in Moscow-City!)
      - Zapad (West):  242 m tall
    Rising from shared architectural podium with curved lenticular curtain-wall hulls.
    """
    # Shared granite/glass podium
    mb.add_box(Vector((cx, cy, z0 + 9.0)), Vector((66.0, 42.0, 18.0)), 0.0, 2, uv_scale=8.0)
    mb.add_box(Vector((cx, cy, z0 + 9.5)), Vector((64.0, 42.6, 13.0)), 0.0, 4, uv_scale=10.0)

    def make_sail(sx, sy, h, flip_x: float, rx: float, ry: float):
        # Smooth curved triangular-sail cross-section (16-segment lens/sail)
        ring = []
        n_seg = 16
        for i in range(n_seg):
            a = 2.0 * math.pi * i / n_seg
            px = math.cos(a) * rx
            py = math.sin(a) * ry * (1.0 - 0.26 * flip_x * math.cos(a))
            ring.append((sx + px, sy + py))
        # Build tiered sections with horizontal sky-lobby mechanical bands
        tiers = [0.0, 0.28, 0.56, 0.82, 0.96, 1.0]
        for k in range(len(tiers) - 1):
            za = z0 + 18.0 + tiers[k] * (h - 18.0)
            zb = z0 + 18.0 + tiers[k + 1] * (h - 18.0)
            shrink = 1.0 - 0.08 * (tiers[k + 1] ** 2)
            r_scaled = [(sx + (x - sx) * shrink, sy + (y - sy) * shrink) for x, y in ring]
            mb.add_prism(r_scaled, za, zb, 4, 3, uv_scale=14.0)
            # Horizontal silver sky-lobby cornice band
            r_band = [(sx + (x - sx) * (shrink * 1.025), sy + (y - sy) * (shrink * 1.025)) for x, y in ring]
            mb.add_prism(r_band, zb - 1.6, zb + 0.2, 3, 3, uv_scale=8.0)
        # Crown chamfered glass parapet fin
        mb.add_box(Vector((sx, sy, z0 + h + 6.5)), Vector((rx * 1.4, 2.2, 13.0)), 0.0, 3, uv_scale=6.0)

    # Vostok (East, 374 m) and Zapad (West, 242 m)
    make_sail(cx + 18.0, cy + 2.0, 374.0, +1.0, 17.5, 16.5)
    make_sail(cx - 18.5, cy - 2.0, 242.0, -1.0, 16.0, 15.0)


def build_mercury_city_tower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Mercury City Tower (339 m) — unmistakable stepped copper-golden reflective glass skyscraper
    with crisp silver-white angular exoskeleton frames (matched to ref_moscow_city_towers.jpg!).
    """
    # 3 dramatic stepped chamfered tiers: base (0..185 m), mid (185..258 m), upper+crown (258..339 m)
    tiers = [
        (0.0, 185.0, 44.0, 36.0, 0.0),
        (185.0, 258.0, 36.0, 30.0, 4.0),
        (258.0, 314.0, 28.0, 24.0, 8.0),
        (314.0, 339.0, 20.0, 18.0, 10.0),
    ]
    for za, zb, wx, wy, x_shift in tiers:
        tcx = cx + x_shift
        hx, hy = wx * 0.5, wy * 0.5
        ch = 4.5
        ring = [
            (tcx - hx + ch, cy - hy), (tcx + hx - ch, cy - hy),
            (tcx + hx, cy - hy + ch), (tcx + hx, cy + hy - ch),
            (tcx + hx - ch, cy + hy), (tcx - hx + ch, cy + hy),
            (tcx - hx, cy + hy - ch), (tcx - hx, cy - hy + ch),
        ]
        mb.add_prism(ring, z0 + za, z0 + zb, 5, 3, uv_scale=14.0)
        # Signature bold silver-white exoskeleton vertical & horizontal corner frames!
        for rx, ry in ring:
            mb.add_cyl(Vector((rx, ry, z0 + za)), Vector((rx, ry, z0 + zb)), 0.72, 0.72, 6, 15)
        for i in range(len(ring)):
            a = ring[i]
            b = ring[(i + 1) % len(ring)]
            mb.add_cyl(Vector((a[0], a[1], z0 + zb)), Vector((b[0], b[1], z0 + zb)), 0.85, 0.85, 6, 15)
            # Mid-height white diagonal/horizontal structural framing accents
            zm = z0 + 0.5 * (za + zb)
            mb.add_cyl(Vector((a[0], a[1], zm)), Vector((b[0], b[1], zm)), 0.45, 0.45, 4, 15)
    # Iconic sloped media-crown chamfer crest
    mb.add_box(Vector((cx + 10.0, cy, z0 + 341.0)), Vector((18.0, 16.0, 4.5)), 0.0, 15, uv_scale=6.0)


def build_imperia_tower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Imperia Tower (239 m) — sleek teal-blue reflective glass slab right on Presnenskaya Embankment
    with the signature glowing white parabolic/elliptical glass arch cutout across its wide facade.
    """
    W, D, H = 46.0, 24.0, 239.0
    mb.add_box(Vector((cx, cy, z0 + H * 0.5)), Vector((W, D, H)), 0.0, 7, uv_scale=13.0)
    # Horizontal silver facade louvers every 14 m
    for zh in range(16, int(H), 14):
        mb.add_box(Vector((cx, cy, z0 + zh)), Vector((W + 0.9, D + 0.9, 0.55)), 0.0, 15, uv_scale=8.0)
    # Iconic tall curved parabolic silver arch rib across south (river-facing) and north facades!
    for sy_sgn in (-1.0, 1.0):
        fy = cy + sy_sgn * (D * 0.5 + 0.55)
        n_arc = 20
        pts = []
        for k in range(n_arc + 1):
            u = k / n_arc
            ang = u * math.pi
            px = cx - math.cos(ang) * (W * 0.46)
            pz = z0 + 18.0 + math.sin(ang) * (H - 26.0)
            pts.append(Vector((px, fy, pz)))
        for k in range(n_arc):
            mb.add_cyl(pts[k], pts[k + 1], 0.85, 0.85, 8, 15)
    # Rooftop curved crown rim
    mb.add_box(Vector((cx, cy, z0 + H + 1.5)), Vector((W + 1.2, D + 1.2, 3.0)), 0.0, 3, uv_scale=6.0)


def build_bagration_bridge(mb: rc.MeshBuilder, x_pos: float, y_south: float, y_north: float):
    """
    Iconic Bagration Pedestrian Bridge over Moskva River (matched to ref_moscow_city_bagration.jpg):
      - Cylindrical glass-and-silver double-deck gallery tube with illuminated blue LED gallery fascia
      - Exposed silver-steel V-truss overhead structural spine
      - Flared sculpted white concrete Y-shaped river piers
      - Twin glazed portal lobbies at Kutuzovsky & Moscow-City ends.
    """
    span = y_north - y_south
    z_deck = 6.8
    r_tube = 4.3
    n_bays = 16
    segs = 18

    # Cylindrical glazed pedestrian tube running along Y from y_south to y_north
    for b in range(n_bays):
        ya = y_south + (b / n_bays) * span
        yb = y_south + ((b + 1) / n_bays) * span
        for s in range(segs):
            a0 = 2.0 * math.pi * s / segs
            a1 = 2.0 * math.pi * (s + 1) / segs
            p0 = Vector((x_pos + math.cos(a0) * r_tube, ya, z_deck + math.sin(a0) * r_tube))
            p1 = Vector((x_pos + math.cos(a1) * r_tube, ya, z_deck + math.sin(a1) * r_tube))
            p2 = Vector((x_pos + math.cos(a1) * r_tube, yb, z_deck + math.sin(a1) * r_tube))
            p3 = Vector((x_pos + math.cos(a0) * r_tube, yb, z_deck + math.sin(a0) * r_tube))
            # Side gallery windows use blue-lit Bagration atlas; top/bottom belly use brushed steel
            if abs(math.cos(0.5 * (a0 + a1))) > 0.45:
                u0, v0, u1, v1 = UV_MC["bagration_gal"]
                mb.add_quad(p0, p1, p2, p3, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], 8, smooth=True)
            else:
                mb.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 3, smooth=True)
        # External structural steel circumferential ring rib
        for s in range(segs):
            a0 = 2.0 * math.pi * s / segs
            a1 = 2.0 * math.pi * (s + 1) / segs
            q0 = Vector((x_pos + math.cos(a0) * (r_tube + 0.16), ya, z_deck + math.sin(a0) * (r_tube + 0.16)))
            q1 = Vector((x_pos + math.cos(a1) * (r_tube + 0.16), ya, z_deck + math.sin(a1) * (r_tube + 0.16)))
            mb.add_cyl(q0, q1, 0.14, 0.14, 5, 15, cap0=False, cap1=False)

    # Signature overhead structural steel V-truss box spine rising above the cylindrical tube!
    z_top = z_deck + r_tube + 3.4
    for sx in (-2.4, 2.4):
        mb.add_cyl(Vector((x_pos + sx, y_south, z_top)), Vector((x_pos + sx, y_north, z_top)), 0.32, 0.32, 8, 15)
        mb.add_cyl(Vector((x_pos + sx * 1.45, y_south, z_deck + r_tube - 0.3)),
                   Vector((x_pos + sx * 1.45, y_north, z_deck + r_tube - 0.3)), 0.24, 0.24, 8, 3)
        for b in range(n_bays):
            ya = y_south + (b / n_bays) * span
            ym = y_south + ((b + 0.5) / n_bays) * span
            yb = y_south + ((b + 1) / n_bays) * span
            mb.add_cyl(Vector((x_pos + sx * 1.45, ya, z_deck + r_tube - 0.3)),
                       Vector((x_pos + sx, ym, z_top)), 0.20, 0.20, 6, 15)
            mb.add_cyl(Vector((x_pos + sx, ym, z_top)),
                       Vector((x_pos + sx * 1.45, yb, z_deck + r_tube - 0.3)), 0.20, 0.20, 6, 15)
    # Cross ties along top truss
    for b in range(n_bays + 1):
        yy = y_south + (b / n_bays) * span
        mb.add_cyl(Vector((x_pos - 2.4, yy, z_top)), Vector((x_pos + 2.4, yy, z_top)), 0.18, 0.18, 6, 3)

    # Flared white concrete river piers standing in the Moskva River
    for py in (y_south + 10.0, y_north - 10.0):
        mb.add_box(Vector((x_pos, py, -1.6)), Vector((9.6, 4.2, 6.2)), 0.0, 2, uv_scale=4.0)
        for sx in (-3.2, 3.2):
            mb.add_cyl(Vector((x_pos + sx, py, 1.2)), Vector((x_pos + sx * 1.35, py, z_deck - 2.4)), 0.95, 1.25, 8, 2)

    # South & North glazed entrance lobbies (with Bagration Bridge sign header!)
    for py, face_y in ((y_south - 3.5, -1.0), (y_north + 4.5, 1.0)):
        mb.add_box(Vector((x_pos, py, 5.5)), Vector((14.5, 8.2, 11.0)), 0.0, 2, uv_scale=5.0)
        mb.add_box(Vector((x_pos, py + face_y * 4.15, 5.2)), Vector((12.4, 0.25, 8.2)), 0.0, 4, uv_scale=6.0)
        mb.add_sign_panel(
            Vector((x_pos, py + face_y * 4.35, 10.2)),
            Vector((0.0, face_y, 0.0)),
            10.5, 1.25, UV_MC["bagration_hdr"], 8, 12, depth=0.14,
        )


def build_kutuzovsky_and_embankment(mb: rc.MeshBuilder):
    """
    Drivable 8-lane Kutuzovsky Prospekt + Moskva River channel + Presnenskaya Embankment
    + 2 Russian GOST overhead highway gantries + yellow-bordered 5.19.1 crosswalk signs
    + dark-glass Moscow Mosgortrans transit shelter + modern streetlamps.
    """
    # 1. Moskva River water surface (Y = -10..+48 m, Z = -4.2 m)
    mb.add_box(Vector((0.0, 19.0, -4.4)), Vector((210.0, 60.0, 0.4)), 0.0, 9, uv_scale=20.0)

    # 2. Pink-granite Moskva River embankment walls & riverside promenades
    # South bank promenade (Y = -16..-10 m) & North Presnenskaya promenade (Y = +48..+54 m)
    for y_wall, y_prom in ((-10.4, -13.2), (48.4, 51.2)):
        mb.add_box(Vector((0.0, y_wall, -2.0)), Vector((210.0, 1.2, 4.6)), 0.0, 1, uv_scale=4.0)
        mb.add_box(Vector((0.0, y_wall, 0.58)), Vector((210.0, 0.62, 0.96)), 0.0, 1, uv_scale=3.0)  # granite parapet
        mb.add_box(Vector((0.0, y_prom, -0.05)), Vector((210.0, 5.8, 0.24)), 0.0, 1, uv_scale=5.0)

    # 3. Kutuzovsky Prospekt 8-lane arterial road deck (Y = -36..-16 m, Z = 0.0 m)
    mb.add_box(Vector((0.0, -26.0, -0.15)), Vector((210.0, 20.5, 0.30)), 0.0, 0, uv_scale=8.0)
    # South sidewalk (Y = -41..-36 m)
    mb.add_box(Vector((0.0, -38.5, -0.04)), Vector((210.0, 5.2, 0.24)), 0.0, 1, uv_scale=4.5)
    # Central concrete jersey divider along Kutuzovsky median (Y = -26 m)
    mb.add_box(Vector((0.0, -26.0, 0.42)), Vector((206.0, 0.72, 0.84)), 0.0, 2, uv_scale=3.0)
    # Crisp white lane lines & double median stripes
    for dy in (-9.6, 9.6):
        mb.add_box(Vector((0.0, -26.0 + dy, 0.02)), Vector((208.0, 0.18, 0.02)), 0.0, 10, uv_scale=4.0)
    for lane_y in (-32.4, -29.2, -22.8, -19.6):
        for dx in range(-96, 98, 9):
            mb.add_box(Vector((dx, lane_y, 0.02)), Vector((4.2, 0.14, 0.02)), 0.0, 10, uv_scale=2.0)

    # Russian white-and-yellow GOST zebra pedestrian crosswalk across Kutuzovsky at X = +14 m!
    for idx, zy in enumerate(range(-35, -16)):
        mat_c = 10 if idx % 2 == 0 else 11
        mb.add_box(Vector((14.0, zy + 0.5, 0.025)), Vector((3.8, 0.52, 0.02)), 0.0, mat_c, uv_scale=2.0)

    # 4. Presnenskaya Embankment road (Y = +54..+66 m) + Moscow-City grand granite podium (Y = +66..+144 m)
    mb.add_box(Vector((0.0, 60.0, -0.15)), Vector((210.0, 12.5, 0.30)), 0.0, 0, uv_scale=8.0)
    mb.add_box(Vector((0.0, 60.0, 0.02)), Vector((208.0, 0.18, 0.02)), 0.0, 10, uv_scale=4.0)
    mb.add_box(Vector((0.0, 105.0, 0.5)), Vector((210.0, 78.0, 1.4)), 0.0, 2, uv_scale=12.0)

    # 5. TWO ICONIC RUSSIAN GOST OVERHEAD HIGHWAY GANTRIES spanning Kutuzovsky Prospekt!
    # Gantry A (West @ X = -28 m): Blue GOST (M1 Smolensk / Kutuzovsky / TTK / Moscow-City)
    mb.add_gost_gantry(
        Vector((-28.0, -26.0, 0.0)), 22.8, Vector((-1.0, 0.0, 0.0)), 6.4,
        UV_MC["gantry_blue"], UV_MC["gantry_green"], 8, 3, 2,
    )
    # Gantry B (East @ X = +46 m): Green GOST Motorway (M1 E30 Smolensk / Moscow-City / Bagration)
    mb.add_gost_gantry(
        Vector((46.0, -26.0, 0.0)), 22.8, Vector((-1.0, 0.0, 0.0)), 6.4,
        UV_MC["gantry_green"], UV_MC["gantry_blue"], 8, 3, 2,
    )

    # 6. Authentic Russian GOST yellow-bordered 5.19.1 pedestrian crosswalk signs at X = +14 m
    for py, fdir in ((-15.4, Vector((-1.0, 0.0, 0.0))), (-36.6, Vector((1.0, 0.0, 0.0)))):
        mb.add_gost_crosswalk_post(Vector((11.6, py, 0.05)), fdir, UV_MC["gost_5191"], 8, 3)
        mb.add_gost_crosswalk_post(Vector((16.4, py, 0.05)), -fdir, UV_MC["gost_5191"], 8, 3)
    # Speed limit '80' GOST pole sign
    mb.add_cyl(Vector((-16.0, -15.4, 0.05)), Vector((-16.0, -15.4, 3.35)), 0.045, 0.042, 8, 3)
    mb.add_sign_panel(Vector((-16.0, -15.4, 2.75)), Vector((-1.0, 0.0, 0.0)), 0.85, 0.85, UV_MC["speed_80"], 8, 3, depth=0.04, double_sided=True)

    # 7. Authentic Dark-Glass Moscow Mosgortrans Transit Shelters on Kutuzovsky Prospekt!
    mb.add_moscow_transit_shelter(
        Vector((-19.5, -14.4, 0.06)), Vector((0.0, -1.0, 0.0)),
        UV_MC["shelter_board"], 8, 12, 13, 14,
    )
    mb.add_moscow_transit_shelter(
        Vector((28.0, -37.8, 0.06)), Vector((0.0, 1.0, 0.0)),
        UV_MC["shelter_board"], 8, 12, 13, 14,
    )

    # 8. Modern dark-steel Moscow boulevard streetlamps along Kutuzovsky & embankments
    for lx in range(-84, 88, 24):
        for ly, arm_dir in ((-15.6, -1.0), (-36.4, 1.0), (53.2, 1.0)):
            if abs(lx) < 9.0 and ly > -18.0 and ly < 55.0:
                continue  # keep clear of Bagration bridge lobbies
            mb.add_cyl(Vector((lx, ly, 0.05)), Vector((lx, ly, 8.6)), 0.12, 0.07, 8, 12)
            mb.add_cyl(Vector((lx, ly, 8.4)), Vector((lx, ly + arm_dir * 1.9, 8.85)), 0.06, 0.05, 6, 12)
            mb.add_box(Vector((lx, ly + arm_dir * 2.05, 8.78)), Vector((0.42, 0.78, 0.14)), 0.0, 16)


def main():
    rc.clear_scene()
    mats = build_materials()
    mb = rc.MeshBuilder()

    build_kutuzovsky_and_embankment(mb)
    build_bagration_bridge(mb, x_pos=0.0, y_south=-10.0, y_north=48.0)
    build_evolution_tower(mb, cx=12.0, cy=92.0, z0=1.2, height=246.0)
    build_federation_towers(mb, cx=-76.0, cy=118.0, z0=1.2)
    build_mercury_city_tower(mb, cx=66.0, cy=112.0, z0=1.2)
    build_imperia_tower(mb, cx=-34.0, cy=78.0, z0=1.2)

    rc.export_glb(mb, mats, "Moscow_City_Kutuzovsky_Hub", "ru_moscow_city_kutuzovsky_hub")


if __name__ == "__main__":
    main()

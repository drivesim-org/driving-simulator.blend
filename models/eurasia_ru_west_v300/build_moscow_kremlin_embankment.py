#!/usr/bin/env python3
"""
Build 1:1 Photorealistic Landmark #2 for DriveSim 3.0.0 (`world-ru-west`):
  ru_moscow_kremlin_embankment.glb
  - Moscow Kremlin red-brick fortress wall with authentic V-notched swallowtail merlons
    & corner/curtain watchtowers with emerald-green glazed tent spires
  - Spasskaya Tower (71 m): red-brick shaft, white-limestone Gothic-Renaissance pinnacles
    & arcades, 4 giant black-and-gold Roman-numeral clock faces, open belfry, emerald-green
    ribbed tent spire & glowing 3D ruby five-pointed Kremlin star
  - Saint Basil's Cathedral (47.5 m): central red-brick tented Intercession tower & 8
    vibrant multicolored swirled/diamond/chevron/striped sculpted onion domes on white &
    red kokoshnik gables over granite Red Square cobbles
  - Bolshoy Moskvoretsky Bridge: shallow pink-granite-clad arch with iconic white circular
    spandrel medallions spanning the Moskva River & drivable Kremlyovskaya Embankment with
    Russian GOST blue overhead sign, 5.19.1 crosswalk signs & neoclassical Moscow lamps.

ZERO baked geometric trees. ZERO literal Cyrillic characters. PolyHaven PBR baseline JPEGs.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python build_moscow_kremlin_embankment.py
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

UV_KR = {
    "clock_face": rc.uv_rect(0, 0, 512, 512, 1024, 1024, 4),
    "gost_emb": rc.uv_rect(512, 0, 1024, 256, 1024, 1024, 2),
    "gost_5191": rc.uv_rect(512, 256, 768, 512, 1024, 1024, 2),
    "bridge_med": rc.uv_rect(768, 256, 1024, 512, 1024, 1024, 4),
    "basil_wall": rc.uv_rect(0, 512, 512, 1024, 1024, 1024, 2),
    "spass_arch": rc.uv_rect(512, 512, 1024, 1024, 1024, 1024, 2),
}


def build_materials():
    mats = [
        rc.make_pbr_mat("KR_Brick", "ru_kremlin_brick.jpg", "ru_kremlin_brick_nor.jpg", normal_str=0.65, rough_val=0.82),             # 0
        rc.make_pbr_mat("KR_WhiteStone", "ru_white_limestone.jpg", "ru_white_limestone_nor.jpg", normal_str=0.50, rough_val=0.76),    # 1
        rc.make_pbr_mat("KR_GreenTile", "ru_kremlin_green_tile.jpg", "ru_kremlin_green_tile_nor.jpg", normal_str=0.55, rough_val=0.44), # 2
        rc.make_pbr_mat("KR_PinkGranite", "ru_pink_granite.jpg", "ru_pink_granite_nor.jpg", normal_str=0.55, rough_val=0.68),         # 3
        rc.make_pbr_mat("KR_Cobble", "ru_red_square_cobble.jpg", "ru_red_square_cobble_nor.jpg", normal_str=0.60, rough_val=0.84),    # 4
        rc.make_pbr_mat("KR_Asphalt", "ru_asphalt.jpg", "ru_asphalt_nor.jpg", normal_str=0.45, rough_val=0.86, spec=0.20),            # 5
        rc.make_pbr_mat("KR_Atlas", "atlas_moscow_kremlin.jpg", None, rough_val=0.42, spec=0.42, emission_str=0.06),                  # 6
        rc.make_pbr_mat("KR_Basil_RW", "ru_basil_red_white.jpg", None, rough_val=0.36, spec=0.55),                                    # 7
        rc.make_pbr_mat("KR_Basil_GG", "ru_basil_green_gold.jpg", None, rough_val=0.34, spec=0.58),                                   # 8
        rc.make_pbr_mat("KR_Basil_BG", "ru_basil_blue_gold.jpg", None, rough_val=0.34, spec=0.58),                                    # 9
        rc.make_pbr_mat("KR_Basil_GR", "ru_basil_green_red.jpg", None, rough_val=0.36, spec=0.55),                                    # 10
        rc.make_solid_mat("KR_Gold", (0.94, 0.74, 0.18), roughness=0.22, metallic=0.92, spec=0.85),                                   # 11
        rc.make_solid_mat("KR_RubyStar", (0.92, 0.06, 0.08), roughness=0.14, metallic=0.18, emission_rgb=(1.0, 0.08, 0.08), emission_str=2.6), # 12
        rc.make_solid_mat("KR_Water", (0.04, 0.13, 0.21), roughness=0.12, metallic=0.12, spec=0.88),                                  # 13
        rc.make_solid_mat("KR_DarkMetal", (0.10, 0.12, 0.14), roughness=0.38, metallic=0.78),                                         # 14
        rc.make_solid_mat("KR_PaintWhite", (0.92, 0.93, 0.94), roughness=0.78, spec=0.15),                                            # 15
        rc.make_solid_mat("KR_LampGlow", (1.0, 0.90, 0.68), roughness=0.20, emission_rgb=(1.0, 0.88, 0.62), emission_str=2.4),        # 16
        rc.make_solid_mat("KR_Lawn", (0.17, 0.34, 0.14), roughness=0.90, spec=0.10),                                                  # 17
        rc.make_pbr_mat("KR_BasilWall", "ru_basil_wall_tile.jpg", "ru_kremlin_brick_nor.jpg", normal_str=0.45, rough_val=0.76),        # 18
    ]
    return mats


def add_swallowtail_merlon(mb: rc.MeshBuilder, center: Vector, wall_dir: Vector, w: float = 2.0, d: float = 0.78, h: float = 2.35):
    """Authentic Moscow Kremlin forked swallowtail merlon with crisp central V-notch."""
    wd = wall_dir.normalized()
    nd = Vector((-wd.y, wd.x, 0.0))
    hw, hd = w * 0.5, d * 0.5
    notch_w = w * 0.24
    notch_h = h * 0.32

    def pt(u, v, z):
        return center + wd * u + nd * v + Vector((0, 0, z))

    # Front & back 7-point swallowtail silhouettes (convex split into 2 legs + lower body)
    # Lower solid body (0 .. h - notch_h)
    mb.add_box(center + Vector((0, 0, (h - notch_h) * 0.5)), Vector((w, d, h - notch_h)), math.atan2(wd.y, wd.x), 0, uv_scale=2.5)
    # Left & right forked swallowtail horns (angled top inward into V-notch)
    for sgn in (-1.0, 1.0):
        u_out = sgn * hw
        u_mid = sgn * notch_w
        # Build angled prism horn for each swallowtail fork
        p_fl0 = pt(u_out, -hd, h - notch_h)
        p_fr0 = pt(u_mid, -hd, h - notch_h)
        p_fl1 = pt(u_out, -hd, h)
        p_fr1 = pt(u_mid * 0.35, -hd, h - notch_h + 0.05)
        p_bl0 = pt(u_out, +hd, h - notch_h)
        p_br0 = pt(u_mid, +hd, h - notch_h)
        p_bl1 = pt(u_out, +hd, h)
        p_br1 = pt(u_mid * 0.35, +hd, h - notch_h + 0.05)
        if sgn < 0:
            mb.add_quad(p_fl0, p_fr0, p_fr1, p_fl1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_br0, p_bl0, p_bl1, p_br1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_fl1, p_fr1, p_br1, p_bl1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_bl0, p_fl0, p_fl1, p_bl1, [(0, 0), (0.3, 0), (0.3, 0.4), (0, 0.4)], 0)
        else:
            mb.add_quad(p_fr0, p_fl0, p_fl1, p_fr1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_bl0, p_br0, p_br1, p_bl1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_fr1, p_fl1, p_bl1, p_br1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], 0)
            mb.add_quad(p_fl0, p_bl0, p_bl1, p_fl1, [(0, 0), (0.3, 0), (0.3, 0.4), (0, 0.4)], 0)


def add_kremlin_wall_segment(mb: rc.MeshBuilder, p0: Vector, p1: Vector, wall_h: float = 13.0, thick: float = 3.8):
    d = p1 - p0
    L = d.length
    wd = d / L
    yaw = math.atan2(wd.y, wd.x)
    mid = (p0 + p1) * 0.5
    # White limestone base plinth
    mb.add_box(mid + Vector((0, 0, 1.1)), Vector((L, thick + 0.8, 2.2)), yaw, 1, uv_scale=4.0)
    # Main red-brick curtain wall
    mb.add_box(mid + Vector((0, 0, 2.2 + (wall_h - 2.2) * 0.5)), Vector((L, thick, wall_h - 2.2)), yaw, 0, uv_scale=4.5)
    # White stone stringcourse cornice below crenellations
    mb.add_box(mid + Vector((0, 0, wall_h + 0.18)), Vector((L, thick + 0.45, 0.36)), yaw, 1, uv_scale=4.0)
    # Row of authentic swallowtail merlons along outer edge
    nd = Vector((-wd.y, wd.x, 0.0))
    n_merlons = max(2, int(L / 2.65))
    for k in range(n_merlons):
        t = (k + 0.5) / n_merlons
        mp = p0.lerp(p1, t) - nd * (thick * 0.36) + Vector((0, 0, wall_h + 0.36))
        add_swallowtail_merlon(mb, mp, wd, w=2.05, d=0.82, h=2.45)


def add_ruby_star(mb: rc.MeshBuilder, center: Vector, radius: float = 1.95):
    """Sculpted 3D 5-pointed glowing ruby Kremlin star with gold outline ribs."""
    r_out = radius
    r_in = radius * 0.42
    depth = radius * 0.24
    # Build star facing both X and Y (crossed dual star silhouette so visible from EVERY azimuth!)
    for yaw in (0.0, math.pi * 0.5):
        rot = Matrix.Rotation(yaw, 3, "Z")
        c_front = center + rot @ Vector((0, -depth, 0))
        c_back = center + rot @ Vector((0, +depth, 0))
        ring = []
        for i in range(10):
            ang = math.pi * 0.5 + i * math.pi / 5.0
            r = r_out if i % 2 == 0 else r_in
            ring.append(center + rot @ Vector((math.cos(ang) * r, 0.0, math.sin(ang) * r)))
        for i in range(10):
            ni = (i + 1) % 10
            mb.add_poly((c_front, ring[i], ring[ni]), [(0.5, 0.5), (0, 0), (1, 0)], 12, smooth=False)
            mb.add_poly((c_back, ring[ni], ring[i]), [(0.5, 0.5), (1, 0), (0, 0)], 12, smooth=False)
            mb.add_cyl(ring[i], ring[ni], 0.06, 0.06, 4, 11)


def build_spasskaya_tower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Iconic 71 m Spasskaya Tower (matched to ref_spasskaya_detail.jpg):
      - Red-brick fortress square base (0..28 m) with white limestone trim & gate portal
      - Ornate white-stone Gothic-Renaissance carved arcade crown + 4 corner white pinnacles
      - Giant black-and-gold astronomical clock faces on ALL 4 sides (6.1 m diameter)
      - Open octagonal white-stone belfry with golden chimes bell
      - Emerald-green glazed-tile ribbed octagonal tent spire
      - Glowing 3D ruby 5-pointed Kremlin star at Z = 71 m!
    """
    # 1. Lower massive red-brick square shaft (15.6 x 15.6 m, Z = 0..27.5 m)
    mb.add_box(Vector((cx, cy, z0 + 1.4)), Vector((16.8, 16.8, 2.8)), 0.0, 1, uv_scale=4.0)
    mb.add_box(Vector((cx, cy, z0 + 15.2)), Vector((15.6, 15.6, 24.8)), 0.0, 0, uv_scale=4.5)
    # Recessed gate portal arch on East (+X) and West (-X) faces
    mb.add_box(Vector((cx + 7.9, cy, z0 + 4.8)), Vector((0.6, 5.4, 9.2)), 0.0, 1, uv_scale=3.0)
    mb.add_box(Vector((cx + 8.1, cy, z0 + 4.2)), Vector((0.4, 3.8, 7.6)), 0.0, 14, uv_scale=3.0)
    # Crisp white-limestone projecting machicolation cornice at Z = 27.5 m
    mb.add_box(Vector((cx, cy, z0 + 27.6)), Vector((16.8, 16.8, 1.2)), 0.0, 1, uv_scale=3.5)

    # 2. Ornate Gothic-Renaissance carved white-stone crown story (Z = 28.2..35.4 m)
    mb.add_box(Vector((cx, cy, z0 + 31.8)), Vector((14.0, 14.0, 7.2)), 0.0, 0, uv_scale=3.5)
    for fdir in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
        mb.add_sign_panel(
            Vector((cx, cy, z0 + 31.8)) + fdir * 7.12,
            fdir, 13.4, 6.8, UV_KR["spass_arch"], 6, 1, depth=0.14,
        )
    # 4 Corner soaring white-limestone Gothic pinnacles (signature Spasskaya silhouette!)
    for sx in (-6.8, 6.8):
        for sy in (-6.8, 6.8):
            mb.add_box(Vector((cx + sx, cy + sy, z0 + 32.2)), Vector((2.2, 2.2, 7.6)), 0.0, 1, uv_scale=3.0)
            mb.add_cyl(Vector((cx + sx, cy + sy, z0 + 36.0)), Vector((cx + sx, cy + sy, z0 + 42.6)), 1.25, 0.14, 4, 1, smooth=False)
            mb.add_cyl(Vector((cx + sx, cy + sy, z0 + 42.6)), Vector((cx + sx, cy + sy, z0 + 44.2)), 0.08, 0.04, 6, 11)

    # 3. Iconic Clock Tier (Z = 35.4..45.2 m) with ALL 4 GIANT BLACK-AND-GOLD CLOCK FACES!
    mb.add_box(Vector((cx, cy, z0 + 40.3)), Vector((11.4, 11.4, 9.8)), 0.0, 0, uv_scale=3.5)
    mb.add_box(Vector((cx, cy, z0 + 45.2)), Vector((12.2, 12.2, 0.8)), 0.0, 1, uv_scale=3.0)
    for fdir in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
        mb.add_sign_panel(
            Vector((cx, cy, z0 + 40.4)) + fdir * 5.82,
            fdir, 6.4, 6.4, UV_KR["clock_face"], 6, 0, depth=0.18,
        )
        # Decorative white gable pediment crowning each clock dial
        mb.add_box(Vector((cx, cy, z0 + 44.2)) + fdir * 5.85, Vector((5.8 if abs(fdir.y) > 0.5 else 0.4, 5.8 if abs(fdir.x) > 0.5 else 0.4, 1.1)), 0.0, 1, uv_scale=2.5)

    # 4. Open Octagonal Belfry Story (Z = 45.6..53.4 m) with 8 white-stone piers & golden bell
    mb.add_cyl(Vector((cx, cy, z0 + 45.6)), Vector((cx, cy, z0 + 47.4)), 5.6, 5.3, 8, 0, smooth=False)
    for i in range(8):
        a = (i + 0.5) * math.pi / 4.0
        px = cx + math.cos(a) * 4.4
        py = cy + math.sin(a) * 4.4
        mb.add_cyl(Vector((px, py, z0 + 47.2)), Vector((px, py, z0 + 52.8)), 0.62, 0.54, 6, 1)
    # Golden Kremlin chimes bell visible inside open belfry!
    mb.add_lathe(Vector((cx, cy, z0 + 48.2)), rc.Z_UP, [(0.0, 1.5), (1.0, 1.1), (2.2, 0.75), (2.8, 0.35)], 14, 11)
    mb.add_cyl(Vector((cx, cy, z0 + 52.6)), Vector((cx, cy, z0 + 53.8)), 5.3, 4.9, 8, 1, smooth=False)

    # 5. Emerald-Green Glazed-Tile Octagonal Tent Spire (Z = 53.8..66.8 m) with 8 white stone ribs
    mb.add_cyl(Vector((cx, cy, z0 + 53.8)), Vector((cx, cy, z0 + 66.8)), 4.65, 0.45, 8, 2, smooth=False, uv_v_scale=0.5)
    for i in range(8):
        a = i * math.pi / 4.0
        p_bot = Vector((cx + math.cos(a) * 4.72, cy + math.sin(a) * 4.72, z0 + 53.8))
        p_top = Vector((cx + math.cos(a) * 0.48, cy + math.sin(a) * 0.48, z0 + 66.8))
        mb.add_cyl(p_bot, p_top, 0.14, 0.08, 4, 1)

    # 6. Golden Pedestal Shaft + Glowing 3D Ruby Kremlin Star (Z = 66.8..71.4 m)
    mb.add_cyl(Vector((cx, cy, z0 + 66.8)), Vector((cx, cy, z0 + 68.4)), 0.38, 0.22, 8, 11)
    add_ruby_star(mb, Vector((cx, cy, z0 + 69.8)), radius=2.05)


def build_corner_watchtower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float, is_round: bool = True, height: float = 46.0):
    """Kremlin corner/curtain watchtower (Beklemishevskaya / Konstantino-Yeleninskaya style)."""
    if is_round:
        mb.add_cyl(Vector((cx, cy, z0)), Vector((cx, cy, z0 + 2.5)), 7.2, 6.8, 16, 1, smooth=False)
        mb.add_cyl(Vector((cx, cy, z0 + 2.5)), Vector((cx, cy, z0 + 17.5)), 6.6, 6.3, 16, 0, smooth=False)
        mb.add_cyl(Vector((cx, cy, z0 + 17.5)), Vector((cx, cy, z0 + 18.6)), 7.1, 7.1, 16, 1, smooth=False)
        mb.add_cyl(Vector((cx, cy, z0 + 18.6)), Vector((cx, cy, z0 + 24.5)), 6.0, 5.8, 12, 0, smooth=False)
        mb.add_cyl(Vector((cx, cy, z0 + 24.5)), Vector((cx, cy, z0 + height - 3.0)), 5.8, 0.42, 12, 2, smooth=False)
    else:
        mb.add_box(Vector((cx, cy, z0 + 9.0)), Vector((11.2, 11.2, 18.0)), 0.0, 0, uv_scale=4.0)
        mb.add_box(Vector((cx, cy, z0 + 18.4)), Vector((12.2, 12.2, 0.9)), 0.0, 1, uv_scale=3.5)
        mb.add_box(Vector((cx, cy, z0 + 22.0)), Vector((9.2, 9.2, 6.4)), 0.0, 0, uv_scale=3.5)
        mb.add_cyl(Vector((cx, cy, z0 + 25.2)), Vector((cx, cy, z0 + height - 3.0)), 6.2, 0.38, 4, 2, smooth=False)
    mb.add_cyl(Vector((cx, cy, z0 + height - 3.0)), Vector((cx, cy, z0 + height)), 0.25, 0.08, 8, 11)
    mb.add_lathe(Vector((cx, cy, z0 + height - 0.8)), rc.Z_UP, [(0.0, 0.2), (0.5, 0.65), (1.0, 0.15)], 10, 11)


def build_saint_basils_cathedral(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Iconic Saint Basil's Cathedral (47.5 m, matched to ref_moscow_kremlin_spasskaya.jpg):
      - Raised red-brick & white-limestone basement podium with arched gallery
      - Central octagonal Intercession Church with tiered white kokoshnik gables,
        steep red-brick tent spire with white/green ribs & golden onion dome
      - 8 surrounding individually patterned multicolored onion-dome chapel towers
        (red-white spiral, green-gold diamond, blue-gold chevron, green-red stripe, solid gold).
    """
    # Raised podium terrace
    mb.add_box(Vector((cx, cy, z0 + 2.4)), Vector((34.0, 34.0, 4.8)), 0.0, 0, uv_scale=4.5)
    mb.add_box(Vector((cx, cy, z0 + 4.95)), Vector((35.2, 35.2, 0.65)), 0.0, 1, uv_scale=3.5)

    # Central Intercession Church Tent Tower (Z = 5.2..47.5 m)
    mb.add_cyl(Vector((cx, cy, z0 + 5.2)), Vector((cx, cy, z0 + 20.0)), 6.2, 5.9, 8, 0, smooth=False)
    # 3 stepped tiers of decorative white kokoshnik gables around central base
    for k, (zk, rk) in enumerate([(20.0, 6.2), (22.4, 5.5), (24.6, 4.8)]):
        mb.add_cyl(Vector((cx, cy, z0 + zk)), Vector((cx, cy, z0 + zk + 2.3)), rk, rk * 0.92, 8, 1, smooth=False)
        mb.add_cyl(Vector((cx, cy, z0 + zk + 0.4)), Vector((cx, cy, z0 + zk + 1.9)), rk * 0.96, rk * 0.90, 8, 0, smooth=False)
    # Steep central red-brick tent spire with white & green horizontal ribs (Z = 26.8..41.2 m)
    mb.add_cyl(Vector((cx, cy, z0 + 26.8)), Vector((cx, cy, z0 + 41.2)), 4.6, 0.95, 8, 0, smooth=False)
    for frac in (0.20, 0.42, 0.64, 0.84):
        zr = z0 + 26.8 + frac * 14.4
        rr = 4.6 * (1.0 - frac) + 0.95 * frac + 0.20
        mb.add_cyl(Vector((cx, cy, zr)), Vector((cx, cy, zr + 0.42)), rr, rr * 0.96, 8, 1 if int(frac * 10) % 2 == 0 else 2, smooth=False)
    # Central crowning drum & radiant gold onion dome + Orthodox cross (Z = 41.2..47.5 m)
    mb.add_cyl(Vector((cx, cy, z0 + 41.2)), Vector((cx, cy, z0 + 43.2)), 1.25, 1.25, 12, 1)
    mb.add_onion_dome(Vector((cx, cy, z0 + 43.0)), radius=1.95, height=3.4, mat_id=11, mat_gold=11, segs=18)

    # 4 Major Cardinal Chapel Towers (N, E, S, W — larger vibrant swirled/diamond onion domes!)
    cardinal_specs = [
        (0.0, 11.2, 23.0, 4.3, 6.8, 7),            # Red-white spiral (Iconic front dome!)
        (math.pi * 0.5, 11.2, 24.5, 4.4, 7.0, 8),  # Green-gold pineapple diamond
        (math.pi, 11.2, 22.8, 4.2, 6.6, 9),        # Blue-gold chevron
        (math.pi * 1.5, 11.2, 24.0, 4.3, 6.8, 10), # Green-red vertical stripes
    ]
    for ang, dist, drum_top, dome_r, dome_h, dome_mat in cardinal_specs:
        tx = cx + math.cos(ang) * dist
        ty = cy + math.sin(ang) * dist
        # Red-brick & white-kokoshnik octagonal chapel drum (dedicated tileable Saint Basil wall material 18!)
        mb.add_cyl(Vector((tx, ty, z0 + 5.2)), Vector((tx, ty, z0 + drum_top - 4.0)), 4.1, 3.9, 8, 18, smooth=False, uv_v_scale=0.14)
        mb.add_cyl(Vector((tx, ty, z0 + drum_top - 4.2)), Vector((tx, ty, z0 + drum_top - 3.3)), 4.35, 4.15, 8, 1, smooth=False)
        mb.add_cyl(Vector((tx, ty, z0 + drum_top - 3.3)), Vector((tx, ty, z0 + drum_top)), 3.2, 3.05, 12, 1, smooth=True)
        mb.add_onion_dome(Vector((tx, ty, z0 + drum_top - 0.3)), radius=dome_r, height=dome_h, mat_id=dome_mat, mat_gold=11, segs=20)

    # 4 Smaller Diagonal Chapel Towers (NE, NW, SW, SE — rich layered skyline silhouette!)
    diag_specs = [
        (math.pi * 0.25, 11.8, 18.2, 3.1, 5.0, 10),
        (math.pi * 0.75, 11.8, 18.8, 3.2, 5.2, 7),
        (math.pi * 1.25, 11.8, 17.8, 3.0, 4.8, 8),
        (math.pi * 1.75, 11.8, 18.5, 3.1, 5.0, 9),
    ]
    for ang, dist, drum_top, dome_r, dome_h, dome_mat in diag_specs:
        tx = cx + math.cos(ang) * dist
        ty = cy + math.sin(ang) * dist
        mb.add_cyl(Vector((tx, ty, z0 + 5.2)), Vector((tx, ty, z0 + drum_top - 2.6)), 3.0, 2.85, 8, 0, smooth=False)
        mb.add_cyl(Vector((tx, ty, z0 + drum_top - 2.8)), Vector((tx, ty, z0 + drum_top)), 2.4, 2.25, 12, 1, smooth=True)
        mb.add_onion_dome(Vector((tx, ty, z0 + drum_top - 0.2)), radius=dome_r, height=dome_h, mat_id=dome_mat, mat_gold=11, segs=18)

    # Detached green-tented Bell Tower at SE corner of Saint Basil's (visible in ref_moscow_kremlin_spasskaya.jpg!)
    bx, by = cx + 17.5, cy - 11.5
    mb.add_box(Vector((bx, by, z0 + 6.5)), Vector((6.8, 6.8, 13.0)), 0.0, 0, uv_scale=3.5)
    mb.add_box(Vector((bx, by, z0 + 13.4)), Vector((7.4, 7.4, 0.9)), 0.0, 1, uv_scale=3.0)
    mb.add_cyl(Vector((bx, by, z0 + 13.8)), Vector((bx, by, z0 + 25.5)), 3.6, 0.45, 8, 2, smooth=False)
    mb.add_onion_dome(Vector((bx, by, z0 + 25.4)), radius=1.2, height=2.2, mat_id=11, mat_gold=11, segs=14)


def build_bolshoy_moskvoretsky_bridge_and_embankment(mb: rc.MeshBuilder):
    """
    Drivable Kremlyovskaya Embankment + Moskva River + Bolshoy Moskvoretsky Bridge
    (matched to ref_moscow_kremlin_bridge.jpg: shallow pink-granite arch + iconic white
    circular spandrel medallions + embankment approach arch + warm Moscow streetlamps!).
    """
    # 1. Moskva River water surface (Y = -92..-28 m, Z = -4.0 m)
    mb.add_box(Vector((0.0, -60.0, -4.2)), Vector((210.0, 68.0, 0.4)), 0.0, 13, uv_scale=20.0)

    # 2. Pink-granite Kremlyovskaya Embankment quay wall & riverside promenade (Y = -28..-22 m)
    mb.add_box(Vector((0.0, -27.5, -1.8)), Vector((210.0, 1.4, 4.6)), 0.0, 3, uv_scale=4.0)
    mb.add_box(Vector((0.0, -27.5, 0.62)), Vector((210.0, 0.68, 0.98)), 0.0, 3, uv_scale=3.0)
    mb.add_box(Vector((0.0, -24.5, -0.04)), Vector((210.0, 5.2, 0.24)), 0.0, 3, uv_scale=5.0)
    # Opposite Raushskaya south riverbank wall (Y = -92 m)
    mb.add_box(Vector((0.0, -91.5, -1.8)), Vector((210.0, 2.2, 4.6)), 0.0, 3, uv_scale=4.0)

    # 3. Drivable 6-lane Kremlyovskaya Embankment road (Y = -22..-6 m, Z = 0.0 m)
    mb.add_box(Vector((0.0, -14.0, -0.15)), Vector((210.0, 16.5, 0.30)), 0.0, 5, uv_scale=8.0)
    mb.add_box(Vector((0.0, -14.0, 0.02)), Vector((208.0, 0.14, 0.02)), 0.0, 15, uv_scale=4.0)
    mb.add_box(Vector((0.0, -13.65, 0.02)), Vector((208.0, 0.14, 0.02)), 0.0, 15, uv_scale=4.0)
    for lane_y in (-18.6, -9.4):
        for dx in range(-96, 98, 9):
            mb.add_box(Vector((dx, lane_y, 0.02)), Vector((4.2, 0.13, 0.02)), 0.0, 15, uv_scale=2.0)

    # 4. Kremlin green lawn berm (Y = -6..+14 m, X = -92..-8 m) + Cobbled Vasilyevsky Spusk / Red Square (X = -8..+82 m)
    mb.add_box(Vector((-52.0, 3.0, 0.0)), Vector((92.0, 20.0, 0.4)), 0.0, 17, uv_scale=10.0)
    mb.add_box(Vector((30.0, 38.0, 0.1)), Vector((118.0, 82.0, 0.4)), 0.0, 4, uv_scale=6.0)
    mb.add_box(Vector((-48.0, 44.0, 0.1)), Vector((96.0, 66.0, 0.4)), 0.0, 4, uv_scale=8.0)

    # 5. BOLSHOY MOSKVORETSKY BRIDGE (X = +36 m, width = 32 m, spanning Y = -92..+12 m!)
    bx = 36.0
    bw = 30.0
    # Bridge piers at Y = -88 m (south bank), Y = -28 m (north bank quay), Y = -2 m (embankment north abutment)
    mb.add_box(Vector((bx, -88.0, 1.8)), Vector((bw + 2.4, 7.2, 12.0)), 0.0, 3, uv_scale=5.0)
    mb.add_box(Vector((bx, -28.0, 1.8)), Vector((bw + 2.4, 7.2, 12.0)), 0.0, 3, uv_scale=5.0)
    mb.add_box(Vector((bx, -2.0, 3.8)), Vector((bw + 2.0, 6.0, 8.2)), 0.0, 3, uv_scale=5.0)

    # Main 60 m graceful shallow pink-granite river arch (Y = -88..-28 m)
    n_arch = 24
    for k in range(n_arch):
        u0 = k / n_arch
        u1 = (k + 1) / n_arch
        y0 = -88.0 + u0 * 60.0
        y1 = -88.0 + u1 * 60.0
        # Road deck rises gently toward center crown (Z = 6.8..8.8 m)
        zd0 = 6.8 + math.sin(u0 * math.pi) * 2.0
        zd1 = 6.8 + math.sin(u1 * math.pi) * 2.0
        # Arch intrados curve underneath (rises from Z = -0.8 m at piers to Z = +6.4 m at crown!)
        za0 = -0.8 + math.sin(u0 * math.pi) * 7.2
        za1 = -0.8 + math.sin(u1 * math.pi) * 7.2
        # Left & right pink-granite spandrel facades
        for sgn in (-1.0, 1.0):
            fx = bx + sgn * (bw * 0.5)
            p0 = Vector((fx, y0, za0))
            p1 = Vector((fx, y1, za1))
            p2 = Vector((fx, y1, zd1))
            p3 = Vector((fx, y0, zd0))
            if sgn > 0:
                mb.add_quad(p0, p1, p2, p3, [(u0 * 12, 0), (u1 * 12, 0), (u1 * 12, 1.8), (u0 * 12, 1.8)], 3)
            else:
                mb.add_quad(p1, p0, p3, p2, [(u1 * 12, 0), (u0 * 12, 0), (u0 * 12, 1.8), (u1 * 12, 1.8)], 3)
        # Arch soffit underside + upper bridge road asphalt deck
        mb.add_quad(
            Vector((bx - bw * 0.5, y0, za0)), Vector((bx + bw * 0.5, y0, za0)),
            Vector((bx + bw * 0.5, y1, za1)), Vector((bx - bw * 0.5, y1, za1)),
            [(0, 0), (4, 0), (4, 1), (0, 1)], 3,
        )
        mb.add_quad(
            Vector((bx - bw * 0.44, y0, zd0)), Vector((bx + bw * 0.44, y0, zd0)),
            Vector((bx + bw * 0.44, y1, zd1)), Vector((bx - bw * 0.44, y1, zd1)),
            [(0, u0 * 8), (3, u0 * 8), (3, u1 * 8), (0, u1 * 8)], 5,
        )
        # Pink-granite sidewalks & bridge parapets along both edges
        for sgn in (-1.0, 1.0):
            sx = bx + sgn * (bw * 0.47)
            ym = 0.5 * (y0 + y1)
            zm = 0.5 * (zd0 + zd1)
            mb.add_box(Vector((sx, ym, zm + 0.55)), Vector((1.6, (y1 - y0) + 0.1, 1.15)), 0.0, 3, uv_scale=3.0)

    # Embankment approach arch (Y = -28..-2 m) spanning cleanly OVER the drivable Kremlyovskaya road (5.8 m clearance!)
    n_app = 10
    for k in range(n_app):
        u0, u1 = k / n_app, (k + 1) / n_app
        y0, y1 = -28.0 + u0 * 26.0, -28.0 + u1 * 26.0
        zd0, zd1 = 6.8 - u0 * 1.4, 6.8 - u1 * 1.4
        za0 = 4.2 + math.sin(u0 * math.pi) * 1.9
        za1 = 4.2 + math.sin(u1 * math.pi) * 1.9
        for sgn in (-1.0, 1.0):
            fx = bx + sgn * (bw * 0.5)
            p0, p1, p2, p3 = Vector((fx, y0, za0)), Vector((fx, y1, za1)), Vector((fx, y1, zd1)), Vector((fx, y0, zd0))
            if sgn > 0:
                mb.add_quad(p0, p1, p2, p3, [(u0 * 6, 0), (u1 * 6, 0), (u1 * 6, 1), (u0 * 6, 1)], 3)
            else:
                mb.add_quad(p1, p0, p3, p2, [(u1 * 6, 0), (u0 * 6, 0), (u0 * 6, 1), (u1 * 6, 1)], 3)
        mb.add_quad(
            Vector((bx - bw * 0.44, y0, zd0)), Vector((bx + bw * 0.44, y0, zd0)),
            Vector((bx + bw * 0.44, y1, zd1)), Vector((bx - bw * 0.44, y1, zd1)),
            [(0, u0 * 4), (3, u0 * 4), (3, u1 * 4), (0, u1 * 4)], 5,
        )
        for sgn in (-1.0, 1.0):
            sx = bx + sgn * (bw * 0.47)
            mb.add_box(Vector((sx, 0.5 * (y0 + y1), 0.5 * (zd0 + zd1) + 0.55)), Vector((1.6, (y1 - y0) + 0.1, 1.15)), 0.0, 3, uv_scale=3.0)

    # Sloping granite approach ramp connecting bridge down to cobbled Vasilyevsky Spusk (Y = -2..+18 m)
    mb.add_quad(
        Vector((bx - bw * 0.44, -2.0, 5.4)), Vector((bx + bw * 0.44, -2.0, 5.4)),
        Vector((bx + bw * 0.44, 18.0, 0.3)), Vector((bx - bw * 0.44, 18.0, 0.3)),
        [(0, 0), (4, 0), (4, 4), (0, 4)], 4,
    )

    # ICONIC WHITE CIRCULAR GRANITE SPANDREL MEDALLIONS on Bolshoy Moskvoretsky Bridge (ref_moscow_kremlin_bridge.jpg!)
    for my in (-81.5, -34.5):
        for sgn in (-1.0, 1.0):
            mb.add_sign_panel(
                Vector((bx + sgn * (bw * 0.5 + 0.14), my, 4.1)),
                Vector((sgn, 0.0, 0.0)),
                2.55, 2.55, UV_KR["bridge_med"], 6, 3, depth=0.14,
            )

    # Neoclassical warm-lit bridge & embankment lamp posts
    for ly in (-82.0, -68.0, -54.0, -40.0, -26.0, -10.0):
        u = max(0.0, min(1.0, (ly + 88.0) / 60.0))
        zd = (6.8 + math.sin(u * math.pi) * 2.0) if ly <= -28.0 else 6.1
        for sgn in (-1.0, 1.0):
            lx = bx + sgn * (bw * 0.47)
            mb.add_cyl(Vector((lx, ly, zd + 1.0)), Vector((lx, ly, zd + 6.8)), 0.15, 0.09, 8, 14)
            mb.add_lathe(Vector((lx, ly, zd + 6.7)), rc.Z_UP, [(0.0, 0.18), (0.35, 0.36), (0.7, 0.16)], 10, 16)

    # 6. Authentic Russian GOST blue overhead gantry & 5.19.1 crosswalk signs on Kremlyovskaya Embankment!
    mb.add_gost_gantry(
        Vector((-22.0, -14.0, 0.0)), 18.6, Vector((-1.0, 0.0, 0.0)), 6.2,
        UV_KR["gost_emb"], UV_KR["gost_emb"], 6, 14, 3,
    )
    for py, fdir in ((-22.6, Vector((-1.0, 0.0, 0.0))), (-5.4, Vector((1.0, 0.0, 0.0)))):
        mb.add_gost_crosswalk_post(Vector((-38.0, py, 0.05)), fdir, UV_KR["gost_5191"], 6, 14)
    # Embankment classic lamp posts
    for lx in range(-84, 88, 22):
        if 16 < lx < 56:
            continue
        mb.add_cyl(Vector((lx, -23.0, 0.05)), Vector((lx, -23.0, 7.6)), 0.14, 0.08, 8, 14)
        mb.add_lathe(Vector((lx, -23.0, 7.5)), rc.Z_UP, [(0.0, 0.16), (0.32, 0.34), (0.62, 0.14)], 10, 16)


def main():
    rc.clear_scene()
    mats = build_materials()
    mb = rc.MeshBuilder()

    build_bolshoy_moskvoretsky_bridge_and_embankment(mb)

    # Moscow Kremlin South & East Crenelated Red-Brick Curtain Walls (with forked swallowtail merlons!)
    add_kremlin_wall_segment(mb, Vector((-82.0, 12.0, 0.0)), Vector((-44.0, 12.0, 0.0)), wall_h=13.2)
    add_kremlin_wall_segment(mb, Vector((-44.0, 12.0, 0.0)), Vector((-12.0, 12.0, 0.0)), wall_h=13.2)
    add_kremlin_wall_segment(mb, Vector((-12.0, 12.0, 0.0)), Vector((-12.0, 68.0, 0.0)), wall_h=13.6)

    # Corner Beklemishevskaya (round) & Curtain Watchtowers
    build_corner_watchtower(mb, -80.0, 12.0, 0.0, is_round=True, height=46.0)
    build_corner_watchtower(mb, -44.0, 12.0, 0.0, is_round=False, height=37.0)
    build_corner_watchtower(mb, -12.0, 12.0, 0.0, is_round=True, height=42.0)

    # Iconic 71 m Spasskaya Tower (with black-gold clocks & glowing ruby star!)
    build_spasskaya_tower(mb, cx=-12.0, cy=40.0, z0=0.0)

    # Iconic 47.5 m Saint Basil's Cathedral with multicolored onion domes!
    build_saint_basils_cathedral(mb, cx=28.0, cy=46.0, z0=0.2)

    rc.export_glb(mb, mats, "Moscow_Kremlin_Embankment", "ru_moscow_kremlin_embankment")


if __name__ == "__main__":
    main()

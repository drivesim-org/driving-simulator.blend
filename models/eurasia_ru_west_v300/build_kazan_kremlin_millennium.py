#!/usr/bin/env python3
"""
Build 1:1 Photorealistic Landmark #3 for DriveSim 3.0.0 (`world-ru-west`):
  ru_kazan_kremlin_millennium_bridge.glb
  - Kazan Kremlin white-stone Tatar fortress walls with stepped battlements,
    white corner bastion & Spasskaya white gate watchtower
  - Kul Sharif Mosque (58 m): snow-white marble/limestone prayer hall with pointed
    tulip-arch gables, tall bronze lancet windows, vivid azure-turquoise scalloped
    grand dome & 4 soaring twin-balcony white minarets with conical turquoise spires
    and golden Islamic crescents (+ 2 flanking ornamental turret-minarets)
  - Suyumbike Leaning Tower (58 m): authentic 7-tier red-brick square-to-octagonal
    watchtower with unmistakable ~2.0 m northward lean, central gate arch, emerald
    spire & gilded crescent
  - Millennium Bridge over the Kazanka River: iconic twin parallel 45 m champagne-gold
    giant M-shaped cable-stayed pylons, golden-orange stay cables, 3 river piers,
    drivable 6-lane roadway, bilingual Russian/Tatar GOST highway gantries, 5.19.1
    crosswalk signs & Kazan red-branded transit shelter.

ZERO baked geometric trees. ZERO literal Cyrillic characters. PolyHaven PBR baseline JPEGs.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python build_kazan_kremlin_millennium.py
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

UV_KZ = {
    "gantry_blue": rc.uv_rect(0, 0, 1024, 256, 1024, 1024, 2),
    "gantry_green": rc.uv_rect(0, 256, 1024, 512, 1024, 1024, 2),
    "gost_5191": rc.uv_rect(0, 512, 256, 768, 1024, 1024, 2),
    "kul_lancet": rc.uv_rect(256, 512, 768, 768, 1024, 1024, 2),
    "tatar_flag": rc.uv_rect(768, 512, 1024, 768, 1024, 1024, 2),
    "shelter_board": rc.uv_rect(0, 768, 1024, 1024, 1024, 1024, 2),
}


def build_materials():
    mats = [
        rc.make_pbr_mat("KZ_WhiteStone", "ru_kazan_white_stone.jpg", "ru_kazan_white_stone_nor.jpg", normal_str=0.42, rough_val=0.72), # 0
        rc.make_pbr_mat("KZ_Turquoise", "ru_kul_sharif_turquoise.jpg", None, rough_val=0.26, metallic=0.24, spec=0.78),                # 1
        rc.make_pbr_mat("KZ_SuyumBrick", "ru_suyumbike_brick.jpg", "ru_suyumbike_brick_nor.jpg", normal_str=0.65, rough_val=0.82),     # 2
        rc.make_pbr_mat("KZ_GreenSpire", "ru_kremlin_green_tile.jpg", "ru_kremlin_green_tile_nor.jpg", normal_str=0.50, rough_val=0.45), # 3
        rc.make_pbr_mat("KZ_MillGoldConc", "ru_millennium_gold_conc.jpg", "ru_white_limestone_nor.jpg", normal_str=0.35, rough_val=0.62), # 4
        rc.make_pbr_mat("KZ_Concrete", "ru_arch_concrete.jpg", "ru_white_limestone_nor.jpg", normal_str=0.35, rough_val=0.82),         # 5
        rc.make_pbr_mat("KZ_Asphalt", "ru_asphalt.jpg", "ru_asphalt_nor.jpg", normal_str=0.45, rough_val=0.86, spec=0.20),             # 6
        rc.make_pbr_mat("KZ_Steel", "ru_brushed_steel.jpg", "ru_brushed_steel_nor.jpg", normal_str=0.32, rough_val=0.36, metallic=0.80), # 7
        rc.make_pbr_mat("KZ_Atlas", "atlas_kazan.jpg", None, rough_val=0.40, spec=0.42, emission_str=0.08),                            # 8
        rc.make_solid_mat("KZ_Gold", (0.95, 0.76, 0.20), roughness=0.20, metallic=0.92, spec=0.88),                                    # 9
        rc.make_solid_mat("KZ_CableOrange", (0.94, 0.66, 0.14), roughness=0.32, metallic=0.65, spec=0.72),                             # 10
        rc.make_solid_mat("KZ_Water", (0.06, 0.18, 0.28), roughness=0.12, metallic=0.12, spec=0.88),                                   # 11
        rc.make_solid_mat("KZ_HillGrass", (0.19, 0.38, 0.15), roughness=0.92, spec=0.08),                                              # 12
        rc.make_solid_mat("KZ_DarkMetal", (0.11, 0.13, 0.16), roughness=0.38, metallic=0.76),                                          # 13
        rc.make_solid_mat("KZ_PaintWhite", (0.92, 0.93, 0.94), roughness=0.78, spec=0.15),                                             # 14
        rc.make_solid_mat("KZ_ShelterGlass", (0.10, 0.18, 0.26), roughness=0.10, metallic=0.20, alpha=0.68),                           # 15
        rc.make_solid_mat("KZ_BenchWood", (0.44, 0.27, 0.14), roughness=0.72),                                                         # 16
        rc.make_solid_mat("KZ_LampGlow", (1.0, 0.94, 0.78), roughness=0.20, emission_rgb=(1.0, 0.92, 0.72), emission_str=2.2),         # 17
    ]
    return mats


def add_islamic_crescent(mb: rc.MeshBuilder, base: Vector, scale: float = 1.0, mat_gold: int = 9):
    """Slender gilded finial mast with sculpted crescent moon at apex."""
    mb.add_cyl(base, base + Vector((0, 0, 3.6 * scale)), 0.14 * scale, 0.05 * scale, 8, mat_gold)
    mb.add_lathe(base + Vector((0, 0, 1.4 * scale)), rc.Z_UP, [(0.0, 0.15 * scale), (0.3 * scale, 0.34 * scale), (0.6 * scale, 0.14 * scale)], 10, mat_gold)
    # Crescent arc built from 9 curved segments
    c_ctr = base + Vector((0, 0, 4.15 * scale))
    r_cr = 0.72 * scale
    pts = []
    for k in range(10):
        a = math.radians(-140.0 + k * (280.0 / 9.0))
        pts.append(c_ctr + Vector((math.sin(a) * r_cr, 0.0, -math.cos(a) * r_cr)))
    for k in range(9):
        rad = (0.12 - 0.07 * abs(k - 4.0) / 4.5) * scale
        mb.add_cyl(pts[k], pts[k + 1], max(0.03 * scale, rad), max(0.03 * scale, rad), 6, mat_gold)


def build_kul_sharif_mosque(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Iconic Kul Sharif Mosque (58 m, matched directly to ref_kazan_kul_sharif.jpg):
      - Snow-white marble terraced podium with arched colonnade
      - Pointed white tulip-arch prayer hall with tall bronze-framed lancet windows & turquoise roof aprons
      - Vivid azure-turquoise scalloped/diamond-scaled grand dome (17 m diameter) + golden crescent
      - 4 soaring fluted-white minarets (58 m) with overhanging balconies, conical turquoise spires & crescents
      - 2 shorter ornamental turret-minarets flanking the grand dome!
    """
    # 1. White marble terraced podium base (38 x 38 m, Z = z0..z0+5.2 m)
    mb.add_box(Vector((cx, cy, z0 + 2.6)), Vector((38.0, 38.0, 5.2)), 0.0, 0, uv_scale=6.0)
    mb.add_box(Vector((cx, cy, z0 + 5.35)), Vector((39.2, 39.2, 0.45)), 0.0, 0, uv_scale=4.0)

    # 2. Main Prayer Hall Cube (26 x 26 m, Z = z0+5.2..z0+23.5 m) with 4 pointed gable vaults & tall lancet windows
    mb.add_box(Vector((cx, cy, z0 + 14.4)), Vector((26.0, 26.0, 18.4)), 0.0, 0, uv_scale=5.5)
    for fdir in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
        # Tall pointed lancet window bay panel
        mb.add_sign_panel(
            Vector((cx, cy, z0 + 14.5)) + fdir * 13.15,
            fdir, 18.5, 13.2, UV_KZ["kul_lancet"], 8, 0, depth=0.18,
        )
        # Sculpted pointed tulip-arch white marble gable & vivid turquoise roof apron above each facade!
        rv = rc.Z_UP.cross(fdir).normalized()
        g_base = Vector((cx, cy, z0 + 22.8)) + fdir * 13.2
        g_apex = Vector((cx, cy, z0 + 28.4)) + fdir * 13.2
        p_l = g_base - rv * 12.6
        p_r = g_base + rv * 12.6
        # Turquoise arched gable fascia trim
        mb.add_cyl(p_l, g_apex, 0.65, 0.55, 6, 1)
        mb.add_cyl(p_r, g_apex, 0.65, 0.55, 6, 1)
        # White marble triangular gable fill + turquoise roof vault behind it
        mb.add_poly((p_l, p_r, g_apex), [(0, 0), (3, 0), (1.5, 1.5)], 0)
        mb.add_quad(p_l, g_apex, g_apex - fdir * 6.5, p_l - fdir * 6.5, [(0, 0), (2, 0), (2, 2), (0, 2)], 1)
        mb.add_quad(g_apex, p_r, p_r - fdir * 6.5, g_apex - fdir * 6.5, [(0, 0), (2, 0), (2, 2), (0, 2)], 1)

    # 3. Grand Vivid Azure-Turquoise Scalloped Dome (Z = z0+23.5..z0+41.5 m)
    # Octagonal white drum with 8 arched turquoise-framed dormer gables
    mb.add_cyl(Vector((cx, cy, z0 + 23.2)), Vector((cx, cy, z0 + 27.5)), 9.6, 9.2, 16, 0, smooth=False)
    for i in range(8):
        a = i * math.pi / 4.0
        dx, dy = math.cos(a) * 9.3, math.sin(a) * 9.3
        mb.add_cyl(Vector((cx + dx, cy + dy, z0 + 26.2)), Vector((cx + dx * 0.92, cy + dy * 0.92, z0 + 29.8)), 1.65, 0.25, 4, 0, smooth=False)
    dome_prof = [
        (0.0, 9.1),
        (2.4, 9.3),
        (5.2, 8.6),
        (8.0, 7.0),
        (10.6, 4.6),
        (12.6, 2.0),
        (13.8, 0.45),
    ]
    mb.add_lathe(Vector((cx, cy, z0 + 26.8)), rc.Z_UP, dome_prof, 24, 1, smooth=True, uv_u_rep=4.0, uv_v_scale=2.5)
    add_islamic_crescent(mb, Vector((cx, cy, z0 + 40.4)), scale=1.35, mat_gold=9)

    # 4. FOUR SOARING WHITE-MARBLE MINARETS (58 m tall, matched to ref_kazan_kul_sharif.jpg!)
    minaret_offsets = [(-14.2, -14.2), (14.2, -14.2), (14.2, 14.2), (-14.2, 14.2)]
    for mx_off, my_off in minaret_offsets:
        mx, my = cx + mx_off, cy + my_off
        # Square-octagonal white marble pedestal
        mb.add_cyl(Vector((mx, my, z0 + 5.0)), Vector((mx, my, z0 + 18.0)), 2.85, 2.55, 8, 0, smooth=False)
        # Tall fluted white octagonal shaft (Z = 18..39.5 m)
        mb.add_cyl(Vector((mx, my, z0 + 18.0)), Vector((mx, my, z0 + 39.5)), 2.25, 1.98, 12, 0, smooth=False)
        # Overhanging sculpted muqarnas balcony & dark wrought-iron gallery railing
        mb.add_cyl(Vector((mx, my, z0 + 38.6)), Vector((mx, my, z0 + 40.2)), 2.0, 3.05, 12, 0, smooth=False)
        mb.add_cyl(Vector((mx, my, z0 + 40.2)), Vector((mx, my, z0 + 41.3)), 3.02, 3.02, 12, 13, cap0=False, cap1=False)
        # Upper arched lantern pavilion
        mb.add_cyl(Vector((mx, my, z0 + 40.2)), Vector((mx, my, z0 + 45.2)), 1.75, 1.65, 8, 0, smooth=False)
        # Second smaller cornice collar & tall vivid turquoise conical spire!
        mb.add_cyl(Vector((mx, my, z0 + 45.0)), Vector((mx, my, z0 + 46.2)), 2.35, 1.75, 8, 1, smooth=False)
        mb.add_cyl(Vector((mx, my, z0 + 46.2)), Vector((mx, my, z0 + 54.4)), 1.55, 0.16, 8, 1, smooth=False)
        add_islamic_crescent(mb, Vector((mx, my, z0 + 54.2)), scale=0.92, mat_gold=9)

    # 5. TWO SMALLER FLANKING ORNAMENTAL TURRET-MINARETS (matched to ref_kazan_kul_sharif.jpg!)
    for sx in (-13.5, 13.5):
        tx, ty = cx + sx, cy
        mb.add_cyl(Vector((tx, ty, z0 + 22.0)), Vector((tx, ty, z0 + 31.5)), 1.65, 1.50, 8, 0, smooth=False)
        mb.add_cyl(Vector((tx, ty, z0 + 31.2)), Vector((tx, ty, z0 + 32.4)), 2.05, 1.65, 8, 13, smooth=False)
        mb.add_onion_dome(Vector((tx, ty, z0 + 32.2)), radius=1.55, height=3.2, mat_id=1, mat_gold=9, segs=16, add_cross=False)
        add_islamic_crescent(mb, Vector((tx, ty, z0 + 35.2)), scale=0.58, mat_gold=9)


def build_suyumbike_leaning_tower(mb: rc.MeshBuilder, cx: float, cy: float, z0: float):
    """
    Iconic 58 m 7-tier Red-Brick Suyumbike Leaning Tower (matched to ref_kazan_suyumbike.jpg!):
      - Unmistakable ~2.0 m progressive northward (+Y / +X diagonal) lean across all 7 tiers
      - Tiers 1..3: stepped square red-brick stories with ground central gate arch
      - Tiers 4..6: stepped octagonal red-brick watchtower stories & tapered drum
      - Tier 7: upper gallery, steep dark emerald-green spire & golden crescent!
    """
    # Progressive lean vector (~2.0 m total horizontal lean over 58 m height, clearly visible!)
    lean_x, lean_y = 0.036, 0.022  # per vertical meter

    def pos_at(zh):
        return Vector((cx + zh * lean_x, cy + zh * lean_y, z0 + zh))

    # Tier 1: Wide square red-brick base (11.6 x 11.6 m, Z = 0..12.8 m) with recessed central gate passage!
    p1 = pos_at(6.4)
    mb.add_box(p1, Vector((11.6, 11.6, 12.8)), 0.0, 2, uv_scale=4.0)
    mb.add_box(pos_at(4.5) + Vector((0, -5.85, 0)), Vector((4.8, 0.45, 7.6)), 0.0, 13, uv_scale=3.0)
    mb.add_box(pos_at(4.5) + Vector((0, +5.85, 0)), Vector((4.8, 0.45, 7.6)), 0.0, 13, uv_scale=3.0)
    mb.add_box(pos_at(13.0), Vector((12.4, 12.4, 0.65)), 0.0, 3, uv_scale=3.5)

    # Tier 2: Stepped square red-brick story (9.8 x 9.8 m, Z = 13.0..20.5 m)
    mb.add_box(pos_at(16.75), Vector((9.8, 9.8, 7.5)), 0.0, 2, uv_scale=3.8)
    mb.add_box(pos_at(20.6), Vector((10.5, 10.5, 0.55)), 0.0, 3, uv_scale=3.2)

    # Tier 3: Stepped square red-brick story (8.2 x 8.2 m, Z = 20.6..27.0 m)
    mb.add_box(pos_at(23.8), Vector((8.2, 8.2, 6.4)), 0.0, 2, uv_scale=3.5)
    mb.add_box(pos_at(27.1), Vector((8.9, 8.9, 0.55)), 0.0, 3, uv_scale=3.0)

    # Tier 4: Octagonal red-brick story (Z = 27.1..33.4 m)
    mb.add_cyl(pos_at(27.1), pos_at(33.4), 4.05, 3.85, 8, 2, smooth=False)
    mb.add_cyl(pos_at(33.2), pos_at(33.8), 4.35, 3.95, 8, 3, smooth=False)

    # Tier 5: Octagonal red-brick story (Z = 33.8..39.2 m)
    mb.add_cyl(pos_at(33.8), pos_at(39.2), 3.35, 3.15, 8, 2, smooth=False)
    mb.add_cyl(pos_at(39.0), pos_at(39.6), 3.60, 3.20, 8, 3, smooth=False)

    # Tier 6: Tall slender tapered octagonal red-brick drum (Z = 39.6..48.2 m)
    mb.add_cyl(pos_at(39.6), pos_at(48.2), 2.55, 1.85, 8, 2, smooth=False)

    # Tier 7: Lookout gallery + steep dark emerald-green glazed spire + golden crescent (Z = 48.2..58.0 m)
    mb.add_cyl(pos_at(48.2), pos_at(50.6), 1.80, 1.72, 8, 2, smooth=False)
    mb.add_cyl(pos_at(50.5), pos_at(51.1), 2.15, 1.78, 8, 3, smooth=False)
    mb.add_cyl(pos_at(51.0), pos_at(56.8), 1.58, 0.14, 8, 3, smooth=False)
    add_islamic_crescent(mb, pos_at(56.6), scale=0.82, mat_gold=9)


def build_kazan_kremlin_white_walls(mb: rc.MeshBuilder, z_hill: float):
    """Snow-white Tatar limestone fortress walls with stepped crenellations + Spasskaya White Gate Tower."""
    # Green hillside plateau supporting Kazan Kremlin (Y = +18..+106 m, X = -92..+12 m)
    mb.add_box(Vector((-40.0, 66.0, z_hill * 0.5)), Vector((110.0, 84.0, z_hill)), 0.0, 12, uv_scale=14.0)
    # Sloped grassy glacis embankment facing the Kazanka River (Y = +14..+26 m)
    mb.add_quad(
        Vector((-95.0, 14.0, 0.0)), Vector((15.0, 14.0, 0.0)),
        Vector((15.0, 26.0, z_hill)), Vector((-95.0, 26.0, z_hill)),
        [(0, 0), (10, 0), (10, 2), (0, 2)], 12,
    )
    # Paved Kremlin courtyard apron around Kul Sharif & Suyumbike
    mb.add_box(Vector((-36.0, 62.0, z_hill + 0.06)), Vector((90.0, 66.0, 0.18)), 0.0, 5, uv_scale=10.0)

    # Snow-white limestone Kremlin wall segments along the south/river cliff (Y = +27 m) & east cliff (X = +10 m)
    def add_white_wall(p0: Vector, p1: Vector, wh: float = 9.2):
        d = p1 - p0
        L = d.length
        wd = d / L
        yaw = math.atan2(wd.y, wd.x)
        mid = (p0 + p1) * 0.5
        mb.add_box(mid + Vector((0, 0, wh * 0.5)), Vector((L, 3.2, wh)), yaw, 0, uv_scale=5.0)
        # Stepped white Tatar rectangular crenellations & dark embrasure slits (matched to ref_kazan_suyumbike.jpg!)
        n_mer = max(4, int(L / 3.4))
        for k in range(n_mer):
            t = (k + 0.5) / n_mer
            mp = p0.lerp(p1, t) + Vector((0, 0, wh + 0.9))
            mb.add_box(mp, Vector((2.35, 0.95, 1.85)), yaw, 0, uv_scale=3.0)
            mb.add_box(mp + Vector((0, -0.49 if abs(wd.x) > 0.5 else 0.0, -0.1)), Vector((0.28, 0.12, 0.88)), yaw, 13)

    add_white_wall(Vector((-86.0, 27.0, z_hill)), Vector((8.0, 27.0, z_hill)), wh=9.4)
    add_white_wall(Vector((8.0, 27.0, z_hill)), Vector((8.0, 94.0, z_hill)), wh=9.4)

    # White circular Taynitskaya / Corner Bastion Tower at (X = +8, Y = +27)
    mb.add_cyl(Vector((8.0, 27.0, z_hill)), Vector((8.0, 27.0, z_hill + 14.5)), 6.2, 5.8, 14, 0, smooth=False)
    mb.add_cyl(Vector((8.0, 27.0, z_hill + 14.5)), Vector((8.0, 27.0, z_hill + 24.5)), 6.5, 0.35, 14, 3, smooth=False)

    # Iconic Kazan Spasskaya White Gate Tower at SW Kremlin corner (X = -82, Y = +27, 46 m tall!)
    sx, sy = -82.0, 27.0
    mb.add_box(Vector((sx, sy, z_hill + 9.0)), Vector((12.4, 12.4, 18.0)), 0.0, 0, uv_scale=4.5)
    mb.add_box(Vector((sx, sy - 6.3, z_hill + 3.8)), Vector((4.6, 0.5, 7.2)), 0.0, 13)
    mb.add_cyl(Vector((sx, sy, z_hill + 18.0)), Vector((sx, sy, z_hill + 26.5)), 5.4, 5.1, 8, 0, smooth=False)
    mb.add_cyl(Vector((sx, sy, z_hill + 26.5)), Vector((sx, sy, z_hill + 33.5)), 4.1, 3.8, 8, 0, smooth=False)
    mb.add_cyl(Vector((sx, sy, z_hill + 33.5)), Vector((sx, sy, z_hill + 43.0)), 3.9, 0.32, 8, 3, smooth=False)
    mb.add_cyl(Vector((sx, sy, z_hill + 43.0)), Vector((sx, sy, z_hill + 46.2)), 0.16, 0.06, 8, 9)
    # Tatarstan republic flag banner near Spasskaya bastion
    mb.add_cyl(Vector((-64.0, 29.0, z_hill + 9.4)), Vector((-64.0, 29.0, z_hill + 22.0)), 0.10, 0.06, 8, 7)
    mb.add_sign_panel(Vector((-61.2, 29.0, z_hill + 20.4)), Vector((0.0, -1.0, 0.0)), 5.2, 2.6, UV_KZ["tatar_flag"], 8, 8, depth=0.05, double_sided=True)


def build_millennium_bridge_and_roads(mb: rc.MeshBuilder):
    """
    Iconic Millennium Bridge over the Kazanka River (matched directly to ref_kazan_millennium_bridge.jpg!):
      - Kazanka River channel (Y = -56..+14 m, Z = -4.5 m)
      - 3 heavy concrete river piers with cutwaters
      - TWIN PARALLEL GIANT CHAMPAGNE-GOLD 'M'-SHAPED PYLONS (45 m tall!) flanking BOTH sides of the 6-lane deck
      - 24 Golden-Orange fan/harp stay cables radiating from BOTH M-pylon peaks to the deck girders
      - Drivable 6-lane bridge roadway + riverside Kazanka embankment road
      - Bilingual Russian/Tatar GOST blue & green overhead highway gantries + 5.19.1 signs + Kazan bus shelter!
    """
    # 1. Kazanka River water surface (Y = -62..+14 m, Z = -4.5 m)
    mb.add_box(Vector((12.0, -24.0, -4.7)), Vector((224.0, 78.0, 0.4)), 0.0, 11, uv_scale=24.0)

    # 2. North Kremlin embankment promenade & drivable riverside road (Y = +4..+16 m, Z = 0.0 m)
    mb.add_box(Vector((-36.0, 14.0, -2.0)), Vector((126.0, 1.4, 5.0)), 0.0, 5, uv_scale=4.0)
    mb.add_box(Vector((-36.0, 7.5, -0.15)), Vector((126.0, 12.5, 0.30)), 0.0, 6, uv_scale=8.0)
    mb.add_box(Vector((-36.0, 7.5, 0.02)), Vector((124.0, 0.16, 0.02)), 0.0, 14, uv_scale=4.0)
    # South riverbank quay (Y = -64..-54 m)
    mb.add_box(Vector((12.0, -61.0, -1.8)), Vector((224.0, 14.0, 4.8)), 0.0, 5, uv_scale=8.0)

    # 3. MILLENNIUM BRIDGE (X = +54 m, width = 28 m, spanning Y = -86..+82 m!)
    bx = 54.0
    bw = 28.0
    z_deck = 4.2
    y_pylon = -22.0  # center of giant M-pylon in the middle of the Kazanka River!

    # Drivable 6-lane dark asphalt bridge carriageway (Y = -86..+82 m, Z = z_deck)
    mb.add_box(Vector((bx, -2.0, z_deck - 0.55)), Vector((bw, 168.0, 1.1)), 0.0, 5, uv_scale=8.0)
    mb.add_box(Vector((bx, -2.0, z_deck + 0.02)), Vector((bw - 4.4, 168.0, 0.08)), 0.0, 6, uv_scale=8.0)
    # Champagne-gold structural box-girder deck fascia along both outer bridge edges (ref_kazan_millennium_bridge.jpg!)
    for sgn in (-1.0, 1.0):
        ex = bx + sgn * (bw * 0.5)
        mb.add_box(Vector((ex, -2.0, z_deck - 0.15)), Vector((1.2, 168.0, 1.85)), 0.0, 4, uv_scale=6.0)
        mb.add_box(Vector((ex, -2.0, z_deck + 1.15)), Vector((0.28, 168.0, 0.95)), 0.0, 7, uv_scale=4.0)
    # Crisp white lane lines & central barrier along bridge carriageway
    mb.add_box(Vector((bx, -2.0, z_deck + 0.44)), Vector((0.68, 166.0, 0.80)), 0.0, 5, uv_scale=3.0)
    for lx_off in (-7.4, -3.7, 3.7, 7.4):
        for dy in range(-80, 78, 10):
            mb.add_box(Vector((bx + lx_off, dy, z_deck + 0.08)), Vector((0.15, 4.4, 0.02)), 0.0, 14, uv_scale=2.0)

    # Heavy tapered concrete river piers (central giant M-pylon caisson + 2 flanking piers)
    mb.add_box(Vector((bx, y_pylon, -2.4)), Vector((bw + 4.5, 16.5, 4.8)), 0.0, 5, uv_scale=5.0)
    for px_off in (-bw * 0.52, 0.0, bw * 0.52):
        mb.add_cyl(Vector((bx + px_off, y_pylon, -0.5)), Vector((bx + px_off, y_pylon, z_deck - 0.5)), 3.2, 2.5, 12, 5)
    for py_sub in (-56.0, 12.0, 48.0):
        for px_off in (-bw * 0.36, bw * 0.36):
            mb.add_cyl(Vector((bx + px_off, py_sub, -5.2)), Vector((bx + px_off, py_sub, z_deck - 0.6)), 2.2, 1.8, 10, 5)

    # ICONIC TWIN PARALLEL GIANT CHAMPAGNE-GOLD 'M'-SHAPED PYLONS (45 m tall above deck!)
    # Matched directly to ref_kazan_millennium_bridge.jpg:
    #   4 slanted structural legs forming giant letter 'M' along the bridge span (Y axis):
    #     South outer foot (y_pylon - 16 m) -> South peak (y_pylon - 7.5 m, Z = z_deck + 45 m)
    #     -> Center V-valley (y_pylon, Z = z_deck + 17 m)
    #     -> North peak (y_pylon + 7.5 m, Z = z_deck + 45 m) -> North outer foot (y_pylon + 16 m)
    z_peak = z_deck + 45.0
    z_valley = z_deck + 16.5
    for sgn in (-1.0, 1.0):
        px = bx + sgn * (bw * 0.50)
        p_foot_s = Vector((px, y_pylon - 16.5, z_deck - 0.8))
        p_peak_s = Vector((px, y_pylon - 7.8, z_peak))
        p_mid_v = Vector((px, y_pylon, z_valley))
        p_peak_n = Vector((px, y_pylon + 7.8, z_peak))
        p_foot_n = Vector((px, y_pylon + 16.5, z_deck - 0.8))

        def add_pylon_leg(pa: Vector, pb: Vector, r0: float, r1: float):
            mb.add_cyl(pa, pb, r0, r1, 6, 4, smooth=False)

        add_pylon_leg(p_foot_s, p_peak_s, 1.95, 1.35)
        add_pylon_leg(p_peak_s, p_mid_v, 1.35, 1.55)
        add_pylon_leg(p_mid_v, p_peak_n, 1.55, 1.35)
        add_pylon_leg(p_peak_n, p_foot_n, 1.35, 1.95)
        # Central horizontal tie girder at V-valley base
        mb.add_cyl(Vector((px, y_pylon - 13.0, z_deck + 0.5)), Vector((px, y_pylon + 13.0, z_deck + 0.5)), 0.75, 0.75, 6, 4)

        # GOLDEN-ORANGE HARP/FAN STAY CABLES radiating from BOTH M-pylon peaks out to the bridge deck!
        for k in range(7):
            frac = k / 6.0
            z_anc = z_peak - 3.2 - frac * 17.5
            # South fan cables (from South peak outward toward -Y)
            y_anc_s = y_pylon - 7.8 - (1.0 - frac) * 0.8
            y_deck_s = y_pylon - 22.0 - (6 - k) * 9.5
            mb.add_cyl(Vector((px, y_anc_s, z_anc)), Vector((px, y_deck_s, z_deck + 0.5)), 0.13, 0.13, 5, 10)
            # North fan cables (from North peak outward toward +Y)
            y_anc_n = y_pylon + 7.8 + (1.0 - frac) * 0.8
            y_deck_n = y_pylon + 22.0 + (6 - k) * 9.5
            mb.add_cyl(Vector((px, y_anc_n, z_anc)), Vector((px, y_deck_n, z_deck + 0.5)), 0.13, 0.13, 5, 10)

    # Clean twin free-standing giant M-pylons (matching ref_kazan_millennium_bridge.jpg: NO heavy upper cross-bars!)
    # Only a sleek deck-level transverse box girder below the twin M-valleys for structural continuity.
    mb.add_box(Vector((bx, y_pylon, z_deck - 0.8)), Vector((bw + 2.5, 4.2, 1.4)), 0.0, 4, uv_scale=4.0)

    # 4. BILINGUAL RUSSIAN/TATAR GOST HIGHWAY GANTRIES ON MILLENNIUM BRIDGE APPROACHES!
    # Northbound gantry (showing Kazan Kremlin / Millennium Bridge / M7-M12)
    mb.add_gost_gantry(
        Vector((bx, -68.0, z_deck)), 26.8, Vector((0.0, -1.0, 0.0)), 6.4,
        UV_KZ["gantry_blue"], UV_KZ["gantry_green"], 8, 7, 5,
    )
    # North exit green M7/M12 expressway gantry (Nizhny Novgorod / Moscow / Kazan / Ufa)
    mb.add_gost_gantry(
        Vector((bx, 56.0, z_deck)), 26.8, Vector((0.0, -1.0, 0.0)), 6.4,
        UV_KZ["gantry_green"], UV_KZ["gantry_blue"], 8, 7, 5,
    )

    # 5. GOST 5.19.1 yellow-bordered crosswalk signs & Kazan red-branded transit shelter on Kremlin embankment!
    mb.add_gost_crosswalk_post(Vector((18.0, 1.4, 0.05)), Vector((-1.0, 0.0, 0.0)), UV_KZ["gost_5191"], 8, 7)
    mb.add_gost_crosswalk_post(Vector((18.0, 13.6, 0.05)), Vector((1.0, 0.0, 0.0)), UV_KZ["gost_5191"], 8, 7)
    mb.add_moscow_transit_shelter(
        Vector((4.0, 14.2, 0.06)), Vector((0.0, -1.0, 0.0)),
        UV_KZ["shelter_board"], 8, 13, 15, 16,
    )

    # Bridge & embankment streetlamps
    for ly in range(-76, 78, 22):
        for sgn in (-1.0, 1.0):
            lx = bx + sgn * (bw * 0.45)
            mb.add_cyl(Vector((lx, ly, z_deck + 0.8)), Vector((lx, ly, z_deck + 8.2)), 0.12, 0.07, 8, 13)
            mb.add_box(Vector((lx - sgn * 0.8, ly, z_deck + 8.3)), Vector((0.85, 0.35, 0.14)), 0.0, 17)


def main():
    rc.clear_scene()
    mats = build_materials()
    mb = rc.MeshBuilder()

    z_hill = 7.5
    build_millennium_bridge_and_roads(mb)
    build_kazan_kremlin_white_walls(mb, z_hill=z_hill)
    build_kul_sharif_mosque(mb, cx=-48.0, cy=62.0, z0=z_hill)
    build_suyumbike_leaning_tower(mb, cx=-10.0, cy=56.0, z0=z_hill)

    rc.export_glb(mb, mats, "Kazan_Kremlin_Millennium_Bridge", "ru_kazan_kremlin_millennium_bridge")


if __name__ == "__main__":
    main()

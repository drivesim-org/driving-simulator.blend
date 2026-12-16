#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 53 --
The Werra Potash Valley & 250-Meter Snow-White Salt Mountain MONTE KALI:
  1. heringen_monte_kali_salt_peak.glb (radius: 5000!! -- Visible from 5.0 km across the Werra Valley!)
       (1:1 MONTE KALI / "KALIMANJARO" 530m NN matching ref_monte_kali.jpg & sat_monte_kali.jpg:
        conformed gleaming snow-white crystalline salt mountain shell draped over the real 518m DGM1 peak
        w/ radial downslope rain-erosion gully UVs, feathered base skirt into valley floor, 720m elevated
        steel Foerderbandanlage conveyor belt truss climbing from base to summit, giant yellow-and-blue
        Absetzer stacker dumping boom on the 518m plateau, fresh white salt discharge cone & overlook sign!)
  2. heringen_werk_wintershall_altstadt.glb (radius: 2200 -- 0% overlap w/ Monte Kali!)
       (1:1 K+S Werk Wintershall potash refinery matching ref_wintershall.jpg & exact HVBG heights:
        towering 96.8m red-and-white striped industrial smokestack, massive 220m grid-clad potash refinery
        megahall w/ K+S KALI banners, twin 50.5m & 42.0m steel mine winding headframes Foerdergerueste w/
        spoked winding sheave wheels & aviation beacons, potash silos, conveyor bridge + Heringen homes!)
  3. philippsthal_schloss_klosterkirche.glb (radius: 1800 -- Historic Werra / B 62 Thuringian Border!)
       (1:1 1685 Baroque Schloss Philippsthal matching ref_philippsthal.jpg: grand U-shaped cream-yellow
        3-wing Baroque palace w/ bright red-clay hip roofs & central dark-slate clock Dachreiter; adjoining
        1191 Romanesque Klosterkirche Philippsthal w/ towering 36.5m square tower & 2-tier octagonal dark-slate
        Welsche Haube cupola; Torhaus, B 62 sign, 10 overhanging 3D Fachwerk + ~60 rich HVBG homes!)
  4. wildeck_obersuhl_kirche.glb (radius: 1500 -- Historic A 4 Border Town!)
       (1:1 Ev. Kirche Obersuhl matching ref_obersuhl.jpg: rose-red Buntsandstein ashlar church w/ circular
        oculus gable window, tall narrow lancets, gilded gable weathercock & 31.2m octagonal dark-slate spire;
        blue A 4 Wildeck-Obersuhl Autobahn sign, 10 overhanging 3D Fachwerk + ~65 rich HVBG homes!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave53_v300"
W46_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W46_DIR, W36_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36
import build_kassel_wave46 as kw46

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
add_rich_town_house = kw36.add_rich_town_house
add_uv_cyl = kw46.add_uv_cyl
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "heringen_monte_kali_salt_peak":      (41560.00, 38260.00),
    "heringen_werk_wintershall_altstadt": (42090.00, 39720.00),
    "philippsthal_schloss_klosterkirche": (42785.00, 45325.00),
    "wildeck_obersuhl_kirche":            (44740.00, 33315.00),
}

# Signage Atlas UV Table (w53_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W53_UV = {
    "monte_kali":       (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "ks_kali":          (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "philippsthal":     (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "b62_philippsthal": (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":      (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "obersuhl_kirche":  (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "a4_obersuhl":      (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "rathaus_wildeck":  (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "wintershall_sign": (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w53_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W53_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def face(fd, rvec, mid, use_uv):
        c = center + fd * hd
        p0, p1 = c - rvec * hw - Z_UP * hh, c + rvec * hw - Z_UP * hh
        p2, p3 = c + rvec * hw + Z_UP * hh, c - rvec * hw + Z_UP * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mid)

    face(fn, rv, mat_atlas, True)
    face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    for sr in (-1.0, 1.0):
        ec = center + rv * (sr * hw)
        p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
        p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if sr > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for su in (-1.0, 1.0):
        ec = center + Z_UP * (su * hh)
        p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
        p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
        ab.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if su > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def export_w53_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT-W53] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w53_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("salt", make_pbr_mat(f"{prefix}_Salt", os.path.join(TEX_DIR, "w53_salt_mountain.jpg"), rough_val=0.72, spec=0.32))
    reg("potash_grid", make_pbr_mat(f"{prefix}_PotashGrid", os.path.join(TEX_DIR, "w53_potash_grid.jpg"), rough_val=0.66, spec=0.30))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w53_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.95, 0.95, 0.93), roughness=0.58, spec=0.26))
    reg("ks_blue", make_solid_mat(f"{prefix}_KsBlue", (0.09, 0.30, 0.58), roughness=0.42, spec=0.38))
    reg("ind_red", make_solid_mat(f"{prefix}_IndRed", (0.84, 0.12, 0.10), roughness=0.38, spec=0.42))
    reg("ind_yellow", make_solid_mat(f"{prefix}_IndYellow", (0.94, 0.74, 0.10), roughness=0.44, spec=0.34))
    reg("beacon_red", make_solid_mat(f"{prefix}_BeaconRed", (1.00, 0.14, 0.08), roughness=0.18, spec=0.80))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.15, 0.10, 0.07), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.90, 0.90, 0.88), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1 (Surgical Peak Split): heringen_monte_kali_salt_peak.glb (radius: 5000!!)
# ==============================================================================
def build_monte_kali(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["heringen_monte_kali_salt_peak"], tg1)
    mats, M = build_w53_mats("MK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. CONFORMED 1.2 km x 1.5 km SNOW-WHITE CRYSTALLINE SALT MOUNTAIN SHELL
    #    Draped directly over real DGM1 518m relief (grid_monte_kali.json, step=15m!)
    #    - Everywhere h >= 346m: lifted +3.40m above DGM1 -> ZERO green grass z-fighting even on sharp ridges!
    #    - Contour 312..346m: smoothly feathered down to -3.2m below terrain so edges tuck cleanly!
    #    - Radial downslope erosion-gully UVs so vertical white/grey salt striations stream down all flanks!
    # ------------------------------------------------------------------
    PK_X, PK_Z = 41588.0, 38342.0
    xs = list(range(40800, 42180, 15))
    zs = list(range(37340, 39060, 15))
    nx, nz = len(xs), len(zs)

    def salt_pt_uv(wx, wz):
        h = tg1.height_at(wx, wz)
        if h >= 346.0:
            dy = 3.40
        elif h >= 312.0:
            t = (h - 312.0) / 34.0
            dy = -3.20 + t * 6.60
        else:
            dy = -3.80
        p = fr.pt(wx, wz, h + dy)
        # Radial downslope gully UVs streaming out from peak (PK_X, PK_Z)!
        ang = math.atan2(wz - PK_Z, wx - PK_X)
        u = (ang / (2.0 * math.pi)) * 28.0
        v = (h - 300.0) / 55.0
        return p, (u, v), h

    grid_pts = [[salt_pt_uv(wx, wz) for wx in xs] for wz in zs]
    emitted_q = 0
    for j in range(nz - 1):
        for i in range(nx - 1):
            p00, uv00, h00 = grid_pts[j][i]
            p10, uv10, h10 = grid_pts[j][i + 1]
            p11, uv11, h11 = grid_pts[j + 1][i + 1]
            p01, uv01, h01 = grid_pts[j + 1][i]
            if max(h00, h10, h11, h01) < 324.0:
                continue
            # Avoid atan2 seam stretch across -pi/+pi cut: unwrap U smoothly per quad!
            us = [uv00[0], uv10[0], uv11[0], uv01[0]]
            u_ref = us[0]
            us_fix = [u - 28.0 if u - u_ref > 14.0 else (u + 28.0 if u - u_ref < -14.0 else u) for u in us]
            ab.add_quad(
                p00, p01, p11, p10,
                [(us_fix[0], uv00[1]), (us_fix[3], uv01[1]), (us_fix[2], uv11[1]), (us_fix[1], uv10[1])],
                M["salt"],
            )
            emitted_q += 1

    # ------------------------------------------------------------------
    # 2. ACTIVE 700 m ELEVATED STEEL CONVEYOR BELT TRUSS ("FOERDERBANDANLAGE")
    #    Climbs straight up the south-west salt flank from base transfer station (41165, 38700, 342m)
    #    -> mid transfer tower (41395, 38505, 452m) -> summit transfer house (41590, 38330, 518m)!
    # ------------------------------------------------------------------
    conv_pts = [(41165.0, 38700.0), (41395.0, 38505.0), (41590.0, 38330.0)]
    for seg_i in range(len(conv_pts) - 1):
        x0, z0 = conv_pts[seg_i]
        x1, z1 = conv_pts[seg_i + 1]
        n_sub = 12
        for k in range(n_sub):
            t0, t1 = k / n_sub, (k + 1) / n_sub
            xa, za = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            xb, zb = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            ya = tg1.height_at(xa, za) + 10.5
            yb = tg1.height_at(xb, zb) + 10.5
            pa = fr.pt(xa, za, ya)
            pb = fr.pt(xb, zb, yb)
            # Covered silver-blue conveyor gallery tube along 3D slope vector
            ab.add_cyl(pa, pb, 2.4, 2.4, 6, M["galv"])
            ab.add_cyl(pa + Z_UP * 1.5, pb + Z_UP * 1.5, 1.25, 1.25, 4, M["ks_blue"])
            # Steel A-frame support trestle legs descending -4m into salt every 2 segments!
            if k % 2 == 0:
                pg = fr.pt(xa, za, tg1.height_at(xa, za) - 4.0)
                perp = Vector((-(zb - za), -(xb - xa), 0.0))
                if perp.length > 1e-4:
                    perp.normalize()
                ab.add_cyl(pg + perp * 3.0, pa - Z_UP * 1.4, 0.48, 0.40, 4, M["dark"])
                ab.add_cyl(pg - perp * 3.0, pa - Z_UP * 1.4, 0.48, 0.40, 4, M["dark"])
    # Steel Transfer Houses at Base (41165, 38700), Mid (41395, 38505) & Summit (41590, 38330)!
    for (tx, tz, sz_x, sz_y, sz_h) in ((41165.0, 38700.0, 15.0, 13.0, 20.0), (41395.0, 38505.0, 13.0, 11.0, 18.0), (41590.0, 38330.0, 18.0, 15.0, 22.0)):
        tp = fr.terrain_pt(tx, tz, 0.0)
        add_uv_box(ab, tp + Z_UP * (sz_h * 0.5 - 3.0), Vector((sz_x, sz_y, sz_h + 6.0)), 0.72, M["ks_blue"], 3.6)
        add_uv_box(ab, tp + Z_UP * (sz_h + 2.8), Vector((sz_x + 0.8, sz_y + 0.8, 1.2)), 0.72, M["galv"], 3.0)

    # ------------------------------------------------------------------
    # 3. ICONIC GIANT SUMMIT STACKER DUMPING BOOM ("ABSETZER") @ 518 m PEAK!
    #    72m cantilevered bright yellow-and-blue steel truss boom discharging onto a fresh salt cone!
    # ------------------------------------------------------------------
    sp = fr.terrain_pt(41590.0, 38330.0, 3.6)
    ab_yaw = math.radians(+38.0)
    au = Vector((math.cos(ab_yaw), math.sin(ab_yaw), 0.0))
    av = Vector((-math.sin(ab_yaw), math.cos(ab_yaw), 0.0))
    # Rotating crawler base + machinery house + tall A-frame gantry pylon
    add_uv_box(ab, sp + Z_UP * 5.0, Vector((22.0, 15.0, 14.0)), ab_yaw, M["ind_yellow"], 3.2)
    add_uv_box(ab, sp + Z_UP * 14.0, Vector((17.0, 11.5, 8.0)), ab_yaw, M["ks_blue"], 3.0)
    pylon_top = sp + Z_UP * 44.0
    for sv_s in (-4.4, +4.4):
        ab.add_cyl(sp + av * sv_s + Z_UP * 11.0, pylon_top + av * (sv_s * 0.3), 0.95, 0.78, 6, M["ind_yellow"])
    # 72m Cantilevered Dumping Boom climbing from machinery house out to discharge head!
    boom_tip = sp + au * 72.0 + Z_UP * 40.0
    boom_tail = sp - au * 28.0 + Z_UP * 18.0
    ab.add_cyl(boom_tail, boom_tip, 2.00, 1.50, 6, M["ind_yellow"])
    ab.add_cyl(boom_tail + Z_UP * 3.4, boom_tip + Z_UP * 2.8, 1.05, 0.80, 4, M["ind_red"])
    # Suspension stay cables from pylon top to boom tip & tail + red aviation warning beacon!
    ab.add_cyl(pylon_top, boom_tip, 0.36, 0.36, 4, M["dark"])
    ab.add_cyl(pylon_top, boom_tail, 0.36, 0.36, 4, M["dark"])
    ab.add_cyl(pylon_top, pylon_top + Z_UP * 3.2, 1.15, 1.15, 8, M["beacon_red"])
    # Fresh gleaming white crystalline salt discharge cone right beneath boom tip!
    cone_base = fr.terrain_pt(41590.0 + 72.0 * math.cos(ab_yaw), 38330.0 - 72.0 * math.sin(ab_yaw), -4.0)
    add_uv_cyl(ab, cone_base, cone_base + Z_UP * 28.0, 38.0, 2.6, 16, M["salt"], 12.0)

    # Prominent "MONTE KALI * 530 m NN * KALIMANJARO" overlook monument at SW base (41170, 38820)!
    mp = fr.terrain_pt(41170.0, 38820.0, 0.0)
    s_dir = Vector((-0.42, -0.91, 0.0)).normalized()
    s_right = Z_UP.cross(s_dir).normalized()
    for su_s in (-6.0, +6.0):
        add_uv_box(ab, mp + s_right * su_s + Z_UP * 4.5, Vector((0.60, 0.60, 12.0)), math.atan2(s_right.y, s_right.x), M["dark"], 2.0)
    add_w53_sign(ab, mp + Z_UP * 8.5, s_dir, 14.0, 3.5, "monte_kali", M["atlas"], M["ks_blue"], 0.22, double_sided=True)

    print(f"[MONTE-KALI] Built conformed white salt mountain ({emitted_q} quads!) + 700m conveyor + 68m Absetzer boom!", flush=True)
    return export_w53_glb(ab, mats, "Heringen_Monte_Kali_Salt_Peak", "heringen_monte_kali_salt_peak")


# ==============================================================================
# SECTOR 2: heringen_werk_wintershall_altstadt.glb (radius: 2200)
# ==============================================================================
def add_winding_headframe(ab, base: Vector, height: float, yaw_b: float, M):
    """Iconic German Potash Mine Steel Winding Headframe Tower (Foerdergeruest) w/ twin spoked sheave wheels!"""
    u = Vector((math.cos(yaw_b), math.sin(yaw_b), 0.0))
    v = Vector((-math.sin(yaw_b), math.cos(yaw_b), 0.0))
    # Concrete shaft collar hall (-4m skirt!)
    add_uv_box(ab, base + Z_UP * 4.0, Vector((14.0, 12.0, 14.0)), yaw_b, M["potash_grid"], 4.0)
    # 4 vertical tower legs + 2 dramatic angled back-brace legs!
    top_z = height - 4.0
    for su in (-3.6, +3.6):
        for sv in (-3.6, +3.6):
            ab.add_cyl(base + u * su + v * sv + Z_UP * 10.0, base + u * (su * 0.72) + v * (sv * 0.72) + Z_UP * top_z, 0.42, 0.36, 6, M["ind_red"])
    for sv in (-3.2, +3.2):
        ab.add_cyl(base + u * 18.0 + v * (sv * 1.4) - Z_UP * 3.0, base + u * 2.5 + v * (sv * 0.75) + Z_UP * (top_z - 2.0), 0.58, 0.45, 6, M["ind_red"])
    # Horizontal steel bracing decks every 9m
    for dz in range(16, int(top_z), 9):
        add_uv_box(ab, base + Z_UP * dz, Vector((6.8, 6.8, 0.45)), yaw_b, M["dark"], 2.4)
    # Twin Winding Sheave Wheels (Seilscheiben, R=3.4m) + corrugated wheel-house roof + aviation beacon!
    for sv in (-1.4, +1.4):
        wc = base + v * sv + Z_UP * (top_z - 1.5)
        ab.add_cyl(wc - v * 0.25, wc + v * 0.25, 3.3, 3.3, 12, M["dark"])
        ab.add_cyl(wc - v * 0.32, wc + v * 0.32, 2.5, 2.5, 12, M["galv"])
    add_uv_box(ab, base + Z_UP * (top_z + 2.8), Vector((8.2, 8.2, 3.6)), yaw_b, M["ks_blue"], 3.0)
    ab.add_cyl(base + Z_UP * (top_z + 4.8), base + Z_UP * (top_z + 6.4), 0.55, 0.55, 8, M["beacon_red"])


def build_wintershall(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["heringen_werk_wintershall_altstadt"], tg2)
    mats, M = build_w53_mats("WSH")
    ab = ArchBuilder()

    # 1. TOWERING 96.8 m RED-AND-WHITE STRIPED SMOKESTACK (exact HVBG: 42116.2, 39646.5, H=96.8m!)
    st = fr.terrain_pt(42116.2, 39646.5, 0.0)
    add_uv_cyl(ab, st - Z_UP * 4.5, st + Z_UP * 52.0, 5.2, 3.8, 12, M["pave"], 4.8)
    for bi in range(5):
        z0 = 52.0 + bi * 9.0
        z1 = z0 + 9.0
        rb = 3.8 - bi * 0.22
        rt = rb - 0.22
        add_uv_cyl(ab, st + Z_UP * z0, st + Z_UP * z1, rb, rt, 12, M["ind_red"] if bi % 2 == 0 else M["white"], 4.0)
    ab.add_cyl(st + Z_UP * 97.0, st + Z_UP * 98.8, 0.85, 0.85, 8, M["beacon_red"])

    # 2. MASSIVE 220 m GRID-CLAD POTASH REFINERY MEGAHALL (42062.6, 39635.2, H=36.8m -- ref_wintershall.jpg!)
    mh = fr.terrain_pt(42062.6, 39635.2, 0.0)
    myw = math.radians(-114.6)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))
    add_uv_box(ab, mh + Z_UP * 14.0, Vector((210.0, 34.0, 36.0)), myw, M["potash_grid"], 14.0)
    add_uv_box(ab, mh + Z_UP * 33.5, Vector((196.0, 12.0, 4.2)), myw, M["galv"], 8.0)  # Roof ventilator monitor!
    # Giant K+S KALI & WERK WINTERSHALL industrial banners on BOTH long faces (lifted high to clear silos)!
    for sv_s in (-1.0, 1.0):
        add_w53_sign(ab, mh + mv * (sv_s * 17.25) + Z_UP * 29.5, mv * sv_s, 22.0, 6.2, "ks_kali", M["atlas"], M["ks_blue"], 0.16)
        add_w53_sign(ab, mh + mu * 42.0 + mv * (sv_s * 17.25) + Z_UP * 29.5, mv * sv_s, 28.0, 5.8, "wintershall_sign", M["atlas"], M["ks_blue"], 0.16)

    # 3. TWIN STEEL WINDING HEADFRAMES (Foerdergerueste!) @ (42361.7, 39571.1, H=50.5m) & (42136.9, 39720.5, H=42m)!
    add_winding_headframe(ab, fr.terrain_pt(42361.7, 39571.1, 0.0), 50.5, math.radians(-23.2), M)
    add_winding_headframe(ab, fr.terrain_pt(42136.9, 39720.5, 0.0), 42.0, math.radians(-23.0), M)

    # 4. GIANT POTASH SILOS, GRANULATION HALLS & COOLING TOWERS on exact HVBG footprints!
    ind_halls = [
        (42029.4, 39597.5, 110.0, 40.0, 34.0, +66.9, M["potash_grid"]),
        (42166.7, 39557.3,  68.0, 54.0, 34.0, -112.9, M["potash_grid"]),
        (42048.3, 39773.9, 120.0, 34.0, 22.0, -113.0, M["potash_grid"]),
        (42134.0, 39619.7,  56.0, 48.0, 32.0, -35.4, M["white"]),
    ]
    for (hx, hz, hl, hw, hh, hdeg, hmat) in ind_halls:
        hp = fr.terrain_pt(hx, hz, 0.0)
        add_uv_box(ab, hp + Z_UP * (hh * 0.5 - 2.0), Vector((hl, hw, hh + 4.0)), math.radians(hdeg), hmat, 12.0)
        add_uv_box(ab, hp + Z_UP * (hh + 0.6), Vector((hl + 0.8, hw + 0.8, 1.2)), math.radians(hdeg), M["ks_blue"], 8.0)
    # Unobstructed SE-facing K+S KALI & WERK WINTERSHALL banners on foreground refinery halls!
    h3p = fr.terrain_pt(42048.3, 39773.9, 0.0)
    h3y = math.radians(-113.0)
    h3u, h3v = Vector((math.cos(h3y), math.sin(h3y), 0.0)), Vector((-math.sin(h3y), math.cos(h3y), 0.0))
    add_w53_sign(ab, h3p + h3v * 17.25 - h3u * 26.0 + Z_UP * 15.0, h3v, 22.0, 6.2, "ks_kali", M["atlas"], M["ks_blue"], 0.18)
    add_w53_sign(ab, h3p + h3v * 17.25 + h3u * 18.0 + Z_UP * 15.0, h3v, 32.0, 6.2, "wintershall_sign", M["atlas"], M["ks_blue"], 0.18)
    h4p = fr.terrain_pt(42134.0, 39619.7, 0.0)
    h4y = math.radians(-35.4)
    h4u = Vector((math.cos(h4y), math.sin(h4y), 0.0))
    add_w53_sign(ab, h4p + h4u * 28.25 + Z_UP * 23.0, h4u, 24.0, 6.5, "ks_kali", M["atlas"], M["ks_blue"], 0.18)
    # Cylindrical potash storage silos (42081, 39705 & 42092, 39679)
    for (sx, sz, sh) in ((42081.1, 39705.1, 30.0), (42092.2, 39679.1, 26.0), (42068.0, 39690.0, 28.0)):
        sp = fr.terrain_pt(sx, sz, 0.0)
        add_uv_cyl(ab, sp - Z_UP * 4.0, sp + Z_UP * sh, 10.5, 10.5, 14, M["white"], 6.0)
        add_uv_cyl(ab, sp + Z_UP * sh, sp + Z_UP * (sh + 4.2), 10.8, 1.8, 14, M["ks_blue"], 4.0)

    # 5. Flanking Heringen worker houses along Woelfershaeuser Strasse / In der Aue (ref_wintershall.jpg foreground!)
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (41760.0 <= bcx <= 42410.0 and 39480.0 <= bcz <= 39990.0):
            continue
        if b["eave_h"] >= 16.0 or b["len"] > 45.0:
            continue
        if any(math.hypot(bcx - ix, bcz - iz) < 42.0 for (ix, iz, *_) in ind_halls):
            continue
        if math.hypot(bcx - 42116.2, bcz - 39646.5) < 48.0 or math.hypot(bcx - 42361.7, bcz - 39571.1) < 35.0:
            continue
        if b["len"] * b["wid"] < 50.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WSH] Built 1:1 K+S Werk Wintershall (96.8m stack, 210m refinery hall, twin headframes, silos) + {built} Heringen homes", flush=True)
    return export_w53_glb(ab, mats, "Heringen_Werk_Wintershall", "heringen_werk_wintershall_altstadt")


# ==============================================================================
# SECTOR 3: philippsthal_schloss_klosterkirche.glb (radius: 1800)
# ==============================================================================
def build_philippsthal(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["philippsthal_schloss_klosterkirche"], tg3)
    mats, M = build_w53_mats("PHL")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1685 BAROQUE SCHLOSS PHILIPPSTHAL & 1191 KLOSTERKIRCHE KREUZBERG
    #    Exact HVBG footprint: (42790.2, 45322.6, yaw_b=+0.902 rad!), matched to ref_philippsthal.jpg!
    #    - Grand U-shaped cream-yellow 3-wing Baroque palace w/ bright red-clay hipped roofs, white cornice
    #      bands, multi-story Baroque windows & iconic central octagonal dark-slate clock Dachreiter!
    #    - Adjoining 1191 Romanesque Klosterkirche on east wing w/ towering 36.5m square tower crowned by
    #      TWO-TIER OCTAGONAL DARK-SLATE BAROQUE WELSCHE HAUBE ONION CUPOLA + golden weathervane!
    # ------------------------------------------------------------------
    PCX, PCZ = 42790.2, 45322.6
    PY = tg3.height_at(PCX, PCZ)
    pyw = +0.902  # +51.7 deg Blender yaw matching HVBG Schloss Philippsthal (-51.7 deg world!)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PCX, PCZ, PY) + pu * lu + pv * lv + Z_UP * lz

    def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), pyw, mid, uv_sc)

    # Formal Baroque palace terrace & park retaining wall (-4.5m skirt!)
    pbox(0.0, 0.0, -4.5, 0.8, 72.0, 56.0, M["pave"], 5.2)
    pbox(0.0, -27.6, -4.5, 1.9, 72.4, 0.75, M["wehr_stone"], 3.2)

    # West Baroque Palace Corps de Logis (-15.0m west, 48.0 x 14.5m, cream-yellow stucco + bright red-clay hip roof!)
    pbox(-16.0, +4.0, -4.5, 1.8, 48.6, 15.1, M["sand"], 3.4)
    pbox(-16.0, +4.0, 1.8, 12.6, 48.0, 14.5, M["cream"], 3.6)
    pbox(-16.0, +4.0, 7.0, 7.35, 48.5, 15.0, M["sill"], 2.8)
    add_hip_roof(ab, ppt(-16.0, +4.0, 0.0), pu, pv, 49.6, 16.0, 12.6, 20.4, M["roof_red"], ridge_ratio=0.72, uv_s=3.4)
    # Central Octagonal Dark-Slate Baroque Clock Ridge Cupola (Dachreiter, ref_philippsthal.jpg left!)
    dr_p = ppt(-16.0, +4.0, 0.0)
    add_uv_cyl(ab, dr_p + Z_UP * 19.6, dr_p + Z_UP * 23.8, 2.45, 2.35, 8, M["slate"], 2.4)
    add_uv_cyl(ab, dr_p + Z_UP * 23.7, dr_p + Z_UP * 26.8, 2.75, 0.16, 8, M["slate"], 2.4)
    ab.add_cyl(dr_p + Z_UP * 26.6, dr_p + Z_UP * 29.4, 0.08, 0.04, 6, M["gold"])
    # Crisp 3-story Baroque windows along palace south (-V) & north (+V) facades!
    for sv_s in (-1.0, 1.0):
        for wu in range(-36, +8, 6):
            for wz0, wz1 in ((2.6, 4.8), (5.6, 7.6), (8.6, 11.0)):
                pbox(wu, +4.0 + sv_s * 7.32, wz0, wz1, 1.75, 0.22, M["frame_w"], 1.4)
                pbox(wu, +4.0 + sv_s * 7.38, wz0 + 0.15, wz1 - 0.15, 1.38, 0.16, M["glass_lt"], 1.4)

    # Adjoining 1191 Romanesque Klosterkirche Philippsthal (+18.0m east, matching ref_philippsthal.jpg right!)
    pbox(+20.0, -4.0, -4.5, 12.8, 28.0, 14.5, M["ochre"], 3.4)
    add_hip_roof(ab, ppt(+20.0, -4.0, 0.0), pu, pv, 29.4, 15.8, 12.8, 19.8, M["roof_red"], ridge_ratio=0.66, uv_s=3.4)
    for wu in (+10.0, +16.0, +22.0, +28.0):
        pbox(wu, -11.32, 3.6, 9.6, 2.0, 0.24, M["sand"], 1.6)
        pbox(wu, -11.38, 3.8, 9.4, 1.55, 0.18, M["glass_lt"], 1.4)
    # Towering 36.5m Square Church Tower (+9.5, -4.0) w/ TWO-TIER OCTAGONAL DARK-SLATE WELSCHE HAUBE (ref_philippsthal.jpg!)
    kt = ppt(+9.5, -4.0, 0.0)
    pbox(+9.5, -4.0, -4.5, 22.8, 8.6, 8.6, M["ochre"], 3.4)
    add_uv_cyl(ab, kt + Z_UP * 22.6, kt + Z_UP * 27.6, 4.45, 4.25, 8, M["slate"], 2.8)
    for fd, off in [(pv, pv * 4.38), (-pv, -pv * 4.38), (pu, pu * 4.38), (-pu, -pu * 4.38)]:
        add_w53_sign(ab, kt + off + Z_UP * 20.2, fd, 2.0, 2.0, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, kt + Z_UP * 27.5, kt + Z_UP * 31.2, 3.35, 3.15, 8, M["slate"], 2.6)   # 2nd tier lantern!
    add_uv_cyl(ab, kt + Z_UP * 31.1, kt + Z_UP * 35.6, 3.65, 0.18, 8, M["slate"], 2.6)   # Onion cupola!
    ab.add_cyl(kt + Z_UP * 35.3, kt + Z_UP * 38.8, 0.09, 0.04, 6, M["gold"])
    add_w53_sign(ab, ppt(-4.0, -28.15, 1.75), -pv, 6.4, 1.55, "philippsthal", M["atlas"], M["oak_dk"], 0.12)

    # Yellow B 62 Bad Hersfeld / Philippsthal / Vacha Highway Sign on clear verge (42735, 45215)
    b62 = fr.terrain_pt(42735.0, 45215.0, 0.0)
    for sv_s in (-0.9, +0.9):
        ab.add_cyl(b62 + Vector((sv_s, 0.0, 0.0)), b62 + Vector((sv_s, 0.0, 3.2)), 0.06, 0.06, 6, M["galv"])
    add_w53_sign(ab, b62 + Z_UP * 2.55, Vector((0.0, -1.0, 0.0)), 2.8, 1.05, "b62_philippsthal", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses along Marktplatz / Schlossstrasse (ref_philippsthal.jpg left!)
    hero_fw_phl = [
        (42763.8, 45258.2, 16.3, 10.4, -133.6, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (42844.8, 45273.9, 21.0, 12.0, -127.0, 9.2, 3.8, M["oak_red"], M["cream"]),
        (42862.7, 45338.8, 18.5, 12.0, -114.2, 9.2, 4.4, M["oak_dk"],  M["ochre"]),
        (42724.9, 45284.2, 14.3, 12.0,  -26.6, 9.2, 3.8, M["oak_red"], M["white"]),
        (42831.5, 45258.7, 18.5, 10.6,  -49.4, 9.2, 3.8, M["oak_dk"],  M["cream"]),
        (42709.8, 45312.8, 12.9, 11.2, -121.3, 7.4, 4.2, M["oak_red"], M["ochre"]),
        (42710.7, 45299.7, 21.0, 12.0, +159.4, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (42751.7, 45244.3, 20.0, 10.8, -133.5, 9.2, 3.8, M["oak_red"], M["cream"]),
        (42878.0, 45300.1, 14.1,  7.5,  +46.4, 8.9, 3.8, M["oak_dk"],  M["white"]),
        (42810.7, 45228.9, 17.4, 12.0, +142.0, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_phl:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Philippsthal blocks inside tight mask [42615..42965, 45165..45480]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (42615.0 <= bcx <= 42965.0 and 45165.0 <= bcz <= 45480.0):
            continue
        if math.hypot(bcx - PCX, bcz - PCZ) < 56.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_phl):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[PHL] Built 1:1 1685 Schloss Philippsthal + 1191 Klosterkirche (Welsche Haube!) + 10 Fachwerk + {built} rich homes", flush=True)
    return export_w53_glb(ab, mats, "Philippsthal_Schloss_Klosterkirche", "philippsthal_schloss_klosterkirche")


# ==============================================================================
# SECTOR 4: wildeck_obersuhl_kirche.glb (radius: 1500)
# ==============================================================================
def build_obersuhl(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["wildeck_obersuhl_kirche"], tg4)
    mats, M = build_w53_mats("OBS")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE OBERSUHL (Lindenstrasse 19, 44751.8, 33322.7, H=29.7m!)
    #    EXACT MATCH TO ref_obersuhl.jpg:
    #    - Rose-red Buntsandstein Neo-Romanesque/Gothic ashlar church (23.7 x 13.9m) w/ bright red-clay roof,
    #      carved stepped stone gable frieze, circular rose-sandstone oculus window, tall narrow lancets &
    #      gilded weathercock crowning the east gable pinnacle!
    #    - Octagonal dark-slate belfry tower crowned by steep 8-sided dark-slate spire (H=31.2m) & golden cross!
    # ------------------------------------------------------------------
    OCX, OCZ = 44751.8, 33322.7
    OY = tg4.height_at(OCX, OCZ)
    oyw = -2.290  # -131.2 deg Blender yaw matching HVBG Ev. Kirche Obersuhl (+131.2 deg world!)
    ou, ov = Vector((math.cos(oyw), math.sin(oyw), 0.0)), Vector((-math.sin(oyw), math.cos(oyw), 0.0))

    def opt(lu, lv, lz):
        return fr.pt(OCX, OCZ, OY) + ou * lu + ov * lv + Z_UP * lz

    def obox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, opt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), oyw, mid, uv_sc)

    # Churchyard stone terrace (-4.2m skirt, +1.25m clear of sloped terrain!)
    obox(0.0, 0.0, -4.2, 1.25, 32.0, 20.0, M["pave"], 4.4)
    # Rose-Red Buntsandstein Ashlar Hall Nave (22.0 x 13.6m, eave 10.6m, bright red-clay gable roof!)
    obox(+2.0, 0.0, -4.0, 10.6, 22.0, 13.6, M["bunt_sand"], 3.4)
    add_gable_roof(ab, opt(+2.0, 0.0, 0.0), ou, ov, 22.8, 14.6, 10.6, 17.6, M["roof_red"], M["bunt_sand"], uv_s=3.4)
    # East gable pinnacle w/ gilded weathercock + stepped sandstone frieze + protruding circular oculus & paired lancets!
    obox(+13.0, 0.0, 17.2, 18.8, 0.95, 1.45, M["bunt_sand"], 2.0)
    ab.add_cyl(opt(+13.0, 0.0, 18.8), opt(+13.0, 0.0, 20.8), 0.07, 0.04, 6, M["gold"])
    obox(+13.42, 0.0, 10.35, 10.80, 0.36, 14.0, M["sand"], 2.0)
    obox(+13.48, 0.0, 11.6, 13.4, 0.36, 1.95, M["sand"], 1.4)
    obox(+13.58, 0.0, 11.8, 13.2, 0.24, 1.45, M["glass_lt"], 1.4)
    for sv_g in (-2.6, +2.6):
        obox(+13.10, sv_g, 3.0, 8.6, 0.34, 1.30, M["sand"], 1.6)
        obox(+13.20, sv_g, 3.2, 8.4, 0.22, 0.92, M["glass_lt"], 1.4)
    # Tall slender Gothic lancet windows along both Buntsandstein flanks (ref_obersuhl.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.8, +0.2, +5.2, +9.8):
            obox(wu, sv_s * 6.86, 2.4, 9.4, 1.35, 0.26, M["sand"], 1.6)
            obox(wu, sv_s * 6.92, 2.6, 9.2, 0.95, 0.18, M["glass_lt"], 1.4)
    # Buntsandstein Square West Tower Base -> Octagonal Dark-Slate Belfry & Steep 8-Sided Spire (H=31.2m!)
    tw = opt(-10.5, 0.0, 0.0)
    obox(-10.5, 0.0, -4.0, 14.8, 7.6, 7.6, M["bunt_sand"], 3.4)
    add_uv_cyl(ab, tw + Z_UP * 14.6, tw + Z_UP * 21.4, 3.85, 3.72, 8, M["slate"], 2.8)
    for fd, off in [(ov, ov * 3.88), (-ov, -ov * 3.88), (-ou, -ou * 3.88)]:
        add_w53_sign(ab, tw + off + Z_UP * 17.8, fd, 1.85, 1.85, "clock_white", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, tw + Z_UP * 21.2, tw + Z_UP * 31.4, 4.15, 0.16, 8, M["slate"], 2.8)
    ab.add_cyl(tw + Z_UP * 31.1, tw + Z_UP * 34.2, 0.08, 0.04, 6, M["gold"])
    add_w53_sign(ab, opt(+2.0, -7.25, 2.0), -ov, 5.2, 1.30, "obersuhl_kirche", M["atlas"], M["oak_dk"], 0.10)
    add_w53_sign(ab, opt(+2.0, +7.25, 2.0), +ov, 5.2, 1.30, "obersuhl_kirche", M["atlas"], M["oak_dk"], 0.10)

    # Blue Autobahn A 4 Wildeck-Obersuhl Sign on clear verge (44692, 33262)
    a4p = fr.terrain_pt(44692.0, 33262.0, 0.0)
    for sv_s in (-0.9, +0.9):
        ab.add_cyl(a4p + Vector((sv_s, 0.0, 0.0)), a4p + Vector((sv_s, 0.0, 3.2)), 0.06, 0.06, 6, M["galv"])
    add_w53_sign(ab, a4p + Z_UP * 2.55, Vector((0.0, -1.0, 0.0)), 2.8, 1.05, "a4_obersuhl", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses along Lindenstrasse & Kirchweg (ref_obersuhl.jpg right!)
    hero_fw_obs = [
        (44796.5, 33314.8, 14.0, 12.0, +106.9, 7.6, 4.8, M["oak_dk"],  M["white"]),
        (44719.9, 33355.5, 15.3,  6.1, -128.1, 8.8, 3.8, M["oak_red"], M["cream"]),
        (44759.9, 33374.5, 21.0,  7.1,  -79.5, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (44790.2, 33359.3, 10.6,  8.4, -165.9, 7.8, 3.8, M["oak_red"], M["white"]),
        (44728.1, 33370.4, 12.0, 11.6, +173.5, 7.8, 3.8, M["oak_dk"],  M["cream"]),
        (44805.9, 33324.4, 21.0, 12.0, -163.7, 7.6, 3.8, M["oak_red"], M["ochre"]),
        (44786.5, 33275.0, 21.0, 12.0,  -65.9, 9.2, 3.9, M["oak_dk"],  M["white"]),
        (44776.3, 33388.2, 14.8, 12.0, +100.7, 8.6, 3.8, M["oak_red"], M["cream"]),
        (44706.5, 33360.3, 21.0,  7.9, +104.3, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (44721.6, 33281.9, 21.0, 12.0, -160.1, 7.8, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_obs:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Obersuhl homes inside tight mask [44580..44905, 33180..33455]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (44580.0 <= bcx <= 44905.0 and 33180.0 <= bcz <= 33455.0):
            continue
        if math.hypot(bcx - OCX, bcz - OCZ) < 24.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_obs):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.5:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[OBS] Built 1:1 Rose-Buntsandstein Ev. Kirche Obersuhl + A 4 sign + 10 Fachwerk + {built} rich homes", flush=True)
    return export_w53_glb(ab, mats, "Wildeck_Obersuhl_Kirche", "wildeck_obersuhl_kirche")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave53_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_monte_kali.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wintershall.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_philippsthal.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_obersuhl.json"))

    results = {}
    results["heringen_monte_kali_salt_peak"]      = build_monte_kali(scene["monte_kali"], tg1)
    results["heringen_werk_wintershall_altstadt"] = build_wintershall(scene["wintershall"], tg2)
    results["philippsthal_schloss_klosterkirche"] = build_philippsthal(scene["philippsthal"], tg3)
    results["wildeck_obersuhl_kirche"]            = build_obersuhl(scene["obersuhl"], tg4)

    print("\n=== WAVE 53 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

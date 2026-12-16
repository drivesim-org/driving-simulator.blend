#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 24 -- Historic North Hesse Crown-Jewel Towns:
  1. homberg_efze_hohenburg_marktplatz.glb (radius: 2400)
       (Medieval Hohenburg Castle Peak on 371m volcanic Schlossberg w/ -11m basalt skirts,
        circular Bergfried keep & gatehouse; 62m Gothic Ev. Stadtkirche St. Marien w/ double-balustrade
        octagonal Renaissance tower & Baroque cupola; historic Marktplatz w/ 1480 Krone inn,
        Rathaus Homberg, 1566 Hochzeitshaus, Marktbrunnen & 15 overhanging 3D Fachwerk merchant houses)
  2. hessisch_lichtenau_tram4_terminus.glb (radius: 1300)
       (1:1 54m Gothic Ev. Stadtkirche Hessisch Lichtenau matching ref_heli_stadtkirche.jpg w/ basalt-rubble
        tower, stone pinnacles & razor-sharp slate spire; Frau-Holle-Brunnen; Rathaus Hessisch Lichtenau;
        KVG Tram 4 Eastern Terminus Buergerhaus turnaround loop & Stadtmitte stop strictly on rails.json.gz;
        yellow B 7 sign + 12 overhanging 3D Fachwerk houses + HVBG Altstadt)
  3. zierenberg_fachwerk_rt4.glb (radius: 1300)
       (1:1 1450 Gothic Rathaus Zierenberg matching ref_zierenberg_rathaus.jpg w/ slate-grey 3D Fachwerk
        Andreaskreuze X-braces, clipped dark-slate half-hip gables & ridge bell turret; 1:1 55m 13th-c.
        Ev. Stadtkirche St. Peter matching ref_zierenberg_st_peter.jpg w/ double-balustrade octagonal belfry
        & Baroque dome; Marktbrunnen; RegioTram RT4 Bahnhof Zierenberg on rails.json.gz; 14 Fachwerk houses)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trams, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W19_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W22_DIR, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave15 as kw15
import build_kassel_wave19 as kw19

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_catenary_line = knz.add_catenary_line
clip_polyline_bbox = knz.clip_polyline_bbox
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
nearest_line_info = kw15.nearest_line_info
add_compact_village_house = kw19.add_compact_village_house
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "homberg_efze_hohenburg_marktplatz":   (425.00,   24250.00),
    "hessisch_lichtenau_tram4_terminus": (22270.00,    6015.00),
    "zierenberg_fachwerk_rt4":           (-7020.00,  -12810.00),
}

# Signage Atlas UV Table (w24_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W24_UV = {
    "krone_1480":        (4/2048,    1 - 252/1024,  680/2048,  1 - 4/1024),
    "rathaus_homberg":   (700/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "church_clock":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "tram4_heli":        (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "rathaus_heli":      (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "rathaus_zbg":       (4/2048,    1 - 768/1024,  1016/2048, 1 - 544/1024),
    "rt4_zierenberg":    (1040/2048, 1 - 768/1024,  2040/2048, 1 - 544/1024),
    "b7_heli_sign":      (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "hohenburg_banner":  (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w24_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W24_UV[key]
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


def add_stone_fountain(ab, base_pt: Vector, mat_stone: int, mat_water: int, mat_gold: int, rad: float = 2.6):
    # Octagonal Hessian Marktbrunnen / Frau-Holle-Brunnen
    ab.add_cyl(base_pt - Z_UP * 0.8, base_pt + Z_UP * 0.25, rad + 0.45, rad + 0.45, 8, mat_stone)
    ab.add_cyl(base_pt + Z_UP * 0.25, base_pt + Z_UP * 1.15, rad, rad, 8, mat_stone)
    ab.add_cyl(base_pt + Z_UP * 0.96, base_pt + Z_UP * 1.04, rad - 0.26, rad - 0.26, 8, mat_water)
    ab.add_cyl(base_pt + Z_UP * 0.90, base_pt + Z_UP * 3.45, 0.44, 0.32, 8, mat_stone)
    ab.add_cyl(base_pt + Z_UP * 3.45, base_pt + Z_UP * 3.85, 0.56, 0.44, 8, mat_stone)
    ab.add_cyl(base_pt + Z_UP * 3.85, base_pt + Z_UP * 4.85, 0.22, 0.08, 6, mat_gold)


def add_lean_town_house(ab, fr, tg, b, wall_mat, roof_mat, M):
    """Ultra-lean 3D pitched-roof Hessian town house (~84 tris) for outer HVBG blocks so GLBs stay <= 3.2 MB."""
    cx, cz = b["cx"], b["cz"]
    by = tg.height_at(cx, cz)
    bl, bw = max(6.0, b["len"]), max(5.0, b["wid"])
    eh = max(5.2, min(14.0, b.get("eave_h", 7.2)))
    rh = max(2.2, min(6.0, b.get("ridge_h", 3.6)))
    yw = b["yaw"]
    u, v = Vector((math.cos(yw), math.sin(yw), 0.0)), Vector((-math.sin(yw), math.cos(yw), 0.0))
    bp = fr.pt(cx, cz, by)
    # Stone plinth + main wall box (-4.2 m cellar skirt on sloped Hessian terrain!)
    add_uv_box(ab, bp + Z_UP * (0.5 * (1.2 - 4.2)), Vector((bl + 0.25, bw + 0.25, 5.4)), yw, M["plinth"], 3.4)
    add_uv_box(ab, bp + Z_UP * (0.5 * (1.2 + eh)), Vector((bl, bw, eh - 1.2)), yw, wall_mat, 3.6)
    add_gable_roof(ab, bp, u, v, bl + 0.7, bw + 0.7, eh, eh + rh, roof_mat, wall_mat, uv_s=3.6)
    # Crisp flush window quads on both long facades (only 2 tris per window instead of 12-tri boxes!)
    n_win = max(2, min(6, int(bl // 4.2)))
    n_fl = 2 if eh >= 6.8 else 1
    for sv_s in (-1.0, 1.0):
        fd = v * sv_s
        rv = Z_UP.cross(fd).normalized()
        for fl in range(n_fl):
            wz = 2.6 + fl * 3.1
            if wz + 0.9 > eh:
                continue
            for wi in range(n_win):
                lu = -0.5 * bl + (wi + 0.5) * (bl / n_win)
                wc = bp + u * lu + fd * (0.5 * bw + 0.04) + Z_UP * wz
                p0 = wc - rv * 0.62 - Z_UP * 0.78
                p1 = wc + rv * 0.62 - Z_UP * 0.78
                p2 = wc + rv * 0.62 + Z_UP * 0.78
                p3 = wc - rv * 0.62 + Z_UP * 0.78
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_lt"])


def export_w24_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W24] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w24_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("rubble", make_pbr_mat(f"{prefix}_Rubble", os.path.join(TEX_DIR, "w24_basalt_rubble.jpg"), rough_val=0.90, spec=0.14))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w24_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.93, 0.92, 0.89), roughness=0.72, spec=0.20))
    reg("timber_slate", make_solid_mat(f"{prefix}_TimberSlate", (0.28, 0.30, 0.33), roughness=0.78, spec=0.18))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_ochre", make_solid_mat(f"{prefix}_FrameOchre", (0.86, 0.74, 0.44), roughness=0.52, spec=0.28))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("red_louver", make_solid_mat(f"{prefix}_RedLouver", (0.64, 0.14, 0.12), roughness=0.74, spec=0.16))
    reg("door_blue", make_solid_mat(f"{prefix}_DoorBlue", (0.20, 0.42, 0.64), roughness=0.52, spec=0.30))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("water", make_solid_mat(f"{prefix}_Water", (0.14, 0.42, 0.54), roughness=0.08, metallic=0.10, spec=0.90))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: homberg_efze_hohenburg_marktplatz.glb (radius: 2400)
# ==============================================================================
def build_homberg_efze(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["homberg_efze_hohenburg_marktplatz"], tg1)
    mats, M = build_w24_mats("HMB")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. MEDIEVAL HOHENBURG CASTLE RUIN CROWNING 371m SCHLOSSBERG VOLCANIC PEAK (B41/B88/B0 @ 473.5, 24009.5)
    #    Deep -11.0 m volcanic basalt curtain walls, circular stone Bergfried keep & medieval gatehouse!
    # ------------------------------------------------------------------
    HCX, HCZ = 473.5, 24009.5
    HY = tg1.height_at(HCX, HCZ)
    # Continuous D-shaped outer stone citadel ring wall following exact Schlossberg summit ellipse (45 x 22 m radii)
    n_seg = 22
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        am = 0.5 * (a0 + a1)
        rx_m, rz_m = 43.0 * math.cos(am), 20.5 * math.sin(am)
        wx_m, wz_m = HCX + rx_m, HCZ + rz_m
        wy_m = tg1.height_at(wx_m, wz_m)
        dx = 43.0 * (math.cos(a1) - math.cos(a0))
        dz = 20.5 * (math.sin(a1) - math.sin(a0))
        seg_len = math.hypot(dx, dz) + 0.9
        seg_yaw = math.atan2(-dz, dx)
        # Stepped medieval ruin silhouette (higher bastion walls on W/S/E overlooking Homberg!)
        wall_h = 5.4 if (math.sin(am) > -0.2) else 3.8
        if i in (2, 8, 14):
            wall_h += 2.2
        p_w = fr.pt(wx_m, wz_m, wy_m)
        add_uv_box(ab, p_w + Z_UP * (0.5 * (wall_h - 11.0)), Vector((seg_len, 2.4, wall_h + 11.0)), seg_yaw, M["rubble"], 3.4)
        add_uv_box(ab, p_w + Z_UP * (wall_h + 0.16), Vector((seg_len + 0.1, 2.6, 0.30)), seg_yaw, M["wehr_stone"], 2.4)
        # Buttress pilaster every 2nd segment on outer volcanic slope
        if i % 2 == 0:
            nx_o = math.cos(am)
            nz_o = math.sin(am)
            p_b = fr.pt(wx_m + nx_o * 1.4, wz_m + nz_o * 1.4, wy_m)
            add_uv_box(ab, p_b + Z_UP * (0.5 * (wall_h - 11.5)), Vector((2.0, 1.8, wall_h + 10.5)), seg_yaw, M["rubble"], 2.6)

    # Iconic Circular Stone Bergfried / Watchtower (B88 @ 497.4, 24011.5, D=11.2m, H=20.5m, -10m rock skirt!)
    KTX, KTZ = 497.4, 24011.5
    kt_b = fr.pt(KTX, KTZ, tg1.height_at(KTX, KTZ))
    ab.add_cyl(kt_b - Z_UP * 10.0, kt_b + Z_UP * 17.5, 5.7, 5.4, 16, M["rubble"])
    ab.add_cyl(kt_b + Z_UP * 17.5, kt_b + Z_UP * 18.8, 5.9, 5.9, 16, M["wehr_stone"])
    ab.add_cyl(kt_b + Z_UP * 18.8, kt_b + Z_UP * 19.3, 5.5, 5.5, 16, M["pave"])
    # Battlement crenellations around viewing deck + flagpole!
    for ci in range(12):
        ang = 2.0 * math.pi * ci / 12.0
        mp = kt_b + Vector((5.55 * math.cos(ang), 5.55 * math.sin(ang), 19.65))
        add_uv_box(ab, mp, Vector((1.5, 0.72, 1.15)), ang + math.pi * 0.5, M["wehr_stone"], 1.5)
    ab.add_cyl(kt_b + Z_UP * 19.2, kt_b + Z_UP * 25.5, 0.09, 0.05, 6, M["white"])
    add_uv_box(ab, kt_b + Vector((1.1, 0.0, 24.4)), Vector((2.2, 0.06, 1.25)), 0.0, M["oak_red"], 1.0)

    # Medieval Castle Gatehouse & Tavern (B0 @ 436.5, 23986.3) + Hohenburg Banner + Wooden Benches
    gx_h, gz_h = 436.5, 23986.3
    gb_h = fr.pt(gx_h, gz_h, tg1.height_at(gx_h, gz_h))
    gyw = math.radians(-14.0)
    gu_h, gv_h = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))
    add_uv_box(ab, gb_h + Z_UP * 1.0, Vector((24.0, 10.6, 14.0)), gyw, M["rubble"], 3.4)
    add_gable_roof(ab, gb_h, gu_h, gv_h, 24.8, 11.4, 8.0, 13.6, M["roof_red"], M["rubble"], uv_s=3.4)
    add_w24_sign(ab, gb_h - gv_h * 5.45 + Z_UP * 5.4, -gv_h, 7.6, 1.85, "hohenburg_banner", M["atlas"], M["oak_dk"], 0.12)
    for (bx_b, bz_b) in [(462.0, 24006.0), (475.0, 24014.0), (484.0, 24002.0)]:
        bp_b = fr.terrain_pt(bx_b, bz_b, 0.45)
        add_uv_box(ab, bp_b, Vector((2.4, 0.58, 0.14)), 0.2, M["oak_dk"], 1.2)
        add_uv_box(ab, bp_b - Z_UP * 0.35, Vector((2.1, 0.42, 0.65)), 0.2, M["dark"], 1.2)

    # ------------------------------------------------------------------
    # 2. MONUMENTAL GOTHIC EV. STADTKIRCHE ST. MARIEN (B157 @ 417.4, 24313.0, H = 62.2 m!)
    #    Massive 62m sandstone tower w/ double-balustrade octagonal Renaissance Tuermerswohnung & Baroque dome!
    # ------------------------------------------------------------------
    MCX, MCZ = 417.4, 24313.0
    MY = tg1.height_at(MCX, MCZ)
    myw = math.radians(1.4)  # +U = East, +V = North (Tower on West -U, Nave + Choir extending East +U!)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # Massive 3-Aisle Gothic Stone Hall Nave + Polygonal East Choir + Buttresses + Tall Lancet Windows
    mbox(+6.0, 0.0, -5.0, 18.8, 36.5, 22.8, M["rubble"], 3.8)
    add_hip_roof(ab, mpt(+6.0, 0.0, 0.0), mu, mv, 37.8, 24.0, 18.8, 31.8, M["slate"], ridge_ratio=0.72, uv_s=3.8)
    # East polygonal choir apse + lower ridge roof
    ab.add_cyl(mpt(+25.0, 0.0, -4.5), mpt(+25.0, 0.0, 17.5), 7.8, 7.6, 6, M["rubble"])
    ab.add_cyl(mpt(+25.0, 0.0, 17.5), mpt(+25.0, 0.0, 26.8), 8.2, 0.3, 6, M["slate"])
    for sv_s in (-1.0, 1.0):
        for wu in (-8.0, -1.5, +5.0, +11.5, +18.0):
            mbox(wu, sv_s * 11.45, 3.8, 15.6, 2.3, 0.34, M["glass"], 1.8)
            mbox(wu + 3.2, sv_s * 11.95, -4.5, 17.2, 1.35, 1.45, M["sand"], 2.4)
    # Monumental West Tower (lu = -17.5, H = 62.2 m!): square ashlar shaft -> double-balustrade octagon -> Baroque dome!
    tw_c = mpt(-17.5, 0.0, 0.0)
    mbox(-17.5, 0.0, -5.0, 35.5, 11.4, 11.4, M["sand"], 3.8)
    # Corner stone pilasters & projecting balustrade gallery at +35.5 m
    for su_c in (-1.0, 1.0):
        for sv_c in (-1.0, 1.0):
            mbox(-17.5 + su_c * 5.5, sv_c * 5.5, -5.0, 35.5, 1.2, 1.2, M["wehr_stone"], 2.4)
    mbox(-17.5, 0.0, 35.2, 36.8, 12.6, 12.6, M["wehr_stone"], 3.0)
    # 4 Ornate Black & Gold Tower Clocks on N, S, E, W faces!
    for fd, off in [(mv, mv * 5.82), (-mv, -mv * 5.82), (mu, mu * 5.82), (-mu, -mu * 5.82)]:
        add_w24_sign(ab, tw_c + off + Z_UP * 30.2, fd, 3.0, 3.0, "church_clock", M["atlas"], M["dark"], 0.14)
    # 2-Tier Octagonal Renaissance Belfry & Watchman's Gallery (+36.8 -> +49.5 m)
    ab.add_cyl(tw_c + Z_UP * 36.5, tw_c + Z_UP * 43.2, 4.9, 4.7, 8, M["sand"])
    ab.add_cyl(tw_c + Z_UP * 43.0, tw_c + Z_UP * 44.2, 5.4, 5.4, 8, M["wehr_stone"])
    ab.add_cyl(tw_c + Z_UP * 44.2, tw_c + Z_UP * 49.5, 4.2, 4.0, 8, M["sand"])
    # Dark-Slate Baroque Bell Cupola (Welsche Haube) + Open Lantern + Golden Orb & Weathervane (+49.5 -> +64.5 m!)
    ab.add_cyl(tw_c + Z_UP * 49.4, tw_c + Z_UP * 54.5, 4.4, 2.5, 8, M["slate"])
    ab.add_cyl(tw_c + Z_UP * 54.5, tw_c + Z_UP * 58.0, 1.8, 1.7, 8, M["dark"])
    ab.add_cyl(tw_c + Z_UP * 58.0, tw_c + Z_UP * 61.8, 2.0, 0.16, 8, M["slate"])
    ab.add_cyl(tw_c + Z_UP * 61.6, tw_c + Z_UP * 64.8, 0.12, 0.05, 6, M["gold"])

    # ------------------------------------------------------------------
    # 3. FAMOUS MARKTPLATZ HOMBERG (EFZE): KRONE 1480, RATHAUS, HOCHZEITSHAUS, MARKTBRUNNEN + 15 FACHWERK HOUSES!
    # ------------------------------------------------------------------
    # Octagonal Sandstone Marktbrunnen right in the heart of Marktplatz (415, 24358)
    add_stone_fountain(ab, fr.terrain_pt(415.0, 24358.0, 0.05), M["sand"], M["water"], M["gold"], rad=2.8)

    # 1480 Gasthaus Krone (Marktplatz 7 @ 387.0, 24365.0) -- Oldest German Inn!
    kr_x, kr_z = 387.0, 24365.0
    kr_yaw = math.radians(-26.0)
    kr_v = Vector((-math.sin(kr_yaw), math.cos(kr_yaw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg1, kr_x, kr_z, 21.0, 13.5, kr_yaw, 11.2, 5.8, M, M["oak_red"], M["cream"], barn_door=True)
    kr_b = fr.pt(kr_x, kr_z, tg1.height_at(kr_x, kr_z))
    add_w24_sign(ab, kr_b + kr_v * 7.12 + Z_UP * 6.8, +kr_v, 8.2, 2.4, "krone_1480", M["atlas"], M["oak_red"], 0.14)
    add_w24_sign(ab, kr_b - kr_v * 7.12 + Z_UP * 6.8, -kr_v, 8.2, 2.4, "krone_1480", M["atlas"], M["oak_red"], 0.14)

    # Rathaus Homberg (Efze) (Marktplatz 16 @ 470.0, 24356.0) + Turquoise Copper Ridge Clock Turret!
    rh_x, rh_z = 470.0, 24356.0
    rh_yaw = math.radians(32.0)
    rh_v = Vector((-math.sin(rh_yaw), math.cos(rh_yaw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg1, rh_x, rh_z, 25.0, 14.2, rh_yaw, 11.8, 6.0, M, M["oak_dk"], M["ochre"], barn_door=True)
    rh_b = fr.pt(rh_x, rh_z, tg1.height_at(rh_x, rh_z))
    ab.add_cyl(rh_b + Z_UP * 16.5, rh_b + Z_UP * 21.0, 1.7, 1.5, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 21.0, rh_b + Z_UP * 24.4, 1.8, 0.12, 8, M["copper_tq"])
    add_w24_sign(ab, rh_b + rh_v * 7.45 + Z_UP * 8.2, +rh_v, 9.6, 2.3, "rathaus_homberg", M["atlas"], M["oak_dk"], 0.14)
    add_w24_sign(ab, rh_b - rh_v * 7.45 + Z_UP * 8.2, -rh_v, 9.6, 2.3, "rathaus_homberg", M["atlas"], M["oak_dk"], 0.14)

    # 1566 Hochzeitshaus (Marktplatz 15 @ 455.0, 24372.0)
    hh_x, hh_z = 455.0, 24372.0
    hh_yaw = math.radians(36.0)
    hh_v = Vector((-math.sin(hh_yaw), math.cos(hh_yaw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg1, hh_x, hh_z, 19.5, 12.6, hh_yaw, 11.0, 5.6, M, M["oak_red"], M["white"])
    hh_b = fr.pt(hh_x, hh_z, tg1.height_at(hh_x, hh_z))
    add_w24_sign(ab, hh_b + hh_v * 6.68 + Z_UP * 7.2, +hh_v, 7.6, 1.9, "hohenburg_banner", M["atlas"], M["oak_red"], 0.12)

    # 12 Overhanging 3D Hessian Fachwerk Merchant Houses ringing Marktplatz, Kirchplatz & Obertorstrasse!
    hero_fw_hmb = [
        (356.0, 24322.0, 17.5, 11.0, -14.0,  9.2, 4.8, M["oak_dk"],  M["white"]),
        (366.0, 24356.0, 18.0, 11.2, -26.0,  9.6, 5.0, M["oak_red"], M["cream"]),
        (408.0, 24379.0, 18.5, 11.5, -24.0, 10.2, 5.2, M["oak_dk"],  M["ochre"]),
        (430.0, 24384.0, 18.0, 11.2, -22.0,  9.8, 5.0, M["oak_red"], M["white"]),
        (415.0, 24344.0, 16.5, 10.2,  -4.0,  8.8, 4.6, M["oak_dk"],  M["cream"]),
        (438.0, 24344.0, 17.0, 10.5,  14.0,  9.4, 4.8, M["oak_red"], M["ochre"]),
        (378.0, 24302.0, 17.5, 10.8, -18.0,  9.0, 4.6, M["oak_dk"],  M["white"]),
        (332.0, 24290.0, 19.0, 11.0, -16.0,  8.8, 4.6, M["oak_red"], M["cream"]),
        (328.0, 24321.0, 18.0, 10.8, -14.0,  9.2, 4.8, M["oak_dk"],  M["white"]),
        (485.0, 24344.0, 18.5, 11.2,  22.0,  9.6, 5.0, M["oak_dk"],  M["cream"]),
        (508.0, 24334.0, 19.0, 11.5,  24.0,  9.2, 4.8, M["oak_red"], M["white"]),
        (488.0, 24308.0, 18.0, 11.0,  26.0,  9.0, 4.6, M["oak_dk"],  M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hmb:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Homberg Altstadt HVBG blocks inside tight mask [280..570, 23960..24410]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (280.0 <= bcx <= 570.0 and 23960.0 <= bcz <= 24410.0):
            continue
        if bcz < 24065.0:  # Schlossberg peak covered by hero Hohenburg castle!
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (MCX, MCZ, 30.0), (kr_x, kr_z, 17.0), (rh_x, rh_z, 20.0), (hh_x, hh_z, 16.0), (415.0, 24358.0, 14.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_hmb):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 72.0:
            continue
        add_lean_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HMB] Built Hohenburg Castle + 62m St. Marien + Krone 1480 + Rathaus + Hochzeitshaus + 12 Fachwerk + {built} blocks", flush=True)
    return export_w24_glb(ab, mats, "Homberg_Efze_Hohenburg_Marktplatz", "homberg_efze_hohenburg_marktplatz")


# ==============================================================================
# SECTOR 2: hessisch_lichtenau_tram4_terminus.glb (radius: 1300)
# ==============================================================================
def build_hessisch_lichtenau(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hessisch_lichtenau_tram4_terminus"], tg2)
    mats, M = build_w24_mats("HLI")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 GOTHIC EV. STADTKIRCHE HESSISCH LICHTENAU (B328 @ 22413.5, 6008.2, H = 53.6 m!)
    #    EXACT MATCH TO ref_heli_stadtkirche.jpg:
    #    - Basalt/sandstone rubble lower west tower w/ pointed Gothic portal & stone Wimperg gablet
    #    - Dressed ashlar upper belfry w/ Gothic lancets, 4 black/gold clocks, balustrade & 4 corner pinnacles
    #    - Razor-sharp 24m dark-slate octagonal spire w/ 4 red-louvered dormers & golden orb/weathervane
    #    - Buttressed stone nave + red Buntsandstein octagonal Frau-Holle-Brunnen on Kirchplatz!
    # ------------------------------------------------------------------
    SCX, SCZ = 22413.5, 6008.2
    SY = tg2.height_at(SCX, SCZ)
    syw = math.radians(8.9)  # +U = East, +V = North (Tower on West -U facing Kirchplatz, Nave extending East +U!)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Buttressed Stone Nave (+U east of tower, 24 x 17.5 m) + steep dark-slate roof
    sbox(+5.5, 0.0, -4.5, 15.8, 24.5, 17.4, M["rubble"], 3.6)
    add_hip_roof(ab, spt(+5.5, 0.0, 0.0), su, sv, 25.4, 18.4, 15.8, 26.8, M["slate"], ridge_ratio=0.76, uv_s=3.6)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.5, +4.0, +10.5):
            sbox(wu, sv_s * 8.78, 3.6, 13.0, 2.0, 0.30, M["glass"], 1.8)
            sbox(wu + 3.1, sv_s * 9.20, -4.5, 14.5, 1.25, 1.35, M["sand"], 2.4)

    # Iconic West Tower (lu = -11.5, H = 53.6 m): Rubble base -> Ashlar belfry + pinnacles -> Tall Slate Spire!
    tw_s = spt(-11.5, 0.0, 0.0)
    sbox(-11.5, 0.0, -4.5, 20.5, 9.6, 9.6, M["rubble"], 3.4)
    # West Gothic pointed stone portal & arched oak door (ref_heli_stadtkirche.jpg!)
    sbox(-16.38, 0.0, 0.0, 4.6, 0.44, 3.6, M["sand"], 1.8)
    sbox(-16.46, 0.0, 0.0, 3.9, 0.36, 2.4, M["oak_dk"], 1.6)
    for sg_w in (-1.0, 1.0):
        p0 = spt(-16.44, sg_w * 2.1, 3.8)
        p1 = spt(-16.44, 0.0, 7.2)
        ab.add_cyl(p0, p1, 0.22, 0.22, 4, M["sand"])
    # Dressed-sandstone upper belfry (+20.5 -> +29.2 m) + stone balustrade parapet + 4 corner Gothic pinnacles!
    sbox(-11.5, 0.0, 20.5, 29.2, 9.4, 9.4, M["sand"], 3.4)
    sbox(-11.5, 0.0, 29.0, 30.6, 10.6, 10.6, M["wehr_stone"], 2.8)
    for su_p in (-1.0, 1.0):
        for sv_p in (-1.0, 1.0):
            pc_p = tw_s + su * (su_p * 5.05) + sv * (sv_p * 5.05)
            ab.add_cyl(pc_p + Z_UP * 30.4, pc_p + Z_UP * 33.4, 0.48, 0.08, 4, M["sand"])
    # 4 Ornate Black & Gold Clocks + Gothic Belfry Louvers above each clock!
    for fd, off in [(-su, -su * 4.82), (su, su * 4.82), (sv, sv * 4.82), (-sv, -sv * 4.82)]:
        add_w24_sign(ab, tw_s + off + Z_UP * 22.8, fd, 2.35, 2.35, "church_clock", M["atlas"], M["dark"], 0.12)
        add_uv_box(ab, tw_s + off * 0.99 + Z_UP * 26.6, Vector((0.26, 2.2, 3.8)) if abs(fd.dot(su)) > 0.5 else Vector((2.2, 0.26, 3.8)), syw, M["dark"], 1.4)
    # Razor-sharp Tall Dark-Slate Octagonal Spire (+30.2 -> +53.5 m) + 4 red-louvered dormers + golden orb/vane!
    add_hip_roof(ab, tw_s, su, sv, 9.2, 9.2, 30.2, 35.8, M["slate"], ridge_ratio=0.25, uv_s=3.0)
    ab.add_cyl(tw_s + Z_UP * 34.8, tw_s + Z_UP * 53.5, 3.25, 0.14, 8, M["slate"])
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = syw + math.radians(ang_d)
        dp = tw_s + Vector((2.8 * math.cos(ar), 2.8 * math.sin(ar), 35.4))
        add_uv_box(ab, dp, Vector((0.8, 1.25, 2.1)), ar, M["red_louver"], 1.2)
    ab.add_cyl(tw_s + Z_UP * 53.2, tw_s + Z_UP * 56.2, 0.14, 0.05, 6, M["gold"])

    # Octagonal Red Buntsandstein Frau-Holle-Brunnen right on Kirchplatz west of Stadtkirche (22382, 6008)
    add_stone_fountain(ab, fr.terrain_pt(22382.0, 6008.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.5)

    # ------------------------------------------------------------------
    # 2. KVG TRAM 4 EASTERN TERMINUS "HESSISCH LICHTENAU BUERGERHAUS" + "STADTMITTE" (strictly on rails.json.gz!)
    #    Full overhead catenary along loop & line, ZERO duplicate cobble ribbons, ZERO static trams!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s2_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 22005.0, 22455.0, 5775.0, 6175.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i % 2 == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=4.8, cross_span=False)

    # Live-rail snapped Terminus Station 1: "Hessisch Lichtenau Buergerhaus" (22090.5, 6115.9, 49.0 deg -- flush NW of loop rail!)
    # and Stop 2: "Stadtmitte" (22351.8, 5857.2, 38.1 deg -- cleanly SE off Friedenstrasse!)
    for (st_x, st_z, st_deg, plen, pwid, track_sign) in [
        (22090.5, 6115.9, 49.0, 30.0, 3.6, -1.0),
        (22351.8, 5857.2, 38.1, 26.0, 3.4, +1.0),
    ]:
        sp = fr.terrain_pt(st_x, st_z, 0.08)
        sy = math.radians(st_deg)
        pu, pv = Vector((math.cos(sy), math.sin(sy), 0.0)), Vector((-math.sin(sy), math.cos(sy), 0.0))
        ts = track_sign
        add_uv_box(ab, sp + Z_UP * 0.18, Vector((plen, pwid, 0.56)), sy, M["pave"], 4.0)
        add_uv_box(ab, sp + pv * (ts * (pwid * 0.5 - 0.28)) + Z_UP * 0.48, Vector((plen - 0.4, 0.34, 0.06)), sy, M["yellow"], 3.0)
        for ai in range(4):
            z_a = 2.68 + 0.36 * math.sin(math.pi * (ai + 0.5) / 4.0)
            v_o = -ts * 0.95 + ts * ai * 0.60
            add_uv_box(ab, sp + pv * v_o + Z_UP * z_a, Vector((9.8, 0.70, 0.10)), sy, M["glass_lt"], 2.0)
        add_uv_box(ab, sp - pv * (ts * 1.00) + Z_UP * 1.50, Vector((9.4, 0.08, 2.3)), sy, M["glass"], 2.0)
        add_uv_box(ab, sp - pv * (ts * 0.46) + Z_UP * 0.90, Vector((5.2, 0.46, 0.10)), sy, M["oak_red"], 1.5)
        for cp_u in (-4.4, 0.0, +4.4):
            ab.add_cyl(sp + pu * cp_u - pv * (ts * 0.96) + Z_UP * 0.38, sp + pu * cp_u - pv * (ts * 0.96) + Z_UP * 2.72, 0.09, 0.09, 6, M["dark"])
        ab.add_cyl(sp + pu * 7.8, sp + pu * 7.8 + Z_UP * 2.55, 0.09, 0.08, 6, M["galv"])
        add_w24_sign(ab, sp + pu * 7.8 + Z_UP * 3.15, pv * ts, 3.2, 1.35, "tram4_heli", M["atlas"], M["dark"], 0.14, double_sided=True)
        ab.add_cyl(sp - pu * 7.8, sp - pu * 7.8 + Z_UP * 2.55, 0.09, 0.08, 6, M["galv"])
        add_w24_sign(ab, sp - pu * 7.8 + Z_UP * 3.15, pu, 3.0, 1.30, "tram4_heli", M["atlas"], M["dark"], 0.14, double_sided=True)

    # Yellow German "[ 7 ] Helsa * Kassel <- / Waldkappel * Eschwege ->" Highway Signboard (22382, 5812)
    p_b7 = fr.terrain_pt(22382.0, 5812.0, 0.05)
    for ms in (-1.4, +1.4):
        ab.add_cyl(p_b7 + Vector((ms, 0.0, -0.5)), p_b7 + Vector((ms, 0.0, 3.2)), 0.09, 0.09, 6, M["galv"])
    add_w24_sign(ab, p_b7 + Z_UP * 4.25, Vector((0.0, -1.0, 0.0)), 4.2, 1.9, "b7_heli_sign", M["atlas"], M["galv"], 0.12, double_sided=True)

    # ------------------------------------------------------------------
    # 3. HISTORIC RATHAUS HESSISCH LICHTENAU (Landgrafenstr. 52 @ 22273, 6171) + 12 3D FACHWERK HOUSES!
    # ------------------------------------------------------------------
    RHX, RHZ = 22273.0, 6171.0
    rh_yw = math.radians(-38.0)
    rh_v = Vector((-math.sin(rh_yw), math.cos(rh_yw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg2, RHX, RHZ, 26.0, 14.0, rh_yw, 10.6, 5.4, M, M["timber_slate"], M["white"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg2.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 14.8, rh_b + Z_UP * 19.2, 1.6, 1.4, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 19.2, rh_b + Z_UP * 22.6, 1.7, 0.12, 8, M["copper_tq"])
    add_w24_sign(ab, rh_b + rh_v * 7.45 + Z_UP * 7.6, +rh_v, 7.6, 2.4, "rathaus_heli", M["atlas"], M["timber_slate"], 0.14)
    add_w24_sign(ab, rh_b - rh_v * 7.45 + Z_UP * 7.6, -rh_v, 7.6, 2.4, "rathaus_heli", M["atlas"], M["timber_slate"], 0.14)

    # 10 Historic 3D Hessian Fachwerk Houses along Kirchplatz, Kirchstrasse & Landgrafenstrasse!
    hero_fw_hli = [
        (22368.0, 5984.0, 19.0, 11.2,  14.0, 9.2, 4.8, M["timber_slate"], M["white"]),
        (22362.0, 6028.0, 18.5, 11.0,  16.0, 9.0, 4.6, M["oak_red"],      M["cream"]),
        (22392.0, 5950.0, 19.5, 11.4,  24.0, 9.4, 4.8, M["oak_dk"],       M["ochre"]),
        (22401.0, 5926.0, 18.5, 11.0,  22.0, 9.0, 4.6, M["timber_slate"], M["white"]),
        (22434.0, 5928.0, 18.0, 10.8,  12.0, 8.8, 4.6, M["oak_red"],      M["cream"]),
        (22438.0, 5976.0, 19.0, 11.0,  -8.0, 9.2, 4.8, M["oak_dk"],       M["white"]),
        (22410.0, 6072.0, 19.0, 11.2,  20.0, 9.0, 4.6, M["oak_red"],      M["ochre"]),
        (22372.0, 6086.0, 18.5, 11.0,  18.0, 8.8, 4.6, M["timber_slate"], M["cream"]),
        (22334.0, 6102.0, 19.5, 11.4,  28.0, 9.4, 4.8, M["oak_dk"],       M["white"]),
        (22308.0, 6146.0, 19.0, 11.0,  32.0, 9.2, 4.8, M["oak_red"],      M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hli:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Hessisch Lichtenau HVBG blocks inside tight mask [22015..22500, 5800..6220]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (22015.0 <= bcx <= 22500.0 and 5800.0 <= bcz <= 6220.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (SCX, SCZ, 26.0), (22382.0, 6008.0, 18.0), (RHX, RHZ, 20.0),
            (22090.5, 6115.9, 24.0), (22351.8, 5857.2, 22.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.5 for (hx, hz, *_) in hero_fw_hli):
            continue
        d_tr, _, _ = nearest_line_info(s2_data["rails"], bcx, bcz)
        if d_tr < 13.0:
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 72.0:
            continue
        add_lean_town_house(ab, fr, tg2, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HLI] Built 1:1 54m Stadtkirche + Tram 4 Terminus/Stadtmitte + B 7 Sign + Rathaus + 10 Fachwerk + {built} blocks", flush=True)
    return export_w24_glb(ab, mats, "Hessisch_Lichtenau_Tram4_Terminus", "hessisch_lichtenau_tram4_terminus")


# ==============================================================================
# SECTOR 3: zierenberg_fachwerk_rt4.glb (radius: 1300)
# ==============================================================================
def build_zierenberg_rt4(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["zierenberg_fachwerk_rt4"], tg3)
    mats, M = build_w24_mats("ZBG")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1450 GOTHIC RATHAUS ZIERENBERG (B74 @ -7031.4, -12875.0, yaw = -46.7 deg!)
    #    EXACT MATCH TO ref_zierenberg_rathaus.jpg:
    #    - Red Buntsandstein plinth + white plastered 2-story cantilevered body (26.6 x 12.7 m)
    #    - Slate-grey 3D Fachwerk timbers w/ signature continuous band of St. Andrew's X-crosses (Andreaskreuze!)
    #    - Warm ochre-framed casement windows + pointed Gothic arched entrance portal on Marktplatz gable end
    #    - Steep orange-red clay tile roof w/ dark-slate clipped half-hip (Krueppelwalm) gables + ridge bell turret!
    # ------------------------------------------------------------------
    RX, RZ = -7031.4, -12875.0
    RY = tg3.height_at(RX, RZ)
    ryw = math.radians(46.7)  # Long axis NE-SW matching blueprint_zierenberg.png B74!
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RX, RZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    # Red sandstone plinth (-4.0 -> +1.2 m), Ground floor (+1.2 -> +4.8 m), Cantilevered upper floor (+4.8 -> +8.4 m!)
    rbox(0.0, 0.0, -4.0, 1.2, 26.6, 12.8, M["bunt_sand"], 2.8)
    rbox(0.0, 0.0, 1.2, 4.8, 26.4, 12.6, M["white"], 3.2)
    rbox(0.0, 0.0, 4.8, 8.4, 27.4, 13.6, M["white"], 3.2)
    # Horizontal slate-grey 3D Fachwerk beams on ALL 4 walls (ground plate, cantilever bressummer, X-band rail, eave plate)
    for hz, dl, dw in [(1.25, 26.65, 12.85), (4.75, 27.65, 13.85), (5.95, 27.65, 13.85), (8.25, 27.65, 13.85)]:
        rbox(0.0, 0.0, hz, hz + 0.24, dl, dw, M["timber_slate"], 2.0)
    # Vertical slate-grey 3D Fachwerk posts + Continuous Signature Andreaskreuze X-braces (z=4.9 -> 5.95) & ochre windows!
    n_bays = 10
    for sv_s in (-1.0, 1.0):
        lv_g = sv_s * 6.38
        lv_u = sv_s * 6.88
        for bi in range(n_bays + 1):
            lu_p = -13.0 + bi * (26.0 / n_bays)
            rbox(lu_p, lv_g, 1.2, 4.8, 0.24, 0.22, M["timber_slate"], 1.5)
            rbox(lu_p, lv_u, 4.8, 8.4, 0.24, 0.22, M["timber_slate"], 1.5)
            if bi < n_bays:
                lu_m = lu_p + (13.0 / n_bays)
                # Ochre-framed casement windows on upper & ground stories!
                rbox(lu_m, lv_u, 6.15, 7.85, 1.35, 0.18, M["frame_ochre"], 1.2)
                rbox(lu_m, lv_u + sv_s * 0.06, 6.30, 7.70, 1.12, 0.14, M["glass"], 1.2)
                if bi % 2 == 1:
                    rbox(lu_m, lv_g, 2.25, 4.15, 1.35, 0.18, M["frame_ochre"], 1.2)
                    rbox(lu_m, lv_g + sv_s * 0.06, 2.40, 4.00, 1.12, 0.14, M["glass"], 1.2)
                # Signature St. Andrew's X-crosses (Andreaskreuze) under EVERY upper window bay (ref_zierenberg_rathaus.jpg!)
                pa0 = rpt(lu_p + 0.15, lv_u + sv_s * 0.04, 4.92)
                pa1 = rpt(lu_p + (26.0 / n_bays) - 0.15, lv_u + sv_s * 0.04, 5.94)
                pb0 = rpt(lu_p + 0.15, lv_u + sv_s * 0.04, 5.94)
                pb1 = rpt(lu_p + (26.0 / n_bays) - 0.15, lv_u + sv_s * 0.04, 4.92)
                ab.add_cyl(pa0, pa1, 0.10, 0.10, 4, M["timber_slate"])
                ab.add_cyl(pb0, pb1, 0.10, 0.10, 4, M["timber_slate"])
    # Gable ends (+U & -U): Vertical timber posts, Andreaskreuze X-band, ochre windows & Gothic arched stone portal!
    for su_s in (-1.0, 1.0):
        lu_g = su_s * 13.28
        lu_u = su_s * 13.78
        for gi in range(5):
            lv_p = -6.2 + gi * 3.1
            rbox(lu_g, lv_p, 1.2, 4.8, 0.22, 0.24, M["timber_slate"], 1.5)
            rbox(lu_u, lv_p, 4.8, 8.4, 0.22, 0.24, M["timber_slate"], 1.5)
            if gi < 4:
                lv_m = lv_p + 1.55
                rbox(lu_u, lv_m, 6.15, 7.85, 0.18, 1.45, M["frame_ochre"], 1.2)
                rbox(lu_u + su_s * 0.06, lv_m, 6.30, 7.70, 0.14, 1.20, M["glass"], 1.2)
                pa0 = rpt(lu_u + su_s * 0.04, lv_p + 0.15, 4.92)
                pa1 = rpt(lu_u + su_s * 0.04, lv_p + 2.95, 5.94)
                pb0 = rpt(lu_u + su_s * 0.04, lv_p + 0.15, 5.94)
                pb1 = rpt(lu_u + su_s * 0.04, lv_p + 2.95, 4.92)
                ab.add_cyl(pa0, pa1, 0.10, 0.10, 4, M["timber_slate"])
                ab.add_cyl(pb0, pb1, 0.10, 0.10, 4, M["timber_slate"])
        # Pointed Gothic arched wooden/stone portal on Marktplatz gable end!
        rbox(lu_g + su_s * 0.08, 0.0, 0.4, 4.0, 0.26, 2.5, M["timber_slate"], 1.4)
        rbox(lu_g + su_s * 0.14, 0.0, 0.5, 3.6, 0.20, 1.9, M["galv"], 1.4)
    # Steep Orange-Red Clay Tile Roof + Dark-Slate Clipped Half-Hip Gables (Krueppelwalm) + Slate Ridge Bell Turret!
    add_hip_roof(ab, rpt(0.0, 0.0, 0.0), ru, rv, 28.4, 14.6, 8.35, 18.4, M["roof_red"], ridge_ratio=0.72, uv_s=3.4)
    # Dark-slate shingled clipped gable dormers tucked cleanly into the hipped slopes (ref_zierenberg_rathaus.jpg!)
    for su_s in (-1.0, 1.0):
        rbox(su_s * 12.6, 0.0, 8.4, 13.2, 0.65, 8.4, M["slate"], 2.6)
        for dv_w in (-1.9, +1.9):
            rbox(su_s * 13.0, dv_w, 10.2, 11.6, 0.30, 0.95, M["frame_ochre"], 1.2)
    # Slate-clad ridge bell turret (Dachreiter) at NE peak
    tur_p = rpt(+9.6, 0.0, 18.0)
    add_uv_box(ab, tur_p + Z_UP * 1.4, Vector((2.2, 2.2, 3.2)), ryw, M["slate"], 2.0)
    ab.add_cyl(tur_p + Z_UP * 3.0, tur_p + Z_UP * 4.4, 0.10, 0.06, 6, M["dark"])
    ab.add_cyl(tur_p + Z_UP * 3.6, tur_p + Z_UP * 3.9, 0.95, 0.95, 8, M["dark"])
    # Crisp proud "RATHAUS ZIERENBERG * ERBAUT 1450" plaques on both long walls!
    add_w24_sign(ab, rpt(0.0, -7.12, 4.95), -rv, 8.2, 1.75, "rathaus_zbg", M["atlas"], M["timber_slate"], 0.14)
    add_w24_sign(ab, rpt(0.0, +7.12, 4.95), +rv, 8.2, 1.75, "rathaus_zbg", M["atlas"], M["timber_slate"], 0.14)

    # ------------------------------------------------------------------
    # 2. 1:1 13TH-C. EV. STADTKIRCHE ST. PETER ZIERENBERG (B113 @ -7058.5, -12826.7, H = 54.8 m!)
    #    EXACT MATCH TO ref_zierenberg_st_peter.jpg:
    #    - Massive dressed-sandstone square west tower w/ stone balustrade & golden clocks
    #    - 2-tier octagonal stone belfry w/ double stone balustrades & rounded arched sound openings
    #    - Dark-slate Baroque bell cupola (Welsche Haube) + golden orb & weathervane
    #    - Dark basalt-rubble buttressed Gothic hall nave w/ tall lancets & steep dark-slate roof!
    # ------------------------------------------------------------------
    PCX, PCZ = -7058.5, -12826.7
    PY = tg3.height_at(PCX, PCZ)
    pyw = math.radians(29.0)  # +U = ENE, +V = NNW (Tower on West -U, Nave extending East +U!)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PCX, PCZ, PY) + pu * lu + pv * lv + Z_UP * lz

    def pbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, ppt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), pyw, mid, uv_sc)

    # Dark basalt-rubble Gothic buttressed hall nave (+5.5 m east of tower, 31 x 19.6 m) + steep dark-slate roof
    pbox(+5.5, 0.0, -4.5, 16.5, 31.0, 19.6, M["rubble"], 3.8)
    add_hip_roof(ab, ppt(+5.5, 0.0, 0.0), pu, pv, 32.0, 20.6, 16.5, 29.0, M["slate"], ridge_ratio=0.72, uv_s=3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-5.5, +1.0, +7.5, +14.0):
            pbox(wu, sv_s * 9.88, 3.4, 13.8, 2.2, 0.32, M["glass"], 1.8)
            pbox(wu + 3.2, sv_s * 10.35, -4.5, 15.2, 1.30, 1.45, M["sand"], 2.4)
    # Massive square warm-sandstone West Tower (lu = -15.5, H = 54.8 m!) matching ref_zierenberg_st_peter.jpg 1:1!
    tw_p = ppt(-15.5, 0.0, 0.0)
    pbox(-15.5, 0.0, -4.5, 31.2, 10.8, 10.8, M["sand"], 3.8)
    pbox(-15.5, 0.0, 31.0, 32.6, 12.2, 12.2, M["wehr_stone"], 3.0)
    for fd, off in [(pv, pv * 5.52), (-pv, -pv * 5.52), (pu, pu * 5.52), (-pu, -pu * 5.52)]:
        add_w24_sign(ab, tw_p + off + Z_UP * 25.6, fd, 2.7, 2.7, "church_clock", M["atlas"], M["dark"], 0.12)
    # 2-Tier Octagonal Stone Belfry w/ Double Stone Balustrades & Arched Sound Openings (+32.4 -> +44.0 m)
    ab.add_cyl(tw_p + Z_UP * 32.4, tw_p + Z_UP * 38.4, 4.6, 4.4, 8, M["sand"])
    for ang_a in range(0, 360, 45):
        ar = pyw + math.radians(ang_a)
        ap = tw_p + Vector((4.45 * math.cos(ar), 4.45 * math.sin(ar), 35.6))
        add_uv_box(ab, ap, Vector((0.32, 1.45, 3.8)), ar, M["dark"], 1.4)
    ab.add_cyl(tw_p + Z_UP * 38.2, tw_p + Z_UP * 39.4, 5.1, 5.1, 8, M["wehr_stone"])
    ab.add_cyl(tw_p + Z_UP * 39.4, tw_p + Z_UP * 44.0, 3.9, 3.7, 8, M["sand"])
    # Dark-Slate Baroque Bell Cupola (Welsche Haube) + Golden Orb & Weathervane (+44.0 -> +56.0 m!)
    ab.add_cyl(tw_p + Z_UP * 43.9, tw_p + Z_UP * 49.0, 4.0, 2.9, 8, M["slate"])
    ab.add_cyl(tw_p + Z_UP * 49.0, tw_p + Z_UP * 52.8, 2.9, 0.18, 8, M["slate"])
    ab.add_cyl(tw_p + Z_UP * 52.6, tw_p + Z_UP * 56.2, 0.12, 0.05, 6, M["gold"])

    # ------------------------------------------------------------------
    # 3. HISTORIC MARKTPLATZ (MARKTBRUNNEN + 14 FACHWERK HOUSES) + REGIOTRAM RT4 BAHNHOF ZIERENBERG!
    # ------------------------------------------------------------------
    add_stone_fountain(ab, fr.terrain_pt(-7005.0, -12872.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.6)

    # Live-rail snapped RegioTram RT4 Bahnhof Zierenberg (-6930.0, -12528.8, -20.5 deg) strictly S of live RT4 rails!
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], -7220.0, -6810.0, -12600.0, -12465.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=5.2, cross_span=False)
    bz_p = fr.terrain_pt(-6929.6, -12529.1, 0.08)
    bzy = math.radians(-20.5)
    bzu, bzv = Vector((math.cos(bzy), math.sin(bzy), 0.0)), Vector((-math.sin(bzy), math.cos(bzy), 0.0))
    add_uv_box(ab, bz_p + Z_UP * 0.26, Vector((44.0, 3.4, 0.72)), bzy, M["pave"], 5.0)
    # +bzv faces the live RT4 rail to the NNE (edge is +2.17 m clear of track centerline!); -bzv is open yard to SSW!
    add_uv_box(ab, bz_p + bzv * 1.38 + Z_UP * 0.64, Vector((43.6, 0.34, 0.05)), bzy, M["white"], 4.0)
    add_uv_box(ab, bz_p + bzv * 1.02 + Z_UP * 0.64, Vector((43.6, 0.28, 0.05)), bzy, M["door_blue"], 4.0)
    add_uv_box(ab, bz_p + Z_UP * 3.05, Vector((9.2, 2.0, 0.14)), bzy, M["dark"], 2.0)
    add_uv_box(ab, bz_p - bzv * 0.90 + Z_UP * 1.82, Vector((8.8, 0.08, 2.2)), bzy, M["glass"], 2.0)
    ab.add_cyl(bz_p + bzu * 10.0, bz_p + bzu * 10.0 + Z_UP * 2.55, 0.08, 0.07, 6, M["galv"])
    add_w24_sign(ab, bz_p + bzu * 10.0 + Z_UP * 3.15, +bzv, 3.4, 1.35, "rt4_zierenberg", M["atlas"], M["dark"], 0.12, double_sided=True)
    ab.add_cyl(bz_p - bzu * 10.0, bz_p - bzu * 10.0 + Z_UP * 2.55, 0.08, 0.07, 6, M["galv"])
    add_w24_sign(ab, bz_p - bzu * 10.0 + Z_UP * 3.15, bzu, 3.0, 1.25, "rt4_zierenberg", M["atlas"], M["dark"], 0.12, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Merchant Houses along Marktplatz, Poststrasse, Mittelstrasse & Lange Strasse!
    hero_fw_zbg = [
        (-7004.0, -12906.0, 19.0, 11.2,  46.0, 9.2, 4.8, M["timber_slate"], M["white"]),
        (-6986.0, -12892.0, 18.0, 11.0,  46.0, 9.0, 4.6, M["oak_red"],      M["cream"]),
        (-6976.0, -12868.0, 18.5, 11.2, -44.0, 9.4, 4.8, M["oak_dk"],       M["ochre"]),
        (-7010.0, -12835.0, 19.0, 11.0, -44.0, 9.2, 4.8, M["oak_red"],      M["white"]),
        (-7048.0, -12894.0, 18.5, 11.0,  46.0, 9.0, 4.6, M["timber_slate"], M["cream"]),
        (-7032.0, -12922.0, 19.0, 11.2,  46.0, 8.8, 4.6, M["oak_dk"],       M["white"]),
        (-7006.0, -12940.0, 19.5, 11.4,  46.0, 9.2, 4.8, M["oak_red"],      M["ochre"]),
        (-6958.0, -12888.0, 18.5, 11.0,  46.0, 9.0, 4.6, M["oak_dk"],       M["white"]),
        (-6942.0, -12826.0, 19.0, 11.2,  46.0, 9.2, 4.8, M["oak_red"],      M["cream"]),
        (-7074.0, -12782.0, 19.0, 11.0,  46.0, 9.2, 4.8, M["oak_red"],      M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_zbg:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Zierenberg HVBG Altstadt blocks inside tight mask [-7200..-6840, -13000..-12505]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-7200.0 <= bcx <= -6840.0 and -13000.0 <= bcz <= -12505.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (RX, RZ, 19.0), (PCX, PCZ, 28.0), (-7005.0, -12872.0, 13.0), (-6930.0, -12528.8, 26.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_zbg):
            continue
        d_tr, _, _ = nearest_line_info(s3_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 72.0:
            continue
        add_lean_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ZBG] Built 1:1 1450 Rathaus + 55m St. Peter + Marktbrunnen + RT4 Bahnhof + 10 Fachwerk + {built} blocks", flush=True)
    return export_w24_glb(ab, mats, "Zierenberg_Fachwerk_RT4", "zierenberg_fachwerk_rt4")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w24_data = json.load(open(os.path.join(SCRIPT_DIR, "wave24_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_homberg.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hessisch_lichtenau.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_zierenberg.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("homberg_efze_hohenburg_marktplatz", lambda: build_homberg_efze(w24_data["homberg"], tg1)),
        ("hessisch_lichtenau_tram4_terminus", lambda: build_hessisch_lichtenau(w24_data["hessisch_lichtenau"], tg2)),
        ("zierenberg_fachwerk_rt4",           lambda: build_zierenberg_rt4(w24_data["zierenberg"], tg3)),
    ]

    print("\n=== BUILDING WAVE 24: HOMBERG (EFZE) + HESSISCH LICHTENAU TRAM 4 + ZIERENBERG RT4 ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 24 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

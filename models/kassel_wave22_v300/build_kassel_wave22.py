#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 22 -- Kassel Final Tram Termini & North/East Ring:
  1. kassel_mattenberg_tram3.glb (radius: 1050)
       (KVG Tram 3 Southern Terminus Mattenberg loop strictly on rails.json.gz, raised yellow-tactile
        platform + curved glass shelter + "(H) Mattenberg * Tram 3 -> Druseltal" DFI totem,
        Ev. Stephanuskirche Mattenberg, REWE/Apotheke/Baeckerei shopping center, 4 iconic terraced
        Mattenberg high-rise towers with colorful 3D balconies + ~45 real HVBG Mattenberg blocks)
  2. kassel_philippinenhof_jungfernkopf.glb (radius: 1050)
       (RegioTram RT4 Kassel-Jungfernkopf elevated twin curved platforms strictly along rails.json.gz
        matching ref_jungfernkopf_rt4.jpg 1:1, Ev. Kirche Jungfernkopf + ~48 sloped suburban homes)
  3. kassel_philippinenhof_warteberg.glb (radius: 950 -- surgical split at exact GPS Philippinenhof!)
       (Ev. Philippuskirche Philippinenhof + Warteberg 10-story landmark tower + Alt Philippinenhof
        KVG bus shelter + ~25 surrounding Philippinenhof homes)
  4. helsa_lossetal_tram4.glb (radius: 1200)
       (1:1 Ev. Nikolaikirche Helsa matching ref_nikolaikirche_helsa.jpg: white medieval stone gate
        tower + 2-tier overhanging slate belfry + octagonal Baroque cupola + black-timber Fachwerk
        church gable + Buntsandstein curved wall, KVG Tram 4 Helsa Bahnhof on rails.json.gz, yellow
        B 7 Kaufungen/Eisenach sign, historic Rathaus Helsa + 10 hero 3D Fachwerk houses + ~50 homes)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trams, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W19_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W15_TEX = os.path.join(W15_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
for d in (MODELS_ROOT, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import kvg_dfi_helper as kdfi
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
add_tram_track = knz.add_tram_track
add_catenary_line = knz.add_catenary_line
add_detailed_building = knz.add_detailed_building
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
    "kassel_mattenberg_tram3":             (2680.00,  -2060.00),
    "kassel_philippinenhof_jungfernkopf":  (4140.00,  -9760.00),
    "kassel_philippinenhof_warteberg":     (6570.00, -10450.00),
    "helsa_lossetal_tram4":                (19850.00,  -700.00),
}

# Signage Atlas UV Table (w22_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W22_UV = {
    "kvg_mattenberg":     (4/2048,    1 - 252/1024,  676/2048,  1 - 4/1024),
    "rewe_mattenberg":    (700/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "nikolai_clock":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "rt4_jungfernkopf":   (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "tram4_helsa":        (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "b7_helsa_sign":      (4/2048,    1 - 1016/1024, 1016/2048, 1 - 544/1024),
    "rathaus_helsa":      (1040/2048, 1 - 768/1024,  2040/2048, 1 - 544/1024),
    "philippinenhof_bus": (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w22_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W22_UV[key]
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


def export_w22_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W22] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w22_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(TEX_DIR, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.60, 0.60, 0.58), roughness=0.84, spec=0.18))
    reg("balc_teal", make_solid_mat(f"{prefix}_BalcTeal", (0.16, 0.44, 0.52), roughness=0.58, spec=0.28))
    reg("balc_ochre", make_solid_mat(f"{prefix}_BalcOchre", (0.84, 0.58, 0.18), roughness=0.60, spec=0.26))
    reg("balc_terra", make_solid_mat(f"{prefix}_BalcTerra", (0.72, 0.28, 0.20), roughness=0.62, spec=0.24))
    reg("door_blue", make_solid_mat(f"{prefix}_DoorBlue", (0.20, 0.42, 0.64), roughness=0.52, spec=0.30))
    reg("flower_red", make_solid_mat(f"{prefix}_FlowerRed", (0.78, 0.14, 0.16), roughness=0.86, spec=0.14))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("white", make_solid_mat(f"{prefix}_White", (0.92, 0.91, 0.89), roughness=0.72, spec=0.22))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.46, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w22_sign_atlas.png"), rough_val=0.36, spec=0.42))
    # Shared add_detailed_building slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    reg("kvg_red", make_solid_mat(f"{prefix}_KvgRed", (0.76, 0.08, 0.09), roughness=0.42, spec=0.34))
    M["brick"] = M["hen_brick"]
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M, reg


# ==============================================================================
# SECTOR 1: kassel_mattenberg_tram3.glb (KVG Tram 3 Southern Terminus!)
# ==============================================================================
def build_mattenberg_tram3(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_mattenberg_tram3"], tg1)
    mats, M, reg = build_w22_mats("MTB")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. KVG TRAM 3 SOUTHERN TERMINUS "MATTENBERG" LOOP (strictly on rails.json.gz, ZERO static trams!)
    #    Keep catenary masts & wires only (live engine renders exact rails.json.gz tracks with ZERO road z-fighting!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s1_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 2640.0, 2870.0, -2260.0, -1920.0, pad=8.0)
        for run in runs:
            if len(run) >= 2 and r_i % 2 == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=32.0, pole_side=4.8, cross_span=False)

    # Raised Concrete Tram 3 Terminus Platform + Curved Glass Shelter + Illuminated "(H) Mattenberg" DFI Totem!
    # Live-rail snapped strictly NW of double Tram 3 straight tracks (16.4m clear of Altenbaunaer Str., 1.5m from rail!)
    pl_p = fr.terrain_pt(2803.8, -2204.8, 0.08)
    pyaw = math.radians(44.3)
    pu, pv = Vector((math.cos(pyaw), math.sin(pyaw), 0.0)), Vector((-math.sin(pyaw), math.cos(pyaw), 0.0))
    add_uv_box(ab, pl_p + Z_UP * 0.16, Vector((30.0, 3.6, 0.56)), pyaw, M["pave"], 4.0)
    add_uv_box(ab, pl_p - pv * 1.52 + Z_UP * 0.46, Vector((29.6, 0.36, 0.06)), pyaw, M["yellow"], 3.0)
    # Modern arched glass-and-steel shelter canopy + wooden passenger bench (back wall on +V away from track!)
    for ai in range(4):
        z_a = 2.70 + 0.38 * math.sin(math.pi * (ai + 0.5) / 4.0)
        v_o = +1.0 - ai * 0.62
        add_uv_box(ab, pl_p + pv * v_o + Z_UP * z_a, Vector((10.6, 0.72, 0.10)), pyaw, M["glass_lt"], 2.0)
    add_uv_box(ab, pl_p + pv * 1.05 + Z_UP * 1.52, Vector((10.2, 0.08, 2.3)), pyaw, M["glass"], 2.0)
    add_uv_box(ab, pl_p + pv * 0.50 + Z_UP * 0.90, Vector((5.6, 0.48, 0.10)), pyaw, M["oak_red"], 1.5)
    for cp_u in (-4.8, 0.0, +4.8):
        ab.add_cyl(pl_p + pu * cp_u + pv * 1.0 + Z_UP * 0.38, pl_p + pu * cp_u + pv * 1.0 + Z_UP * 2.74, 0.09, 0.09, 6, M["dark"])
    # ONE authentic 1:1 cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (pu, cantilever -pv toward tracks!)
    kdfi.add_kvg_dfi_pole(
        ab, pl_p + pu * 7.2 + pv * 0.96 + Z_UP * 0.44, pu, -pv,
        lambda c, fd, w, h, th: add_w22_sign(ab, c, fd, w, h, "kvg_mattenberg", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.08, cab_h=0.88,
    )

    # ------------------------------------------------------------------
    # 2. EV. STEPHANUSKIRCHE MATTENBERG (Modernist Red-Brick Church & 25m Campanile @ 2716, -2225)
    # ------------------------------------------------------------------
    SCX, SCZ = 2716.0, -2225.0
    SY = tg1.height_at(SCX, SCZ)
    syw = math.radians(-16.0)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))
    sb = fr.pt(SCX, SCZ, SY)
    add_uv_box(ab, sb + Z_UP * 3.0, Vector((26.0, 16.0, 12.0)), syw, M["hen_brick"], 3.8)
    add_gable_roof(ab, sb, su, sv, 26.6, 16.8, 9.0, 15.2, M["slate"], M["hen_brick"], uv_s=3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.5, -3.5, +1.5, +6.5):
            add_uv_box(ab, sb + su * wu + sv * (sv_s * 8.06) + Z_UP * 5.2, Vector((1.8, 0.22, 6.2)), syw, M["glass_lt"], 1.6)
    # Slender freestanding brick-and-concrete campanile bell tower (25 m) + golden cross!
    ct_p = sb + su * 16.5 + sv * 5.5
    add_uv_box(ab, ct_p + Z_UP * 9.5, Vector((4.2, 4.2, 24.5)), syw, M["hen_brick"], 3.2)
    add_uv_box(ab, ct_p + Z_UP * 20.0, Vector((4.4, 4.4, 4.8)), syw, M["dark"], 2.0)
    add_uv_box(ab, ct_p + Z_UP * 22.8, Vector((4.6, 4.6, 0.6)), syw, M["copper_tq"], 2.0)
    ab.add_cyl(ct_p + Z_UP * 23.0, ct_p + Z_UP * 26.8, 0.10, 0.08, 6, M["gold"])
    add_uv_box(ab, ct_p + Z_UP * 25.6, Vector((1.6, 0.12, 0.14)), syw, M["gold"], 1.0)

    # ------------------------------------------------------------------
    # 3. MATTENBERG NEIGHBORHOOD SHOPPING CENTER ("REWE * APOTHEKE * BAECKEREI" @ 2806, -2258)
    # ------------------------------------------------------------------
    rx_m, rz_m = 2806.0, -2258.0
    rb_m = fr.pt(rx_m, rz_m, tg1.height_at(rx_m, rz_m))
    ry_m = math.radians(-18.0)
    ru_m, rv_m = Vector((math.cos(ry_m), math.sin(ry_m), 0.0)), Vector((-math.sin(ry_m), math.cos(ry_m), 0.0))
    add_uv_box(ab, rb_m + Z_UP * 2.2, Vector((38.0, 20.0, 10.5)), ry_m, M["white"], 3.6)
    add_uv_box(ab, rb_m + Z_UP * 7.8, Vector((38.6, 20.6, 0.75)), ry_m, M["dark"], 3.0)
    add_uv_box(ab, rb_m - rv_m * 10.08 + Z_UP * 2.1, Vector((32.0, 0.24, 3.6)), ry_m, M["glass"], 2.4)
    add_uv_box(ab, rb_m - rv_m * 10.9 + Z_UP * 4.1, Vector((32.4, 1.75, 0.22)), ry_m, M["awn_red"], 2.2)
    add_w22_sign(ab, rb_m - rv_m * 10.35 + Z_UP * 5.9, -rv_m, 16.5, 3.0, "rewe_mattenberg", M["atlas"], M["dark"], 0.18)
    add_w22_sign(ab, rb_m + ru_m * 19.25 + Z_UP * 5.9, +ru_m, 12.5, 2.6, "rewe_mattenberg", M["atlas"], M["dark"], 0.18)

    # ------------------------------------------------------------------
    # 4. 4 ICONIC TERRACED MATTENBERG HIGH-RISE POINT TOWERS (22cm recessed windows + colorful 3D balconies!)
    # ------------------------------------------------------------------
    hi_towers = [
        (2705.4, -1964.7, 22.4, 20.4, 24.5,  +5.4, M["balc_teal"]),
        (2667.7, -1917.6, 22.4, 20.1, 24.5,  -5.0, M["balc_ochre"]),
        (2641.9, -1863.7, 22.5, 20.2, 24.5,  -6.6, M["balc_terra"]),
        (2514.6, -1873.9, 32.0, 22.0, 28.0, -41.6, M["balc_teal"]),
    ]
    for (tx, tz, tl, tw, th, tdeg, bmat) in hi_towers:
        ty = tg1.height_at(tx, tz)
        tyw = math.radians(tdeg)
        tu, tv = Vector((math.cos(tyw), math.sin(tyw), 0.0)), Vector((-math.sin(tyw), math.cos(tyw), 0.0))
        tb = fr.pt(tx, tz, ty)
        add_uv_box(ab, tb - Z_UP * 2.0, Vector((tl + 0.4, tw + 0.4, 5.2)), tyw, M["plinth"], 3.4)
        add_uv_box(ab, tb + Z_UP * (th * 0.5), Vector((tl - 0.5, tw - 0.5, th)), tyw, M["glass"], 3.4)
        # Floor spandrels + projecting 3D colorful balcony decks & railings on ALL 8 stories!
        for fl_z in range(1, int(th), 3):
            add_uv_box(ab, tb + Z_UP * float(fl_z), Vector((tl + 0.2, tw + 0.2, 1.05)), tyw, M["cream"], 3.4)
            if fl_z >= 3:
                for sv_s in (-1.0, 1.0):
                    add_uv_box(ab, tb + tv * (sv_s * (tw * 0.5 + 0.85)) + Z_UP * (fl_z + 0.35),
                               Vector((tl * 0.56, 1.55, 1.05)), tyw, bmat, 2.4)
        # Corner piers + rooftop elevator penthouse box
        for su_p in (-1.0, 1.0):
            for sv_p in (-1.0, 1.0):
                add_uv_box(ab, tb + tu * (su_p * (tl * 0.5 - 0.9)) + tv * (sv_p * (tw * 0.5 - 0.9)) + Z_UP * (th * 0.5),
                           Vector((2.2, 2.2, th)), tyw, M["white"], 3.0)
        add_uv_box(ab, tb + Z_UP * (th + 1.4), Vector((tl * 0.42, tw * 0.42, 2.8)), tyw, M["dark"], 2.8)

    # Surrounding Mattenberg mid-rise & residential blocks inside tight mask [2480..2865, -2275..-1835]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s1_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (2480.0 <= bcx <= 2865.0 and -2275.0 <= bcz <= -1835.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (2803.8, -2204.8, 22.0), (SCX, SCZ, 26.0), (rx_m, rz_m, 26.0),
            (2705.4, -1964.7, 20.0), (2667.7, -1917.6, 20.0), (2641.9, -1863.7, 20.0), (2514.6, -1873.9, 26.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s1_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 135.0:
            continue
        d_core = math.hypot(bcx - 2750.0, bcz + 2160.0)
        if d_core < 145.0 and b["len"] <= 68.0:
            add_detailed_building(ab, fr, b, {
                "hero": False, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
                "roof_type": "gable" if b["ridge_h"] >= 1.2 else "flat", "balconies": True, "white_balcony": (built % 2 == 0),
            }, M)
        else:
            add_compact_village_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[MTB] Built KVG Tram 3 Mattenberg Terminus + Stephanuskirche + REWE + 4 High-Rises + {built} blocks", flush=True)
    return export_w22_glb(ab, mats, "Kassel_Mattenberg_Tram3", "kassel_mattenberg_tram3")


# ==============================================================================
# SECTOR 2: kassel_philippinenhof_jungfernkopf.glb (RT4 Jungfernkopf + Church!)
# ==============================================================================
def build_jungfernkopf_rt4(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_philippinenhof_jungfernkopf"], tg2)
    mats, M, reg = build_w22_mats("JFK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. REGIOTRAM RT4 STATION "KASSEL-JUNGFERNKOPF" (4274.1, -9637.1, 1:1 to ref_jungfernkopf_rt4.jpg!)
    #    Elevated twin side platforms along exact rails.json.gz, dark metal balustrades, white-blue
    #    tactile bands, angled-hood platform lamps, DB/RT4 catenary & station signs (ZERO static trams!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s2_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 4140.0, 4410.0, -9770.0, -9540.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i % 2 == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=6.2, cross_span=True)

    STX, STZ = 4274.1, -9637.1
    STY = tg2.height_at(STX, STZ)
    syw = math.radians(39.0)  # Exact match to red RT4 railway tangent on blueprint_jungfernkopf.png!
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))
    stb = fr.pt(STX, STZ, STY)
    # Twin elevated side platforms flanking both tracks (+5.2 m NW and -5.2 m SE!)
    for sv_s in (-1.0, 1.0):
        pc = stb + sv * (sv_s * 5.2)
        add_uv_box(ab, pc - Z_UP * 0.4, Vector((68.0, 3.4, 2.6)), syw, M["pave"], 5.0)
        # White & blue tactile edge strips (ref_jungfernkopf_rt4.jpg!)
        add_uv_box(ab, pc - sv * (sv_s * 1.25) + Z_UP * 0.92, Vector((67.6, 0.35, 0.05)), syw, M["white"], 4.0)
        add_uv_box(ab, pc - sv * (sv_s * 0.85) + Z_UP * 0.92, Vector((67.6, 0.28, 0.05)), syw, M["door_blue"], 4.0)
        # Dark grey metal outer safety balustrade railing along back edge of elevated platform!
        add_uv_box(ab, pc + sv * (sv_s * 1.55) + Z_UP * 1.98, Vector((67.8, 0.12, 0.12)), syw, M["dark"], 4.0)
        add_uv_box(ab, pc + sv * (sv_s * 1.55) + Z_UP * 1.44, Vector((67.8, 0.08, 0.08)), syw, M["dark"], 4.0)
        add_uv_box(ab, pc + sv * (sv_s * 1.55) + Z_UP * 1.02, Vector((67.8, 0.08, 0.08)), syw, M["dark"], 4.0)
        for bu in range(-32, 34, 2):
            ab.add_cyl(pc + su * float(bu) + sv * (sv_s * 1.55) + Z_UP * 0.9,
                       pc + su * float(bu) + sv * (sv_s * 1.55) + Z_UP * 1.98, 0.045, 0.045, 5, M["dark"])
        # Sleek angled-hood platform lamps & modern glass waiting shelter!
        add_uv_box(ab, pc + Z_UP * 3.45, Vector((8.4, 2.0, 0.14)), syw, M["dark"], 2.0)
        add_uv_box(ab, pc + sv * (sv_s * 0.9) + Z_UP * 2.2, Vector((8.0, 0.08, 2.2)), syw, M["glass"], 2.0)
        for lu_p in (-24.0, -8.0, +8.0, +24.0):
            lp = pc + su * lu_p + sv * (sv_s * 1.1)
            ab.add_cyl(lp + Z_UP * 0.9, lp + Z_UP * 4.8, 0.07, 0.06, 6, M["galv"])
            add_uv_box(ab, lp + Z_UP * 4.85, Vector((0.85, 0.36, 0.14)), syw, M["dark"], 1.0)
        # Authentic compact DB station-name plate (2.2 x 0.55 m) on twin posts + ONE compact 1.10 x 0.88 m silver-post DFI facing -su!
        for db_u in (13.2, 14.8):
            ab.add_cyl(pc + su * db_u + sv * (sv_s * 1.15) + Z_UP * 0.9,
                       pc + su * db_u + sv * (sv_s * 1.15) + Z_UP * 2.75, 0.05, 0.05, 6, M["galv"])
        add_w22_sign(ab, pc + su * 14.0 + sv * (sv_s * 1.15) + Z_UP * 2.55, -sv * sv_s, 2.2, 0.55, "rt4_jungfernkopf", M["atlas"], M["dark"], 0.08, double_sided=True)
        kdfi.add_kvg_dfi_pole(
            ab, pc + su * (-7.5) + sv * (sv_s * 0.95) + Z_UP * 0.90, -su, -sv * sv_s,
            lambda c, fd, w, h, th: add_w22_sign(ab, c, fd, w, h, "rt4_jungfernkopf", M["atlas"], M["dark"], th, double_sided=True),
            mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
            mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.10, cab_h=0.88,
        )

    # ------------------------------------------------------------------
    # 2. EV. KIRCHE JUNGFERNKOPF (Waldecker Strasse 28, B69 @ 3914.5, -9943.8, H=22.1 m!)
    # ------------------------------------------------------------------
    KCX, KCZ = 3914.5, -9943.8
    KY = tg2.height_at(KCX, KCZ)
    kyw = math.radians(-42.2)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))
    kb = fr.pt(KCX, KCZ, KY)
    add_uv_box(ab, kb + Z_UP * 2.6, Vector((26.0, 15.0, 12.0)), kyw, M["hen_brick"], 3.8)
    add_gable_roof(ab, kb, ku, kv, 26.8, 15.8, 8.6, 15.0, M["roof_red"], M["hen_brick"], uv_s=3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.5, -3.0, +2.5, +8.0):
            add_uv_box(ab, kb + ku * wu + kv * (sv_s * 7.56) + Z_UP * 4.8, Vector((1.75, 0.22, 5.4)), kyw, M["glass_lt"], 1.6)
    kt_p = kb + ku * 15.0 + kv * 4.5
    add_uv_box(ab, kt_p + Z_UP * 8.0, Vector((5.4, 5.4, 22.0)), kyw, M["hen_brick"], 3.2)
    ab.add_cyl(kt_p + Z_UP * 19.0, kt_p + Z_UP * 26.5, 2.9, 0.14, 4, M["copper_tq"])
    ab.add_cyl(kt_p + Z_UP * 26.4, kt_p + Z_UP * 28.2, 0.08, 0.05, 6, M["gold"])

    # ~52 Real HVBG Jungfernkopf Sloped Residential Homes inside tight mask [3870..4345, -9975..-9595]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s2_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (3870.0 <= bcx <= 4345.0 and -9975.0 <= bcz <= -9595.0):
            continue
        if math.hypot(bcx - STX, bcz - STZ) < 38.0 or math.hypot(bcx - KCX, bcz - KCZ) < 28.0:
            continue
        d_tr, _, _ = nearest_line_info(s2_data["rails"], bcx, bcz)
        if d_tr < 16.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 60.0:
            continue
        add_compact_village_house(ab, fr, tg2, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[JFK] Built RT4 Kassel-Jungfernkopf Station + Ev. Kirche Jungfernkopf + {built} homes", flush=True)
    return export_w22_glb(ab, mats, "Kassel_Philippinenhof_Jungfernkopf", "kassel_philippinenhof_jungfernkopf")


# ==============================================================================
# SECTOR 3 (Surgical GPS Split): kassel_philippinenhof_warteberg.glb
# ==============================================================================
def build_philippinenhof_warteberg(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_philippinenhof_warteberg"], tg3)
    mats, M, reg = build_w22_mats("PHP")
    ab = ArchBuilder()

    # 1. EV. PHILIPPUSKIRCHE PHILIPPINENHOF (B199 @ 6582, -10478, Holzhäuser Str.!)
    PCX, PCZ = 6582.0, -10478.0
    PY = tg3.height_at(PCX, PCZ)
    pyw = math.radians(26.0)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))
    pb = fr.pt(PCX, PCZ, PY)
    add_uv_box(ab, pb + Z_UP * 3.0, Vector((30.0, 18.0, 12.5)), pyw, M["cream"], 3.8)
    add_gable_roof(ab, pb, pu, pv, 30.8, 18.8, 9.2, 14.8, M["slate"], M["cream"], uv_s=3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-10.0, -4.0, +2.0, +8.0):
            add_uv_box(ab, pb + pu * wu + pv * (sv_s * 9.06) + Z_UP * 5.2, Vector((2.2, 0.22, 5.6)), pyw, M["glass_lt"], 1.8)
    pt_c = pb + pu * 17.5 + pv * 4.5
    add_uv_box(ab, pt_c + Z_UP * 9.5, Vector((5.0, 5.0, 24.5)), pyw, M["hen_brick"], 3.2)
    add_hip_roof(ab, pt_c, pu, pv, 5.6, 5.6, 21.8, 25.8, M["copper_tq"], ridge_ratio=0.1, uv_s=2.4)
    ab.add_cyl(pt_c + Z_UP * 25.6, pt_c + Z_UP * 28.4, 0.09, 0.06, 6, M["gold"])

    # 2. LANDMARK 10-STORY WARTEBERG TOWER (B186 @ 6639, -10366, H=29.0 m!) + KVG "(H) Alt Philippinenhof" Shelter!
    wx, wz = 6639.0, -10366.0
    wb = fr.pt(wx, wz, tg3.height_at(wx, wz))
    add_uv_box(ab, wb + Z_UP * 11.5, Vector((24.0, 20.0, 29.0)), pyw, M["glass"], 3.4)
    for fl_z in range(1, 27, 3):
        add_uv_box(ab, wb + Z_UP * float(fl_z), Vector((24.6, 20.6, 1.05)), pyw, M["white"], 3.4)
        if fl_z >= 4:
            add_uv_box(ab, wb + pv * 10.9 + Z_UP * (fl_z + 0.35), Vector((14.0, 1.5, 1.05)), pyw, M["balc_teal"], 2.4)
    # KVG "(H) Alt Philippinenhof" sidewalk shelter (6640, -10452)
    ps_p = fr.terrain_pt(6640.0, -10452.0, 0.06)
    add_uv_box(ab, ps_p + Z_UP * 2.55, Vector((5.6, 1.9, 0.14)), pyw, M["dark"], 2.0)
    add_uv_box(ab, ps_p + pv * 0.8 + Z_UP * 1.3, Vector((5.2, 0.08, 2.1)), pyw, M["glass"], 2.0)
    # Authentic cantilevered silver-post flag-mounted KVG DFI facing ALONG sidewalk (pu, cantilever -pv toward street!)
    kdfi.add_kvg_dfi_pole(
        ab, ps_p + pu * 3.6 + pv * 0.72, pu, -pv,
        lambda c, fd, w, h, th: add_w22_sign(ab, c, fd, w, h, "philippinenhof_bus", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.08, cab_h=0.88, with_tram_pill=False,
    )

    # Surrounding Philippinenhof homes inside tight mask [6460..6675, -10530..-10355]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (6460.0 <= bcx <= 6675.0 and -10530.0 <= bcz <= -10355.0):
            continue
        if math.hypot(bcx - PCX, bcz - PCZ) < 28.0 or math.hypot(bcx - wx, bcz - wz) < 24.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 70.0:
            continue
        add_compact_village_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[PHP] Built Ev. Philippuskirche + Warteberg Tower + Alt Philippinenhof Stop + {built} homes", flush=True)
    return export_w22_glb(ab, mats, "Kassel_Philippinenhof_Warteberg", "kassel_philippinenhof_warteberg")


# ==============================================================================
# SECTOR 4: helsa_lossetal_tram4.glb (1:1 Nikolaikirche + Tram 4 + 10 Fachwerk!)
# ==============================================================================
def build_helsa_lossetal(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["helsa_lossetal_tram4"], tg4)
    mats, M, reg = build_w22_mats("HLS")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. HISTORIC EV. NIKOLAIKIRCHE HELSA (Berliner Str. 10, B88 @ 19930.7, -663.3, H=25.9 m!)
    #    EXACT 1:1 MATCH TO ref_nikolaikirche_helsa.jpg:
    #    - White medieval stone defensive tower with grey corner quoins & central arched gate portal
    #    - 2-tier overhanging dark-slate shingle belfry box + deep-blue/gold square church clock
    #    - 2-tier octagonal dark-slate Baroque lantern cupola + golden weathervane
    #    - Attached white church nave with intricate 3D dark-timber Fachwerk front gable (Fachwerkgiebel!)
    #    - Flanking dark-timber 3D Fachwerk parish house with red flowerboxes & blue wooden door
    #    - Curved reddish-brown Buntsandstein sandstone churchyard retaining wall!
    # ------------------------------------------------------------------
    NCX, NCZ = 19930.7, -663.3
    NY = tg4.height_at(NCX, NCZ)  # ~260.7 m
    nyw = math.radians(6.5)       # +U = East, +V = North (facing Berliner Strasse!)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # A. CURVED REDDISH-BROWN BUNTSANDSTEIN CHURCHYARD RETAINING WALL (terrain-following continuous curve on -V South!)
    for i_w in range(13):
        a = math.radians(-168.0 + i_w * 13.0)
        rx_w, rz_w = 21.5 * math.cos(a), 10.5 * math.sin(a)
        lv_w = rz_w - 2.2
        wx_w = NCX + rx_w * nu.x + lv_w * nv.x
        wz_w = NCZ - rx_w * nu.y - lv_w * nv.y
        hy_w = tg4.height_at(wx_w, wz_w) - NY
        seg_yaw = nyw + a + math.pi * 0.5
        add_uv_box(ab, npt(rx_w, lv_w, hy_w + 0.10), Vector((5.8, 0.92, 3.6)), seg_yaw, M["bunt_sand"], 2.6)
        add_uv_box(ab, npt(rx_w, lv_w, hy_w + 1.96), Vector((5.85, 1.06, 0.18)), seg_yaw, M["wehr_stone"], 2.0)

    # B. ICONIC MEDIEVAL WHITE-PLASTERED GATE TOWER + 2-TIER OVERHANGING SLATE BELFRY + BAROQUE CUPOLA!
    tc = npt(0.0, 0.0, 0.0)
    # Stone plinth + White plastered medieval defensive shaft (-4.5 -> +11.2 m) + dressed grey corner quoins!
    nbox(0.0, 0.0, -4.5, 11.2, 7.6, 7.6, M["white"], 3.4)
    for su_q in (-1.0, 1.0):
        for sv_q in (-1.0, 1.0):
            nbox(su_q * 3.65, sv_q * 3.65, -4.0, 11.2, 0.72, 0.72, M["wehr_stone"], 2.0)
    # Central arched dark pass-through gateway portal on ground floor (+V & -V) + small upper slit windows!
    nbox(0.0, +3.82, 0.0, 3.8, 3.1, 0.28, M["dark"], 1.5)
    nbox(0.0, -3.82, 0.0, 3.8, 3.1, 0.28, M["dark"], 1.5)
    nbox(0.0, -3.86, 6.2, 7.1, 0.65, 0.22, M["dark"], 1.0)
    nbox(0.0, -3.86, 9.2, 10.2, 0.95, 0.22, M["dark"], 1.0)
    # White stone memorial plinth & stone entry steps in front of the arched gate portal (ref_nikolaikirche_helsa.jpg!)
    nbox(0.0, -5.2, -1.5, 1.2, 4.2, 2.2, M["wehr_stone"], 2.0)
    nbox(-1.6, -6.2, 0.2, 2.3, 2.0, 0.45, M["white"], 1.6)
    # 2-Tier Overhanging Dark-Slate Shingled Belfry Box (+11.2 -> +15.8 -> +19.6 m, ref_nikolaikirche_helsa.jpg!)
    nbox(0.0, 0.0, 11.2, 15.8, 8.2, 8.2, M["slate"], 3.0)
    nbox(0.0, 0.0, 15.8, 19.6, 8.6, 8.6, M["slate"], 3.0)
    # Authentic Deep-Blue & Gold Square Church Clock + flanking dark louvered sound openings on N & S faces!
    for sv_c in (-1.0, 1.0):
        add_w22_sign(ab, npt(0.0, sv_c * 4.38, 17.8), nv * sv_c, 2.2, 2.2, "nikolai_clock", M["atlas"], M["dark"], 0.12)
        for lu_v in (-2.4, +2.4):
            nbox(lu_v, sv_c * 4.35, 16.8, 18.6, 1.1, 0.22, M["dark"], 1.2)
    # Pyramid transition + 2-Tier Octagonal Dark-Slate Baroque Lantern Cupola (+19.6 -> +30.5 m) + Golden Weathervane!
    add_hip_roof(ab, tc, nu, nv, 9.0, 9.0, 19.6, 22.0, M["slate"], ridge_ratio=0.4, uv_s=2.6)
    ab.add_cyl(tc + Z_UP * 21.6, tc + Z_UP * 24.4, 2.4, 2.2, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 24.4, tc + Z_UP * 25.8, 2.5, 1.6, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 25.8, tc + Z_UP * 28.2, 1.35, 1.3, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 28.2, tc + Z_UP * 29.8, 1.45, 0.14, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 29.7, tc + Z_UP * 31.4, 0.08, 0.04, 6, M["gold"])

    # C. ATTACHED WHITE CHURCH NAVE WITH INTRICATE 3D BLACK-TIMBER FACHWERK FRONT GABLE (proud at -4.22 & +13.02!)
    nbox(+11.2, +4.4, -4.0, 7.6, 14.2, 16.4, M["white"], 3.4)
    add_gable_roof(ab, npt(+11.2, +4.4, 0.0), nv, -nu, 17.0, 14.8, 7.6, 14.6, M["roof_red"], M["white"], uv_s=3.4)
    # Signature 3D black-timber Fachwerk framing PROUD of both South (-4.22) and North (+13.02) gable triangles!
    for sv_g in (-4.22, +13.02):
        for hz in (7.55, 9.40, 11.25, 12.95):
            frac = max(0.0, (hz - 7.55) / 7.05)
            gw = 14.6 * (1.0 - frac * 0.96)
            nbox(+11.2, sv_g, hz, hz + 0.24, gw, 0.22, M["oak_dk"], 1.5)
        for gu_f in (-5.6, -3.7, -1.85, 0.0, +1.85, +3.7, +5.6):
            h_top = 14.50 - abs(gu_f) * (6.95 / 7.35)
            if h_top > 7.9:
                nbox(+11.2 + gu_f, sv_g, 7.55, h_top, 0.22, 0.22, M["oak_dk"], 1.5)
        # Diagonal timber knee braces inside lower gable bays (exact match to ref_nikolaikirche_helsa.jpg!)
        for sgn_d in (-1.0, 1.0):
            p0 = npt(+11.2 + sgn_d * 5.4, sv_g, 7.7)
            p1 = npt(+11.2 + sgn_d * 3.7, sv_g, 9.4)
            ab.add_cyl(p0, p1, 0.11, 0.11, 4, M["oak_dk"])
            p2 = npt(+11.2 + sgn_d * 3.6, sv_g, 9.5)
            p3 = npt(+11.2 + sgn_d * 1.85, sv_g, 11.2)
            ab.add_cyl(p2, p3, 0.11, 0.11, 4, M["oak_dk"])
    # Recessed church arched portal, stone entry steps & arched mullioned window on front (-V) facade!
    nbox(+11.6, -3.90, 0.5, 4.3, 2.3, 0.26, M["oak_dk"], 1.4)
    nbox(+11.6, -5.2, -1.5, 0.9, 3.0, 2.2, M["wehr_stone"], 2.0)
    nbox(+7.6, -3.90, 2.0, 5.8, 1.5, 0.24, M["glass_lt"], 1.4)

    # D. FLANKING 3D BLACK-TIMBER FACHWERK PARISH HOUSE (ref left — blue door & red geranium flowerboxes on -V front!)
    px_par = NCX - 11.6 * nu.x + 1.6 * nv.x
    pz_par = NCZ + 11.6 * nu.y - 1.6 * nv.y
    add_3d_fachwerk_house(ab, fr, tg4, px_par, pz_par, 15.2, 10.6, nyw, 7.0, 4.4, M, M["oak_dk"], M["white"])
    nbox(-11.6, -3.86, 0.4, 3.1, 1.85, 0.24, M["door_blue"], 1.2)
    for fw_u in (-16.2, -13.8, -9.2, -6.8):
        nbox(fw_u, -3.92, 1.9, 2.40, 1.40, 0.36, M["flower_red"], 1.0)
        nbox(fw_u, -3.92, 4.8, 5.30, 1.40, 0.36, M["flower_red"], 1.0)

    # ------------------------------------------------------------------
    # 2. KVG TRAM 4 "HELSA BAHNHOF" ON RAILS.JSON.GZ + YELLOW B 7 HIGHWAY SIGN + RATHAUS HELSA!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s4_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 19580.0, 19740.0, -860.0, -560.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i in (0, 2):
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=36.0, pole_side=5.2, cross_span=False)
    bh_p = fr.terrain_pt(19640.0, -742.0, 0.10)
    byw = math.radians(-62.0)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))
    add_uv_box(ab, bh_p + Z_UP * 0.25, Vector((42.0, 4.2, 0.65)), byw, M["pave"], 5.0)
    add_uv_box(ab, bh_p + bv * 1.82 + Z_UP * 0.60, Vector((41.6, 0.32, 0.05)), byw, M["yellow"], 4.0)
    add_uv_box(ab, bh_p + Z_UP * 2.95, Vector((9.2, 2.2, 0.14)), byw, M["dark"], 2.0)
    add_uv_box(ab, bh_p - bv * 0.95 + Z_UP * 1.75, Vector((8.8, 0.08, 2.2)), byw, M["glass"], 2.0)
    # ONE authentic cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (bu, cantilever +bv toward live Tram 4 tracks!)
    kdfi.add_kvg_dfi_pole(
        ab, bh_p + bu * 7.2 - bv * 0.95 + Z_UP * 0.57, bu, +bv,
        lambda c, fd, w, h, th: add_w22_sign(ab, c, fd, w, h, "tram4_helsa", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.08, cab_h=0.88,
    )

    # Authentic Yellow German "[ 7 ] Kaufungen * Kassel / Hess. Lichtenau * Eisenach" B 7 Signboard!
    p_b7 = fr.terrain_pt(19772.0, -686.0, 0.05)
    for ms in (-1.4, +1.4):
        ab.add_cyl(p_b7 + Vector((ms, 0.0, -0.5)), p_b7 + Vector((ms, 0.0, 3.2)), 0.09, 0.09, 6, M["galv"])
    add_w22_sign(ab, p_b7 + Z_UP * 4.25, Vector((0.0, -1.0, 0.0)), 4.2, 2.2, "b7_helsa_sign", M["atlas"], M["galv"], 0.12, double_sided=True)

    # Historic Rathaus Helsa (Berliner Str. 16 @ 19992.2, -652.5) + 10 RICH 3D HESSIAN FACHWERK HOUSES!
    RHX, RHZ = 19992.2, -652.5
    rh_yaw = math.radians(15.0)
    rv_rh = Vector((-math.sin(rh_yaw), math.cos(rh_yaw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg4, RHX, RHZ, 28.0, 14.5, rh_yaw, 9.4, 5.2, M, M["oak_red"], M["cream"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg4.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 13.5, rh_b + Z_UP * 18.0, 1.7, 1.5, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 18.0, rh_b + Z_UP * 21.2, 1.7, 0.12, 8, M["copper_tq"])
    # Mount Rathaus Helsa signs strictly proud of the 15-deg rotated Fachwerk walls on BOTH S (-rv_rh) & N (+rv_rh) facades!
    add_w22_sign(ab, rh_b - rv_rh * 7.65 + Z_UP * 7.6, -rv_rh, 10.5, 2.2, "rathaus_helsa", M["atlas"], M["oak_red"], 0.14)
    add_w22_sign(ab, rh_b + rv_rh * 7.65 + Z_UP * 7.6, +rv_rh, 10.5, 2.2, "rathaus_helsa", M["atlas"], M["oak_red"], 0.14)

    hero_fw_h = [
        (19874.0, -686.0, 22.0, 11.2,   8.0, 7.6, 4.2, M["oak_dk"],  M["white"]),
        (19842.0, -686.0, 20.0, 10.8,  -4.0, 7.4, 4.0, M["oak_red"], M["cream"]),
        (19806.0, -688.0, 22.0, 11.5,   6.0, 7.6, 4.2, M["oak_dk"],  M["ochre"]),
        (19866.0, -648.0, 22.0, 11.0,  -6.0, 7.4, 4.2, M["oak_red"], M["white"]),
        (19836.0, -799.6, 24.0, 12.2,  -9.3, 7.6, 4.4, M["oak_dk"],  M["cream"]),
        (19755.7, -737.5, 24.0, 11.8,  17.0, 7.6, 4.2, M["oak_red"], M["cream"]),
        (19759.2, -765.5, 22.0, 11.5, -77.2, 7.4, 4.2, M["oak_dk"],  M["white"]),
        (19952.0, -708.0, 22.0, 11.2,  24.0, 7.6, 4.2, M["oak_red"], M["ochre"]),
        (20022.0, -692.0, 24.0, 11.8,  16.0, 7.4, 4.2, M["oak_dk"],  M["cream"]),
        (19896.0, -748.0, 24.0, 11.5,  -8.0, 7.6, 4.2, M["oak_dk"],  M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_h:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=(fl >= 24.0))

    # Surrounding Lossetal village homes inside tight mask [19595..20060, -845..-575]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (19595.0 <= bcx <= 20060.0 and -845.0 <= bcz <= -575.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (NCX, NCZ, 26.0), (RHX, RHZ, 24.0), (19640.0, -742.0, 26.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 17.5 for (hx, hz, *_) in hero_fw_h):
            continue
        d_tr, _, _ = nearest_line_info(s4_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 65.0:
            continue
        add_compact_village_house(ab, fr, tg4, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HLS] Built 1:1 Nikolaikirche Helsa + Tram 4 Helsa Bahnhof + B 7 Sign + Rathaus + 10 Hero Fachwerk + {built} homes", flush=True)
    return export_w22_glb(ab, mats, "Helsa_Lossetal_Tram4", "helsa_lossetal_tram4")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w22_data = json.load(open(os.path.join(SCRIPT_DIR, "wave22_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_mattenberg.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_jungfernkopf.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_philippinenhof.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_helsa.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_mattenberg_tram3",            lambda: build_mattenberg_tram3(w22_data["mattenberg"], tg1)),
        ("kassel_philippinenhof_jungfernkopf", lambda: build_jungfernkopf_rt4(w22_data["jungfernkopf"], tg2)),
        ("kassel_philippinenhof_warteberg",    lambda: build_philippinenhof_warteberg(w22_data["philippinenhof"], tg3)),
        ("helsa_lossetal_tram4",               lambda: build_helsa_lossetal(w22_data["helsa"], tg4)),
    ]

    print("\n=== BUILDING WAVE 22: MATTENBERG TRAM 3 + JUNGFERNKOPF RT4 + PHILIPPINENHOF + HELSA TRAM 4 ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 22 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")

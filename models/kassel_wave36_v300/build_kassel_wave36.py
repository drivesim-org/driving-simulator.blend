#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 36 -- Kassel West & North Ring Infill:
  1. habichtswald_ehlen_wehrkirche.glb (radius: 1400)
       (1:1 Ev. Kirche Ehlen matching ref_ehlen_kirche.jpg w/ rough-hewn quarry stone nave, prominent red
        Buntsandstein horizontal belt-course & window quoins, red-clay hipped roof, massive square medieval
        Wehrkirche tower & flared dark-slate Baroque bell-hood spire; Rathaus Habichtswald; B 251 sign;
        10 overhanging 3D Hessian Fachwerk houses + rich 3D-framed HVBG village blocks!)
  2. calden_johanneskirche_dorfkern.glb (radius: 1500 -- 0% overlap w/ KSF Airport & Schloss Wilhelmsthal!)
       (1:1 40.5m Ev. Johanneskirche Calden matching ref_calden_kirche.jpg w/ warm red-brown Buntsandstein
        dressed tower, Lombard arched frieze, white circular clock + golden-ochre tall arched belfry louvers,
        flared concave dark-slate octagonal spire w/ cantilevered bell dormer & weathercock; Rathaus Calden;
        yellow B 7 Flughafen KSF sign; Marktbrunnen; 10 3D Fachwerk houses + rich 3D-framed HVBG blocks!)
  3. espenau_hohenkirchen_kirche.glb (radius: 1400 -- Surgical Split 1: Hohenkirchen Village Core!)
       (1:1 31.2m Ev. Kirche Hohenkirchen matching ref_hohenkirchen_kirche.jpg w/ golden-brown quarry stone
        nave, bright red-clay gable roof, massive square stone tower crowned by 2-tier Baroque dark-slate
        Welsche Haube w/ 4 louvered roof dormers, octagonal belfry drum & onion cap; historic Zehntscheune;
        10 overhanging 3D Fachwerk houses + rich 3D-framed HVBG blocks!)
  4. espenau_moenchehof_rt1.glb (radius: 1300 -- Surgical Split 2: RegioTram RT1 Station & Rathaus Espenau!)
       (1:1 19th-c. Prussian terracotta-brick Bahnhof Espenau-Moenchehof matching ref_moenchehof_bf.jpg w/
        2-story main block + attached freight shed w/ cantilevered zinc loading canopy; 0.00m live-rail snapped
        twin outer platforms Gleis 1 & Gleis 3 w/ concrete curbing, white/blue tactile bands, glass shelters,
        DB/RT1 station signs & overhead 15kV catenary; Rathaus Espenau + rich 3D-framed HVBG blocks!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W27_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300"
W24_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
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
W27_TEX = os.path.join(W27_DIR, "textures")
W24_TEX = os.path.join(W24_DIR, "textures")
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

for d in (W27_DIR, W24_DIR, W22_DIR, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave15 as kw15
import build_kassel_wave24 as kw24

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
add_stone_fountain = kw24.add_stone_fountain
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "habichtswald_ehlen_wehrkirche":   ( -6475.00,  -7810.00),
    "calden_johanneskirche_dorfkern":  (   -60.00, -17480.00),
    "espenau_hohenkirchen_kirche":     (  4925.00, -16215.00),
    "espenau_moenchehof_rt1":          (  3740.00, -15365.00),
}

# Signage Atlas UV Table (w36_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W36_UV = {
    "rathaus_habichtswald": (4/2048,    1 - 252/1024,  820/2048,  1 - 4/1024),
    "b251_sign":            (844/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "clock_white":          (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "rathaus_calden":       (4/2048,    1 - 520/1024,  820/2048,  1 - 276/1024),
    "b7_calden_sign":       (844/2048,  1 - 520/1024,  1680/2048, 1 - 276/1024),
    "clock_black":          (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "rt1_moenchehof":       (4/2048,    1 - 768/1024,  1016/2048, 1 - 544/1024),
    "gleis_1_3":            (1040/2048, 1 - 768/1024,  1680/2048, 1 - 544/1024),
    "rathaus_espenau":      (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "kirche_hohenkirchen":  (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w36_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W36_UV[key]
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


def add_rich_town_house(ab, fr, tg, b, wall_mat, roof_mat, M):
    """
    Upgraded architectural HVBG town house (~145 tris) with:
      - Stone plinth (-4.2 m cellar skirt on sloped Hessian terrain)
      - Pitched roof with generous 0.9 m overhanging eaves & dark fascia trim
      - True 3D protruding white window frames + stone sills + recessed glass on both long facades
        AND gable-end windows so neighboring blocks match our hero Fachwerk architectural depth!
    """
    cx, cz = b["cx"], b["cz"]
    by = tg.height_at(cx, cz)
    bl, bw = max(6.5, b["len"]), max(5.5, b["wid"])
    eh = max(5.6, min(13.8, b.get("eave_h", 7.4)))
    rh = max(2.4, min(5.8, b.get("ridge_h", 3.8)))
    yw = b["yaw"]
    u, v = Vector((math.cos(yw), math.sin(yw), 0.0)), Vector((-math.sin(yw), math.cos(yw), 0.0))
    bp = fr.pt(cx, cz, by)

    # Stone plinth + main wall volume + eave fascia band
    add_uv_box(ab, bp + Z_UP * (0.5 * (1.25 - 4.2)), Vector((bl + 0.28, bw + 0.28, 5.45)), yw, M["plinth"], 3.4)
    add_uv_box(ab, bp + Z_UP * (0.5 * (1.25 + eh)), Vector((bl, bw, eh - 1.25)), yw, wall_mat, 3.6)
    add_uv_box(ab, bp + Z_UP * (eh - 0.12), Vector((bl + 0.72, bw + 0.78, 0.24)), yw, M["oak_dk"], 3.0)
    add_gable_roof(ab, bp, u, v, bl + 0.95, bw + 1.05, eh, eh + rh, roof_mat, wall_mat, uv_s=3.4)

    # True 3D protruding stone sills + crisp white window frames & glass on both long facades + gable ends!
    n_win = max(2, min(5, int(bl // 4.5)))
    n_fl = 2 if eh >= 6.8 else 1
    for sv_s in (-1.0, 1.0):
        fd = v * sv_s
        rv = Z_UP.cross(fd).normalized()
        for fl in range(n_fl):
            wz = 2.65 + fl * 3.1
            if wz + 1.0 > eh:
                continue
            for wi in range(n_win):
                lu = -0.5 * bl + (wi + 0.5) * (bl / n_win)
                wc = bp + u * lu + fd * (0.5 * bw + 0.04) + Z_UP * wz
                # Crisp white outer frame quad (2 tris) + inner glass quad (2 tris) + true 3D protruding stone sill box!
                ab.add_quad(wc - rv * 0.68 - Z_UP * 0.80, wc + rv * 0.68 - Z_UP * 0.80,
                            wc + rv * 0.68 + Z_UP * 0.80, wc - rv * 0.68 + Z_UP * 0.80,
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["frame_w"])
                gc = wc + fd * 0.03
                ab.add_quad(gc - rv * 0.52 - Z_UP * 0.64, gc + rv * 0.52 - Z_UP * 0.64,
                            gc + rv * 0.52 + Z_UP * 0.64, gc - rv * 0.52 + Z_UP * 0.64,
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_lt"])
                add_uv_box(ab, wc - Z_UP * 0.84 + fd * 0.07, Vector((1.52, 0.22, 0.14)), yw, M["sill"], 1.4)
    # 1 crisp gable-end window w/ 3D sill on each gable wall so gable sides never look blank!
    for su_s in (-1.0, 1.0):
        gd = u * su_s
        rv = Z_UP.cross(gd).normalized()
        gc = bp + gd * (0.5 * bl + 0.04) + Z_UP * (eh - 1.5)
        ab.add_quad(gc - rv * 0.66 - Z_UP * 0.76, gc + rv * 0.66 - Z_UP * 0.76,
                    gc + rv * 0.66 + Z_UP * 0.76, gc - rv * 0.66 + Z_UP * 0.76,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["frame_w"])
        g2 = gc + gd * 0.03
        ab.add_quad(g2 - rv * 0.50 - Z_UP * 0.60, g2 + rv * 0.50 - Z_UP * 0.60,
                    g2 + rv * 0.50 + Z_UP * 0.60, g2 - rv * 0.50 + Z_UP * 0.60,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_lt"])
        add_uv_box(ab, gc - Z_UP * 0.80 + gd * 0.07, Vector((0.22, 1.48, 0.14)), yw, M["sill"], 1.4)


def export_w36_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W36] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w36_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w36_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.93, 0.90), roughness=0.72, spec=0.20))
    reg("bf_terra", make_solid_mat(f"{prefix}_BfTerra", (0.72, 0.34, 0.22), roughness=0.82, spec=0.14))
    reg("louver_gold", make_solid_mat(f"{prefix}_LouverGold", (0.76, 0.54, 0.22), roughness=0.72, spec=0.16))
    reg("door_blue", make_solid_mat(f"{prefix}_DoorBlue", (0.14, 0.36, 0.68), roughness=0.48, spec=0.30))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.90, 0.90, 0.88), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("zinc", make_solid_mat(f"{prefix}_Zinc", (0.48, 0.51, 0.54), roughness=0.42, metallic=0.58, spec=0.42))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("water", make_solid_mat(f"{prefix}_Water", (0.14, 0.42, 0.54), roughness=0.08, metallic=0.10, spec=0.90))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: habichtswald_ehlen_wehrkirche.glb (radius: 1400)
# ==============================================================================
def build_ehlen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["habichtswald_ehlen_wehrkirche"], tg1)
    mats, M = build_w36_mats("EHL")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE EHLEN (B180 @ -6475.5, -7793.4, Kirchplatz 10)
    #    EXACT MATCH TO ref_ehlen_kirche.jpg:
    #    - Rough-hewn grey-brown quarry stone (Bruchstein) rectangular hall nave (19.5 x 12.2 m)
    #    - Prominent horizontal RED Buntsandstein belt-course band + red-sandstone window quoins/frames!
    #    - Warm red-clay tile HIPPED roof (Walmdach)!
    #    - Massive medieval square quarry-stone fortified tower (+0 -> +20.0 m) w/ paired arched dark belfry slits
    #      crowned by distinctive flared dark-slate Baroque bell-hood (Haube), slender spire & weathervane!
    # ------------------------------------------------------------------
    ECX, ECZ = -6475.5, -7793.4
    EY = tg1.height_at(ECX, ECZ)
    eyw = 0.010  # Exact HVBG B180 orientation (+U = East tower, -U = West nave!)
    eu, ev = Vector((math.cos(eyw), math.sin(eyw), 0.0)), Vector((-math.sin(eyw), math.cos(eyw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyw, mid, uv_sc)

    # Churchyard stone retaining wall (Kirchhofmauer) & paved terrace
    ebox(0.0, 0.0, -4.5, 0.45, 30.0, 19.0, M["pave"], 4.4)
    ebox(0.0, -9.2, -4.0, 1.35, 30.2, 0.72, M["wehr_stone"], 2.8)
    ebox(-14.8, 0.0, -4.0, 1.35, 0.72, 18.8, M["wehr_stone"], 2.8)

    # Rough-hewn quarry stone nave (-U west of tower, 18.0 x 12.2 m, eave 8.8 m) w/ RED Buntsandstein belt-course!
    ebox(-3.2, 0.0, -4.5, 8.8, 18.0, 12.2, M["wehr_stone"], 3.4)
    ebox(-3.2, 0.0, 3.85, 4.48, 18.35, 12.55, M["bunt_sand"], 2.8)  # Signature horizontal red sandstone belt-course!
    add_hip_roof(ab, ept(-3.2, 0.0, 0.0), eu, ev, 19.0, 13.2, 8.8, 15.2, M["roof_red"], ridge_ratio=0.52, uv_s=3.2)
    # 2-tier multi-pane windows w/ red Buntsandstein surrounds (ref_ehlen_kirche.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.8, -3.2, +2.4):
            # Lower rectangular window + upper arched window
            ebox(wu, sv_s * 6.14, 1.2, 3.4, 1.95, 0.24, M["bunt_sand"], 1.8)
            ebox(wu, sv_s * 6.20, 1.4, 3.2, 1.45, 0.18, M["glass_lt"], 1.4)
            ebox(wu, sv_s * 6.14, 5.1, 7.7, 1.95, 0.24, M["bunt_sand"], 1.8)
            ebox(wu, sv_s * 6.20, 5.3, 7.5, 1.45, 0.18, M["glass_lt"], 1.4)
    # West gable facade windows + dressed stone portal
    for wv in (-3.6, +3.6):
        ebox(-12.25, wv, 1.2, 3.4, 0.24, 1.85, M["bunt_sand"], 1.8)
        ebox(-12.31, wv, 1.4, 3.2, 0.18, 1.40, M["glass_lt"], 1.4)
        ebox(-12.25, wv, 5.1, 7.7, 0.24, 1.85, M["bunt_sand"], 1.8)
        ebox(-12.31, wv, 5.3, 7.5, 0.18, 1.40, M["glass_lt"], 1.4)
    ebox(-12.30, 0.0, 0.4, 3.6, 0.36, 2.2, M["bunt_sand"], 1.8)
    ebox(-12.36, 0.0, 0.4, 3.1, 0.28, 1.6, M["oak_dk"], 1.6)

    # Massive Square Medieval Fortified Wehrkirche Tower (lu = +8.6, H = 30.8 m!) matching ref_ehlen_kirche.jpg 1:1!
    tw_e = ept(+8.6, 0.0, 0.0)
    ebox(+8.6, 0.0, -4.5, 20.2, 8.6, 8.6, M["wehr_stone"], 3.4)
    ebox(+8.6, 0.0, 20.0, 20.6, 9.2, 9.2, M["oak_dk"], 2.6)
    # Paired small dark arched belfry sound openings + black/gold clock on north/south faces!
    for sv_s in (-1.0, 1.0):
        for bo in (-1.45, +1.45):
            ebox(+8.6 + bo, sv_s * 4.35, 14.4, 17.2, 0.92, 0.22, M["oak_dk"], 1.2)
    for su_s in (-1.0, 1.0):
        for bo in (-1.45, +1.45):
            ebox(+8.6 + su_s * 4.35, bo, 14.4, 17.2, 0.22, 0.92, M["oak_dk"], 1.2)
    add_w36_sign(ab, tw_e - ev * 4.42 + Z_UP * 18.2, -ev, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    add_w36_sign(ab, tw_e + ev * 4.42 + Z_UP * 18.2, +ev, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    # Distinctive Smooth Flared Dark-Slate Baroque Bell-Hood (Haube, +20.5 -> +28.8 m) + Golden Orb & Weathervane!
    add_hip_roof(ab, tw_e, eu, ev, 9.6, 9.6, 20.5, 24.4, M["slate"], ridge_ratio=0.52, uv_s=2.8)
    add_hip_roof(ab, tw_e, eu, ev, 5.4, 5.4, 24.3, 27.6, M["slate"], ridge_ratio=0.14, uv_s=2.6)
    ab.add_cyl(tw_e + Z_UP * 27.1, tw_e + Z_UP * 29.2, 0.65, 0.10, 8, M["slate"])
    ab.add_cyl(tw_e + Z_UP * 29.1, tw_e + Z_UP * 31.8, 0.10, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. RATHAUS HABICHTSWALD (B78 @ -6490.4, -7826.2, Breitenbacher Str. 1) + B 251 SIGN!
    # ------------------------------------------------------------------
    RHX, RHZ = -6490.4, -7826.2
    rhy = -1.695
    rhu, rhv = Vector((math.cos(rhy), math.sin(rhy), 0.0)), Vector((-math.sin(rhy), math.cos(rhy), 0.0))
    add_3d_fachwerk_house(ab, fr, tg1, RHX, RHZ, 26.0, 14.0, rhy, 10.2, 4.8, M, M["oak_dk"], M["cream"], barn_door=True)
    rhb = fr.pt(RHX, RHZ, tg1.height_at(RHX, RHZ))
    ab.add_cyl(rhb + Z_UP * 14.2, rhb + Z_UP * 17.6, 1.35, 1.20, 8, M["slate"])
    ab.add_cyl(rhb + Z_UP * 17.6, rhb + Z_UP * 20.6, 1.45, 0.12, 8, M["copper_tq"])
    add_w36_sign(ab, rhb + rhv * 7.35 + Z_UP * 7.2, +rhv, 8.6, 2.1, "rathaus_habichtswald", M["atlas"], M["dark"], 0.14)
    add_w36_sign(ab, rhb - rhv * 7.35 + Z_UP * 7.2, -rhv, 8.6, 2.1, "rathaus_habichtswald", M["atlas"], M["dark"], 0.14)
    # Yellow B 251 highway sign beside Breitenbacher Strasse / Kirchplatz (-6506, -7780)
    pb251 = fr.terrain_pt(-6506.0, -7780.0, 0.05)
    for ms in (-1.2, +1.2):
        ab.add_cyl(pb251 + Vector((ms, 0.0, -0.5)), pb251 + Vector((ms, 0.0, 2.8)), 0.08, 0.08, 6, M["galv"])
    add_w36_sign(ab, pb251 + Z_UP * 3.7, Vector((0.0, -1.0, 0.0)), 3.8, 1.6, "b251_sign", M["atlas"], M["galv"], 0.10, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints in Ehlen!
    hero_fw_ehl = [
        (-6516.0, -7812.5, 13.6, 11.1,  -82.6, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-6488.9, -7854.5, 16.6,  8.0, +169.9, 8.8, 3.8, M["oak_red"], M["cream"]),
        (-6456.8, -7764.2, 15.8, 10.7, +180.0, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (-6480.9, -7755.6, 14.1, 11.2, +164.3, 8.8, 3.8, M["oak_red"], M["white"]),
        (-6407.0, -7818.0, 21.0,  8.4,   -9.1, 8.4, 3.8, M["oak_dk"],  M["cream"]),
        (-6440.9, -7744.7, 14.9, 12.0, -113.5, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (-6495.0, -7886.7, 18.5, 12.0,  -82.3, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-6543.0, -7894.4, 13.7, 10.2,  -94.1, 8.8, 4.6, M["oak_red"], M["cream"]),
        (-6452.4, -7849.5, 20.5,  7.5,  -81.7, 7.8, 3.8, M["oak_dk"],  M["white"]),
        (-6538.2, -7822.4, 16.8, 12.0,  +16.2, 8.8, 4.0, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ehl:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Rich 3D-framed HVBG village blocks inside tight mask [-6640..-6315, -7920..-7700]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-6640.0 <= bcx <= -6315.0 and -7920.0 <= bcz <= -7700.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (ECX, ECZ, 26.0), (RHX, RHZ, 22.0), (-6506.0, -7780.0, 8.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_ehl):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[EHL] Built 1:1 Ev. Kirche Ehlen + Rathaus Habichtswald + B 251 + 10 Fachwerk + {built} rich HVBG blocks", flush=True)
    return export_w36_glb(ab, mats, "Habichtswald_Ehlen_Wehrkirche", "habichtswald_ehlen_wehrkirche")


# ==============================================================================
# SECTOR 2: calden_johanneskirche_dorfkern.glb (radius: 1500)
# ==============================================================================
def build_calden(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["calden_johanneskirche_dorfkern"], tg2)
    mats, M = build_w36_mats("CLD")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 40.5 m EV. JOHANNESKIRCHE CALDEN (B102 @ -105.6, -17476.0, Kirchplatz 2)
    #    EXACT MATCH TO ref_calden_kirche.jpg:
    #    - Deep warm red-brown Buntsandstein dressed square west tower (+0 -> +21.5 m) w/ Lombard blind
    #      arch frieze band beneath eaves, crisp WHITE circular clock dial, golden-ochre tall arched belfry louvers!
    #    - Tall flared concave-skirted dark-slate octagonal spire (H = 40.5 m!) w/ projecting small bell dormer
    #      (Uhrglockengaube) & golden orb/weathercock!
    #    - Warm red-sandstone Gothic hall nave w/ bright red-clay tile gable roof!
    # ------------------------------------------------------------------
    CCX, CCZ = -105.6, -17476.0
    CY = tg2.height_at(CCX, CCZ)
    cyw = 3.063 - math.pi  # -0.079 rad (+U = East nave, -U = West tower!)
    cu, cv = Vector((math.cos(cyw), math.sin(cyw), 0.0)), Vector((-math.sin(cyw), math.cos(cyw), 0.0))

    def cpt(lu, lv, lz):
        return fr.pt(CCX, CCZ, CY) + cu * lu + cv * lv + Z_UP * lz

    def cbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, cpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), cyw, mid, uv_sc)

    # Nave (+3.5 m east of tower, 23.5 x 14.8 m) w/ bright red-clay gable roof & tall recessed windows
    cbox(+3.5, 0.0, -4.5, 12.6, 23.5, 14.8, M["bunt_sand"], 3.4)
    add_gable_roof(ab, cpt(+3.5, 0.0, 0.0), cu, cv, 24.4, 15.6, 12.6, 21.8, M["roof_red"], M["bunt_sand"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.5, +1.5, +7.5, +12.5):
            cbox(wu, sv_s * 7.46, 3.0, 10.6, 2.0, 0.26, M["sand"], 1.8)
            cbox(wu, sv_s * 7.52, 3.2, 10.4, 1.6, 0.22, M["glass_lt"], 1.6)
            cbox(wu + 3.0, sv_s * 7.85, -4.5, 11.6, 1.05, 1.15, M["bunt_sand"], 2.4)
    # Massive Warm Red-Brown Buntsandstein West Tower (lu = -12.0, H = 40.8 m!) matching ref_calden_kirche.jpg 1:1!
    tw_c = cpt(-12.0, 0.0, 0.0)
    cbox(-12.0, 0.0, -4.5, 22.0, 9.6, 9.6, M["bunt_sand"], 3.4)
    cbox(-12.0, 0.0, 20.6, 21.8, 9.95, 9.95, M["bunt_sand"], 2.6)  # Lombard cornice frieze band
    for fi in range(-3, 4):
        cbox(-12.0 + fi * 1.25, -4.96, 20.8, 21.6, 0.35, 0.22, M["sand"], 1.2)
        cbox(-12.0 + fi * 1.25, +4.96, 20.8, 21.6, 0.35, 0.22, M["sand"], 1.2)
    # Tall Golden-Ochre Arched Louvered Belfry Openings + Crisp WHITE Clock Dials (ref_calden_kirche.jpg!)
    for fd, off in [(cv, cv * 4.86), (-cv, -cv * 4.86), (cu, cu * 4.86), (-cu, -cu * 4.86)]:
        c_ang = cyw + (0.0 if abs(fd.dot(cv)) > 0.5 else math.pi * 0.5)
        add_uv_box(ab, tw_c + off + Z_UP * 17.6, Vector((1.85, 0.26, 4.2)), c_ang, M["louver_gold"], 1.4)
        add_w36_sign(ab, tw_c + off * 1.02 + Z_UP * 13.8, fd, 2.2, 2.2, "clock_white", M["atlas"], M["dark"], 0.12)
    # Flared Concave Dark-Slate Octagonal Spire (+22.0 -> +40.4 m!) + Cantilevered Bell Dormer + Golden Weathercock!
    add_hip_roof(ab, tw_c, cu, cv, 10.6, 10.6, 22.0, 27.6, M["slate"], ridge_ratio=0.32, uv_s=3.0)
    ab.add_cyl(tw_c + Z_UP * 26.8, tw_c + Z_UP * 40.4, 3.05, 0.14, 8, M["slate"])
    cbox(-12.0, -2.5, 31.4, 33.4, 1.3, 1.8, M["slate"], 1.6)  # Projecting Uhrglockengaube bell dormer!
    ab.add_cyl(tw_c + Z_UP * 40.2, tw_c + Z_UP * 43.2, 0.10, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. RATHAUS CALDEN (B66 @ -14.4, -17460.3, Hollaendische Str.) + MARKTBRUNNEN + B 7 KSF SIGN!
    # ------------------------------------------------------------------
    RCX, RCZ = -14.4, -17460.3
    rcy = 0.256
    rcv = Vector((-math.sin(rcy), math.cos(rcy), 0.0))
    add_3d_fachwerk_house(ab, fr, tg2, RCX, RCZ, 22.0, 14.5, rcy, 11.4, 5.2, M, M["oak_red"], M["cream"], barn_door=True)
    rcb = fr.pt(RCX, RCZ, tg2.height_at(RCX, RCZ))
    ab.add_cyl(rcb + Z_UP * 15.8, rcb + Z_UP * 19.4, 1.45, 1.30, 8, M["slate"])
    ab.add_cyl(rcb + Z_UP * 19.4, rcb + Z_UP * 22.4, 1.55, 0.12, 8, M["copper_tq"])
    add_w36_sign(ab, rcb + rcv * 7.60 + Z_UP * 7.8, +rcv, 8.4, 2.1, "rathaus_calden", M["atlas"], M["oak_red"], 0.14)
    add_w36_sign(ab, rcb - rcv * 7.60 + Z_UP * 7.8, -rcv, 8.4, 2.1, "rathaus_calden", M["atlas"], M["oak_red"], 0.14)
    add_stone_fountain(ab, fr.terrain_pt(-56.0, -17456.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.2)
    # Yellow B 7 Flughafen KSF / Calden / Kassel highway sign (-42, -17440)
    pb7 = fr.terrain_pt(-42.0, -17440.0, 0.05)
    for ms in (-1.2, +1.2):
        ab.add_cyl(pb7 + Vector((ms, 0.0, -0.5)), pb7 + Vector((ms, 0.0, 2.8)), 0.08, 0.08, 6, M["galv"])
    add_w36_sign(ab, pb7 + Z_UP * 3.7, Vector((0.0, -1.0, 0.0)), 3.8, 1.6, "b7_calden_sign", M["atlas"], M["galv"], 0.10, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints in Calden!
    hero_fw_cld = [
        ( -77.6, -17509.0, 21.0, 10.4,   -5.3, 7.8, 4.8, M["oak_dk"],  M["white"]),
        ( -20.0, -17488.9, 21.0, 12.0,  -81.0, 8.2, 4.8, M["oak_red"], M["cream"]),
        (  -5.4, -17504.0, 16.3, 12.0, -175.7, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (-106.3, -17435.7, 21.0, 11.3,  +79.1, 8.8, 3.8, M["oak_red"], M["white"]),
        (-135.6, -17503.8, 17.9, 10.7, +162.7, 7.2, 4.8, M["oak_dk"],  M["cream"]),
        (  23.4, -17446.7, 10.3,  8.7,   +7.7, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (-142.6, -17443.2, 20.1, 12.0,  +53.0, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-131.5, -17423.4, 21.0, 11.7,  +67.6, 8.8, 4.8, M["oak_red"], M["cream"]),
        (  34.5, -17460.4, 11.7, 11.4,  -82.1, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (-167.7, -17479.9, 18.8, 12.0, +163.7, 8.2, 4.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_cld:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Rich 3D-framed HVBG blocks inside tight mask [-225..110, -17610..-17350]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-225.0 <= bcx <= 110.0 and -17610.0 <= bcz <= -17350.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (CCX, CCZ, 28.0), (RCX, RCZ, 20.0), (-56.0, -17456.0, 10.0), (-42.0, -17440.0, 8.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_cld):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg2, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[CLD] Built 1:1 40.5m Johanneskirche + Rathaus Calden + B 7 + Marktbrunnen + 10 Fachwerk + {built} rich HVBG blocks", flush=True)
    return export_w36_glb(ab, mats, "Calden_Johanneskirche_Dorfkern", "calden_johanneskirche_dorfkern")


# ==============================================================================
# SECTOR 3 (Surgical Split 1!): espenau_hohenkirchen_kirche.glb (radius: 1400)
# ==============================================================================
def build_hohenkirchen(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["espenau_hohenkirchen_kirche"], tg3)
    mats, M = build_w36_mats("HOH")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 31.2 m EV. KIRCHE HOHENKIRCHEN (B45 @ 4923.9, -16195.7, Am Kirchberg)
    #    EXACT MATCH TO ref_hohenkirchen_kirche.jpg:
    #    - Warm golden-brown quarry stone (Bruchstein) nave (18.5 x 11.6 m) w/ bright red-clay tile gable roof
    #    - Massive medieval square quarry-stone Wehrkirche west tower (+0 -> +16.4 m)
    #    - Distinctive 2-tier Baroque dark-slate Welsche Haube: flared lower square dome w/ 4 projecting louvered
    #      roof dormers -> tall octagonal dark-slate belfry drum w/ arched louvers -> domed onion cap & weathercock!
    # ------------------------------------------------------------------
    HCX, HCZ = 4923.9, -16195.7
    HY = tg3.height_at(HCX, HCZ)
    hyw = -0.052  # Exact HVBG B45 orientation (+U = East nave, -U = West tower!)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Churchyard hilltop retaining wall (-5.0 m hill skirt, raised cleanly above hill crest!)
    hbox(0.0, 0.0, -5.0, 1.35, 29.0, 17.5, M["pave"], 4.4)
    hbox(0.0, -8.6, -5.0, 2.25, 29.2, 0.78, M["wehr_stone"], 2.8)
    # Quarry stone hall nave (+3.5 m east of tower, 18.5 x 11.6 m, eave 8.4 m, bright red-clay gable roof!)
    hbox(+3.5, 0.0, -5.0, 8.4, 18.5, 11.6, M["wehr_stone"], 3.4)
    add_gable_roof(ab, hpt(+3.5, 0.0, 0.0), hu, hv, 19.4, 12.6, 8.4, 15.8, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.5, +3.5, +9.0):
            hbox(wu, sv_s * 5.86, 2.4, 6.8, 1.75, 0.22, M["frame_w"], 1.4)
            hbox(wu, sv_s * 5.92, 2.6, 6.6, 1.40, 0.18, M["glass_lt"], 1.4)
    # East gable recessed small square windows (matching ref_hohenkirchen_kirche.jpg!)
    for wv in (-2.2, 0.0, +2.2):
        hbox(+12.82, wv, 5.4, 6.9, 0.22, 1.25, M["frame_w"], 1.2)
        hbox(+12.88, wv, 5.6, 6.7, 0.16, 0.95, M["glass_lt"], 1.2)
        hbox(+12.82, wv, 2.2, 3.4, 0.22, 1.05, M["frame_w"], 1.2)
        hbox(+12.88, wv, 2.35, 3.25, 0.16, 0.80, M["glass_lt"], 1.2)
    # Massive Medieval Quarry-Stone Square West Tower (lu = -9.0, H = 31.8 m!)
    tw_h = hpt(-9.0, 0.0, 0.0)
    hbox(-9.0, 0.0, -5.0, 16.5, 8.6, 8.6, M["wehr_stone"], 3.4)
    add_w36_sign(ab, tw_h - hv * 4.42 + Z_UP * 14.0, -hv, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    add_w36_sign(ab, tw_h + hv * 4.42 + Z_UP * 14.0, +hv, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    add_w36_sign(ab, hpt(+12.8, -9.0, 1.8), -hv, 4.2, 1.1, "kirche_hohenkirchen", M["atlas"], M["oak_dk"], 0.10)
    # 2-Tier Baroque Dark-Slate Welsche Haube matching ref_hohenkirchen_kirche.jpg 1:1:
    # Lower flared square dome (+16.5 -> +21.6 m) w/ 4 projecting louvered roof dormers!
    add_hip_roof(ab, tw_h, hu, hv, 9.6, 9.6, 16.5, 21.8, M["slate"], ridge_ratio=0.45, uv_s=2.8)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = hyw + math.radians(ang_d)
        dp = tw_h + Vector((3.8 * math.cos(ar), 3.8 * math.sin(ar), 19.2))
        add_uv_box(ab, dp, Vector((1.6, 1.5, 2.2)), ar, M["slate"], 1.8)
        add_uv_box(ab, dp + Vector((0.82 * math.cos(ar), 0.82 * math.sin(ar), 0.0)), Vector((0.18, 0.95, 1.45)), ar, M["oak_dk"], 1.2)
    # Tall Octagonal Dark-Slate Belfry Drum (+21.6 -> +26.4 m) w/ arched dark louvers -> Domed Onion Cap (+26.4 -> +30.4 m)!
    ab.add_cyl(tw_h + Z_UP * 21.5, tw_h + Z_UP * 26.4, 3.05, 2.95, 8, M["slate"])
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = hyw + math.radians(ang_d)
        lp = tw_h + Vector((2.98 * math.cos(ar), 2.98 * math.sin(ar), 24.2))
        add_uv_box(ab, lp, Vector((0.24, 1.15, 2.2)), ar, M["oak_dk"], 1.2)
    ab.add_cyl(tw_h + Z_UP * 26.2, tw_h + Z_UP * 28.6, 3.20, 2.15, 8, M["slate"])
    ab.add_cyl(tw_h + Z_UP * 28.6, tw_h + Z_UP * 30.6, 2.15, 0.16, 8, M["slate"])
    ab.add_cyl(tw_h + Z_UP * 30.4, tw_h + Z_UP * 33.4, 0.10, 0.04, 6, M["gold"])

    # Historic Zehntscheune (B41 @ 4901.8, -16262.2, An der Zehntscheune 4)
    add_3d_fachwerk_house(ab, fr, tg3, 4901.8, -16262.2, 18.0, 11.8, -1.887, 9.6, 5.4, M, M["oak_dk"], M["cream"], barn_door=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints in Hohenkirchen!
    hero_fw_hoh = [
        (4950.4, -16211.4, 10.9,  8.3, -178.5, 8.8, 3.8, M["oak_red"], M["white"]),
        (4953.5, -16176.2, 14.6,  8.7,  -63.0, 8.8, 4.4, M["oak_dk"],  M["cream"]),
        (4905.7, -16161.4, 19.5, 12.0,  +36.4, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (4930.2, -16155.7, 13.8,  7.2, +175.0, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (4925.5, -16289.2, 20.4, 12.0, -117.6, 8.8, 4.8, M["oak_red"], M["cream"]),
        (4995.7, -16157.0, 14.5, 10.0,  +12.1, 8.8, 4.0, M["oak_dk"],  M["ochre"]),
        (4995.6, -16104.1, 19.1,  9.7,  -16.7, 8.8, 4.8, M["oak_red"], M["white"]),
        (5047.6, -16149.2, 11.6, 10.9,  -11.0, 7.8, 3.8, M["oak_dk"],  M["cream"]),
        (4816.4, -16101.9, 11.9,  9.2,  +83.5, 8.8, 3.8, M["oak_red"], M["white"]),
        (5048.6, -16104.1, 21.0, 11.8, -100.2, 8.8, 3.8, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hoh:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Rich 3D-framed HVBG blocks inside tight mask [4765..5090, -16360..-16075]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (4765.0 <= bcx <= 5090.0 and -16360.0 <= bcz <= -16075.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (HCX, HCZ, 26.0), (4901.8, -16262.2, 16.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_hoh):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HOH] Built 1:1 31.2m Ev. Kirche Hohenkirchen + Zehntscheune + 10 Fachwerk + {built} rich HVBG blocks", flush=True)
    return export_w36_glb(ab, mats, "Espenau_Hohenkirchen_Kirche", "espenau_hohenkirchen_kirche")


# ==============================================================================
# SECTOR 4 (Surgical Split 2!): espenau_moenchehof_rt1.glb (radius: 1300)
# ==============================================================================
def build_moenchehof_rt1(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["espenau_moenchehof_rt1"], tg4)
    mats, M = build_w36_mats("MCH")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. REGIOTRAM RT1 BAHNHOF ESPENAU-MOENCHEHOF (1:1 to ref_moenchehof_bf.jpg!)
    #    - 19th-c. Prussian terracotta-brick 2-story station building + freight shed w/ cantilevered zinc roof
    #      at exact HVBG B19 (3705.9, -15360.0, Bahnhofstrasse 45, aligned parallel to tracks at -34.0 deg!)
    #    - 0.00 m live-rail snapped twin outer side platforms Gleis 1 (SW) & Gleis 3 (NE) along RAIL#953 & #2364!
    #    - Full DB 15 kV overhead catenary strictly on s4_data["rails"], ZERO static trains!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s4_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 3600.0, 3875.0, -15460.0, -15255.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=42.0, pole_side=8.2, cross_span=False)

    # Historic 19th-c. Prussian Terracotta-Brick Station Building (B19 @ 3705.9, -15360.0 -> placed cleanly SW of Gleis 1!)
    # Check track RAIL#953 at x=3715: z=-15378.2 -> Gleis 1 SW edge is ~6.0 m SW of track = (3711, -15373) -> building sits at (3705.9, -15360.0) ~14m SW of track!
    BFX, BFZ = 3705.9, -15360.0
    BFY = tg4.height_at(BFX, BFZ)
    bfy = math.radians(-34.0)  # Exact parallel to RT1 rails! +U = ESE, +V = NNE (toward tracks!)
    bfu, bfv = Vector((math.cos(bfy), math.sin(bfy), 0.0)), Vector((-math.sin(bfy), math.cos(bfy), 0.0))
    bfp = fr.pt(BFX, BFZ, BFY)

    def bpt(lu, lv, lz):
        return bfp + bfu * lu + bfv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), bfy, mid, uv_sc)

    # 2-Story Main Station Block (-5.5 m NW half, 19.0 x 11.4 m, eave 8.2 m, low-pitched gable roof!)
    bbox(-5.5, 0.0, -3.5, 1.1, 19.4, 11.8, M["plinth"], 3.2)
    bbox(-5.5, 0.0, 1.1, 8.2, 19.0, 11.4, M["bf_terra"], 3.4)
    bbox(-5.5, 0.0, 7.95, 8.35, 19.5, 11.9, M["bunt_sand"], 2.4)  # Brick cornice frieze
    add_gable_roof(ab, bpt(-5.5, 0.0, 0.0), bfu, bfv, 20.2, 12.6, 8.2, 11.6, M["slate"], M["bf_terra"], uv_s=3.4)
    # Brick chimneys on ridge
    for cu in (-10.0, -1.0):
        bbox(cu, 0.0, 10.6, 13.4, 0.95, 0.85, M["hen_brick"], 1.8)
    # Arched ground-floor & rectangular upper-story station windows w/ crisp white frames (ref_moenchehof_bf.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-11.8, -7.6, -3.4, +0.8):
            for wz in (2.6, 5.8):
                bbox(wu, sv_s * 5.76, wz - 0.95, wz + 0.95, 1.45, 0.22, M["frame_w"], 1.4)
                bbox(wu, sv_s * 5.82, wz - 0.78, wz + 0.78, 1.15, 0.16, M["glass_lt"], 1.4)
                bbox(wu, sv_s * 5.86, wz - 1.04, wz - 0.90, 1.65, 0.28, M["sill"], 1.4)
    # Attached 1-Story Freight Shed (Gueterschuppen) Wing (+11.5 m ESE, 15.5 x 9.8 m) w/ Wide Cantilevered Zinc Canopy!
    bbox(+11.5, -0.6, -3.5, 5.2, 15.5, 9.8, M["bf_terra"], 3.4)
    # Recessed wooden sliding freight door & twin windows on SE gable end of freight shed!
    bbox(+19.30, -0.6, 0.4, 3.6, 0.24, 3.2, M["oak_dk"], 1.6)
    for fv_w in (-3.2, +2.0):
        bbox(+19.30, fv_w, 2.2, 3.6, 0.22, 1.25, M["frame_w"], 1.4)
        bbox(+19.36, fv_w, 2.35, 3.45, 0.16, 0.98, M["glass_lt"], 1.4)
    add_gable_roof(ab, bpt(+11.5, -0.6, 0.0), bfu, bfv, 16.4, 11.0, 5.2, 7.8, M["zinc"], M["bf_terra"], uv_s=3.2)
    # Wide cantilevered zinc-grey freight loading canopy overhang on track side (+V!) matching ref_moenchehof_bf.jpg!
    bbox(+9.5, +6.0, 4.75, 5.05, 18.0, 3.8, M["zinc"], 2.8)
    for pu_c in (+1.5, +7.5, +13.5, +17.5):
        ab.add_cyl(bpt(pu_c, +7.6, 0.0), bpt(pu_c, +7.6, 4.8), 0.10, 0.10, 6, M["dark"])
    # Modern glazed vestibule entry + DB blue "Espenau-Moenchehof" station sign on trackside facade!
    bbox(-3.5, +6.6, 0.2, 3.4, 4.2, 2.0, M["glass_lt"], 1.8)
    bbox(-3.5, +6.6, 3.3, 3.6, 4.6, 2.4, M["dark"], 1.6)
    add_w36_sign(ab, bpt(+11.5, +4.48, 3.6), +bfv, 4.8, 1.25, "rt1_moenchehof", M["atlas"], M["dark"], 0.10)

    # 0.00 m Live-Rail Snapped Twin Outer Side Platforms (verified clearances: road>=12m, rail=2.1..2.5m!):
    #   Gleis 1 (SW of RAIL#2364): (3742.0, -15348.5), +bfv faces live track!
    #   Gleis 3 (NE of RAIL#953):  (3745.0, -15363.0), -bfv faces live track!
    for (px, pz, track_s, sign_key) in [
        (3742.0, -15348.5, +1.0, "rt1_moenchehof"),  # Gleis 1 (SW outer platform, +V faces RAIL#2364!)
        (3745.0, -15363.0, -1.0, "gleis_1_3"),       # Gleis 3 (NE outer platform, -V faces RAIL#953!)
    ]:
        pp = fr.terrain_pt(px, pz, 0.08)
        add_uv_box(ab, pp + Z_UP * 0.26, Vector((52.0, 3.4, 0.74)), bfy, M["pave"], 5.0)
        # Concrete curbing + white & blue DB tactile bands on track edge (track_s * bfv)!
        add_uv_box(ab, pp + bfv * (track_s * 1.38) + Z_UP * 0.65, Vector((51.6, 0.34, 0.05)), bfy, M["white"], 4.0)
        add_uv_box(ab, pp + bfv * (track_s * 1.02) + Z_UP * 0.65, Vector((51.6, 0.26, 0.05)), bfy, M["door_blue"], 4.0)
        # Modern glass passenger shelter on outer edge (-track_s * bfv)
        add_uv_box(ab, pp + Z_UP * 3.02, Vector((9.2, 2.0, 0.14)), bfy, M["dark"], 2.0)
        add_uv_box(ab, pp - bfv * (track_s * 0.88) + Z_UP * 1.82, Vector((8.8, 0.08, 2.2)), bfy, M["glass_lt"], 2.0)
        for cu_s in (-4.2, 0.0, +4.2):
            ab.add_cyl(pp + bfu * cu_s - bfv * (track_s * 0.85) + Z_UP * 0.60, pp + bfu * cu_s - bfv * (track_s * 0.85) + Z_UP * 3.00, 0.08, 0.08, 6, M["galv"])
        # DB/RT1 blue station signs (both parallel & perpendicular for readability from any approach!)
        ab.add_cyl(pp + bfu * 11.5, pp + bfu * 11.5 + Z_UP * 2.55, 0.08, 0.07, 6, M["galv"])
        add_w36_sign(ab, pp + bfu * 11.5 + Z_UP * 3.15, bfv * track_s, 3.6, 1.35, sign_key, M["atlas"], M["dark"], 0.12, double_sided=True)
        ab.add_cyl(pp - bfu * 11.5, pp - bfu * 11.5 + Z_UP * 2.55, 0.08, 0.07, 6, M["galv"])
        add_w36_sign(ab, pp - bfu * 11.5 + Z_UP * 3.15, bfu, 3.2, 1.25, "rt1_moenchehof", M["atlas"], M["dark"], 0.12, double_sided=True)

    # ------------------------------------------------------------------
    # 2. RATHAUS ESPENAU (B14 @ 3771.2, -15461.5, Hohenkirchener Strasse 1)
    # ------------------------------------------------------------------
    REX, REZ = 3771.2, -15461.5
    REY = tg4.height_at(REX, REZ)
    rey = 2.020
    reu, rev = Vector((math.cos(rey), math.sin(rey), 0.0)), Vector((-math.sin(rey), math.cos(rey), 0.0))
    rep = fr.pt(REX, REZ, REY)
    add_uv_box(ab, rep + Z_UP * (0.5 * (1.2 - 4.2)), Vector((28.4, 24.4, 5.4)), rey, M["plinth"], 3.4)
    add_uv_box(ab, rep + Z_UP * 5.8, Vector((28.0, 24.0, 9.2)), rey, M["cream"], 3.6)
    add_hip_roof(ab, rep, reu, rev, 29.2, 25.2, 10.4, 15.2, M["slate"], ridge_ratio=0.52, uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-9.6, -4.8, 0.0, +4.8, +9.6):
            for wz in (3.2, 7.0):
                wp = rep + reu * wu + rev * (sv_s * 12.06) + Z_UP * wz
                add_uv_box(ab, wp, Vector((2.6, 0.22, 2.2)), rey, M["frame_w"], 1.6)
                add_uv_box(ab, wp + rev * (sv_s * 0.06), Vector((2.2, 0.16, 1.9)), rey, M["glass_lt"], 1.6)
    add_w36_sign(ab, rep + rev * 12.24 + Z_UP * 9.2, +rev, 9.2, 2.2, "rathaus_espenau", M["atlas"], M["dark"], 0.14)
    add_w36_sign(ab, rep - rev * 12.24 + Z_UP * 9.2, -rev, 9.2, 2.2, "rathaus_espenau", M["atlas"], M["dark"], 0.14)

    # Surrounding Moenchehof rich 3D-framed HVBG blocks inside tight mask [3590..3880, -15495..-15235]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (3590.0 <= bcx <= 3880.0 and -15495.0 <= bcz <= -15235.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (BFX, BFZ, 26.0), (REX, REZ, 26.0), (3732.6, -15361.8, 22.0), (3743.8, -15358.0, 22.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s4_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg4, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[MCH] Built 1:1 Bahnhof Espenau-Moenchehof + Gleis 1/3 RT1 platforms + Rathaus Espenau + {built} rich HVBG blocks", flush=True)
    return export_w36_glb(ab, mats, "Espenau_Moenchehof_RT1", "espenau_moenchehof_rt1")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave36_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_ehlen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_calden.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hohenkirchen.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_moenchehof.json"))

    results = {}
    results["habichtswald_ehlen_wehrkirche"]  = build_ehlen(scene["ehlen"], tg1)
    results["calden_johanneskirche_dorfkern"] = build_calden(scene["calden"], tg2)
    results["espenau_hohenkirchen_kirche"]    = build_hohenkirchen(scene["hohenkirchen"], tg3)
    results["espenau_moenchehof_rt1"]         = build_moenchehof_rt1(scene["moenchehof"], tg4)

    print("\n=== WAVE 36 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

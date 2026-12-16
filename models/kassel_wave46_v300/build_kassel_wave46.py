#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 46 --
Legendary North Hesse Fairytale Castles & 754 m Hoher Meissner Summit (Crossing 250+ Landmarks!):
  1. krukenburg_castle_ruin.glb (radius: 3000 -- Surgical Peak Split, ZERO forest masked!)
       (1:1 1215 Krukenburg matching ref_krukenburg.jpg & sat_krukenburg.jpg: hollow cylindrical 1107 St. Johannes
        cruciform rotunda chapel in warm pink-brown Buntsandstein w/ real open Romanesque windows & semicircular
        east apse barrel vault, 23.5m 1338 Bergfried watchtower, pierced ruined Bishop's Palas gable wall & Ringmauer!)
  2. helmarshausen_altstadt_diemel.glb (radius: 1400 -- 0% overlap w/ Bad Karlshafen & Krukenburg!)
       (1:1 Ev. Kirche Helmarshausen matching ref_helmarshausen.jpg: medieval rough-stone fortified west tower
        with SIGNATURE 5-STEP CROW-STEP GABLES (Treppengiebel), dark-slate Romanesque hall nave, Kirchhofmauer,
        10 overhanging 3D Hessian Fachwerk houses + ~75 rich 3D-silled HVBG Helmarshausen homes!)
  3. burg_ludwigstein_werra.glb (radius: 3000 -- Tight hilltop-only mask above B 27 & Werra!)
       (1:1 1415 Jugendburg Ludwigstein matching ref_ludwigstein_color.jpg & sat_ludwigstein.jpg: towering 34.5m
        cylindrical dark-sandstone Bergfried w/ conical dark-slate Kegeldach spire, twin bright red-clay Palas wings
        w/ overhanging courtyard Fachwerk & freestanding stone chimney, youth-castle hostel wing, dark-slate hall,
        Hessian red-white banner flagpole & -11.5m cliff bastion skirts!)
  4. schloss_berlepsch_neogothic.glb (radius: 3000 -- Tight hilltop-only mask near Witzenhausen!)
       (1:1 1369 Schloss Berlepsch matching ref_berlepsch.jpg: massive reddish-brown Buntsandstein hilltop palace
        & cliffside bastion w/ -11.5m rock skirts, SIGNATURE OVERHANGING BLACK-AND-WHITE 3D FACHWERK UPPER GALLERY,
        large round left corner tower & slender right turret w/ 3D Fachwerk rings & conical dark-slate spires,
        crenellated circular sandstone Bergfried watchtower w/ Zinnenkranz battlements, gatehouse & Vorburg!)
  5. hoher_meissner_sender_754m.glb (radius: 4500 -- North Hesse's Highest 754m Summit Landmark!)
       (1:1 Sender Hoher Meissner matching ref_meissner.jpg & sat_meissner.jpg: iconic 165m Main Mast 1 & 98m
        Secondary Mast 3 in alternating bright aviation-red & white steel bands w/ circular dish platforms,
        taut steel guy wires strictly clear of the live summit road, glowing aviation beacons, HR Sendehaus w/
        dark green-slate hipped roofs, white transmitter hall & Berggasthof Hoher Meissner!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W24_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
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

for d in (W36_DIR, W24_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36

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
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "krukenburg_castle_ruin":         (  3775.00, -42252.00),
    "helmarshausen_altstadt_diemel":  (  3695.00, -41990.00),
    "burg_ludwigstein_werra":         ( 35365.00,  -8010.00),
    "schloss_berlepsch_neogothic":    ( 29905.00, -16205.00),
    "hoher_meissner_sender_754m":     ( 31160.00,   4860.00),
}

# Signage Atlas UV Table (w46_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W46_UV = {
    "krukenburg":     (4/2048,    1 - 240/1024,   980/2048, 1 - 4/1024),
    "helmarshausen":  (1004/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":    (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "ludwigstein":    (4/2048,    1 - 500/1024,   980/2048, 1 - 264/1024),
    "berlepsch":      (1004/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "hessian_flag":   (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "meissner":       (4/2048,    1 - 760/1024,  1220/2048, 1 - 524/1024),
    "berggasthof":    (1244/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "b27_ludwig":     (4/2048,    1 - 1016/1024,  980/2048, 1 - 784/1024),
    "abtei_helmar":   (1004/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w46_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W46_UV[key]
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


def add_uv_cyl(ab, p0: Vector, p1: Vector, r0: float, r1: float, segs: int, mat_id: int, uv_scale: float = 3.2):
    """Vertical cylinder/frustum with crisp world-metric side UVs so coursed castle stone renders sharp on round towers!"""
    dz = p1.z - p0.z
    if abs(dz) < 1e-4:
        return
    h_uv = abs(dz) / uv_scale
    circ = 2.0 * math.pi * max(r0, r1, 0.1)
    u_step = (circ / segs) / uv_scale
    ring0, ring1 = [], []
    for i in range(segs):
        a = i * (2.0 * math.pi / segs)
        ca, sa = math.cos(a), math.sin(a)
        ring0.append(Vector((p0.x + r0 * ca, p0.y + r0 * sa, p0.z)))
        ring1.append(Vector((p1.x + r1 * ca, p1.y + r1 * sa, p1.z)))
    for i in range(segs):
        j = (i + 1) % segs
        u0, u1 = i * u_step, (i + 1) * u_step
        ab.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(u0, 0.0), (u1, 0.0), (u1, h_uv), (u0, h_uv)], mat_id)
    # Top cap fan if r1 > 0.25
    if r1 > 0.25:
        for i in range(0, segs, 2):
            i1, i2 = (i + 1) % segs, (i + 2) % segs
            ab.add_quad(p1, ring1[i], ring1[i1], ring1[i2], [(0.5, 0.5), (1, 0), (1, 1), (0, 1)], mat_id)


def export_w46_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W46] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w46_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w46_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.95, 0.94, 0.92), roughness=0.62, spec=0.24))
    reg("mast_red", make_solid_mat(f"{prefix}_MastRed", (0.86, 0.11, 0.09), roughness=0.38, spec=0.42))
    reg("mast_white", make_solid_mat(f"{prefix}_MastWhite", (0.96, 0.96, 0.95), roughness=0.38, spec=0.42))
    reg("beacon_red", make_solid_mat(f"{prefix}_BeaconRed", (1.00, 0.14, 0.08), roughness=0.18, spec=0.80))
    reg("green_roof", make_solid_mat(f"{prefix}_GreenRoof", (0.20, 0.30, 0.26), roughness=0.68, spec=0.24))
    reg("timber", make_solid_mat(f"{prefix}_Timber", (0.56, 0.37, 0.20), roughness=0.76, spec=0.18))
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
# SECTOR 1 (Surgical Peak Split): krukenburg_castle_ruin.glb (radius: 3000)
# ==============================================================================
def build_krukenburg(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["krukenburg_castle_ruin"], tg1)
    mats, M = build_w46_mats("KRK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1107 ST. JOHANNES CRUCIFORM ROTUNDA CHAPEL RUIN (3772.2, -42248.2)
    #    EXACT MATCH TO ref_krukenburg.jpg & sat_krukenburg.jpg:
    #    - Hollow cylindrical warm pinkish-brown Buntsandstein rubble masonry rotunda (R=8.4m, H=15.0m)
    #      built from 16 segmented wall piers w/ REAL OPEN SEE-THROUGH ROUND-ARCHED ROMANESQUE WINDOWS!
    #    - Dramatic open semicircular barrel-vaulted East Apse arch + cruciform stub walls!
    # ------------------------------------------------------------------
    RCX, RCZ = 3772.2, -42248.2
    RY = tg1.height_at(RCX, RCZ)
    rc = fr.pt(RCX, RCZ, RY)

    # Massive hilltop stone plinth (-10.5 m cliff skirt!)
    add_uv_cyl(ab, rc - Z_UP * 10.5, rc + Z_UP * 0.4, 11.2, 10.6, 16, M["bunt_sand"], 3.4)
    # 16-segment hollow cylindrical rotunda wall (R=7.8m, thickness=1.5m, H=14.8m) w/ REAL PIERCED WINDOWS!
    n_seg = 16
    R_rot = 7.8
    seg_w = 2.0 * math.pi * R_rot / n_seg + 0.16
    for i in range(n_seg):
        a = i * (2.0 * math.pi / n_seg)
        p_w = rc + Vector((R_rot * math.cos(a), R_rot * math.sin(a), 0.0))
        # Leave east entrance/apse arch open on segments 0 & 15, and real pierced windows on even segments!
        if i in (0, 15):
            # Apse arch upper wall above z=7.5m -> real see-through barrel arch!
            add_uv_box(ab, p_w + Z_UP * 11.2, Vector((1.55, seg_w, 7.2)), a, M["bunt_sand"], 3.2)
        elif i % 2 == 0:
            # Pierced Romanesque window bay: solid sill (0..8.2) + narrow flanking jambs + lintel (11.8..14.8)!
            add_uv_box(ab, p_w + Z_UP * 4.1, Vector((1.55, seg_w, 8.2)), a, M["bunt_sand"], 3.2)
            add_uv_box(ab, p_w + Z_UP * 13.3, Vector((1.55, seg_w, 3.0)), a, M["bunt_sand"], 3.2)
            tvec = Vector((-math.sin(a), math.cos(a), 0.0))
            for sgn in (-1.0, 1.0):
                add_uv_box(ab, p_w + tvec * (sgn * 1.28) + Z_UP * 10.0, Vector((1.55, 0.56, 3.6)), a, M["bunt_sand"], 2.8)
        else:
            # Full-height solid curved rotunda wall section (-3.0 -> +14.8 m)
            add_uv_box(ab, p_w + Z_UP * 5.9, Vector((1.55, seg_w, 17.8)), a, M["bunt_sand"], 3.2)
    # Semicircular ruined East Apse drum projecting +X from rotunda (matching ref_krukenburg.jpg!)
    ap_c = rc + Vector((8.2, 0.0, 0.0))
    for ai in range(-4, 5):
        aa = math.radians(ai * 20.0)
        p_a = ap_c + Vector((4.6 * math.cos(aa), 4.6 * math.sin(aa), 0.0))
        add_uv_box(ab, p_a + Z_UP * 1.6, Vector((1.2, 1.75, 11.2)), aa, M["bunt_sand"], 3.0)
    # Cruciform South & North transept ruined stub walls (matching ref_krukenburg.jpg foreground!)
    add_uv_box(ab, rc + Vector((0.0, -10.8, 1.0)), Vector((7.6, 5.4, 8.5)), 0.0, M["bunt_sand"], 3.2)
    add_uv_box(ab, rc + Vector((-10.4, 0.0, 1.4)), Vector((5.8, 7.2, 9.2)), 0.0, M["bunt_sand"], 3.2)

    # ------------------------------------------------------------------
    # 2. 1:1 1338 BERGFRIED WATCHTOWER (3798.4, -42254.7, H = 23.8 m!)
    #    Matching sat_krukenburg.jpg (cylindrical stone lookout keep at east ridge end!)
    # ------------------------------------------------------------------
    TCX, TCZ = 3798.4, -42254.7
    tc = fr.terrain_pt(TCX, TCZ, 0.0)
    add_uv_cyl(ab, tc - Z_UP * 11.0, tc + Z_UP * 22.8, 4.9, 4.5, 14, M["bunt_sand"], 3.4)
    add_uv_cyl(ab, tc + Z_UP * 22.5, tc + Z_UP * 23.6, 5.15, 5.15, 14, M["sand"], 2.8)  # Corbelled lookout parapet!
    # 12 crisp crenellation merlons around lookout crown
    for mi in range(12):
        ma = mi * (2.0 * math.pi / 12.0)
        mp = tc + Vector((4.75 * math.cos(ma), 4.75 * math.sin(ma), 24.15))
        add_uv_box(ab, mp, Vector((0.62, 1.35, 1.15)), ma, M["bunt_sand"], 2.0)
    # Dark arrow-slit windows + tall flagpole
    for wa_d in (0.0, 90.0, 180.0, 270.0):
        wa = math.radians(wa_d)
        for wz in (9.5, 16.5):
            wp = tc + Vector((4.65 * math.cos(wa), 4.65 * math.sin(wa), wz))
            add_uv_box(ab, wp, Vector((0.28, 0.65, 1.85)), wa, M["oak_dk"], 1.2)
    ab.add_cyl(tc + Z_UP * 22.5, tc + Z_UP * 29.8, 0.09, 0.05, 6, M["galv"])
    add_w46_sign(ab, tc + Vector((1.5, 0.0, 28.4)), Vector((0.0, -1.0, 0.0)), 2.8, 1.8, "hessian_flag", M["atlas"], M["atlas"], 0.05, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 1:1 RUINED BISHOP'S PALAS GABLE WALL (3788.0, -42272.0)
    #    EXACT MATCH TO ref_krukenburg.jpg LEFT: tall pierced ruined sandstone facade w/ open windows!
    # ------------------------------------------------------------------
    pc = fr.terrain_pt(3786.0, -42270.0, 0.0)
    pyw = math.radians(+18.0)
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))
    # Lower solid basement wall (-10.0 -> +3.5 m)
    add_uv_box(ab, pc - Z_UP * 3.25, Vector((28.0, 1.65, 13.5)), pyw, M["bunt_sand"], 3.4)
    # 5 tall vertical stone window piers rising to jagged ruined heights (12..19.5 m) leaving REAL OPEN WINDOWS!
    pier_heights = [14.2, 17.8, 19.6, 17.2, 13.6]
    for pi, ph in enumerate(pier_heights):
        lu = -12.0 + pi * 6.0
        add_uv_box(ab, pc + pu * lu + Z_UP * (0.5 * (3.5 + ph)), Vector((2.6, 1.65, ph - 3.5)), pyw, M["bunt_sand"], 3.2)
        if pi < 4:
            # Floor lintel bands dividing lower & upper pierced window openings!
            add_uv_box(ab, pc + pu * (lu + 3.0) + Z_UP * 9.0, Vector((3.8, 1.65, 1.45)), pyw, M["bunt_sand"], 2.8)
            if pi in (1, 2):
                add_uv_box(ab, pc + pu * (lu + 3.0) + Z_UP * 15.6, Vector((3.8, 1.65, 1.55)), pyw, M["bunt_sand"], 2.8)
    # Short return gable end walls
    add_uv_box(ab, pc - pu * 13.2 - pv * 5.2 + Z_UP * 2.5, Vector((1.5, 11.2, 13.0)), pyw, M["bunt_sand"], 3.2)

    # Fortified Ringmauer curtain walls around south/west hilltop rim (-10.5 m rock skirts!)
    rm_s = fr.terrain_pt(3773.5, -42228.0, 0.0)
    rm_a = math.radians(+16.0)
    rm_n = Vector((math.sin(rm_a), -math.cos(rm_a), 0.0))  # exact outward SSE normal of Ringmauer!
    add_uv_box(ab, rm_s - Z_UP * 2.8, Vector((66.0, 1.8, 15.2)), rm_a, M["wehr_stone"], 3.6)
    rm_w = fr.terrain_pt(3738.0, -42258.0, 0.0)
    add_uv_box(ab, rm_w - Z_UP * 3.0, Vector((36.0, 1.8, 14.2)), math.radians(-58.0), M["wehr_stone"], 3.6)
    add_w46_sign(ab, rm_s + rm_n * 1.08 + Z_UP * 3.2, rm_n, 5.8, 1.45, "krukenburg", M["atlas"], M["oak_dk"], 0.12)

    print("[KRK] Built 1:1 1215 Krukenburg (pierced St. Johannes rotunda, 23.8m Bergfried, ruined Palas & Ringmauer)", flush=True)
    return export_w46_glb(ab, mats, "Krukenburg_Castle_Ruin", "krukenburg_castle_ruin")


# ==============================================================================
# SECTOR 2: helmarshausen_altstadt_diemel.glb (radius: 1400)
# ==============================================================================
def build_helmarshausen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["helmarshausen_altstadt_diemel"], tg2)
    mats, M = build_w46_mats("HLM")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE HELMARSHAUSEN (Poststrasse 36, 3658.8, -41993.7)
    #    EXACT MATCH TO ref_helmarshausen.jpg:
    #    - Fortified medieval rough-stone west tower topped w/ SIGNATURE 5-STEP CROW-STEP GABLES (Treppengiebel!)
    #    - Steep dark-slate roof tucked between stepped gables + twin arched belfry louvers + black/gold clock!
    #    - Connected rough-stone Romanesque hall nave w/ steep dark-slate roof & side-aisle lean-to!
    #    - Low rough-stone churchyard wall (Kirchhofmauer) + "HELMARSHAUSEN * EV. KIRCHE" plaque!
    # ------------------------------------------------------------------
    KCX, KCZ = 3658.8, -41993.7
    KY = tg2.height_at(KCX, KCZ)
    kyw = -0.012  # exact East-West HVBG orientation (-U = West Treppengiebel tower, +U = East nave!)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Churchyard stone terrace & low rough-stone Kirchhofmauer retaining wall
    kbox(0.0, 0.0, -4.0, 0.65, 34.0, 21.0, M["pave"], 4.4)
    kbox(0.0, -10.3, -4.0, 1.65, 34.4, 0.68, M["wehr_stone"], 3.0)
    kbox(0.0, +10.3, -4.0, 1.65, 34.4, 0.68, M["wehr_stone"], 3.0)

    # Romanesque rough-stone hall nave (+3.5 m east of tower, 18.8 x 11.4 m, dark-slate roof!)
    kbox(+3.5, 0.0, -4.0, 8.6, 18.8, 11.4, M["wehr_stone"], 3.4)
    add_gable_roof(ab, kpt(+3.5, 0.0, 0.0), ku, kv, 19.6, 12.6, 8.6, 16.4, M["slate"], M["wehr_stone"], uv_s=3.4)
    # Lower Romanesque south side-aisle lean-to roof (matching ref_helmarshausen.jpg foreground!)
    kbox(+3.5, -7.0, -4.0, 5.2, 16.5, 3.0, M["wehr_stone"], 3.2)
    add_uv_box(ab, kpt(+3.5, -7.1, 6.4), Vector((17.0, 3.8, 0.28)), kyw, M["slate"], 3.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-1.8, +3.5, +8.8):
            kbox(wu, sv_s * 5.76, 2.8, 6.8, 1.45, 0.24, M["sand"], 1.6)
            kbox(wu, sv_s * 5.82, 3.0, 6.6, 1.10, 0.16, M["glass_lt"], 1.4)

    # Fortified Medieval Stone West Tower (lu = -8.6, 8.2 x 8.2 m, base -> 16.8 m) w/ 5-STEP TREPPENGIEBEL!
    tw = kpt(-8.6, 0.0, 0.0)
    kbox(-8.6, 0.0, -4.0, 16.8, 8.2, 8.2, M["wehr_stone"], 3.2)
    # Twin arched dark-oak belfry louvers on West (-U), North (+V) & South (-V) faces!
    for tv in (-1.75, +1.75):
        kbox(-12.76, tv, 12.4, 15.6, 0.28, 1.45, M["oak_dk"], 1.2)
    for sv_s in (-1.0, 1.0):
        for tu in (-1.75, +1.75):
            kbox(-8.6 + tu, sv_s * 4.16, 12.4, 15.6, 1.45, 0.28, M["oak_dk"], 1.2)
    # SIGNATURE 5-STEP CROW-STEP GABLES (Treppengiebel!) crowning BOTH West (-U) & East (+U) faces (+16.8 -> +23.2 m!)
    for su_g in (-12.35, -4.85):
        for step_i, (sw, sz0, sz1) in enumerate([(8.2, 16.8, 18.2), (6.6, 18.2, 19.6), (5.0, 19.6, 21.0), (3.4, 21.0, 22.3), (1.7, 22.3, 23.4)]):
            kbox(su_g, 0.0, sz0, sz1, 0.72, sw, M["wehr_stone"], 2.8)
            kbox(su_g, 0.0, sz1 - 0.10, sz1 + 0.08, 0.86, sw + 0.14, M["sand"], 2.0)  # Sandstone step coping!
    # Steep dark-slate saddle roof tucked cleanly between the twin Treppengiebel crow-step gables!
    add_gable_roof(ab, tw, ku, kv, 7.2, 8.0, 16.8, 22.4, M["slate"], M["wehr_stone"], uv_s=3.0)
    # Black & gold tower clock + plaque
    add_w46_sign(ab, tw - kv * 4.22 + Z_UP * 10.6, -kv, 1.95, 1.95, "clock_black", M["atlas"], M["dark"], 0.10)
    add_w46_sign(ab, kpt(-4.0, -10.75, 1.45), -kv, 4.6, 1.20, "helmarshausen", M["atlas"], M["oak_dk"], 0.10)

    # 10 Overhanging 3D Hessian Fachwerk Houses along Poststrasse & Steinstrasse (negated world yaw -> true Blender yaw!)
    hero_fw_hlm = [
        (3692.8, -41972.8, 20.8, 13.7,  +86.3, 9.2, 4.0, M["oak_red"], M["cream"]),
        (3710.9, -41978.3, 14.6,  8.6, +179.3, 8.7, 4.2, M["oak_dk"],  M["white"]),
        (3666.9, -41976.5, 20.1, 13.0, -177.0, 9.2, 4.2, M["oak_red"], M["ochre"]),
        (3709.0, -41949.7, 18.1,  7.5, +166.7, 8.8, 3.8, M["oak_dk"],  M["cream"]),
        (3662.4, -41959.6, 22.0, 12.0, -172.5, 9.2, 3.8, M["oak_red"], M["white"]),
        (3693.9, -41933.3, 15.7, 11.2,  +78.9, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (3729.2, -41988.8, 21.0, 12.0,   +7.6, 8.8, 4.6, M["oak_red"], M["cream"]),
        (3715.7, -42008.2, 12.1, 10.0,  -86.0, 7.7, 3.8, M["oak_dk"],  M["white"]),
        (3682.0, -41930.6, 21.0, 10.1,  +79.4, 9.2, 4.4, M["oak_red"], M["cream"]),
        (3733.1, -41947.6, 14.8, 12.0,  +81.3, 8.8, 4.6, M["oak_dk"],  M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hlm:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG Helmarshausen village blocks inside tight mask [3560..3830, -42100..-41880]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (3560.0 <= bcx <= 3830.0 and -42100.0 <= bcz <= -41880.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 25.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_hlm):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 13.0
            b_use["len"] = min(b_use["len"], 25.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HLM] Built 1:1 Ev. Kirche Helmarshausen (5-step Treppengiebel!) + 10 Fachwerk + {built} rich village blocks", flush=True)
    return export_w46_glb(ab, mats, "Helmarshausen_Altstadt_Diemel", "helmarshausen_altstadt_diemel")


# ==============================================================================
# SECTOR 3 (Tight Hilltop Mask): burg_ludwigstein_werra.glb (radius: 3000)
# ==============================================================================
def build_ludwigstein(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["burg_ludwigstein_werra"], tg3)
    mats, M = build_w46_mats("LDW")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1415 JUGENDBURG LUDWIGSTEIN (35362.7, -7989.9, ymin=233.8 m!)
    #    EXACT MATCH TO ref_ludwigstein_color.jpg & sat_ludwigstein.jpg:
    #    - Massive -11.5m stone cliff bastion retaining walls crowning the Werra hilltop
    #    - ICONIC 34.5m CYLINDRICAL DARK-SANDSTONE BERGFRIED KEEP at SW corner w/ dark-slate Kegeldach spire!
    #    - Twin steep bright red-clay Palas wings forming a U-shaped castle courtyard w/ overhanging Fachwerk
    #      galleries, tall freestanding stone chimney on east ridge & Hessian red-white castle banner!
    #    - Adjacent NW hostel wing w/ dormers, East gatehouse & North dark-slate Jugendsaal!
    # ------------------------------------------------------------------
    LCX, LCZ = 35362.7, -7989.9
    LY = tg3.height_at(LCX, LCZ)
    lyw = +0.759  # +43.5 deg Blender yaw matching HVBG main castle (-43.5 deg world!)
    lu, lv = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(x_l, y_l, z_l):
        return fr.pt(LCX, LCZ, LY) + lu * x_l + lv * y_l + Z_UP * z_l

    def lbox(x_l, y_l, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, lpt(x_l, y_l, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    # Massive hilltop cliff bastion terrace (-11.5 m stone retaining skirts!)
    lbox(0.0, 0.0, -11.5, 1.8, 44.5, 27.5, M["wehr_stone"], 3.8)
    lbox(0.0, 0.0, 1.8, 2.2, 43.2, 26.2, M["pave"], 4.4)
    # Perimeter battlement parapet along outer cliff terrace edge
    lbox(0.0, -13.2, 1.8, 3.6, 44.5, 0.95, M["bunt_sand"], 3.0)
    lbox(-21.8, 0.0, 1.8, 3.8, 0.95, 27.5, M["bunt_sand"], 3.0)

    # North-West Main Palas Wing (36.0 x 10.6 m, stone lower stories + overhanging 3D Fachwerk top floor + steep red-clay roof!)
    lbox(0.0, +7.2, -9.0, 11.4, 36.0, 10.6, M["bunt_sand"], 3.4)
    lbox(0.0, +7.2, 11.4, 15.2, 36.6, 11.2, M["white"], 3.2)  # Overhanging Fachwerk upper story!
    for fi in range(11):
        fu = -17.5 + fi * 3.5
        for sv_s in (-5.66, +5.66):
            lbox(fu, +7.2 + sv_s, 11.4, 15.2, 0.24, 0.20, M["oak_dk"], 1.4)
    for sv_s in (-5.66, +5.66):
        lbox(0.0, +7.2 + sv_s, 11.4, 11.72, 36.8, 0.22, M["oak_dk"], 2.0)
        lbox(0.0, +7.2 + sv_s, 14.95, 15.25, 36.8, 0.22, M["oak_dk"], 2.0)
    add_hip_roof(ab, lpt(0.0, +7.2, 0.0), lu, lv, 38.0, 12.6, 15.2, 24.4, M["roof_red"], ridge_ratio=0.68, uv_s=3.4)
    # Recessed castle windows on BOTH facades of North Palas!
    for sv_s in (-1.0, 1.0):
        for wu in (-14.0, -8.4, -2.8, +2.8, +8.4, +14.0):
            for wz0, wz1 in ((4.2, 6.8), (8.0, 10.4), (12.2, 14.4)):
                lbox(wu, +7.2 + sv_s * (5.38 if wz0 < 11.0 else 5.66), wz0, wz1, 1.55, 0.22, M["sand"], 1.5)
                lbox(wu, +7.2 + sv_s * (5.44 if wz0 < 11.0 else 5.72), wz0 + 0.16, wz1 - 0.16, 1.18, 0.16, M["glass"], 1.4)

    # South-East Transverse Palas Wing (11.2 x 22.0 m, red-clay roof + SIGNATURE TALL STONE CHIMNEY + castle windows!)
    lbox(+14.8, -1.8, -9.0, 13.8, 11.2, 22.0, M["bunt_sand"], 3.4)
    for wu in (+11.8, +14.8, +17.8):
        for wz0, wz1 in ((5.0, 7.6), (9.2, 11.8)):
            lbox(wu, -12.88, wz0, wz1, 1.55, 0.24, M["sand"], 1.5)
            lbox(wu, -12.94, wz0 + 0.16, wz1 - 0.16, 1.18, 0.16, M["glass_lt"], 1.4)
    for wv in (-8.5, -2.5, +3.5):
        for wz0, wz1 in ((5.0, 7.6), (9.2, 11.8)):
            lbox(+20.48, wv, wz0, wz1, 0.24, 1.55, M["sand"], 1.5)
            lbox(+20.54, wv, wz0 + 0.16, wz1 - 0.16, 0.16, 1.18, M["glass_lt"], 1.4)
    add_hip_roof(ab, lpt(+14.8, -1.8, 0.0), lv, -lu, 23.4, 12.6, 13.8, 22.8, M["roof_red"], ridge_ratio=0.65, uv_s=3.4)
    # Tall freestanding square stone chimney rising above east roof (matching ref_ludwigstein_color.jpg!)
    lbox(+14.8, -4.5, 18.5, 28.2, 1.85, 1.85, M["sand"], 2.0)

    # South-West Courtyard Wing (w/ crisp recessed castle windows!) + ICONIC 34.8 m CYLINDRICAL DARK-SANDSTONE BERGFRIED KEEP!
    lbox(-5.5, -7.8, -9.0, 11.2, 24.0, 8.8, M["wehr_stone"], 3.4)
    for wu in (-12.5, -7.8, -3.1, +1.6):
        for wz0, wz1 in ((4.8, 7.0), (8.0, 10.2)):
            lbox(wu, -12.26, wz0, wz1, 1.55, 0.24, M["sand"], 1.5)
            lbox(wu, -12.32, wz0 + 0.16, wz1 - 0.16, 1.18, 0.16, M["glass_lt"], 1.4)
    add_hip_roof(ab, lpt(-5.5, -7.8, 0.0), lu, lv, 25.2, 9.8, 11.2, 17.8, M["roof_red"], ridge_ratio=0.72, uv_s=3.4)
    # Towering cylindrical Bergfried at SW corner (-18.2, -5.8) w/ crisp coursed stone UVs rising 34.8 m above hilltop!
    bf = lpt(-18.2, -5.8, 0.0)
    add_uv_cyl(ab, bf - Z_UP * 11.5, bf + Z_UP * 27.2, 4.65, 4.35, 14, M["bunt_sand"], 3.4)
    add_uv_cyl(ab, bf + Z_UP * 26.8, bf + Z_UP * 29.4, 4.75, 4.75, 14, M["bunt_sand"], 3.0)
    for wa_d in range(0, 360, 45):
        wa = math.radians(wa_d)
        wp = bf + Vector((4.78 * math.cos(wa), 4.78 * math.sin(wa), 28.2))
        add_uv_box(ab, wp, Vector((0.26, 0.72, 1.25)), wa, M["oak_dk"], 1.2)
    # Steep conical dark-slate witch-hat spire (Kegeldach, +29.3 -> +34.8 m) + golden weathervane finial!
    add_uv_cyl(ab, bf + Z_UP * 29.2, bf + Z_UP * 34.8, 5.25, 0.16, 14, M["slate"], 2.8)
    ab.add_cyl(bf + Z_UP * 34.5, bf + Z_UP * 38.2, 0.09, 0.04, 6, M["gold"])
    # Tall castle flagpole in courtyard flying Hessian red-white banner!
    fp = lpt(-2.0, -1.0, 2.2)
    ab.add_cyl(fp, fp + Z_UP * 19.5, 0.11, 0.06, 6, M["galv"])
    add_w46_sign(ab, fp + lu * 1.9 + Z_UP * 18.0, -lv, 3.6, 2.2, "hessian_flag", M["atlas"], M["atlas"], 0.05, double_sided=True)
    # Plaque on cliff bastion facing Werra valley / B 27!
    add_w46_sign(ab, lpt(0.0, -13.85, 2.7), -lv, 6.4, 1.55, "ludwigstein", M["atlas"], M["oak_dk"], 0.12)

    # Adjacent NW Youth-Castle Hostel Wing (35351.4, -8018.1) & Gatehouse (35382.9, -8015.0) & North Dark-Slate Hall (35376.3, -8072.2)!
    hw_p = fr.terrain_pt(35351.4, -8018.1, 0.0)
    hyw_w = math.radians(-123.3)
    hu_w, hv_w = Vector((math.cos(hyw_w), math.sin(hyw_w), 0.0)), Vector((-math.sin(hyw_w), math.cos(hyw_w), 0.0))
    add_uv_box(ab, hw_p + Z_UP * 1.0, Vector((34.0, 12.5, 19.0)), hyw_w, M["cream"], 3.6)
    add_gable_roof(ab, hw_p, hu_w, hv_w, 35.2, 13.8, 10.5, 16.8, M["roof_red"], M["cream"], uv_s=3.4)
    gh_p = fr.terrain_pt(35382.9, -8015.0, 0.0)
    gyw = math.radians(+55.5)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))
    add_uv_box(ab, gh_p + Z_UP * 0.5, Vector((22.0, 10.5, 17.5)), gyw, M["bunt_sand"], 3.4)
    add_hip_roof(ab, gh_p, gu, gv, 23.2, 11.8, 9.2, 14.5, M["roof_red"], ridge_ratio=0.65, uv_s=3.4)
    nh_p = fr.terrain_pt(35376.3, -8072.2, 0.0)
    nyw = math.radians(-166.6)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))
    add_uv_box(ab, nh_p + Z_UP * 0.2, Vector((42.0, 13.5, 16.5)), nyw, M["wehr_stone"], 3.6)
    add_hip_roof(ab, nh_p, nu, nv, 43.2, 14.8, 8.4, 13.2, M["slate"], ridge_ratio=0.72, uv_s=3.4)

    print("[LDW] Built 1:1 1415 Jugendburg Ludwigstein (34.8m cylindrical Bergfried, red-clay Palas, Fachwerk, hostel & hall)", flush=True)
    return export_w46_glb(ab, mats, "Burg_Ludwigstein_Werra", "burg_ludwigstein_werra")


# ==============================================================================
# SECTOR 4 (Tight Hilltop Mask): schloss_berlepsch_neogothic.glb (radius: 3000)
# ==============================================================================
def build_berlepsch(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["schloss_berlepsch_neogothic"], tg4)
    mats, M = build_w46_mats("BRL")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1369 SCHLOSS BERLEPSCH (29904.7, -16193.3, ymin=325.9 m!)
    #    EXACT MATCH TO ref_berlepsch.jpg:
    #    - Massive reddish-brown Buntsandstein hilltop palace & semicircular cliff bastion (-11.5 m skirts!)
    #    - SIGNATURE OVERHANGING BLACK-AND-WHITE 3D FACHWERK UPPER GALLERY STORY wrapping palace & towers!
    #    - LARGE ROUND LEFT CORNER TOWER (R=4.2m) w/ 3D Fachwerk ring + steep dark-slate conical Kegeldach spire!
    #    - SLENDER RIGHT CORNER TURRET (Ecktürmchen, R=2.5m) w/ 3D Fachwerk ring + conical dark-slate spire!
    #    - Steep dark-slate hip roof w/ ornate stone chimney + CRENELLATED SANDSTONE BERGFRIED WATCHTOWER (H=35m)!
    # ------------------------------------------------------------------
    BCX, BCZ = 29904.7, -16193.3
    BY = tg4.height_at(BCX, BCZ)
    byw = +0.611  # +35.0 deg Blender yaw matching HVBG Schloss Berlepsch (-35.0 deg world!)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # Massive cliffside reddish-brown stone retaining bastion & semicircular foreground bulwark (-11.5 m skirts w/ coursed stone UVs!)
    bbox(0.0, -2.0, -11.5, 4.5, 34.0, 29.0, M["bunt_sand"], 3.8)
    add_uv_cyl(ab, bpt(+4.5, -14.8, -11.5), bpt(+4.5, -14.8, 5.2), 7.8, 7.6, 16, M["bunt_sand"], 3.4)
    add_uv_cyl(ab, bpt(+4.5, -14.8, 5.2), bpt(+4.5, -14.8, 5.7), 8.0, 8.0, 16, M["sand"], 2.8)

    # Main Neo-Gothic Reddish-Brown Stone Palace Lower Stories (-6.0 -> +13.6 m, 26.5 x 19.5 m)
    bbox(0.0, 0.0, -6.0, 13.6, 26.5, 19.5, M["bunt_sand"], 3.4)
    # Recessed paired Neo-Gothic stone mullioned windows on lower stone palace!
    for sv_s in (-1.0, 1.0):
        for wu in (-8.5, -2.8, +2.8, +8.5):
            for wz0, wz1 in ((6.2, 8.8), (9.8, 12.6)):
                bbox(wu, sv_s * 9.82, wz0, wz1, 2.2, 0.28, M["sand"], 1.6)
                bbox(wu, sv_s * 9.88, wz0 + 0.16, wz1 - 0.16, 1.75, 0.18, M["glass"], 1.4)
                bbox(wu, sv_s * 9.92, wz0 + 0.16, wz1 - 0.16, 0.16, 0.12, M["sand"], 1.2)

    # SIGNATURE OVERHANGING BLACK-AND-WHITE 3D FACHWERK UPPER GALLERY STORY (+13.6 -> +17.8 m!)
    bbox(0.0, 0.0, 13.4, 13.75, 27.6, 20.6, M["oak_dk"], 2.4)
    bbox(0.0, 0.0, 13.75, 17.8, 27.4, 20.4, M["white"], 3.2)
    # Crisp 3D dark-oak posts, horizontal sill/plate beams & recessed windows wrapping ALL 4 faces!
    for sv_s in (-1.0, 1.0):
        for hz in (13.9, 15.6, 17.65):
            bbox(0.0, sv_s * 10.26, hz - 0.12, hz + 0.12, 27.6, 0.22, M["oak_dk"], 2.0)
        for fi in range(11):
            fu = -13.5 + fi * 2.7
            bbox(fu, sv_s * 10.26, 13.75, 17.8, 0.24, 0.22, M["oak_dk"], 1.4)
            if fi < 10 and fi % 2 == 0:
                bbox(fu + 1.35, sv_s * 10.25, 15.65, 17.4, 1.45, 0.16, M["glass"], 1.4)
    for su_s in (-1.0, 1.0):
        for hz in (13.9, 15.6, 17.65):
            bbox(su_s * 13.76, 0.0, hz - 0.12, hz + 0.12, 0.22, 20.6, M["oak_dk"], 2.0)
        for fi in range(8):
            fv = -9.8 + fi * 2.8
            bbox(su_s * 13.76, fv, 13.75, 17.8, 0.22, 0.24, M["oak_dk"], 1.4)
    # Steep Dark-Slate Hip Roof (+17.8 -> +26.4 m) + ornate tall sandstone chimney & ridge finials!
    add_hip_roof(ab, bpt(0.0, 0.0, 0.0), bu, bv, 28.8, 21.8, 17.8, 26.4, M["slate"], ridge_ratio=0.58, uv_s=3.2)
    bbox(-6.5, -6.5, 22.0, 29.8, 1.65, 1.65, M["bunt_sand"], 2.0)

    # LARGE ROUND LEFT CORNER TOWER (-12.5, -8.5) matching ref_berlepsch.jpg LEFT 1:1 w/ coursed stone UVs!
    tl = bpt(-12.5, -8.5, 0.0)
    add_uv_cyl(ab, tl - Z_UP * 11.5, tl + Z_UP * 13.6, 4.35, 4.20, 14, M["bunt_sand"], 3.2)
    ab.add_cyl(tl + Z_UP * 13.5, tl + Z_UP * 18.2, 4.55, 4.55, 12, M["white"])  # Overhanging 3D Fachwerk crown!
    for fi in range(12):
        fa = byw + fi * (2.0 * math.pi / 12.0)
        fp_c = tl + Vector((4.58 * math.cos(fa), 4.58 * math.sin(fa), 0.0))
        add_uv_box(ab, fp_c + Z_UP * 15.85, Vector((0.22, 0.22, 4.7)), fa, M["oak_dk"], 1.4)
        fm = fa + math.pi / 12.0
        fm_p = tl + Vector((4.46 * math.cos(fm), 4.46 * math.sin(fm), 0.0))
        for hz in (13.7, 15.5, 18.0):
            add_uv_box(ab, fm_p + Z_UP * hz, Vector((0.20, 2.35, 0.22)), fm, M["oak_dk"], 1.4)
        add_uv_box(ab, fm_p + Z_UP * 16.75, Vector((0.18, 1.25, 1.45)), fm, M["glass"], 1.2)
    # Tall steep conical dark-slate witch-hat spire (+18.1 -> +29.6 m) + spike finial!
    add_uv_cyl(ab, tl + Z_UP * 18.0, tl + Z_UP * 29.6, 5.15, 0.14, 14, M["slate"], 2.8)
    ab.add_cyl(tl + Z_UP * 29.4, tl + Z_UP * 33.4, 0.08, 0.03, 6, M["gold"])

    # SLENDER RIGHT CORNER TURRET (Ecktürmchen, +13.2, -9.2) matching ref_berlepsch.jpg RIGHT 1:1 w/ coursed stone UVs!
    tr = bpt(+13.2, -9.2, 0.0)
    add_uv_cyl(ab, tr - Z_UP * 10.5, tr + Z_UP * 13.6, 2.45, 2.38, 12, M["bunt_sand"], 3.0)
    ab.add_cyl(tr + Z_UP * 13.5, tr + Z_UP * 18.0, 2.68, 2.68, 10, M["white"])
    for fi in range(10):
        fa = byw + fi * (2.0 * math.pi / 10.0)
        fp_c = tr + Vector((2.70 * math.cos(fa), 2.70 * math.sin(fa), 0.0))
        add_uv_box(ab, fp_c + Z_UP * 15.75, Vector((0.18, 0.18, 4.5)), fa, M["oak_dk"], 1.4)
        fm = fa + math.pi / 10.0
        fm_p = tr + Vector((2.62 * math.cos(fm), 2.62 * math.sin(fm), 0.0))
        for hz in (13.7, 15.6, 17.85):
            add_uv_box(ab, fm_p + Z_UP * hz, Vector((0.18, 1.65, 0.20)), fm, M["oak_dk"], 1.4)
    add_uv_cyl(ab, tr + Z_UP * 17.9, tr + Z_UP * 26.8, 3.15, 0.12, 12, M["slate"], 2.6)
    ab.add_cyl(tr + Z_UP * 26.6, tr + Z_UP * 29.8, 0.07, 0.03, 6, M["gold"])

    # CRENELLATED CIRCULAR RED-SANDSTONE BERGFRIED WATCHTOWER rising proudly behind the slate roof (H=35.5 m!)
    bg = bpt(-2.5, +4.5, 0.0)
    add_uv_cyl(ab, bg - Z_UP * 6.0, bg + Z_UP * 33.4, 4.15, 3.95, 14, M["bunt_sand"], 3.2)
    add_uv_cyl(ab, bg + Z_UP * 33.0, bg + Z_UP * 33.9, 4.45, 4.45, 14, M["bunt_sand"], 2.8)
    for mi in range(12):
        ma = byw + mi * (2.0 * math.pi / 12.0)
        mp = bg + Vector((4.15 * math.cos(ma), 4.15 * math.sin(ma), 34.5))
        add_uv_box(ab, mp, Vector((0.55, 1.15, 1.25)), ma, M["bunt_sand"], 1.8)
    ab.add_cyl(bg + Z_UP * 33.5, bg + Z_UP * 40.5, 0.08, 0.04, 6, M["galv"])
    add_w46_sign(ab, bg + bu * 1.6 + Z_UP * 39.2, -bv, 3.0, 1.9, "hessian_flag", M["atlas"], M["atlas"], 0.05, double_sided=True)

    # Adjacent Gatehouse Tower (29907.4, -16218.1) & Vorburg Courtyard Wings (29928.7,-16210.1 & 29886.1,-16231.9)
    gt = fr.terrain_pt(29907.4, -16218.1, 0.0)
    add_uv_box(ab, gt + Z_UP * 1.2, Vector((7.6, 7.6, 18.0)), math.radians(+111.7), M["bunt_sand"], 3.2)
    add_hip_roof(ab, gt, Vector((math.cos(1.95), math.sin(1.95), 0.0)), Vector((-math.sin(1.95), math.cos(1.95), 0.0)),
                 8.4, 8.4, 10.2, 14.8, M["slate"], ridge_ratio=0.10, uv_s=2.8)
    vb_p = fr.terrain_pt(29886.1, -16231.9, 0.0)
    vyw = math.radians(+56.5)
    vu, vv = Vector((math.cos(vyw), math.sin(vyw), 0.0)), Vector((-math.sin(vyw), math.cos(vyw), 0.0))
    add_uv_box(ab, vb_p + Z_UP * 0.8, Vector((16.5, 10.8, 17.5)), vyw, M["bunt_sand"], 3.4)
    add_gable_roof(ab, vb_p, vu, vv, 17.5, 11.8, 9.6, 14.6, M["slate"], M["bunt_sand"], uv_s=3.2)
    add_w46_sign(ab, bpt(+4.5, -22.65, 2.9), -bv, 5.8, 1.45, "berlepsch", M["atlas"], M["oak_dk"], 0.12)

    print("[BRL] Built 1:1 1369 Schloss Berlepsch (Buntsandstein bastion, 3D Fachwerk gallery, twin conical towers & crenellated Bergfried!)", flush=True)
    return export_w46_glb(ab, mats, "Schloss_Berlepsch_Neogothic", "schloss_berlepsch_neogothic")


# ==============================================================================
# SECTOR 5 (Summit Plateau Mask): hoher_meissner_sender_754m.glb (radius: 4500!)
# ==============================================================================
def add_guyed_broadcast_mast(ab, base: Vector, height: float, r_bot: float, r_top: float,
                             plat_zs, guy_anchors_rel, M):
    """
    Build a 1:1 Hessischer Rundfunk red-and-white striped guyed steel broadcast mast
    matching ref_meissner.jpg & sat_meissner.jpg:
      - Concrete mast foundation pedestal (-4.5 m skirt!)
      - Alternating bright aviation-red & white steel bands (11-13 bands)
      - Circular white steel dish/guy platforms w/ safety railings & white microwave drums
      - Taut steel guy cables anchored to concrete ground anchor blocks (strictly clear of live road!)
      - Cylindrical white/red UHF/DAB fiberglass radome tip + glowing red aviation warning beacons!
    """
    # Concrete pedestal (-4.5 -> +1.8 m)
    add_uv_box(ab, base - Z_UP * 1.35, Vector((r_bot * 4.2, r_bot * 4.2, 6.3)), 0.0, M["pave"], 3.0)
    mast_h = height * 0.84
    n_bands = 11 if height > 120.0 else 7
    band_h = mast_h / n_bands
    for bi in range(n_bands):
        z0 = 1.6 + bi * band_h
        z1 = 1.6 + (bi + 1) * band_h
        t0, t1 = bi / n_bands, (bi + 1) / n_bands
        rb = r_bot * (1.0 - t0) + r_top * t0
        rt = r_bot * (1.0 - t1) + r_top * t1
        mat_b = M["mast_white"] if bi % 2 == 0 else M["mast_red"]
        ab.add_cyl(base + Z_UP * z0, base + Z_UP * z1, rb, rt, 6, mat_b)
        # External steel triangular corner leg ribs for crisp silhouette against sky!
        for li in range(3):
            la = math.radians(li * 120.0)
            p0 = base + Vector((rb * 1.25 * math.cos(la), rb * 1.25 * math.sin(la), z0))
            p1 = base + Vector((rt * 1.25 * math.cos(la), rt * 1.25 * math.sin(la), z1))
            ab.add_cyl(p0, p1, 0.14, 0.14, 4, mat_b)
    # Upper UHF/DAB fiberglass radome cylinder spire (red/white alternating top!)
    z_rad = 1.6 + mast_h
    rad_h = height - z_rad
    for ri in range(3):
        rz0 = z_rad + ri * (rad_h / 3.0)
        rz1 = z_rad + (ri + 1) * (rad_h / 3.0)
        rmat = M["mast_white"] if ri % 2 == 0 else M["mast_red"]
        ab.add_cyl(base + Z_UP * rz0, base + Z_UP * rz1, r_top * 0.82, r_top * 0.62, 8, rmat)
    # Apex lightning needle + bright red aviation warning beacon!
    ab.add_cyl(base + Z_UP * height, base + Z_UP * (height + 5.5), 0.12, 0.04, 6, M["galv"])
    ab.add_cyl(base + Z_UP * (height + 0.2), base + Z_UP * (height + 1.4), 0.65, 0.65, 8, M["beacon_red"])

    # Circular white steel maintenance / microwave dish platforms + beacons!
    for pz in plat_zs:
        pr = r_bot * 2.55
        ab.add_cyl(base + Z_UP * (pz - 0.35), base + Z_UP * (pz + 0.15), pr, pr, 12, M["mast_white"])
        # Rail ring & microwave relay drums
        ab.add_cyl(base + Z_UP * (pz + 1.05), base + Z_UP * (pz + 1.20), pr, pr, 12, M["galv"])
        for da_d in (30.0, 150.0, 270.0):
            da = math.radians(da_d)
            dp = base + Vector(((pr - 0.3) * math.cos(da), (pr - 0.3) * math.sin(da), pz + 0.85))
            ab.add_cyl(dp, dp + Vector((0.85 * math.cos(da), 0.85 * math.sin(da), 0.0)), 0.72, 0.72, 8, M["mast_white"])
        # Aviation warning beacon lights at platform rim
        ab.add_cyl(base + Vector((pr, 0.0, pz + 1.3)), base + Vector((pr, 0.0, pz + 2.0)), 0.38, 0.38, 6, M["beacon_red"])

    # Taut diagonal steel guy wires (Abspannseile) to concrete anchor blocks!
    for (gx, gy, gz_ground) in guy_anchors_rel:
        anc = Vector((gx, gy, gz_ground))
        add_uv_box(ab, anc - Z_UP * 0.6, Vector((3.2, 3.2, 3.0)), 0.0, M["pave"], 2.4)
        for pz in plat_zs:
            ab.add_cyl(anc + Z_UP * 0.7, base + Z_UP * (pz - 0.1), 0.09, 0.09, 4, M["dark"])


def build_meissner(s5_data, tg5):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hoher_meissner_sender_754m"], tg5)
    mats, M = build_w46_mats("MSN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. MAIN MAST 1 (165 m Red-and-White Guyed Broadcast Mast @ 31218.0, 4812.0 -- EAST of road!)
    #    Matched 1:1 to sat_meissner.jpg & ref_meissner.jpg!
    #    Guy anchors strictly EAST of summit road x=31178: (31268, 4812), (31196, 4766), (31196, 4858)!
    # ------------------------------------------------------------------
    m1_base = fr.terrain_pt(31218.0, 4812.0, 0.0)
    m1_anchors = []
    for (ax, az) in ((31268.0, 4812.0), (31196.0, 4764.0), (31196.0, 4860.0)):
        ap = fr.terrain_pt(ax, az, 0.0)
        m1_anchors.append((ap.x, ap.y, ap.z))
    add_guyed_broadcast_mast(ab, m1_base, height=165.0, r_bot=1.75, r_top=0.88,
                             plat_zs=(46.0, 92.0, 134.0), guy_anchors_rel=m1_anchors, M=M)

    # ------------------------------------------------------------------
    # 2. SECONDARY MAST 3 (98 m Red-and-White Guyed Broadcast Mast @ 31105.0, 4838.0 -- WEST of road!)
    #    Matched 1:1 to sat_meissner.jpg & ref_meissner.jpg!
    #    Guy anchors strictly WEST of summit road x=31176: (31062, 4838), (31130, 4796), (31130, 4880)!
    # ------------------------------------------------------------------
    m3_base = fr.terrain_pt(31105.0, 4838.0, 0.0)
    m3_anchors = []
    for (ax, az) in ((31062.0, 4838.0), (31132.0, 4798.0), (31132.0, 4880.0)):
        ap = fr.terrain_pt(ax, az, 0.0)
        m3_anchors.append((ap.x, ap.y, ap.z))
    add_guyed_broadcast_mast(ab, m3_base, height=98.0, r_bot=1.35, r_top=0.72,
                             plat_zs=(38.0, 74.0), guy_anchors_rel=m3_anchors, M=M)

    # ------------------------------------------------------------------
    # 3. HESSISCHER RUNDFUNK "SENDEHAUS" COMPLEX (31130, 4755 -- WEST of road!)
    #    Matched 1:1 to sat_meissner.jpg: T-shaped crisp plaster operations house w/ dark green-slate hip roofs!
    # ------------------------------------------------------------------
    sh_p = fr.terrain_pt(31136.0, 4752.0, 0.0)
    u0, v0 = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    # Main N-S wing (18 x 32 m, dark green-slate hip roof)
    add_uv_box(ab, sh_p + Z_UP * (-1.5), Vector((18.5, 32.5, 7.5)), 0.0, M["plinth"], 3.4)
    add_uv_box(ab, sh_p + Z_UP * 6.2, Vector((18.0, 32.0, 8.2)), 0.0, M["cream"], 3.6)
    add_hip_roof(ab, sh_p, v0, -u0, 33.4, 19.4, 10.3, 15.8, M["green_roof"], ridge_ratio=0.68, uv_s=3.4)
    # West perpendicular T-wing (26 x 14 m)
    sh_w = fr.terrain_pt(31110.0, 4762.0, 0.0)
    add_uv_box(ab, sh_w + Z_UP * (-1.5), Vector((26.5, 14.5, 7.5)), 0.0, M["plinth"], 3.4)
    add_uv_box(ab, sh_w + Z_UP * 5.6, Vector((26.0, 14.0, 7.2)), 0.0, M["cream"], 3.6)
    add_hip_roof(ab, sh_w, u0, v0, 27.4, 15.4, 9.2, 13.8, M["green_roof"], ridge_ratio=0.68, uv_s=3.4)
    # Crisp ribbon windows on HR Sendehaus
    for sy_w in (-11.0, -5.5, 0.0, +5.5, +11.0):
        for wz in (4.5, 8.0):
            add_uv_box(ab, sh_p + Vector((9.08, sy_w, wz)), Vector((0.20, 2.8, 1.65)), 0.0, M["frame_w"], 1.4)
            add_uv_box(ab, sh_p + Vector((9.14, sy_w, wz)), Vector((0.14, 2.4, 1.35)), 0.0, M["glass_lt"], 1.4)

    # White-roofed Mast-1 Transmitter Hall (31204, 4808 -- EAST of road, matching sat_meissner.jpg!)
    th_p = fr.terrain_pt(31204.0, 4808.0, 0.0)
    add_uv_box(ab, th_p + Z_UP * 1.2, Vector((22.0, 15.0, 10.5)), 0.0, M["white"], 3.6)
    add_uv_box(ab, th_p + Z_UP * 6.55, Vector((22.6, 15.6, 0.45)), 0.0, M["galv"], 3.2)

    # Berggasthof Hoher Meissner (31150, 4922 -- WEST of road, Frau-Holle-Land alpine chalet w/ windows & timber balcony!)
    bg_p = fr.terrain_pt(31150.0, 4922.0, 0.0)
    add_uv_box(ab, bg_p + Z_UP * (-1.5), Vector((24.5, 16.5, 7.2)), 0.0, M["wehr_stone"], 3.4)
    add_uv_box(ab, bg_p + Z_UP * 5.2, Vector((24.0, 16.0, 6.4)), 0.0, M["timber"], 3.2)
    add_gable_roof(ab, bg_p, u0, v0, 26.2, 18.2, 8.4, 14.2, M["slate"], M["timber"], uv_s=3.4)
    # Recessed alpine windows + wooden balcony along south (-v0) & east (+u0) facades
    for sx_w in (-8.0, -2.8, +2.8, +8.0):
        for wz in (3.6, 6.6):
            add_uv_box(ab, bg_p + Vector((sx_w, -8.08, wz)), Vector((1.75, 0.20, 1.55)), 0.0, M["frame_w"], 1.4)
            add_uv_box(ab, bg_p + Vector((sx_w, -8.14, wz)), Vector((1.38, 0.14, 1.25)), 0.0, M["glass_lt"], 1.4)
    add_uv_box(ab, bg_p + Vector((0.0, -8.75, 5.25)), Vector((16.5, 1.45, 0.18)), 0.0, M["oak_dk"], 2.0)
    add_uv_box(ab, bg_p + Vector((0.0, -9.40, 5.95)), Vector((16.5, 0.14, 1.05)), 0.0, M["timber"], 2.0)
    add_w46_sign(ab, bg_p + Vector((0.0, -9.58, 5.95)), -v0, 5.8, 1.45, "berggasthof", M["atlas"], M["oak_dk"], 0.12)
    add_w46_sign(ab, bg_p + Vector((12.15, 0.0, 5.4)), u0, 5.6, 1.55, "berggasthof", M["atlas"], M["oak_dk"], 0.12)

    # Iconic "HOHER MEISSNER * 754 m * HESSISCHER RUNDFUNK" summit monument sign facing summit approach road (31164, 4862!)
    sp_p = fr.terrain_pt(31164.0, 4862.0, 0.0)
    for su_s in (-3.2, +3.2):
        add_uv_box(ab, sp_p + Vector((su_s, 0.0, 1.8)), Vector((0.35, 0.35, 5.2)), 0.0, M["oak_dk"], 2.0)
    add_w46_sign(ab, sp_p + Z_UP * 3.35, -v0, 7.6, 1.95, "meissner", M["atlas"], M["oak_dk"], 0.14, double_sided=True)

    print("[MSN] Built 1:1 754m Hoher Meissner Summit (165m Main Mast 1 + 98m Mast 3 + HR Sendehaus + Berggasthof!)", flush=True)
    return export_w46_glb(ab, mats, "Hoher_Meissner_Sender_754m", "hoher_meissner_sender_754m")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave46_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_krukenburg.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_helmarshausen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_ludwigstein.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_berlepsch.json"))
    tg5 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_meissner.json"))

    results = {}
    results["krukenburg_castle_ruin"]        = build_krukenburg(scene["krukenburg"], tg1)
    results["helmarshausen_altstadt_diemel"] = build_helmarshausen(scene["helmarshausen"], tg2)
    results["burg_ludwigstein_werra"]        = build_ludwigstein(scene["ludwigstein"], tg3)
    results["schloss_berlepsch_neogothic"]   = build_berlepsch(scene["berlepsch"], tg4)
    results["hoher_meissner_sender_754m"]    = build_meissner(scene["meissner"], tg5)

    print("\n=== WAVE 46 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()

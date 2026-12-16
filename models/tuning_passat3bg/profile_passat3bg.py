# -*- coding: utf-8 -*-
"""
Детальное высокоточное профилирование зон крепления тюнинга на passat3bg_lod0.glb:
- Передний бампер (нижняя губа, углы, решётка радиатора)
- Задний бампер (нижний фартук/юбка, штатный выхлоп, углы)
- Крышка багажника (верхняя плоскость, задняя кромка, эмблема VW, зона шильдика W8)
- Пороги (между передней и задней арками, верхняя и нижняя кромки)
- Все 4 колёсные арки (точный радиус, X-вылет крыла, кривая кромки арки)
- Штатные колёса и тормоза (внешняя/внутренняя X-граница шины, радиус, положение суппорта)
"""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GLB_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/passat3bg_lod0.glb"
OUT_JSON = "/home/user/Documents/driving-simulator.blend/models/tuning_passat3bg/passat3bg_exact_profiles.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB_PATH)

# 1. Найдём ключевые меши по именам (бамперы, пороги, крылья, багажник, решётка, выхлоп, колёса)
print("=== RELEVANT MESH OBJECTS ===")
interesting_keys = ("bumper", "fender", "quarter", "sill", "rocker", "trunk", "grille", "exhaust", "muffler", "tailpipe", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr", "brake", "caliper", "rotor", "badge", "emblem", "body", "shell", "merged")
for obj in sorted(bpy.data.objects, key=lambda o: o.name):
    if obj.type != 'MESH':
        continue
    low = obj.name.lower()
    if any(k in low for k in interesting_keys) and "spoke" not in low and "lug" not in low and "bolt" not in low and "capstroke" not in low:
        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        print(f"  {obj.name:42s} X[{min(xs):+.3f},{max(xs):+.3f}] Y[{min(ys):+.3f},{max(ys):+.3f}] Z[{min(zs):.3f},{max(zs):.3f}]")

# Строим BVH ТОЛЬКО по внешнему кузову (исключая колёса, тормоза, подвеску, салон, днище-подвеску, выхлоп)
# Чтобы лучи точно попадали в внешнюю обшивку кузова!
exclude_tokens = ("wheel_", "tire", "rim", "brake", "caliper", "rotor", "disc", "hub", "knuckle", "strut", "spring", "wishbone", "axle", "subframe", "exhaust", "muffler", "tailpipe", "catalytic", "engine", "gearbox", "clutch", "seat", "dash", "console", "carpet", "steering", "pedal", "spare_wheel")
body_verts = []
body_polys = []
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    low = obj.name.lower()
    if any(tok in low for tok in exclude_tokens):
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    off = len(body_verts)
    for v in bm.verts:
        body_verts.append(v.co.copy())
    for f in bm.faces:
        if len(f.verts) >= 3:
            for i in range(1, len(f.verts) - 1):
                body_polys.append((off + f.verts[0].index, off + f.verts[i].index, off + f.verts[i+1].index))
    bm.free()

bvh = BVHTree.FromPolygons(body_verts, body_polys)

# 2. Точные габариты каждого колеса (объединяем все меши под Wheel_SpinPivot_XX)
wheel_centers = {
    "FL": (-0.7575,  1.3515, 0.316),
    "FR": ( 0.7575,  1.3515, 0.316),
    "RL": (-0.7500, -1.3515, 0.316),
    "RR": ( 0.7500, -1.3515, 0.316),
}
wheels_exact = {}
for tag, center in wheel_centers.items():
    pivot = bpy.data.objects.get(f"Wheel_SpinPivot_{tag}")
    xs, ys, zs = [], [], []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        p = obj.parent
        belongs = False
        while p:
            if p.name == f"Wheel_SpinPivot_{tag}":
                belongs = True
                break
            p = p.parent
        if belongs or obj.name.startswith(f"Wheel_{tag}_"):
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.transform(obj.matrix_world)
            for v in bm.verts:
                xs.append(v.co.x); ys.append(v.co.y); zs.append(v.co.z)
            bm.free()
    if xs:
        wheels_exact[tag] = {
            "pivot": list(center),
            "x_range": [round(min(xs), 4), round(max(xs), 4)],
            "y_range": [round(min(ys), 4), round(max(ys), 4)],
            "z_range": [round(min(zs), 4), round(max(zs), 4)],
            "width": round(max(xs)-min(xs), 4),
            "radius": round((max(zs)-min(zs))/2, 4),
            "outer_x": round(max(xs) if center[0] > 0 else min(xs), 4),
            "inner_x": round(min(xs) if center[0] > 0 else max(xs), 4),
        }
print("\n=== WHEELS EXACT ===")
for k, v in wheels_exact.items():
    print(" ", k, v)

# 3. Профиль всех 4 колёсных арок (точная кромка арки и наружная поверхность крыла вокруг арки)
arches_exact = {}
print("\n=== WHEEL ARCH EXACT CONTOURS ===")
for tag in ("FR", "RR"):  # симметрично FL/RL, проверим обе стороны на всякий случай
    cx, cy, cz = wheel_centers[tag]
    side = 1.0 if cx > 0 else -1.0
    pts = []
    # Угол 0° = вперёд (+Y), 90° = строго вверх (+Z), 180° = назад (-Y)
    for deg in range(-25, 206, 5):
        ang = math.radians(deg)
        lip = None
        outer = None
        for r_mm in range(320, 440, 2):
            r = r_mm / 1000.0
            py = cy + r * math.cos(ang)
            pz = cz + r * math.sin(ang)
            if pz < 0.14:
                continue
            loc, norm, idx, dist = bvh.ray_cast(Vector((side * 1.5, py, pz)), Vector((-side, 0.0, 0.0)))
            if loc and abs(loc.x) > 0.78:
                lip = [deg, round(r, 4), round(loc.x, 4), round(py, 4), round(pz, 4)]
                # Пробуем также на r + 0.045м чтобы узнать кривизну крыла выше кромки
                py2 = cy + (r + 0.045) * math.cos(ang)
                pz2 = cz + (r + 0.045) * math.sin(ang)
                loc2, _, _, _ = bvh.ray_cast(Vector((side * 1.5, py2, pz2)), Vector((-side, 0.0, 0.0)))
                x_outer = round(loc2.x, 4) if (loc2 and abs(loc2.x) > 0.75) else round(loc.x, 4)
                lip.append(x_outer)
                break
        if lip:
            pts.append(lip)
    arches_exact[tag] = pts
    print(f"  {tag} (cy={cy:+.4f}, cz={cz:.4f}): {len(pts)} pts")
    for p in pts[::4]:
        print(f"    deg={p[0]:+4d} r={p[1]:.3f} x_lip={p[2]:+.4f} y={p[3]:+.4f} z={p[4]:.4f} x_out45={p[5]:+.4f}")

# 4. Точный контур переднего бампера (высота низа, передний вылет по Y на разных Z и X, боковой обхват до арки!)
print("\n=== FRONT BUMPER DETAILED PROFILE ===")
front_profile = {}
for z in [0.16, 0.18, 0.20, 0.22, 0.25, 0.30, 0.36, 0.42]:
    row = []
    for xi in range(-18, 19):
        x = round(xi * 0.05, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, 3.0, z)), Vector((0.0, -1.0, 0.0)))
        if loc and loc.y > 1.70:
            row.append([x, round(loc.y, 4)])
    front_profile[f"z_{z:.2f}"] = row
    if row:
        print(f"  Z={z:.2f}: x=[{row[0][0]:+.2f}..{row[-1][0]:+.2f}] center_y={[p[1] for p in row if abs(p[0])<0.01]} edge_y={row[-1][1]:.4f}")

# Боковой край переднего бампера (Y от +1.68 до +2.34 на Z=0.19, 0.22, 0.28)
front_side_wrap = {}
for z in [0.19, 0.22, 0.26, 0.32]:
    row = []
    for yi in range(165, 236, 5):
        y = round(yi / 100.0, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((1.5, y, z)), Vector((-1.0, 0.0, 0.0)))
        if loc and loc.x > 0.1:
            row.append([y, round(loc.x, 4)])
    front_side_wrap[f"z_{z:.2f}"] = row
    print(f"  Front side wrap Z={z:.2f}: {row}")

# 5. Точный контур заднего бампера (фартук снизу Z=0.18..0.45 и боковой обхват Y=-1.68..-2.38!)
print("\n=== REAR BUMPER DETAILED PROFILE ===")
rear_profile = {}
for z in [0.18, 0.20, 0.22, 0.24, 0.26, 0.28, 0.31, 0.35, 0.40, 0.48, 0.56]:
    row = []
    for xi in range(-18, 19):
        x = round(xi * 0.05, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)))
        if loc and loc.y < -1.70:
            row.append([x, round(loc.y, 4)])
    rear_profile[f"z_{z:.2f}"] = row
    if row:
        print(f"  Z={z:.2f}: x=[{row[0][0]:+.2f}..{row[-1][0]:+.2f}] center_y={[p[1] for p in row if abs(p[0])<0.01]} edge_y={row[-1][1]:.4f}")

rear_side_wrap = {}
for z in [0.22, 0.26, 0.30, 0.36]:
    row = []
    for yi in range(-238, -168, 5):
        y = round(yi / 100.0, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((1.5, y, z)), Vector((-1.0, 0.0, 0.0)))
        if loc and loc.x > 0.1:
            row.append([y, round(loc.x, 4)])
    rear_side_wrap[f"z_{z:.2f}"] = row
    print(f"  Rear side wrap Z={z:.2f}: {row}")

# Нижняя кромка заднего бампера по X (снизу вверх)
rear_bottom_z = []
for xi in range(-17, 18):
    x = round(xi * 0.05, 3)
    # Идём от Y=-2.36 к -1.90, находим самое низкое Z задней губы
    best = None
    for yi in range(-237, -195, 2):
        y = yi / 100.0
        loc, _, _, _ = bvh.ray_cast(Vector((x, y, -0.2)), Vector((0.0, 0.0, 1.0)))
        if loc and 0.14 < loc.z < 0.36:
            if best is None or loc.z < best[2]:
                best = [x, round(y, 4), round(loc.z, 4)]
    if best:
        rear_bottom_z.append(best)
print("  Rear bottom Z by X (every 3rd):", rear_bottom_z[::3])

# 6. Точный контур крышки багажника (по X от -0.75 до +0.75 на разных Y от -1.75 до -2.28)
print("\n=== TRUNK LID EXACT TOP & TRAILING EDGE ===")
trunk_exact = {}
for yi in range(-180, -230, -4):
    y = round(yi / 100.0, 3)
    row = []
    for xi in range(-15, 16):
        x = round(xi * 0.05, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, y, 1.5)), Vector((0.0, 0.0, -1.0)))
        if loc and loc.z > 0.78:
            row.append([x, round(loc.z, 4), round(norm.y, 3), round(norm.z, 3)])
    trunk_exact[f"y_{y:+.2f}"] = row
    if row:
        c = [p for p in row if abs(p[0]) < 0.01]
        print(f"  Y={y:+.2f}: x=[{row[0][0]:+.2f}..{row[-1][0]:+.2f}] center={c[0] if c else None} x=0.60={[p for p in row if abs(p[0]-0.6)<0.01]}")

# Задняя вертикальная плоскость крышки багажника (для шильдика W8 справа!)
print("\n=== TRUNK REAR FACE (for W8 badge, X=0.25..0.60, Z=0.72..0.92) ===")
trunk_rear_face = []
for z in [0.76, 0.80, 0.84, 0.88, 0.92]:
    row = []
    for x in [0.0, 0.25, 0.35, 0.45, 0.52, 0.58]:
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)))
        if loc:
            row.append([x, round(loc.y, 4), round(z, 3), round(norm.y, 3), round(norm.z, 3)])
    trunk_rear_face.append(row)
    print(f"  Z={z:.2f}: {row}")

# 7. Порог (Sill) между передней и задней арками (Y от -0.95 до +0.95)
print("\n=== SILL / ROCKER PANEL EXACT SECTION ===")
sill_exact = {}
for y in [-0.92, -0.70, -0.40, 0.0, 0.40, 0.70, 0.92]:
    col = []
    for z_mm in range(150, 380, 15):
        z = round(z_mm / 1000.0, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((1.5, y, z)), Vector((-1.0, 0.0, 0.0)))
        if loc and loc.x > 0.65:
            col.append([z, round(loc.x, 4)])
    sill_exact[f"y_{y:+.2f}"] = col
    print(f"  Y={y:+.2f}: {col}")

# 8. Передняя решётка радиатора (границы решётки для W8 chrome slats)
print("\n=== FRONT GRILLE EXACT SURFACE ===")
grille_exact = {}
for z in [0.51, 0.54, 0.57, 0.60, 0.63, 0.66, 0.69, 0.71]:
    row = []
    for xi in range(-8, 9):
        x = round(xi * 0.05, 3)
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, 3.0, z)), Vector((0.0, -1.0, 0.0)))
        if loc:
            row.append([x, round(loc.y, 4)])
    grille_exact[f"z_{z:.2f}"] = row
    print(f"  Z={z:.2f}: x0={row[8]} x0.25={row[13]} x0.35={row[15]} x0.40={row[16]}")

out = {
    "wheels_exact": wheels_exact,
    "arches_exact": arches_exact,
    "front_profile": front_profile,
    "front_side_wrap": front_side_wrap,
    "rear_profile": rear_profile,
    "rear_side_wrap": rear_side_wrap,
    "rear_bottom_z": rear_bottom_z,
    "trunk_exact": trunk_exact,
    "trunk_rear_face": trunk_rear_face,
    "sill_exact": sill_exact,
    "grille_exact": grille_exact,
}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
print(f"\nSaved exact profiles to {OUT_JSON}")

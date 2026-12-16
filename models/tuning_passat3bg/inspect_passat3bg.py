# -*- coding: utf-8 -*-
"""
Скрипт точного обмера сетки docs/game_assets/passat3bg_lod0.glb в Blender.
Извлекает иерархию, материалы, точные координаты осей, контуры бамперов,
порогов, багажника, решётки радиатора и всех 4 колёсных арок.
"""
import bpy
import bmesh
import math
import json
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GLB_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/passat3bg_lod0.glb"
OUT_JSON = "/home/user/Documents/driving-simulator.blend/models/tuning_passat3bg/passat3bg_measurements.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB_PATH)

print("=== OBJECT HIERARCHY ===")
objs_info = []
for obj in bpy.data.objects:
    parent_name = obj.parent.name if obj.parent else None
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box] if obj.type == 'MESH' else []
    if bb:
        xs = [v.x for v in bb]
        ys = [v.y for v in bb]
        zs = [v.z for v in bb]
        bbox = {
            "x": [round(min(xs), 4), round(max(xs), 4)],
            "y": [round(min(ys), 4), round(max(ys), 4)],
            "z": [round(min(zs), 4), round(max(zs), 4)],
            "center": [round((min(xs)+max(xs))/2, 4), round((min(ys)+max(ys))/2, 4), round((min(zs)+max(zs))/2, 4)],
        }
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        mats = [m.name if m else None for m in obj.data.materials]
    else:
        bbox = None
        tris = 0
        mats = []
    info = {
        "name": obj.name,
        "type": obj.type,
        "parent": parent_name,
        "loc": [round(c, 4) for c in obj.matrix_world.translation],
        "rot_deg": [round(math.degrees(c), 2) for c in obj.matrix_world.to_euler()],
        "scale": [round(c, 4) for c in obj.matrix_world.to_scale()],
        "bbox": bbox,
        "tris": tris,
        "materials": mats,
    }
    objs_info.append(info)
    print(f"  {obj.name} ({obj.type}) parent={parent_name} loc={info['loc']} tris={tris} bbox={bbox} mats={mats}")

print("\n=== ALL MATERIALS ===")
mats_info = {}
for m in bpy.data.materials:
    md = {"name": m.name}
    if m.use_nodes and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bc = n.inputs["Base Color"].default_value
                md["base_color"] = [round(bc[0], 4), round(bc[1], 4), round(bc[2], 4), round(bc[3], 4)]
                md["metallic"] = round(n.inputs["Metallic"].default_value, 4)
                md["roughness"] = round(n.inputs["Roughness"].default_value, 4)
    mats_info[m.name] = md
    print(" ", md)

# Собираем единый BVH всех не-колёсных мешей кузова для точного профилирования
body_verts = []
body_polys = []
wheel_objs = []
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    low = obj.name.lower()
    if "wheel" in low or "tire" in low or "rim" in low:
        wheel_objs.append(obj)
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    offset = len(body_verts)
    for v in bm.verts:
        body_verts.append(v.co.copy())
    for f in bm.faces:
        if len(f.verts) >= 3:
            for i in range(1, len(f.verts) - 1):
                body_polys.append((offset + f.verts[0].index, offset + f.verts[i].index, offset + f.verts[i+1].index))
    bm.free()

bvh = BVHTree.FromPolygons(body_verts, body_polys)

# Определим общий bbox кузова
all_x = [v.x for v in body_verts]
all_y = [v.y for v in body_verts]
all_z = [v.z for v in body_verts]
body_bbox = {
    "x": [round(min(all_x), 4), round(max(all_x), 4)],
    "y": [round(min(all_y), 4), round(max(all_y), 4)],
    "z": [round(min(all_z), 4), round(max(all_z), 4)],
}
print("\n=== BODY BBOX (excl. wheels) ===", body_bbox)

# Определим направление вперёд/назад по высоте носа vs кормы и положению лобового/багажника
# Проверим лучами сверху (Z=2.5 вниз) по продольной оси X=0
print("\n=== CENTERLINE TOP PROFILE (X=0, Y from min to max) ===")
centerline_top = []
y_min, y_max = min(all_y), max(all_y)
steps = 60
for i in range(steps + 1):
    y = y_min + (y_max - y_min) * i / steps
    loc, norm, idx, dist = bvh.ray_cast(Vector((0.0, y, 2.5)), Vector((0.0, 0.0, -1.0)))
    if loc:
        centerline_top.append([round(y, 4), round(loc.z, 4)])
        if i % 4 == 0:
            print(f"  Y={y:+.3f} -> top Z={loc.z:.4f}")

# Проверим лучами снизу (Z=-0.5 вверх) по X=0
print("\n=== CENTERLINE BOTTOM PROFILE (X=0) ===")
centerline_bot = []
for i in range(steps + 1):
    y = y_min + (y_max - y_min) * i / steps
    loc, norm, idx, dist = bvh.ray_cast(Vector((0.0, y, -0.5)), Vector((0.0, 0.0, 1.0)))
    if loc:
        centerline_bot.append([round(y, 4), round(loc.z, 4)])

# Определим какая сторона +Y / -Y является передом и задом
# Проверяем z на +1.9 vs -1.9 (капот ниже багажника? Или проверяем колёса/фары)
z_pos = [p[1] for p in centerline_top if 1.7 < p[0] < 2.2]
z_neg = [p[1] for p in centerline_top if -2.2 < p[0] < -1.7]
print(f"Avg top Z near +Y(1.7..2.2): {sum(z_pos)/max(1,len(z_pos)):.4f}, near -Y(-2.2..-1.7): {sum(z_neg)/max(1,len(z_neg)):.4f}")

# В 3BG specs: +Y = перед (Y_FRONT_BUMPER ~ +2.33, hood tip ~ 0.72), -Y = зад (Y_REAR_BUMPER ~ -2.36, trunk ~ 0.96).
# После glTF import может быть повёрнуто на 180 или оставлено как есть! Проверим по реальным числам!
front_sign = 1.0 if (sum(z_pos)/max(1,len(z_pos))) < (sum(z_neg)/max(1,len(z_neg))) else -1.0
print(f"Detected FRONT direction along Y: {'+Y' if front_sign > 0 else '-Y'}")

# 1. Контур переднего бампера (лучи спереди вдоль -front_sign*Y на разных Z и X)
print("\n=== FRONT BUMPER LOWER CONTOUR ===")
front_contour = {}
for z in [0.16, 0.19, 0.22, 0.26, 0.32, 0.40, 0.50, 0.62, 0.70]:
    row = []
    for xi in range(-18, 19):
        x = xi * 0.05
        orig = Vector((x, front_sign * 3.0, z))
        dire = Vector((0.0, -front_sign, 0.0))
        loc, norm, idx, dist = bvh.ray_cast(orig, dire)
        if loc and (loc.y * front_sign > 1.5):
            row.append([round(x, 3), round(loc.y, 4), round(loc.z, 4)])
    front_contour[f"z_{z:.2f}"] = row
    if row:
        mid = [p for p in row if abs(p[0]) < 0.01]
        edge = row[-1]
        print(f"  Z={z:.2f}: count={len(row)} center={mid[0] if mid else None} max_x={edge}")

# Минимальная высота Z нижней кромки переднего бампера по X
print("\n=== FRONT BUMPER BOTTOM EDGE (min Z for front bumper verts) ===")
front_bot_curve = []
for xi in range(-17, 18):
    x = xi * 0.05
    # Ищем самую переднюю точку на Z=0.22..0.35, затем идём вниз чтобы найти нижнюю кромку
    best_z = None
    best_y = None
    for v in body_verts:
        if abs(v.x - x) < 0.03 and v.y * front_sign > 1.75 and 0.10 < v.z < 0.35:
            if best_z is None or v.z < best_z:
                best_z = v.z
                best_y = v.y
    if best_z is not None:
        # Также найдём максимальный front Y в этой полосе по Z [best_z, best_z+0.06]
        front_ys = [v.y for v in body_verts if abs(v.x - x) < 0.03 and v.y * front_sign > 1.75 and best_z - 0.01 <= v.z <= best_z + 0.06]
        fy = max(front_ys, key=lambda yy: yy * front_sign) if front_ys else best_y
        front_bot_curve.append([round(x, 3), round(fy, 4), round(best_z, 4)])
for p in front_bot_curve[::3]:
    print(" ", p)

# 2. Контур заднего бампера (лучи сзади вдоль +front_sign*Y)
print("\n=== REAR BUMPER CONTOUR ===")
rear_contour = {}
for z in [0.18, 0.21, 0.24, 0.28, 0.34, 0.42, 0.52, 0.65, 0.80, 0.90, 0.96, 1.00]:
    row = []
    for xi in range(-18, 19):
        x = xi * 0.05
        orig = Vector((x, -front_sign * 3.0, z))
        dire = Vector((0.0, front_sign, 0.0))
        loc, norm, idx, dist = bvh.ray_cast(orig, dire)
        if loc and (loc.y * (-front_sign) > 1.5):
            row.append([round(x, 3), round(loc.y, 4), round(loc.z, 4)])
    rear_contour[f"z_{z:.2f}"] = row
    if row:
        mid = [p for p in row if abs(p[0]) < 0.01]
        edge = row[-1]
        print(f"  Z={z:.2f}: count={len(row)} center={mid[0] if mid else None} max_x={edge}")

print("\n=== REAR BUMPER BOTTOM EDGE ===")
rear_bot_curve = []
for xi in range(-17, 18):
    x = xi * 0.05
    cands = [v for v in body_verts if abs(v.x - x) < 0.03 and v.y * (-front_sign) > 1.75 and 0.12 < v.z < 0.36]
    if cands:
        min_z = min(v.z for v in cands)
        near_bot = [v for v in cands if v.z <= min_z + 0.05]
        ry = max((v.y for v in near_bot), key=lambda yy: yy * (-front_sign))
        rear_bot_curve.append([round(x, 3), round(ry, 4), round(min_z, 4)])
for p in rear_bot_curve[::3]:
    print(" ", p)

# 3. Контур крышки багажника (лучи сверху вниз в зоне багажника)
print("\n=== TRUNK LID SURFACE GRID ===")
trunk_grid = {}
for dy in [1.65, 1.75, 1.85, 1.95, 2.05, 2.12, 2.18, 2.22, 2.25, 2.28, 2.31]:
    y = -front_sign * dy
    row = []
    for xi in range(-15, 16):
        x = xi * 0.05
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, y, 2.0)), Vector((0.0, 0.0, -1.0)))
        if loc and loc.z > 0.70:
            row.append([round(x, 3), round(y, 4), round(loc.z, 4)])
    trunk_grid[f"dy_{dy:.2f}"] = row
    if row:
        mid = [p for p in row if abs(p[0]) < 0.01]
        print(f"  Y={y:+.3f}: count={len(row)} center={mid[0] if mid else None} edge={row[-1]}")

# 4. Порог / Sill contour между арками (лучи сбоку +X -> -X и -X -> +X)
print("\n=== SIDE SILL / ROCKER CONTOUR (X>0 side) ===")
sill_profile = {}
for z in [0.16, 0.18, 0.20, 0.23, 0.26, 0.30, 0.36, 0.45]:
    row = []
    for yi in range(-11, 12):
        y = yi * 0.10
        loc, norm, idx, dist = bvh.ray_cast(Vector((1.5, y, z)), Vector((-1.0, 0.0, 0.0)))
        if loc and loc.x > 0.55:
            row.append([round(y, 3), round(loc.x, 4), round(z, 3)])
    sill_profile[f"z_{z:.2f}"] = row
    if row:
        print(f"  Z={z:.2f}: count={len(row)} y=[{row[0][0]}, {row[-1][0]}] avg_x={sum(p[1] for p in row)/len(row):.4f} mid={[p for p in row if abs(p[0])<0.01]}")

# 5. Колёса и колёсные арки!
print("\n=== WHEELS DETAIL ===")
wheels_detail = {}
for obj in wheel_objs:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.free()
    cx = (min(xs)+max(xs))/2
    cy = (min(ys)+max(ys))/2
    cz = (min(zs)+max(zs))/2
    rad = (max(zs)-min(zs))/2
    wid = max(xs)-min(xs)
    d = {
        "name": obj.name,
        "origin_world": [round(c, 4) for c in obj.matrix_world.translation],
        "center": [round(cx, 4), round(cy, 4), round(cz, 4)],
        "x_range": [round(min(xs), 4), round(max(xs), 4)],
        "y_range": [round(min(ys), 4), round(max(ys), 4)],
        "z_range": [round(min(zs), 4), round(max(zs), 4)],
        "radius": round(rad, 4),
        "width": round(wid, 4),
    }
    wheels_detail[obj.name] = d
    print(" ", d)

# 6. Измеряем контур всех 4 колёсных арок на кузове!
# Для каждого колеса из его центра (cy, cz) стреляем лучами сбоку (X = ±1.5 внутрь) на сетке углов/радиусов чтобы найти край выреза арки и поверхность крыла
print("\n=== WHEEL ARCH FENDER SURFACE & OPENING CONTOUR ===")
arches_detail = {}
for wname, wd in wheels_detail.items():
    cx, cy, cz = wd["center"]
    side = 1.0 if cx > 0 else -1.0
    arch_pts = []
    # Проходим углы от -20° (спереди/сзади низ) до +200° через верх (90° = строго вверх)
    for deg in range(-15, 196, 15):
        ang = math.radians(deg)
        # ищем минимальный радиус от (cy, cz), при котором луч сбоку (side*1.5 -> -side) попадает в крыло (|x| > 0.72)
        found = None
        for r_mm in range(310, 460, 4):
            r = r_mm / 1000.0
            py = cy + r * math.cos(ang)
            pz = cz + r * math.sin(ang)
            if pz < 0.14:
                continue
            loc, norm, idx, dist = bvh.ray_cast(Vector((side * 1.5, py, pz)), Vector((-side, 0.0, 0.0)))
            if loc and abs(loc.x) > 0.72:
                found = [deg, round(r, 4), round(loc.x, 4), round(py, 4), round(pz, 4)]
                break
        if found:
            arch_pts.append(found)
    arches_detail[wname] = arch_pts
    print(f"  Arch {wname} (side={side:+.0f}, cy={cy:+.4f}, cz={cz:.4f}): {len(arch_pts)} pts")
    for p in arch_pts[::3]:
        print(f"    deg={p[0]:3d} r={p[1]:.3f} x={p[2]:+.4f} y={p[3]:+.4f} z={p[4]:.4f}")

# 7. Передняя решётка радиатора (W8 chrome grille slats)
print("\n=== FRONT GRILLE REGION (|x|<0.45, Z=0.50..0.76) ===")
grille_pts = []
for z in [0.54, 0.58, 0.62, 0.66, 0.70, 0.73]:
    row = []
    for xi in range(-9, 10):
        x = xi * 0.05
        loc, norm, idx, dist = bvh.ray_cast(Vector((x, front_sign * 3.0, z)), Vector((0.0, -front_sign, 0.0)))
        if loc:
            row.append([round(x, 3), round(loc.y, 4), round(z, 3)])
    grille_pts.append({"z": z, "pts": row})
    if row:
        print(f"  Z={z:.2f}: center={row[len(row)//2]} edge={row[-1]}")

out = {
    "front_sign": front_sign,
    "body_bbox": body_bbox,
    "objects": objs_info,
    "materials": mats_info,
    "centerline_top": centerline_top,
    "centerline_bot": centerline_bot,
    "front_contour": front_contour,
    "front_bot_curve": front_bot_curve,
    "rear_contour": rear_contour,
    "rear_bot_curve": rear_bot_curve,
    "trunk_grid": trunk_grid,
    "sill_profile": sill_profile,
    "wheels": wheels_detail,
    "arches": arches_detail,
    "grille": grille_pts,
}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
print(f"\nSaved measurements to {OUT_JSON}")

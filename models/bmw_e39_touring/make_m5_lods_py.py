#!/usr/bin/env python3
"""Build compact LOD1/LOD2 GLBs for E39 M5 directly from LOD0 (pure Python/numpy, no Blender needed).
Usage: python3 make_m5_lods_py.py <lod0.glb> <out_lod1.glb> <out_lod2.glb>
"""
import json
import math
import os
import struct
import sys
import numpy as np

CTYPE = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
CSIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
IDXCT = {np.dtype('u1'): 5121, np.dtype('u2'): 5123, np.dtype('u4'): 5125}

STRIP_KW = (
    'seat', 'headrest', 'dashboard', 'centerconsole', 'steeringwheel', 'gauge', 'radio',
    'climate', 'ihka', 'floor_mat', 'carpet', 'headliner', 'door_card', 'inner_metalframe',
    'engine_m57', 'merged_engine', 'clutch', 'crankshaft', 'camshaft', 'gearbox',
    'driveshaft', 'radiator', 'underbody', 'floorpan', 'spare_wheel', 'fuel_tank',
    'battery', 'seatbelt', 'door_opening_seal', 'inner_tl', 'saloon_parcel', 'saloon_trunk',
    'saloon_interior', 'saloon_thirdbrake', 'innershroud', 'sunroof_headliner',
    'merged_door_', 'door_fl_pivot_', 'pedal', 'shifter', 'handbrake',
)


def read_glb(path):
    d = open(path, 'rb').read()
    jl = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + jl])
    b = d[20 + jl + 8:]
    return j, b


def read_acc(j, b, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    dt = np.dtype(CTYPE[a['componentType']])
    nc = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(b, dtype=dt, count=a['count'] * nc, offset=off).reshape(a['count'], nc).copy()


def node_world_mats(nodes):
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i

    def mat_of(n):
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=float).reshape(4, 4).T
        M = np.eye(4)
        if 'rotation' in n:
            x, y, z, w = n['rotation']
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
                          [0, 0, 0, 1]])
            M = R @ M
        if 'scale' in n:
            s = n['scale']
            M = np.diag([s[0], s[1], s[2], 1.0]) @ M
        if 'translation' in n:
            T = np.eye(4)
            T[:3, 3] = n['translation']
            M = T @ M
        return M

    cache = {}

    def world(i):
        if i in cache:
            return cache[i]
        M = mat_of(nodes[i])
        if i in parent:
            M = world(parent[i]) @ M
        cache[i] = M
        return M

    res = [world(i) for i in range(len(nodes))]
    return res


def cluster_decimate(pos, nrm, idx, cell):
    """Vertex clustering decimation in world/local coords. Returns new pos, nrm, idx (triangles)."""
    if len(idx) == 0:
        return pos, nrm, idx
    # quantize positions to cells
    q = np.floor(pos / cell).astype(np.int64)
    # combine cell key with normal octant-ish bucket to preserve hard creases
    nq = np.round(nrm * 1.5).astype(np.int64)
    key = np.hstack([q, nq])
    uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    nv = len(first)
    new_pos = np.zeros((nv, 9), dtype=np.float64)
    cnt = np.bincount(inv, minlength=nv).astype(np.float64)
    for k in range(3):
        new_pos[:, k] = np.bincount(inv, weights=pos[:, k], minlength=nv) / cnt
        new_pos[:, 3 + k] = np.bincount(inv, weights=nrm[:, k], minlength=nv)
        np.divide(new_pos[:, 3 + k], cnt, out=new_pos[:, 3 + k])
        # normalize normal
    nl = np.linalg.norm(new_pos[:, 3:6], axis=1, keepdims=True)
    nl[nl < 1e-9] = 1.0
    new_pos[:, 3:6] /= nl
    tri = inv[idx.reshape(-1, 3)]
    # drop degenerate tris (same vertex index)
    keep = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
    tri = tri[keep]
    if len(tri) == 0:
        return pos[:0].astype(np.float32), nrm[:0].astype(np.float32), np.zeros((0, 3), dtype=np.int64)
    # remove duplicate vertex entries after merging (optional compact touched verts)
    used, new_inv = np.unique(tri, return_inverse=True)
    new_inv = new_inv.reshape(-1)
    return new_pos[used, :3].astype(np.float32), new_pos[used, 3:6].astype(np.float32), new_inv.reshape(-1, 3)


def gather_primitives(j, b, keep_node_fn):
    nodes = j['nodes']
    meshes = j['meshes']
    mats = j.get('materials', [])
    wm = node_world_mats(nodes)
    prims = []
    for ni, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        if not keep_node_fn(n.get('name', ''), ni):
            continue
        M = wm[ni]
        for pr in meshes[n['mesh']]['primitives']:
            at = pr['attributes']
            pos = read_acc(j, b, at['POSITION']).astype(np.float64)
            hom = np.hstack([pos, np.ones((len(pos), 1))])
            wp = (M @ hom.T).T[:, :3]
            nrm = read_acc(j, b, at['NORMAL']).astype(np.float64) if 'NORMAL' in at else np.zeros_like(wp)
            # rotate normals by 3x3
            wn = (np.linalg.inv(M[:3, :3]).T @ nrm.T).T
            nl = np.linalg.norm(wn, axis=1, keepdims=True)
            nl[nl < 1e-9] = 1.0
            wn /= nl
            idx = read_acc(j, b, pr['indices']).reshape(-1).astype(np.int64) if 'indices' in pr else np.arange(len(wp), dtype=np.int64)
            prims.append({'mat': pr.get('material', -1), 'pos': wp.astype(np.float32), 'nrm': wn.astype(np.float32), 'idx': idx})
    return prims


def write_merged_glb(out_path, prims, mats, cell, drop_interior_mat=True):
    # decimate each primitive and merge into one mesh with per-material primitive
    # collect per material
    by_mat = {}
    for pr in prims:
        pos, nrm = pr['pos'], pr['nrm']
        idx = pr['idx']
        if cell is not None:
            # cluster in local original coordinates (same world coords already)
            p3, n3, t3 = cluster_decimate(pos.astype(np.float64), nrm.astype(np.float64), idx, cell)
            pos, nrm = p3, n3
            idx = t3.reshape(-1)
        if len(idx) == 0:
            continue
        by_mat.setdefault(pr['mat'], []).append((pos, nrm, idx.reshape(-1, 3)))
    new_bin = bytearray()
    accs = []
    bvs = []

    def add_acc(arr, atype, ctype, target=None, minmax=False):
        while len(new_bin) % 4:
            new_bin.append(0)
        off = len(new_bin)
        data = arr.tobytes()
        new_bin.extend(data)
        bvs.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data), 'target': target})
        a = {'bufferView': len(bvs) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': atype}
        if minmax and atype == 'VEC3':
            a['min'] = [float(x) for x in arr.min(axis=0)]
            a['max'] = [float(x) for x in arr.max(axis=0)]
        accs.append(a)
        return len(accs) - 1

    out_prims = []
    used_mats = []
    mat_remap = {}
    total_tris = 0
    for mat_i in sorted(by_mat.keys()):
        if mat_i < 0 or mat_i >= len(mats):
            continue
        # skip interior / tiny-detail materials in LOD
        mname = mats[mat_i].get('name', '')
        if drop_interior_mat and any(k in mname.lower() for k in ('leather', 'wood', 'gauge', 'radio', 'climate', 'carpet', 'headliner', 'seatbelt', 'sw_')):
            continue
        pos_parts = []
        nrm_parts = []
        tri_parts = []
        base = 0
        for pos, nrm, tri in by_mat[mat_i]:
            pos_parts.append(pos)
            nrm_parts.append(nrm)
            tri_parts.append(tri + base)
            base += len(pos)
        if not pos_parts:
            continue
        pos = np.vstack(pos_parts).astype('<f4')
        nrm = np.vstack(nrm_parts).astype('<f4')
        tri = np.vstack(tri_parts).astype(np.int64)
        # re-index compact
        used, inv = np.unique(tri.reshape(-1), return_inverse=True)
        tri = inv.reshape(-1, 3)
        pos = pos[used]
        nrm = nrm[used]
        # dedupe identical (pos,nrm) verts
        key = np.ascontiguousarray(np.hstack([pos.view(np.uint32), nrm.view(np.uint32)]))
        u2, first, inv2 = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv2 = inv2.reshape(-1)
        pos = pos[first]
        nrm = nrm[first]
        tri = inv2[tri]
        keep = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
        tri = tri[keep]
        if len(tri) == 0:
            continue
        max_i = int(tri.max())
        if max_i <= 65535:
            idx_arr = tri.reshape(-1).astype('<u2')
            itype = 5123
        else:
            idx_arr = tri.reshape(-1).astype('<u4')
            itype = 5125
        # material cleanup: keep PBR factors, remove textures/extensions that need textures
        m = json.loads(json.dumps(mats[mat_i]))
        for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'):
            m.pop(k, None)
        pbr = m.get('pbrMetallicRoughness', {})
        for k in ('baseColorTexture', 'metallicRoughnessTexture'):
            pbr.pop(k, None)
        if any(k in mname.lower() for k in ('gauge', 'radio', 'climate', 'plate', 'wood', 'cover', 'honeycomb')):
            pbr['baseColorFactor'] = [0.03, 0.032, 0.036, 1.0]
        m['pbrMetallicRoughness'] = pbr
        if 'extensions' in m:
            # keep clearcoat? drop to save JSON bytes in LOD
            keep_ext = {}
            if 'KHR_materials_clearcoat' in m['extensions']:
                cc = m['extensions']['KHR_materials_clearcoat']
                keep_ext['KHR_materials_clearcoat'] = {'clearcoatFactor': cc.get('clearcoatFactor', 0.0), 'clearcoatRoughnessFactor': cc.get('clearcoatRoughnessFactor', 0.05)}
            if keep_ext:
                m['extensions'] = keep_ext
            else:
                m.pop('extensions', None)
        if mat_remap.get(mat_i) is None:
            mat_remap[mat_i] = len(used_mats)
            used_mats.append(m)
        pr_out = {'attributes': {}, 'indices': None, 'material': mat_remap[mat_i]}
        pr_out['attributes']['POSITION'] = add_acc(pos, 'VEC3', 5126, target=34962, minmax=True)
        pr_out['attributes']['NORMAL'] = add_acc(nrm, 'VEC3', 5126, target=34962)
        pr_out['indices'] = add_acc(idx_arr.reshape(-1, 1), 'SCALAR', itype, target=34963)
        out_prims.append(pr_out)
        total_tris += len(tri)
    while len(new_bin) % 4:
        new_bin.append(0)
    j = {
        'asset': {'version': '2.0', 'generator': 'drive-sim m5 lod builder'},
        'scene': 0,
        'scenes': [{'nodes': [0]}],
        'nodes': [{'name': 'LOD_Mesh', 'mesh': 0}],
        'meshes': [{'name': 'LOD_Mesh', 'primitives': out_prims}],
        'materials': used_mats,
        'accessors': accs,
        'bufferViews': bvs,
        'buffers': [{'byteLength': len(new_bin)}],
    }
    js = json.dumps(j, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(new_bin)
    out = struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(new_bin), 0x004E4942) + bytes(new_bin)
    open(out_path, 'wb').write(out)
    print(f'[PYLOD] {out_path}: {len(out)/1048576:.3f} MiB ({len(out)} B), tris={total_tris}, verts={sum(accs[p["attributes"]["POSITION"]]["count"] for p in out_prims)}, prims={len(out_prims)}')
    return total_tris


def is_exterior_node(name):
    lo = name.lower()
    return not any(k in lo for k in STRIP_KW)


def main():
    lod0, out1, out2 = sys.argv[1], sys.argv[2], sys.argv[3]
    j, b = read_glb(lod0)
    mats = j.get('materials', [])
    prims = gather_primitives(j, b, lambda nm, ni: is_exterior_node(nm))
    print('LOD1 candidate prims:', len(prims), 'tris before:', sum(len(p['idx']) // 3 for p in prims))
    # pick cell sizes to hit target triangle counts
    def tris_for_cell(prims, cell):
        tot = 0
        for pr in prims:
            p3, n3, t3 = cluster_decimate(pr['pos'].astype(np.float64), pr['nrm'].astype(np.float64), pr['idx'], cell)
            tot += len(t3)
        return tot
    # LOD1 target ~13500 tris
    c1 = 0.050
    # binary-ish search coarse
    for _ in range(12):
        t = tris_for_cell(prims, c1)
        if t > 15000:
            c1 *= 1.18
        elif t < 11500:
            c1 *= 0.86
        else:
            break
    print('LOD1 chosen cell', round(c1, 4), 'est tris', tris_for_cell(prims, c1))
    write_merged_glb(out1, prims, mats, c1, drop_interior_mat=True)
    # LOD2 target ~4800 tris
    c2 = c1 * 1.7
    for _ in range(12):
        t = tris_for_cell(prims, c2)
        if t > 5600:
            c2 *= 1.18
        elif t < 4200:
            c2 *= 0.86
        else:
            break
    print('LOD2 chosen cell', round(c2, 4), 'est tris', tris_for_cell(prims, c2))
    write_merged_glb(out2, prims, mats, c2, drop_interior_mat=True)


if __name__ == '__main__':
    main()

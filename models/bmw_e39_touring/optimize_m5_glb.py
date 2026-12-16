#!/usr/bin/env python3
"""Compact GLB post-processor for BMW E39 M5 LOD0..2.
- Removes TEXCOORD_0 from primitives whose materials are untextured.
- Welds identical vertices (POSITION+NORMAL[+UV]) inside primitives.
- Drops unused images/textures/samplers.
- Re-encodes all images to baseline JPEG SOF0 (quality=92, progressive=False, optimize=True).
- Rebuilds buffers with 4-byte alignment, no WebP/Draco.
Usage: python3 optimize_m5_glb.py <in.glb> <out.glb> [max_dim] [jpeg_quality]
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

CTYPE = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
COMPONENT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}


def read_glb(path):
    d = open(path, 'rb').read()
    if d[:4] != b'glTF':
        raise ValueError('not a GLB: ' + path)
    off = 12
    j = None
    b = b''
    while off < len(d):
        clen, ctype = struct.unpack('<II', d[off:off + 8])
        chunk = d[off + 8:off + 8 + clen]
        off += 8 + clen
        if ctype == 0x4E4F534A:
            j = json.loads(chunk)
        elif ctype == 0x004E4942:
            b = chunk
    return j, b


def read_accessor(j, b, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    dt = np.dtype(CTYPE[a['componentType']])
    nc = NCOMP[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0)
    count = a['count']
    if not stride or stride == dt.itemsize * nc:
        arr = np.frombuffer(b, dtype=dt, count=count * nc, offset=off).reshape(count, nc)
    else:
        arr = np.zeros((count, nc), dtype=dt)
        for i in range(count):
            arr[i] = np.frombuffer(b, dtype=dt, count=nc, offset=off + i * stride)
    return arr.copy()


def material_uses_texture(mat):
    if not mat:
        return False
    if 'normalTexture' in mat or 'emissiveTexture' in mat or 'occlusionTexture' in mat:
        return True
    pbr = mat.get('pbrMetallicRoughness', {})
    if 'baseColorTexture' in pbr or 'metallicRoughnessTexture' in pbr:
        return True
    exts = mat.get('extensions', {})
    for ev in exts.values():
        if isinstance(ev, dict):
            for k, v in ev.items():
                if k.lower().endswith('texture') and isinstance(v, dict) and 'index' in v:
                    return True
    return False


def optimize(in_path, out_path, jpeg_quality=92, keep_texcoords=True, max_dim=512):
    j, b = read_glb(in_path)
    mats = j.get('materials', [])
    images = j.get('images', [])
    textures = j.get('textures', [])
    samplers = j.get('samplers', [])
    # Determine which materials reference textures
    mat_tex = [material_uses_texture(m) for m in mats]
    # Re-encode images to baseline JPEG SOF0
    new_img_bytes = []
    for im, img in enumerate(images):
        bv = j['bufferViews'][img['bufferView']]
        off = bv.get('byteOffset', 0)
        raw = b[off:off + bv['byteLength']]
        pim = Image.open(io.BytesIO(raw))
        if pim.mode in ('RGBA', 'LA', 'P'):
            pim = pim.convert('RGB')
        elif pim.mode not in ('RGB', 'L'):
            pim = pim.convert('RGB')
        if max_dim and max(pim.size) > max_dim:
            sc = max_dim / float(max(pim.size))
            nw = max(64, int(round(pim.size[0] * sc)))
            nh = max(64, int(round(pim.size[1] * sc)))
            pim = pim.resize((nw, nh), Image.LANCZOS)
        bio = io.BytesIO()
        pim.save(bio, format='JPEG', quality=jpeg_quality, progressive=False, optimize=True)
        new_img_bytes.append(bio.getvalue())
        print(f'[OPT] image {im} {img.get("name")} {pim.size} {pim.mode}: {len(raw)} -> {len(bio.getvalue())} B')
    # Build new buffer/accessors/bufferViews
    new_bin = bytearray()
    new_accessors = []
    new_bufferViews = []

    def add_view(data, target=None):
        while len(new_bin) % 4:
            new_bin.append(0)
        off = len(new_bin)
        new_bin.extend(data)
        bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target is not None:
            bv['target'] = target
        new_bufferViews.append(bv)
        return len(new_bufferViews) - 1

    def add_accessor(arr, atype, ctype, target=None, minmax=False, normalized=False):
        bv_idx = add_view(arr.tobytes(), target=target)
        acc = {'bufferView': bv_idx, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': atype}
        if normalized:
            acc['normalized'] = True
        if minmax and atype == 'VEC3':
            acc['min'] = [float(x) for x in arr.min(axis=0)]
            acc['max'] = [float(x) for x in arr.max(axis=0)]
        new_accessors.append(acc)
        return len(new_accessors) - 1

    for mi, mesh in enumerate(j.get('meshes', [])):
        prims_out = []
        for pi, pr in enumerate(mesh.get('primitives', [])):
            at = pr['attributes']
            mat_i = pr.get('material', -1)
            textured = keep_texcoords and (0 <= mat_i < len(mats)) and mat_tex[mat_i]
            pos = read_accessor(j, b, at['POSITION']).astype('<f4')
            if 'NORMAL' in at:
                nrm = read_accessor(j, b, at['NORMAL']).astype('<f4')
            else:
                nrm = None
            uv = read_accessor(j, b, at['TEXCOORD_0']).astype('<f4') if (textured and 'TEXCOORD_0' in at) else None
            idx = read_accessor(j, b, pr['indices']).reshape(-1).astype(np.int64) if 'indices' in pr else np.arange(len(pos), dtype=np.int64)
            # weld identical attributes
            cols = [pos.view(np.uint32)]
            if nrm is not None:
                cols.append(nrm.view(np.uint32))
            if uv is not None:
                cols.append(uv.view(np.uint32))
            key = np.ascontiguousarray(np.hstack(cols))
            # np.unique sorted; use return_index preserving new vertex table; indices remap
            uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)
            new_pos = pos[first]
            new_nrm = nrm[first] if nrm is not None else None
            new_uv = uv[first] if uv is not None else None
            new_idx = inv[idx]
            attrs_out = {}
            attrs_out['POSITION'] = add_accessor(new_pos, 'VEC3', 5126, target=34962, minmax=True)
            if new_nrm is not None:
                attrs_out['NORMAL'] = add_accessor(new_nrm, 'VEC3', 5126, target=34962)
            if new_uv is not None:
                attrs_out['TEXCOORD_0'] = add_accessor(new_uv, 'VEC2', 5126, target=34962)
            max_i = int(new_idx.max()) if len(new_idx) else 0
            if max_i <= 65535:
                idx_arr = new_idx.astype('<u2')
                itype = 5123
            else:
                idx_arr = new_idx.astype('<u4')
                itype = 5125
            out_pr = {'attributes': attrs_out}
            out_pr['indices'] = add_accessor(idx_arr.reshape(-1, 1), 'SCALAR', itype, target=34963)
            if 'material' in pr:
                out_pr['material'] = pr['material']
            if 'mode' in pr:
                out_pr['mode'] = pr['mode']
            if 'targets' in pr:
                out_pr['targets'] = pr['targets']
            prims_out.append(out_pr)
        mesh['primitives'] = prims_out
    # Rebuild textures/images/samplers only for referenced textures
    used_textures = set()
    for m in mats:
        if 'normalTexture' in m:
            used_textures.add(m['normalTexture']['index'])
        if 'emissiveTexture' in m:
            used_textures.add(m['emissiveTexture']['index'])
        if 'occlusionTexture' in m:
            used_textures.add(m['occlusionTexture']['index'])
        pbr = m.get('pbrMetallicRoughness', {})
        if 'baseColorTexture' in pbr:
            used_textures.add(pbr['baseColorTexture']['index'])
        if 'metallicRoughnessTexture' in pbr:
            used_textures.add(pbr['metallicRoughnessTexture']['index'])
    # remap textures, images, samplers
    if used_textures:
        tex_map = {}
        img_map = {}
        smp_map = {}
        new_textures = []
        new_images = []
        new_samplers = []
        for ti in sorted(used_textures):
            t = textures[ti]
            nt = {}
            if 'sampler' in t:
                si = t['sampler']
                if si not in smp_map:
                    smp_map[si] = len(new_samplers)
                    new_samplers.append(samplers[si])
                nt['sampler'] = smp_map[si]
            if 'source' in t:
                ii = t['source']
                if ii not in img_map:
                    img_map[ii] = len(new_images)
                    new_images.append({'bufferView': add_view(new_img_bytes[ii]), 'mimeType': 'image/jpeg', 'name': images[ii].get('name', f'image_{ii}')})
                nt['source'] = img_map[ii]
            tex_map[ti] = len(new_textures)
            new_textures.append(nt)
        def remap_tex_obj(obj):
            if isinstance(obj, dict) and 'index' in obj and obj['index'] in tex_map:
                obj['index'] = tex_map[obj['index']]
        for m in mats:
            for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'):
                if k in m:
                    remap_tex_obj(m[k])
            pbr = m.get('pbrMetallicRoughness', {})
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                if k in pbr:
                    remap_tex_obj(pbr[k])
        j['textures'] = new_textures
        j['images'] = new_images
        if new_samplers:
            j['samplers'] = new_samplers
        else:
            j.pop('samplers', None)
    else:
        for k in ('textures', 'images', 'samplers'):
            j.pop(k, None)
        for m in mats:
            for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'):
                m.pop(k, None)
            pbr = m.get('pbrMetallicRoughness', {})
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                pbr.pop(k, None)
    # remove unused materials? keep (cleanup may reference names)
    while len(new_bin) % 4:
        new_bin.append(0)
    j['accessors'] = new_accessors
    j['bufferViews'] = new_bufferViews
    buffers = [{'byteLength': len(new_bin)}]
    j['buffers'] = buffers
    # ensure no Draco / WebP extensions
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in j:
            exts = [e for e in j[k] if e != 'KHR_draco_mesh_compression']
            if exts:
                j[k] = exts
            else:
                j.pop(k, None)
    js = json.dumps(j, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(new_bin)
    out = bytearray()
    out += struct.pack('<4sII', b'glTF', 2, total)
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(new_bin), 0x004E4942) + bytes(new_bin)
    with open(out_path, 'wb') as f:
        f.write(out)
    print(f'[OPT] {in_path} ({os.path.getsize(in_path)/1048576:.3f} MiB) -> {out_path} ({len(out)/1048576:.3f} MiB) accessors={len(new_accessors)} views={len(new_bufferViews)} images={len(j.get("images", []))}')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('usage: optimize_m5_glb.py <in.glb> <out.glb> [max_dim] [jpeg_quality]')
        sys.exit(2)
    md = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    q = int(sys.argv[4]) if len(sys.argv) > 4 else 92
    optimize(sys.argv[1], sys.argv[2], jpeg_quality=q, max_dim=md)

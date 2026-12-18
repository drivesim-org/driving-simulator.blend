#!/usr/bin/env python3
"""Audit all CW and RM items against nearby custom GLB deck surfaces and FSB GM_ASPHALT."""
import json, math, os, struct, sys
import numpy as np
BASE = os.path.dirname(os.path.abspath(__file__))
REDZONE = os.path.dirname(os.path.dirname(BASE))
sys.path.insert(0, os.path.join(os.path.dirname(BASE), 'mz_crosswalks'))
import fsb_exact as fx
TILES12 = [(399,398),(399,399),(399,400),(400,398),(400,399),(400,400),(401,398),(401,399),(401,400),(402,398),(402,399),(402,400)]
idx = fx.ExactFSBIndex(tiles=TILES12)
LM = json.load(open('/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json'))
ASSETS = '/home/user/Documents/driving-simulator.blend/docs/game_assets'
by_id = {b['id']: b for b in LM['buildings']}

def read_glb_all(path):
    raw = open(path, 'rb').read()
    jlen = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20+jlen].decode('utf-8'))
    bin_off = 20 + jlen + 8
    mats = gltf.get('materials', [])
    def read_acc(ai):
        acc = gltf['accessors'][ai]; bv = gltf['bufferViews'][acc['bufferView']]
        off = bin_off + bv.get('byteOffset',0) + acc.get('byteOffset',0)
        ct = {5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}[acc['componentType']]
        nc = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[acc['type']]
        arr = np.frombuffer(raw, dtype=ct, count=acc['count']*nc, offset=off)
        return arr.reshape(acc['count'], nc) if nc>1 else arr
    tris=[]; tri_mats=[]
    for mesh in gltf.get('meshes', []):
        for pr in mesh.get('primitives', []):
            mi = pr.get('material', -1)
            mn = mats[mi].get('name', '?') if 0 <= mi < len(mats) else '?'
            pos = read_acc(pr['attributes']['POSITION']).astype(np.float64)
            ia = read_acc(pr['indices']).ravel().astype(np.int32).reshape(-1,3) if 'indices' in pr else np.arange(len(pos),dtype=np.int32).reshape(-1,3)
            tris.append(pos[ia]); tri_mats.extend([mn]*len(ia))
    if not tris: return np.zeros((0,3,3)), np.array([])
    return np.concatenate(tris,0), np.array(tri_mats)

def prep_deck(bid):
    b = by_id[bid]
    ax, az = float(b['x']), float(b['z'])
    ay = idx.hgt_at(ax, az) + float(b.get('yOffset', 0.0))
    t, tm = read_glb_all(os.path.join(ASSETS, b['glb']))
    if len(t)==0: return None
    wt = np.empty_like(t)
    wt[:,:,0] = ax + t[:,:,0]; wt[:,:,1] = ay + t[:,:,1]; wt[:,:,2] = az + t[:,:,2]
    x0,y0,z0 = wt[:,0,0],wt[:,0,1],wt[:,0,2]
    x1,y1,z1 = wt[:,1,0],wt[:,1,1],wt[:,1,2]
    x2,y2,z2 = wt[:,2,0],wt[:,2,1],wt[:,2,2]
    return (wt, tm, np.minimum(np.minimum(x0,x1),x2), np.maximum(np.maximum(x0,x1),x2),
            np.minimum(np.minimum(z0,z1),z2), np.maximum(np.maximum(z0,z1),z2))

def query_deck(deck, px, pz, eps=0.005, y_min=None, y_max=None):
    wt, tm, xmin, xmax, zmin, zmax = deck
    sel = (px>=xmin)&(px<=xmax)&(pz>=zmin)&(pz<=zmax)
    ids = np.where(sel)[0]
    if len(ids)==0: return []
    x0,y0,z0 = wt[ids,0,0],wt[ids,0,1],wt[ids,0,2]
    x1,y1,z1 = wt[ids,1,0],wt[ids,1,1],wt[ids,1,2]
    x2,y2,z2 = wt[ids,2,0],wt[ids,2,1],wt[ids,2,2]
    den=(z1-z2)*(x0-x2)+(x2-x1)*(z0-z2)
    ok=np.abs(den)>1e-10
    ids=ids[ok]; den=den[ok]
    x0,y0,z0 = wt[ids,0,0],wt[ids,0,1],wt[ids,0,2]
    x1,y1,z1 = wt[ids,1,0],wt[ids,1,1],wt[ids,1,2]
    x2,y2,z2 = wt[ids,2,0],wt[ids,2,1],wt[ids,2,2]
    w0=((z1-z2)*(px-x2)+(x2-x1)*(pz-z2))/den
    w1=((z2-z0)*(px-x2)+(x0-x2)*(pz-z2))/den
    w2=1-w0-w1
    ins=(w0>=-eps)&(w1>=-eps)&(w2>=-eps)
    g=ids[ins]
    if len(g)==0: return []
    ys=w0[ins]*wt[g,0,1]+w1[ins]*wt[g,1,1]+w2[ins]*wt[g,2,1]
    out=[]
    for k in range(len(g)):
        out.append((float(ys[k]), str(tm[g[k]])))
    out.sort(key=lambda x:-x[0])
    return out[:6]

cw = json.load(open(os.path.join(REDZONE,'microzones/mz_crosswalks/mz_crosswalks_manifest.json')))['items']
rm = json.load(open(os.path.join(REDZONE,'microzones/mz_road_markings_v2/road_markings_v2_manifest.json')))['meta']

# candidate custom deck GLBs across redzone
cand_ids = []
for b in LM['buildings']:
    bid = b.get('id','')
    if bid.startswith(('bz_','uf1_','uf2_','uf3_','zob_','theodor_','baunatal_')):
        if bid in ('bz_redzone_junction_microdetails','bz_redzone_road_markings_v2'): continue
        # only those with non-ascii? include those with groundMask/drivableDecks or complex streetscapes
        if b.get('groundMask') or b.get('groundMasks') or b.get('drivableDecks') or any(tok in bid.lower() for tok in ('streetscape','roundabout','plaza','ground','road','curb','median','micro','detail')):
            cand_ids.append(bid)
print("candidate decks:", len(cand_ids), cand_ids)

decks={}
for bid in cand_ids:
    d = prep_deck(bid)
    if d is not None:
        wt = d[0]
        decks[bid] = d
        print(f"  {bid:42s} tris={len(wt):6d} x[{d[2].min():7.1f}..{d[3].max():7.1f}] y[{wt[:,:,1].min():6.1f}..{wt[:,:,1].max():6.1f}] z[{d[4].min():7.1f}..{d[5].max():7.1f}]")

# For each deck, find CW/RM items whose center falls within 0.6m of any deck triangle and whose y_top/base within 1.0m of deck y
def check_items(tag, items, is_cw):
    hits=[]
    for it in items:
        x,z = float(it['x']), float(it['z'])
        if is_cw:
            y_ref = float(it.get('y_base', it.get('y_top', 0.0)))
            y_top = float(it.get('y_top', y_ref+0.8))
            kind = it['type']; label=it.get('label','')
            # footprint half extents
            hal = float(it.get('along',0.3))*0.5; hw = float(it.get('width',0.3))*0.5
        else:
            kind = it.get('kind','')
            label = f"{kind}:{it.get('road_name','')}"
            y_top = 0; y_ref = 0
        for bid, deck in decks.items():
            if abs(x - 0.0) > 1e5: pass
            q = query_deck(deck, x, z, eps=0.01)
            if not q: continue
            # only consider heights near item base/top if y_ref>0
            near = []
            for y,mn in q:
                if is_cw:
                    if abs(y - y_ref) <= 1.2 or (y >= y_ref-0.2 and y <= y_top+0.3):
                        near.append((round(y,3), mn))
                    elif y > y_ref-0.05:
                        # ground higher than item base (buried) - check if within 1m
                        near.append((round(y,3), mn))
                else:
                    # RM: query deck at item; FSB y
                    fsb_y = idx.hgt_at(x,z)
                    if abs(y - fsb_y) < 1.5:
                        near.append((round(y,3), mn))
            if near:
                hits.append((kind, label, round(x,2), round(z,2), round(y_ref,3) if is_cw else None, round(y_top,3) if is_cw else None, bid, near[:3]))
    return hits

print("\n=== CW items over custom decks ===")
h = check_items('CW', cw, True)
for x in h: print("  ", x)

print("\n=== RM items over custom decks ===")
rm_items = []
for k, arr in rm.items():
    for it in arr:
        it2 = dict(it); it2['_k'] = k
        rm_items.append(it2)
h2 = check_items('RM', rm_items, False)
for x in h2: print("  ", x)

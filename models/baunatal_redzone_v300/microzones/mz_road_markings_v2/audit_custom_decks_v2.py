#!/usr/bin/env python3
"""Comprehensive audit of mz_crosswalks & mz_road_markings_v2 items vs FSB and nearby custom deck GLBs.
Upward-facing surface filter, footprint sampling, classification, JSON+text summary. ASCII only."""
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

def read_glb_tris(path):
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

def prep(bid):
    b = by_id[bid]
    ax, az = float(b['x']), float(b['z'])
    ay = idx.hgt_at(ax, az) + float(b.get('yOffset', 0.0))
    t, tm = read_glb_tris(os.path.join(ASSETS, b['glb']))
    if len(t)==0: return None
    wt = np.empty_like(t)
    wt[:,:,0] = ax + t[:,:,0]; wt[:,:,1] = ay + t[:,:,1]; wt[:,:,2] = az + t[:,:,2]
    # compute upward normal (Y component) using cross product
    v0 = wt[:,0]; v1 = wt[:,1]; v2 = wt[:,2]
    # In world X East, Y Up, Z South: normal = cross(v1-v0, v2-v0) -> Y component
    e1 = v1 - v0; e2 = v2 - v0
    ny = e1[:,2]*e2[:,0] - e1[:,0]*e2[:,2]
    # orient upward: take abs(ny) because winding may be either; but skip near-vertical where |ny|/norm small
    cr = np.cross(e1, e2)
    ln = np.linalg.norm(cr, axis=1)
    up_frac = np.abs(cr[:,1]) / np.maximum(ln, 1e-12)
    horiz = up_frac >= 0.65
    wt = wt[horiz]; tm = tm[horiz]
    if len(wt)==0: return None
    x0,z0 = wt[:,0,0],wt[:,0,2]; x1,z1 = wt[:,1,0],wt[:,1,2]; x2,z2 = wt[:,2,0],wt[:,2,2]
    return (wt, tm, np.minimum(np.minimum(x0,x1),x2), np.maximum(np.maximum(x0,x1),x2),
            np.minimum(np.minimum(z0,z1),z2), np.maximum(np.maximum(z0,z1),z2))

def query(deck, px, pz, eps=0.005):
    wt, tm, xmin,xmax,zmin,zmax = deck
    if px < xmin.min() or px > xmax.max() or pz < zmin.min() or pz > zmax.max(): return []
    sel=(px>=xmin)&(px<=xmax)&(pz>=zmin)&(pz<=zmax)
    ids=np.where(sel)[0]
    if len(ids)==0: return []
    x0,y0,z0 = wt[ids,0,0],wt[ids,0,1],wt[ids,0,2]
    x1,y1,z1 = wt[ids,1,0],wt[ids,1,1],wt[ids,1,2]
    x2,y2,z2 = wt[ids,2,0],wt[ids,2,1],wt[ids,2,2]
    den=(z1-z2)*(x0-x2)+(x2-x1)*(z0-z2)
    ok=np.abs(den)>1e-10
    ids=ids[ok]; den=den[ok]
    if len(ids)==0: return []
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
    return out

cand_ids = []
for b in LM['buildings']:
    bid = b.get('id','')
    if bid in ('bz_redzone_junction_microdetails','bz_redzone_road_markings_v2'): continue
    if bid.startswith(('bz_','uf1_','uf2_','uf3_','zob_','theodor_','baunatal_')):
        if b.get('groundMask') or b.get('groundMasks') or b.get('drivableDecks') or any(tok in bid.lower() for tok in ('streetscape','roundabout','plaza','ground','road','curb','median','micro','detail')):
            cand_ids.append(bid)
decks = {}
for bid in cand_ids:
    d = prep(bid)
    if d is not None: decks[bid] = d

def classify(m):
    ml = m.lower()
    if any(t in ml for t in ('asph', 'road', 'junction', 'resurf', 'shoulder', 'apron', 'lane', 'roadway', 'crossingasphal', 'carriage')):
        return 'ROAD'
    if any(t in ml for t in ('gutter','cobble','gully','sett')):
        return 'GUTTER'
    if any(t in ml for t in ('curb','kerb','bordstein')):
        return 'CURB'
    if any(t in ml for t in ('paver','paving','pave','plaza')):
        return 'PAVER'
    if any(t in ml for t in ('grass','verge','lawn','mound','leaf')):
        return 'VERGE'
    if any(t in ml for t in ('paint','mark','stripe','red','white')):
        return 'PAINT'
    return 'OTHER'

cw = json.load(open(os.path.join(REDZONE,'microzones/mz_crosswalks/mz_crosswalks_manifest.json')))['items']
rm = json.load(open(os.path.join(REDZONE,'microzones/mz_road_markings_v2/road_markings_v2_manifest.json')))['meta']

# Build deck bboxes for quick prefilter
def check_cw_footprint(it):
    x,z = float(it['x']), float(it['z'])
    tx,tz = float(it['tx']), float(it['tz']); tl=math.hypot(tx,tz) or 1.0; tx,tz=tx/tl,tz/tl; nx,nz=-tz,tx
    hal = float(it.get('along',0.3))*0.5; hw = float(it.get('width',0.3))*0.5
    ky = float(it['ky']); ytop = float(it['y_top'])
    pts = [(x,z)]
    for su in (-1.0,0.0,1.0):
        for sv in (-1.0,0.0,1.0):
            if su==0 and sv==0: continue
            pts.append((x+tx*su*hal+nx*sv*hw, z+tz*su*hal+nz*sv*hw))
    res = {}
    for bid, deck in decks.items():
        # check center first
        r = query(deck, x, z)
        if not r: continue
        near = [(y,m) for y,m in r if abs(y-ky) < 2.0]
        if not near: continue
        dy, mat = near[0]
        # also check corners for road/median overlap
        corner_classes = set()
        for px,pz in pts[1:]:
            rr = query(deck, px, pz)
            if rr:
                nn = [(y,m) for y,m in rr if abs(y-ky) < 2.0]
                if nn: corner_classes.add(classify(nn[0][1]))
        res[bid] = {'deck_y': round(dy,3), 'mat': mat, 'cls': classify(mat), 'delta': round(ky-dy,3), 'corner_cls': sorted(corner_classes)}
    return res

print("=== CW ITEMS OVER CUSTOM DECKS (upward decks, |dy-ky|<2m) ===")
cw_hits = []
for it in cw:
    rr = check_cw_footprint(it)
    if rr:
        cw_hits.append((it, rr))
        for bid, d in rr.items():
            if d['cls'] in ('ROAD','GUTTER','CURB') or abs(d['delta']) > 0.025:
                print(f"CW {it['type']:14s} {it['label']:30s} ({float(it['x']):8.2f},{float(it['z']):8.2f}) ky={it['ky']:.3f} ytop={it['y_top']:.3f} d_in={it['d_in']} | {bid:32s} dy={d['deck_y']:.3f} d={d['delta']:+.3f} {d['cls']:6s} corners={d['corner_cls']} mat={d['mat']}")
print("TOTAL CW items hitting custom decks:", len(cw_hits), "/", len(cw))

print("\n=== RM ITEMS OVER CUSTOM DECKS (upward decks, |dy-fsb|<2m) ===")
for k, arr in rm.items():
    for it in arr:
        x,z = float(it['x']), float(it['z'])
        hits = idx.hits_at(x,z)
        asph = [y for m,y,_ in hits if m==0]
        fsb_y = max(asph) if asph else idx.hgt_at(x,z)
        for bid, deck in decks.items():
            r = query(deck, x, z)
            if not r: continue
            near = [(y,m) for y,m in r if abs(y-fsb_y) < 2.0]
            if not near: continue
            dy, mat = near[0]
            cls = classify(mat)
            delta = fsb_y - dy
            if cls in ('ROAD','GUTTER') or abs(delta) > 0.025:
                print(f"RM {k:10s} {it.get('road_name','')[:24]:24s} ({x:8.2f},{z:8.2f}) fsb_y={fsb_y:.3f} e={it.get('edge_id')} | {bid:32s} dy={dy:.3f} d={delta:+.3f} {cls:6s} mat={mat}")

# dump CW hits json
out=[]
for it, rr in cw_hits:
    out.append({'type': it['type'], 'label': it['label'], 'x': it['x'], 'z': it['z'], 'ky': it['ky'], 'y_top': it['y_top'], 'd_in': it['d_in'], 'decks': rr})
json.dump(out, open('/tmp/cw_deck_hits.json','w'), indent=1)

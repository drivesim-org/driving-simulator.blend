#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
The far silhouettes (<id>_lod2.glb) made anew from the medium models (<id>_lod1.glb) with meshoptimizer's
simplifier (gltfpack): the textures and what is never seen from afar (under the bonnet, the instruments) taken
out, everything merged into one mesh with a primitive per material, simplified to about 5,000 triangles across
the seams of its attributes (-sp) so that the panels stay closed.

Blender's collapse decimation of the one joined mesh (optimize_game_glbs.py) tore the bodies open and left more
triangles than LOD1 has.  Models whose LOD2 keeps its joints (people, trams) are left alone.

  npm i gltfpack && python3 tools/rebuild_lod2.py [out-dir]
"""
import json,struct,subprocess,glob,os,sys,tempfile
A=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'docs','game_assets')+os.sep
OUT=(sys.argv[1] if len(sys.argv)>1 else A).rstrip('/')+'/'; os.makedirs(OUT,exist_ok=True)
TMP=tempfile.mkdtemp()
def strip(o):
    if isinstance(o,dict):
        for k in list(o.keys()):
            if isinstance(o[k],dict) and 'index' in o[k] and k.lower().endswith('texture'): del o[k]
            else: strip(o[k])
    elif isinstance(o,list):
        for v in o: strip(v)
def flat(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); rest=b[20+n:]
    DROP=('cap_','copper','synchro','gauge','climatronic','screen','cast_iron','hdpe','tank_translucent','door_warning','trunk_carpet','wood_')
    names=[m.get('name','').lower() for m in j.get('materials',[])]
    for m in j.get('meshes',[]):
        keep=[p for p in m['primitives'] if not ('material' in p and any(k in names[p['material']] for k in DROP))]
        if keep: m['primitives']=keep
    strip(j.get('materials',[]))
    for k in ('images','textures','samplers'): j.pop(k,None)
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
    out=os.path.join(TMP,'flat.glb')
    open(out,'wb').write(b[:8]+struct.pack('<I',12+8+len(js)+len(rest))+struct.pack('<I',len(js))+b'JSON'+js+rest)
    return out
def info(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n])
    tris=0;draws=0
    for nd in j.get('nodes',[]):
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']:
                draws+=1; tris+=j['accessors'][p['indices']]['count']//3 if 'indices' in p else 0
    return j,tris,draws,len(b)
for f2 in sorted(glob.glob(A+'*_lod2.glb')):
    id=os.path.basename(f2)[:-9]
    j2,t2,d2,s2=info(f2)
    if len(j2['nodes'])!=1: print('SKIP',id,len(j2['nodes'])); continue
    j1,t1,d1,s1=info(A+id+'_lod1.glb')
    ratio=max(0.08,min(0.6,4500/max(1,t1)))
    o=OUT+id+'_lod2.glb'
    src=flat(A+id+'_lod1.glb')
    r=subprocess.run(['npx','gltfpack','-i',src,'-o',o,'-noq','-km','-mm','-si','%.3f'%ratio,'-sp'],capture_output=True,text=True)
    if not os.path.exists(o): print('FAIL',id,r.stderr[-200:]); continue
    jn,tn,dn,sn=info(o)
    print(id,'lod1',t1,d1,'old',t2,d2,s2//1024,'new',tn,dn,sn//1024,'nodes',len(jn['nodes']),'imgs',len(j1.get('images',[])),len(jn.get('images',[])))

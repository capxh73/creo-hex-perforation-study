"""Check a planar STEP result against an independently generated fixture oracle.
No Creo or plugin imports. An exported STEP must retain fixture coordinates.
Exit 0 means all geometric checks passed; 1 means mismatch.
"""
import argparse, json, math
from pathlib import Path
import cadquery as cq

def read(path):
    return cq.importers.importStep(str(path)).val()

def loops_at(shape, z):
    faces=[]
    for f in shape.Faces():
        bb=f.BoundingBox()
        if abs(bb.zmin-z)<1e-5 and abs(bb.zmax-z)<1e-5:
            faces.append(f)
    if len(faces)!=1:
        raise ValueError(f"expected one planar cap at z={z}, found {len(faces)}")
    return len(faces[0].Wires())-1

def verify(folder, actual_path, volume_tol):
    manifest=json.loads((folder/'manifest.json').read_text())
    orig=read(folder/'before.step')
    oracle=read(folder/'expected.step')
    actual=read(actual_path)
    if not actual.isValid() or len(actual.Solids())!=1:
        return {'pass':False,'reason':'invalid geometry or not one solid'}
    common=actual.intersect(oracle)
    av,ev,cv=actual.Volume(),oracle.Volume(),common.Volume()
    extra=max(0,av-cv)
    missing=max(0,ev-cv)
    planned=manifest['full']+len(manifest['existing_openings'])
    thickness=manifest['plate_size'][2]
    try:
        caps=[loops_at(actual,z) for z in (0,thickness)]
    except ValueError as e:
        return {'pass':False,'reason':str(e)}
    removed=orig.Volume()-av
    return {'pass':extra<=volume_tol and missing<=volume_tol and caps==[planned,planned] and abs(removed-manifest['expected_removed_volume_mm3'])<=volume_tol,
            'expected_internal_loops_each_cap':planned,'actual_internal_loops_bottom_top':caps,'planned_edge_notches':manifest['edge'],
            'actual_removed_volume_mm3':removed,'expected_removed_volume_mm3':manifest['expected_removed_volume_mm3'],
            'excess_material_mm3':extra,'missing_material_mm3':missing,'volume_tolerance_mm3':volume_tol,
            'note':'global geometry equivalence to the oracle; not a per-hole centre-tolerance claim'}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('fixture',type=Path)
    p.add_argument('actual',type=Path)
    p.add_argument('--volume-tol',type=float,default=.1)
    args=p.parse_args()
    if not math.isfinite(args.volume_tol) or args.volume_tol<=0: p.error('positive finite tolerance required')
    result=verify(args.fixture,args.actual,args.volume_tol)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['pass'] else 1)

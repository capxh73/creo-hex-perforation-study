"""Run both independent geometry checks with fixture provenance verification."""
import argparse, hashlib, json, math
from pathlib import Path
import cadquery as cq
from check import verify
from check_full_loops import records, inspect

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def run(folder,actual,volume_tol=.1,bbox_tol=.01,area_tol=.01):
    out={'pass':False}
    try:
        manifest=json.loads((folder/'manifest.json').read_text())
        expected_hashes={n:manifest[n+'_sha256'] for n in ('before.step','holes.csv','expected.step')}
        actual_hashes={n:sha(folder/n) for n in expected_hashes}
        out.update(fixture=manifest['fixture'],fixture_hashes=actual_hashes,actual_sha256=sha(actual),cadquery_version=cq.__version__)
        if actual_hashes!=expected_hashes:
            out['reason']='fixture files do not match manifest';return out
        out['global_geometry']=verify(folder,actual,volume_tol)
        if not out['global_geometry']['pass']:
            out['reason']='global geometry mismatch';return out
        expected,m=records(folder)
        shape=cq.importers.importStep(str(actual)).val()
        z=m['plate_origin'][2]
        caps=[inspect(shape,h,expected,bbox_tol,area_tol) for h in (z,z+m['plate_size'][2])]
        out['full_and_original_loops']={'bbox_tolerance_mm':bbox_tol,'loop_area_tolerance_mm2':area_tol,'caps':caps}
        out['pass']=all(c['pass'] for c in caps)
    except (OSError,ValueError,RuntimeError,KeyError,TypeError) as e:
        out['reason']=str(e)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('fixture',type=Path);p.add_argument('actual',type=Path)
    p.add_argument('--volume-tol',type=float,default=.1);p.add_argument('--bbox-tol',type=float,default=.01);p.add_argument('--area-tol',type=float,default=.01)
    a=p.parse_args()
    if any(not math.isfinite(v) or v<=0 for v in (a.volume_tol,a.bbox_tol,a.area_tol)):p.error('tolerances must be finite and positive')
    out=run(a.fixture,a.actual,a.volume_tol,a.bbox_tol,a.area_tol)
    print(json.dumps(out,indent=2));raise SystemExit(0 if out['pass'] else 1)

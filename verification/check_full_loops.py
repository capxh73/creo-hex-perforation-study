"""Independently match planned full-hole and original-opening loops to both STEP caps.
Edge notches are covered by the separate global boolean check, not by this script.
"""
import argparse, csv, json, math
from pathlib import Path
import cadquery as cq

def records(folder):
    manifest=json.loads((folder/'manifest.json').read_text())
    expected=[]
    with (folder/'holes.csv').open() as f:
        for row in csv.DictReader(f):
            if row['kind']!='full':continue
            vertices=[tuple(map(float,x.split(':'))) for x in row['vertices_xy_mm'].split(';')]
            xs,ys=zip(*vertices)
            expected.append({'id':row['id'],'kind':'full','bounds':[min(xs),min(ys),max(xs),max(ys)],'area':float(row['area_mm2'])})
    radius=manifest['existing_opening_radius_mm']
    for i,(x,y) in enumerate(manifest['existing_openings']):
        expected.append({'id':f'original-{i+1}','kind':'existing','bounds':[x-radius,y-radius,x+radius,y+radius],'area':math.pi*radius**2})
    return expected,manifest

def inspect(shape,z,expected,tol,area_tol):
    faces=[]
    for f in shape.Faces():
        bb=f.BoundingBox()
        if abs(bb.zmin-z)<1e-5 and abs(bb.zmax-z)<1e-5:faces.append(f)
    if len(faces)!=1:raise ValueError(f'expected one cap at {z}, got {len(faces)}')
    wires=faces[0].innerWires()
    actual=[]
    for w in wires:
        b=w.BoundingBox()
        actual.append(([b.xmin,b.ymin,b.xmax,b.ymax],cq.Face.makeFromWires(w).Area()))
    used=set(); misses=[]; max_center=0.; max_box=0.; max_area=0.
    for e in expected:
        if len(used)==len(actual):
            misses.append(e['id']);continue
        def err(item):
            i,(b,a)=item
            return max(abs(x-y) for x,y in zip(b,e['bounds']))
        i,(b,a)=min(((i,v) for i,v in enumerate(actual) if i not in used),key=err)
        box=err((i,(b,a))); area=abs(a-e['area'])
        cen=lambda b:((b[0]+b[2])/2,(b[1]+b[3])/2)
        c=math.dist(cen(b),cen(e['bounds']))
        if box>tol or area>area_tol:misses.append(e['id'])
        else:used.add(i);max_center=max(max_center,c);max_box=max(max_box,box);max_area=max(max_area,area)
    return {'z_mm':z,'matched':len(used),'expected':len(expected),'actual':len(actual),'missing':misses,
            'unmatched_actual':len(actual)-len(used),'max_bbox_center_error_mm':max_center,
            'max_bbox_coordinate_error_mm':max_box,'max_loop_area_error_mm2':max_area,
            'pass':not misses and len(used)==len(actual)==len(expected)}
def main():
    p=argparse.ArgumentParser();p.add_argument('fixture',type=Path);p.add_argument('actual',type=Path)
    p.add_argument('--bbox-tol',type=float,default=.01);p.add_argument('--area-tol',type=float,default=.01);a=p.parse_args()
    if any(not math.isfinite(v) or v<=0 for v in (a.bbox_tol,a.area_tol)):p.error('tolerances must be finite and positive')
    expected,m=records(a.fixture)
    shape=cq.importers.importStep(str(a.actual)).val()
    caps=[inspect(shape,z,expected,a.bbox_tol,a.area_tol) for z in (0,m['plate_size'][2])]
    result={'pass':all(c['pass'] for c in caps),'bbox_tolerance_mm':a.bbox_tol,'loop_area_tolerance_mm2':a.area_tol,
            'caps':caps,'note':'matches full and original-opening loops by bounding box and enclosed area; edge notches are checked by global geometry difference; not a general center-fit method'}
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['pass'] else 1)
if __name__=='__main__':main()

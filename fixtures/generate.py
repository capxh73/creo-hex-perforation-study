"""Independent synthetic fixture generator. Requires CadQuery 2.x."""
from pathlib import Path
import csv, json, math, hashlib
import cadquery as cq

ROOT = Path(__file__).resolve().parent
AF = 4.3
WEB = 1.0
DY = AF + WEB
DX = math.sqrt(3) * DY / 2
R = AF / math.sqrt(3)
T = 3.0

def clip_y(poly, limit, keep_above):
    result = []
    for a,b in zip(poly, poly[1:] + poly[:1]):
        ai = a[1] >= limit if keep_above else a[1] <= limit
        bi = b[1] >= limit if keep_above else b[1] <= limit
        if ai: result.append(a)
        if ai != bi:
            t = (limit-a[1])/(b[1]-a[1])
            result.append((a[0]+t*(b[0]-a[0]), limit))
    return result

def area(poly):
    return abs(sum(x1*y2-y1*x2 for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1])))/2

def fixture(name, columns, intervals, offset):
    ox,oy=offset
    w=10 + (columns-1)*DX
    h=intervals*DY
    base=cq.Workplane("XY").box(w,h,T,centered=(False,False,False)).translate((ox,oy,0))
    # Existing through openings outside the perforation region.
    old_centers=[(ox+1.5,oy+h*0.5),(ox+w-1.5,oy+h*0.5)]
    for x,y in old_centers:
        base=base.cut(cq.Workplane("XY").center(x,y).circle(.75).extrude(T))
    holes=[]
    for c in range(columns):
        for k in range(intervals+1):
            x=ox+5+c*DX
            y=oy+(k+(c%2)*.5)*DY
            if y>oy+h+1e-8: continue
            full=[(x+R*math.cos(i*math.pi/3),y+R*math.sin(i*math.pi/3)) for i in range(6)]
            poly=clip_y(clip_y(full,oy,True),oy+h,False)
            # remove duplicate coordinates introduced at the clip boundary
            clean=[]
            for p in poly:
                if not clean or math.dist(clean[-1],p)>1e-8: clean.append(p)
            if len(clean)>1 and math.dist(clean[0],clean[-1])<1e-8: clean.pop()
            if len(clean)<3: continue
            holes.append(dict(id=len(holes)+1,type="full" if abs(area(clean)-math.sqrt(3)/2*AF**2)<1e-7 else "edge",x=x,y=y,polygon=clean,area_mm2=area(clean)))
    folder=ROOT/name
    folder.mkdir(exist_ok=True)
    cq.exporters.export(base,str(folder/'before.step'))
    # Oracle only, not a Creo benchmark. Each intended removal is an independent prism.
    cutters=[cq.Workplane('XY').polyline(a['polygon']).close().extrude(T).val() for a in holes]
    expected=base.val().cut(*cutters)
    assert expected.isValid() and len(expected.Solids())==1
    assert abs((base.val().Volume()-expected.Volume())-sum(a['area_mm2'] for a in holes)*T)<1e-5
    cq.exporters.export(expected,str(folder/'expected.step'))
    with (folder/'holes.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['id','kind','center_x_mm','center_y_mm','area_mm2','vertices_xy_mm'])
        for a in holes:
            writer.writerow([a['id'],a['type'],f"{a['x']:.10f}",f"{a['y']:.10f}",f"{a['area_mm2']:.10f}",';'.join(f'{x:.10f}:{y:.10f}' for x,y in a['polygon'])])
    record={'fixture':name,'unit':'mm','plate_origin':[ox,oy,0],'plate_size':[w,h,T],'hex_af_mm':AF,'minimum_hex_web_mm':WEB,
            'planned':len(holes),'full':sum(a['type']=='full' for a in holes),'edge':sum(a['type']=='edge' for a in holes),
            'existing_openings':old_centers,'existing_opening_radius_mm':.75,'expected_removed_volume_mm3':sum(a['area_mm2'] for a in holes)*T,
            'cadquery_version':cq.__version__,'expected_not_creo_output':True}
    for file in ['before.step','expected.step','holes.csv']:
        record[file+'_sha256']=hashlib.sha256((folder/file).read_bytes()).hexdigest()
    (folder/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
    print(name,record['full'],record['edge'],len(holes))

if __name__=='__main__':
    fixture('F01-small',7,5,(0,0))
    fixture('F02-medium-offset',20,15,(37,-21))

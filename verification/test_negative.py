"""Synthetic fault injection for the independent STEP verifier. No Creo required.
This exercises the verifier, not plugin rollback or native feature regeneration.
"""
import csv, json, tempfile, sys
from pathlib import Path
import cadquery as cq
from check import verify
from check_full_loops import inspect, records

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'fixtures/F01-small'
ACTUAL=ROOT/'experiments/F01-personal-creo10/F01-rigid-actual.stp'


def read(path):
    return cq.importers.importStep(str(path)).val()


def cutter(row, dx=0, dy=0, z=0, depth=3):
    pts=[tuple(map(float,p.split(':'))) for p in row['vertices_xy_mm'].split(';')]
    return cq.Workplane('XY',origin=(0,0,z)).polyline([(x+dx,y+dy) for x,y in pts]).close().extrude(depth).val()


def main():
    m=json.loads((FIX/'manifest.json').read_text())
    original=read(FIX/'before.step'); oracle=read(FIX/'expected.step')
    rows=list(csv.DictReader((FIX/'holes.csv').open()))
    full=next(r for r in rows if r['kind']=='full'); edge=next(r for r in rows if r['kind']=='edge')
    original_x,original_y=m['existing_openings'][0]
    old_hole=cq.Workplane('XY').center(original_x,original_y).circle(m['existing_opening_radius_mm']).extrude(3).val()
    def patterned(base=original, replace=None, skip=None):
        replace=replace or {}
        return base.cut(*[replace.get(r['id'],cutter(r)) for r in rows if r['id']!=skip]).clean()
    solid_without_original=original.fuse(old_hole).clean()
    outcomes=[]
    faults={
        'uncut_original':original,
        'missing_full_hole':patterned(skip=full['id']),
        'full_hole_shifted_equal_volume':patterned(replace={full['id']:cutter(full,dx=.25)}),
        'missing_edge_notch':patterned(skip=edge['id']),
        'edge_notch_shifted_equal_volume':patterned(replace={edge['id']:cutter(edge,dx=.25)}),
        'original_round_hole_filled':patterned(base=solid_without_original),
        'blind_full_hole':patterned(replace={full['id']:cutter(full,z=0,depth=1.5)}),
        'extraneous_solid':cq.Compound.makeCompound([oracle,cq.Workplane('XY').box(1,1,1).translate((100,100,100)).val()]),
    }
    with tempfile.TemporaryDirectory() as td:
        cases=[('positive_oracle',FIX/'expected.step',True),('positive_creo_export',ACTUAL,True)]
        for name,shape in faults.items():
            p=Path(td)/(name+'.step');cq.exporters.export(shape,str(p));cases.append((name,p,False))
        expected,manifest=records(FIX)
        for name,path,expected_accept in cases:
            result=verify(FIX,path,.1)
            try:
                shape=read(path); caps=[inspect(shape,z,expected,.01,.01) for z in (0,3)]
                cap_pass=all(c['pass'] for c in caps)
            except (ValueError,RuntimeError):cap_pass=False
            outcomes.append({'case':name,'expect_accept':expected_accept,'global_pass':result['pass'], 'full_loop_pass':cap_pass,'accept':result['pass'] and cap_pass,'passed_expectation':(result['pass'] and cap_pass)==expected_accept,'geometry':result})
    out={'fixture':m['fixture'],'description':'synthetic geometry verifier fault injection, not Creo execution or rollback','cases':outcomes,'passed':sum(r['passed_expectation'] for r in outcomes),'total':len(outcomes)}
    print(json.dumps(out,indent=2));return 0 if out['passed']==out['total'] else 1

if __name__=='__main__':sys.exit(main())

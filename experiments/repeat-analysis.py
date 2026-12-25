"""Validate recorded 18-run comparison, proof/STEP hash linkage and actual order."""
import argparse,csv,hashlib,json,math,statistics,re
from pathlib import Path
from collections import defaultdict,Counter
DIR=Path(__file__).parent
P=argparse.ArgumentParser();P.add_argument('results',type=Path);args=P.parse_args()
def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def sha(data): return hashlib.sha256(data).hexdigest()
def check(cond, msg):
    if not cond: raise ValueError(msg)
plan={r['run_id']:r for r in read(DIR/'repeat-actual-order.csv')}
rows=read(args.results); unique={}; errors=[]; valid=defaultdict(list); failures=defaultdict(int); builds=defaultdict(set)
orders=defaultdict(list)
for r in plan.values(): orders[r['round']].append((int(r['order']),r['mode']))
if len(plan)!=18 or len(orders)!=6 or len({tuple(m for _,m in sorted(v)) for v in orders.values()})!=6 or any(len(v)!=3 or len({m for _,m in v})!=3 for v in orders.values()):
    errors.append('actual order is not six distinct strategy permutations')
for r in rows:
    rid=r['run_id']
    if rid not in plan or rid in unique:
        errors.append(f'unexpected or duplicate run: {rid}');continue
    unique[rid]=r
    if any(r[k]!=plan[rid][k] for k in ('mode','round','order')):errors.append(f'{rid}: order mismatch');continue
    if r['status'] not in ('success','failed'):errors.append(f'{rid}: status not final');continue
    if r['status']=='failed':
        failures[r['mode']]+=1;continue
    try:
        seconds=float(r['execute_s'])
        proof=json.loads((args.results.parent/r['verification_json']).read_text())
        provenance=json.loads((args.results.parent/r['provenance_json']).read_text())
        expected=proof['fixture_hashes']
        check(proof['pass'] is True and r['geometry_pass'].lower()=='true' and r['native_ok'].lower()=='true','not a two-track pass')
        check(expected['before.step']==r['fixture_sha256'] and expected['holes.csv']==r['holes_sha256'],'fixture hash mismatch')
        actual=(args.results.parent/r['actual_step']).read_bytes()
        check(sha(actual)==provenance['sanitized_step_sha256'],'STEP hash mismatch')
        check(sha(actual.split(b'DATA;',1)[1])==provenance['original_data_sha256']==provenance['sanitized_data_sha256'],'STEP DATA hash mismatch')
        check(provenance['original_step_sha256']==r['original_step_sha256']==proof['actual_sha256'],'original proof is for another STEP')
        check(math.isfinite(seconds) and seconds>0 and re.fullmatch('[a-f0-9]{64}',r['build_sha256']),'duration or build hash invalid')
        check(r['timing_scope']=='plan_prepare_through_native_volume_pass_before_step_export','mixed timing')
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        errors.append(f'{rid}: {e}');continue
    valid[r['mode']].append(seconds);builds[r['mode']].add(r['build_sha256'])
missing=sorted(set(plan)-set(unique))
conditions={(r['fixture_sha256'],r['holes_sha256'],r['creo_version'],r['machine_id'],r['timing_scope']) for r in rows if r['status']=='success'}
if len(conditions)>1:errors.append('mixed fixtures, environment, or timing scope')
if any(len(v)!=1 for v in builds.values()):errors.append('mixed build fingerprints within strategy')
summary={m:{'success_count':len(valid[m]),'failed_count':failures[m], 'median_s':statistics.median(valid[m]) if valid[m] else None,'min_s':min(valid[m]) if valid[m] else None,'max_s':max(valid[m]) if valid[m] else None} for m in sorted({r['mode'] for r in plan.values()})}
out={'complete':not missing and not errors,'all_success':not missing and not errors and sum(map(len,valid.values()))==len(plan),'missing_run_ids':missing,'errors':errors,'statistics_success_only':summary}
print(json.dumps(out,indent=2));raise SystemExit(0 if out['complete'] else 1)

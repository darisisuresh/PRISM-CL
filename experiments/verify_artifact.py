"""Check artifact integrity and rerun every numerical experiment (CPU times excluded)."""
from pathlib import Path
import json,hashlib,csv,math
from experiment import Config,run
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'SHA256SUMS.json').read_text())
for name,digest in manifest.items():
 assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
rows=list(csv.DictReader((ROOT/'results_v4.csv').open()))
for i,row in enumerate(rows):
 config=Config(seed=int(row['seed']),method=row['method'],scenario=row['scenario'],attack=row['attack'],quorum=int(row['quorum']),heterogeneity=float(row['heterogeneity']),dim=int(row['dim']),budget=row['budget'],limit=float(row['limit']),max_attempts=int(row['max_attempts']))
 actual=run(config)
 for key,value in actual.items():
  if key=='cpu_seconds':continue
  expected=row[key]
  if isinstance(value,bool):assert str(value)==expected,(i,key)
  elif isinstance(value,(int,float)):
   old=float(expected)
   assert (math.isnan(value) and math.isnan(old)) or math.isclose(value,old,abs_tol=1e-10,rel_tol=1e-10),(i,key,value,old)
  else:assert str(value)==expected,(i,key,value,expected)
print(f'PASS: {len(manifest)} file hashes and all {len(rows)} numerical runs reproduced (CPU timing excluded).')
# Preserve the preceding 1,300-run numerical record, without comparing elapsed CPU time.
old=list(csv.DictReader((ROOT/'results_v2.csv').open()))
keys=['suite','seed','method','scenario','attack','quorum','heterogeneity','dim','budget','limit']
index={tuple(r[k] for k in keys):r for r in rows}
for r in old:
 current=index[tuple(r[k] for k in keys)]
 for key,value in r.items():
  if key=='cpu_seconds':continue
  try:
   a,b=float(value),float(current[key])
   assert (math.isnan(a) and math.isnan(b)) or math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10),(key,a,b)
  except ValueError:
   assert value==current[key],key
print('PASS: all original 1,300 numerical records preserved; process times excluded.')

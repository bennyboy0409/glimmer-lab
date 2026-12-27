"""Recompute the four-task comparison with only Python's standard library."""
from pathlib import Path
import math,json,csv,hashlib
p=Path(__file__).resolve().parent
load=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
if not __debug__:raise SystemExit('Run without -O')
records=load(p/'records.json')
index={(r['arm'],r['id']):r for r in records}
assert len(index)==len(records)==20
extras=load(p/'transfer.json')
expected={i:v['answer'] for i,v in extras.items()}
for obj in load(p.parent.parent/'data/prompts.json'):
 i=obj['id']
 if i not in ('R12DE1','R12HU6'):continue
 rows=obj['prompt'].split('<|eot|>')[-2].split('\n\n')[-1].strip().splitlines()
 if i=='R12DE1':expected[i]=[dict(artikel=x,platz=y,menge=int(z)) for x,y,z in (line.split(';') for line in rows)]
 else:expected[i]=[dict(kod=z,hely=x,darab=int(y)) for x,y,z in (line.split('|') for line in rows)]
assert sum(map(len,expected.values()))==88
for r in records:
 i=r['id'];ref=index['base',i]
 assert r['tokens']==ref['tokens'] and r['content']==ref['content'] and r['stop']==ref['stop']=='eos'
 assert r['tokens'][-1]==200008
 actual=[json.loads(line,object_pairs_hook=lambda pairs:pairs) for line in r['content'].splitlines()]
 assert json.dumps(actual)==json.dumps([list(o.items()) for o in expected[i]])
 assert 0<r['seconds']<r['wall'] and r['accepted']<=r['proposed']
 if r['timings']:
  t=r['timings']
  assert math.isclose(r['seconds'],t['predicted_ms']/1000) and math.isclose(r['steps'],r['seconds']*t['predicted_per_second'])
 else:
  assert r['calls']+r['accepted']==len(r['tokens'])-1 and r['steps']==len(r['tokens'])-2
with (p/'totals.csv').open() as f:
 rows=list(csv.DictReader(f));assert len(rows)==15
 for row in rows:
  panel=[i for i in expected if row['panel']=='all' or (row['panel']=='new')==(i in extras)]
  arm=row['arm'];group=[index[arm,i] for i in panel]
  origin='orig4' if arm in ('early4','orig4') else 'base'
  assert row['baseline']==origin
  wall=sum(r['wall'] for r in group);ref=sum(index[origin,i]['wall'] for i in panel)
  rate=sum(r['steps'] for r in group)/sum(r['seconds'] for r in group)
  assert abs(float(row['rate'])-rate)<.00051 and abs(float(row['seconds'])-wall)<.000051
  assert abs(float(row['saving'])-100*(1-wall/ref))<.00051
  if row['panel']=='all':print(arm,round(wall,3),round(rate,3),row['saving'])
print('20 generations, 88 input rows per arm, 15 summaries verified.')

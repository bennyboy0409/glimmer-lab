"""Materialize input-only task files. Never read a generated answer."""
import json,sys
from pathlib import Path
p=Path(__file__).resolve().parent
load=lambda f:json.loads(f.read_text(encoding="utf-8"))
ids=load(p/'environment.json')['input_ids']
prompts={r['id']:r['prompt'] for r in load(p.parent.parent/'data/prompts.json')}
prompts.update({k:v['prompt'] for k,v in load(p/'transfer.json').items()})
out=Path(sys.argv[1])
out.mkdir()
for name,values in ids.items():
 assert name in ('R12DE1','R12HU6','TESTDE','TESTEN')
 (out/(name+'.in')).write_text(' '.join(map(str,values))+'\n'+prompts[name],encoding='utf-8',newline='\n')
order=['TESTEN','R12DE1','TESTDE','R12HU6']
for mode,width in [('base',0),('early',128)]:
 (out/mode).mkdir()
 keys=order if mode=='base' else order[::-1]
 (out/(mode+'.plan')).write_text(''.join(f'{k} {k} {mode} 1536 {width}\n' for k in keys))

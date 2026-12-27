"""Summarize a complete, local, non-smoke result directory. Fail closed on missing cases."""
import json
from pathlib import Path
import sys
from analyze import read

def compare(folder):
    plan=json.loads((folder/'plan.json').read_text())
    if plan['smoke'] or 'base' not in plan['order']:
        raise ValueError('Need a full run including the base arm')
    rows=[r for r in read() if r['arm'] in ('original','orig')]
    def record(r,arm):
        p=folder/f"b{r['block']}-{arm}-{r['id']}.json"
        data=json.loads(p.read_text(encoding='utf-8'))
        assert data['arm']==arm and data['id']==r['id'] and data['wall']>0
        return data
    for name,panel in [('regular',[r for r in rows if r['arm']=='original' and r['regular']=='1']),
                       ('all prose',[r for r in rows if r['arm']=='original']),
                       ('JSON',[r for r in rows if r['arm']=='orig'])]:
        refs=[record(r,'base') for r in panel]
        total=sum(v['wall'] for v in refs)
        for arm in plan['order']:
            vals=[record(r,arm) for r in panel]
            differs=[]
            for a,b in zip(vals,refs):
                u,v=a['response'],b['response']
                fields=('tokens','content','stop_type')
                if any(u[k]!=v[k] for k in fields) or u.get('truncated') or v.get('truncated'):
                    differs.append(a['id'])
            elapsed=sum(v['wall'] for v in vals)
            print(name,arm,'seconds',round(elapsed,3),'vs HIP exact',sum(x['exact'] for x in vals),'/',len(vals),
                  'Vulkan mismatches',differs,'time saved %',round(100*(1-elapsed/total),2) if not differs else 'withheld')
if __name__=='__main__':
    if not __debug__: raise SystemExit('Validation requires Python without -O')
    compare(Path(sys.argv[1]))

"""Paired Vulkan results, with raw server decode rates even on nonidentical runs."""
import json
import math
from pathlib import Path
import sys
from analyze import read

def first_diff(left, right):
    """One based. A shorter prefix differs at the first missing position."""
    for pos, (x, y) in enumerate(zip(left, right), 1):
        if x != y:
            return pos
    return None if len(left) == len(right) else min(len(left), len(right)) + 1

def mismatch(a, b, pos):
    u, v = a['response'], b['response']
    token = first_diff(u['tokens'], v['tokens'])
    byte = first_diff(u['content'].encode(), v['content'].encode())
    stop = u['stop_type'] != v['stop_type']
    truncated = bool(u.get('truncated') or v.get('truncated'))
    missing = not u['tokens'] or not v['tokens']
    if token or byte or stop or truncated or missing:
        return dict(id=a['id'], panel_position=pos, first_token=token, first_byte=byte,
                    different_stop=stop, truncated=truncated, missing_ids=missing)
    return None

def measure(vals, refs):
    if not vals or [v['id'] for v in vals] != [v['id'] for v in refs]:
        raise ValueError('Missing or misaligned pairs')
    bad = [m for i, (v, ref) in enumerate(zip(vals, refs), 1)
           if (m := mismatch(v, ref, i))]
    elapsed = sum(v['wall'] for v in vals)
    total = sum(v['wall'] for v in refs)
    timings = [v['response']['timings'] for v in vals]
    for t in timings:
        if not (t['predicted_n'] > 0 and math.isfinite(t['predicted_ms']) and t['predicted_ms'] > 0
                and math.isfinite(t['predicted_per_second']) and t['predicted_per_second'] >= 0):
            raise ValueError('Invalid server timing')
    n = sum(t['predicted_n'] for t in timings)
    ms = sum(t['predicted_ms'] for t in timings)
    rate=sum(t['predicted_per_second']*t['predicted_ms'] for t in timings)/ms
    return dict(count=len(vals), wall_seconds=elapsed, predicted_n=n, predicted_ms=ms,
                server_decode_tps=rate, count_over_time_tps=1000*n/ms,
                differences=len(bad), positions=bad,
                hip_mismatch_ids=[v['id'] for v in vals if not v['exact']],
                saved_pct=None if bad else 100*(1-elapsed/total))

def compare(folder):
    plan=json.loads((folder/'plan.json').read_text())
    if plan['smoke'] or 'base' not in plan['order']:
        raise ValueError('Need a full run including the base arm')
    rows=[r for r in read() if r['arm'] in ('original','orig')]
    def record(r,arm):
        p=folder/f"b{r['block']}-{arm}-{r['id']}.json"
        data=json.loads(p.read_text(encoding='utf-8'))
        if data['arm']!=arm or data['id']!=r['id'] or not (0<data['wall']<math.inf):
            raise ValueError(f'Bad record: {p.name}')
        return data
    report={}
    for name,panel in [('regular',[r for r in rows if r['arm']=='original' and r['regular']=='1']),
                       ('all prose',[r for r in rows if r['arm']=='original']),
                       ('JSON',[r for r in rows if r['arm']=='orig'])]:
        refs=[record(r,'base') for r in panel]
        report[name]={arm:measure([record(r,arm) for r in panel],refs) for arm in plan['order']}
    return report

if __name__=='__main__':
    if not __debug__: raise SystemExit('Validation requires Python without -O')
    result=compare(Path(sys.argv[1]))
    if '--json' in sys.argv:
        print(json.dumps(result, indent=2))
    else:
        for name, arms in result.items():
            for arm,x in arms.items():
                saving='withheld' if x['saved_pct'] is None else f"{x['saved_pct']:.2f}%"
                print(f"{name} {arm}: {x['server_decode_tps']:.3f} server tok/s, "
                      f"{x['wall_seconds']:.3f} s, saved vs Vulkan base {saving}, "
                      f"Vulkan mismatches {x['differences']}/{x['count']}")
                for item in x['positions']: print(' ',item)
                print('  vs historical HIP reference:',len(x['hip_mismatch_ids']),x['hip_mismatch_ids'])

"""Local-only llama-server comparison on the frozen 26 prompts. Python 3.10+."""
import argparse, csv, hashlib, http.client, json, os, shutil, socket, subprocess
import sys, time, threading
from pathlib import Path
from analyze import DATA, read

ARMS = {
    'base': [],
    'ng12': ['--spec-type','ngram-simple','--spec-ngram-simple-size-n','12','--spec-ngram-simple-size-m','48'],
    'ng3': ['--spec-type','ngram-simple','--spec-ngram-simple-size-n','3','--spec-ngram-simple-size-m','4'],
    'df7': ['--spec-type','draft-dflash2','--spec-draft-n-max','7'],
    'df15': ['--spec-type','draft-dflash2','--spec-draft-n-max','15'],
}
BASE_SHA = '84af091514b304c0ca3aee7ab4dbb69e1ea83cc52e805ccb82e4a1b3c66b127c'
DRAFT_SHA = 'f60ab6dee1087d830cea161e8b9aa0190fe4e1dd857a78caa892aa2664f461d2'
SSD_MIN_GIB = 10
RAM_MIN_GIB = 2
COMMIT_MIN_GIB = 10
def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20), b''): h.update(chunk)
    return h.hexdigest()

def validate(response, expected, reference):
    tokens = response['tokens']
    visible = expected[:-1] if reference['stop']=='eog' else expected
    # Some server releases include a final nonprinting end token.
    same_tokens = tokens == visible or tokens == expected
    same_stop = response['stop_type'] == ('eos' if reference['stop']=='eog' else 'limit')
    same_bytes = hashlib.sha256(response['content'].encode('utf-8')).hexdigest() == reference['bytes_sha256']
    return dict(same_tokens=same_tokens, same_stop=same_stop, same_bytes=same_bytes,
                exact=same_tokens and same_stop and same_bytes and not response.get('truncated',False))

def post(port,path,body=None,timeout=185):
    conn = http.client.HTTPConnection('127.0.0.1',port,timeout=timeout)
    try:
        conn.request('POST' if body else 'GET',path,json.dumps(body) if body else None,{'Content-Type':'application/json'})
        r=conn.getresponse()
        data=r.read()
        if r.status!=200: raise RuntimeError((r.status,data[:280]))
        return json.loads(data)
    finally: conn.close()

def resources(out):
    status=dict(ssd=shutil.disk_usage(out).free/2**30)
    if os.name=='nt':
        import ctypes
        m=(ctypes.c_ulonglong*8)()
        m[0]=64
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): raise OSError()
        status.update(ram=m[2]/2**30,commit=m[4]/2**30)
    return status

def check(out,deadline):
    s=resources(out)
    if (out/'STOP').exists() or time.monotonic()>deadline or s['ssd']<=SSD_MIN_GIB or s.get('ram',100)<RAM_MIN_GIB or s.get('commit',100)<COMMIT_MIN_GIB:
        raise RuntimeError(('stopped',s))
    return s

def watch(proc, out, deadline, key, done):
    """Keep the resource guard active even while the HTTP client is blocked."""
    try:
        with (out / 'watch.jsonl').open('a', encoding='utf-8') as f:
            while not done.wait(3):
                sample = dict(key=key, timestamp=time.time(), **resources(out))
                f.write(json.dumps(sample)+'\n')
                f.flush()
                check(out, deadline)
    except Exception as error:
        print('Guard stopped',key,repr(error),flush=True)
        if proc.poll() is None: proc.terminate()

def run(args):
    inputs=json.loads((DATA/'prompt_ids.json').read_text())
    answers=json.loads((DATA/'reference.json').read_text())
    ref={r['id']:r for r in read() if r['arm'] in ('original','orig')}
    tasks=json.loads((DATA/'prompts.json').read_text(encoding='utf-8'))
    order=args.arms
    if len(set(order))!=len(order): raise ValueError('duplicate arms')
    if any(a.startswith('df') for a in order) and not args.draft: raise ValueError('DFlash requires --draft')
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    deadline=time.monotonic()+args.minutes*60
    check(out,deadline)
    if sha(args.model)!=BASE_SHA: raise ValueError('Target GGUF mismatch')
    metadata=dict(server=sha(args.server),model=BASE_SHA,draft=sha(args.draft) if args.draft else None,
                  version=subprocess.check_output([args.server,'--version'],stderr=subprocess.STDOUT,timeout=20).decode(errors='replace'),
                  order=order,smoke=args.smoke,inputs=sha(DATA/'prompt_ids.json'))
    if args.draft and metadata['draft'] != DRAFT_SHA: raise ValueError('Draft GGUF mismatch')
    metadata.update(ssd_min_gib=SSD_MIN_GIB, ram_min_gib=RAM_MIN_GIB, commit_min_gib=COMMIT_MIN_GIB, started=time.time(), runner=sha(Path(__file__)))
    if args.resume:
        old=json.loads((out/'plan.json').read_text())
        if any(old[k]!=v for k,v in metadata.items() if k!='started'):
            raise ValueError('Resume requires identical binaries, inputs, arms and code')
    else:
        with (out/'plan.json').open('x') as plan: plan.write(json.dumps(metadata,indent=2))
    if args.smoke: tasks=[tasks[0],tasks[-2]]
    for block in sorted({t['block'] for t in tasks}):
        rotation=block%len(order)
        for arm in order[rotation:]+order[:rotation]:
            check(out,deadline)
            key=f'b{block}-{arm}'
            block_tasks=[t for t in tasks if t['block']==block]
            complete=[(out/(key+'-'+t['id']+'.json')).is_file() for t in block_tasks]
            if args.resume and all(complete):continue
            if args.resume and any(complete):
                raise ValueError('Partial arm: preserve raw files and restart this arm in a separate directory')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0))
                port=sock.getsockname()[1]
            flags=['--host','127.0.0.1','--port',str(port),'--no-webui','-np','1','-c','8192','-b','256','-ub','256',
                   '-ngl','99','-fa','on','--no-context-shift','--no-cache-prompt','-t','12']+ARMS[arm]
            cmd=[args.server,'-m',args.model]+flags
            if arm.startswith('df'): cmd+=['--spec-draft-model',args.draft,'--spec-draft-ngl','99']
            log=out/(key+('-'+str(time.time_ns()) if args.resume else '')+'.log')
            print('Starting',key,time.strftime('%H:%M:%S'),flush=True)
            with log.open('xb') as f:
                p=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                done=threading.Event()
                monitor=threading.Thread(target=watch,args=(p,out,deadline,key,done),daemon=True)
                monitor.start()
                try:
                    start=time.monotonic()
                    while True:
                        check(out,deadline)
                        if p.poll() is not None or time.monotonic()-start>160: raise RuntimeError(f'{key}: load failed')
                        try:
                            if post(port,'/health',timeout=2).get('status')=='ok':break
                        except (OSError,RuntimeError): pass
                        time.sleep(1)
                    def generate(ids,n):
                        return post(port,'/completion',dict(prompt=ids,n_predict=n,temperature=0,top_k=1,
                                    seed=2226,cache_prompt=False,return_tokens=True,stream=False,ignore_eos=False),
                                    timeout=min(1200,max(1,deadline-time.monotonic())))
                    generate(inputs[tasks[0]['id']][:24],5)
                    for t in tasks:
                        if t['block']!=block:continue
                        k=t['id']
                        before=check(out,deadline)
                        begin=time.perf_counter()
                        result=generate(inputs[k],min(t['limit'],32) if args.smoke else t['limit'])
                        elapsed=time.perf_counter()-begin
                        audit=validate(result,answers[k],ref[k]) if not args.smoke else dict(prefix=result['tokens']==answers[k][:32])
                        record=dict(arm=arm,id=k,block=block,wall=elapsed,flags=flags,resources=before,**audit,response=result)
                        dest=out/(key+'-'+k+'.json')
                        tmp=dest.with_suffix('.partial-'+str(time.time_ns()))
                        with tmp.open('x',encoding='utf-8') as g: json.dump(record,g)
                        tmp.rename(dest)
                        print(key,k,round(elapsed,3),audit,flush=True)
                        if args.smoke and not audit['prefix']:
                            print('Cross-backend prefix differs; retain for separate within-server comparison.',flush=True)
                finally:
                    done.set()
                    monitor.join(timeout=5)
                    if p.poll() is None:
                        p.terminate()
                        try:p.wait(timeout=12)
                        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
if __name__=='__main__':
    if not __debug__: raise SystemExit('Validation requires Python without -O')
    ap=argparse.ArgumentParser()
    for arg in ('server','model','out','draft'):ap.add_argument('--'+arg,type=Path,required=arg!='draft')
    ap.add_argument('--arms',choices=ARMS,nargs='+',default=['base','ng12','ng3'])
    ap.add_argument('--minutes',type=int,default=180)
    ap.add_argument('--smoke',action='store_true')
    ap.add_argument('--resume',action='store_true')
    run(ap.parse_args())

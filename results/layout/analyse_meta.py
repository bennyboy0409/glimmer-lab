"""Read the GGUF metadata and tensor directory only. Never read or edit weights."""
import math,struct,sys,json
from pathlib import Path
formats=['B','b','H','h','I','i','f','?','str','array','Q','q','d']
def inspect(path):
 with Path(path).open('rb') as f:
  def num(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))[0]
  def val(t,keep=False):
   kind=formats[t]
   if kind=='str':
    n=num('Q')
    if not keep:f.seek(n,1);return
    return f.read(n).decode()
   if kind=='array':
    subtype,n=num('I'),num('Q')
    if keep and n<1024:return [val(subtype,True) for _ in range(n)]
    if formats[subtype] in ('str','array'):
     for _ in range(n):val(subtype)
    else:f.seek(n*struct.calcsize('<'+formats[subtype]),1)
    return dict(count=n)
   return num(kind)
  assert f.read(4)==b'GGUF' and num('I')==3
  count,n=num('Q'),num('Q')
  keys={};tensors={}
  for _ in range(n):
   key=val(8,True);keep=key.startswith('dflash.') or key in ('general.architecture','tokenizer.ggml.tokens')
   data=val(num('I'),keep)
   if keep:keys[key]=data
  for _ in range(count):
   name=val(8,True);dims=[num('Q') for _ in range(num('I'))];kind=num('I');offset=num('Q')
   assert name not in tensors
   tensors[name]=dict(shape=dims,kind=kind,elements=math.prod(dims))
  return dict(metadata=keys,tensors=tensors,elements=sum(t['elements'] for t in tensors.values()))
if __name__=='__main__':
 data=inspect(sys.argv[1])
 print(json.dumps(data,indent=2))

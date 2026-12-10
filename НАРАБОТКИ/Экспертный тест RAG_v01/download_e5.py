from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
from pathlib import Path
import os,time
root=Path(__file__).resolve().parent
url='https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/model.safetensors?download=true'
dst=root.parent/'служебное/rag_20261204/e5/model.safetensors'
size=470641600
if dst.exists() and dst.stat().st_size==size:quit()
tmp=dst.with_suffix('.ranged')
with tmp.open('wb') as f:f.truncate(size)
step=8*1024**2
def get(i):
 a=i*step;b=min(size,a+step)-1
 for retry in range(4):
  try:
   with urlopen(Request(url+'&part='+str(i),headers={'Range':f'bytes={a}-{b}'}),timeout=50) as r:
    assert r.headers['Content-Range']==f'bytes {a}-{b}/{size}'; data=r.read();assert len(data)==b-a+1
   with tmp.open('r+b') as f:f.seek(a);f.write(data)
   return
  except Exception:
   if retry==3:raise
with ThreadPoolExecutor(6) as pool:
 for i,_ in enumerate(pool.map(get,range((size+step-1)//step))):
  if i%50==0:print(i,flush=True)
import hashlib
with tmp.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477'
os.replace(tmp,dst)


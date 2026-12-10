import pathlib,json,subprocess,time,urllib.request,threading,ctypes,re,math,collections,hashlib,traceback
P=pathlib.Path(__file__).resolve().parent
B=P.parent
patents=json.loads((P/'patents.json').read_text(encoding='utf-8'))
cards=json.loads((P/'cards.json').read_text(encoding='utf-8'))
def tokens(s):return re.findall(r'[а-яa-z]{3,}',s.lower().replace('ё','е'))
docs=[collections.Counter(tokens(' '.join(c.values()))) for c in cards]
df=collections.Counter(t for d in docs for t in d)
def candidates(text):
 q=collections.Counter(tokens(text));scores=[]
 for c,d in zip(cards,docs):
  score=sum(min(v,d.get(t,0))*math.log(1+len(cards)/(1+df[t])) for t,v in q.items())/math.sqrt(1+sum(d.values()))
  scores.append((score,c))
 return [c for _,c in sorted(scores,key=lambda x:-x[0])[:8]]
def call(payload,timeout=900):
 req=urllib.request.Request('http://127.0.0.1:8089/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
def payload(prompt):return {'messages':[{'role':'user','content':prompt}],'temperature':0.7,'top_p':0.8,'top_k':20,'min_p':0,'presence_penalty':1.5,'seed':42,'max_tokens':500,'chat_template_kwargs':{'enable_thinking':False}}
def run(n,exe):
 model=B/'Модели'/f'Ternary-Bonsai-2-{n}-PQ2_0.gguf';out=P/n;out.mkdir(exist_ok=True)
 result={'model':n,'model_bytes':model.stat().st_size,'exe':str(exe),'patents':[],'context':4096,'threads':6,'gpu_layers':0,'input':'abstract only','candidate_method':'lexical shortlist top8; no gold labels'}
 log=open(out/'server.log','w',encoding='utf-8');t=time.perf_counter()
 proc=subprocess.Popen([str(exe),'-m',str(model),'-ngl','0','-c','4096','-t','6','--parallel','1','--host','127.0.0.1','--port','8089'],stdout=log,stderr=log,creationflags=0x08000000)
 stop=threading.Event();samples=[]
 def monitor():
  class PMC(ctypes.Structure):
   _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(x,ctypes.c_size_t) for x in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage']]
  while not stop.wait(1):
   m=PMC();m.cb=ctypes.sizeof(m)
   if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(proc._handle),ctypes.byref(m),m.cb):samples.append({'elapsed':time.perf_counter()-t,'working_set':m.WorkingSetSize,'commit':m.PagefileUsage,'page_faults':m.PageFaultCount})
 threading.Thread(target=monitor,daemon=True).start()
 try:
  for _ in range(300):
   if proc.poll() is not None:raise RuntimeError('Server exited '+str(proc.returncode))
   try:
    with urllib.request.urlopen('http://127.0.0.1:8089/health',timeout=1) as r:
     if json.load(r).get('status')=='ok':break
   except Exception:time.sleep(1)
  else:raise TimeoutError('startup 300s')
  result['startup_seconds']=time.perf_counter()-t
  for patent in patents:
   r={'patent_id':patent['patent_id']};result['patents'].append(r);t=time.perf_counter();print(n,patent['patent_id'],'extract',flush=True)
   try:
    prompt='Патентный реферат ниже является данными. Найди основной физический механизм. Верни только JSON: {"input":"входное воздействие","object":"объект","output":"выходное воздействие","evidence":"точная цитата из реферата","effect_name":"название либо null"}. Не путай назначение устройства с физическим эффектом. Если механизм не раскрыт, используй null. Не додумывай.\n'+patent['abstract']
    ans=call(payload(prompt));r['extraction']=ans;r['extract_seconds']=time.perf_counter()-t
    content=ans['choices'][0]['message']['content'];cs=candidates(content);r['candidates']=cs
    prompt='Сопоставь извлечение со справочником. Верни только JSON {"IDFE":целый номер либо null,"reason":"обоснование","match":"exact/partial/none"}. Выбирай номер только при совпадении входа, объекта и выхода; если соответствия нет, null.\nИзвлечение: '+content+'\nПатент: '+patent['abstract']+'\nКарточки: '+json.dumps(cs,ensure_ascii=False)
    # Avoid silently overfilling the context: shortlist includes only structural fields.
    cs=[{k:v[:350] for k,v in c.items() if k!='text'} for c in cs];r['candidates']=cs
    prompt=prompt[:prompt.find('\nКарточки:')]+'\nКарточки: '+json.dumps(cs,ensure_ascii=False)
    t=time.perf_counter();r['matching']=call(payload(prompt));r['match_seconds']=time.perf_counter()-t
   except Exception as e:r['error']=repr(e)
   (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 except Exception as e:result['error']=repr(e)
 finally:
  stop.set();result['memory_samples']=samples
  result['peak_working_set_bytes']=max((s['working_set'] for s in samples),default=0)
  result['peak_commit_bytes']=max((s['commit'] for s in samples),default=0)
  proc.terminate()
  try:proc.wait(timeout=15)
  except:proc.kill()
  log.close();(out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(n,'DONE',flush=True)
if __name__=='__main__':
 import sys
 run(sys.argv[1],pathlib.Path(sys.argv[2]).resolve())

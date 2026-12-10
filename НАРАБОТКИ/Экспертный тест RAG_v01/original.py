"""Парное сравнение оригинального извлечения и новой инструкции на Bonsai 2 9B."""
import json,sys,subprocess,time,os
from pathlib import Path
from urllib.request import urlopen
root=Path(__file__).resolve().parent
project=root/'physical_effect_rag-main'
sys.path.insert(0,str(project/'src'))
os.environ['HF_HUB_OFFLINE']='1'
import torch
torch.set_num_threads(2)
import requests
http_log=[]
original_send=requests.sessions.Session.send
def record_send(session,request,**kwargs):
 if request.url!='http://127.0.0.1:8520/v1/chat/completions':raise RuntimeError('Unexpected URL')
 start=time.monotonic();response=original_send(session,request,**kwargs)
 http_log.append({'payload':json.loads(request.body),'status':response.status_code,'response':response.json(),'seconds':round(time.monotonic()-start,2)})
 return response
import run_pipeline as rp
from retriever import FERetriever
from thesaurus_match import ThesaurusMatcher
from text_preprocessor import normalize_text
e5=str(root.parent/'служебное/rag_20261204/e5')
retriever=FERetriever(embedding_model=e5)
# Both author components request identical frozen E5 weights.
import thesaurus_match
thesaurus_match.SentenceTransformer=lambda _:retriever.embedder
rp.FERetriever=lambda:retriever
rp.ThesaurusMatcher=lambda:ThesaurusMatcher(embedding_model=e5)
url='http://127.0.0.1:8520'
rag=rp.RAGPipeline(lm_studio_url=url+'/v1/chat/completions',model_id='bonsai-2-9b')
rag.raw_extractor.lm_client.timeout=1200
requests.sessions.Session.send=record_send
def chat(system_prompt,user_prompt,temperature=0.0,max_tokens=2000):
 payload=dict(model='bonsai-2-9b',messages=[{'role':'system','content':system_prompt},{'role':'user','content':user_prompt}],temperature=temperature,seed=42,max_tokens=700,chat_template_kwargs={'enable_thinking':False})
 response=requests.post(url+'/v1/chat/completions',json=payload,timeout=1200)
 response.raise_for_status()
 return rag.raw_extractor.lm_client.clean_response_text(response.json()['choices'][0]['message']['content'])
rag.raw_extractor.lm_client.chat=chat
runtime=root.parent/'Локальный ИИ'
model=runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'
assert model.stat().st_size==2416851840
server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(model),'--alias','bonsai-2-9b','--host','127.0.0.1','--port','8520','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=(root/'original-server.log').open('w'),stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str),encoding='utf8')
try:
 for _ in range(120):
  if server.poll() is not None:raise RuntimeError('server failed')
  try:urlopen(url+'/health',timeout=2).close();break
  except OSError:time.sleep(1)
 for patent in ['RU2439586C1','RU2439636C1','RU2420562C1']:
  for variant in ['author','grounded']:
   out=root/f'original_{patent}_{variant}.json'
   if out.exists():continue
   ref=json.loads((root/f'{patent}_{variant}.json').read_text(encoding='utf8'))
   text=normalize_text(ref['text'].strip())
   http_log.clear()
   start=time.monotonic()
   if variant=='author':
    result=rag.run(text)
    ex=result.get('debug',{}).get('retrieved_examples',[])
    messages=rag.raw_extractor.build_prompts(text,rag.raw_extractor.build_examples_context(ex))
   else:
    base=json.loads((root/f'original_{patent}_author.json').read_text(encoding='utf8'))
    ex=base['examples'];messages=(ref['request']['messages'][0]['content'],rag.raw_extractor.build_examples_context(ex)+'\nТекст патента:\n'+text)
    raw=rag.raw_extractor.lm_client.chat(*messages,max_tokens=2000)
    try:obj=json.loads(raw)
    except ValueError:obj=None
    result={'raw':raw,'parsed':obj,'quote_checks':[bool(e.get('quote')) and e['quote'] in ref['text'] for e in (obj.get('effects',[]) if isinstance(obj,dict) else obj if isinstance(obj,list) else []) if isinstance(e,dict)]}
   save(out,dict(id=patent,variant=variant,text=text,examples=ex,prompts=messages,http=list(http_log),result=result,seconds=round(time.monotonic()-start,2)))
   subprocess.run([sys.executable,str(root/'report.py')],check=True)
   print(out.name,flush=True)
finally:server.terminate();server.wait()









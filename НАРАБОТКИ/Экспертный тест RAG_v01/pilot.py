"""Сравнение двух подсказок на одинаковых фрагментах; резервный лексический поиск."""
import ast,csv,json,math,re,subprocess,sys,time
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
root=Path(__file__).resolve().parent
project=root/'physical_effect_rag-main'
runtime=root.parent/'Локальный ИИ'
url='http://127.0.0.1:8519'
windows={'RU2439586C1':(16,19),'RU2439636C1':(35,41),'RU2420562C1':(34,40)}
def read(n):return json.loads((root/n).read_text(encoding='utf-8-sig'))
def save(n,v): (root/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def api(path,data=None):
 req=Request(url+path,data=json.dumps(data).encode() if data else None,headers={'Content-Type':'application/json'})
 with urlopen(req,timeout=450) as r:return json.load(r)
def terms(s):return set(re.findall('[а-яёa-z]{4,}',s.lower()))
cards=list(csv.DictReader((project/'data/parsed_effects.csv').open(encoding='utf-8-sig')))
bags=[terms(r['name']+' '+r['description']) for r in cards]
df=Counter(t for b in bags for t in b)
def retrieve(s):
 q=terms(s);i=max(range(len(bags)),key=lambda i:sum(math.log((len(bags)+1)/(df[t]+1)) for t in q & bags[i])/math.sqrt(max(1,len(bags[i]))))
 return {'effect_name':cards[i]['name'],**cards[i]}
# Read only the author's two pure formatting methods. No network client is imported.
tree=ast.parse((project/'src/raw_extractor.py').read_text(encoding='utf8'))
methods=[m for c in tree.body if isinstance(c,ast.ClassDef) for m in c.body if getattr(m,'name','') in ('build_examples_context','build_prompts')]
for m in methods:m.decorator_list=[]
ns={};exec(compile(ast.Module(body=methods,type_ignores=[]),'raw_extractor.py','exec'),ns)
model=runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'
server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(model),'--host','127.0.0.1','--port','8519','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=(root/'pilot-server.log').open('w'),stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 for _ in range(120):
  if server.poll() is not None:raise RuntimeError('server failed')
  try:api('/health');break
  except OSError:time.sleep(1)
 for patent,(a,b) in windows.items():
  doc=read(patent+'.json');text='\n'.join(doc['paragraphs'][a:b]);card=retrieve(text)
  context=ns['build_examples_context']([card]);base=ns['build_prompts'](None,text,context)
  new=('Извлеки все локальные физические эффекты в описании. Для каждого укажи физическое воздействие, объект и вызванное изменение. Подкрепи каждый механизм дословной непрерывной цитатой. Если переход нельзя обосновать, пропусти его. Справочный пример служит только подсказкой. Название допускается, если механизм подтверждён. Не добавляй величины, единицы или условия из справочника. Верни JSON {"effects":[{"name":null,"input_params":"","object":"","output_params":"","quote":""}]}. При отсутствии механизмов верни пустой список.',context+'\nТекст патента:\n'+text)
  for variant,pair in [('author',base),('grounded',new)]:
   n=f'{patent}_{variant}.json'
   if (root/n).exists():continue
   payload=dict(messages=[dict(role=r,content=v) for r,v in zip(('system','user'),pair)],temperature=0,seed=42,max_tokens=700,chat_template_kwargs={'enable_thinking':False})
   start=time.monotonic();resp=api('/v1/chat/completions',payload);answer=resp['choices'][0]['message']['content']
   try:obj=json.loads(re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',answer))
   except ValueError:obj=None
   save(n,dict(patent=patent,split=doc['split'],paragraph_range=[a,b],text=text,card=card['name'],retrieval='lexical',request=payload,response=resp,parsed=obj,quote_checks=[bool(e.get('quote')) and e['quote'] in text for e in (obj.get('effects',[]) if isinstance(obj,dict) else obj if isinstance(obj,list) else []) if isinstance(e,dict)],seconds=round(time.monotonic()-start,2)))
   print(n,flush=True)
finally:
 server.terminate();server.wait()


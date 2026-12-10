import json,re,subprocess,time,html
from pathlib import Path
from urllib.request import Request,urlopen
root=Path(__file__).resolve().parent
old=root.with_name('Экспертный тест RAG_v01')
from verify import evaluate
from context_check import check
root=root/'Новый прогон'
root.mkdir(exist_ok=True)
runtime=root.parent.parent/'Локальный ИИ'
manual={'RU2439586C1':17,'RU2439636C1':8,'RU2420562C1':7,'RU2439640C2':29,'RU2444153C2':104}
ids=list(manual)
def choose(pid,mode):
 ps=read(root.parent.with_name('Экспертный тест RAG_v05')/(pid+'.json'))['paragraphs']
 def score(s):
  if len(s)<65 or len(s)>3300:return -1
  return sum(bool(re.search(pattern,s,re.I)) for pattern in ['в результате|вследствие|под действием','измен|увелич|уменьш','воздейств|прилож|подают','образу|возника|приводит','при этом|при наличии']) 
 ranked=sorted((i for i,s in enumerate(ps) if score(s)>=0),key=lambda i:-score(ps[i]))
 first=ranked[0]
 picks=[first]
 if first and 65<=len(ps[first-1])<=3300:picks.append(first-1)
 extra=sorted(ranked,key=lambda i:-(2*bool(re.search(r'эффект\w*|сил[ауы] ',ps[i],re.I))+score(ps[i])))
 for i in extra:
  if i not in picks and sum(len(ps[j]) for j in picks)+len(ps[i])<=6600:picks.append(i)
  if len(picks)==3:break
 picks.sort()
 return picks,[ps[i] for i in picks]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,x):
 tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(p)
def obj(fields):return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
string={'type':'string','minLength':1}
refs=dict(type='array',items=dict(type='integer',minimum=1),minItems=1,maxItems=3)
def arr(fields):
 fields['context']={'type':'string','enum':['заявленное решение','аналог','неясно']}
 return dict(type='array',maxItems=4,items=obj(fields))
schema=obj(dict(mentions=arr(dict(name=string,ids=refs)),mechanisms=arr(dict(input=string,object=string,change=string,ids=refs))))
prompt="""Прочитай пронумерованные предложения патента. Верни два независимых списка. mentions: дословные названия прямо упомянутых физических эффектов, сил или физических явлений и номера предложений. Название достаточно, даже когда принцип не раскрыт. mechanisms: физическое воздействие (input), объект воздействия (object), изменение в объекте (change), номера предложений, подтверждающих причинную связь. Оба списка могут ссылаться на одно предложение. Учитывай разные физические явления в одном фрагменте. Устройство, конечную цель и материал сами по себе эффектом не считай. Если оснований для записи нет, оставь соответствующий список пустым. Подсказки могут описывать другой механизм. Все утверждения обоснуй только текстом патента. Цитаты не переписывай. Для каждой находки укажи context: заявленное решение, аналог или неясно. Недостаток известного устройства относится к аналогу. При отсутствии явного основания выбирай неясно. Не связывай факты из несмежных абзацев."""
def report():
 experts={x['patent']:x for x in read(old/'expert.json')}
 out=['<!doctype html><meta charset=utf-8><title>Проверка извлечения ФЭ</title><style>body{max-width:1000px;margin:30px auto;font:16px/1.5 system-ui}pre{white-space:pre-wrap;background:#f4f6f6;padding:12px}</style><h1>Bonsai 2 9B. Упоминания и механизмы</h1>']
 for pid in ids:
  out+=['<h2>'+pid+'</h2><p>Экспертная разметка всего документа: '+html.escape(', '.join(e['name'] for e in experts[pid]['effects']))+'</p>']
  for mode in ['три абзаца']:
   p=root/f'{pid}_{mode}.json';idx,text=choose(pid,mode)
   out+=['<h3>'+mode+' · абзац '+', '.join(str(i+1) for i in idx)+'</h3><blockquote>'+html.escape('\n\n'.join(text))+'</blockquote>']
   if not p.exists():out+=['Ожидается'];continue
   d=read(p);out+=['<p>'+str(d['seconds'])+' с. '+html.escape(d['status'])+'</p><pre>'+html.escape(json.dumps(d['findings'],ensure_ascii=False,indent=2))+'</pre><a href="'+p.name+'">Полный протокол</a>']
  out+=['<p><a href="../../Экспертный тест RAG_v05/Новый прогон/Отчёт.html">Ответы предыдущего прогона</a></p>']
 (root/'Отчёт.html').write_text('\n'.join(out),encoding='utf8')
def run(pid,mode):
 idx,text=choose(pid,mode)
 sents=[];paragraphs={}
 for i,para in zip(idx,text):
  rows=[s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[А-ЯЁ])',para) if s.strip()]
  paragraphs[str(i+1)]=list(range(len(sents)+1,len(sents)+1+len(rows)))
  sents.extend(rows)
 user=json.dumps({'paragraphs':paragraphs,'sentences':dict(enumerate(sents,1))},ensure_ascii=False)
 payload=dict(messages=[dict(role='system',content=prompt),dict(role='user',content=user)],temperature=0,seed=42,max_tokens=700,chat_template_kwargs={'enable_thinking':False},response_format={'type':'json_schema','json_schema':{'name':'extraction','schema':schema}})
 start=time.monotonic()
 with urlopen(Request(url+'/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=1000) as r:raw=json.load(r)
 choice=raw['choices'][0];checked={};status='Обработан'
 try:
  if choice['finish_reason']=='length':raise ValueError('Достигнут лимит ответа')
  parsed=json.loads(choice['message']['content'])
  for group in schema['required']:
   checked[group]=[]
   for item in parsed[group]:
    quotes=[sents[i-1] for i in item['ids'] if 1<=i<=len(sents)]
    ok=len(quotes)==len(item['ids']) and len(set(item['ids']))==len(quotes)
    if group=='mentions':ok=ok and any(item['name'].casefold() in q.casefold() for q in quotes)
    checked[group].append(dict(**item,quotes=quotes,source_check=ok))
 except (KeyError,TypeError,ValueError) as e:status=str(e)
 record=dict(paragraph_index=idx,patent=pid,seconds=round(time.monotonic()-start,2),status=status,checked=checked,request=payload,raw=raw)
 record['findings']=evaluate(record)
 for finding in record['findings']:
  finding['context']=next(x['context'] for x in checked[finding['type']] if x['ids']==finding['ids'] and all(x.get(k)==finding.get(k) for k in ('name','input','object','change')))
 check(record)
 save(root/f'{pid}_{mode}.json',record)
 report()
url='http://127.0.0.1:8526'
report()
server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8526','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=(root/'server.log').open('w'),stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 for i in range(120):
  if server.poll() is not None:raise RuntimeError('Ошибка запуска сервера')
  try:urlopen(url+'/health',timeout=2).close();break
  except OSError:time.sleep(1)
 for pid in ids:
  for mode in ['три абзаца']:
   if not (root/f'{pid}_{mode}.json').exists():run(pid,mode)
finally:server.terminate();server.wait()





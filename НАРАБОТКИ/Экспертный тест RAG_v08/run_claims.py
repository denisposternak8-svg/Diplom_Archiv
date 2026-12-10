import json,re,subprocess,time,html
from pathlib import Path
from urllib.request import Request,urlopen
root=Path(__file__).resolve().parent
old=root.with_name('Экспертный тест RAG_v01')
from verify import evaluate
from context_claims import check
root=root/'Проверка по формуле'
root.mkdir(exist_ok=True)
runtime=root.parent.parent/'Локальный ИИ'
manual={'RU2439586C1':17,'RU2439636C1':8,'RU2420562C1':7,'RU2439640C2':29,'RU2444153C2':104}
registry=json.loads((old/'expert.json').read_text(encoding='utf8'))
ready=json.loads((root.parent/'manifest.json').read_text(encoding='utf8'))
ids=[r['patent'] for r in registry if ready.get(r['patent'])=='готов']
# Include the negative control in the first fifty.
ids=['RU2018118437A']
ids.sort(key=lambda pid:not any(r['patent']==pid and r['label_status']=='explicit_negative' for r in registry))
def choose(pid,mode):
 ps=read((root.parent/'формула')/(pid+'.json'))['paragraphs']
 def score(s):
  if len(s)<65 or len(s)>3300:return -1
  return sum(bool(re.search(pattern,s,re.I)) for pattern in ['в результате|вследствие|под действием','измен|увелич|уменьш','воздейств|прилож|подают','образу|возника|приводит','при этом|при наличии']) 
 ranked=sorted((i for i,s in enumerate(ps) if score(s)>=0),key=lambda i:-score(ps[i]))
 if not ranked:raise ValueError('Нет подходящего абзаца по правилам v06')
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
 experts={r['patent']:r for r in registry}
 blocks=[];done=valid=0
 for pid in ids:
  f=root/f'{pid}_три абзаца.json'
  label=', '.join(e['name'] for e in experts[pid]['effects']) or 'Без ФЭ (эксперт)'
  head='<h3>'+html.escape(pid+' — '+label)+'</h3>'
  if not f.exists():blocks.append(head+'Ожидается');continue
  d=read(f);done+=1;valid+=d['status']=='Обработан'
  blocks.append(head+'<p>'+html.escape(d['status'])+' · '+str(d.get('seconds','—'))+' с. <a href="'+f.name+'">Протокол, входной текст и ответ</a></p><pre>'+html.escape(json.dumps(d.get('findings',[]),ensure_ascii=False,indent=2))+'</pre>')
 title=f'Сохранено {done} из {len(ids)}. Ответов без ошибки формата: {valid}.'
 page='<!doctype html><meta charset=utf-8><style>body{font:16px system-ui;max-width:950px;margin:auto}pre{white-space:pre-wrap}</style><h1>Отдельная проверка по формуле заявки, вне основного сравнения</h1><p>'+title+'</p>'
 (root/'Отчёт.html').write_text(page+''.join(blocks),encoding='utf8')
 (root/'Первые 50.html').write_text(page+'<h2>Первые 50 патентов</h2>'+''.join(blocks[:50]),encoding='utf8')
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
url='http://127.0.0.1:8529'
report()
server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8529','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=(root/'server.log').open('w'),stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 for i in range(120):
  if server.poll() is not None:raise RuntimeError('Ошибка запуска сервера')
  try:urlopen(url+'/health',timeout=2).close();break
  except OSError:time.sleep(1)
 for pid in ids:
  for mode in ['три абзаца']:
   if (root/f'{pid}_{mode}.json').exists():continue
   try:run(pid,mode)
   except Exception as exc:
    save(root/f'{pid}_{mode}.json',dict(patent=pid,status='Ошибка: '+str(exc),findings=[]));report()
finally:server.terminate();server.wait()






"""Rerank FEText candidates against verbatim patent evidence from the v09 extraction."""
import json, math, re, html, csv, time, subprocess
from pathlib import Path
from collections import Counter
from functools import lru_cache
from urllib.request import Request,urlopen
import pymorphy3
root=Path(__file__).resolve().parent
base=root.parent
prev=base/'Экспертный тест RAG_v09/Полный прогон A'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,data):
    t=p.with_suffix('.tmp');t.write_text(data,encoding='utf8')
    for i in range(12):
        try:t.replace(p);return
        except PermissionError:
            if i==11:raise
            time.sleep(.5)
def save(p,d):write(p,json.dumps(d,ensure_ascii=False,indent=2))
catalog=list(csv.DictReader((base/'Экспертный тест RAG_v01/physical_effect_rag-main/data/parsed_effects.csv').open(encoding='utf-8-sig')))
morph=pymorphy3.MorphAnalyzer()
@lru_cache(maxsize=65536)
def lemma(w):return morph.parse(w)[0].normal_form
def words(s):
    return {lemma(w) for w in re.findall(r'[а-яёa-z]{3,}',s.lower())}-set('эффект для под при это или который как быть иметь явление физический свой такой'.split())
def nameset(s):return ' '.join(re.findall(r'[а-яёa-z0-9]+',s.lower().replace('ё','е')))
index=[];df=Counter()
for card in catalog:
    n=words(card['name']);d=words(' '.join(card[k] for k in ('description','input_params','object','output_params')))
    index.append((card,n,d));df.update(n|d)
idf={w:math.log(1+len(index)/(1+f)) for w,f in df.items()}
@lru_cache(maxsize=30000)
def mass(ws):return sum(idf.get(w,4) for w in ws)
def sim(a,b):
    if not a or not b:return 0
    return mass(frozenset(a&b))/math.sqrt(mass(frozenset(a))*mass(frozenset(b)))
def prepare(record):
    sentences=json.loads(record['request']['messages'][-1]['content'])['sentences']
    parsed=json.loads(record['raw']['choices'][0]['message']['content'])
    groups=[];seen=set()
    for group in ('mentions','mechanisms'):
        for x in parsed[group]:
            fields=x.get('name') or ' → '.join(x[k] for k in ('input','object','change'))
            refs=x['ids']
            if not refs or not all(str(i) in sentences for i in refs):continue
            witness=[(i,sentences[str(i)]) for i in refs]
            q=words(fields)
            ranked=[]
            for card,n,d in index:
                score=max(sim(q,n),.7*sim(q,d)+.3*sim(q,n))
                if score>0:ranked.append((score,card))
            for score,card in sorted(ranked,key=lambda z:-z[0])[:2]:
                key=(card['id'],tuple(refs))
                if key in seen:continue
                seen.add(key)
                groups.append((score,dict(id=card['id'],name=card['name'],definition=card['description'][:300],refs=refs,query=fields)))
    options=[];quotes={}
    for score,item in sorted(groups,key=lambda z:-z[0]):
        if len(options)>=8:break
        add={str(i):sentences[str(i)] for i in item['refs']}
        proposal=quotes|add
        if sum(map(len,proposal.values()))+sum(len(str(t)) for t in options+[item])>9800:continue
        options.append(item);quotes=proposal
    return dict(candidates=options,sentences=quotes)
prompt='Проверь предложенные карточки справочника по дословным предложениям патента. Для каждой принятой карточки верни id и номер предложения из refs этой карточки. Принимай только если само предложение называет именно это явление (допустим синоним) или описывает его отличительный механизм с совместимыми объектом и результатом. Поле query — гипотеза предыдущего извлечения, не источник. Общие слова, величины, детали устройства недостаточны. Если ни одна карточка не подтверждается, верни пустой список. Для каждой записи укажи контекст: применение, известное решение или неясно. Не додумывай применение из одного упоминания.'
out=root/'Протоколы';out.mkdir(exist_ok=True)
reg=read(base/'Экспертный тест RAG_v01/expert.json')
plan={}
for x in sorted(reg,key=lambda x:x['label_status']!='explicit_negative'):
    f=prev/(x['patent']+'.json')
    if f.exists():plan[x['patent']]=prepare(read(f))
save(root/'Кандидаты.json',plan)
def gold(pid):
    gold_ids=set()
    for x in next(x['effects'] for x in reg if x['patent']==pid):
        gold_ids.update(map(str,x.get('catalog_exact_name_ids') or []))
    return gold_ids
def report(status):
    blocks=[];done=ok=hit=total=cand=outside=0
    for pid,p in plan.items():
        f=out/(pid+'.json')
        if not f.exists():continue
        d=read(f);done+=1;ok+=d['status']=='готово';g=gold(pid)
        pred={item['id'] for item in d['accepted']}
        total+=len(g);hit+=len(pred&g);cand+=len(g&{x['id'] for x in p['candidates']});outside+=len(pred-g)
        fmt=lambda x:html.escape(json.dumps(x,ensure_ascii=False,indent=2))
        blocks.append(f'<details><summary>{pid} · {d["status"]} · {d["seconds"]} с</summary><p>Экспертные названия: {html.escape(", ".join(e["name"] for e in next(x["effects"] for x in reg if x["patent"]==pid)) or "без эффекта")}</p><pre>{fmt(d["accepted"])}</pre><a href="Протоколы/{pid}.json">Протокол с кандидатами и цитатами</a></details>')
    write(root/'Отчёт.html',f'<!doctype html><meta charset=utf-8><title>Проверка карточек</title><style>body{{font:16px system-ui;max-width:960px;margin:2em auto}}details{{padding:.6em}}pre{{white-space:pre-wrap}}</style><h1>Проверка карточек Bonsai 2 9B</h1><p>Сохранено {done} из {len(plan)}. Без ошибки: {ok}. {html.escape(status)}</p><p>Среди обработанных документов экспертных ID, сопоставленных с каталогом по полному названию: {total}. Среди кандидатов: {cand}, среди выбранных: {hit}. Выбранных ID вне этой части эталона: {outside} (требуют проверки). Знаменатель считает уникальные ID внутри документа, включая возможные одноимённые карточки. Метки без прямого соответствия требуют ручного сравнения.</p>'+''.join(blocks))
def run():
    url='http://127.0.0.1:8542';rt=base/'Локальный ИИ'
    prop={'id':{'type':'string'},'sentence':{'type':'integer'},'context':{'type':'string','enum':['применение','известное решение','неясно']}}
    schema={'type':'object','properties':{'accepted':{'type':'array','maxItems':8,'items':{'type':'object','properties':prop,'required':list(prop),'additionalProperties':False}}},'required':['accepted'],'additionalProperties':False}
    report('Загрузка модели')
    with (root/'server.log').open('a') as log:
        proc=subprocess.Popen([str(rt/'llama-cpu/llama-server.exe'),'-m',str(rt/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8542','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if proc.poll()!=None:raise RuntimeError('Сервер остановлен')
                try:
                    with urlopen(url+'/health',timeout=2):break
                except OSError:time.sleep(1)
            else:raise RuntimeError('Сервер недоступен')
            for pid,p in plan.items():
                file=out/(pid+'.json')
                if file.exists():continue
                report('Обрабатывается '+pid)
                payload=dict(messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(p,ensure_ascii=False))],temperature=0,seed=42,max_tokens=480,chat_template_kwargs={'enable_thinking':False},response_format={'type':'json_schema','json_schema':{'name':'verification','schema':schema}})
                result=dict(patent=pid,request=payload,accepted=[],status='готово');start=time.monotonic()
                try:
                    with urlopen(Request(url+'/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=900) as res:raw=json.load(res)
                    result['raw']=raw;ch=raw['choices'][0]
                    if ch['finish_reason']!='stop':raise ValueError(ch['finish_reason'])
                    for row in json.loads(ch['message']['content'])['accepted']:
                        match=next((c for c in p['candidates'] if c['id']==row['id'] and row['sentence'] in c['refs']),None)
                        if match:result['accepted'].append(dict(**row,name=match['name'],quote=p['sentences'][str(row['sentence'])]))
                        else:result.setdefault('invalid_refs',[]).append(row)
                except Exception as exc:
                    result.update(status='ошибка',error=str(exc))
                    if proc.poll()!=None:raise
                result['seconds']=round(time.monotonic()-start,2);save(file,result)
            report('Прогон завершён')
        except Exception as exc:report('Остановлен: '+str(exc));raise
        finally:proc.terminate();proc.wait()
if __name__=='__main__':run()

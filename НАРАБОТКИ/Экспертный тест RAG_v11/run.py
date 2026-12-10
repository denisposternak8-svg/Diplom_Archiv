import json, re, time, subprocess, html
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parent
base = root.parent
ids = ['RU2504006C1', 'RU2460038C2']
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p, obj):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')
    tmp.replace(p)

schema = read(base/'Экспертный тест RAG_v09/Полный прогон A/RU2504006C1.json')['request']['response_format']
prompt = 'Прочитай связный фрагмент патента. Верни mentions и mechanisms. В mentions включай прямо названные физические явления и номера предложений. В mechanisms укажи физическое воздействие input, объект object, физическое изменение change и номера предложений с прямой причинной связью. Алгоритм, математическая модель, деталь, материал и отдельная величина сами по себе не являются эффектом. Не достраивай механизм. Нет оснований — оставь список пустым. Укажи context: заявленное решение, аналог или неясно. Учитывай заголовки и отсылки к известным решениям. Соседние предложения могут описывать один механизм. Используй только текст патента.'
plans = {}
for pid in ids:
    units = []
    for n, p in enumerate(read(base/'Экспертный тест RAG_v08/описания'/f'{pid}.json')['paragraphs'], 1):
        for s in re.split(r'(?<=[.!?])\s+(?=[А-ЯЁA-Z0-9])', p):
            if s.strip():
                units.append((n, s.strip()))
    chunks = []
    start = 0
    while start < len(units):
        end = start
        size = 0
        while end < len(units) and (size + len(units[end][1]) <= 3600 or end == start):
            size += len(units[end][1])
            end += 1
        chunks.append({'sentences': {str(i+1): units[i][1] for i in range(start,end)}, 'paragraphs': {str(i+1): units[i][0] for i in range(start,end)}})
        if end == len(units):
            break
        start = max(start+1, end-1)
    assert set().union(*(set(c['sentences']) for c in chunks)) == {str(i+1) for i in range(len(units))}
    plans[pid] = chunks
save(root/'План.json', plans)

def report(state):
    body = '<h1>Полный текст двух патентов</h1><p>'+html.escape(state)+'</p>'
    for pid, chunks in plans.items():
        body += f'<h2>{pid}</h2><p>Всего фрагментов {len(chunks)}</p>'
        for i in range(1,len(chunks)+1):
            f = root/f'{pid}_{i:02}.json'
            if f.exists():
                d = read(f)
                body += f'<details><summary>Фрагмент {i}, {d["seconds"]} с</summary><pre>'+html.escape(json.dumps(d,ensure_ascii=False,indent=2))+'</pre></details>'
        card_file = root/f'{pid}_карточки.json'
        if card_file.exists():
            body += '<h3>Проверка карточек</h3><pre>'+html.escape(json.dumps(read(card_file),ensure_ascii=False,indent=2))+'</pre>'
    (root/'Отчёт.html').write_text('<!doctype html><meta charset=utf-8><style>body{font:16px system-ui;max-width:1000px;margin:auto}pre{white-space:pre-wrap}</style>'+body,encoding='utf8')

def run():
    rt = base/'Локальный ИИ'
    report('Загрузка модели')
    with (root/'server.log').open('a') as log:
        proc = subprocess.Popen([str(rt/'llama-cpu/llama-server.exe'), '-m',str(rt/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8543','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if proc.poll() is not None:
                    raise RuntimeError('Сервер остановлен')
                try:
                    with urlopen('http://127.0.0.1:8543/health',timeout=2):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError('Сервер недоступен')
            for pid,chunks in plans.items():
                aggregate = {'mentions': [], 'mechanisms': []}
                for i,c in enumerate(chunks,1):
                    report(f'{pid}, фрагмент {i} из {len(chunks)}')
                    f = root/f'{pid}_{i:02}.json'
                    if not f.exists():
                        payload = dict(messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(c,ensure_ascii=False))],response_format=schema,temperature=0,seed=42,max_tokens=700,chat_template_kwargs={'enable_thinking':False})
                        start = time.monotonic()
                        with urlopen(Request('http://127.0.0.1:8543/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=1200) as res:
                            raw = json.load(res)
                        save(f,dict(request=payload,raw=raw,seconds=round(time.monotonic()-start,2)))
                    d = read(f)
                    ch = d['raw']['choices'][0]
                    if ch['finish_reason'] != 'stop':
                        continue
                    obj = json.loads(ch['message']['content'])
                    for group in aggregate:
                        for item in obj[group]:
                            if item['ids'] and all(str(k) in c['sentences'] for k in item['ids']) and item not in aggregate[group]:
                                aggregate[group].append(item)
                save(root/f'{pid}_извлечение.json',aggregate)
            verify_cards()
            report('Тест завершён')
        except Exception as exc:
            report('Ошибка: '+str(exc))
            raise
        finally:
            proc.terminate()
            proc.wait()

def verify_cards():
    module = base/'Экспертный тест RAG_v10/run.py'
    namespace = {'__file__':str(module),'__name__':'retrieval'}
    source = module.read_text(encoding='utf-8-sig').split("out=root/'Протоколы'")[0]
    exec(compile(source,'retrieval','exec'),namespace)
    prop = {'id':{'type':'string'},'status':{'type':'string','enum':['подтверждено','недостаточно данных','противоречие']},'ids':{'type':'array','items':{'type':'integer'},'maxItems':4},'reason':{'type':'string'}}
    fmt = {'type':'json_schema','json_schema':{'name':'verification','schema':{'type':'object','properties':{'cards':{'type':'array','maxItems':8,'items':{'type':'object','properties':prop,'required':list(prop),'additionalProperties':False}}},'required':['cards'],'additionalProperties':False}}}
    instruction = 'Проверь карточки справочника по цитатам патента. Для каждой укажи статус: подтверждено, недостаточно данных или противоречие. Подтверждение требует отличительных признаков карточки с совместимыми объектом и результатом. Совпадение одного общего слова недостаточно. Если названо общее явление, а карточка задаёт неподтверждённую разновидность или среду, выбирай недостаточно данных. Поле query является гипотезой, доказательство содержится только в sentences. Не восстанавливай пропущенные факты по своим знаниям. Дай краткую причину и номера предложений.'
    for pid,chunks in plans.items():
        file = root/f'{pid}_карточки.json'
        if file.exists():
            continue
        report(pid+', проверка карточек')
        aggregate = read(root/f'{pid}_извлечение.json')
        sentences = {}
        for c in chunks:
            sentences.update(c['sentences'])
        record = {'request':{'messages':[{'content':json.dumps({'sentences':sentences},ensure_ascii=False)}]},'raw':{'choices':[{'message':{'content':json.dumps(aggregate,ensure_ascii=False)}}]}}
        proposal = namespace['prepare'](record)
        for k in list(proposal['sentences']):
            for n in (int(k)-1,int(k)+1):
                if str(n) in sentences:
                    proposal['sentences'][str(n)] = sentences[str(n)]
        payload = dict(messages=[dict(role='system',content=instruction),dict(role='user',content=json.dumps(proposal,ensure_ascii=False))],response_format=fmt,temperature=0,seed=42,max_tokens=900,chat_template_kwargs={'enable_thinking':False})
        start = time.monotonic()
        with urlopen(Request('http://127.0.0.1:8543/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=1200) as response:
            raw = json.load(response)
        save(file,dict(request=payload,raw=raw,seconds=round(time.monotonic()-start,2)))
if __name__ == '__main__':
    run()

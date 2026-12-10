import json, html, time, subprocess, shutil
from urllib.request import Request, urlopen
from experiment import root, base, prior, read, select, dictionary, hits

out=root/'Полный прогон A'
out.mkdir(exist_ok=True)
inputs=read(root/'Вход.json')
claims='RU2018118437A'
def previous(pid):
    folder='Проверка по формуле' if pid==claims else 'Новый прогон'
    return read(prior/folder/f'{pid}_три абзаца.json')
old=previous(claims)
budget=sum(map(len,json.loads(old['request']['messages'][-1]['content'])['sentences'].values()))
inputs[claims]=select(read(prior/'формула'/f'{claims}.json')['paragraphs'],dictionary(),budget)
labels={x['patent']:[e['name'] for e in x['effects']] for x in read(base/'Экспертный тест RAG_v01/expert.json')}
url='http://127.0.0.1:8541'
def write(path,s):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(s,encoding='utf8')
    for attempt in range(12):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt==11:raise
            time.sleep(.5)
def report(active):
    items=[]; done=valid=nlabels=nhits=0
    for pid in inputs:
        path=out/f'{pid}.json'
        if not path.exists():continue
        d=read(path);done+=1
        good=d['status']=='готово';valid+=good
        obj=d.get('output') or {}; found=[m['name'] for m in obj.get('mentions',[])]
        fields=found+[m[k] for m in obj.get('mechanisms',[]) for k in ('input','object','change')]
        if pid!=claims and good:
            nhits+=len(hits(labels[pid],fields)); nlabels+=len(labels[pid])
        show=lambda obj:html.escape(json.dumps(obj,ensure_ascii=False,indent=2))
        items.append(f'<details><summary>{pid} · {d["source"]} · {d["status"]} · {d["seconds"]} с</summary><p>Эксперт: {html.escape(", ".join(labels[pid]) or "без эффекта")}</p><p>Вход модели</p><pre>{show(inputs[pid])}</pre><p>Ответ</p><pre>{show(obj or d.get("error"))}</pre><a href="{pid}.json">Полный протокол</a></details>')
    page=f'<!doctype html><meta charset=utf-8><title>Полный прогон Bonsai</title><style>body{{font:16px system-ui;max-width:980px;margin:2em auto}}details,pre{{padding:.6em}}pre{{white-space:pre-wrap}}</style><h1>Полный прогон Bonsai 2 9B · промт A</h1><p>Сохранено {done} из {len(inputs)}. Корректных ответов по формату: {valid}. {html.escape(active)}</p><p>Совпадения полного экспертного названия в полях ответа: {nhits} из {nlabels} экспертных записей в обработанных описаниях. Смысловые совпадения требуют отдельной проверки. Формула учитывается отдельно.</p>'
    write(out/'Отчёт.html',page+''.join(items))
def record(pid,payload,raw,seconds,origin):
    d=dict(patent=pid,source='формула' if pid==claims else 'описание',origin=origin,seconds=seconds,request=payload,raw=raw,status='готово')
    try:
        ch=raw['choices'][0]
        if ch['finish_reason']!='stop':raise ValueError(ch['finish_reason'])
        obj=json.loads(ch['message']['content'])
        for key in ('mentions','mechanisms'):
            for item in obj[key]:
                item['quotes']=[inputs[pid]['sentences'][str(i)] for i in item['ids']]
        d['output']=obj
    except (KeyError,ValueError,TypeError) as exc:d.update(status='ошибка ответа',error=str(exc))
    write(out/f'{pid}.json',json.dumps(d,ensure_ascii=False,indent=2))
def payload_for(pid):
    data=previous(pid)['request'];data['messages'][-1]['content']=json.dumps(inputs[pid],ensure_ascii=False)
    return data
for pid in inputs:
    cached=root/f'{pid}_A.json'
    if cached.exists() and not (out/f'{pid}.json').exists():
        d=read(cached)
        if d['request']==payload_for(pid):record(pid,d['request'],d['raw'],d['seconds'],'пилот A')
report('Загрузка модели')
runtime=base/'Локальный ИИ'
with (out/'server.log').open('a') as log:
    server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8541','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(180):
            if server.poll()!=None:raise RuntimeError('Сервер остановлен')
            try:
                with urlopen(url+'/health',timeout=3):break
            except OSError:time.sleep(1)
        else:raise RuntimeError('Нет ответа сервера')
        for pid in inputs:
            if (out/f'{pid}.json').exists():continue
            report('Сейчас обрабатывается '+pid);payload=payload_for(pid)
            start=time.monotonic()
            for attempt in range(2):
                try:
                    with urlopen(Request(url+'/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}),timeout=1000) as res:raw=json.load(res)
                    record(pid,payload,raw,round(time.monotonic()-start,2),'полный прогон')
                    break
                except OSError as exc:
                    if server.poll()!=None:raise
                    if attempt:raise
                    time.sleep(3)
        report('Прогон завершён.')
    except Exception as exc:
        report('Прогон остановился: '+str(exc));raise
    finally:
        server.terminate();server.wait()

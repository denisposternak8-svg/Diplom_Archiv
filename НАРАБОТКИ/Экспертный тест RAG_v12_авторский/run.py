"""Full annotated corpus through the author's unchanged RAGPipeline."""
import os,sys,json,time,html,subprocess,hashlib,re
from pathlib import Path
from urllib.request import Request,urlopen
root=Path(__file__).resolve().parent
base=root.parent
project=base/'Экспертный тест RAG_v01/physical_effect_rag-main'
sys.path.insert(0,str(project/'src'))
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import torch
torch.set_num_threads(2)
import requests
from retriever import FERetriever
from thesaurus_match import ThesaurusMatcher
import run_pipeline as rp
import thesaurus_match
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,obj):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf8')
    for i in range(12):
        try:tmp.replace(p);return
        except PermissionError:
            if i==11:raise
            time.sleep(.5)
def chunks(ps):
    # Sequential full coverage; never select passages using expert labels.
    result=[];current=[]
    for p in ps:
        for sentence in re.split(r'(?<=[.!?])\s+(?=[А-ЯЁA-Z0-9])',p):
            for piece in re.findall(r'.{1,4500}(?:\s+|$)',sentence,re.S) or [sentence]:
                piece=piece.strip()
                if not piece:continue
                if current and len('\n'.join(current))+len(piece)>4500:
                    result.append('\n'.join(current));current=[]
                current.append(piece)
    if current:result.append('\n'.join(current))
    assert re.sub(r'\s+','',''.join(ps))==re.sub(r'\s+','',''.join(result))
    return result
registry=[r for r in read(base/'Экспертный тест RAG_v01/expert.json') if r['label_status']!='unspecified']
registry.sort(key=lambda r:r['label_status']!='explicit_negative')
plan=[]
for r in registry:
    pid=r['patent'];path=base/'Экспертный тест RAG_v08/описания'/f'{pid}.json'
    kind='описание'
    if not path.exists():path=base/'Экспертный тест RAG_v08/формула'/f'{pid}.json';kind='формула'
    plan.append(dict(patent=pid,source=kind,chunks=chunks(read(path)['paragraphs']),expected=r['effects']))
save(root/'План.json',plan)
save(root/'Исходная_конфигурация.json',dict(author_src_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (project/'src').glob('*.py')},generation='Авторский LMStudioClient.chat, исходные temperature/max_tokens/stop. Изменены только endpoint/model_id/timeout и локальный путь E5. Контекст 6144. Разбиение полного текста снаружи RAGPipeline до 4500 символов без перекрытия.'))
def report(state):
    done=0;sections=[]
    for entry in plan:
        pid=entry['patent'];saved=[]
        for i in range(len(entry['chunks'])):
            f=root/f'{pid}_{i+1:03}.json'
            if f.exists():saved.append(read(f))
        if len(saved)==len(entry['chunks']):done+=1
        sections.append(f'<h2>{pid}</h2><p>{entry["source"]}, частей сохранено {len(saved)} из {len(entry["chunks"])}</p><p>Эксперт: '+html.escape(', '.join(e['name'] for e in entry['expected']) or 'без эффекта')+'</p>')
        for i,d in enumerate(saved,1):
            sections.append(f'<details><summary>Часть {i}, {d["seconds"]} с, '+html.escape(str(d['result'].get('status')))+f'</summary><p><a href="{pid}_{i:03}.json">Протокол запроса и ответа</a></p><pre>'+html.escape(json.dumps(d['result'],ensure_ascii=False,indent=2,default=str))+'</pre></details>')
    page='<!doctype html><meta charset=utf-8><title>Авторский RAG</title><style>body{font:16px system-ui;max-width:1000px;margin:2em auto}pre{white-space:pre-wrap}</style><h1>RAGPipeline Андрияновой с Bonsai 2 9B</h1>'
    page+=f'<p>Полностью обработано {done} из {len(plan)} патентов. '+html.escape(state)+'</p><p>Авторские поиск E5/LanceDB, нормализация, инструкция и проверки. Адаптация адреса модели, таймаута, локального пути E5 и разбиение длинного текста описаны в конфигурации.</p>'
    tmp=root/'Отчёт.tmp';tmp.write_text(page+''.join(sections),encoding='utf8');tmp.replace(root/'Отчёт.html')
report('Подготовка')
# Avoid two simultaneous CPU models. A timed queue remains visible in the report.
while True:
    try:
        with urlopen('http://127.0.0.1:8543/health',timeout=2):pass
        report('Ожидание завершения теста v11');time.sleep(10)
    except OSError:break
report('Загрузка E5 и LanceDB')
e5=str(base/'служебное/rag_20261204/e5')
retriever=FERetriever(embedding_model=e5)
thesaurus_match.SentenceTransformer=lambda _:retriever.embedder
rp.FERetriever=lambda:retriever
rp.ThesaurusMatcher=lambda:ThesaurusMatcher(embedding_model=e5)
url='http://127.0.0.1:8544'
rag=rp.RAGPipeline(lm_studio_url=url+'/v1/completions',model_id='bonsai-2-9b')
rag.raw_extractor.lm_client.timeout=1800
calls=[]
send=requests.sessions.Session.send
def logged(session,request,**kwargs):
    if request.url!=url+'/v1/completions':raise RuntimeError('Unexpected HTTP endpoint')
    payload=json.loads(request.body)
    t=time.monotonic()
    response=send(session,request,**kwargs)
    try:data=response.json()
    except ValueError:data=response.text
    calls.append(dict(request=payload,status=response.status_code,response=data,seconds=round(time.monotonic()-t,2)))
    return response
requests.sessions.Session.send=logged
runtime=base/'Локальный ИИ'
with (root/'server.log').open('a') as log:
    server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--alias','bonsai-2-9b','--host','127.0.0.1','--port','8544','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(180):
            if server.poll()!=None:raise RuntimeError('Сервер остановлен')
            try:
                with urlopen(url+'/health',timeout=2):break
            except OSError:time.sleep(1)
        else:raise RuntimeError('Нет ответа модели')
        for entry in plan:
            pid=entry['patent']
            for i,text in enumerate(entry['chunks'],1):
                f=root/f'{pid}_{i:03}.json'
                if f.exists():continue
                report(f'{pid}, часть {i} из {len(entry["chunks"])}')
                calls.clear();start=time.monotonic()
                try:result=rag.run(text)
                except Exception as exc:result=dict(status='exception',message=str(exc))
                save(f,dict(patent=pid,part=i,source=entry['source'],text=text,result=result,http=list(calls),seconds=round(time.monotonic()-start,2)))
                if server.poll()!=None:raise RuntimeError('Модель завершилась')
        report('Прогон завершён')
    except Exception as exc:report('Остановлен: '+str(exc));raise
    finally:server.terminate();server.wait()

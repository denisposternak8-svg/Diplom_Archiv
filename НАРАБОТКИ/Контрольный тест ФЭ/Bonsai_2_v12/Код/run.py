"""Standalone sequential experiment. No UI, no training, no gold labels in requests."""
from pathlib import Path
import json,sys,os,time,hashlib,urllib.request,subprocess,socket,traceback,threading,ctypes
import reporting as report
from reporting import load,save,now
import numbered,facts,retrieval,unified,strict_match
from thesaurus import get_thesaurus

OUT=Path(__file__).resolve().parents[1]
ROOT=OUT.parents[2]
CODE=Path(__file__).resolve().parent
MODEL=ROOT/'НАРАБОТКИ/Локальный ИИ/Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'
EXE=ROOT/'НАРАБОТКИ/Локальный ИИ/llama-cpu/llama-server.exe'
CARDS=ROOT/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json'
PORT=8098
BASE=f'http://127.0.0.1:{PORT}'
records=[];manifest=[];active='';status='prepared';fatal=None

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def api(path,body=None,timeout=900):
    req=urllib.request.Request(BASE+path,data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None,
                              headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as response:return json.load(response)
def body(system,user,schema,name,limit):
    return dict(temperature=0,seed=42,max_tokens=limit,chat_template_kwargs={'enable_thinking':False},
                response_format={'type':'json_schema','json_schema':{'name':name,'strict':True,'schema':schema}},
                messages=[{'role':'system','content':system},{'role':'user','content':json.dumps(user,ensure_ascii=False)}])
def checkpoint(r=None,pdf=False):
    if r is not None:
        save(OUT/'Результаты'/(report.key(r)+'.json'),r)
        try:report.patent_report(r,pdf=pdf)
        except Exception as exc:print('REPORT WARNING',repr(exc),flush=True)
    cs=[c for r in records for c in report.calls(r)]
    p=dict(status=status,updated=now(),completed_patents=sum(r.get('complete',False) for r in records),
           total_patents=len(manifest),active=active,saved_calls=sum(bool(c.get('finished')) for c in cs),
           total_call_seconds=sum(c.get('seconds',0) for c in cs),fatal=fatal)
    save(OUT/'progress.json',p)
    try:report.summary(p,records,manifest)
    except Exception as exc:print('SUMMARY WARNING',repr(exc),flush=True)
def stopped():
    if (OUT/'STOP').exists():raise InterruptedError('STOP requested')
def invoke(r,container,stage,payload,**meta):
    global active
    stopped()
    call=dict(call_id=f"{r['number']:03d}-{len(report.calls(r))+1:03d}",stage=stage,started=now(),request=payload,**meta)
    container.append(call);active=f"{r['number']}/{len(manifest)} {r['patent_id']}: {report.LABEL[stage]} {meta.get('IDFE',meta.get('field',''))}"
    checkpoint(r)
    start=time.perf_counter()
    try:call['response']=api('/v1/chat/completions',payload)
    except Exception as exc:call['error']=repr(exc)
    finally:
        call.update(seconds=round(time.perf_counter()-start,3),finished=now())
        checkpoint(r)
    return call
def parsed(c):
    if c.get('error'):raise ValueError(c['error'])
    choice=c['response']['choices'][0]
    if choice['finish_reason']!='stop':raise ValueError('Ответ оборван по лимиту: '+str(choice['finish_reason']))
    return json.loads(choice['message']['content'])

def process_window(r,w,cards,thes):
    if w.get('complete'):return
    if 'extract_validation' not in w:
        payload=body(unified.PROMPT,dict(terminology_hints=thes.hints(w['text']),
                     patent_sentences=numbered.labelled_text(w['text'])),unified.SCHEMA,'mechanism_and_facts',1000)
        c=next((c for c in w['attempts'] if c['stage']=='extract' and c.get('finished')),None)
        if c is None:c=invoke(r,w['attempts'],'extract',payload,field=w['field'])
        try:
            w.update(unified.parse(parsed(c),w))
            for f in w['facts']:f['call_id']=c['call_id'];f['mechanism_association']='needs_review'
            w['evidence_source_spans']=[dict(q,field=w['field'],start=w['start']+q['start'],end=w['start']+q['end']) for q in w['extraction'].get('evidence_spans',[])]
        except Exception as exc:w.update(extract_validation='invalid',validation_error=str(exc),facts=[],facts_validation='invalid')
        aggregate_facts(r)
        checkpoint(r,pdf=True)
    if w['extract_validation']=='needs_review':
        # Rank the full reference; filter up to 120 candidates using source evidence before the model.
        # Store all gate decisions. Missing markers are recorded as insufficient evidence.
        if 'candidates' not in w:
            start=time.perf_counter()
            ranked=retrieval.shortlist(w['extraction'],cards,120)
            selected,audit=strict_match.select(ranked,w['extraction'],w['text'],3)
            w.update(candidates=selected,prefilter=audit,search_seconds=round(time.perf_counter()-start,3))
            checkpoint(r)
        candidates=w['candidates']
        if candidates:
            # Match against the full original window; no additional model calls per card.
            sentence_map={q['id']:q for q in numbered.sentences(w['text'])}
            labelled=numbered.labelled_text(w['text'])
            payload=body(strict_match.PROMPT,dict(patent_context=labelled,
                         hypothesis={k:w['extraction'].get(k) for k in ('input','object','output')},
                         candidates=[{k:c[k] for k in ('IDFE','name','textInp','textObj','textOut')} for c in candidates]),
                         strict_match.SCHEMA,'strict_match',300)
            call=next((c for c in w['attempts'] if c['stage']=='candidate' and c.get('finished')),None)
            if call is None:call=invoke(r,w['attempts'],'candidate',payload,field=w['field'],context=labelled)
            try:
                v=parsed(call);evidence=strict_match.validate(v,candidates,sentence_map,w['extraction'])
                w['matching_value']=v
                w['accepted']=[v['IDFE']] if v['decision']=='supported' else []
                w['matching_reason']=v['reason']
                for c in candidates:
                    selected=v['IDFE']==c['IDFE'] and v['decision']=='supported'
                    w['candidate_checks'].append(dict(IDFE=c['IDFE'],call_id=call['call_id'],verdict='supported' if selected else 'unconfirmed',
                        evidence=evidence if selected else {},distinctive_feature=v['distinctive_feature'] if selected else '',reason=v['reason'],
                        note='Одна совместная проверка списка; время вызова не суммируется по карточкам'))
            except Exception as exc:
                w.update(accepted=[],matching_reason='Ответ сопоставления отклонён: '+str(exc),matching_error=str(exc))
                w['candidate_checks']=[dict(IDFE=c['IDFE'],verdict='invalid',error=str(exc)) for c in candidates]
        else:
            w['accepted']=[];w['matching_reason']='После проверки объекта, выходной величины и обязательных признаков нет достаточно обоснованного кандидата. Извлечённый механизм сохранён; требуется проверка полноты поиска.'
    else:
        w['accepted']=[];w['matching_reason']='Сопоставление пропущено: '+report.LABEL[w['extract_validation']]
    w['complete']=True
    aggregate_facts(r)
    checkpoint(r,pdf=True)

def aggregate_facts(r):
    seen=set();found=[]
    for w in r['windows']:
        for f in w.get('facts',[]):
            signature=json.dumps({k:f.get(k) for k in ('category','subject','parameter','value_text','unit','role','context','relation','evidence')},ensure_ascii=False,sort_keys=True)
            if signature not in seen:seen.add(signature);found.append(f)
    r['facts']=found
    r['facts_coverage']=dict(policy='same source windows as mechanism, one unified model call per window',
                            selected_windows=len(r['windows']),processed_windows=sum('facts_validation' in w for w in r['windows']),
                            selected_characters=sum(len(w['text']) for w in r['windows']),complete_document_sent=False,
                            warning='Условия вне выбранных фрагментов не исследованы; отсутствие значения не означает его отсутствия во всём патенте.')

def process_facts(r,raw,thes):
    # No extra model calls: facts have already arrived together with each mechanism.
    aggregate_facts(r)
    r['fact_windows']=[dict(field=w['field'],start=w['start'],end=w['end'],validation=w.get('facts_validation','invalid'),error=w.get('facts_error')) for w in r['windows']]
    r['facts_complete']=True

def initialize():
    global manifest,records
    manifest=load(OUT/'manifest.json')
    assert len(manifest)==2
    for item in manifest:
        assert digest(item['source_record'])==item['source_sha256'],item['patent_id']
        raw=load(item['source_record'])
        for w in item['windows']:assert raw[w['field']][w['start']:w['end']]==w['text']
        path=OUT/'Результаты'/(report.key(item)+'.json')
        if path.exists():r=load(path)
        else:
            prior_paths=[OUT.with_name('Bonsai_25_v04')/'Результаты'/(report.key(item)+'.json'),
                         ROOT/'НАРАБОТКИ/Комплект для ПК руководителя_v01/data/test_inputs'/(report.key(item)+'.json')]
            prior_path=next((p for p in prior_paths if p.exists()),None)
            previous=load(prior_path) if prior_path else {'windows':[]}
            ws=[]
            for w in item['windows']:
                old=next((x for x in previous['windows'] if x['field']==w['field']),{})
                baseline=dict(source=str(prior_path),extraction={k:v for k,v in old.get('extraction',{}).items() if k!='evidence_spans'},matching_value=old.get('matching_value'),extract_validation=old.get('extract_validation'),
                              note='null означает отсутствие поля в сохранённой копии, а не отказ прежней модели')
                ws.append(dict(w,attempts=[],candidate_checks=[],baseline=baseline))
            r=dict(number=item['number'],patent_id=item['patent_id'],title=item['title'],url=item['url'],source_record=item['source_record'],source_sha256=item['source_sha256'],
                   metadata={k:raw.get(k) for k in ('publications','classifications','authors','assignee')},status='pending',windows=ws,facts=[],fact_attempts=[],complete=False)
            save(path,r)
        records.append(r);report.source_pdf(item,raw);report.patent_report(r)
    checkpoint()

def main(run=False):
    global status,active,fatal
    # OS lock prevents duplicate runs; no stale PID file is treated as a running process.
    import msvcrt
    lock=(OUT/'run.lock').open('a+b');lock.write(b'0');lock.flush();lock.seek(0)
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    initialize()
    if not run:
        print('Prepared; model not started.',flush=True);return
    cfg_path=OUT/'config.json'
    code_hashes={p.name:digest(p) for p in CODE.glob('*.py')}
    cfg=dict(version='unified-evidence-gated-v12',model=str(MODEL),model_sha256=digest(MODEL),
             llama_server=str(EXE),server_sha256=digest(EXE),code_sha256=code_hashes,manifest_sha256=digest(OUT/'manifest.json'),
             cards_sha256=digest(CARDS),thesaurus=get_thesaurus().audit,context=8192,threads=6,gpu_layers=0,
             temperature=0,seed=42,candidates_per_fragment=3,mechanism_fragments_per_patent=2,fact_windows_per_patent=0,compact_fact_fields=6,
             fact_policy='unified with mechanism, up to six facts per selected fragment; no additional windows',
             note='Paired check on first two development patents, four unchanged windows. Compact six-field facts, sentence evidence, three synthetic examples, soft ambiguity penalties. Same model and context as v11.')
    if cfg_path.exists():
        old=load(cfg_path)
        for k in ('model_sha256','code_sha256','manifest_sha256','cards_sha256'):assert old[k]==cfg[k],f'Configuration changed: {k}'
    else:save(cfg_path,cfg)
    proc=None;log=None;monitor_stop=threading.Event()
    try:
        stopped()
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1',PORT))==0:raise RuntimeError(f'Порт {PORT} занят; другой сервер не используется.')
        status='starting';checkpoint()
        log=(OUT/'server.log').open('a',encoding='utf8')
        args=[str(EXE),'-m',str(MODEL),'--host','127.0.0.1','--port',str(PORT),'-c','8192','-t','6','-ngl','0','--parallel','1']
        proc=subprocess.Popen(args,stdout=log,stderr=log,creationflags=0x08000000)
        save(OUT/'processes.json',dict(runner_pid=os.getpid(),server_pid=proc.pid,started=now(),args=args))
        for _ in range(180):
            stopped()
            if proc.poll() is not None:raise RuntimeError('Сервер завершился при загрузке')
            try:
                if api('/health',timeout=2).get('status')=='ok':break
            except Exception:time.sleep(1)
        else:raise TimeoutError('Загрузка модели превысила 180 секунд')
        save(OUT/'server_props.json',api('/props',timeout=10));status='running';checkpoint()
        def memory_monitor():
            class PMC(ctypes.Structure):
                _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage']]
            samples=[]
            while not monitor_stop.wait(10):
                m=PMC();m.cb=ctypes.sizeof(m)
                if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(proc._handle),ctypes.byref(m),m.cb):
                    samples.append(dict(time=now(),working_set_bytes=m.WorkingSetSize,peak_working_set_bytes=m.PeakWorkingSetSize,commit_bytes=m.PagefileUsage))
                    save(OUT/'memory.json',dict(samples=samples,peak_working_set_bytes=max(x['peak_working_set_bytes'] for x in samples)))
        threading.Thread(target=memory_monitor,daemon=True).start()
        cards=load(CARDS);thes=get_thesaurus()
        for r in records:
            if r.get('complete'):continue
            stopped();r['status']='running';r.setdefault('started',now());start=time.perf_counter()
            raw=load(r['source_record'])
            for w in r['windows']:process_window(r,w,cards,thes)
            process_facts(r,raw,thes)
            r.update(complete=True,finished=now(),wall_seconds=round(r.get('wall_seconds',0)+time.perf_counter()-start,3))
            r['status']='completed_with_errors' if any(c.get('error') for c in report.calls(r)) or any(w.get('extract_validation')=='invalid' or any(c['verdict']=='invalid' for c in w['candidate_checks']) for w in r['windows']) or any(w.get('validation')=='invalid' for w in r['fact_windows']) else 'completed'
            checkpoint(r,pdf=True);print('COMPLETED',r['number'],r['patent_id'],r['wall_seconds'],flush=True)
        status='completed';active='';checkpoint()
        overview=[('p',f'Завершено 2/2. Обновлено {now()}.'),('p','Результаты предварительные; экспертная точность не вычислена.')]
        for r in records:overview.extend([('h2',f"{r['number']}. {r['patent_id']}"),('p',r['title']),('p',f"Время запросов {sum(c.get('seconds',0) for c in report.calls(r)):.1f} с. Фактов {len(r['facts'])}."),('p','IDFE по фрагментам: '+str([w['accepted'] for w in r['windows']]))])
        report.atomic(OUT/'Итоговая_сводка.pdf',report.pdf_bytes('Итог прогона двух патентов',overview))
    except InterruptedError:status='stopped';active='';checkpoint()
    except Exception as exc:
        status='failed';fatal=repr(exc);checkpoint();traceback.print_exc();raise
    finally:
        monitor_stop.set()
        if proc and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=15)
            except subprocess.TimeoutExpired:proc.kill()
        if log:log.close()
        print('FINAL STATUS',status,flush=True)

if __name__=='__main__':main('--run' in sys.argv)

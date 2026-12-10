import json,os,time,uuid
from pathlib import Path
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.pending')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    for delay in [0,.1,.3,.7,1.5,3]:
        time.sleep(delay)
        try:os.replace(tmp,path);return
        except PermissionError:pass
    # Retain recoverable payload; summaries must not kill the experiment.
    if path.name in ['progress.json','memory.json']:
        print('WARNING saved pending snapshot',tmp,flush=True);return
    raise PermissionError('Результат сохранён в резервном файле '+str(tmp))


def save_text(path,text):
    path=Path(path);tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.pending')
    with tmp.open('w',encoding='utf-8') as f:
        f.write(text);f.flush();os.fsync(f.fileno())
    for delay in [0,.1,.3,.7,1.5,3]:
        time.sleep(delay)
        try:os.replace(tmp,path);return
        except PermissionError:pass
    print('WARNING report retained',tmp,flush=True)

def section_report(out,records):
    lines=['# Результаты по разделам','','IDFE требует экспертной проверки. Время включает повторные запросы этапа.','', '| № | Патент | Реферат | Описание или формула |','|---|---|---|---|']
    def cell(w):
        if not w:return 'Фрагмент отсутствует'
        m=w.get('matching_value') or {};timing={}
        for a in w.get('attempts',[]):
            k=a.get('stage','unknown');timing[k]=timing.get(k,0)+a.get('seconds',0)
        reason=m.get('reason') or w.get('extract_error') or w.get('error') or 'Причина не сохранена'
        return (str(w.get('extract_validation','не завершено'))+'; IDFE '+str(m.get('IDFE') or '—')+'; '+str(reason)+'; '+', '.join(f'{k}: {v:.1f} с' for k,v in timing.items())).replace('|','/').replace('\n',' ')
    for r in records:
        if r['number']>75:continue
        ws={w['field']:w for w in r.get('windows',[])}
        lines.append(f"| {r['number']} | {r['patent_id']} | {cell(ws.get('abstract'))} | {cell(ws.get('description') or ws.get('claims'))} |")
    save_text(out/'Отчёт_по_разделам_v02.md','\n'.join(lines))

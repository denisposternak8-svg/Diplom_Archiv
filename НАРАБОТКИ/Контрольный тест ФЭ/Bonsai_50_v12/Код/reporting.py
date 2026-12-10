from pathlib import Path
import json,os,time,uuid,html,statistics,collections
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT

OUT=Path(__file__).resolve().parents[1]
LABEL={'abstract':'Реферат','description':'Описание','claims':'Формула',
       'extract':'Извлечение механизма и фактов','candidate':'Проверка IDFE','facts':'Извлечение фактов',
       'input':'Входное воздействие','object':'Объект','output':'Выходное изменение','mechanism':'Причинная связь',
       'confirmed':'Подтверждено моделью','contradicted':'Противоречит тексту','not_stated':'Недостаточно сведений',
       'needs_review':'Нужна смысловая проверка','insufficient':'Механизм не раскрыт в выбранном фрагменте',
       'invalid':'Ответ не прошёл техническую проверку','pending':'Ожидание',
       'running':'В работе','completed':'Завершён','completed_with_errors':'Завершён с ошибками',
       'starting':'Загрузка модели','prepared':'Подготовлен','failed':'Ошибка выполнения','stopped':'Приостановлен'}
def now():
    import datetime
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).isoformat(timespec='seconds')
def dumps(x):return json.dumps(x,ensure_ascii=False,indent=2)
def atomic(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+str(time.time_ns())+'.'+uuid.uuid4().hex+'.pending')
    with tmp.open('wb') as f:
        f.write(data if isinstance(data,bytes) else data.encode('utf8'));f.flush();os.fsync(f.fileno())
    for delay in (0,.1,.3,.7):
        time.sleep(delay)
        try:os.replace(tmp,path);return str(path)
        except PermissionError:pass
    # A locked visible file must not interrupt model execution. Latest pending copy is recoverable.
    print('FILE LOCKED; newer copy preserved:',tmp,flush=True)
    return str(tmp)
def save(path,x):return atomic(path,dumps(x))
def load(path):
    path=Path(path)
    candidates=[p for p in [path,*path.parent.glob(path.name+'.*.pending')] if p.exists()]
    if not candidates:raise FileNotFoundError(path)
    def freshness(p):
        tail=p.name[len(path.name)+1:].split('.')[0]
        written=int(tail) if tail.isdigit() else p.stat().st_mtime_ns
        return max(p.stat().st_mtime_ns,written),p!=path
    return json.loads(max(candidates,key=freshness).read_text(encoding='utf8'))
def key(r):return f"{r['number']:03d}_{r['patent_id']}"
def calls(r):return [c for w in r.get('windows',[]) for c in w.get('attempts',[])]+r.get('fact_attempts',[])
def sec(c):return f"{c.get('seconds',0):.2f} с" if c.get('finished') else 'выполняется'
def answer(c):
    try:return c['response']['choices'][0]['message']['content']
    except (KeyError,IndexError,TypeError):return c.get('error','Ответ ещё не получен')
def e(x):return html.escape(str(x))
CSS='''body{font:16px/1.55 Segoe UI,Arial,sans-serif;max-width:1180px;margin:32px auto;padding:0 24px;color:#19343f;background:#f5f7f9}h1,h2,h3{line-height:1.25}h1{font-size:28px}h2{margin-top:32px}article,section{background:white;padding:20px;border:1px solid #d5dfe4;border-radius:8px;margin:16px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3f5;padding:14px;font:14px/1.6 Consolas,monospace}a{color:#006a79}table{border-collapse:collapse;width:100%;background:white}td,th{padding:9px;border:1px solid #cbd6dc;text-align:left;vertical-align:top}summary{cursor:pointer;font-weight:600}small{color:#536973}@media print{body{background:white;font-size:11pt;max-width:none;margin:0}details{display:block}pre{background:white;font-size:9pt}section,article{border:0;padding:0}a{color:black}}'''
def page(title,body,refresh=False):return '<!doctype html><html lang="ru"><meta charset="utf-8">'+('<meta http-equiv="refresh" content="20">' if refresh else '')+f'<title>{e(title)}</title><style>{CSS}</style><body>{body}</body></html>'

def pdf_bytes(title,blocks):
    if 'Ru' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('Ru','C:/Windows/Fonts/arial.ttf'))
        pdfmetrics.registerFont(TTFont('RuB','C:/Windows/Fonts/arialbd.ttf'))
    styles={k:ParagraphStyle(k,fontName='RuB' if k!='p' else 'Ru',fontSize=size,leading=lead,
             spaceBefore=before,spaceAfter=6,wordWrap='CJK',alignment=TA_LEFT) for k,size,lead,before in
            [('h1',16,21,0),('h2',13,17,14),('h3',11,15,10),('p',10,14,0)]}
    story=[]
    for kind,text in [('h1',title),*blocks]:
        # Split unbounded raw output into paragraph-sized units, preserving every character as visible text.
        for line in str(text).splitlines() or ['']:
            if not line:story.append(Spacer(1,5));continue
            for start in range(0,len(line),1600):story.append(Paragraph(e(line[start:start+1600]),styles[kind]))
    stream=BytesIO()
    doc=SimpleDocTemplate(stream,pagesize=(595.28,841.89),leftMargin=45,rightMargin=40,topMargin=45,bottomMargin=43)
    def footer(c,d):
        c.setFont('Ru',8);c.drawString(45,25,'Bonsai 2 9B - эксперимент v12');c.drawRightString(555,25,str(d.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return stream.getvalue()

def blocks(r):
    b=[('p',r['title']),('p',f"Обновлено: {now()}. Статус: {LABEL.get(r.get('status'),r.get('status'))}."),
       ('p',f"Патент: {r.get('url','')}. Это исследование выбранных фрагментов, а не доказанная оценка реализуемости."),
       ('p',f"Сумма времени запросов: {sum(c.get('seconds',0) for c in calls(r)):.2f} с. Полное время патента: {r.get('wall_seconds','ещё не завершён')} с."),
       ('p','Ответы приведены без смыслового исправления. Точная цитата и технически верный JSON не доказывают правильность IDFE. Баллы восьми критериев в этом опыте не вычисляются.')]
    for i,w in enumerate(r.get('windows',[]),1):
        b += [('h2',f"Фрагмент {i}: {LABEL.get(w['field'],w['field'])}"),
              ('p',f"Позиции [{w['start']}, {w['end']}), длина {len(w['text'])} символов из {w['field_length']}. {w['selection']}"),
              ('h3','Точный исходный текст, переданный на извлечение'),('p',w['text']),
              ('h3','Извлечённый механизм')]
        v=w.get('extraction') or {}
        for k in ('input','object','output','effect_name'):
            b.append(('p',LABEL.get(k,'Название эффекта')+': '+str(v.get(k) or 'не извлечено')))
        b += [('p','Техническая проверка: '+LABEL.get(w.get('extract_validation','pending'),w.get('extract_validation','pending'))),
              ('p','Причина / замечание: '+str(w.get('validation_error') or 'Технических ошибок не обнаружено; смысл требует проверки.' if 'extract_validation' in w else 'Ответ ещё не получен'))]
        if w.get('extraction_warnings'):b.append(('p','Замечания к связи: '+dumps(w['extraction_warnings'])))
        if w.get('causal_quote'):b.append(('p','Причинная фраза: '+w['causal_quote']))
        for rejected in w.get('rejected_facts',[]):b.append(('p','Отклонённый факт: '+dumps(rejected)))
        for q in v.get('evidence_spans',[]):b.append(('p',f"Цитата [{q['id']}] (координаты в фрагменте {q['start']}:{q['end']}): {q['text']}"))
        b.append(('p',f"Поиск кандидатов: {w.get('search_seconds',0):.3f} с. Передано модели кандидатов: {len(w.get('candidates',[]))}. Поисковый балл не является вероятностью."))
        b.append(('h3','Предварительный отбор карточек программой'))
        b.append(('p','Это ограниченная проверка признаков, а не доказательство отсутствия эффекта. Сохранены причины недопуска; пропуск кандидата может быть ошибкой поиска или словаря.'))
        for gate in w.get('prefilter',[]):
            if gate.get('dispatch_note'):b.append(('p','IDFE '+gate['IDFE']+': '+gate['dispatch_note']))
            if gate.get('warnings'):b.append(('p','IDFE '+gate['IDFE']+' — неоднозначность: '+'; '.join(gate['warnings'])+'; снижение поискового балла '+str(gate.get('ranking_penalty',0))))
            b.append(('p',f"IDFE {gate['IDFE']} {gate['name']}: "+('достаточно опоры для дальнейшей проверки' if gate['eligible'] else '; '.join(gate['reasons']))))
        for c in w.get('candidates',[]):
            check=next((x for x in w.get('candidate_checks',[]) if x['IDFE']==c['IDFE']),{})
            b += [('h3',f"IDFE {c['IDFE']}: {c['name']}"),
                  ('p',f"Карточка: вход - {c['textInp']}; объект - {c['textObj']}; выход - {c['textOut']}"),
                  ('p',f"Поисковый балл: {c.get('retrieval_score')}. Итог проверки: {check.get('verdict','ожидание')}. {check.get('error','')}")]
            if check.get('reason'):b.append(('p','Решение модели: '+check['reason']))
            if check.get('distinctive_feature'):b.append(('p','Отличительный признак: '+check['distinctive_feature']))
            for role,quotes in check.get('evidence',{}).items():
                for q in quotes:b.append(('p',role+': '+q))
            for k,part in check.get('value',{}).items():
                b.append(('p',f"{LABEL[k]}: {LABEL.get(part['status'],part['status'])}. Предложения {part['sentence_ids']}."))
                for q in check.get('evidence',{}).get(k,[]):b.append(('p','Подтверждающий текст: '+q))
        b += [('p','Предварительно поддержанные IDFE: '+str(w.get('accepted','ещё не определены'))),
              ('p','Результат выбора: '+str(w.get('matching_reason','ожидание'))),
              ('h3','Сопоставление с предыдущим прогоном'),('p',dumps(w.get('baseline',{})))]
    b.append(('h2','Условия, материалы и свидетельства применения'))
    b.append(('p','Факты извлекаются вместе с механизмом из двух выбранных фрагментов. Другие части документа в этом прогоне не анализируются. Связь факта с IDFE и роль режима требуют проверки.'))
    b.append(('p','Компактный ответ сохраняет категорию, объект, параметр, значение, единицу и номера предложений. Назначение режима, контекст и связь с механизмом остаются неопределёнными до проверки. Связь с критерием вычисляется по категории.'))
    b.append(('p','Покрытие: '+dumps(r.get('facts_coverage',{}))))
    for i,f in enumerate(r.get('facts',[]),1):
        b += [('h3',f"Факт {i}: {f['category']}"),('p',dumps(f))]
    if not r.get('facts'):b.append(('p','Факты пока не извлечены или отсутствуют в обработанных окнах. Это не нулевые значения критериев.'))
    b.append(('h2','Каждый вызов модели: время и ответ без исправления'))
    for c in calls(r):
        b += [('h3',f"{c['call_id']}. {LABEL.get(c['stage'],c['stage'])}; {sec(c)}"),
              ('p',f"Начало: {c['started']}. Конец: {c.get('finished','ожидание')}. Ошибка: {c.get('error','нет')}."),
              ('p','Токены и серверное время: '+dumps({'usage':c.get('response',{}).get('usage'), 'timings':c.get('response',{}).get('timings')})),
              ('h3','Ответ модели'),('p',answer(c))]
        if c['stage']=='facts':b += [('h3','Точный текст дополнительного окна'),('p',c.get('window',{}).get('text',''))]
        if c['stage']=='candidate':b += [('h3','Пронумерованный контекст проверки'),('p',c.get('context',''))]
    b += [('h2','Лист ручной проверки'),('p','1. Подтверждаются ли вход, объект и выход исходным текстом? 2. Сохранено ли направление преобразования? 3. Совпадают ли отличительные условия карточки? 4. Это заявленное применение, аналог или нежелательное явление? 5. Числа и единицы дословны, режим указан верно? 6. Отказ обоснован или нужный механизм пропущен?'),
          ('p','Решение проверяющего, правильный IDFE, цитата, тип ошибки, комментарий: ______________________________')]
    return b

def patent_report(r,pdf=False):
    stem=key(r);body=f'<p><a href="../../Открыть_отчёт.html">К общему отчёту</a> | <a href="{stem}.pdf">PDF отчёта</a> | <a href="../../Тексты_патентов/{stem}.pdf">PDF текста патента</a></p><h1>{e(stem)}</h1>'
    for kind,text in blocks(r):body+=f'<{kind if kind!="p" else "p"}>{e(text).replace(chr(10),"<br>")}</{kind if kind!="p" else "p"}>'
    body+='<h2>Полный протокол запросов и ответов</h2><p>Здесь видны все инструкции, терминологические подсказки, контекст и параметры каждого фактического запроса.</p>'
    for c in calls(r):body+=f'<details><summary>{e(c["call_id"])}: {e(LABEL.get(c["stage"],c["stage"]))}, {e(sec(c))}</summary><pre>{e(dumps(c))}</pre></details>'
    atomic(OUT/'Карточки'/stem/(stem+'.html'),page(stem,body))
    atomic(OUT/'Карточки'/stem/(stem+'.md'),'\n\n'.join(('#'*(int(k[1]) if k.startswith('h') else 0)+' '+t).strip() for k,t in blocks(r)))
    if pdf:
        try:atomic(OUT/'Карточки'/stem/(stem+'.pdf'),pdf_bytes(stem,blocks(r)))
        except Exception as exc:print('PDF warning',stem,repr(exc),flush=True)

def source_pdf(item,raw):
    stem=key(item);path=OUT/'Тексты_патентов'/(stem+'.pdf')
    if path.exists():return
    b=[('p',item['title']),('p','Текстовая копия из сохранённых данных. Это не оригинальный издательский PDF патента.'),
       ('p',item['url']),('p','Источник: '+item['source_record']),('p','SHA-256: '+item['source_sha256'])]
    for field in ('abstract','description','claims'):b += [('h2',LABEL[field]),('p',raw.get(field) or 'Раздел отсутствует')]
    atomic(path,pdf_bytes(item['patent_id'],b))

def summary(progress,records,manifest):
    cs=[c for r in records for c in calls(r) if c.get('finished')]
    counts=collections.Counter(w.get('extract_validation','pending') for r in records for w in r.get('windows',[]))
    b=f'<h1>Тест Bonsai 2 9B: 50 патентов</h1><p>Обновлено: {e(progress["updated"])}. Статус: <b>{e(LABEL.get(progress["status"],progress["status"]))}</b>. Завершено <b>{progress["completed_patents"]}/50</b>.</p><p>Сейчас: {e(progress.get("active") or "—")}.</p><p>Сохранено вызовов: {len(cs)}. Сумма времени запросов: {sum(c.get("seconds",0) for c in cs)/60:.1f} мин. Проверки извлечения: {e(dumps(dict(counts)))}.</p>'
    b+='<p>Страница обновляется каждые 20 секунд. Ответы предварительные; экспертная точность и баллы критериев не вычисляются. В каждом патенте два исходных фрагмента для механизма и факты из тех же фрагментов одним запросом.</p>'
    b+='<h2>Время этапов</h2><table><tr><th>Этап</th><th>Вызовов</th><th>Среднее / медиана / максимум, с</th></tr>'
    for stage in ('extract','candidate','facts'):
        ts=[c['seconds'] for c in cs if c['stage']==stage]
        if ts:b+=f'<tr><td>{LABEL[stage]}</td><td>{len(ts)}</td><td>{statistics.mean(ts):.1f} / {statistics.median(ts):.1f} / {max(ts):.1f}</td></tr>'
    b+='</table><h2>Результаты по патентам</h2><table><tr><th>№ / патент</th><th>Реферат</th><th>Описание</th><th>Факты / время</th><th>Файлы</th></tr>'
    lines=['# Тест Bonsai 2 9B на 50 патентовх v12','',f"Обновлено {progress['updated']}. {progress['status']}. Завершено {progress['completed_patents']}/50.",'',f"Сейчас: {progress.get('active')}",'','| № | Патент | Реферат | Описание | Время запросов, с |','|---|---|---|---|---|']
    for item in manifest:
        r=next((x for x in records if x['number']==item['number']),item);stem=key(item)
        def cell(field):
            w=next((w for w in r.get('windows',[]) if w['field']==field),{})
            x=w.get('extraction') or {}
            return (f"{LABEL.get(w.get('extract_validation','pending'),w.get('extract_validation','pending'))}; "+' → '.join(str(x.get(k) or '—') for k in ('input','object','output'))+f"; IDFE {w.get('accepted','ожидание')}; {w.get('matching_reason','')}; запросы {sum(c.get('seconds',0) for c in w.get('attempts',[])):.1f} с")
        a,d=cell('abstract'),cell('description');total=sum(c.get('seconds',0) for c in calls(r))
        b+=f'<tr><td>{item["number"]}. {e(item["patent_id"])}<br>{e(item["title"])}<br>{e(LABEL.get(r.get("status","pending"),r.get("status","pending")))}</td><td>{e(a)}</td><td>{e(d)}</td><td>{len(r.get("facts",[]))} фактов<br>{total:.1f} с</td><td><a href="Карточки/{stem}/{stem}.html">Подробно</a><br><a href="Карточки/{stem}/{stem}.pdf">PDF отчёта</a><br><a href="Тексты_патентов/{stem}.pdf">PDF текста</a><br><a href="Результаты/{stem}.json">JSON</a></td></tr>'
        lines.append(f'| {item["number"]} | {item["patent_id"]} | {a} | {d} | {total:.1f} |')
    b+='</table><h2>Что проверять</h2><p>Предложенные IDFE - решения модели, а не подтверждённые ответы. Несколько поддержанных карточек означают неоднозначность. Отсутствие ответа не означает физическую невозможность эффекта. PDF текста создан из локальной текстовой копии; ссылка на публикацию указана внутри.</p>'
    if progress.get('fatal'):b+='<pre>'+e(progress['fatal'])+'</pre>'
    atomic(OUT/'Открыть_отчёт.html',page('Прогон 50 патентов',b,refresh=progress['status'] in ('running','starting')))
    atomic(OUT/'Отчёт.md','\n'.join(lines))
    atomic(OUT/'Отчёт_по_разделам_v12.md','\n'.join(lines))

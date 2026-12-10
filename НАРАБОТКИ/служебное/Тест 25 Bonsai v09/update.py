from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CODE=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_25_v09/Код'
p=CODE/'run.py';s=p.read_text(encoding='utf8')
s=s.replace('import numbered,facts,retrieval','import numbered,facts,retrieval,unified,strict_match')
a=s.index("PART={'type'");b=s.index('records=[];',a);s=s[:a]+s[b:]
a=s.index('def process_window(');b=s.index('def initialize():',a)
s=s[:a]+'''def process_window(r,w,cards,thes):
    if w.get('complete'):return
    if 'extract_validation' not in w:
        payload=body(unified.PROMPT,dict(terminology_hints=thes.hints(w['text']),
                     patent_sentences=numbered.labelled_text(w['text'])),unified.SCHEMA,'mechanism_and_facts',1000)
        c=next((c for c in w['attempts'] if c['stage']=='extract' and c.get('finished')),None)
        if c is None:c=invoke(r,w['attempts'],'extract',payload,field=w['field'])
        try:
            w.update(unified.parse(parsed(c),w))
            for f in w['facts']:f['call_id']=c['call_id'];f['mechanism_association']='needs_review'
            w['evidence_source_spans']=[dict(q,field=w['field'],start=w['start']+q['start'],end=w['start']+q['end']) for q in w['extraction']['evidence_spans']]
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

''' + s[b:]
s=s.replace("version='standalone-thesaurus-facts-v08'","version='unified-evidence-gated-v09'")
s=s.replace('candidates_per_fragment=12,mechanism_fragments_per_patent=2,fact_windows_per_patent=6','candidates_per_fragment=3,mechanism_fragments_per_patent=2,fact_windows_per_patent=0')
s=s.replace("fact_policy='once per patent, union of both extracted mechanism objects; association needs review'","fact_policy='unified with mechanism, up to six facts per selected fragment; no additional windows'")
s=s.replace("note='Same 50 mechanism windows as v04. New terminology and fact stages. No independent gold labels and no training.'","note='Same 50 windows as v04/v08. Mechanism+facts in one response; program evidence gate; at most one match call per window. Context outside these windows is not analysed. No independent gold labels, no training.'")
p.write_text(s,encoding='utf8')
p=CODE/'reporting.py';s=p.read_text(encoding='utf8')
s=s.replace("'extract':'Извлечение механизма'","'extract':'Извлечение механизма и фактов'")
s=s.replace('v08','v09').replace('до шести дополнительных окон для фактов','факты из тех же фрагментов одним запросом')
s=s.replace('Дополнительные окна отбираются по всему документу отдельно от двух фрагментов механизма. Факты не считаются автоматически относящимися ко всем IDFE; связь и роль режима требуют проверки.',
            'Факты извлекаются вместе с механизмом из двух выбранных фрагментов. Другие части документа в этом прогоне не анализируются. Связь факта с IDFE и роль режима требуют проверки.')
needle="        for c in w.get('candidates',[]):"
addition="""        b.append(('h3','Предварительный отбор карточек программой'))
        b.append(('p','Это ограниченная проверка признаков, а не доказательство отсутствия эффекта. Сохранены причины недопуска; пропуск кандидата может быть ошибкой поиска или словаря.'))
        for gate in w.get('prefilter',[]):
            b.append(('p',f"IDFE {gate['IDFE']} {gate['name']}: "+('достаточно опоры для дальнейшей проверки' if gate['eligible'] else '; '.join(gate['reasons']))))
"""
s=s.replace(needle,addition+needle)
s=s.replace("            for k,part in check.get('value',{}).items():", "            if check.get('reason'):b.append(('p','Решение модели: '+check['reason']))\n            if check.get('distinctive_feature'):b.append(('p','Отличительный признак: '+check['distinctive_feature']))\n            for role,quotes in check.get('evidence',{}).items():\n                for q in quotes:b.append(('p',role+': '+q))\n            for k,part in check.get('value',{}).items():")
s=s.replace("('p',f\"Поиск кандидатов: {w.get('search_seconds',0):.3f} с. Всего кандидатов: {len(w.get('candidates',[]))}. Поисковый балл не является вероятностью.\")",
            "('p',f\"Поиск кандидатов: {w.get('search_seconds',0):.3f} с. Передано модели кандидатов: {len(w.get('candidates',[]))}. Поисковый балл не является вероятностью.\")")
p.write_text(s,encoding='utf8')
print('Updated unified pipeline and reporting v09')

import json,statistics,collections
from pathlib import Path
from reliable_io import save_text
def build(out,progress=None):
    rows=[json.loads(p.read_text(encoding='utf-8')) for p in sorted((out/'Результаты').glob('*.json'))]
    progress=progress or json.loads((out/'progress.json').read_text(encoding='utf-8'))
    done=[r for r in rows if r.get('complete')]
    calls=[a for r in rows for w in r['windows'] for a in w.get('attempts',[]) if 'seconds' in a]
    lines=['# Подробный отчёт прогона v04','',f'Статус: {progress["status"]}. Завершено {len(done)}/25. Обновлено {progress["updated"]}.','',
      'Это технический отчёт. Предложенный IDFE и точная цитата не доказывают правильность физического соответствия. Экспертной разметки нет; точность и полнота не вычисляются.','',
      '## Время','', '| Этап | Запросов | Среднее, с | Медиана, с | Максимум, с |','|---|---|---|---|---|']
    for stage in ['extract','match']:
        ts=[a['seconds'] for a in calls if a['stage']==stage]
        if ts:lines.append(f'| {stage} | {len(ts)} | {statistics.mean(ts):.1f} | {statistics.median(ts):.1f} | {max(ts):.1f} |')
    errors=collections.Counter();checks=collections.Counter()
    for r in rows:
        for w in r['windows']:
            checks[w.get('extract_validation','pending')]+=1
            for key in ['validation_error','matching_error','runtime_error']:
                if w.get(key):errors[key+': '+w[key]]+=1
    lines+=['','## Проверки и ошибки','',json.dumps(dict(checks),ensure_ascii=False),'',json.dumps(dict(errors),ensure_ascii=False,indent=2),'',
       '## Разбор документов разработки','', 'Контрольные 76–100 не раскрываются для настройки. Ниже ответы модели без исправления; смысловые ошибки требуют ручного разбора.','']
    for r in rows:
        if r['number']>75:continue
        lines += [f'### {r["number"]}. {r["patent_id"]} — {r["title"]}','']
        total=sum(a.get('seconds',0) for w in r['windows'] for a in w.get('attempts',[]))
        lines.append(f'Сумма времени запросов по патенту {total:.1f} с.')
        for w in r['windows']:
            for a in w.get('attempts',[]):
                lines.append(f"{w['field']} · {a['stage']} · {a.get('seconds','ожидание')} с")
            for key in ('matching_error','validation_error','runtime_error'):
                if w.get(key):lines.append(str(w[key]))
            v=w.get('extraction',{});m=w.get('matching_value',{})
            lines += [f'**{w["field"]}**: {v.get("input")} → {v.get("object")} → {v.get("output")}.','',
               f'IDFE: {m.get("IDFE")}; совпадение по модели: {m.get("match")}; контекст: {m.get("context")}.',
               'Обоснование: '+str(m.get('reason','ответ ещё не получен')),'']
            for q in v.get('evidence_spans',[]):lines+=['> '+q['text'].replace('\n','\n> '),'']
            lines+=['Переданные кандидаты: '+', '.join(c['IDFE'] for c in w.get('presented_candidates',[])),
               'Проверить вручную: подтверждение входа, объекта, выхода; направление; обязательные условия карточки; аналог или заявленное решение.','']
    lines+=['## Сравнение с v03','', 'Сравниваются только одинаковые завершённые документы, не весь прерванный запуск. Изменён поиск кандидатов, исходные фрагменты одинаковы.','']
    old=out.with_name('Bonsai_100_v03')/'Результаты'
    pairs=[]
    for r in done:
        p=old/f'{r["number"]:03d}_{r["patent_id"]}.json'
        if p.exists():
            prev=json.loads(p.read_text(encoding='utf-8'))
            if prev.get('complete'):
                duration=lambda x:sum(a.get('seconds',0) for w in x['windows'] for a in w.get('attempts',[]))
                pairs.append((duration(prev),duration(r)))
    if pairs:lines +=[f'Общих завершённых документов: {len(pairs)}. Среднее v03: {statistics.mean(a for a,b in pairs):.1f} с; v04: {statistics.mean(b for a,b in pairs):.1f} с. Это сравнение времени, не доказательство улучшения точности.','']
    lines+=['## Следующие действия','', 'Проверить предложенные соответствия человеком; разнести ошибки извлечения, поиска и выбора. Отдельно проверить отказы. Дообучение возможно только на исправленных примерах разработки; контрольную часть исключить. Повторяющиеся промахи должны стать проверками следующей версии.']
    save_text(out/'Подробный итог.md','\n'.join(lines))
if __name__=='__main__':
    import sys
    build(Path(sys.argv[1]))

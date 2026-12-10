from pathlib import Path
import json
from collections import Counter

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_2_v12'
OLD=OUT.with_name('Bonsai_50_v11')

def load(path):
    return json.loads(path.read_text(encoding='utf8'))

def calls(record):
    return [call for window in record['windows'] for call in window['attempts']]

def stats(records):
    windows=[w for r in records for w in r['windows']]
    stages=calls_list=[c for r in records for c in calls(r)]
    return dict(patents=len(records),windows=len(windows),calls=len(stages),
                seconds=sum(c.get('seconds',0) for c in stages),
                extraction_seconds=sum(c.get('seconds',0) for c in stages if c['stage']=='extract'),
                match_seconds=sum(c.get('seconds',0) for c in stages if c['stage']=='candidate'),
                generated_tokens=sum(c.get('response',{}).get('usage',{}).get('completion_tokens',0) for c in stages),
                facts=sum(len(r.get('facts',[])) for r in records),
                extraction_status=dict(Counter(w.get('extract_validation') for w in windows)),
                accepted=[dict(patent=r['patent_id'],field=w['field'],IDFE=w['accepted']) for r in records for w in r['windows'] if w.get('accepted')])

manifest=load(OUT/'manifest.json')
new=[load(OUT/'Результаты'/f"{m['number']:03d}_{m['patent_id']}.json") for m in manifest]
old=[load(OLD/'Результаты'/f"{m['number']:03d}_{m['patent_id']}.json") for m in manifest]
result=dict(status=load(OUT/'progress.json')['status'],baseline=stats(old),updated=stats(new),pairs=[])
for before,after in zip(old,new):
    for previous,current in zip(before['windows'],after['windows']):
        assert previous['text']==current['text']
        result['pairs'].append(dict(patent_id=after['patent_id'],field=current['field'],
            old_extraction=previous.get('extraction'),new_extraction=current.get('extraction'),
            old_status=previous.get('extract_validation'),new_status=current.get('extract_validation'),
            new_warnings=current.get('extraction_warnings'),new_accepted=current.get('accepted'),
            new_reason=current.get('matching_reason'),
            old_facts=previous.get('facts'),new_facts=current.get('facts'),
            extraction_seconds_old=sum(c.get('seconds',0) for c in previous['attempts'] if c['stage']=='extract'),
            extraction_seconds_new=sum(c.get('seconds',0) for c in current['attempts'] if c['stage']=='extract')))
(OUT/'Сравнение_с_v11.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
lines=['Изменения извлечения v12 и сравнение с v11','',
 'Объединённое извлечение и до одного сопоставления на фрагмент. Модель, настройки и четыре исходных фрагмента одинаковы.',
 'Примеров из проверяемых патентов в новый запрос не добавлено. Три примера запроса искусственные.',
 'Отдельное поле causal_quote убрано. Цитаты восстановлены по evidence_ids с проверкой исходных координат.',
 'Факт содержит шесть обязательных полей. Связь с критерием вычислена по категории, режим и принадлежность механизму ожидают проверки.',
 'Неоднозначность движения/деформации и отсутствие лексической опоры снижают поисковый балл. Явные противоречия и обязательные признаки продолжают проверяться.',
 'Проверка проведена на двух документах разработки. Получение корректного формата не устанавливает физическую правильность.', '',
 'Прежняя конфигурация на тех же документах',json.dumps(result['baseline'],ensure_ascii=False,indent=2),
 'Новая конфигурация',json.dumps(result['updated'],ensure_ascii=False,indent=2)]
for pair in result['pairs']:
    lines += ['',pair['patent_id']+' '+pair['field'],
              'Извлечение прежде '+str(pair['old_status'])+', теперь '+str(pair['new_status']),
              'Время извлечения, с: '+str(pair['extraction_seconds_old'])+' → '+str(pair['extraction_seconds_new']),
              'Тройка '+json.dumps(pair['new_extraction'],ensure_ascii=False),
              'Результат сопоставления '+str(pair['new_accepted'])+' '+str(pair['new_reason'])]
(OUT/'Изменения_и_сравнение_v12.txt').write_text('\n'.join(lines),encoding='utf8')
print(json.dumps({key:result[key] for key in ('status','baseline','updated')},ensure_ascii=False,indent=2))

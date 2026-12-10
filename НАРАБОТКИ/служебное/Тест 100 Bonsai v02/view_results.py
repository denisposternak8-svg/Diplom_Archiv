"""Read-only viewer of the running experiment; never changes prompts or results."""
from pathlib import Path
import json,time,datetime,os
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_100_v02'
VIEW=OUT/'Просмотр';VIEW.mkdir(exist_ok=True)
FIELDS={'abstract':'Реферат','description':'Описание работы','claims':'Формула изобретения'}
CONTEXT={'application':'заявленное решение','prior_art':'известный аналог','unwanted':'нежелательное явление','prevention':'предотвращение явления','general':'общее пояснение','unclear':'неясный контекст'}
cards={str(c['IDFE']):c for c in json.loads((OUT/'cards_snapshot.json').read_text(encoding='utf-8'))}
def write(path,text):
    if path.exists() and path.read_text(encoding='utf-8')==text:return
    tmp=path.with_suffix('.tmp');tmp.write_text(text,encoding='utf-8');os.replace(tmp,path)
def link(path):return '<'+path.resolve().as_posix()+'>'
def render():
    progress=json.loads((OUT/'progress.json').read_text(encoding='utf-8'))
    index=['# Что извлекла Bonsai из патентов','',f'Прогон v02. Обновление данных: {progress["updated"]}.',
           f'Завершено: **{progress["completed_patents"]}/100**. Статус: **{progress["status"]}**.','',
           'Открой патент ниже: внутри отдельно показаны вход, объект, выход, название, выбранное моделью, исходные цитаты и предложенный IDFE. Это ответы модели, а не исправленный вручную эталон. Даже дословная цитата может не подтверждать все признаки.','',
           'Просмотр обновляется по мере сохранения ответов. Для обновления переоткрой файл. Патенты 76–100 зарезервированы для контроля и не включаются в этот просмотр для настройки.','']
    for path in sorted((OUT/'Результаты').glob('*.json')):
        r=json.loads(path.read_text(encoding='utf-8'))
        if r['number']>75:continue
        target=VIEW/(path.stem+'.md')
        index.append(f'- [{r["number"]:03d} · {r["patent_id"]} · {r["title"]}]({link(target)}) — '+('обработка завершена' if r.get('complete') else 'обрабатывается'))
        lines=[f'# {r["patent_id"]} — что извлекла модель','',r['title'],'',
               f'[Все патенты]({link(OUT/"Извлечения.md")}) · [Исходный ответ и настройки]({link(path)})','',
               '**Не проверенный человеком результат.** Ниже сохранены формулировки модели. IDFE — её предложение, а не подтверждение соответствия.','']
        for w in r.get('windows',[]):
            lines += [f'## {FIELDS.get(w["field"],w["field"])}','',f'Исследован фрагмент: символы {w["start"]}–{w["end"]} исходного раздела.','']
            v=w.get('extraction')
            if v:
                for key,label in [('input','Входное воздействие'),('object','Объект'),('output','Выходное воздействие'),('effect_name','Название, указанное моделью')]:
                    lines.append(f'- **{label}:** '+(v.get(key) or 'не указано'))
                lines+=['','**Исходные цитаты, выбранные моделью:**','']
                for s in v.get('evidence_spans',[]):
                    lines += [f'Предложение/фрагмент № {s["id"]}; символы {w["start"]+s["start"]}–{w["start"]+s["end"]} исходного раздела.','',
                              '\n'.join('> '+line for line in s['text'].splitlines()),'']
                if not v.get('evidence_spans'):lines+=['Цитаты отсутствуют.','']
            else:lines+=['Ответ извлечения пока не сохранён либо не удалось разобрать его структуру.','']
            if w.get('validation_error'):lines+=['**Ошибка проверки:** '+w['validation_error'],'']
            match=w.get('matching_value')
            if match:
                id=match.get('IDFE');c=cards.get(str(id),{})
                lines+=['**Предложенный IDFE:** '+(str(id)+' — '+c.get('name','') if id else 'модель не нашла соответствия')+'.','',
                        '**Оценка совпадения самой моделью:** '+match.get('match','не указана')+'.','',
                        '**Контекст по мнению модели:** '+CONTEXT.get(match.get('context'),str(match.get('context')))+'.','',
                        '**Обоснование модели, без исправлений:**','',match.get('reason',''),'']
                if c:
                    lines+=['**Выбранная карточка справочника — для сравнения:**','',
                            '- Вход: '+c['textInp'],'- Объект: '+c['textObj'],'- Выход: '+c['textOut'],'']
            elif w.get('matching_validation')=='skipped':lines+=['Сопоставление со справочником пропущено: недостаточно сведений либо извлечение не прошло проверку.','']
            else:lines+=['Сопоставление с FEText ещё выполняется либо не завершилось.','']
            if w.get('matching_error'):lines+=['Ошибка сопоставления: '+w['matching_error'],'']
            if w.get('runtime_error'):lines+=['Ошибка выполнения: '+w['runtime_error'],'']
            elapsed=sum(a.get('seconds',0) for a in w.get('attempts',[]))
            lines += [f'Сохранённое время завершённых запросов этого фрагмента: {elapsed:.1f} с.','']
        write(target,'\n'.join(lines)+'\n')
    write(OUT/'Извлечения.md','\n'.join(index)+'\n')
    return progress['status']
if __name__=='__main__':
    import sys
    once='--once' in sys.argv
    while True:
        try:
            status=render()
            if once or status in ['completed','stopped','failed','incomplete_resume_needed']:break
        except (FileNotFoundError,json.JSONDecodeError,PermissionError):
            if once:raise
        time.sleep(5)

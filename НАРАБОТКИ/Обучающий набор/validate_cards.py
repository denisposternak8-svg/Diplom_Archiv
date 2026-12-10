"""Validate normalized reviewed JSON cards; human Markdown remains the input workflow."""
import json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def validate(rows,ids):
    issues=[];seen={}
    for n,r in enumerate(rows,1):
        for k in ['patent_id','text','decision','reviewer','date']:
            if not isinstance(r.get(k),str) or not r[k].strip():issues.append(f'{n}: отсутствует {k}')
        text=r.get('text','');key=hashlib.sha256(' '.join(text.lower().split()).encode()).hexdigest()
        if key in seen:issues.append(f'{n}: повтор текста карточки {seen[key]}')
        seen[key]=n
        if r.get('IDFE') is not None and str(r['IDFE']) not in ids:issues.append(f'{n}: неизвестный IDFE')
        if r.get('decision') not in ['described','insufficient','disputed']:issues.append(f'{n}: неизвестное решение')
        if r.get('decision')=='described':
            for k in ['input','object','output']:
                if not r.get(k):issues.append(f'{n}: не заполнено {k}')
            if not r.get('quotes'):issues.append(f'{n}: нет цитат')
        for q in r.get('quotes',[]):
            if not isinstance(q,str) or not q or q not in text:issues.append(f'{n}: недословная/пустая цитата')
        if r.get('decision')=='insufficient' and r.get('IDFE') is not None:issues.append(f'{n}: IDFE при недостатке данных требует пересмотра')
    return issues
if __name__=='__main__':
    ids={c['IDFE'] for c in json.loads((ROOT/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json').read_text(encoding='utf-8'))}
    rows=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    print(json.dumps({'issues':validate(rows,ids),'note':'Проверка формата не подтверждает физическую правильность. Markdown предварительно преобразует ассистент.'},ensure_ascii=False,indent=2))

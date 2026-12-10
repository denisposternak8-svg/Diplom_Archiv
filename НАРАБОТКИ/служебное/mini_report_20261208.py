import json, pathlib, collections, statistics
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=pathlib.Path.cwd()
work=root/'НАРАБОТКИ'; base=work/'Экспертный тест RAG_v20'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
plan=load(base/'План.json')
cat=load(root/'БД/Единая база/Единый справочник ФЭ_v05.json')['effects']
mapping={(s['record_key'].partition(':')[0],str(s['number'])):r['id'] for r in cat for s in r['sources'] if s['source'].startswith('Эксперт/')}
names={r['id']:r['search_name'] for r in cat}
records=[]
for i,r in enumerate(plan,1):
    expected=[(str(e['number']),e['name'],mapping.get((r['patent'],str(e['number'])))) for e in r['expert']]
    assert all(x[2] for x in expected)
    d=load(base/(r['patent']+'.json')) if i<=50 else None
    found={result['proposed_id']:result['item']['name'] for result in (d or {}).get('results',[]) if result.get('proposed_id')}
    ids={e[2] for e in expected}
    candidates=set(json.loads(d['request']['messages'][-1]['content'])['cards']) if d else set()
    records.append((i,r,expected,d,found,ids,candidates))
first=records[:50]; gold=sum(len(x[5]) for x in first); hit=sum(len(x[5]&x[4].keys()) for x in first); found=sum(len(x[4]) for x in first); retrieved=sum(len(x[5]&x[6]) for x in first); seconds=sum(x[3]['total_seconds'] for x in first)
errors=sum(bool(x[3].get('error')) for x in first); all_hit=sum(bool(x[5]) and x[5]<=x[4].keys() for x in first); partial=sum(bool(x[5]&x[4].keys()) and not x[5]<=x[4].keys() for x in first); zero=sum(bool(x[5]) and not x[5]&x[4].keys() for x in first); controls=sum(not x[5] for x in first)
def pct(a,b): return f'{100*a/b:.1f}'.replace('.',',')+' %' if b else '—'
def duration(s):
    s=round(s); return f'{s//3600} ч {(s%3600)//60:02d} мин {s%60:02d} с' if s>=3600 else f'{s//60} мин {s%60:02d} с'
def setup(land=False):
    doc=Document(); sec=doc.sections[0]; sec.page_width=Cm(29.7 if land else 21);sec.page_height=Cm(21 if land else 29.7)
    if land: sec.orientation=WD_ORIENT.LANDSCAPE
    sec.left_margin=sec.right_margin=Cm(1.4 if land else 2);sec.top_margin=sec.bottom_margin=Cm(1.5 if land else 2)
    for style in ['Normal','Title','Heading 1','Heading 2','List Bullet']:
        s=doc.styles[style];s.font.name='Times New Roman';s.font.size=Pt(12 if style=='Normal' else 18 if style=='Title' else 15 if style=='Heading 1' else 13);s.font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
        s.paragraph_format.space_after=Pt(6);s.paragraph_format.line_spacing=1.1
    return doc
def table(doc,headers,widths,rows,size=11):
    t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for j,w in enumerate(widths):t.columns[j].width=Cm(w)
    for row_i,vals in enumerate([headers]+rows):
        row=t.rows[0] if row_i==0 else t.add_row()
        trpr=row._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
        if row_i==0:trpr.append(OxmlElement('w:tblHeader'))
        for j,value in enumerate(vals):
            c=row.cells[j];c.width=Cm(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            c.text=str(value)
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.0
                for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(size);r.bold=row_i==0
            if row_i==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E5E7EB');c._tc.get_or_add_tcPr().append(sh)
    return t
doc=setup();doc.add_paragraph('Краткий отчёт о проделанной работе',style='Title');doc.add_paragraph('4–8 декабря 2026 г.')
doc.add_paragraph('После встречи с научным руководителем сосредоточился на извлечении физических эффектов из описаний патентов и сопоставлении результатов с экспертной разметкой.')
doc.add_paragraph('Развернул исходную RAG-систему А. В. Андрияновой с локальной моделью Bonsai 2 9B и проверил её на экспертных примерах и авторском наборе из 40 текстов. На авторском наборе 32 ответа из 40 прошли проверку структуры, в восьми отсутствовало входное воздействие. Это не оценка точности распознавания эффектов.')
doc.add_paragraph('Затем последовательно изменял промты, способ отбора фрагментов, поиск карточек и проверку ответов. Подготовил 20 версий экспериментального стенда (v01–v20), из них 16 с новыми модельными прогонами и 4 с повторной обработкой ответов. Перешёл от обязательной схемы «вход — объект — выход» к извлечению названия эффекта, его роли и подтверждающих предложений. Объединил справочники в единый каталог из 1496 карточек; устранил дубли, добавил синонимы и проверку согласованности названия с ID.')
doc.add_paragraph('Текущая версия v20: первые 50 патентов',style='Heading 1')
table(doc,['Показатель','Результат'],[11.2,5.8],[
('Обработано документов','50 из 69'),('Экспертные эффекты',gold),('Совпадения по единому ID',f'{hit} из {gold} ({pct(hit,gold)})'),('Совпадения среди находок',f'{hit} из {found} ({pct(hit,found)})'),('Нужные карточки в кандидатах RAG',f'{retrieved} из {gold} ({pct(retrieved,gold)})'),('Не совпали с разметкой',found-hit),('Ошибки выполнения',errors),('Среднее время / суммарное время',f'{duration(seconds/50)} / {duration(seconds)}')],10.5)
doc.add_paragraph(f'Все экспертные эффекты найдены в {all_hit} патентах, часть — в {partial}, совпадений нет в {zero}. Из карточек, попавших в кандидаты, найдено {hit} из {retrieved} ({pct(hit,retrieved)}).')
doc.add_paragraph(f'На первых 10 патентах v20 найдено 10 из 13 экспертных эффектов, v19 — 6 из 13. Сравнение предварительное: одновременно изменены поиск и состав каталога. Названия с текстовой опорой ещё требуют смысловой проверки, а дополнительные находки не обязательно ошибочны.')
doc.add_paragraph('Следующий шаг — повысить полноту поиска карточек, затем проверить эту архитектуру на Bonsai 2 27B и на отдельной выборке из 30 ранее не размеченных патентов. Критериальные оценки пока не рассматриваю.')
out=work/'Мини_отчёт_извлечение_ФЭ_04-08_декабря_v01.docx';doc.save(out)
doc=setup(True);doc.add_paragraph('Экспертная разметка и сопоставление с v20',style='Title')
doc.add_paragraph('69 патентов, 94 экспертные записи. Экспертные номера сохранены из материалов 2018 и 2019 гг.; единый ID — идентификатор каталога v05, а не исходный номер FEText. Результаты Bonsai приведены только для первых 50 патентов. В остальных строках приведена разметка без оценки теста.')
rows=[]
for i,r,expected,d,found,ids,candidates in records:
    exp='\n'.join(f'{name}' for num,name,key in expected) or 'Без ФЭ (отрицательный контроль)'
    nums='\n'.join(num for num,name,key in expected) or '—'
    keys='\n'.join(key for num,name,key in expected) or '—'
    selected='\n'.join(f'{key} — {name}' for key,name in found.items()) if d else 'Вне среза'
    matches='\n'.join(f'{key} — {name}' for num,name,key in expected if key in found) if d else '—'
    rows.append((f'{i}. {r["patent"]}',exp,nums,keys,selected or 'Нет подтверждённых находок',matches or 'Нет совпадений'))
table(doc,['№ и патент','Физические эффекты экспертов','№ эксперта','Единый ID v05','Находки Bonsai с текстовой опорой','Совпадения по ID'],[3.1,5.9,2.0,2.5,7.1,6.3],rows,10)
doc.add_paragraph('Примечание: каталог v05 дополнен с учётом экспертных материалов, поэтому результаты характеризуют настройку на известном наборе, а не независимую проверку. Совпадение ID не подтверждает автоматически роль или физический механизм.')
out2=work/'Патенты_экспертные_эффекты_единые_ID_v05_срез50_v01.docx';doc.save(out2)
assert len(Document(out2).tables[0].rows)==70
print('gold',gold,'hit',hit,'found',found,'retrieved',retrieved,'seconds',seconds,'errors',errors,'all',all_hit,'partial',partial,'zero',zero,'controls',controls)
print(out.name,out2.name)


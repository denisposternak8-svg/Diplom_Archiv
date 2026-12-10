import json
from pathlib import Path
from collections import Counter
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
b=Path.cwd()/'НАРАБОТКИ'
root=b/'Экспертный тест RAG_v11'
a=json.loads((root/'Сверка_экспертных_эффектов_FEText_v01.json').read_text(encoding='utf8'))
reg=json.loads((b/'Экспертный тест RAG_v01/expert.json').read_text(encoding='utf-8-sig'))
order=[x['patent'] for x in sorted(reg,key=lambda r:r['label_status']!='explicit_negative') if x['label_status']!='unspecified']
doc=Document();s=doc.sections[0]
s.page_width=Inches(11);s.page_height=Inches(8.5)
s.left_margin=s.right_margin=s.top_margin=s.bottom_margin=Inches(.7)
for name in ('Normal','Title','Heading 1'):
 st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(11 if name=='Normal' else 18 if name=='Title' else 14);st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.space_after=Pt(5);st.paragraph_format.line_spacing=1.05
doc.add_heading('Сверка экспертных эффектов со справочником FEText',0)
doc.add_paragraph('Проверены 94 записи эффектов по 68 патентам с положительной разметкой. Отдельной строкой приведён контрольный патент без эффектов. Сверка выполнена ассистентом по экспертному реестру, описаниям эффектов и карточкам рабочей выгрузки FEText. Результат является проектом соответствий для согласования с руководителем.')
doc.add_paragraph('Для 20 записей установлено прямое или синонимическое соответствие. Для 28 подобраны связанные карточки, но их тождество экспертной записи не подтверждено. Для 46 прямое соответствие при сверке не найдено. Последняя отметка характеризует результат этой проверки и допускает наличие подходящей карточки в другой версии базы.')
doc.add_paragraph('Номер в материалах руководителя и IDFE имеют разные пространства нумерации. В рабочей выгрузке 1199 карточек с ID от 1 до 1231 с пропусками. Экспертные номера 1312–1379 выходят за этот диапазон. Меньшие экспертные номера также нельзя напрямую использовать как IDFE: например, экспертный номер 398 — закон Архимеда, а соответствующая карточка FEText имеет ID 83.')
doc.add_heading('Повторная сверка результата v10',1)
doc.add_paragraph('После расширения привязки модель v10 выбрала соответствующий ID для 11 из 20 записей с установленным соответствием — 55%. До сверки учитывались 7 совпадений из 11 записей — 64%. Число подтверждённых совпадений выросло с 7 до 11, но одновременно расширился знаменатель. Оба процента относятся к разным подмножествам разметки. Качество всех 94 эффектов по этим числам определить нельзя.')
doc.add_paragraph('Связанные карточки не засчитаны как равнозначные эффекты. Неоднозначные и не сопоставленные записи сохранены в эталоне. Оригинальная разметка и ответы модели не изменялись. Такой подход позволяет отдельно проверять извлечение явления, наличие нужной карточки среди кандидатов и выбор конкретного ID.')
doc.add_heading('Таблица соответствий',1)
t=doc.add_table(rows=1,cols=5);t.autofit=False
widths=[1.0,2.65,.75,2.0,3.2]
headers=['Патент','Экспертное название','Номер источника','Карточки FEText','Результат сверки и основание']
for c,w,label in zip(t.rows[0].cells,widths,headers):
 c.width=Inches(w);c.text=label;c.paragraphs[0].runs[0].bold=True
 sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EAEAEA');c._tc.get_or_add_tcPr().append(sh)
repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
for pid in order:
 rows=[x for x in a if x['patent']==pid]
 if not rows:
  rows=[dict(patent=pid,name='Физические эффекты не отмечены экспертами.',number='—',cards=[],status='Отрицательный контроль',note='Ожидается отсутствие подтверждённых эффектов.')]
 for x in rows:
  cards='\n\n'.join('ID '+c['id']+' — '+c['name'] for c in x['cards']) or 'Прямой ID не назначен'
  comment=x['status']+'. '+x['note']
  if x.get('equivalent_ids'):comment+=' В v10 '+('выбран соответствующий ID.' if x['v10_match'] else 'соответствующий ID пропущен.')
  values=[pid,x['name'],x['number'],cards,comment]
  for c,w,v in zip(t.add_row().cells,widths,values):
   c.width=Inches(w);c.text=v;c.vertical_alignment=0
borders=OxmlElement('w:tblBorders')
for side in ('top','left','bottom','right','insideH','insideV'):
 el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
t._tbl.tblPr.append(borders)
doc.add_heading('Материалы проверки',1)
doc.add_paragraph('Экспертные документы руководителя — «Физические эффекты 2018» и «Физические эффекты_описание 2019». Использован реестр НАРАБОТКИ/Экспертный тест RAG_v01/expert.json. Карточки — parsed_effects.csv из physical_effect_rag-main/data, соответствующая выгрузка FEText.xml. Машиночитаемая таблица и выдержки определений сохранены в Сверка_экспертных_эффектов_FEText_v01.json.')
p=s.footer.paragraphs[0];p.alignment=1
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
out=root/'Патенты_экспертные_эффекты_сверка_FEText_v04.docx'
doc.save(out)
d=Document(out);assert len(d.tables[0].rows)==96
assert len(set(row.cells[0].text for row in d.tables[0].rows[1:]))==69
for x in a:
 assert any(x['name'] in row.cells[1].text and x['patent']==row.cells[0].text for row in d.tables[0].rows[1:])
print(out)

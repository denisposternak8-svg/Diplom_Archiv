import json
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
base=Path.cwd()/'НАРАБОТКИ'
root=base/'Экспертный тест RAG_v10'
reg=json.loads((base/'Экспертный тест RAG_v01/expert.json').read_text(encoding='utf-8-sig'))
registry={x['patent']:x for x in reg}
plan=json.loads((root/'Кандидаты.json').read_text(encoding='utf-8-sig'))
ids=list(plan)[:10]
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
 st=doc.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 st.font.size=Pt(12 if name=='Normal' else {'Title':18,'Heading 1':15,'Heading 2':13,'Heading 3':12}[name])
 st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.1
for name in ['Heading 1','Heading 2','Heading 3']:
 doc.styles[name].paragraph_format.keep_with_next=True
for b in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):b.set(qn('w:val'),'nil')
p=sec.footer.paragraphs[0];p.alignment=1
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
def para(s,bold=False):
 p=doc.add_paragraph();p.add_run(s).bold=bold;return p
def raw(s):
 for line in s.splitlines():
  p=doc.add_paragraph(line);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1
  for run in p.runs:run.font.size=Pt(10)
doc.add_heading('Bonsai 2 9B — первые 10 патентов',0)
para('Сопоставление запроса, ответа модели и экспертной разметки. Прогон v10. Подготовлено 7 декабря 2026 года.')
para('Выбраны первые десять документов в порядке очереди v10, начиная с отрицательного контроля RU2504006C1. Модель проверяла карточки FEText по цитатам, полученным на предыдущем этапе извлечения v09.')
para('Для каждого патента приведены все переданные предложения, все карточки-кандидаты с определениями и ссылками, дословный ответ модели и ожидаемые эффекты из экспертного реестра. Определения воспроизведены в том объёме, который получила модель, включая обрывы и особенности исходного текста.')
para('Экспертная разметка задаёт эффекты на уровне всего патента. Для части названий соответствие ID справочника пока не установлено. Номер эффекта в экспертном документе и IDFE справочника приведены отдельно. Контекст и номера предложений экспертная разметка в используемом реестре не задаёт.')
doc.add_heading('Общая инструкция Bonsai',1)
first=json.loads((root/'Протоколы'/f'{ids[0]}.json').read_text(encoding='utf8'))
para(first['request']['messages'][0]['content'])
para('Вторая часть запроса имеет поля candidates и sentences. В карточке id означает IDFE, name — название, definition — определение, refs — допустимые номера предложений, query — гипотезу предыдущего извлечения. Ответ запрашивается в JSON с полями accepted, id, sentence и context.')
para('Параметры запросов: temperature = 0, seed = 42, max_tokens = 480, enable_thinking = false. В этом отчёте время относится к проверке карточек в v10.')
for number,pid in enumerate(ids,1):
 doc.add_page_break();doc.add_heading(f'{number}. {pid}',1)
 d=json.loads((root/'Протоколы'/f'{pid}.json').read_text(encoding='utf8'));x=registry[pid]
 para(f'Время ответа Bonsai — {d["seconds"]:.2f} с. Состояние обработки — {d["status"]}.')
 doc.add_heading('Ожидаемые эффекты по экспертной разметке',2)
 for e in x['effects']:
  para(e['name'],True)
  para('Номер в экспертном материале — '+str(e['number'])+'. IDFE, установленные по полному названию — '+(', '.join(map(str,e.get('catalog_exact_name_ids',[]))) or 'соответствие пока не установлено')+'.')
 if not x['effects']:para('Эксперты не отметили физических эффектов. Ожидается пустой список accepted.')
 para('Источник разметки — '+x.get('source','экспертный реестр')+'.')
 doc.add_heading('Предложения, отправленные модели',2)
 u=json.loads(d['request']['messages'][1]['content'])
 for i,s in u['sentences'].items():para(f'[{i}] {s}')
 doc.add_heading('Все переданные карточки',2)
 for c in u['candidates']:
  para('IDFE '+c['id']+' — '+c['name'],True)
  para(c['definition'])
  para('Предложения для проверки — '+', '.join(map(str,c['refs']))+'.')
  para('Гипотеза предыдущего извлечения — '+c['query']+'.')
 if not u['candidates']:para('Список кандидатов пуст.')
 doc.add_heading('Дословный ответ Bonsai',2)
 raw(d['raw']['choices'][0]['message']['content'])
 doc.add_heading('Выбор модели с подтверждающими предложениями',2)
 for a in d['accepted']:
  para('IDFE '+a['id']+' — '+a['name'],True)
  para('Контекст, указанный моделью — '+a['context']+'. Предложение '+str(a['sentence'])+'.')
  para(a['quote'])
 if not d['accepted']:para('Модель вернула пустой список принятых карточек.')
 para('Файл протокола — Экспертный тест RAG_v10/Протоколы/'+pid+'.json.')
out=root/'Первые_10_патентов_запросы_ответы_разметка_v01.docx'
doc.save(out)
assert len(ids)==10
print(out)

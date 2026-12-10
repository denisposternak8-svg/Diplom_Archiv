import pathlib,json,collections
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.section import WD_SECTION_START,WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
p=pathlib.Path.cwd()/'НАРАБОТКИ'
root=p/'Экспертный тест RAG_v22_результаты Qwen'
j=json.loads((root/'Анализ_RAG_v22.json').read_text(encoding='utf8'))
plan=json.loads((p/'Комплект v22 для ПК руководителя/data/v20.json').read_text(encoding='utf8'))
cat=json.loads((p/'Комплект v22 для ПК руководителя/data/catalog.json').read_text(encoding='utf8'))['effects']
mapping={(s['record_key'].partition(':')[0],str(s['number'])):r['id'] for r in cat for s in r['sources'] if s['source'].startswith('Эксперт/')}
d=Document(); sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.left_margin=sec.right_margin=Cm(2);sec.top_margin=sec.bottom_margin=Cm(1.8)
for name,size in [('Normal',12),('Title',18),('Heading 1',15),('Heading 2',13)]:
 s=d.styles[name];s.font.name='Times New Roman';s.font.size=Pt(size);s.font.color.rgb=RGBColor(0,0,0);s.paragraph_format.space_after=Pt(6);s.paragraph_format.line_spacing=1.1
def table(headers,rows,widths,size=10.5):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for col,w in zip(t.columns,widths):col.width=Cm(w)
 for i,vals in enumerate([headers]+rows):
  row=t.rows[0] if i==0 else t.add_row()
  tr=row._tr.get_or_add_trPr();tr.append(OxmlElement('w:cantSplit'))
  if i==0:tr.append(OxmlElement('w:tblHeader'))
  for k,v in enumerate(vals):
   c=row.cells[k];c.width=Cm(widths[k]);c.text=str(v)
   for par in c.paragraphs:
    par.paragraph_format.space_after=Pt(2);par.paragraph_format.line_spacing=1.0
    for r in par.runs:r.font.name='Times New Roman';r.font.size=Pt(size);r.bold=i==0
   if i==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E5E7EB');c._tc.get_or_add_tcPr().append(sh)
 return t
d.add_paragraph('Результаты исследования извлечения физических эффектов',style='Title')
d.add_paragraph('Промежуточный отчёт за 4–8 декабря 2026 г.')
d.add_paragraph('После встречи с научным руководителем основное внимание уделил автоматическому извлечению физических эффектов из патентных описаний, а не расчёту критериальных оценок. Использовал предоставленную экспертную разметку: 69 патентов, 94 записи о физических эффектах, включая один патент отрицательного контроля (без отмеченных эффектов).')
d.add_paragraph('1. Проделанная работа',style='Heading 1')
for t in ['Развернул и проверил RAG-систему А. В. Андрияновой с локальной Bonsai 2 9B. Исходный подход выделял структурированное описание механизма; для моей задачи требовалось сопоставление с известным физическим эффектом.','Проверял разные промты, отбор фрагментов, извлечение входного и выходного воздействий, поиск и проверку цитат. Перешёл к архитектуре «эффект — текстовое доказательство — идентификатор»; сформировал единый каталог из 1496 карточек.' ,'В v20–v22 последовательно расширил поиск по полному описанию, добавил семантический поиск E5, морфологию и редкие термины. В v22 модель возвращает номер карточки, а программа сама назначает ID и проверяет цитату.','Подготовил переносимый стенд для Qwen через Ollama/llama.cpp. Проверил вариант извлечения без RAG; дальнейшую работу целесообразно сосредоточить на RAG.']:
 d.add_paragraph(t)
d.add_paragraph('2. Сравнение завершённых RAG-прогонов',style='Heading 1')
table(['Версия / модель','Карточки RAG','Совпадения после проверки','Среднее время'],[
('v20, Bonsai 2 9B','67/94 (71,3%)','54/94 (57,4%)','171,77 с'),
('v21, Qwen','83/94 (88,3%)','41/94 (43,6%)','14,40 с'),
('v21, повторная проверка ответов','83/94','60/94 (63,8%)','без повторного вызова LLM'),
('v22 A, Qwen','87/94 (92,6%)','80/94 (85,1%)','9,27 с')],[4.9,3.5,4.3,4.3])
d.add_paragraph('В v21 54 находки содержали ID в неправильном поле. Повторная проверка сохранённых ответов восстановила 19 совпадений. В v22 исправлена архитектура ответа, расширено число кандидатов до 24–32 (фактически 24–25 на текущем наборе); показатели поиска и извлечения необходимо различать.')
d.add_page_break()
d.add_paragraph('3. Итог v22 A на экспертном наборе',style='Heading 1')
table(['Показатель','Результат'],[
('Обработано патентов','69/69'),('Эффекты по экспертной разметке','94'),('Нужные карточки найдены поиском','87/94 (92,6%)'),('Выбраны моделью до проверки','83/94 (88,3%)'),('Совпадения с текстовой опорой','80/94 (85,1%)'),('Совпадения среди принятых','80/177 (45,2%)'),('Дополнительные находки вне разметки','97'),('Патенты: все / часть / нет совпадений / контроль','55 / 7 / 6 / 1'),('Технические ошибки','0'),('Время обработки','10 мин 39,47 с; 9,27 с/патент')],[11,6])
d.add_paragraph('Полнота извлечения — 80/94. Доля совпадений среди принятых — 80/177. Значения относятся к известному экспертно размеченному набору; поскольку каталог дорабатывался с учётом этих материалов, результат не является независимой оценкой на новых патентах.')
d.add_paragraph('4. Причины ошибок и дальнейшие действия',style='Heading 1')
table(['Причина пропуска','Число'],[('Карточка отсутствовала среди кандидатов','7'),('Присутствовала, но не выбрана моделью','4'),('Выбрана моделью, но отклонена проверкой','3')],[13,4])
d.add_paragraph('97 дополнительных находок: 40 имеют многословное название в тексте, 17 — однословное название, 40 — цитату с предполагаемым механизмом. Это не означает, что все 97 ошибочны. Следует проверить их смысл и роль, устранить дубли родовых и частных карточек, а также уточнить фильтрацию. Например, в RU2466088C2 обнаружены фотолюминесценция, фотолюминесцентное преобразование света и фотолюминесценция алмаза; возможна избыточная детализация одного механизма.')
d.add_paragraph('Вариант без предварительного RAG: получено 55 протоколов из 69; 20 совпадений из 78 экспертных записей этих документов, 29 принятых пар. Дальнейшее развитие данного варианта не планируется.')
d.add_paragraph('Следующий шаг — повысить точность без снижения полноты: проверить дополнительные находки, улучшить смысловое сопоставление и роль, устранить семь пропусков поиска и три ошибки фильтра. Необходимо согласовать, следует ли учитывать все эффекты, упомянутые в патенте, или только эффекты, относящиеся к принципу действия заявленного решения.')
d.add_page_break()
d.add_paragraph('5. Экспертные эффекты, пропущенные v22 A',style='Heading 1')
table(['Патент','Эффект (единый ID)','Причина'],[(x['patent'],x['name']+' ('+x['id']+')',x['reason']) for x in j['missed']],[3.7,9.2,4.1],10.5)
d.add_paragraph('Примеры ошибок проверки: в RU2451978C1 прямо описано перемещение нанотрубки под воздействием разности сил; в RU2470334C2 — сдвиг частоты на 40 МГц с помощью акустооптического модулятора; в SU777557A1 название эффекта Джоуля–Томсона повреждено распознаванием текста.')
sec=d.add_section(WD_SECTION_START.NEW_PAGE);sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Cm(29.7);sec.page_height=Cm(21);sec.left_margin=sec.right_margin=Cm(1.4);sec.top_margin=sec.bottom_margin=Cm(1.5)
d.add_paragraph('Приложение. Результаты по всем 69 патентам',style='Heading 1')
d.add_paragraph('В столбце «Совпадения» — принятые пары патент–ID, совпадающие с экспертной разметкой. Дополнительные находки не признаны автоматически ошибками. Время — полный цикл обработки.')
rows=[]
for i,row in enumerate(plan,1):
 pid=row['patent'];rec=json.loads(next(root.glob('*/v22-rag/'+pid+'.json')).read_text(encoding='utf8')); gold={mapping[(pid,str(e['number']))]:e['name'] for e in row['expert']};found={r['proposed_id']:r['item']['name'] for r in rec['results'] if r.get('proposed_id')}
 def listed(items):return '\n'.join(f'{k} — {v}' for k,v in items.items()) or '—'
 rows.append((f'{i}. {pid}',listed(gold),listed({k:gold[k] for k in gold if k in found}),listed({k:v for k,v in found.items() if k not in gold}),f'{len(set(gold)&set(found))}/{len(gold)}\n{rec["total_seconds"]:.2f} с'.replace('.',',')))
table(['№, патент','Экспертная разметка','Совпадения','Дополнительные находки','Итог / время'],rows,[3.8,6.2,6.1,8.5,2.3],10)
d.add_paragraph('Источники: JSON-протоколы v20, v21 и v22, полученные результаты руководителя, экспертный реестр и каталог v05. Все показатели относятся к экспериментальному стенду.')
out=p/'Отчёт_извлечение_ФЭ_04-08_декабря_v22_v01.docx';d.save(out)
check=Document(out);assert len(check.tables[-1].rows)==70
print(out.resolve(),len(check.tables),len(check.tables[-1].rows))

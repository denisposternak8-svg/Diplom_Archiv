from pathlib import Path
import json,re,datetime
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
ROOT=Path(__file__).resolve().parents[3]
N=ROOT/'НАРАБОТКИ'
def document(title):
 d=Document()
 sec=d.sections[0];sec.left_margin=Cm(2);sec.right_margin=Cm(2);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
 for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
  st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
  st.font.size=Pt(12 if name=='Normal' else 14)
  if name.startswith('Heading'):
   e=OxmlElement('w:outlineLvl');e.set(qn('w:val'),'9');st.element.get_or_add_pPr().append(e)
 for st in d.styles:
  for e in list(st.element.iter(qn('w:pBdr'))):e.getparent().remove(e)
 d.add_paragraph(title,'Title')
 return d
def md(d,text):
 lines=text.splitlines();i=0
 while i<len(lines):
  line=lines[i].strip()
  if not line:i+=1;continue
  if line.startswith('|'):
   rows=[]
   while i<len(lines) and lines[i].strip().startswith('|'):
    cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
    if not all(re.fullmatch(r'[: -]+',c or '-') for c in cells):rows.append(cells)
    i+=1
   if rows:
    # Wide comparison matrix is split into two readable column groups.
    groups=[list(range(len(rows[0])))] if len(rows[0])<=7 else [[0]+list(range(1,7)),[0]+list(range(7,len(rows[0])))]
    for group in groups:
     t=d.add_table(rows=0,cols=len(group));t.style='Table Grid'
     for ri,row in enumerate(rows):
      cells=t.add_row().cells
      for cell,col in zip(cells,group):
       cell.text=row[col] if col<len(row) else ''
       for p in cell.paragraphs:
        for r in p.runs:r.font.size=Pt(9)
      if ri==0:
       repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
     d.add_paragraph('')
   continue
  if line.startswith('#'):
   level=min(3,len(line)-len(line.lstrip('#')))
   d.add_heading(line.lstrip('# ').replace('**',''),level)
  else:d.add_paragraph(line.replace('**','').replace('☆',''))
  i+=1
def criteria():
 d=document('Критерии оценки практической реализуемости физических эффектов')
 md(d,(N/'Методика оценки/Проект 12 критериев/Критерии_формулы_матрица_v01.md').read_text(encoding='utf8'))
 d.add_heading('Вопросы для согласования',1)
 d.add_paragraph('Просьба согласовать состав критериев, область применений инженерных критериев, источники свидетельств, шкалы, веса и правила обработки отсутствующих данных. Матрица отношений иллюстрирует предложенные веса. Для выбора весов необходима содержательная оценка руководителя и проверка чувствительности результата.')
 d.save(N/'Методика оценки/Проект 12 критериев/Критерии_и_матрица_весов_v01.docx')
def report(version):
 d=document('Отчёт об испытаниях модуля извлечения физических эффектов')
 d.add_paragraph('Состояние на '+datetime.datetime.now().strftime('%d.%m.%Y %H:%M')+'. Отчёт объединяет сохранённые результаты испытаний. Приводятся технические показатели и предварительная смысловая оценка. Проверка ассистентом требует экспертного подтверждения.')
 d.add_heading('Задача и условия',1)
 d.add_paragraph('Определяется соответствие физического механизма в патенте записи FEText. Извлекаются входное воздействие, объект и выходное изменение. Испытания проводились на CPU ноутбука Intel Core i5-13420H с 16 ГБ памяти, преимущественно на Bonsai 2 9B PQ2_0 через llama.cpp. Изменялись запросы, поиск кандидатов и проверка ответов. Дообучение весов не проводилось.')
 notes={
 'Bonsai_100_v01':'Первый пакетный конвейер, извлечение и лексический поиск. Прогон остановлен. Сохранены частичные результаты.',
 'Bonsai_100_v02':'Извлечение через номера предложений, структурный поиск входа, объекта и выхода, 12 кандидатов. Прогон остановлен для изменения алгоритма.',
 'Bonsai_100_v03':'Уточнение локального механизма и направления, сокращение текста сопоставления. Завершение прервано блокировкой progress.json. Позже добавлены повтор записи и резервные файлы.',
 'Bonsai_25_v04':'Изменён поиск с учётом названия механизма и направления. Те же первые 25 документов. На 7 сопоставимых предварительных метках поиск улучшился с 1/7 до 6/7, конечные совпадения с 0/7 до 3/7. Выборка использована для разработки.',
 'Bonsai_5_v05':'Цитата и контекст добавлены в выбор между 12 карточками. Все 10 ответов содержали конфликт номера и отказа. В формулировке выявлено смешение требований разных эффектов.',
 'Bonsai_5_v06':'Отдельные проверки первых трёх кандидатов по входу, объекту, выходу и причинной связи. 30 вызовов, 1115,47 с. Два структурно принятых соответствия, из них одно смыслово спорное. 11 ответов отклонены из-за недословных цитат.',
 'Bonsai_5_v07':'Все 12 кандидатов проверяются по отдельности. Модель выбирает номера предложений. Программа восстанавливает точные цитаты. Эксперимент одновременно меняет число кандидатов и формат доказательств, поэтому отдельный вклад каждого изменения требует дополнительного сравнения.'}
 for folder,description in notes.items():
  p=N/'Контрольный тест ФЭ'/folder
  d.add_heading(folder,1);d.add_paragraph(description)
  progress=p/'progress.json'
  if progress.exists():d.add_paragraph('Сохранённый статус '+progress.read_text(encoding='utf8'))
  files=list((p/'Результаты').glob('*.json')) if (p/'Результаты').exists() else []
  calls=[]
  for file in files:
   r=json.loads(file.read_text(encoding='utf8'))
   calls.extend(a for w in r.get('windows',[]) for a in w.get('attempts',[]) if 'seconds' in a)
  if calls:d.add_paragraph(f'Сохранено запросов {len(calls)}. Суммарное время запросов {sum(a["seconds"] for a in calls):.1f} с.')
  for name in ['Итоги_и_сверка_v01.md','Итог_v01.md','Смысловая проверка_v01.md']:
   if (p/name).exists():md(d,(p/name).read_text(encoding='utf8'))
  if folder in ('Bonsai_5_v06','Bonsai_5_v07') and (p/'Отчёт.md').exists():md(d,(p/'Отчёт.md').read_text(encoding='utf8'))
 d.add_heading('Первичная проверка моделей 9B и 27B',1)
 md(d,(N/'Локальный ИИ/Тест Bonsai 2/Отчёт_тестирования_Bonsai_2_v01.md').read_text(encoding='utf8'))
 d.add_heading('Диагностические опыты между прогонами',1)
 for file in [N/'Анализ ФЭ_v04/Сравнение.md',N/'Анализ ФЭ_v04/Другие патенты.md',N/'Анализ ФЭ_v05/Отчёт_v01.md']:
  if file.exists():md(d,file.read_text(encoding='utf8'))
 d.add_heading('Выводы и границы результата',1)
 d.add_paragraph('Поиск кандидатов стал чаще включать предварительно ожидаемый IDFE. Главными источниками ошибок остаются неполное извлечение причинного механизма, выбор карточки с неподтверждёнными условиями и смешение ролей входа и выхода. Проверка номера предложения решает проблему точного переноса цитаты. Смысловая проверка требует сопоставления каждой цитаты с определяющим признаком эффекта.')
 d.add_paragraph('Время запроса и сумма времени запросов отличаются от полного календарного времени с загрузкой и записью. Целевые примеры и метки ассистента не дают независимой оценки точности. Контрольные документы 76–100 не использовались для настройки. Полная экспертная проверка и расчёт precision/recall пока отсутствуют.')
 d.save(N/f'Отчёты испытаний/Отчёт_по_всем_тестам_{version}.docx')
if __name__=='__main__':
 import sys
 criteria();report(sys.argv[1] if len(sys.argv)>1 else 'v01_промежуточный')

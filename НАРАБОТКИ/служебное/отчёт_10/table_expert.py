import json
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
base=Path.cwd()/'НАРАБОТКИ'
records=json.loads((base/'Экспертный тест RAG_v01/expert.json').read_text(encoding='utf-8-sig'))
records=[r for r in records if r['label_status']!='unspecified']
records.sort(key=lambda r:r['label_status']!='explicit_negative')
doc=Document();sec=doc.sections[0]
sec.page_width=Inches(11);sec.page_height=Inches(8.5)
sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(0.7)
for name in ('Normal','Title'):
 st=doc.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 st.font.size=Pt(11 if name=='Normal' else 18)
 st.paragraph_format.space_after=Pt(4);st.paragraph_format.line_spacing=1
doc.add_heading('Патенты и экспертная разметка физических эффектов',0)
doc.add_paragraph('В таблицу включены все 69 патентов с определённой экспертной меткой: 68 с эффектами и один контрольный без эффектов. Для 68 документов приведено полное сохранённое описание. Для RU2018118437A приведена доступная формула изобретения.')
doc.add_paragraph('Названия эффектов воспроизведены из экспертного реестра, сформированного по материалам руководителя «Физические эффекты 2018» и «Физические эффекты_описание 2019». Если поле разметки содержит развёрнутое описание, оно сохранено целиком. Две записи без установленной экспертной метки исключены.')
table=doc.add_table(rows=1,cols=3)
table.autofit=False
widths=[1.15,6.1,2.35]
for cell,width in zip(table.rows[0].cells,widths):cell.width=Inches(width)
for c,t in zip(table.rows[0].cells,['Номер патента','Полный доступный текст','Эффекты по экспертной разметке']):
 c.text=t
 for run in c.paragraphs[0].runs:run.bold=True
 shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EAEAEA');c._tc.get_or_add_tcPr().append(shade)
repeat=OxmlElement('w:tblHeader');table.rows[0]._tr.get_or_add_trPr().append(repeat)
total=0
for r in records:
 cells=table.add_row().cells
 for cell,width in zip(cells,widths):
  cell.width=Inches(width)
  cell.vertical_alignment=0
 pid=r['patent'];cells[0].text=pid
 path=base/'Экспертный тест RAG_v08/описания'/f'{pid}.json'
 label='Описание патента'
 if not path.exists():
  path=base/'Экспертный тест RAG_v08/формула'/f'{pid}.json';label='Формула изобретения'
 ps=json.loads(path.read_text(encoding='utf-8-sig'))['paragraphs']
 cells[1].text=label
 cells[1].paragraphs[0].runs[0].bold=True
 for text in ps:cells[1].add_paragraph(text)
 total+=sum(map(len,ps))
 cells[2].text='\n\n'.join(e['name'] for e in r['effects']) if r['effects'] else 'Физические эффекты не отмечены экспертами.'
 for cell in cells:
  for p in cell.paragraphs:
   p.paragraph_format.widow_control=True
   p.paragraph_format.keep_together=False
# Light borders, with long rows allowed to continue across pages.
borders=OxmlElement('w:tblBorders')
for side in ('top','left','bottom','right','insideH','insideV'):
 e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
table._tbl.tblPr.append(borders)
p=sec.footer.paragraphs[0];p.alignment=1
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
out=base/'Экспертный тест RAG_v11/Патенты_полные_тексты_экспертные_эффекты_v01.docx'
doc.save(out)
check=Document(out);assert len(check.tables[0].rows)==70
for row,r in zip(check.tables[0].rows[1:],records):
 assert row.cells[0].text==r['patent']
 assert all(e['name'] in row.cells[2].text for e in r['effects'])
print('Патентов',len(records),'символов исходного текста',total,'байт DOCX',out.stat().st_size)

from pathlib import Path
import pypdfium2 as pdf
p=Path('НАРАБОТКИ/служебное/проверка_объяснения')
d=pdf.PdfDocument(p/'preview.pdf');print('Pages',len(d))
for i,page in enumerate(d):
 page.render(scale=1.3).to_pil().save(p/f'page-{i+1}.png')
 text=page.get_textpage().get_text_range()
 print(i+1,len(text),text[-85:].replace('\n',' '))

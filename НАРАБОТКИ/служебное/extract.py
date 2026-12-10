from pathlib import Path
import zipfile,xml.etree.ElementTree as E,re
root=Path.cwd()
for f in list(root.rglob('*.docx'))+list(root.rglob('*.pptx')):
 with zipfile.ZipFile(f) as z:
  names=['word/document.xml'] if f.suffix=='.docx' else sorted([n for n in z.namelist() if re.match(r'ppt/slides/slide\d+.xml$',n)],key=lambda n:int(re.search(r'slide(\d+)',n).group(1)))
  lines=[]
  for n in names:
   tree=E.fromstring(z.read(n)); lines.append('ЧАСТЬ '+n)
   for p in tree.iter():
    if p.tag.split('}')[-1]=='p':
     t=''.join(e.text or '' for e in p.iter() if e.tag.split('}')[-1]=='t')
     if t:lines.append(t)
  out=root/'НАРАБОТКИ'/'служебное'/(f.stem+'.txt');out.write_text('\n'.join(lines),encoding='utf-8')
  print(f.name,len('\n'.join(lines)))

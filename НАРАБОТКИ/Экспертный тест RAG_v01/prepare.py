import csv,json,re
from collections import Counter
from pathlib import Path
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from bs4 import BeautifulSoup
import urllib.request
root=Path(__file__).resolve().parent
def save(n,x): (root/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
catalog={r['id']:r for r in csv.DictReader((root/'physical_effect_rag-main/data/parsed_effects.csv').open(encoding='utf-8-sig'))}
out=[]
for path in sorted((Path.home()/'Downloads').glob('Физические*docx')):
 d=Document(path);pat=None
 for elem in d.element.body:
  if isinstance(elem,CT_P):
   s=Paragraph(elem,d).text.strip()
   if re.search('(?:Патент|к патенту)\\s*:',s,re.I):pat=re.sub(r'\s+','',''.join(re.sub(r'\(\d+\)','',s).split(':')[1:])).strip(' №')
  elif isinstance(elem,CT_Tbl):
   fields=[[c.text.strip() for c in r.cells] for r in Table(elem,d).rows];eff=[]
   for k,*vs in fields:
    if 'название' in k.lower() and 'фэ' in k.lower():
     m=re.search(r'\d+',k);i=m[0] if m else '';v=vs[-1] if vs else ''
     eff.append({'number':i,'name':v,'catalog_at_number':catalog.get(i,{}).get('name'),'catalog_exact_name_ids':[j for j,r in catalog.items() if v.casefold().strip()==r['name'].casefold().strip()]})
   out.append(dict(source=path.name,patent=pat,effects=eff,rows=fields))
out=[r for r in out if r['patent']]
for r in out:
 r['label_status']='positive' if any(e['name'] for e in r['effects']) else ('explicit_negative' if any('без фэ' in k.lower() for k,*_ in r['rows']) else 'unspecified')
 r['effects']=[e for e in r['effects'] if e['name']]
print(Counter(r['label_status'] for r in out))
save('expert.json',out)
print('tables, unique keys, labelled effects, empty tables',len(out),len({x['patent'] for x in out}),sum(len(x['effects']) for x in out),sum(not x['effects'] for x in out))
print([(x['patent'],[e['name'] for e in x['effects']]) for x in out[:8]])
ids=['RU2439586C1','RU2439636C1','RU2420562C1']
for idx,p in enumerate(ids):
 if (root/(p+'.json')).exists():continue
 html=urllib.request.urlopen('https://patents.google.com/patent/'+p+'/ru',timeout=30)
 soup=BeautifulSoup(html.read(),'html.parser')
 node=soup.select_one('section[itemprop=description]');assert node
 paragraphs=[v.get_text(' ',strip=True) for v in node.select('.description-paragraph')]
 if not paragraphs:paragraphs=[v.get_text(' ',strip=True) for v in node.select('div.description > div')]
 assert paragraphs and p in soup.title.get_text()
 save(p+'.json',dict(id=p,split='development' if idx==0 else 'holdout',url=html.url,paragraphs=paragraphs))
 print(p,len(paragraphs),[(i,t[:75]) for i,t in enumerate(paragraphs) if re.search('работает|принцип действия|осуществляется следующим',t,re.I)][:12])




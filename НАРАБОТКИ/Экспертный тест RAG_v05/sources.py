import json,re,urllib.request
from bs4 import BeautifulSoup
from pathlib import Path
p=Path(__file__).resolve().parent
old=p.with_name('Экспертный тест RAG_v01')
for pid,term in [('RU2439586C1','ваальс'),('RU2439636C1','краев'),('RU2420562C1','трения'),('RU2439640C2','сдвиг'),('RU2444153C2','кристалл')]:
 if (old/(pid+'.json')).exists():d=json.loads((old/(pid+'.json')).read_text(encoding='utf8'))
 else:
  url='https://patents.google.com/patent/'+pid+'/ru'
  soup=BeautifulSoup(urllib.request.urlopen(url,timeout=30).read(),'html.parser');assert pid in soup.title.get_text()
  ps=[x.get_text(' ',strip=True) for x in soup.select('section[itemprop=description] .description-paragraph')];assert ps
  d=dict(id=pid,url=url,paragraphs=ps)
 (p/(pid+'.json')).write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
 for i,s in enumerate(d['paragraphs']):
  m=re.search(term,s,re.I)
  if m and i>6:print(pid,i,s[max(0,m.start()-55):m.end()+110])

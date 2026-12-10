import json,re,urllib.request,shutil,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
p=Path(__file__).resolve().parent
rows=json.loads((p.with_name('Экспертный тест RAG_v01')/'expert.json').read_text(encoding='utf8'))
def fetch(r):
 pid=r['patent'];file=p/'описания'/(pid+'.json')
 if r['label_status']=='unspecified':return pid,'нет разметки'
 local=p.with_name('Экспертный тест RAG_v05')/file.name
 if local.exists():shutil.copyfile(local,file)
 if file.exists():return pid,'готов'
 candidates=[pid] if not pid.isdigit() else ['RU'+pid+s for s in ('C1','C2')]
 for pub in candidates:
  url='https://patents.google.com/patent/'+pub+'/ru'
  for attempt in range(2):
   try:
    with urllib.request.urlopen(url,timeout=25) as resp:soup=BeautifulSoup(resp.read(),'html.parser')
    assert pub in soup.title.get_text()
    section=soup.select_one('section[itemprop=description]');assert section
    paras=[e.get_text(' ',strip=True) for e in section.select('.description-paragraph') if e.get_text(strip=True)]
    if not paras:paras=[e.get_text(' ',strip=True) for e in section.select('div.description > div,div.description > p') if e.get_text(strip=True)]
    if not paras:paras=[s.strip() for s in re.split(r'(?<=[.!?])\s+',section.get_text(' ',strip=True)) if s.strip()]
    assert sum(map(len,paras))>100
    file.write_text(json.dumps(dict(id=pub,url=url,paragraphs=paras),ensure_ascii=False),encoding='utf8')
    return pid,'готов'
   except Exception as err:last=str(err)
 return pid,last or 'нет описания'
with ThreadPoolExecutor(5) as pool:manifest=dict(pool.map(fetch,rows))
(p/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(len([x for x in manifest.values() if x=='готов']),[(k,v) for k,v in manifest.items() if v!='готов'])

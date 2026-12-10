import concurrent.futures as cf,hashlib,json,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Источники/Научная обоснованность К6_v01'
DEST=OUT/'Статьи';DEST.mkdir(parents=True,exist_ok=True)
items=json.loads(Path(__file__).with_name('selected_sources.json').read_text(encoding='utf-8'))
def run(x):
    x=dict(x);x['verification']='topic_checked_from_publisher_or_repository_abstract';x['full_critical_review']=False;x['accessed_at']='2026-12-01';x['download_attempts']=[]
    path=DEST/(x['key']+'.pdf')
    if path.exists() and path.read_bytes().startswith(b'%PDF-'):
        x['local_pdf']='Статьи/'+path.name;x['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();return x
    for url in x['pdf_urls']:
        try:
            r=requests.get(url,headers={'User-Agent':'Mozilla/5.0 (academic research)'},timeout=(8,30))
            x['download_attempts'].append({'url':url,'http_status':r.status_code,'final_url':r.url,'content_type':r.headers.get('Content-Type')})
            if r.ok and r.content.startswith(b'%PDF-'):
                path.write_bytes(r.content);x['local_pdf']='Статьи/'+path.name;x['sha256']=hashlib.sha256(r.content).hexdigest();break
        except Exception as e:x['download_attempts'].append({'url':url,'error':str(e)[:160]})
    if 'local_pdf' not in x:x['access_status']='link_only_download_failed'
    else:x['access_status']='pdf_downloaded'
    print(x['key'],x['access_status'],flush=True);return x
with cf.ThreadPoolExecutor(max_workers=3) as pool:items=list(pool.map(run,items))
(OUT/'Проверенные_по_теме_источники.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
print('PDF',sum('local_pdf' in x for x in items),flush=True)

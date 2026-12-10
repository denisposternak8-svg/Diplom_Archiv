from pathlib import Path
import json,time,urllib.request
from matching import payload,validate,request
ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_25_v04'
OUT=Path(__file__).parent
def save(path,value):
    temp=path.with_suffix('.pending')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    temp.replace(path)
for _ in range(120):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8087/health',timeout=2) as r:
            if json.load(r)['status']=='ok':break
    except Exception:time.sleep(1)
results=json.loads((OUT/'Проверка.json').read_text(encoding='utf8')) if (OUT/'Проверка.json').exists() else []
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--numbers',nargs='+',type=int,default=[1,2])
args=parser.parse_args()
for number in args.numbers:
    record=json.loads(next((RUN/'Результаты').glob(f'{number:03d}_*')).read_text(encoding='utf8'))
    if any(r['patent_id']==record['patent_id'] and r.get('response') for r in results):continue
    window=record['windows'][0]
    result={'patent_id':record['patent_id'],'field':window['field'],'old':window.get('matching_value'),'request':payload(window)}
    start=time.perf_counter()
    try:
        result['response']=request(result['request'])
        choice=result['response']['choices'][0]
        if choice['finish_reason']!='stop':raise ValueError('Ответ прерван лимитом')
        result['validated']=validate(json.loads(choice['message']['content']),window)
    except Exception as exc:
        result['error']=str(exc)
    result['seconds']=round(time.perf_counter()-start,2)
    results.append(result);save(OUT/'Проверка.json',results)
    print(record['patent_id'],result.get('validated',result.get('error')),flush=True)

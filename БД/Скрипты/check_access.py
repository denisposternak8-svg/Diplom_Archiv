from pathlib import Path
import json,collections
p=(Path(__file__).resolve().parents[2] / 'БД/Исходные базы и выгрузки')
def get(n):return json.loads((p/(n+'.json')).read_text(encoding='utf-8'))
a=get('PhEfDB_FEText')
print('FEText unique IDs',len({r['IDFE'] for r in a}))
for k in a[0]: print(k,'filled',sum(bool(str(r[k]).strip()) if r[k] is not None else False for r in a))
for t in ['FEText','Thes','Param','ThesChild']:
 x=get('PhEfDB_'+t);y=get('sofi_'+t)
 normalize=lambda data: sorted(json.dumps(r,ensure_ascii=False,sort_keys=True) for r in data)
 print(t,'same contents',normalize(x)==normalize(y))
for r in a[:3]:
 print(json.dumps({k:str(v)[:650] for k,v in r.items()},ensure_ascii=False))
print('THESAURUS',json.dumps(get('PhEfDB_Thes')[:5],ensure_ascii=False))
for t in ['db_fe','new_FE']:
 data=get('DB_FE_'+t)
 print(t,'rows',len(data),'unique IDs',len({r['KOD_FE'] for r in data}),'unique titles',len({r['TITLE'] for r in data}))
 print('sample',json.dumps({k:str(v)[:150] for k,v in data[0].items() if k in ['KOD_FE','TITLE','ESSEN']},ensure_ascii=False))

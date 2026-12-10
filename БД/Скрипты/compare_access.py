from pathlib import Path
import json,re,hashlib
base=(Path(__file__).resolve().parents[2] / 'БД/Исходные базы и выгрузки')
get=lambda n:json.loads((base/(n+'.json')).read_text('utf-8'))
a=get('PhEfDB_FEText');b=get('DB_FE_db_fe');c=get('DB_FE_new_FE')
norm=lambda s:re.sub(r'[^а-яa-z0-9]','',s.lower().replace('ё','е'))
names={norm(r['name']) for r in a}
other=[r['TITLE'] for r in b if norm(r['TITLE']) not in names]
print('900 base titles absent by normalized exact match:',len(other),'examples:',other[:8])
print('new_FE identifiers equal FEText:',{str(r['KOD_FE']) for r in c}=={str(r['IDFE']) for r in a})
lookup={str(r['IDFE']):r for r in a}
print('new_FE name matches for every row:',all(r['TITLE']==lookup[str(r['KOD_FE'])]['name'] for r in c))
for f in base.glob('*.mdb'):
 original=Path('C:/Program Files (x86)/IOFFE/ACCESS')/f.name
 print('original equals copied database',f.name,hashlib.sha256(original.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest())
out=(Path(__file__).resolve().parents[2] / 'БД/Единая база');out.mkdir(exist_ok=True)
for src,dst in [('PhEfDB_FEText.json','Физические эффекты_1067.json'),('PhEfDB_Thes.json','Тезаурус_549.json')]:
 (out/dst).write_bytes((base/src).read_bytes())

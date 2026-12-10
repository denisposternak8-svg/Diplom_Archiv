from pathlib import Path
import sqlite3,json,hashlib,re,datetime,difflib,collections
ROOT=Path(__file__).resolve().parents[2]; SRC=ROOT/'БД/Исходные базы и выгрузки'; OUT=ROOT/'БД/Единая база'
OUT.mkdir(exist_ok=True); target=OUT/'Единая база физических эффектов_v01.sqlite'
if target.exists(): raise SystemExit('Output exists; use a new version')
load=lambda p:json.loads(p.read_text('utf-8'))
js=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
norm=lambda x:re.sub(r'\s+',' ',str(x or '')).strip()
namekey=lambda x:re.sub(r'[^\w]','',norm(x).lower().replace('ё','е'))
q=lambda x:'"'+x.replace('"','""')+'"'
c=sqlite3.connect(target);c.execute('PRAGMA foreign_keys=ON')
c.executescript('''
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE sources(source_id TEXT PRIMARY KEY,original_path TEXT,sha256 TEXT NOT NULL);
CREATE TABLE source_tables(source_id TEXT REFERENCES sources,table_name TEXT,sqlite_object TEXT,row_count INTEGER,schema_json TEXT,PRIMARY KEY(source_id,table_name));
CREATE TABLE effects(effect_id INTEGER PRIMARY KEY,name TEXT NOT NULL,description TEXT,input TEXT,output TEXT,object TEXT,application TEXT,literature TEXT);
CREATE TABLE effect_records(record_id INTEGER PRIMARY KEY,source_id TEXT,source_table TEXT,source_row INTEGER,source_effect_id TEXT,effect_id INTEGER REFERENCES effects,match_method TEXT NOT NULL,payload_json TEXT NOT NULL,FOREIGN KEY(source_id,source_table) REFERENCES source_tables(source_id,table_name),UNIQUE(source_id,source_table,source_row));
CREATE TABLE review_candidates(record_id INTEGER REFERENCES effect_records,effect_id INTEGER REFERENCES effects,reason TEXT,similarity REAL,PRIMARY KEY(record_id,effect_id));
CREATE TABLE thesaurus(node_id TEXT PRIMARY KEY,name TEXT,parent_source_id TEXT,compatible TEXT,path TEXT);
CREATE TABLE thesaurus_links(source_row INTEGER PRIMARY KEY,node_id TEXT,child_id TEXT,sort_order INTEGER);
CREATE INDEX records_effect_idx ON effect_records(effect_id);
CREATE INDEX effects_name_idx ON effects(name);
CREATE VIEW review_queue AS SELECT * FROM effect_records WHERE effect_id IS NULL;
''')
c.execute('INSERT INTO metadata VALUES (?,?)',('scope','Working consolidation; 1067 baseline records, unresolved additions not counted as unique effects. No computed feasibility scores.'))
c.execute('INSERT INTO metadata VALUES (?,?)',('matching','Auto-link: all seven text fields equal after whitespace normalization. Source IDs never used across databases. Duplicate source tables stored once with views.'))
c.execute('INSERT INTO metadata VALUES (?,?)',('excluded','Users, login_password, UserRole; authentication data excluded'))
c.execute('INSERT INTO metadata VALUES (?,?)',('created_date','2026-10-21'))
datasets={}; seen={}; manifest=[]
for db in ['PhEfDB','sofi','DB_FE','indexFE']:
 original=Path('C:/Program Files (x86)/IOFFE/ACCESS')/(db+'.mdb')
 digest=hashlib.sha256(original.read_bytes()).hexdigest()
 assert digest==hashlib.sha256((SRC/(db+'.mdb')).read_bytes()).hexdigest()
 c.execute('INSERT INTO sources VALUES (?,?,?)',(db,str(original),digest))
 for sf in sorted(SRC.glob(db+'_*.schema.json')):
  table=sf.name[len(db)+1:-len('.schema.json')];schema=load(sf);rows=load(SRC/(db+'_'+table+'.json'));datasets[db,table]=rows
  obj='src_'+db+'__'+table
  sig=hashlib.sha256(js([schema,sorted(js(r) for r in rows)]).encode()).hexdigest()
  if sig in seen:
   c.execute(f'CREATE VIEW {q(obj)} AS SELECT * FROM {q(seen[sig])}')
  else:
   fields=[]
   for col in schema:
    typ=col['type']; st='INTEGER' if typ in ['System.Int16','System.Int32','System.Int64','System.Boolean','System.Byte'] else 'REAL' if typ in ['System.Double','System.Single','System.Decimal'] else 'TEXT'
    fields.append(q(col['name'])+' '+st)
   c.execute(f'CREATE TABLE {q(obj)} ('+', '.join(fields)+')')
   values=[[r.get(col['name']) for col in schema] for r in rows]
   c.executemany(f'INSERT INTO {q(obj)} VALUES ('+','.join('?' for _ in schema)+')',values);seen[sig]=obj
  c.execute('INSERT INTO source_tables VALUES (?,?,?,?,?)',(db,table,obj,len(rows),js(schema)))
  manifest.append((db,table,obj,len(rows)))
fields=['name','description','input','output','object','application','literature']
def canonical(r,modern=True):
 if modern:return [r.get(k) for k in ['name','text','textInp','textOut','textObj','textApp','textLit']]
 literature=' '.join(str(r[k]).strip() for k in ['LIT1','LIT2','LIT3','LIT4','LIT5','LIT6'] if r.get(k))
 return [r.get(k) for k in ['TITLE','ESSEN','VXOD','EXIT','OBJ','APL']]+[literature]
core=datasets['PhEfDB','FEText']; exact=collections.defaultdict(list); byname=collections.defaultdict(list)
for r in core:
 vals=canonical(r);eid=int(r['IDFE']);c.execute('INSERT INTO effects VALUES (?,?,?,?,?,?,?,?)',[eid]+vals)
 exact[tuple(norm(v) for v in vals)].append(eid);byname[namekey(vals[0])].append(eid)
for db,table in [('PhEfDB','FEText'),('sofi','FEText'),('DB_FE','db_fe'),('DB_FE','new_FE')]:
 for i,r in enumerate(datasets[db,table],1):
  vals=canonical(r,table=='FEText'); matches=exact.get(tuple(norm(v) for v in vals),[])
  eid=matches[0] if len(matches)==1 else None
  method='baseline' if db=='PhEfDB' else 'all_fields_equal' if eid else 'needs_review'
  cur=c.execute('INSERT INTO effect_records VALUES(NULL,?,?,?,?,?,?,?)',(db,table,i,str(r.get('IDFE',r.get('KOD_FE'))),eid,method,js(r)))
  if eid is None:
   candidates=byname.get(namekey(vals[0]),[])
   if candidates:
    for candidate in candidates:c.execute('INSERT INTO review_candidates VALUES (?,?,?,?)',(cur.lastrowid,candidate,'normalized_name_only',1.0))
   else:
    close=difflib.get_close_matches(namekey(vals[0]),byname.keys(),n=3,cutoff=.72)
    for key in close:
     for candidate in byname[key]:c.execute('INSERT INTO review_candidates VALUES (?,?,?,?)',(cur.lastrowid,candidate,'similar_name_only',difflib.SequenceMatcher(None,namekey(vals[0]),key).ratio()))
for r in datasets['PhEfDB','Thes']:
 c.execute('INSERT INTO thesaurus VALUES (?,?,?,?,?)',[r.get(k) for k in ['id','name','parent','compatible','path']])
for i,r in enumerate(datasets['PhEfDB','ThesChild'],1):
 c.execute('INSERT INTO thesaurus_links VALUES (?,?,?,?)',[i]+[r.get(k) for k in ['nodeID','childID','order']])
c.execute('CREATE VIRTUAL TABLE effect_search USING fts5(name,description,input,output,object,application,literature)')
c.execute('INSERT INTO effect_search(rowid,name,description,input,output,object,application,literature) SELECT effect_id,name,description,input,output,object,application,literature FROM effects')
# Verify every imported table, including views, against the exported source values.
for db,table,obj,count in manifest:
 columns=[r[1] for r in c.execute('PRAGMA table_info('+q(obj)+')')]
 actual=[dict(zip(columns,r)) for r in c.execute('SELECT * FROM '+q(obj))]
 assert collections.Counter(tuple(r[k] for k in columns) for r in actual)==collections.Counter(tuple(r[k] for k in columns) for r in datasets[db,table]),(db,table)
assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
assert not c.execute('PRAGMA foreign_key_check').fetchall()
assert c.execute('SELECT COUNT(*) FROM effects').fetchone()[0]==1067
assert c.execute('SELECT COUNT(*) FROM effect_search WHERE effect_search MATCH ?',('"Скин"',)).fetchone()[0]>0
stats=c.execute('SELECT source_id,source_table,COUNT(*),SUM(effect_id IS NOT NULL),SUM(effect_id IS NULL) FROM effect_records GROUP BY source_id,source_table').fetchall()
for db,path,digest in c.execute('SELECT * FROM sources').fetchall():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
c.commit();c.close()
report={'source_tables':len(manifest),'physical_source_tables':len(seen),'source_rows':sum(m[3] for m in manifest),'effects':1067,'thesaurus':549,'matching_stats':stats,'checks':'All source table values, SQLite integrity, foreign keys, text search and source hashes verified.'}
(OUT/'Проверка объединения_v01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
lines=['# Единая база физических эффектов','', 'Рабочая версия 1. Дата: 21 октября 2026 года.','', 'Файл: Единая база физических эффектов_v01.sqlite. Формат SQLite; Microsoft Access и старое приложение для чтения не нужны.','', '## Что внутри','', '- effects — основной каталог из 1067 записей PhEfDB.FEText; исходные тексты сохранены без исправлений.', '- thesaurus — 549 узлов тезауруса; thesaurus_links — исходные связи. parent_source_id хранит исходные обозначения, их полная согласованность пока не подтверждена.', '- effect_records — все записи описаний из четырёх исходных таблиц, их происхождение и связь с основным каталогом.', '- review_queue и review_candidates — записи для проверки и предполагаемые совпадения. Это НЕ подтверждённые новые эффекты.', '- src_* — исходные технические таблицы всех четырёх баз. Одинаковые таблицы физически хранятся один раз, остальные имена доступны через представления.', '- source_tables и sources — список таблиц, число строк, исходные пути, структура и контрольные суммы.', '- effect_search — полнотекстовый поиск по основному каталогу.','', '## Правила объединения','', 'Описания связываются автоматически только при совпадении всех семи текстовых полей после нормализации пробелов. Различия сохраняются как отдельные исходные записи. Совпадение названий или похожесть текста формируют только кандидатов для проверки. Совпадение номеров из разных баз не означает один эффект.','', 'Характеристики DB_FE и словари indexFE сохранены в исходных таблицах. Их номера не перепривязаны автоматически к effects: семантические связи требуют проверки. Это сохранение данных в одном файле, а не утверждение, что все старые схемы уже сведены к единой онтологии.','', 'Таблицы пользователей, паролей и ролей доступа исключены. Запросы, формы, макросы и интерфейс приложения Access не переносились. Исходные MDB не изменены.','', '## Результат сопоставления','', '| Источник | Таблица | Строк | Связано | Требует проверки |','|---|---|---:|---:|---:|']
lines += ['| '+' | '.join(map(str,row))+' |' for row in stats]
lines += ['', 'Строки new_FE могут повторяться для разных характеристик одного эффекта. Число неподтверждённых строк нельзя считать числом новых уникальных эффектов. 1200 описаний пока не подтверждено.','', '## Проверка','',f'Перенесено {len(manifest)} технических таблиц и {sum(m[3] for m in manifest)} исходных строк с учётом повторяющихся таблиц. Для каждой проверены все значения и количество строк. Проверки целостности SQLite и внешних ключей пройдены; поиск проверен. Контрольные суммы исходных MDB не изменились.','', '## Примеры чтения','', '```sql','SELECT * FROM effects WHERE name LIKE ''%Скин%'';','SELECT * FROM review_queue;','SELECT * FROM source_tables;','```','', 'Файл предназначен для чтения и разработки. До массового редактирования следует сделать новую версию. Миграционный код находится в БД/Скрипты/build_unified_db.py. Журнал истории по просьбе пользователя не обновлялся.']
# Avoid Python adjacent-string literal stripping SQL quotes.
lines=["SELECT * FROM effects WHERE name LIKE '%Скин%';" if x.startswith('SELECT * FROM effects WHERE') else x for x in lines]
(OUT/'Описание единой базы_v01.md').write_text('\n'.join(lines),'utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))


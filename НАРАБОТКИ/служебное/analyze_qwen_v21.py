import pathlib,zipfile,json,collections,re,statistics,sys,shutil
root=pathlib.Path.cwd()/'НАРАБОТКИ'
src=root/'Комплект v21 Lite для ПК руководителя'
sys.path.insert(0,str(src/'app'))
from unified import normalize_title,names,deduplicate
from retrieval21 import validate21
from validation import lemma,tokens
z=zipfile.ZipFile(r'C:/Users/rpden/Downloads/Telegram Desktop/results.zip')
dest=root/'Экспертный тест RAG_v21_результаты Qwen'
for n in z.namelist():
 p=(dest/n).resolve()
 assert p.is_relative_to(dest.resolve())
 if n.endswith('/'):p.mkdir(parents=True,exist_ok=True)
 else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
plan=json.loads((src/'data/v20.json').read_text(encoding='utf8'))
cat=json.loads((src/'data/catalog.json').read_text(encoding='utf8'))['effects']
mapping={(s['record_key'].partition(':')[0],str(s['number'])):r['id'] for r in cat for s in r['sources'] if s['source'].startswith('Эксперт/')}
records={p.stem:json.loads(p.read_text(encoding='utf8')) for p in dest.glob('results/*/v21/*.json') if p.stem not in ('configuration','status')}
def term(s):return tuple(lemma(t.group()) for t in tokens(s))
def aliases(card):return {normalize_title(a) for a in [card['name'],*names(card)]}
counts=collections.Counter(); rows=[]; reasons=collections.Counter(); timings=[]; modeltime=[]; searchtime=[]; recovered_status=collections.Counter()
for r in plan:
 pid=r['patent'];d=records[pid]
 if 'error' in d:counts['errors']+=1;continue
 old={x['proposed_id'] for x in d['results'] if x.get('proposed_id')}
 payload=json.loads(d['request']['messages'][-1]['content']);source=payload.get('source') or {k:v for k,v in payload.items() if k!='cards'};cards=payload['cards']
 gold={mapping[(pid,str(e['number']))] for e in r['expert']}
 original=json.loads(d['raw']['message']['content'])['findings']
 if not original:counts['empty']+=1
 cnt=collections.Counter(); repaired=[]; rawids=set(); namesids=set(); changed=[]
 for item in original:
  item=dict(item);counts['raw_findings']+=1
  key=item.get('id','');feature=item.get('feature','');name=item.get('name','')
  if key in cards:rawids.add(key)
  if feature in cards and not key:counts['id_in_feature_blank']+=1
  if not key:counts['empty_id']+=1
  candidates=[k for k,c in cards.items() if normalize_title(name) in aliases(c) or term(name) in {term(a) for a in [c['name'],*names(c)]}]
  if len(candidates)==1:namesids.add(candidates[0])
  repaired_key=key
  if len(candidates)==1 and key!=candidates[0]:
   repaired_key=candidates[0];counts['resolved_by_name']+=1
  if feature in cards and repaired_key==feature:item['feature']=''
  if repaired_key in cards:
   if repaired_key!=key:changed.append((key,repaired_key,name,feature))
   item['id']=repaired_key
   # canonical name only with exact normalized alias resolution; keep malformed otherwise
   if repaired_key in candidates:item['name']=cards[repaired_key]['name']
  repaired.append(validate21(item,source,cards))
 new={x['proposed_id'] for x in repaired if x.get('proposed_id')}
 counts.update(dict(gold=len(gold),original_matches=len(old&gold),original_found=len(old),retrieved=len(gold&cards.keys()),raw_id_matches=len(rawids&gold),name_matches=len(namesids&gold),recovered_matches=len(new&gold),recovered_found=len(new),new_gold=len((new-old)&gold),lost_gold=len((old-new)&gold)))
 for x in d['results']:reasons[(x['status'],x.get('reason'))]+=1
 for x in repaired:recovered_status[x['status']]+=1
 rows.append(dict(patent=pid,gold=sorted(gold),v21_matches=sorted(old&gold),in_candidates=sorted(gold&cards.keys()),model_names=sorted(namesids&gold),raw_id_matches=sorted(rawids&gold),repaired_matches=sorted(new&gold),repaired_added=sorted((new-old)&gold),repaired_removed=sorted((old-new)&gold),changed=changed,seconds=d['total_seconds']))
 timings.append(d['total_seconds']); modeltime.append(d['model_seconds']);searchtime.append(d['search_seconds'])
print(counts)
print('reasons',reasons)
print('repaired status',recovered_status)
print('time',sum(timings),statistics.mean(timings),statistics.median(timings),sum(modeltime),sum(searchtime),min(timings),max(timings))
print('improved examples',[(x['patent'],x['repaired_added']) for x in rows if x['repaired_added']])
print('patent no match',sum(not x['v21_matches'] for x in rows),sum(not x['repaired_matches'] for x in rows))
(dest/'Анализ_Qwen_v21.json').write_text(json.dumps(dict(counts=counts,reasons=[{'status':k[0],'reason':k[1],'count':v} for k,v in reasons.items()],time=dict(total=sum(timings),mean=statistics.mean(timings),median=statistics.median(timings),model=sum(modeltime),search=sum(searchtime)),rows=rows),ensure_ascii=False,indent=2),encoding='utf8')


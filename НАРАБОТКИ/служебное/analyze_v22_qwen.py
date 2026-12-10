import json,pathlib,zipfile,collections,statistics
p=pathlib.Path.cwd()/'НАРАБОТКИ'; dst=p/'Экспертный тест RAG_v22_результаты Qwen'; dst.mkdir(exist_ok=True)
z=zipfile.ZipFile(r'C:/Users/rpden/Downloads/Telegram Desktop/ollama_qwen4-35b-a3b_latest_d7df0f3f65.zip')
for n in z.namelist():
 f=(dst/n).resolve();assert f.is_relative_to(dst.resolve())
 if n.endswith('/'):f.mkdir(parents=True,exist_ok=True)
 else:f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(n))
plan=json.loads((p/'Комплект v22 для ПК руководителя/data/v20.json').read_text(encoding='utf8'))
cat=json.loads((p/'Комплект v22 для ПК руководителя/data/catalog.json').read_text(encoding='utf8'))['effects']
mapping={(s['record_key'].partition(':')[0],str(s['number'])):r['id'] for r in cat for s in r['sources'] if s['source'].startswith('Эксперт/')}
catalog={c['id']:c for c in cat}
counts=collections.Counter(); groups=collections.defaultdict(collections.Counter); extra=[]; missed=[]; times=[]; rows=[]
for row in plan:
 pid=row['patent'];f=next(dst.glob('*/v22-rag/'+pid+'.json'));d=json.loads(f.read_text(encoding='utf8')); gold={mapping[(pid,str(e['number']))] for e in row['expert']}
 found={r['proposed_id']:r for r in d['results'] if r.get('proposed_id')}; raw=set(d['selected_ids']); cand=set(d['candidate_ids'])
 counts.update(gold=len(gold),hit=len(gold&found.keys()),found=len(found),cand=len(gold&cand),raw=len(gold&raw),raw_total=len(raw),errors=bool(d.get('error')))
 counts['all' if gold and gold<=found.keys() else 'partial' if gold&found.keys() else 'none' if gold else 'control']+=1
 times.append(d['total_seconds'])
 for k,r in found.items():
  g=groups['match' if k in gold else 'extra'];g['total']+=1;g[r['status']]+=1
  typ=tuple(sorted(set(w['type'] for w in r['witnesses'])));g[str(typ)]+=1
  g['all_recovered']+=all(w.get('recovered') for w in r['witnesses'])
  g['any_cited']+=any(not w.get('recovered') for w in r['witnesses'])
  g['roles:'+','.join(sorted({w['role'] for w in r['witnesses']}))]+=1
  if k not in gold:extra.append(dict(patent=pid,id=k,name=r['item']['name'],status=r['status'],witnesses=r['witnesses'],evidence=r['evidence'],raw_item=r.get('raw_item'),definition=catalog[k]['search_description']))
 for k in gold-found.keys():
  missed.append(dict(patent=pid,id=k,name=catalog[k]['name'],reason='нет кандидата' if k not in cand else 'не выбран' if k not in raw else 'отклонён',record=[r for r in d['results'] if r.get('selected_id')==k]))
 rows.append(dict(patent=pid,gold=len(gold),matched=len(gold&found.keys()),accepted=len(found),extra=len(found.keys()-gold),seconds=d['total_seconds']))
print('counts',counts,'groups',dict(groups))
print('time',sum(times),statistics.mean(times),statistics.median(times),min(times),max(times))
print('missed',[(x['patent'],x['name'],x['reason']) for x in missed])
print('extra repeat',collections.Counter(x['name'] for x in extra).most_common(15))
print('extra top',sorted(rows,key=lambda r:-r['extra'])[:8])
(dst/'Анализ_RAG_v22.json').write_text(json.dumps(dict(counts=counts,groups=groups,extra=extra,missed=missed,rows=rows),ensure_ascii=False,indent=2),encoding='utf8')
for x in extra[:30]:
 print(x['patent'],x['name'],x['status'],[(w['quote'],w['type'],w.get('recovered')) for w in x['witnesses']])

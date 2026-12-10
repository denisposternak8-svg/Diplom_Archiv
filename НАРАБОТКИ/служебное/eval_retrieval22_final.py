import pathlib,sys,json,time,torch
p=pathlib.Path.cwd()/'НАРАБОТКИ/Комплект v22 для ПК руководителя'
sys.path.insert(0,str(p/'app'))
from retrieval22 import Retriever21
from architecture22 import request,full_chunks
from pipeline import expert_mapping
torch.set_num_threads(2)
r=Retriever21(str(p/'runtime/e5')); plan=json.loads((p/'data/v20.json').read_text(encoding='utf8')); m=expert_mapping()
out=[];start=time.monotonic()
previous=json.loads((p.parent/'Экспертный тест RAG_v21_результаты Qwen'/'RAG_v22_поиск.json').read_text(encoding='utf8'))
target=p.parent/'Экспертный тест RAG_v21_результаты Qwen'/'RAG_v22_final_поиск.json'
indices=[x['index']-1 for x in previous if x['hits']<x['gold']]+[x['index']-1 for x in previous if x['hits']==x['gold']]
for j in indices:
 i=j+1;row=plan[j]
 t=time.monotonic();src,cards=r.prepare(row['source'],row['full_text']); gold={m[(row['patent'],e['number'])] for e in row['expert']}
 chunks=full_chunks(row['full_text'],row['field'])
 unique={k:v for c in chunks for k,v in c['sentences'].items()}
 assert ''.join(''.join(row['full_text'].split()))==''.join(''.join(unique[k].split()) for k in sorted(unique,key=int))
 req=request(src,'test',cards)
 x=dict(index=i,patent=row['patent'],gold=len(gold),hits=len(gold&cards.keys()),candidates=list(cards),seconds=round(time.monotonic()-t,2),chunks=len(chunks),prompt_chars=len(req['messages'][-1]['content']))
 assert set(previous[j]['candidates'])<=set(cards), 'candidate regression '+row['patent']
 out.append(x);print(i,x['hits'],x['gold'],len(cards),x['chunks'],x['seconds'],flush=True)
 target.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('done',sum(x['hits'] for x in out),sum(x['gold'] for x in out),sum(x['chunks'] for x in out),sum(x['seconds'] for x in out))


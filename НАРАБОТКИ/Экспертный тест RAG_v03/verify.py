"""Проверка извлечения до поиска кандидатов FEText. Запуск с JSON протокола v02."""
from pathlib import Path
import csv,json,re,sys,html
from functools import lru_cache
import pymorphy3
root=Path(__file__).resolve().parent
catalog=list(csv.DictReader((root.parent/'Экспертный тест RAG_v01/physical_effect_rag-main/data/parsed_effects.csv').open(encoding='utf-8-sig')))
morph=pymorphy3.MorphAnalyzer()
@lru_cache(maxsize=60000)
def lemma(word):return morph.parse(word)[0].normal_form
def words(text):
 return {lemma(w) for w in re.findall(r'[а-яёa-z]+',text.lower()) if len(w)>2} - {'это','для','при','или','как','его','который','под','над','начать'}
def overlap(a,b):return len(a & b)/len(a) if a else 0
index=[(r,*(words(r[k]) for k in ['name','input_params','object','output_params'])) for r in catalog]
def candidates(item):
 if 'name' in item:
  q=words(item['name'])
  scored=[(len(q&n)/len(q|n) if q|n else 0,r) for r,n,*_ in index]
 else:
  a,b,c=[words(item[k]) for k in ['input','object','change']]
  scored=[]
  for r,n,i,o,y in index:
   scores=[overlap(a,i),overlap(b,o),overlap(c,y)]
   if min(scores)>0:scored.append((sum(scores)/3,r))
 return [{'id':r['id'],'name':r['name'],'lexical_score':round(s,3)} for s,r in sorted(scored,key=lambda t:-t[0])[:3] if s>=0.45]
def evaluate(record):
 source=json.loads(record['request']['messages'][-1]['content'])['sentences']
 result=[]
 for group,items in record['checked'].items():
  seen=set()
  for item in items:
   refs=item.get('ids',[])
   quotes=[source[str(i)] for i in refs if str(i) in source]
   fields=['name'] if group=='mentions' else ['input','object','change']
   key=tuple(frozenset(words(item[k])) for k in fields)
   if key in seen:continue
   seen.add(key)
   if not refs or len(quotes)!=len(refs):status='Ошибочная ссылка'
   elif group=='mentions':
    status='Название есть в тексте, тип требует проверки' if any(item['name'].casefold() in q.casefold() for q in quotes) else 'Название не найдено дословно'
   else:
    supports=[max((min(overlap(words(item[k]),words(q)) for k in fields) for q in quotes),default=0)]
    status='Есть слова всех трёх полей в одном предложении, связь требует проверки' if supports[0]>=0.6 else 'Недостаточно опоры для трёх полей в одном предложении'
   eligible=status.startswith(('Есть слова','Название есть'))
   result.append({'type':group,**{k:item[k] for k in fields},'ids':refs,'quotes':quotes,'status':status,'candidates':candidates(item) if eligible else [],'confirmed_idfe':None})
 return result
def process(file):
 d=json.loads(file.read_text(encoding='utf8'));return dict(patent=d['patent'],model_status=d['status'],findings=evaluate(d))
if __name__=='__main__':
 old=root.parent/'Экспертный тест RAG_v02'
 files=[Path(a) for a in sys.argv[1:]] or sorted(old.glob('RU*.json'))
 report=['<!doctype html><meta charset=utf-8><style>body{font:16px system-ui;max-width:960px;margin:auto}blockquote{color:#345}</style><h1>Проверка извлечения до поиска IDFE</h1><p>Повторная обработка сохранённых ответов Bonsai. Рабочий режим — без подсказок. Ответы RAG приведены для проверки отказов.</p>']
 for f in files:
  record=process(f)
  (root/f.name).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
  report.append('<h2>'+html.escape(f.stem)+'</h2>')
  for x in record['findings']:
   report.append('<p><b>'+html.escape(x.get('name') or ' → '.join(x[k] for k in ['input','object','change']))+'</b><br>'+html.escape(x['status'])+'</p><blockquote>'+html.escape(' '.join(x['quotes']))+'</blockquote><p>Кандидаты: '+html.escape(', '.join(t['id']+' '+t['name'] for t in x['candidates']) or 'нет')+'</p>')
 (root/'Отчёт.html').write_text('\n'.join(report),encoding='utf8')

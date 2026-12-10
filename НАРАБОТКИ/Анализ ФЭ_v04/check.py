from core import *
import urllib.request,time,collections
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
out=Path(__file__).parent
cards=read(RUN/'cards_snapshot.json')
labels=read(ROOT/'НАРАБОТКИ/Обучающий набор/Подготовка Bonsai_v01/Карточки_50.json')
report=['# Проверка настройки Bonsai 9B','','Поиск по неизменённому извлечению, максимум 12 кандидатов. Числа — позиции предварительного IDFE; прочерк означает отсутствие.','','|Патент|Раздел|IDFE|Ранее|Теперь|','|---|---|---|---|---|']
def position(cs,id):return next((i for i,c in enumerate(cs,1) if str(c['IDFE'])==id),'—')
total=[0,0,0]
for lab in labels:
 if lab['decision']!='described':continue
 files=list((RUN/'Результаты').glob('*_'+lab['patent_id']+'.json'))
 if not files:continue
 for w in read(files[0])['windows']:
    if w['field']!=lab['field'] or not all(q in w['text'] for q in lab['quotes']) or 'presented_candidates' not in w:continue
    a,b=[position(cs,lab['IDFE']) for cs in (w['presented_candidates'],shortlist(w['extraction'],cards))]
    report.append(f"|{lab['patent_id']}|{w['field']}|{lab['IDFE']}|{a}|{b}|");total[0]+=1;total[1]+=a!='—';total[2]+=b!='—'
report.append(f'\nПредварительный IDFE среди кандидатов: {total[1]}/{total[0]} ранее, {total[2]}/{total[0]} теперь. Это примеры разработки.')
(out/'Сравнение.md').write_text('\n'.join(report),encoding='utf8')
if '--offline' in __import__('sys').argv:
    saved=out/'Ответ_9B.json'
    if saved.exists():
        raw=read(saved)['response']['choices'][0]['message']['content']
        with (out/'Сравнение.md').open('a',encoding='utf8') as f:
            f.write('\n\nНа прежнем списке кандидатов RU2191942C2 старый ответ 772. Новый ответ модели: '+raw)
    raise SystemExit
w=read(next((RUN/'Результаты').glob('002_*')))['windows'][0];attempt=w['attempts'][-1];payload=attempt['request'];payload['messages'][0]['content']=PROMPT
req=urllib.request.Request('http://127.0.0.1:8087/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
start=time.time()
with urllib.request.urlopen(req,timeout=600) as res:reply=json.load(res)
raw=reply['choices'][0]['message']['content']
(out/'Ответ_9B.json').write_text(json.dumps(dict(seconds=time.time()-start,request=payload,response=reply),ensure_ascii=False,indent=2),encoding='utf8')
with (out/'Сравнение.md').open('a',encoding='utf8') as f:f.write('\n\nНа прежнем списке кандидатов RU2191942C2 старый ответ 772. Новый ответ модели: '+raw)
print(total,raw)

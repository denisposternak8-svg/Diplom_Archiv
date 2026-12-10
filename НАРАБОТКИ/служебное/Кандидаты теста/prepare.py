from pathlib import Path
import csv,re,json,html,hashlib,collections
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Кандидаты_50_v01'
RAW=ROOT/'БД/Кандидаты контрольного теста/Кандидаты_50_v01'
for p in [OUT,OUT/'Карточки',RAW]:p.mkdir(parents=True,exist_ok=True)
source=ROOT/'БД/Проверка приложения/Исходные данные/patentsF01_F02.csv'
cards=json.loads((ROOT/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json').read_text(encoding='utf-8'))
byid={c['IDFE']:c for c in cards}
groups={
 'Пьезоэффект':(r'пьезоэлектр|пьезоэффект',['26','244']),
 'Пельтье':(r'пельтье',['297']),
 'Зеебек':(r'зеебек',['307']),
 'Индукция':(r'электромагнитн.{0,15}индукц|индукционн.{0,15}нагрев',['14','13']),
 'Кавитация':(r'кавитац',['197','199']),
 'Скин-эффект':(r'скин[ -]эффект',['1','129']),
 'Эффекты Джоуля':(r'джоул.{0,10}ленц|джоуля[ -]томсон',['66','205'])}
csv.field_size_limit(10000000)
pools=collections.defaultdict(list);neutral=[];total=0
def norm(s):return re.sub(r'\W+','',s.lower().replace('ё','е'))
for r in csv.DictReader(source.open(encoding='utf-8-sig',newline='')):
 total+=1
 text='\n'.join(r.get(k,'') for k in ['title','abstract','description','claims'])
 hits=[]
 for g,(pat,ids) in groups.items():
  if re.search(pat,text,re.I):
   hits.append(g)
   score=10*bool(re.search(pat,r['title'],re.I))+5*bool(re.search(pat,r['abstract'],re.I))+min(len(re.findall(pat,text,re.I)),10)
   pools[g].append((score,r))
 if not hits and 500<len(r['abstract'])<2500 and len(r.get('description',''))>1000:neutral.append(r)
selected=[];seen=set();titles=set();abstracts=set()
def add(r,g,kind,score):
 key=norm(r['title']);a=norm(r['abstract'])
 if r['patent_id'] in seen or key in titles or a in abstracts:return False
 selected.append({'record':r,'group':g,'selection':kind,'score':score});seen.add(r['patent_id']);titles.add(key);abstracts.add(a);return True
for g in groups:
 n=0;target=2 if g=='Скин-эффект' else 8 if g=='Пьезоэффект' else 5
 for score,r in sorted(pools[g],key=lambda x:(-x[0],x[1]['patent_id'])):
  if add(r,g,'Заметное упоминание',score):n+=1
  if n==target:break
 assert n==target,(g,n)
weak=[]
for g in groups:
 pat=groups[g][0]
 for score,r in pools[g]:
  if not re.search(pat,r['abstract']+' '+r['title'],re.I):
   d=r.get('description','');m=re.search(pat,d,re.I)
   prior=bool(m and re.search(r'известн|аналог|уровн.{0,12}техник|прототип',d[max(0,m.start()-1500):m.start()],re.I))
   weak.append((int(prior),score,g,r))
n=0
for prior,score,g,r in sorted(weak,key=lambda x:(-x[0],x[1],x[3]['patent_id'])):
 if add(r,g,'Упоминание в описании — проверить контекст',score):n+=1
 if n==10:break
n=0
for r in neutral:
 if add(r,'Без ключевых слов выбранных групп','Контрольный кандидат — отсутствие эффекта не установлено',0):n+=1
 if n==5:break
assert len(selected)==50
index=['# 50 патентов для ручной проверки','',
'Версия 01 · 19 ноября 2026 года','',
'Это кандидаты для будущего контрольного теста, а не размеченный эталон. Модель не запускалась. Сначала прочитай фрагменты и исходный текст, затем заполни поля проверки в карточке. Предлагаемые IDFE — поисковые гипотезы: их нужно подтвердить по входу, объекту и выходу. В одном документе допустимо несколько эффектов.','',
'## Как проверять','',
'1. Открой карточку по ссылке ниже и посмотри реферат и найденные фрагменты.',
'2. Открой сохранённый полный текст. Проверь, относится ли фрагмент к заявленному решению, к аналогу, общему объяснению или проблеме, которую устраняют.',
'3. Укажи точную цитату, раздел и позиции символов. Выдели входное воздействие, объект и выходное воздействие. Сопоставь с карточкой FEText.',
'4. Заполни статус: «подтверждено», «сведений недостаточно», «только упоминание», «соответствие спорное» или «проверено — выбранный эффект не применяется». Последний статус относится к конкретному эффекту, а не ко всем возможным эффектам документа.',
'5. Для дополнительного эффекта скопируй блок проверки. Спорные ответы вынеси руководителю.','',
'Статусы, IDFE и ответы оставлены пустыми. Набор ещё не разделён на настройку и независимую проверку: это сделаем после твоей разметки с учётом похожих документов и патентных семейств.','',
'## Состав и происхождение','',
f'Просмотрено {total} строк локального CSV. Выбрано 50 различных patent_id без точных повторов названий и рефератов: 35 с заметными упоминаниями, 10 со сложным контекстом, 5 без ключевых слов этих семи групп. Последние пять не считаются заведомо отрицательными. Проверка патентных семейств и смысловых дублей ещё нужна. Выборка целевая, не случайная и не подходит для оценки распространённости эффектов во всём корпусе.','',
'Полные исходные записи вынесены в БД/Кандидаты контрольного теста/Кандидаты_50_v01. В карточках есть ссылки на локальные тексты и исходные страницы патентов. Интернет-страницы в этом этапе не проверялись. Поля CSV сохранены как получены; наличие поля description не гарантирует полноту официальной публикации.','',
'В файле «Справочник выбранных эффектов.md» приведены точные поля карточек FEText. Не назначай IDFE только по похожему названию.','',
'## Список кандидатов','', '| № | Патент и карточка | Группа поиска | Причина отбора |','|---|---|---|---|']
manifest=[]
for i,item in enumerate(selected,1):
 r=item['record'];pid=r['patent_id'];g=item['group'];stem=f'{i:02d}_{pid}';full=RAW/(stem+'.txt');card=OUT/'Карточки'/(stem+'.md')
 sections={k:r.get(k,'') for k in ['abstract','description','claims']}
 snippets=[]
 pat=groups[g][0] if g in groups else None
 if pat:
  for field,text in sections.items():
   for m in re.finditer(pat,text,re.I):
    start=max(0,m.start()-350);end=min(len(text),m.end()+650)
    if any(s['field']==field and start<s['end'] for s in snippets):continue
    snippets.append({'field':field,'start':start,'end':end,'text':text[start:end]})
    if sum(s['field']==field for s in snippets)>=3:break
 raw=['Патент: '+pid,'Название: '+r['title'],'URL: '+r['url'],'Источник: локальный patentsF01_F02.csv','Позиции фрагментов в карточке — смещения в исходном поле CSV, начало 0, конец не включён.','']
 for field,text in sections.items():raw+=['===== '+field+' =====',text,'']
 full.write_text('\n'.join(raw),encoding='utf-8')
 (RAW/(stem+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
 c=[f'# {i:02d} {pid}', '',r['title'],'',f'Группа поиска: **{g}**. Причина отбора: {item["selection"]}.','',
 f'[Полный сохранённый текст]({full.as_posix()}) · [Страница патента]({r["url"]})','',
 '## Предполагаемые карточки FEText','']
 if g in groups:
  for id in groups[g][1]:
   ref=byid[id];c+=[f'**IDFE {id} — {ref["name"]}**','', 'Вход: '+ref['textInp'],'','Объект: '+ref['textObj'],'','Выход: '+ref['textOut'],'']
 else:c+=['Не предложены. Найди соответствие самостоятельно, если описание эффекта имеется.','']
 c+=['## Реферат','',r['abstract'],'','## Фрагменты для первичного просмотра','']
 if not snippets:c+=['По заданным ключевым словам фрагменты не найдены. Это не доказывает отсутствие физических эффектов. Проверь полный текст.','']
 for sn in snippets:c +=[f'### {sn["field"]} символы {sn["start"]}–{sn["end"]}','',sn['text'],'']
 c+=['## Проверка пользователем','',
 '- Проверено кем и когда: ', '- Статус: ', '- Подтверждённый IDFE и название: ', '- Входное воздействие: ', '- Объект: ', '- Выходное воздействие: ', '- Точная цитата: ', '- Раздел и позиции цитаты: ', '- Контекст — решение / аналог / общее объяснение / недостаток: ', '- Достаточно ли сведений для однозначного сопоставления: ', '- Есть ли другие эффекты: ', '- Вопрос руководителю или причина сомнений: ','',
 'Не подменяй физический результат технической целью вроде «повышение экономичности». Если вход, объект или выход не раскрыты, отметь недостаток сведений.','']
 card.write_text('\n'.join(c),encoding='utf-8')
 index.append(f'| {i:02d} | [{pid} — {r["title"]}](Карточки/{stem}.md) | {g} | {item["selection"]} |')
 manifest.append({'number':i,'patent_id':pid,'title':r['title'],'url':r['url'],'group':g,'selection':item['selection'],'suggested_IDFE':groups[g][1] if g in groups else [],'snippets':snippets,'card':str(card),'source_text':str(full),'source_sha256':hashlib.sha256(full.read_bytes()).hexdigest(),'review':{'status':'','IDFE':None,'input':'','object':'','output':'','evidence':'','reviewer':'','notes':''}})
(OUT/'НАЧНИ ЗДЕСЬ.md').write_text('\n'.join(index),encoding='utf-8')
(OUT/'Реестр кандидатов.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
refs=['# Карточки FEText для проверки кандидатов','','Поля перенесены из разобранного FEText.xml. Названия и формулировки сохранены. Прямой и обратный пьезоэффекты, а также гидродинамическая и акустическая кавитация требуют раздельного выбора.','']
for id in dict.fromkeys(id for _,ids in groups.values() for id in ids):
 c=byid[id];refs +=[f'## IDFE {id} {c["name"]}','','Описание: '+c['text'],'','Вход: '+c['textInp'],'','Объект: '+c['textObj'],'','Выход: '+c['textOut'],'']
(OUT/'Справочник выбранных эффектов.md').write_text('\n'.join(refs),encoding='utf-8')
print(OUT);print(collections.Counter(x['group'] for x in manifest));print('CARDS',len(list((OUT/'Карточки').glob('*.md'))));print('RAW',RAW)

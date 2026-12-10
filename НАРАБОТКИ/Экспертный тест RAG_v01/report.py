from pathlib import Path
from html import escape
import json
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
def pre(s):return '<pre>'+escape(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,indent=2))+'</pre>'
expert=read(root/'expert.json')
body=['<!doctype html><meta charset=utf-8><title>Извлечение физических эффектов</title><style>body{font:16px/1.5 system-ui;max-width:1000px;margin:32px auto;padding:0 15px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f6;padding:12px}details{margin:10px 0}h2{border-top:2px solid #467;padding-top:12px}</style><h1>Экспертные патенты. Парная проверка извлечения</h1><p>71 запись с номером патента. В 68 указаны названия эффектов, одна помечена «без ФЭ», ещё две требуют уточнения. В пилоте анализируется один заранее выбранный фрагмент описания на документ. Ответы экспертов используются только для сравнения. Цитата проверяется на точное вхождение, смысл механизма оценивается отдельно.</p>']
body.append('<h2>Итог пилота на Bonsai 2 9B</h2><p>Завершено шесть сохранённых ответов с лексическим поиском и шесть с исходным поиском Андрияновой. Сравнивались одинаковые фрагменты трёх документов. В авторской RAG все три базовых ответа прошли программную проверку полей. Экспертная интерпретация при этом не воспроизведена полностью ни в одном документе.</p><ul><li>RU2439586C1. Модель выделила инерционное движение трубки. В экспертной карточке указан механизм взаимодействия Ван-дер-Ваальса. Инструкция с цитатами дала пустой список при обоих способах поиска.</li><li>RU2439636C1. Модель верно связала импульсы напряжения с формированием доменов. Это частичный результат. Краевой механизм и преобразование частоты как отдельные эффекты не выделены. Инструкция с цитатами вернула пустой список.</li><li>RU2420562C1. Ответы сосредоточены на формировании покрытия. При лексическом поиске дословно подтверждены две из трёх цитат. В исходной RAG ответ с цитатами достиг лимита 700 токенов до завершения JSON. Это ошибка формата, её нельзя учитывать как отсутствие эффекта.</li></ul><p>Ближайшая проверка — разрешить модели указывать номера предложений вместо копирования длинных цитат и подобрать окна по нескольким фрагментам описания. Отдельно учитывать найденный механизм, совпадение с экспертом и сбой формата. Проценты точности для всего массива по этим данным не определены.</p>')
for pat in ['RU2439586C1','RU2439636C1','RU2420562C1']:
 d=read(root/(pat+'.json'));labels=next(x for x in expert if x['patent']==pat)
 body.append(f'<h2>{pat}</h2><a href="{escape(d["url"],quote=True)}">Полное описание публикации</a><p>'+('Пример разработки' if d['split']=='development' else 'Отложенный пример')+'</p>')
 body.append('<p>Экспертные эффекты: '+escape(', '.join(e['number']+' '+e['name'] for e in labels['effects']))+'</p>')
 body.append('<details><summary>Экспертная карточка</summary>'+''.join('<p><b>'+escape(k)+'</b> '+escape(' '.join(v))+'</p>' for k,*v in labels['rows'])+'</details>')
 body.append('<details><summary>Полное описание из публикации</summary>'+''.join('<p>'+escape(v)+'</p>' for v in d['paragraphs'])+'</details>')
 for prefile,config in [('','Bonsai 2 9B, лексический поиск'),('original_','Bonsai 2 9B, исходный поиск E5/LanceDB')]:
  for v,title in [('author','Авторская инструкция'),('grounded','Инструкция с цитатами')]:
   f=root/f'{prefile}{pat}_{v}.json'
   if not f.exists():continue
   x=read(f);body.append('<h3>'+config+' · '+title+'</h3>')
   body.append(f'<p>Время {x["seconds"]} с. <a href="{f.name}">Протокол JSON</a></p>')
   body.append('<details><summary>Что получила модель</summary>'+pre(x.get('prompts') or x['request']['messages'])+'</details>')
   if prefile:
    r=x['result'];val=r.get('parsed') or r.get('raw') or r.get('debug',{}).get('raw_result') or r
    quotes=r.get('quote_checks')
   else:
    val=x.get('parsed') or x['response']['choices'][0]['message']['content'];quotes=x.get('quote_checks')
   body.append(pre(val))
   if v=='grounded':body.append('<p>Дословность цитат по порядку: '+escape(str(quotes))+'</p>')
(root/'Отчёт.html').write_text('\n'.join(body),encoding='utf8')




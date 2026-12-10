from pathlib import Path
p=Path('НАРАБОТКИ/Комплект v22 для ПК руководителя')
s=(p/'app/index21.html').read_text(encoding='utf-8-sig')
s=s.replace('v21.1','v22-direct').replace('v21','v22-rag').replace('v22-rag · 69 патентов','v22 A · RAG (69)').replace('v22-direct · 30 патентов','v22 B · без RAG (69)').replace('Извлечение физических эффектов · v22-rag','Извлечение физических эффектов · v22')
a=s.index(" $('stats').innerHTML="); b=s.index(" const signature",a)
s=s[:a]+""" $('stats').innerHTML=[['Обработано',d.done+' / '+d.total],['RAG: нужные в кандидатах',selected==='v22-rag'?d.candidate_matched+' / '+d.target:'без RAG'],['ID до проверки',d.raw_matched+' / '+d.target],['С текстовой опорой',d.matched+' / '+d.target],['Ошибки',d.errors],['Суммарное время',time(d.seconds)]].map(x=>'<div class="stat"><strong>'+esc(x[1])+'</strong>'+esc(x[0])+'</div>').join('');
 $('note').textContent=selected==='v22-rag'?'A: 16–24 пронумерованных карточки, модель возвращает только номер и цитату. Разметка используется для оценки, не передаётся модели.':'B: весь патент разбивается на части; модель извлекает названия без карточек. Привязка к каталогу выполняется после извлечения.';
"""+s[b:]
s=s.replace("'+duration+'</p><p>'+esc(x.title)","'+duration+(x.finished?' · запросов: '+esc(x.chunk_count)+' · модель: '+time(x.model_seconds)+' · поиск/подготовка: '+time(x.search_seconds):'')+'</p><p>'+esc(x.title)")
s=s.replace('<p class="match"><b>Совпадения</b><br>',"""<p><b>Совпадения до проверки</b><br>'+names(x.raw_matches)+'</p><p class="match"><b>Совпадения с текстовой опорой</b><br>""")
(p/'app/index22.html').write_text(s,encoding='utf8')

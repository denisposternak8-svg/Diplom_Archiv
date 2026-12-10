
const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let selected=new URLSearchParams(location.search).get('test')==='v22-direct'?'v22-direct':'v22-rag', timer=null, lastSignature='', expanded=new Set();
function time(s){s=Math.max(0,Math.round(s||0));return Math.floor(s/60)+' мин '+String(s%60).padStart(2,'0')+' с'}
function names(a){return a.length?a.map(x=>esc(x.id||'ID не установлен')+' · '+esc(x.name)+(x.number?' (№ '+esc(x.number)+')':'')).join('<br>'):'—'}
function render(d){
 $('stage').textContent=(d.model?d.model+' · ':'')+d.state.stage+(d.state.patent?' · '+d.state.patent:'');
 $('error').textContent=d.state.error||'';
 $('stop').hidden=!d.state.patent&&!String(d.state.stage).includes('Загрузка');
 $('stats').innerHTML=[['Обработано',d.done+' / '+d.total],['RAG: нужные в кандидатах',selected==='v22-rag'?d.candidate_matched+' / '+d.target:'без RAG'],['ID до проверки',d.raw_matched+' / '+d.target],['С текстовой опорой',d.matched+' / '+d.target],['Ошибки',d.errors],['Суммарное время',time(d.seconds)]].map(x=>'<div class="stat"><strong>'+esc(x[1])+'</strong>'+esc(x[0])+'</div>').join('');
 $('note').textContent=selected==='v22-rag'?'A: 16–24 пронумерованных карточки, модель возвращает только номер и цитату. Разметка используется для оценки, не передаётся модели.':'B: весь патент разбивается на части; модель извлекает названия без карточек. Привязка к каталогу выполняется после извлечения.';
 const signature=JSON.stringify(d.items.map(x=>[x.patent,x.finished,x.active,x.seconds,x.error]));
 if(signature===lastSignature)return;lastSignature=signature;
 const pos=scrollY;
 $('list').innerHTML=d.items.map(x=>{
 const status=x.finished?(x.error?'Ошибка':'Выполнено'):x.active?'Обработка':'Ожидает обработки';
 const cls=x.finished?(x.error?'error':'done'):x.active?'working':'waiting';
 const duration=x.finished?time(x.seconds):x.active?'<span data-start="'+x.started+'">…</span>':'';
 const found=x.found.map(r=>esc(r.id||'—')+' · '+esc(r.name)+' · '+esc(r.status)+(r.roles.length?' · '+esc(r.roles.join(', ')):'')).join('<br>')||(x.finished?'Нет находок':'Ожидает обработки');
 return '<article class="card"><h2>'+esc(x.patent)+' ('+x.index+' из '+d.total+')</h2><p class="'+cls+'"><b>'+status+'</b> '+duration+(x.finished?' · запросов: '+esc(x.chunk_count)+' · модель: '+time(x.model_seconds)+' · поиск/подготовка: '+time(x.search_seconds):'')+'</p><p>'+esc(x.title)+'</p><p><b>Разметка</b><br>'+names(x.expert)+'</p><p><b>Модель</b><br>'+found+'</p><p><b>Совпадения до проверки</b><br>'+names(x.raw_matches)+'</p><p class="match"><b>Совпадения с текстовой опорой</b><br>'+names(x.matches)+'</p><details data-pid="'+esc(x.patent)+'"><summary>Текст, запрос, ответ и доказательства</summary><pre>Откройте для загрузки</pre></details></article>'
 }).join('');
 for(const detail of document.querySelectorAll('details[data-pid]')){
   const pid=detail.dataset.pid;if(expanded.has(pid))detail.open=true;
   const load=async()=>{try{const res=await fetch('/api/patent/'+selected+'/'+pid);const d=await res.json();detail.querySelector('pre').textContent=JSON.stringify(d,null,2)}catch(e){detail.querySelector('pre').textContent=e.message}};
   detail.ontoggle=()=>{if(detail.open){expanded.add(pid);load()}else expanded.delete(pid)};
   if(detail.open)load()
 }
 window.scrollTo(0,pos)
}
async function poll(){try{const current=selected;const res=await fetch('/api/summary/'+current);if(!res.ok)throw Error(res.status);const d=await res.json();if(current===selected)render(d)}catch(e){$('error').textContent='Не удалось обновить отчёт: '+e.message}}
function choose(test){selected=test;lastSignature='';expanded.clear();for(const t of ['v22-rag','v22-direct'])$(t).classList.toggle('active',t===test);poll()}
for(const t of ['v22-rag','v22-direct'])$(t).onclick=()=>choose(t);
$('stop').onclick=async()=>{if(confirm('Остановить прогон после текущего патента?')){await fetch('/api/stop',{method:'POST'});$('stop').disabled=true}};
setInterval(()=>{for(const el of document.querySelectorAll('[data-start]'))el.textContent=time(Date.now()/1000-Number(el.dataset.start))},1000);
choose(selected);setInterval(poll,2500)

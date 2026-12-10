import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "Единая база"
data = json.loads((root / "Единый справочник ФЭ_v05.json").read_text(encoding="utf-8"))
payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Единый справочник физических эффектов</title>
<style>body{font:16px/1.5 system-ui;background:#f3f5f4;color:#183536;margin:0}header{background:#20494a;color:white;padding:28px 5vw}main{max-width:1200px;margin:auto;padding:24px}input,select,button{font:inherit;padding:10px;border:1px solid #bbc9c5;border-radius:6px;background:white}input{width:min(100%,500px)}.bar{display:flex;gap:12px;flex-wrap:wrap;margin:14px 0}.card{background:white;border:1px solid #d7e0dc;border-radius:8px;padding:18px;margin:10px 0}h2{font-size:19px;margin:0 0 6px}.muted{color:#526c68}summary{cursor:pointer}dt{font-weight:600}dd{margin:0 0 10px;white-space:pre-wrap}button:disabled{opacity:.5}</style>
<header><h1>Единый справочник физических эффектов</h1><p id="stats"></p></header><main>
<p>Единый ID FE применяется для карточки. Номера источников сохранены в её привязках. Экспертные записи содержат определения, отличительные признаки и тип записи.</p>
<div class="bar"><input id="search" type="search" placeholder="Название, FE-ID или исходный номер"><select id="status"><option value="">Все карточки</option></select></div>
<div class="bar"><button id="prev">Назад</button><span id="count"></span><button id="next">Далее</button></div><div id="list"></div>
<script id="data" type="application/json">DATA</script>
<script>
const d=JSON.parse(document.querySelector('#data').textContent), $=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
$('stats').textContent=d.summary.cards+' карточек · '+d.summary.source_records+' исходных привязок и записей · '+d.summary.independent_definitions+' научных описания · '+d.summary.working_definitions+' рабочих описаний';
for(const s of Object.keys(d.summary.statuses))$('status').add(new Option(s,s));
let page=0; const size=25;
function render(){const q=$('search').value.trim().toLowerCase(),status=$('status').value;
 const rows=d.effects.filter(r=>(!status||r.status===status)&&(!q||[r.id,r.name,r.search_name||"",...(r.search_aliases||[]),...r.sources.flatMap(s=>[s.source+' '+s.number,s.number])].some(v=>v.toLowerCase().includes(q))));
 const pages=Math.max(1,Math.ceil(rows.length/size));page=Math.min(page,pages-1);
 $('count').textContent=rows.length+' результатов · страница '+(page+1)+' из '+pages;
 $('prev').disabled=page===0;$('next').disabled=page+1===pages;
 $('list').innerHTML=rows.slice(page*size,(page+1)*size).map(r=>'<article class="card"><h2>'+esc(r.id)+' · '+esc(r.name)+'</h2><p class="muted">'+esc(r.status)+'</p><details><summary>Описание и исходные номера ('+r.sources.length+')</summary><dl>'+[['Название для поиска',r.search_name],['Описание для поиска',r.search_description],['Отличительные признаки',r.search_features],['Источник уточнения',r.scientific_source||r.working_source],['Синонимы',(r.search_aliases||[]).join(', ')],['Статус сверки',r.scientific_review||r.working_status||r.review_category],['Исходное описание',r.description],['Вход',r.input],['Объект',r.object],['Выход',r.output],['Применение',r.application],['Литература',r.literature]].filter(x=>x[1]).map(x=>'<dt>'+esc(x[0])+'</dt><dd>'+esc(x[1])+'</dd>').join('')+'</dl><ul>'+r.sources.map(s=>'<li>'+esc(s.source)+' · № '+esc(s.number)+' · '+esc(s.relation)+'</li>').join('')+'</ul></details></article>').join('');
}
$('search').oninput=$('status').onchange=()=>{page=0;render()};$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};render();
</script></main></html>"""
(root / "Единый справочник ФЭ_v05.html").write_text(page.replace("DATA", payload), encoding="utf-8")

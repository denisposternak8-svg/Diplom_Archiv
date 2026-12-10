
const $=id=>document.getElementById(id);let init,patent,current,result,jobTimer,busy=false;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(path,data){let r=await fetch(path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});let x=await r.json();if(!r.ok)throw Error(x.error||r.status);return x}
function toast(s){$('toast').textContent=s;$('toast').style.display='block';setTimeout(()=>$('toast').style.display='none',7000)}
function tab(id){for(const name of ['extract','resultview','scores','terms'])$(name).classList.toggle('hidden',name!==id);if(id==='scores')renderFindings()}

function filterPatents(){let q=$('filter').value.toLowerCase();$('patent').innerHTML=init.patents.filter(r=>(r.patent_id+' '+r.title).toLowerCase().includes(q)).map(r=>`<option value="${esc(r.patent_id)}">${esc(r.patent_id+' · '+r.title)}</option>`).join('');if($('patent').value)loadPatent();else{$('fulltext').value='';current=null}}
async function loadPatent(){if(busy){toast('Дождись завершения запроса, прежде чем менять документ');$('patent').value=patent.patent_id;return}try{patent=await api('/api/patent?id='+encodeURIComponent($('patent').value));$('source').innerHTML=`<a target="_blank" rel="noopener" href="${esc(patent.url)}">Открыть страницу патента</a>`;loadField();resetForm()}catch(e){toast(e.message)}}
function resetForm(){for(let id of ['inp','obj','out','evidence','ename'])$(id).value='';$('candidates').innerHTML='';$('raw').textContent='Запросов для текущего документа ещё не было';result=null;$('matchresult').textContent=''}
function loadField(){if(busy){$('field').value=current.field;return}if(!patent)return;let t=patent[$('field').value]||'';$('fulltext').value=t;$('start').value=0;$('end').value=Math.min(t.length,4500);preview();resetForm()}
function preview(){
 if(busy)return;
 const text=$('fulltext').value;
 const rawStart=Number($('start').value),rawEnd=Number($('end').value);
 const start=Number.isFinite(rawStart)?Math.min(text.length,Math.max(0,Math.trunc(rawStart))):0;
 const end=Number.isFinite(rawEnd)?Math.min(text.length,Math.max(start,Math.trunc(rawEnd))):text.length;
 $('start').value=start;$('end').value=end;
 $('start').max=text.length;$('end').max=text.length;
 const fragment=text.slice(start,end);
 current={patent_id:patent?.patent_id,field:$('field').value,start,end};
 $('fragment').textContent=fragment;
 const valid=fragment.length>=20&&fragment.length<=4500;
 $('analyze').disabled=!valid;
 $('status').textContent='Выбрано '+fragment.length+' из '+text.length+' символов раздела'+(valid?'':'. Для анализа выбери от 20 до 4500 символов.');
 if(rawStart!==start||rawEnd!==end)toast('Границы приведены к длине раздела: '+start+'–'+end);
}
function useSelection(){if(busy)return;let t=$('fulltext');if(t.selectionStart===t.selectionEnd)return toast('Сначала выдели текст мышью');$('start').value=t.selectionStart;$('end').value=t.selectionEnd;preview()}
function manual(){if(busy)return;resetForm();$('evidence').value=$('fragment').textContent;toast('Заполни тройку и сократи цитату до подтверждающего фрагмента')}
function renderApplicationFacts(data){
 const labels={operating_condition:'Условие',material:'Материал',component:'Компонент',manufacturing:'Изготовление',prototype:'Образец',experiment:'Испытание',performance:'Характеристика',limitation:'Ограничение'};
 const roles={operation:'Работа',manufacture:'Изготовление',storage:'Хранение',test:'Испытание',unspecified:'Не уточнено'};
 const contexts={application:'Решение патента',prior_art:'Аналог',requirement:'Требование',unspecified:'Не уточнено'};
 if(!data){$('applicationfacts').textContent='В старом результате сведения об условиях не извлекались.';return}
 const facts=data.facts||[];
 let html='<p>Проверено окон '+(data.attempts?.length||0)+' из '+(data.coverage?.eligible_windows||0)+' отобранных поиском. Обрабатываются выбранные фрагменты документа. Найдено фактов: '+facts.length+'. Все связи требуют проверки.</p>';
 html+=facts.length?'<div class="scroll"><table><thead><tr><th>Факт и объект</th><th>Параметр</th><th>Назначение</th><th>Источник</th></tr></thead><tbody>'+facts.map((f,index)=>'<tr><td>'+esc(labels[f.category]||f.category)+'<br>'+esc(f.subject)+'</td><td>'+esc(f.parameter)+'<br>'+esc(f.value_text||'Без численного значения')+' '+esc(f.unit||'')+factTerms(f)+'</td><td>'+esc(roles[f.role])+'<br>'+esc(contexts[f.context])+'<br>'+esc(f.relation==='explicit'?'Связь заявлена моделью':f.relation==='other'?'Другой узел':'Связь не установлена')+'</td><td>'+f.evidence.map(e=>'<blockquote>'+esc(e.text)+'</blockquote><small>'+esc(e.field)+' ['+e.start+'–'+e.end+']</small>').join('')+'<p id="factreview'+index+'">'+esc(f.human_review?f.human_review.decision+' · '+(f.human_review.IDFE||''):'Требуется проверка')+'</p><button class="secondary" onclick="reviewFact('+index+',true)">Подтвердить связь</button> <button class="secondary" onclick="reviewFact('+index+',false)">Отклонить</button></td></tr>').join('')+'</tbody></table></div>':'<p>В обработанных окнах факты не найдены.</p>';
 const errors=(data.attempts||[]).filter(a=>a.error);
 if(errors.length)html+='<p>Ошибок извлечения: '+errors.length+'. Полный протокол сохранён в JSON.</p>';
 $('applicationfacts').innerHTML=html;
}
async function reviewFact(index,accepted){
 try{
  if(!result?.job_id)throw Error('Открой новый результат анализа');
  await api('/api/review_fact',{job_id:result.job_id,index,decision:accepted?'accepted':'rejected',IDFE:$('facteffect').value,reviewer:$('factreviewer').value});
  $('factreview'+index).textContent=accepted?'Связь подтверждена и сохранена':'Отклонено и сохранено';
 }catch(error){toast(error.message)}
}
function renderResult(value){
 renderApplicationFacts(value.application_facts);renderTerminology(value);
 const assessment=value.automatic_assessment;
 const extraction=value.extraction||{};
 const match=value.matching_value||{};
 $('resultstatus').textContent=(value.patent_id||'')+' · '+({abstract:'Реферат',description:'Описание',claims:'Формула'}[value.field]||value.field||'');
 const timing=[value.seconds===undefined?'':'Извлечение '+value.seconds.toFixed(1)+' с',value.matching_seconds===undefined?'':'Сопоставление '+value.matching_seconds.toFixed(1)+' с'].filter(Boolean).join(' · ');
 const problem=value.validation_error||value.matching_error||'';
 $('resultsummary').innerHTML='<p><b>'+esc(extraction.input||'Воздействие не определено')+' → '+esc(extraction.object||'Объект не определён')+' → '+esc(extraction.output||'Результат не определён')+'</b></p>'+(extraction.evidence?'<blockquote>'+esc(extraction.evidence)+'</blockquote>':'')+'<p>'+esc(match.IDFE?'Предложен IDFE '+match.IDFE:'IDFE пока не подтверждён')+'</p><p>'+esc(problem||match.reason||'Требуется смысловая проверка')+'</p><p class="muted">'+esc(timing)+'</p>';
 const rows=assessment?.criteria||init.criteria.map(([code,name])=>({code,name,weight:init.weights[code],value:null,basis:'Для старого результата нет оценки. Повтори анализ.'}));
 $('autocriteria').innerHTML=rows.map(row=>'<tr><td>'+esc(row.code+' · '+row.name)+'</td><td>'+Math.round(row.weight*100)+' %</td><td>'+ (row.value===null?'Нет данных':Number(row.value).toFixed(2))+'</td><td>'+esc(row.basis)+'</td></tr>').join('');
 $('autototal').innerHTML='<h3>Итоговая оценка</h3><div class="metric">'+(assessment?.integral==null?'Недостаточно данных':Number(assessment.integral).toFixed(2))+'</div><p>Заполнено '+(assessment?.coverage||0)+'/8 критериев</p>';
 $('savedpath').textContent=value.saved_file?'JSON сохранён автоматически: '+value.saved_file:'Результат сохранён в папке данных модуля.';
 $('resultjson').textContent=JSON.stringify(value,null,2);
}
async function analyze(){
 try{
  preview();
  if(!current||current.end-current.start<20||current.end-current.start>4500)throw Error('Выбери от 20 до 4500 символов');
  const response=await api('/api/analyze',current);
  busy=true;$('analyze').disabled=true;
  $('resultstatus').textContent='Выполняется анализ. Результат и JSON будут сохранены автоматически.';
  const begun=Date.now();
  async function poll(){
   try{
    const job=await api('/api/job?id='+response.job);
    $('status').textContent=(job.stage||'Обработка')+' · '+Math.round((Date.now()-begun)/1000)+' с';
    if(!['done','error'].includes(job.status)){jobTimer=setTimeout(poll,1500);return}
    busy=false;$('analyze').disabled=false;
    if(job.result){result=job.result;renderResult(result);tab('resultview')}
    if(job.status==='error')throw Error(job.error);
    $('raw').textContent=JSON.stringify(result,null,2);
    const value=result.extraction||{};
    for(const [id,key] of [['inp','input'],['obj','object'],['out','output'],['evidence','evidence'],['ename','effect_name']])$(id).value=value[key]||'';
    $('status').textContent=result.validation==='invalid'?'Извлечение отклонено: '+result.validation_error:'Анализ завершён. Открой результат или проверь находку вручную.';
    renderCandidates(result.candidates||[]);
    $('matchresult').textContent=result.matching_error||result.matching_value?.reason||'';
   }catch(error){busy=false;$('analyze').disabled=false;toast(error.message);$('status').textContent=error.message}
  }
  poll();
 }catch(error){toast(error.message)}
}

function renderCandidates(cs){$('candidates').innerHTML='<h3>Лексические кандидаты</h3><small>Порядок по совпадению слов, не вероятность правильного ответа.</small>'+cs.map(c=>`<div class="candidate"><b>${esc(c.IDFE)} · ${esc(c.name)}</b><div>${esc(c.textInp)} → ${esc(c.textOut)}</div><button class="secondary" onclick="pick('${esc(c.IDFE)}')">Посмотреть карточку</button></div>`).join('')}
async function searchCards(){try{renderCandidates(await api('/api/search',{mechanism:{input:$('inp').value,object:$('obj').value,output:$('out').value,effect_name:$('ename').value,evidence:$('evidence').value}}))}catch(e){toast(e.message)}}
function filterCards(){let q=$('cardsearch').value.toLowerCase();$('idfe').innerHTML='<option value="">Выбери карточку после проверки</option>'+init.cards.filter(c=>(c.IDFE+' '+c.name).toLowerCase().includes(q)).map(c=>`<option value="${esc(c.IDFE)}">${esc(c.IDFE+' · '+c.name)}</option>`).join('');if($('idfe').value)showCard();else $('cardview').textContent='Карточка ещё не выбрана'}
function pick(id){$('cardsearch').value='';filterCards();$('idfe').value=id;showCard()}
async function showCard(){if(!$('idfe').value){$('cardview').textContent='Карточка ещё не выбрана';return}try{let c=await api('/api/card?id='+$('idfe').value);$('cardview').textContent=`${c.name}\n\n${c.text}\n\nВход: ${c.textInp}\nОбъект: ${c.textObj}\nВыход: ${c.textOut}`}catch(e){toast(e.message)}}
async function confirmFinding(){try{if(busy)throw Error('Дождись завершения извлечения');if(!$('idfe').value)throw Error('Выбери IDFE после проверки');let b={patent_id:patent.patent_id,field:$('field').value,IDFE:$('idfe').value,input:$('inp').value,object:$('obj').value,output:$('out').value,evidence:$('evidence').value,effect_name:$('ename').value||null,reviewer:$('reviewer').value};let x=await api('/api/confirm',b);init.state=x.state;renderFindings();toast('Находка сохранена как подтверждённая пользователем')}catch(e){toast(e.message)}}
function renderFindings(){let fs=init.state.findings,previous=$('evaluated').value;let ids=[...new Set(fs.map(f=>f.IDFE))];$('evaluated').innerHTML=ids.map(id=>`<option value="${esc(id)}">${esc(id+' · '+init.cards.find(c=>c.IDFE===id)?.name)}</option>`).join('');if(ids.includes(previous))$('evaluated').value=previous;$('findings').innerHTML=fs.length?fs.map(f=>`<div class="candidate"><b>${esc(f.patent_id)} · IDFE ${esc(f.IDFE)}</b><p>${esc(f.input)} → ${esc(f.object)} → ${esc(f.output)}</p><blockquote>${esc(f.evidence)}</blockquote><small>Проверил: ${esc(f.reviewer)} · ${esc(f.confirmed_at)}</small></div>`).join(''):'<div class="empty">Подтверждённых находок ещё нет. Начни с проверки патента.</div>';loadEvaluation()}
function loadEvaluation(){clearTimeout(manualTimer);let id=$('evaluated').value,s=init.state.scores[id]||{},fs=init.state.findings.filter(f=>f.IDFE===id);$('found').innerHTML=id?`<p><b>${new Set(fs.map(f=>f.patent_id)).size}</b> подтверждённых патентов в демке · ${fs.length} находок</p>`:'<p class="muted">Сначала подтверди находку на первой вкладке.</p>';$('criteria').innerHTML=init.criteria.map(([k,n])=>`<tr><td>${esc(k+' · '+n+' · '+Math.round(init.weights[k]*100)+' %')}</td><td><input id="score${k}" type="number" min="0" max="1" step="0.05" placeholder="Нет данных" value="${esc(s[k]?.value??'')}" aria-label="${esc(n)}"></td><td><textarea id="basis${k}" rows="2" placeholder="Источник и обоснование">${esc(s[k]?.basis||'')}</textarea></td></tr>`).join('');$('evaluation').innerHTML='';bindManualSave()}
let manualTimer;
function bindManualSave(){
 for(const [key] of init.criteria){
  for(const id of ['score'+key,'basis'+key])$(id).addEventListener('input',()=>{
   clearTimeout(manualTimer);
   $('manualsave').textContent='Ожидание сохранения…';
   manualTimer=setTimeout(()=>{
    if(!$('evaluated').value)return;
    if(init.criteria.some(([code])=>$('score'+code).value!==''&&!$('basis'+code).value.trim())){$('manualsave').textContent='Для сохранения балла добавь обоснование.';return}
    calculate();
   },1000);
  });
 }
}
async function calculate(){try{let scores={};for(let[k]of init.criteria){let v=$('score'+k).value,b=$('basis'+k).value;if(v!==''&&!b.trim())throw Error(k+': добавь основание балла');scores[k]={value:v===''?null:Number(v),basis:b}}let id=$('evaluated').value,r=await api('/api/evaluate',{IDFE:id,scores});init.state.scores[id]=scores;$('manualsave').textContent='Ручные оценки и JSON сохранены автоматически.';$('evaluation').innerHTML=`<h3>Демонстрационный расчёт</h3><div class="metric">${r.integral===null?'Итог не рассчитан':r.integral.toFixed(2)}</div><p>Заполнено ${r.coverage}/${init.criteria.length} критериев · покрытие весов ${Math.round(r.weight_coverage*100)} %. ${r.partial_mean===null?'':`Взвешенный показатель по заполненным: ${r.partial_mean.toFixed(2)} — это частичный показатель.`}</p><p>${esc(r.warning)}</p>`}catch(e){toast(e.message)}}

async function refreshHealth(){try{let h=await api('/api/health');$('model').textContent=h.model_ready?'● Локальная модель готова':'○ Модель выключена · ручная проверка доступна'}catch{}}
setInterval(refreshHealth,15000);
(async()=>{try{init=await api('/api/init');$('thesstats').textContent='Подключено терминов: '+init.thesaurus.nodes+'. Родительских связей: '+init.thesaurus.parent_edges+'. Связей допустимых признаков: '+init.thesaurus.allowed_child_edges+'.';filterCards();filterPatents();renderFindings();const latest=await api('/api/latest');if(latest){result=latest;renderResult(latest)};let h=await api('/api/health');$('model').textContent=h.model_ready?'● Локальная модель готова':'○ Модель выключена · ручная проверка доступна'}catch(e){toast(e.message)}})();

function factTerms(f){const t=f.terminology;if(!t)return '';return '<p class="muted">Термины: '+esc((t.parameter_terms||[]).map(x=>x.name+' ['+x.id+']').join('; ')||'Не определены')+'</p>'+(t.warnings||[]).map(x=>'<p>'+esc(x)+'</p>').join('')}
function renderTerminology(value){const m=value.thesaurus?.mechanism_terms;if(!m){$('mechanismterms').textContent='Нет результата терминологического разбора.';return}const labels={input:'Вход',object:'Объект',output:'Выход'};$('mechanismterms').innerHTML=Object.entries(m).map(([role,terms])=>'<p><b>'+labels[role]+':</b> '+esc(terms.map(t=>t.name+' ['+t.id+']').join('; ')||'Не определено')+'</p>').join('')}
async function lookupTerms(){try{const r=await api('/api/thesaurus?q='+encodeURIComponent($('thesquery').value));$('thesresults').innerHTML=r.matches.length?r.matches.map(n=>'<div class="candidate"><h3>'+esc(n.name)+' ['+esc(n.id)+']</h3><p>'+esc(n.path.map(p=>p.name).join(' → '))+'</p><p>Дочерние понятия: '+esc(n.children.map(x=>x.name).join('; ')||'Нет')+'</p><p>Допустимые признаки: '+esc(n.allowed_children.map(x=>x.name).join('; ')||'Не заданы')+'</p></div>').join(''):'<p>Термин не найден. Это не доказывает отсутствие величины в тексте.</p>'}catch(e){toast(e.message)}}

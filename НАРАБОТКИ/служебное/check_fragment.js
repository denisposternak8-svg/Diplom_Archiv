let busy=false,patent={patent_id:'test'},current;const fields={fulltext:{value:'x'.repeat(1133)},start:{value:1},end:{value:1200},field:{value:'abstract'},fragment:{},analyze:{},status:{}};const $=id=>fields[id];const toast=()=>{};function preview(){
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
};preview();if(current.end!==1133||fields.fragment.textContent.length!==1132||fields.analyze.disabled)throw Error('Boundary regression');fields.start.value=1130;preview();if(!fields.analyze.disabled)throw Error('Short fragment accepted');console.log('Bounds checks OK');
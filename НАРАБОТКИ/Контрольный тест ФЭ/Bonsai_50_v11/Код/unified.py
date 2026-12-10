"""One model response per exact source fragment: mechanism plus sourced application facts."""
from copy import deepcopy
import numbered,facts

FACT=deepcopy(facts.FACT)
for k in ('subject','parameter'):FACT['properties'][k]['maxLength']=100
SCHEMA={'type':'object','properties':{
 'mechanism':numbered.SCHEMA,
 'facts':{'type':'array','items':FACT,'maxItems':6}},
 'required':['mechanism','facts'],'additionalProperties':False}
PROMPT=numbered.PROMPT+'''
В том же ответе извлеки до ШЕСТИ наиболее конкретных фактов из этого же фрагмента.
Верни объект mechanism с описанными выше полями и массив facts. Механизм может отсутствовать, но факты всё равно извлекай.
category: operating_condition (режим), material, component, manufacturing, prototype, experiment, performance, limitation.
subject — конкретное тело, вещество или узел; parameter — параметр или существенное свойство, кратко.
value_text — ДОСЛОВНОЕ численное значение/диапазон; unit — ДОСЛОВНАЯ единица. Если числа нет, оба null. Не придумывай температуру или давление.
role: operation (работа), manufacture (изготовление), storage (хранение), test (испытания), unspecified.
context: application (данное решение), prior_art (известный аналог), requirement (требование), unspecified.
relation: explicit (явно относится к извлечённому механизму), uncertain, other (другой узел).
sentence_ids: 1–3 номера подтверждающих предложений. Сведения об изготовлении образца или опыте сохраняй лишь при прямом указании; описание конструкции и обещанный результат этого не доказывают.
Предпочитай конкретные режимы, материалы, испытания и ограничения простому перечислению стандартных деталей. Если фактов нет, facts=[]. Не назначай баллы. Терминологические подсказки не являются фактами патента.'''


import re
SCHEMA['properties']['causal_quote']={'type':['string','null']}
SCHEMA['required'].append('causal_quote')
PROMPT+=' Верни также causal_quote: короткую дословную фразу из указанных предложений о том, как воздействие изменяет объект. Крепление, соседство деталей и свобода перемещения не доказывают причину. При отсутствии перехода верни пустой механизм и causal_quote=null. Для качественного условия укажи его словами в parameter, value_text=null.'
def parse(v,window):
    result=dict(extraction=dict(input=None,object=None,output=None,effect_name=None,evidence=None,evidence_spans=[]),extract_validation='invalid',facts=[],facts_validation='needs_review',rejected_facts=[])
    try:
        m=numbered.materialize(v['mechanism'],window['text'])
        status=numbered.validate_extraction(m,window['text'])
        if status=='needs_review':
            quote=v.get('causal_quote')
            if not quote or not any(quote in q['text'] for q in m['evidence_spans']):
                raise ValueError('Нет дословной причинной фразы в выбранных предложениях')
            if not re.search(r'вызыва|привод|привед|измен|изменя|увелич|уменьш|сниж|возника|возник|генер|деформ|нагрев|растяг|сжима|вытяг|втяг|колеб|под действ|под воздейств|вследств|преобраз|повыш|охлаж|перемещается|удлиня|сокраща|появля',quote,re.I):
                raise ValueError('Фраза не раскрывает изменение или действие')
        result.update(extraction=m,extract_validation=status,causal_quote=v.get('causal_quote'))
    except Exception as exc:
        result['validation_error']=str(exc)
    for f in v.get('facts',[]):
        try:
            item=dict(f)
            validated=facts.materialize({'facts':[item]},window)[0]
            val=item.get('value_text')
            if val and not re.search(r'[0-9]',val):
                validated['qualitative_value']=val
                validated['value_text']=None
            if validated not in result['facts']:result['facts'].append(validated)
        except Exception as exc:result['rejected_facts'].append(dict(fact=f,reason=str(exc)))
    if result['rejected_facts']:
        result['facts_validation']='partial' if result['facts'] else 'invalid'
        result['facts_error']='Отклонено отдельных фактов: '+str(len(result['rejected_facts']))
    return result

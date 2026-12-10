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

def parse(v,window):
    if not isinstance(v,dict) or set(v)!={'mechanism','facts'}:raise ValueError('Неверные поля объединённого извлечения')
    mechanism=numbered.materialize(v['mechanism'],window['text'])
    validation=numbered.validate_extraction(mechanism,window['text'])
    # Validate facts independently: malformed conditions must not hide a valid mechanism.
    result=dict(extraction=mechanism,extract_validation=validation,facts=[],facts_validation='needs_review')
    try:
        if not isinstance(v['facts'],list) or len(v['facts'])>6:raise ValueError('Неверное число фактов')
        result['facts']=facts.materialize({'facts':v['facts']},window)
    except Exception as exc:result.update(facts_validation='invalid',facts_error=str(exc))
    return result

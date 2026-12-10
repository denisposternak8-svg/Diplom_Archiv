import re

DIRECT = re.compile(r'\b(?:привод(?:ит|ят) к|вызыва(?:ет|ют)|обусловлива(?:ет|ют))\b',re.I)
FOLLOW = re.compile(r'^\s*(?:в результате этого|вследствие этого|поэтому|это приводит к|в результате)\b',re.I)
APPLIED = re.compile(r'\b(?:прикладыва\w*|пода(?:ют|ётся|ется|ли)|нагрева\w*|воздейству\w*|прилож\w*)\b',re.I)
CAUTION = re.compile(r'\b(?:не|нет|может|могут|предположительно|возможно|ожидается|гипотеза)\b',re.I)

def evidence(item, refs, quotes, words, overlap):
    def matches(field,text):
        return overlap(words(item[field]),words(text)) >= 0.6
    for idx,text in zip(refs,quotes):
        if CAUTION.search(text):continue
        for marker in DIRECT.finditer(text):
            left,right=text[:marker.start()],text[marker.end():]
            if matches('input',left) and matches('change',right) and matches('object',text):
                return f'Признаки причинной связи в предложении {idx}: «{marker.group()}»'
        prefix=re.match(r'^\s*(?:в результате|вследствие|под действием|под воздействием)\s+',text,re.I)
        if prefix:
            # Separate the named cause from the resulting physical change.
            tail=text[prefix.end():]
            verb=re.search(r'\b(?:образу\w*|возника\w*|увеличива\w*|уменьша\w*|изменя\w*|перемеща\w*|удлиня\w*)\b',tail,re.I)
            if verb and matches('input',tail[:verb.start()]) and matches('change',tail[verb.start():]) and matches('object',text):
                return f'Признаки причинной связи в предложении {idx}: «{prefix.group().strip()}»'
    ordered=sorted(zip(refs,quotes))
    for (i,first),(j,second) in zip(ordered,ordered[1:]):
        if j!=i+1 or CAUTION.search(first+' '+second):continue
        marker=FOLLOW.match(second)
        if not marker or not APPLIED.search(first):continue
        if matches('input',first) and matches('object',first+' '+second) and matches('change',second[marker.end():]):
            return f'Признаки причинной связи между предложениями {i} и {j}: «{marker.group()}»'
    return 'Нужна проверка: явная связь воздействия с изменением не установлена'


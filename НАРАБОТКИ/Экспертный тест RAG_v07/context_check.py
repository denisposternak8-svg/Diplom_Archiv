import json,re,html
from pathlib import Path
root=Path(__file__).resolve().parent
prior=re.compile(r'^\s*(?:извест(?:ен|на|но|ны)\b|в качестве (?:ближайшего )?(?:аналога|прототипа))',re.I)
drawback=re.compile(r'^\s*недостат\w*\s+(?:(?:данного|указанного|известного)\s+(?:изобретения|состава|решения|устройства|способа)|прототипа)',re.I)
boundary=re.compile(r'задачей (?:настоящего )?изобретения|технический результат достигается|согласно (?:настоящему|предлагаемому) изобретению',re.I)
def check(record):
    patent=record['patent']
    ps=json.loads((root.with_name('Экспертный тест RAG_v05')/(patent+'.json')).read_text(encoding='utf8'))['paragraphs']
    payload=json.loads(record['request']['messages'][-1]['content'])
    locations={s:int(p)-1 for p,ids in payload['paragraphs'].items() for s in ids}
    for f in record['findings']:
        raw=f['context'];roles=[];grounds=[]
        for sid in f['ids']:
            i=locations.get(sid)
            if i is None:
                roles.append('неясно');continue
            sentence=payload['sentences'][str(sid)]
            if prior.match(sentence) and not boundary.search(sentence):
                roles.append('аналог');grounds.append(i+1)
            elif drawback.match(sentence):
                role='неясно'
                for j in range(i-1,max(-1,i-7),-1):
                    if boundary.search(ps[j]):break
                    if prior.match(ps[j]):
                        role='аналог';grounds.append(j+1);break
                roles.append(role)
            else:roles.append(raw)
        resolved=roles[0] if roles and len(set(roles))==1 else 'неясно'
        f.update(model_context=raw,context=resolved,context_basis_paragraphs=sorted(set(grounds)),context_verified=bool(grounds) and resolved=='аналог')
    return record
if __name__=='__main__':
    lines=['<!doctype html><meta charset=utf-8><style>body{max-width:900px;margin:24px auto;font:16px system-ui}</style><h1>Проверка контекста по полному описанию</h1>']
    for path in sorted((root.with_name('Экспертный тест RAG_v06')/'Новый прогон').glob('RU*.json')):
        d=check(json.loads(path.read_text(encoding='utf8')));lines.append('<h2>'+d['patent']+'</h2>')
        for f in d['findings']:
            lines.append('<p>'+html.escape(f.get('name') or f['change'])+' — '+f['model_context']+' → '+f['context']+'; абзацы основания: '+str(f['context_basis_paragraphs'])+'</p>')
        (root/path.name).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
    (root/'Контекст.html').write_text('\n'.join(lines),encoding='utf8')

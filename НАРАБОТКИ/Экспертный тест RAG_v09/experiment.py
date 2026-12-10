"""Offline selection and paired Bonsai pilot. Expert labels are used only for scoring."""
import json, re, time, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen
from collections import defaultdict
root=Path(__file__).resolve().parent
base=root.parent
prior=base/'Экспертный тест RAG_v08'
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path)
def norm(s):
    return ' '.join(re.findall(r'[а-яa-z0-9]+',s.casefold().replace('ё','е')))
def stem(w):
    return re.sub(r'(ого|ему|ому|ыми|ими|ия|ие|ий|ый|ая|ое|ов|ам|ах|ом|ем|а|у|ы|и|е)$','',w) if len(w)>4 else w
def dictionary():
    terms=set()
    catalog=(base.parent/'БД/Материалы руководителя/2026-11-09/FEText.xml').read_text(encoding='utf-8-sig')
    for name in re.findall(r'<name>(.*?)</name>',catalog,re.S):
        for phrase in re.split(r'[();]|\s+или\s+',name):
            key=tuple(map(stem,norm(phrase).split()))
            if 1<=len(key)<=10 and (len(key)>1 or len(key[0])>=6):
                terms.add(key)
    return terms
def select(paras,terms,budget):
    sentences=[]; ranked=[]
    for p,para in enumerate(paras):
        for j,s in enumerate(re.split(r'(?<=[.!?])\s+(?=[А-ЯЁA-Z0-9])',para.strip())):
            if not s:continue
            words=tuple(map(stem,norm(s).split()))
            hits={words[k:k+n] for k in range(len(words)) for n in range(1,min(10,len(words)-k)+1) if words[k:k+n] in terms}
            specific=max([min(5,len(h))*2 for h in hits] or [0])
            named=bool(re.search(r'\b(?:эффект(?:а|ом|е|у)?|закон(?:а|у|ом)?)\s+[А-ЯЁ][а-яё]|[А-Яа-яЁё]+[-‑]эффект',s))
            cause=bool(re.search(r'под действием|при воздействии|вследствие|приводит к|обусловлен',s,re.I))
            change=bool(re.search(r'возника|изменя|уменьш|увелич|преобраз|переход',s,re.I))
            ranked.append((12*named+specific+4*cause+2*change+min(2,len(hits)),len(sentences)))
            sentences.append((p,j,s))
    chosen=set(); used=0
    for score,i in sorted(ranked,key=lambda pair:(-pair[0],pair[1])):
        if i in chosen:continue
        for k in (i,i+1,i-1):
            if k!=i and i not in chosen:break
            if 0<=k<len(sentences) and sentences[k][0]==sentences[i][0] and k not in chosen and used+len(sentences[k][2])<=budget:
                chosen.add(k);used+=len(sentences[k][2])
    groups={}; out={};last=None
    for k in sorted(chosen):
        p,j,s=sentences[k]
        if last!=(p,j-1): key=f'{p+1}.{j+1}'
        out[str(len(out)+1)]=s;groups.setdefault(key,[]).append(len(out));last=(p,j)
    return dict(paragraphs=groups,sentences=out)
def hits(names,ss):
    corpus=[' '+norm(s)+' ' for s in ss]
    return [n for n in names if any(' '+norm(n)+' ' in s for s in corpus)]
def prepare():
    terms=dictionary();rows=[]; inputs={}
    registry=read(base/'Экспертный тест RAG_v01/expert.json')
    for x in sorted(registry,key=lambda x:x['label_status']!='explicit_negative'):
        pid=x['patent']; old=prior/'Новый прогон'/f'{pid}_три абзаца.json'
        if not old.exists():continue
        ps=read(prior/'описания'/f'{pid}.json')['paragraphs']
        data=read(old); previous=json.loads(data['request']['messages'][-1]['content'])['sentences'].values()
        budget=sum(map(len,previous)); inputs[pid]=select(ps,terms,budget)
        ss=inputs[pid]['sentences'].values();names=[e['name'] for e in x['effects']]
        rows.append(dict(patent=pid,full=hits(names,ps),old=hits(names,previous),new=hits(names,ss),old_chars=budget,new_chars=sum(map(len,ss))))
    save(root/'Отбор.json',rows);save(root/'Вход.json',inputs)
    for block in (rows[:50],rows):
        print(len(block),[sum(len(r[k]) for r in block) for k in ('full','old','new')],flush=True)
extra=""" Указание величины само по себе не описывает эффект. Пример: «Показатель преломления равен 1,5» — оба списка пусты. «При приложении электрического поля показатель преломления кристалла изменяется» — mechanisms содержит поле, кристалл и изменение показателя; mentions пуст, если автор не назвал эффект. Перечни деталей, программ, вычислительных методов, материалов и параметров пропускай. Связывай соседние предложения только в пределах одной группы или при явной отсылке. Перед включением механизма проверь: текст прямо связывает воздействие с физическим изменением именно этого объекта. При отсутствии находок верни два пустых списка."""
def pilot():
    inputs=read(root/'Вход.json'); runtime=base/'Локальный ИИ'; url='http://127.0.0.1:8539'
    with (root/'server.log').open('w') as log:
        server=subprocess.Popen([str(runtime/'llama-cpu/llama-server.exe'),'-m',str(runtime/'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'),'--host','127.0.0.1','--port','8539','-c','6144','-t','6','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if server.poll()!=None:raise RuntimeError('server stopped')
                try:
                    with urlopen(url+'/health',timeout=2):break
                except OSError:time.sleep(1)
            for pid in ['RU2504006C1','RU2445654C2','RU2521146C1']:
                for variant in ('A','B'):
                    file=root/f'{pid}_{variant}.json'
                    if file.exists():continue
                    data=read(prior/'Новый прогон'/f'{pid}_три абзаца.json')['request']
                    data['messages'][-1]['content']=json.dumps(inputs[pid],ensure_ascii=False)
                    if variant=='B':data['messages'][0]['content']+=extra
                    start=time.monotonic()
                    with urlopen(Request(url+'/v1/chat/completions',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'}),timeout=900) as res:raw=json.load(res)
                    ch=raw['choices'][0];save(file,dict(seconds=round(time.monotonic()-start,2),request=data,raw=raw))
                    print(pid,variant,ch['finish_reason'],flush=True)
        finally:
            server.terminate();server.wait()
if __name__=='__main__':
    if 'pilot' in sys.argv:pilot()
    else:prepare()


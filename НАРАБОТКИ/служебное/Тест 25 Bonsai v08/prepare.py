from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_25_v08'
CODE=OUT/'Код'
SOURCE=ROOT/'НАРАБОТКИ/Демо модуля ФЭ_v05'
def digest(b):return hashlib.sha256(b).hexdigest()
for name in ['thesaurus.py','facts.py','retrieval.py']:
    s=(SOURCE/name).read_text(encoding='utf8')
    s=s.replace('ROOT = Path(__file__).resolve().parents[2]',f'ROOT = Path({str(ROOT)!r})')
    s=s.replace('ROOT=Path(__file__).resolve().parents[2]',f'ROOT=Path({str(ROOT)!r})')
    s=s.replace("ROOT/'НАРАБОТКИ/Анализ ФЭ_v04/core.py'","Path(__file__).resolve().with_name('lexical.py')")
    (CODE/name).write_text(s,encoding='utf8')
(CODE/'numbered.py').write_bytes((ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_100_v03/core_snapshot.py').read_bytes())
s=(ROOT/'НАРАБОТКИ/Анализ ФЭ_v04/core.py').read_text(encoding='utf8')
s=s.replace("RUN=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_100_v03'","RUN=Path(__file__).resolve().parent")
s=s.replace("RUN/'core_snapshot.py'","RUN/'numbered.py'")
(CODE/'lexical.py').write_text(s,encoding='utf8')
(CODE/'core.py').write_text('import numbered\n',encoding='utf8')
manifest=json.loads((OUT.with_name('Bonsai_25_v04')/'manifest.json').read_text(encoding='utf8'))
for item in manifest:
    original=Path(item['source_record'])
    choices=[original,ROOT/'НАРАБОТКИ/Комплект для ПК руководителя_v01/data/patents'/(item['patent_id']+'.json')]
    source=next((p for p in choices if p.exists()),None)
    assert source is not None,item['patent_id']
    raw=json.loads(source.read_text(encoding='utf-8-sig'))
    assert raw['patent_id']==item['patent_id']
    item['original_source_sha256']=item['source_sha256']
    item['source_record']=str(source)
    item['source_sha256']=digest(source.read_bytes())
    item['source_file_identical_to_baseline']=item['source_sha256']==item['original_source_sha256']
    for w in item['windows']:
        assert raw[w['field']][w['start']:w['end']]==w['text'],item['patent_id']
        assert digest(w['text'].encode())==w['text_sha256']
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print('Prepared',len(manifest),'patents;',sum(len(x['windows']) for x in manifest),'identical mechanism windows')

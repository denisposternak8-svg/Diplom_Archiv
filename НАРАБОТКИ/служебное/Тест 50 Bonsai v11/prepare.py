from pathlib import Path
import json,hashlib,re

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_50_v11'
CODE=OUT/'Код'
manifest=json.loads((OUT.with_name('Bonsai_100_v03')/'manifest.json').read_text(encoding='utf8'))[:50]
for item in manifest:
    original=Path(item['source_record'])
    options=[original,ROOT/'НАРАБОТКИ/Комплект для ПК руководителя_v01/data/patents'/(item['patent_id']+'.json')]
    source=next((p for p in options if p.exists()),None)
    if source is None:raise FileNotFoundError(item['patent_id'])
    raw=json.loads(source.read_text(encoding='utf-8-sig'))
    assert raw['patent_id']==item['patent_id']
    for window in item['windows']:
        assert raw[window['field']][window['start']:window['end']]==window['text']
    item['original_source_sha256']=item['source_sha256']
    item['source_record']=str(source)
    item['source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')

p=CODE/'unified.py'
s=p.read_text(encoding='utf8')
s=s.replace("result=dict(extraction={},extract_validation='invalid'", "result=dict(extraction=dict(input=None,object=None,output=None,effect_name=None,evidence=None,evidence_spans=[]),extract_validation='invalid'")
p.write_text(s,encoding='utf8')
p=CODE/'run.py';s=p.read_text(encoding='utf8')
s=s.replace("w['extraction']['evidence_spans']", "w['extraction'].get('evidence_spans',[])")
s=s.replace('total_patents=25','total_patents=len(manifest)').replace("{r['number']}/25","{r['number']}/{len(manifest)}")
s=s.replace('assert len(manifest)==25','assert len(manifest)==50')
s=s.replace('Завершено 25/25','Завершено 50/50').replace('Итог прогона 25 патентов','Итог прогона 50 патентов').replace('v10','v11')
p.write_text(s,encoding='utf8')
p=CODE/'reporting.py';s=p.read_text(encoding='utf8')
s=s.replace('v10','v11').replace('25 патентов','50 патентов').replace('}/25','}/50')
p.write_text(s,encoding='utf8')
assert len({i['patent_id'] for i in manifest})==50
print('Prepared 50 unique patents,',sum(len(i['windows']) for i in manifest),'verified fragments')

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_2_v12'
CODE = OUT/'Код'

p = CODE/'strict_match.py'
s = p.read_text(encoding='utf8')
s = s.replace('    reasons=[]', '    reasons=[]\n    warnings=[]\n    penalty=0')
s = s.replace("    if qout and cout and not qout&cout:reasons.append('Выходные физические величины не совпадают: '+','.join(sorted(qout))+' / '+','.join(sorted(cout)))", """    if qout and cout and not qout&cout:
        if qout <= {'motion','deformation'} and cout <= {'motion','deformation'}:
            warnings.append('Неоднозначность движения и деформации требует проверки исходного объекта и цитаты')
            penalty += 3
        else:
            reasons.append('Выходные физические величины не совпадают: '+','.join(sorted(qout))+' / '+','.join(sorted(cout)))""")
s = s.replace("        reasons.append('Нет достаточной лексической опоры для выходного изменения; требуется иной поиск или ручная проверка')", "        warnings.append('Недостаточная лексическая опора для выходного изменения')\n        penalty += 4")
s = s.replace('return dict(eligible=not reasons,reasons=reasons,output_concepts=', 'return dict(eligible=not reasons,reasons=reasons,warnings=warnings,ranking_penalty=penalty,output_concepts=')
s = s.replace("        if result['eligible']:eligible.append(card)", "        if result['eligible']:\n            eligible.append(dict(card, evidence_ranking_score=card.get('retrieval_score',0)-result['ranking_penalty'], gate_warnings=result['warnings']))")
s = s.replace('    return eligible[:limit],audit', "    eligible.sort(key=lambda c:(-c['evidence_ranking_score'],int(c['IDFE'])))\n    return eligible[:limit],audit")
p.write_text(s,encoding='utf8')

# Paired engineering check on two development patents, four identical source windows.
manifest=json.loads((OUT.with_name('Bonsai_50_v11')/'manifest.json').read_text(encoding='utf8'))[:2]
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
p=CODE/'run.py'
s=p.read_text(encoding='utf8').replace('assert len(manifest)==50','assert len(manifest)==2')
s=s.replace('v11','v12').replace('Завершено 50/50','Завершено 2/2').replace('Итог прогона 50 патентов','Итог прогона двух патентов')
s=s.replace("mechanism_fragments_per_patent=2,fact_windows_per_patent=0", "mechanism_fragments_per_patent=2,fact_windows_per_patent=0,compact_fact_fields=6")
s=s.replace("note='Same 50 windows as v04/v08. Mechanism+facts in one response; program evidence gate; at most one match call per window. Context outside these windows is not analysed. No independent gold labels, no training.'", "note='Paired check on first two development patents, four unchanged windows. Compact six-field facts, sentence evidence, three synthetic examples, soft ambiguity penalties. Same model and context as v11.'")
p.write_text(s,encoding='utf8')
p=CODE/'reporting.py'
s=p.read_text(encoding='utf8').replace('v11','v12').replace('50 патентов','2 патента').replace('50 патентах','2 патентах').replace('}/50','}/2')
s=s.replace("        if w.get('causal_quote'):", "        if w.get('extraction_warnings'):b.append(('p','Замечания к связи: '+dumps(w['extraction_warnings'])))\n        if w.get('causal_quote'):")
s=s.replace("        for gate in w.get('prefilter',[]):", "        for gate in w.get('prefilter',[]):\n            if gate.get('warnings'):b.append(('p','IDFE '+gate['IDFE']+' — неоднозначность: '+'; '.join(gate['warnings'])+'; снижение поискового балла '+str(gate.get('ranking_penalty',0))))")
s=s.replace("    b.append(('p','Покрытие: '", "    b.append(('p','Компактный ответ сохраняет категорию, объект, параметр, значение, единицу и номера предложений. Назначение режима, контекст и связь с механизмом остаются неопределёнными до проверки. Связь с критерием вычисляется по категории.'))\n    b.append(('p','Покрытие: '")
p.write_text(s,encoding='utf8')
print('Prepared v12 paired check on 2 patents and 4 windows')

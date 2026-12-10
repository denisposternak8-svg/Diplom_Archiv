from pathlib import Path
import sys, json, collections
from unittest.mock import patch
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
STUDY = ROOT/'НАРАБОТКИ/Изучение приложения'
sys.path.insert(0,str(STUDY/'Рабочая копия'))
from app.core.dgh_model import parse_dgh_string
from app.core.matrix_builder import build_dgh_dictionary
from app.core.storage import AnalysisBase
from app.core.config import AppConfig
from app.core.new_patent_evaluator import evaluate_new_patents
out = STUDY/'Результаты'
a = parse_dgh_string('D: повышение | G: эффективность двигателя | H: -')[0]
b = parse_dgh_string('D: повышение | G: эффективность турбины | H: -')[0]
k = a.to_key()
base = AnalysisBase('synthetic_diagnostic',[k],{k:a},{k:0},collections.Counter({k:2}),np.ones((2,1)),np.ones((2,1)),np.ones((1,1)),np.ones(1),{0:2020,1:2021},{2020:{k},2021:{k}},{},collections.Counter({k:2}),2)
input_file = ROOT/'НАРАБОТКИ/служебное/Изучение приложения/diagnostic_input.json'
input_file.write_text(json.dumps([{'title':'Synthetic weak match','DGH':'D: разделение | G: жидкость | H: -'},{'title':'Synthetic missing extraction'}]),encoding='utf-8')
cfg = AppConfig()
with patch('app.core.new_patent_evaluator.Word2VecService'), patch('app.core.new_patent_evaluator.SimilarityCalculator') as sim:
    sim.return_value.K_DGH.return_value = 0.2
    result = evaluate_new_patents(str(input_file),base,cfg)
report = {'kind':'Synthetic code diagnostics, not model quality measurements','collision':{'first':a.full_str(),'second':b.full_str(),'same_key':a.to_key()==b.to_key(),'key':k},'weak_match_and_missing':result['patents']}
(out/'edge_cases.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))

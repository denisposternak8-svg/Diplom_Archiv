from pathlib import Path
import sys, os, json, time, collections, hashlib
ROOT = Path(__file__).resolve().parents[3]
STUDY = ROOT/'НАРАБОТКИ/Изучение приложения'
CODE = STUDY/'Рабочая копия'
OUT = STUDY/'Результаты'
DATA = ROOT/'БД/Проверка приложения'
sys.path.insert(0, str(CODE))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['MPLBACKEND'] = 'Agg'
import pandas as pd
from app.core.config import AppConfig
from app.core.pipeline import run_full_analysis
from app.core.new_patent_evaluator import evaluate_new_patents
from app.core.storage import save_base, load_base
from app.reports.pdf_report import generate_mode1_report, generate_mode2_report
from app.db.export import export_base_to_csv

def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=lambda x: x.tolist()),encoding='utf-8')

cfg = AppConfig(extraction_backend='llama', llama_audit_path=str(OUT/'llama_audit.jsonl'))
cfg.bases_dir = str(DATA/'Результаты анализа')
cfg.default_json = str(DATA/'Исходные данные/new_patents.json')
cfg.default_csv = str(DATA/'pilot_12.csv')
counts = collections.Counter()
total = 0
cols = ['patent_id','title','publications','abstract','classifications','url']
selected = {}
for chunk in pd.read_csv(DATA/'Исходные данные/patentsF01_F02.csv', usecols=cols,chunksize=1000):
    total += len(chunk)
    years = chunk.publications.astype(str).str.extract(r'(\d{4})')[0]
    counts.update(years.dropna())
    for i, row in chunk.iterrows():
        year = str(row.publications)[:4]
        if year not in ('2019','2020') or len(selected.get(year,[])) >= 6:
            continue
        if isinstance(row.abstract,str) and 100 <= len(row.abstract) <= 3000:
            selected.setdefault(year,[]).append(row.to_dict())
dump(OUT/'corpus_inventory.json', {'rows':total,'year_counts':dict(counts),'bytes':(DATA/'Исходные данные/patentsF01_F02.csv').stat().st_size,'sampling':'First six abstracts of 100–3000 characters for each of 2019 and 2020; not random or representative.'})
pilot = pd.DataFrame([r for y in sorted(selected) for r in selected[y]])
pilot.to_csv(cfg.default_csv,index=False,encoding='utf-8-sig')
cfg.save(CODE/'app/data/config.json')
print('Pilot rows',len(pilot),'of',total,flush=True)
started = time.perf_counter()
base = run_full_analysis(cfg.default_csv,'pilot_bonsai_12',cfg,on_log=lambda s: print(s,flush=True))
mode1_seconds = time.perf_counter()-started
saved = save_base(base,DATA/'Результаты анализа/pilot_bonsai_12')
base = load_base(saved)
export_base_to_csv(base,DATA/'Результаты анализа/pilot_bonsai_12/csv')
generate_mode1_report(base,str(OUT/'mode1_pilot.pdf'),cfg.pdf_font_regular,cfg.pdf_font_bold)
started = time.perf_counter()
result = evaluate_new_patents(cfg.default_json,base,cfg,on_log=lambda s: print(s,flush=True))
mode2_seconds = time.perf_counter()-started
dump(OUT/'mode2_results.json',result)
generate_mode2_report(result,str(OUT/'mode2_pilot.pdf'),cfg.pdf_font_regular,cfg.pdf_font_bold,base)
dump(OUT/'pilot_summary.json', {'n_patents':base.n_patents,'n_dgh':base.n_dgh,'input_years':sorted(set(base.years_of_patents.values())),'scored_years':sorted(base.trend_dgh_by_year),'trend_scores':dict(base.trend_scores),'mode1_seconds':mode1_seconds,'mode2_seconds':mode2_seconds,'functions':base.patent_technical_functions,'dghs':{str(k):[d.full_str() for d in ds] for k,ds in base.patent_dghs.items()},'new_patent_count':len(result['patents'])})
from PyQt6.QtWidgets import QApplication
from app.ui.main_window import MainWindow
app = QApplication([])
window = MainWindow()
window.show()
for i in range(window.tabs.count()):
    window.tabs.setCurrentIndex(i)
    app.processEvents()
    window.grab().save(str(OUT/f'gui_tab_{i}.png'))
window.close()
print('PILOT COMPLETE',flush=True)

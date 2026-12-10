from pathlib import Path
import json,time
from build import report,ROOT
target=ROOT/'НАРАБОТКИ/Контрольный тест ФЭ/Bonsai_5_v07/progress.json'
while True:
 status=json.loads(target.read_text(encoding='utf8'))['status']
 if status in ('completed','failed','stopped'):
  report('v02_после_v07')
  with (ROOT/'НАРАБОТКИ/История работы.md').open('a',encoding='utf8') as f:
   f.write('\n23 ноября 2026. После окончания v07 автоматически сформирован Отчёт_по_всем_тестам_v02_после_v07.docx. Статус прогона '+status+'. Требуется визуальная проверка новой версии.\n')
  break
 time.sleep(30)

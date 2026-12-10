"""Обновляет расширенный отчёт во время уже запущенного прогона."""
import re
import time
from run import ROOT, read, report

plan = read(ROOT / "План.json")
while True:
    source = (ROOT / "Отчёт.html").read_text(encoding="utf-8")
    match = re.search(r"<h1>[^<]+</h1><p>([^<]+)</p>", source)
    state = match.group(1) if match else "Обработка"
    try:
        report(plan, state, ROOT / "Отчёт с названиями и IDFE.html")
    except (PermissionError, OSError):
        time.sleep(2)
        continue
    if state.startswith(("Прогон завершён", "Остановлен")):
        break
    time.sleep(3)

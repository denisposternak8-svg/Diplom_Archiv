"""Live view of the running experiment; only reads saved results."""
import html
import re
import time
from run import ROOT, read, report

plan = read(ROOT / "План.json")
original = ROOT / "Отчёт.html"
last = None
while True:
    stamp = original.stat().st_mtime
    if stamp != last:
        content = original.read_text(encoding="utf8")
        match = re.search(r"<h1>[^<]+</h1><p>([^<]+)</p>", content)
        state = html.unescape(match.group(1)) if match else "Обработка"
        try:
            report(plan, state, ROOT / "Отчёт с таймером.html", started_at=stamp)
        except (PermissionError, OSError):
            time.sleep(2)
            continue
        last = stamp
        if state.startswith(("Прогон завершён", "Остановлен")):
            break
    time.sleep(3)

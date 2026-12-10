"""Проверка сохранённых ответов v18 с исправленным каталогом и правилами v19."""
import html
import json
from run import ROOT, BASE, read, save
from unified import load_catalog, validate, FILE

cards, mapping = load_catalog()
redirects = read(FILE)["redirects"]
rows = []
for path in sorted((BASE / "Экспертный тест RAG_v18").glob("*.json")):
    if path.name == "План.json":
        continue
    data = read(path)
    source = json.loads(data["request"]["messages"][-1]["content"])
    comparisons = []
    for old in data.get("results", []):
        item = dict(old["item"])
        item["id"] = redirects.get(item["id"], item["id"])
        comparisons.append(dict(before=old, after=validate(item, source, cards)))
    rows.append(dict(patent=data["patent"], comparisons=comparisons))
summary = {}
for version in ("before", "after"):
    pairs = {(row["patent"], c[version]["proposed_id"]) for row in rows for c in row["comparisons"]
             if c[version].get("proposed_id")}
    summary[version] = dict(pairs=len(pairs), expert_matches=sum((p, k) in pairs for (p, n), k in mapping.items()))
save(ROOT / "Повторная проверка_v01.json", dict(summary=summary, patents=rows))
page = """<!doctype html><meta charset=utf-8><title>Повторная проверка v19</title>
<style>body{font:16px system-ui;max-width:1100px;margin:30px auto}pre{white-space:pre-wrap;background:#f4f5f1;padding:14px}article{border-top:1px solid #ddd;padding:14px}</style>
<h1>Повторная проверка v19</h1><p>Ответы взяты из завершённого v18. Синонимы и восстановленные ссылки проверены по тексту.
Совпадение названия подтверждает упоминание, его роль и смысл требуют проверки. Новый запуск модели не выполнялся.</p>"""
page += "<pre>" + html.escape(json.dumps(summary, ensure_ascii=False, indent=2)) + "</pre>"
for row in rows:
    page += "<article><h2>" + row["patent"] + "</h2>"
    for c in row["comparisons"]:
        a = c["after"]
        page += "<p>" + html.escape(a["item"]["id"] + " · " + a["item"]["name"] + " — " + c["before"]["status"] + " → " + a["status"]) + "</p>"
        page += "<details><summary>Свидетельства и решение</summary><pre>" + html.escape(json.dumps(c, ensure_ascii=False, indent=2)) + "</pre></details>"
    page += "</article>"
(ROOT / "Повторная проверка_v01.html").write_text(page, encoding="utf8")
print(json.dumps(summary))

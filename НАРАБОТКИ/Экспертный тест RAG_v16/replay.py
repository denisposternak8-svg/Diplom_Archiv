import html
import json
from run import BASE, ROOT, read, save
from validation import check, catalog_index

previous = BASE / "Экспертный тест RAG_v15/Полный прогон"
rows = []
for path in previous.glob("*.json"):
    if path.name.startswith("Анализ"):
        continue
    data = read(path)
    if "error" in data:
        rows.append(dict(patent=data["patent"], error=data["error"]))
        continue
    source = json.loads(data["request"]["messages"][-1]["content"])
    items = json.loads(data["raw"]["choices"][0]["message"]["content"])["findings"]
    comparisons = [dict(model=i, before=b, after=check(i, source, source["cards"], catalog_index()))
                   for i, b in zip(items, data["results"], strict=True)]
    rows.append(dict(patent=data["patent"], comparisons=comparisons))
mapped = read(BASE / "Экспертный тест RAG_v11/Сверка_экспертных_эффектов_FEText_v01.json")
summary = {"documents": len(rows), "errors_preserved": sum("error" in r for r in rows)}
for version in ("before", "after"):
    pairs = {(r["patent"], c[version]["proposed_id"]) for r in rows for c in r.get("comparisons", [])
             if c[version].get("proposed_id") and c[version]["status"] != "отклонено"}
    summary[version] = dict(id_pairs=len(pairs),
        accepted=sum(c[version]["status"] != "отклонено" for r in rows for c in r.get("comparisons", [])),
        mapped_matches=sum(any((m["patent"], k) in pairs for k in m["equivalent_ids"])
                           for m in mapped if m["equivalent_ids"]))
save(ROOT / "Повторная проверка_v01.json", dict(summary=summary, patents=rows))
content = "<!doctype html><meta charset=utf-8><title>Повторная проверка v16</title><style>body{font:16px system-ui;max-width:1000px;margin:2em auto}pre{white-space:pre-wrap}</style>"
content += "<h1>Проверка сохранённых ответов v15 по правилам v16</h1><p>Ответы Bonsai сохранены дословно. Восемь обрывов исключены из повторной проверки. Соответствия справочнику основаны на предварительной сверке. Эти документы использованы для доработки правил, результаты требуют проверки на независимой выборке.</p>"
content += "<pre>" + html.escape(json.dumps(summary, ensure_ascii=False, indent=2)) + "</pre>"
for row in rows:
    content += "<h2>" + row["patent"] + "</h2><pre>" + html.escape(json.dumps(row, ensure_ascii=False, indent=2)) + "</pre>"
(ROOT / "Повторная проверка_v01.html").write_text(content, encoding="utf-8")
print(json.dumps(summary))

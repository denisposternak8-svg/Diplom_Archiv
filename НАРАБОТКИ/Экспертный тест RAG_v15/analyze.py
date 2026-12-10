import collections
import html
import json
import re
from run import BASE, ROOT, read, save

OUT = ROOT / "Полный прогон"
PILOT = {"RU2504006C1", "RU2445654C2", "RU2521146C1"}


def norm(s):
    return " ".join(re.findall(r"[а-яa-z0-9]+", s.casefold().replace("ё", "е")))


def main():
    docs = {p.stem: read(p) for p in OUT.glob("*.json") if not p.name.startswith("Анализ")}
    registry = [r for r in read(BASE / "Экспертный тест RAG_v01/expert.json") if r["patent"] in docs]
    crosswalk = read(BASE / "Экспертный тест RAG_v11/Сверка_экспертных_эффектов_FEText_v01.json")
    mapped = [r for r in crosswalk if r["equivalent_ids"]]
    rows = []
    for row in registry:
        pid = row["patent"]
        d = docs[pid]
        source = json.loads(d["request"]["messages"][-1]["content"])
        choice = d.get("raw", {}).get("choices", [{}])[0]
        raw = choice.get("message", {}).get("content", "")
        # A length-limited response is shown for diagnosis but excluded from valid-name comparison.
        try:
            findings = json.loads(raw)["findings"] if choice.get("finish_reason") == "stop" else []
        except (ValueError, KeyError):
            findings = []
        raw_names = [norm(f["name"]) for f in findings]
        accepted = [r for r in d.get("results", []) if r["status"] != "отклонено"]
        ids = {r["proposed_id"] for r in accepted if r.get("proposed_id")}
        names = [e["name"] for e in row["effects"]]
        rows.append(dict(patent=pid, pilot=pid in PILOT, gold=names, error=d.get("error"),
                         seconds=d["total_seconds"], accepted=accepted,
                         names_in_input=[n for n in names if norm(n) in norm(" ".join(source["sentences"].values()))],
                         names_in_raw=[n for n in names if norm(n) in raw_names],
                         mapped=[dict(name=r["name"], ids=r["equivalent_ids"],
                                      retrieved=bool(set(r["equivalent_ids"]) & source["cards"].keys()),
                                      selected=bool(set(r["equivalent_ids"]) & ids))
                                 for r in mapped if r["patent"] == pid]))
    total_seconds = sum(r["seconds"] for r in rows)
    summary = dict(documents=len(rows), errors=sum(bool(r["error"]) for r in rows), seconds=total_seconds,
                   mean_seconds=total_seconds / len(rows), expert_entries=sum(len(r["gold"]) for r in rows),
                   accepted_findings=sum(len(r["accepted"]) for r in rows),
                   id_pairs=sum(len({a["proposed_id"] for a in r["accepted"] if a.get("proposed_id")}) for r in rows),
                   exact_names_in_input=sum(len(r["names_in_input"]) for r in rows),
                   exact_names_in_raw=sum(len(r["names_in_raw"]) for r in rows),
                   mapped=len(mapped),
                   mapped_retrieved=sum(m["retrieved"] for r in rows for m in r["mapped"]),
                   mapped_selected=sum(m["selected"] for r in rows for m in r["mapped"]),
                   mapped_selected_outside_pilot=sum(m["selected"] for r in rows if not r["pilot"] for m in r["mapped"]),
                   mapped_outside_pilot=sum(len(r["mapped"]) for r in rows if not r["pilot"]))
    save(OUT / "Анализ_v01.json", dict(summary=summary, patents=rows))
    body = []
    for r in rows:
        body.append("<h2>" + html.escape(r["patent"]) + "</h2><pre>" +
                    html.escape(json.dumps(r, ensure_ascii=False, indent=2)) + "</pre>")
    page = """<!doctype html><meta charset=utf-8><title>Анализ v15</title>
<style>body{font:16px system-ui;max-width:1000px;margin:2em auto}pre{white-space:pre-wrap}</style>
<h1>Анализ полного прогона v15</h1><p>Весь прогон — выбранные фрагменты 68 описаний и одной формулы.
Три пилотных документа участвовали в настройке проверки. Сопоставление ID основано на проекте сверки,
который требует согласования с руководителем. Полное название — формальный показатель,
синонимы и безымянные механизмы он не учитывает. Отдельные предложенные ID требуют ручной проверки.</p>"""
    page += "<pre>" + html.escape(json.dumps(summary, ensure_ascii=False, indent=2)) + "</pre>"
    (OUT / "Анализ_v01.html").write_text(page + "".join(body), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

"""Сбор экспертных полей и кандидатов цитат для ручного согласования."""
import hashlib
import html
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "Подготовка дообучения Bonsai_v01"
OUT.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def words(text):
    return set(re.findall(r"[а-яёa-z]{5,}", text.casefold()))


def locate(phrase, text):
    if not phrase.strip():
        return []
    pattern = r"\s+".join(re.escape(w) for w in phrase.split())
    return [{"start": m.start(), "end": m.end(), "quote": text[m.start():m.end()]}
            for m in re.finditer(pattern, text, re.I)]


registry = read(BASE / "Экспертный тест RAG_v01/expert.json")
crosswalk = read(BASE / "Экспертный тест RAG_v11/Сверка_экспертных_эффектов_FEText_v01.json")
documents = {}
records = []
for row in registry:
    if row["label_status"] not in {"positive", "explicit_negative"}:
        continue
    pid = row["patent"]
    field = "формула" if pid == "RU2018118437A" else "описания"
    src = BASE / "Экспертный тест RAG_v08" / field / (pid + ".json")
    data = read(src)
    text = "\n\n".join(data["paragraphs"])
    documents[pid] = dict(text=text, source=str(src.relative_to(BASE)), url=data.get("url"),
                          sha256=hashlib.sha256(text.encode()).hexdigest())
    groups = []
    for label, value in row["rows"]:
        if re.search(r"Название\s+ФЭ", label, re.I):
            groups.append({"header": label, "fields": [[label, value]]})
        elif groups:
            groups[-1]["fields"].append([label, value])
    if row["label_status"] == "explicit_negative":
        records.append(dict(patent=pid, expert_status="явный отрицательный контроль",
                            expert_effect=None, expert_fields=[], citations=[], proposed_fields={},
                            ready_for_training=False, review="Проверить весь текст и утвердить пустой ответ",
                            approved_findings=None))
        continue
    assert len(groups) == len(row["effects"]), (pid, len(groups), len(row["effects"]))
    for effect, group in zip(row["effects"], groups):
        fields = group["fields"]
        def get(prefix):
            return "\n".join(v for k, v in fields if k.casefold().startswith(prefix))
        source_fields = dict(name=effect["name"], input=get("вход"), output=get("выход"),
                             object_initial=get("характеристики объекта (началь"),
                             object_final=get("характеристики объекта (конеч"), explanation=get("суть"))
        matches = {k: locate(v, text) for k, v in source_fields.items() if k != "explanation"}
        # Similarity only proposes passages. It never declares a correct quotation.
        query = words(" ".join(source_fields.values()))
        spans = list(re.finditer(r"[^\n]+", text))
        ranked = sorted(spans, key=lambda m: len(words(m.group()) & query), reverse=True)
        candidates = [dict(start=m.start(), end=m.end(), quote=m.group(),
                           shared_words=len(words(m.group()) & query), status="кандидат, проверить")
                      for m in ranked[:2] if words(m.group()) & query]
        mapping = next((m for m in crosswalk if m["patent"] == pid and m["number"] == effect["number"]), {})
        records.append(dict(patent=pid, expert_status="название и поля из экспертного документа",
            expert_source=row["source"], expert_number=effect["number"], expert_effect=effect["name"],
            expert_fields=fields, proposed_fields=source_fields, literal_matches=matches,
            citations=candidates, catalog_proposal=dict(ids=mapping.get("equivalent_ids", []),
                status=mapping.get("status"), note=mapping.get("note"), approved=False),
            ready_for_training=False,
            review="Утвердить цитаты, вход, объект, изменение, контекст и IDFE. Исправить несовпадение экспертного пояснения с патентом, если обнаружится.",
            approved_findings=None))

assert len(documents) == 69
assert sum(r["expert_effect"] is not None for r in records) == 94
for record in records:
    text = documents[record["patent"]]["text"]
    for quote in record["citations"]:
        assert text[quote["start"]:quote["end"]] == quote["quote"]

summary = dict(patents=len(documents), expert_effects=94, negative_controls=1,
               literal_name_matches=sum(bool(r.get("literal_matches", {}).get("name")) for r in records),
               with_expert_input=sum(bool(r["proposed_fields"].get("input")) for r in records),
               with_expert_output=sum(bool(r["proposed_fields"].get("output")) for r in records),
               training_approved=0)
payload = dict(version=1, summary=summary, instruction="Экспертные поля перенесены дословно. Предложения цитат и IDFE требуют согласования. Утверждённые ответы заполняются в approved_findings. Все примеры одного патента должны оставаться в одной части будущей выборки. Эти патенты уже участвовали в отладке.",
               target_fields=["name", "input", "object", "change", "sentence_ids", "context", "idfe"],
               documents=documents, annotations=records)
(OUT / "Разметка_для_согласования_v01.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
page = """<!doctype html><meta charset=utf-8><title>Экспертная разметка для дообучения</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2em auto}article{border-top:2px solid #ccc;margin-top:2em}pre{white-space:pre-wrap}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.5em;vertical-align:top}</style>
<h1>Экспертная разметка для подготовки дообучения</h1>
<p>69 патентов, 94 экспертных эффекта и один отрицательный контроль. Поля экспертов сохранены дословно.
Подбор цитат выполнен автоматически по совпадениям слов. Цитаты воспроизведены точно, их причинный смысл и соответствие эффекту требуют проверки.
Статус всех записей — на согласовании. После проверки необходимо утвердить краткие фразы воздействия, объекта и изменения,
подтверждающие предложения, контекст применения и IDFE. Пустое поле обозначает отсутствие утверждённых данных.
Разные примеры одного патента следует объединить до разделения обучающей и проверочной выборок.
Этот массив уже использовался для настройки программы, для независимой итоговой оценки потребуются дополнительные документы.</p>"""
for n, record in enumerate(records, 1):
    esc = html.escape
    page += f'<article><h2>{n}. {esc(record["patent"])} — {esc(record["expert_effect"] or "Без эффекта по экспертной разметке")}</h2>'
    page += "<table><tr><th>Поле исходного экспертного документа</th><th>Значение</th></tr>"
    for k, v in record["expert_fields"]:
        page += "<tr><td>" + esc(k) + "</td><td>" + esc(v) + "</td></tr>"
    page += "</table><p>" + esc(record["review"]) + "</p>"
    if record.get("catalog_proposal"):
        page += "<p>Предварительная сверка справочника — " + esc(json.dumps(record["catalog_proposal"], ensure_ascii=False)) + "</p>"
    for cite in record["citations"]:
        page += "<p>Кандидат цитаты из патента, позиции " + str(cite["start"]) + "–" + str(cite["end"]) + "</p><blockquote>" + esc(cite["quote"]) + "</blockquote>"
    page += "<p>Утверждённый ответ — пока не заполнен.</p></article>"
(OUT / "Экспертная_разметка_для_проверки_v01.html").write_text(page, encoding="utf-8")
print(json.dumps(summary))

"""Один запрос Bonsai на документ. Запуск только с явным списком патентов."""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PROJECT = BASE / "Экспертный тест RAG_v01/physical_effect_rag-main"
PREVIOUS = BASE / "Экспертный тест RAG_v09"
PORT = 8546


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


PROMPT = """Разбери только текст патента. Карточки справочника содержат гипотезы и могут все оказаться посторонними.
Зафиксируй отдельно каждое прямо названное физическое явление или описанный физический механизм. Для названия, воздействия, объекта и изменения скопируй короткие непрерывные фразы из указанных предложений. Сохрани направление изменения и условия, если они существенны. Для отсутствующего поля верни пустую строку. Одного явного названия достаточно для упоминания. Для безымянного механизма нужны воздействие, объект, изменение и причинная связь. Разрешены соседние предложения одной группы. Программные операции и перечни деталей пропусти.
Определи контекст: применение в предлагаемом решении, известный аналог или неясно. Выбирай ID только при совпадении явного названия или отличительного механизма карточки. При неопределенности оставь ID и основание пустыми, даже если механизм извлечён. Для выбранной карточки дословно скопируй отличительный признак из патента. Если ничего не найдено, верни пустой список."""


def schema(ids):
    fields = {k: {"type": "string"} for k in ("name", "input", "object", "change", "basis")}
    fields.update(sentences={"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 3},
                  context={"type": "string", "enum": ["применение", "аналог", "неясно"]},
                  id={"type": "string", "enum": [""] + list(ids)})
    item = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    return {"type": "object", "properties": {"findings": {"type": "array", "items": item, "maxItems": 5}},
            "required": ["findings"], "additionalProperties": False}


def shortlist(source, retriever):
    # Each passage contributes its own neighbours so a long patent's opening
    # cannot consume the embedding model's entire input window.
    groups = source["paragraphs"].values()
    ranked = []
    for group in groups:
        chunk = " ".join(source["sentences"][str(i)] for i in group)
        ranked.append(retriever.search_examples(chunk, top_k=2))
    cards = {}
    for depth in range(2):
        for results in ranked:
            if depth >= len(results):
                continue
            row = results[depth]
            key = str(row["effect_id"])
            cards.setdefault(key, {"name": row["effect_name"], "definition": str(row["description"] or row["text"])[:380]})
            if len(cards) == 6:
                return cards
    return cards


def check(item, source, cards):
    ids = item["sentences"]
    valid_group = any(all(i in group for i in ids) for group in source["paragraphs"].values())
    if not ids or not valid_group or sorted(set(ids)) != list(range(min(ids), max(ids) + 1)):
        return {"status": "ошибка ссылок"}
    evidence = [source["sentences"][str(i)] for i in sorted(set(ids))]
    def grounded(value):
        return bool(value.strip()) and any(value in sentence for sentence in evidence)
    facts = {k: item[k] for k in ("name", "input", "object", "change") if grounded(item[k])}
    mechanism = all(k in facts for k in ("input", "object", "change"))
    if not mechanism and "name" not in facts:
        return {"status": "недостаточно текстовых оснований", "evidence": evidence}
    candidate = item["id"] if item["id"] in cards and grounded(item["basis"]) else None
    return {"status": "описание механизма" if mechanism else "упоминание", "facts": facts,
            "context": item["context"], "evidence": evidence, "proposed_id": candidate,
            "basis": item["basis"] if candidate else None}


def run(patent, source, retriever, out):
    start = time.monotonic()
    cards = shortlist(source, retriever)
    user_input = dict(source, cards=cards)
    request = {"model": "bonsai-2-9b", "temperature": 0, "seed": 42, "max_tokens": 900,
               "chat_template_kwargs": {"enable_thinking": False},
               "messages": [{"role": "system", "content": PROMPT},
                            {"role": "user", "content": json.dumps(user_input, ensure_ascii=False)}],
               "response_format": {"type": "json_schema", "json_schema": {"name": "findings", "schema": schema(cards)}}}
    stamp = time.monotonic()
    record = {"patent": patent, "request": request, "search_seconds": round(stamp - start, 2)}
    try:
        endpoint = f"http://127.0.0.1:{PORT}/v1/chat/completions"
        with urlopen(Request(endpoint, data=json.dumps(request).encode(), headers={"Content-Type": "application/json"}), timeout=900) as response:
            record["raw"] = json.load(response)
        choice = record["raw"]["choices"][0]
        if choice["finish_reason"] != "stop":
            raise ValueError("Незавершённый ответ: " + str(choice["finish_reason"]))
        items = json.loads(choice["message"]["content"])["findings"]
        record["results"] = [check(item, source, cards) for item in items]
    except Exception as exc:
        record["error"] = str(exc)
    record["response_seconds"] = round(time.monotonic() - stamp, 2)
    record["total_seconds"] = round(time.monotonic() - start, 2)
    save(out, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patents", nargs="+")
    args = parser.parse_args()
    inputs = read(PREVIOUS / "Вход.json")
    for pid in args.patents:
        if pid not in inputs or not re.fullmatch(r"[A-Za-z0-9]+", pid):
            parser.error(f"Нет сохранённого входа v09 для {pid}")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.path.insert(0, str(PROJECT / "src"))
    import torch
    from retriever import FERetriever
    torch.set_num_threads(2)
    retriever = FERetriever(embedding_model=str(BASE / "служебное/rag_20261204/e5"))
    for pid in args.patents:
        out = ROOT / (pid + ".json")
        if not out.exists() or "error" in read(out):
            run(pid, inputs[pid], retriever, out)


if __name__ == "__main__":
    main()

"""Пилот: эффект, роль, доказательство. --prepare создаёт план без запуска моделей."""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PROJECT = BASE / "Экспертный тест RAG_v01/physical_effect_rag-main"
sys.path.insert(0, str(BASE / "Экспертный тест RAG_v16"))
from validation import aliases, catalog_index, name_quote

PATENTS = ["2028603", "2031423", "2050017", "2059110", "2074417",
           "2521147", "RU2018118437A", "RU2213955C2", "RU2253169C1", "RU2256562C2"]
PORT = 8548
PROMPT = """Найди физические эффекты в предложениях патента. Карточки — возможные соответствия.
Сохрани каждое явное название или описанный физический процесс. Для неназванного процесса выбери ID только при совпадении отличительного физического признака. Укажи краткое название, ID (пусто при неопределенности), роль и номера предложений с доказательством. Роль — применение в предложенном устройстве, аналог, нежелательное явление или неясно. Читай соседние предложения: известный способ и прототип относятся к аналогам. Одно явление может иметь несколько ролей в разных фрагментах. Не включай программные операции, перечни компонентов или общие свойства без описанного явления. Не копируй сведения из карточки как доказательство. Пустой список допустим."""
ROLES = ["применение", "аналог", "нежелательное", "неясно"]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    for _ in range(12):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            time.sleep(.5)
    raise RuntimeError(f"Не удалось сохранить {path}")


def prepare():
    inputs = read(BASE / "Экспертный тест RAG_v09/Вход.json")
    claims = "RU2018118437A"
    previous = read(BASE / "Экспертный тест RAG_v09/Полный прогон A" / (claims + ".json"))
    inputs[claims] = json.loads(previous["request"]["messages"][-1]["content"])
    registry = {r["patent"]: r for r in read(BASE / "Экспертный тест RAG_v01/expert.json")}
    plan = []
    for pid in PATENTS:
        source = inputs[pid]
        field = "формула" if pid == claims else "описания"
        full = read(BASE / "Экспертный тест RAG_v08" / field / (pid + ".json"))
        plan.append(dict(patent=pid, source=source, full_text="\n\n".join(full["paragraphs"]),
                         field=field, expert=registry[pid]["effects"]))
    save(ROOT / "План.json", plan)
    report(plan, "Подготовлено. Модель ещё не запускалась.")
    return plan


def candidates(source, retriever):
    catalog = catalog_index()
    found = {}
    for key, card in catalog.items():
        if any(name_quote(a, sentence) for a in aliases(card["name"])
               for sentence in source["sentences"].values()):
            found[key] = {**card, "search": "название"}
    ranked = []
    for group in source["paragraphs"].values():
        passage = " ".join(source["sentences"][str(i)] for i in group)
        ranked.append(retriever.search_examples(passage, top_k=2))
    for depth in range(2):
        for results in ranked:
            if depth < len(results):
                key = str(results[depth]["effect_id"])
                if key in catalog and len(found) < 10:
                    found.setdefault(key, {**catalog[key], "search": "E5"})
    return dict(list(found.items())[:10])


def request_for(source, cards):
    properties = dict(name={"type": "string", "maxLength": 100},
                      id={"type": "string", "enum": [""] + list(cards)},
                      role={"type": "string", "enum": ROLES},
                      sentences={"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 3})
    schema = {"type": "object", "properties": {"findings": {"type": "array", "maxItems": 8,
              "items": {"type": "object", "properties": properties, "required": list(properties),
                        "additionalProperties": False}}}, "required": ["findings"], "additionalProperties": False}
    return dict(model="bonsai-2-9b", temperature=0, seed=42, max_tokens=900,
                chat_template_kwargs={"enable_thinking": False},
                messages=[dict(role="system", content=PROMPT),
                          dict(role="user", content=json.dumps(dict(source, cards=cards), ensure_ascii=False))],
                response_format={"type": "json_schema", "json_schema": {"name": "findings", "schema": schema}})


def validate(item, source, cards):
    ids = sorted(set(item["sentences"]))
    if not ids or any(str(i) not in source["sentences"] for i in ids):
        return dict(item=item, status="отклонено", reason="Некорректная ссылка")
    evidence = {str(i): source["sentences"][str(i)] for i in ids}
    if not any(all(i in group for i in ids) for group in source["paragraphs"].values()):
        return dict(item=item, evidence=evidence, status="требует смысловой проверки",
                    reason="Ссылки относятся к разным фрагментам", proposed_id=None)
    key = item["id"]
    card = cards.get(key)
    named = bool(card and any(name_quote(a, s) for a in aliases(card["name"]) for s in evidence.values()))
    context = {}
    for group in source["paragraphs"].values():
        for i in ids:
            if i in group:
                pos = group.index(i)
                for j in group[max(0, pos-1):pos+2]:
                    context[str(j)] = source["sentences"][str(j)]
    markers = {i: s for i, s in context.items()
               if re.search(r"прототип|известн|известен|аналог|недостаток", s, re.I)}
    role_status = "возможное описание аналога — проверить" if markers and item["role"] == "применение" else "требует проверки контекста"
    return dict(item=item, evidence=evidence, context=context, context_markers=markers,
                proposed_id=key if card else None,
                status="название подтверждено текстом" if named else "требует смысловой проверки",
                role_status=role_status)


def report(plan, state, destination=None):
    parts = ["<!doctype html><meta charset=utf-8><title>Пилот v17</title>",
             "<style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}pre{white-space:pre-wrap;background:#f1f2f2;padding:16px}details{margin:12px 0}</style>",
             "<h1>Эффект, роль и доказательство · v17</h1><p>" + html.escape(state) + "</p>",
             "<p>Для сравнения используются те же выбранные фрагменты v09 (девять описаний и одна формула). Роль и смысловые совпадения проверяются вручную.</p>"]
    done = sum((ROOT / (row["patent"] + ".json")).exists() for row in plan)
    parts.append(f"<p>Сохранено {done} из {len(plan)}.</p>")
    parts.append("<details><summary>Инструкция Bonsai</summary><pre>" + html.escape(PROMPT) + "</pre></details>")
    crosswalk = read(BASE / "Экспертный тест RAG_v11/Сверка_экспертных_эффектов_FEText_v01.json")
    mapping = {(r["patent"], r["number"]): r["equivalent_ids"] for r in crosswalk}
    for row in plan:
        pid = row["patent"]
        path = ROOT / (pid + ".json")
        expert = []
        for effect in row["expert"]:
            ids = mapping.get((pid, effect["number"]), [])
            expert.append(f'№ {effect["number"]} · {effect["name"]} (IDFE {", ".join(ids) if ids else "не установлен"})')
        parts.append("<h2>" + pid + "</h2><p><b>Эксперты</b> — " + html.escape("; ".join(expert) or "Без эффекта") + "</p>")
        found = []
        matches = []
        match_summary = "Ожидает обработки"
        if path.exists():
            data = read(path)
            for result in data.get("results", []):
                item = result["item"]
                found.append(f'IDFE {item["id"] or "не указан"} · {item["name"]} — {result["status"]}')
            if not found:
                found.append(data.get("error", "Модель вернула пустой список"))
            for effect in row["expert"]:
                ids = mapping.get((pid, effect["number"]), [])
                for key in ids:
                    matched = [r for r in data.get("results", [])
                               if r["item"]["id"] == key]
                    if matched:
                        statuses = ", ".join(sorted({r["status"] for r in matched}))
                        matches.append(f'IDFE {key} · {effect["name"]} (№ {effect["number"]}; {statuses})')
            match_summary = "; ".join(matches) or ("Ответ с ошибкой" if data.get("error") else "Совпадений по установленным IDFE нет")
        parts.append("<p><b>Bonsai</b> — " + html.escape("; ".join(found) or "Ожидает обработки") + "</p>")
        parts.append("<p style='background:#e8efe6;padding:10px'><b>Совпадения с экспертом</b> — " + html.escape(match_summary) + "</p>")
        parts.append("<details><summary>Входные предложения</summary><pre>" + html.escape(json.dumps(row["source"], ensure_ascii=False, indent=2)) + "</pre></details>")
        parts.append("<details><summary>Полный исходный текст (" + html.escape(row["field"]) + ")</summary><pre>" + html.escape(row["full_text"]) + "</pre></details>")
        if path.exists():
            parts.append("<details><summary>Протокол</summary><pre>" + html.escape(path.read_text(encoding="utf-8")) + "</pre></details>")
    target = destination or ROOT / "Отчёт.html"
    tmp = target.with_suffix(".tmp")
    tmp.write_text("".join(parts), encoding="utf-8")
    tmp.replace(target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    plan = prepare()
    if not args.run:
        return
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.path.insert(0, str(PROJECT / "src"))
    import torch
    from retriever import FERetriever
    torch.set_num_threads(2)
    retriever = FERetriever(embedding_model=str(BASE / "служебное/rag_20261204/e5"))
    runtime = BASE / "Локальный ИИ"
    with (ROOT / "server.log").open("a") as log:
        server = subprocess.Popen([str(runtime / "llama-cpu/llama-server.exe"), "-m",
            str(runtime / "Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf"), "--host", "127.0.0.1",
            "--port", str(PORT), "--alias", "bonsai-2-9b", "-c", "8192", "-t", "6", "-ngl", "0",
            "--parallel", "1"], stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if server.poll() is not None:
                    raise RuntimeError("Сервер завершился")
                try:
                    with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("Модель не ответила")
            for row in plan:
                pid, source = row["patent"], row["source"]
                path = ROOT / (pid + ".json")
                if path.exists() and "error" not in read(path):
                    continue
                report(plan, "Обрабатывается " + pid)
                started = time.monotonic()
                cards = candidates(source, retriever)
                payload = request_for(source, cards)
                record = dict(patent=pid, request=payload, search_seconds=time.monotonic()-started)
                try:
                    with urlopen(Request(f"http://127.0.0.1:{PORT}/v1/chat/completions",
                                         data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"}), timeout=900) as response:
                        record["raw"] = json.load(response)
                    choice = record["raw"]["choices"][0]
                    if choice["finish_reason"] != "stop":
                        raise ValueError("Незавершённый ответ")
                    items = json.loads(choice["message"]["content"])["findings"]
                    record["results"] = [validate(item, source, cards) for item in items]
                except Exception as exc:
                    record["error"] = str(exc)
                record["total_seconds"] = round(time.monotonic()-started, 2)
                save(path, record)
            report(plan, "Прогон завершён")
        except Exception as exc:
            report(plan, "Остановлен — " + str(exc))
            raise
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()

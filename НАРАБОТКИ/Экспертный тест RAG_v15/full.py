"""Полный прогон v15 на входных фрагментах эксперимента v09."""
import html
import json
import os
import subprocess
import sys
import time
from urllib.request import urlopen

from run import BASE, PORT, PREVIOUS, PROJECT, ROOT, read, run

OUT = ROOT / "Полный прогон"
CLAIMS = "RU2018118437A"
PILOT = {"RU2504006C1", "RU2445654C2", "RU2521146C1"}


def report(labels, state):
    rows = []
    errors = 0
    for pid, names in labels.items():
        path = OUT / (pid + ".json")
        if not path.exists():
            continue
        data = read(path)
        errors += int("error" in data)
        findings = [r for r in data.get("results", []) if r["status"] != "отклонено"]
        ids = ", ".join(str(r["proposed_id"]) for r in findings if r.get("proposed_id"))
        fields = [pid, "пилот" if pid in PILOT else "остальные", "формула" if pid == CLAIMS else "описание",
                  ", ".join(names) or "без эффекта", str(len(findings)), ids, str(data.get("total_seconds", "")),
                  data.get("error", "готово")]
        rows.append("<tr>" + "".join("<td>" + html.escape(v) + "</td>" for v in fields)
                    + f'<td><a href="{pid}.json">Запрос и ответ</a></td></tr>')
    page = f"""<!doctype html><meta charset=utf-8><title>Полный тест v15</title>
<style>body{{font:16px system-ui;margin:2em}}td,th{{padding:.4em;border-bottom:1px solid #ccc;text-align:left}}</style>
<h1>Bonsai 2 9B · полный тест v15</h1><p>{html.escape(state)}</p>
<p>Сохранено {len(rows)} из {len(labels)}. С ошибкой: {errors}.</p>
<table><tr><th>Патент</th><th>Группа</th><th>Источник</th><th>Эксперт</th><th>Принято находок</th>
<th>Предложенные IDFE</th><th>Секунды</th><th>Статус</th><th>Протокол</th></tr>{''.join(rows)}</table>"""
    tmp = OUT / "отчёт.tmp"
    tmp.write_text(page, encoding="utf-8")
    for attempt in range(6):
        try:
            tmp.replace(OUT / "Отчёт.html")
            break
        except PermissionError:
            time.sleep(.4)


def main():
    OUT.mkdir(exist_ok=True)
    registry = read(BASE / "Экспертный тест RAG_v01/expert.json")
    labels = {r["patent"]: [e["name"] for e in r["effects"]] for r in registry
              if r["label_status"] in {"positive", "explicit_negative"}}
    inputs = read(PREVIOUS / "Вход.json")
    previous = read(PREVIOUS / "Полный прогон A" / (CLAIMS + ".json"))
    inputs[CLAIMS] = json.loads(previous["request"]["messages"][-1]["content"])
    assert len(labels) == 69 and inputs.keys() == labels.keys()
    report(labels, "Загрузка модели")
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.path.insert(0, str(PROJECT / "src"))
    runtime = BASE / "Локальный ИИ"
    with (OUT / "server.log").open("a") as log:
        server = subprocess.Popen([str(runtime / "llama-cpu/llama-server.exe"), "-m",
            str(runtime / "Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf"), "--host", "127.0.0.1", "--port", str(PORT),
            "--alias", "bonsai-2-9b", "-c", "8192", "-t", "6", "-ngl", "0", "--parallel", "1"],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            import torch
            from retriever import FERetriever
            torch.set_num_threads(2)
            retriever = FERetriever(embedding_model=str(BASE / "служебное/rag_20261204/e5"))
            for _ in range(180):
                if server.poll() is not None:
                    raise RuntimeError("Сервер завершился")
                try:
                    with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("Сервер не ответил")
            for pid in sorted(labels, key=lambda p: (p in PILOT, p)):
                path = OUT / (pid + ".json")
                if path.exists() and "error" not in read(path):
                    continue
                report(labels, "Обрабатывается " + pid)
                if server.poll() is not None:
                    raise RuntimeError("Сервер завершился")
                run(pid, inputs[pid], retriever, path)
            report(labels, "Прогон завершён")
        except Exception as exc:
            report(labels, "Остановлен: " + str(exc))
            raise
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()

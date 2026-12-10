"""Сравнительный запуск v16 с Bonsai 2 27B."""
import html
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
sys.path.append(str(BASE / "Экспертный тест RAG_v16"))
import run as pipeline

PATENTS = ["RU2445654C2", "RU2253169C1", "RU2521146C1"]
PORT = 8549


def report(status, labels):
    page = '<!doctype html><meta charset=utf-8><title>v16 · 27B</title><style>body{font:16px system-ui;margin:3em}pre{white-space:pre-wrap}</style><h1>Bonsai 2 27B · v16</h1>'
    page += '<p>' + html.escape(status) + '</p>'
    for pid in PATENTS:
        page += '<h2>' + pid + '</h2><p>Эксперты — ' + html.escape(", ".join(labels[pid])) + '</p>'
        path = ROOT / (pid + ".json")
        if path.exists():
            page += '<details open><summary>Результат и запрос</summary><pre>' + html.escape(path.read_text(encoding="utf8")) + '</pre></details>'
    (ROOT / "Отчёт.html").write_text(page, encoding="utf8")


def main():
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.path.insert(0, str(pipeline.PROJECT / "src"))
    inputs = pipeline.read(pipeline.PREVIOUS / "Вход.json")
    labels = {r["patent"]: [e["name"] for e in r["effects"]] for r in pipeline.read(BASE / "Экспертный тест RAG_v01/expert.json")}
    pipeline.PORT = PORT
    report("Загрузка весов", labels)
    runtime = BASE / "Локальный ИИ"
    model = BASE / "Комплект для ПК руководителя_v01/models/Bonsai-2-27B.gguf"
    with (ROOT / "server.log").open("a") as log:
        server = subprocess.Popen([str(runtime / "llama-cpu/llama-server.exe"), "-m", str(model),
            "--alias", "bonsai-2-27b", "--host", "127.0.0.1", "--port", str(PORT),
            "-c", "8192", "-t", "6", "-ngl", "0", "--parallel", "1"],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if server.poll() is not None:
                    raise RuntimeError("Сервер завершился при загрузке")
                try:
                    with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("Модель не ответила")
            import torch
            from retriever import FERetriever
            torch.set_num_threads(2)
            retriever = FERetriever(embedding_model=str(BASE / "служебное/rag_20261204/e5"))
            for pid in PATENTS:
                report("Обрабатывается " + pid, labels)
                pipeline.run(pid, inputs[pid], retriever, ROOT / (pid + ".json"))
                if server.poll() is not None:
                    raise RuntimeError("Сервер завершился")
            report("Прогон завершён", labels)
        except Exception as exc:
            report("Остановлен — " + str(exc), labels)
            raise
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()

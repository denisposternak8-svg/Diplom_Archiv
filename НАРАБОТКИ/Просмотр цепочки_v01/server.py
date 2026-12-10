"""Локальный просмотр сохранённого прогона и запуск одного патента через v16."""
import copy
import datetime
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PATENT = "2031423"
PIPELINE = BASE / "Экспертный тест RAG_v16"
MODEL_PORT = 8547
LOCK = threading.Lock()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


prior = read(BASE / "Экспертный тест RAG_v15/Полный прогон" / (PATENT + ".json"))
source = json.loads(prior["request"]["messages"][-1]["content"])
full = read(BASE / "Экспертный тест RAG_v08/описания" / (PATENT + ".json"))
expert = next(r for r in read(BASE / "Экспертный тест RAG_v01/expert.json") if r["patent"] == PATENT)
STATE = dict(mode="Сохранённый прогон v15", running=False, stage="saved", elapsed=0,
             patent=PATENT, full_text="\n\n".join(full["paragraphs"]), source=source,
             expert=expert["effects"], request=prior["request"], raw=prior["raw"],
             results=prior.get("results", []), seconds=prior["total_seconds"],
             events=[], error=prior.get("error"), protocol=str(BASE / "Экспертный тест RAG_v15/Полный прогон" / (PATENT + ".json")))
CODES = {name: (PIPELINE / name).read_text(encoding="utf-8-sig") for name in ("run.py", "validation.py")}
CODES["retriever.py"] = (BASE / "Экспертный тест RAG_v01/physical_effect_rag-main/src/retriever.py").read_text(encoding="utf-8-sig")
CODES["server.py"] = Path(__file__).read_text(encoding="utf-8-sig")


def update(stage, message, **values):
    with LOCK:
        STATE.update(stage=stage, **values)
        STATE["events"].append(dict(time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                    message=message))


def worker():
    server = None
    log = None
    started = time.monotonic()
    folder = ROOT / "Прогоны" / datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder.mkdir(parents=True)
    try:
        with LOCK:
            STATE["protocol"] = str(folder / (PATENT + ".json"))
        for name in ("run.py", "validation.py"):
            (folder / name).write_text(CODES[name], encoding="utf-8")
        (folder / "Версии.json").write_text(json.dumps(
            {name: hashlib.sha256(code.encode()).hexdigest() for name, code in CODES.items()}, indent=2), encoding="utf-8")
        os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
        sys.path.insert(0, str(PIPELINE))
        spec = importlib.util.spec_from_file_location("trace_pipeline", PIPELINE / "run.py")
        pipeline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pipeline)
        pipeline.PORT = MODEL_PORT
        runtime = BASE / "Локальный ИИ"
        log = (folder / "server.log").open("w", encoding="utf-8")
        update("load", "Загружаются Bonsai 2 9B и E5", log_path=str(folder / "server.log"))
        server = subprocess.Popen([str(runtime / "llama-cpu/llama-server.exe"), "-m",
            str(runtime / "Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf"), "--alias", "bonsai-2-9b",
            "--host", "127.0.0.1", "--port", str(MODEL_PORT), "-c", "8192", "-t", "6",
            "-ngl", "0", "--parallel", "1"], stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        import torch
        sys.path.insert(0, str(pipeline.PROJECT / "src"))
        from retriever import FERetriever
        torch.set_num_threads(2)
        retriever = FERetriever(embedding_model=str(BASE / "служебное/rag_20261204/e5"))
        for _ in range(180):
            if server.poll() is not None:
                raise RuntimeError("Процесс модели завершился при загрузке")
            try:
                with urlopen(f"http://127.0.0.1:{MODEL_PORT}/health", timeout=2):
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("Модель не ответила при загрузке")
        original_shortlist = pipeline.shortlist
        original_check = pipeline.check
        original_urlopen = pipeline.urlopen
        def shortlist(*args):
            update("retrieval", "Поиск карточек по названиям и через E5/LanceDB")
            return original_shortlist(*args)
        def traced_request(request, **kwargs):
            payload = json.loads(request.data)
            update("model", "Точный запрос отправлен Bonsai; ожидается ответ", request=payload)
            (folder / "Запрос.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return original_urlopen(request, **kwargs)
        def check(*args):
            update("validation", "Ответ получен, проверяются цитаты и номера справочника")
            return original_check(*args)
        pipeline.shortlist, pipeline.urlopen, pipeline.check = shortlist, traced_request, check
        # The exact previously selected sentences remain the input of this comparison.
        selected = {k: v for k, v in source.items() if k != "cards"}
        pipeline.run(PATENT, selected, retriever, folder / (PATENT + ".json"))
        result = read(folder / (PATENT + ".json"))
        update("error" if result.get("error") else "done", result.get("error") or "Прогон сохранён",
               raw=result.get("raw"), results=result.get("results", []), error=result.get("error"),
               seconds=result["total_seconds"])
    except Exception as exc:
        update("error", str(exc), error=str(exc))
    finally:
        if server is not None and server.poll() is None:
            server.terminate()
            server.wait()
        if log:
            log.close()
        with LOCK:
            STATE.update(running=False, elapsed=round(time.monotonic() - started, 1))
            (folder / "Состояние.json").write_text(json.dumps(STATE, ensure_ascii=False, indent=2), encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    def respond(self, data, kind="application/json; charset=utf-8", code=200):
        encoded = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path == "/":
            self.respond((ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            with LOCK:
                state = copy.deepcopy(STATE)
            if state.get("running"):
                state["elapsed"] = round(time.monotonic() - state["started"], 1)
            path = state.get("log_path")
            state["log"] = Path(path).read_text(encoding="utf-8", errors="replace")[-9000:] if path and Path(path).exists() else ""
            self.respond(state)
        elif self.path == "/api/code":
            self.respond(CODES)
        else:
            self.respond({"error": "Не найдено"}, code=404)

    def do_POST(self):
        if self.path != "/api/start":
            self.respond({"error": "Не найдено"}, code=404)
            return
        with LOCK:
            if STATE["running"]:
                self.respond({"error": "Прогон уже выполняется"}, code=409)
                return
            STATE.update(mode="Новый прогон v16", running=True, stage="load", started=time.monotonic(),
                         events=[], error=None, raw=None, results=[], request=None, seconds=None)
        threading.Thread(target=worker, daemon=True).start()
        self.respond({"started": True})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

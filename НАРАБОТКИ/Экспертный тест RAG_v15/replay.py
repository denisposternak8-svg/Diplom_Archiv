"""Повторяет только программную проверку записанных ответов v14."""
import json
from pathlib import Path

from run import ROOT, read, save
from validation import catalog_index, check


def replay(path):
    previous = read(path)
    source = json.loads(previous["request"]["messages"][-1]["content"])
    choice = previous["raw"]["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError(f"Незавершённый ответ в {path}")
    findings = json.loads(choice["message"]["content"])["findings"]
    return {"patent": previous["patent"], "protocol": str(path.relative_to(ROOT.parent)),
            "comparison": [{"model": item, "v14": old, "v15": check(item, source, source["cards"], catalog_index())}
                           for item, old in zip(findings, previous["results"], strict=True)]}


if __name__ == "__main__":
    previous_dir = ROOT.parent / "Экспертный тест RAG_v14"
    protocols = sorted(previous_dir.glob("RU*.json"))
    if not protocols:
        raise SystemExit("Протоколы v14 не найдены")
    save(ROOT / "Повторная проверка.json", [replay(path) for path in protocols])

"""Подготовка поисковой версии единого справочника. Исходные карточки сохраняются."""
import json
import re
import sqlite3
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "Единая база"
TRANSLATE = str.maketrans("ABCEHKMOPTXYabcehkmoptxy", "АВСЕНКМОРТХУавсенкмортху")


def clean(text):
    def repair(m):
        word = m.group()
        return word.translate(TRANSLATE) if re.search("[а-яё]", word, re.I) and re.search("[a-z]", word, re.I) else word
    return re.sub(r"[A-Za-zА-Яа-яЁё]+", repair, text or "").strip()


def key(text):
    return re.sub(r"[^а-яa-z0-9]+", "", clean(text).casefold().replace("ё", "е"))


def main():
    data = json.loads((ROOT / "Единый справочник ФЭ_v02.json").read_text(encoding="utf8"))
    groups = defaultdict(list)
    cards = []
    redirects = {}
    repaired = 0
    # Main FEText cards appear first and keep their IDs.
    for original in data["effects"]:
        row = dict(original)
        row["name"] = clean(row["name"])
        row["description"] = clean(row["description"])
        if row["name"] != original["name"] or row["description"] != original["description"]:
            repaired += 1
        name_key = key(row["name"])
        equivalent = None
        # Same cleaned title plus closely matching description; preserve source data.
        if not row["status"].startswith("экспертная"):
            for candidate in groups[name_key]:
                a, b = key(row["description"]), key(candidate["description"])
                # Numbers and comparison signs must agree; similar titles alone are insufficient.
                signature = lambda s: re.findall(r"[+−–-]?\d+(?:[.,]\d+)?|[<>≤≥±]", s)
                if (min(len(a), len(b)) >= 80
                    and signature(row["description"]) == signature(candidate["description"])
                    and SequenceMatcher(None, a, b, autojunk=False).ratio() >= .96):
                    equivalent = candidate
                    break
        if equivalent:
            redirects[row["id"]] = equivalent["id"]
            equivalent["sources"] += row["sources"]
            continue
        cards.append(row)
        if not row["status"].startswith("экспертная"):
            groups[name_key].append(row)
    # Distinct spellings confirmed by the definitions in the reference catalogue.
    synonyms = {
        "FE00004": ["эффект Коттон-Мутона", "эффект Фохта", "магнитное двулучепреломление"],
        "FE00550": ["эффект Нернста-Эттингсгаузена", "эффект Нернста-Эттингхаузена", "эффект Нернста-Эттингсхаузена"],
        "FE00459": ["термокапиллярный эффект", "термокапиллярное течение", "термоиндуцированные капиллярные течения"],
    }
    for card in cards:
        card["aliases"] = synonyms.get(card["id"], [])
    summary = dict(cards=len(cards), merged=len(redirects), cleaned=repaired,
                   source_cards=len(data["effects"]), statuses=dict(
                       (s, sum(c["status"] == s for c in cards)) for s in sorted({c["status"] for c in cards})),
                   source_records=data["summary"]["source_records"])
    result = dict(summary=summary, redirects=redirects, effects=cards)
    (ROOT / "Единый справочник ФЭ_v03.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    source_db = sqlite3.connect((ROOT / "Единый справочник ФЭ_v02.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    target_db = sqlite3.connect(ROOT / "Единый справочник ФЭ_v03.sqlite")
    source_db.backup(target_db)
    target_db.executescript("""
        CREATE TABLE IF NOT EXISTS catalog_v03(id TEXT PRIMARY KEY, name TEXT, description TEXT,
            status TEXT, aliases_json TEXT, payload_json TEXT);
        CREATE TABLE IF NOT EXISTS catalog_redirects(old_id TEXT PRIMARY KEY, current_id TEXT);
        DELETE FROM catalog_v03;
        DELETE FROM catalog_redirects;
    """)
    target_db.executemany("INSERT INTO catalog_v03 VALUES(?,?,?,?,?,?)",
        [(c["id"], c["name"], c["description"], c["status"], json.dumps(c["aliases"], ensure_ascii=False),
          json.dumps(c, ensure_ascii=False)) for c in cards])
    target_db.executemany("INSERT INTO catalog_redirects VALUES(?,?)", redirects.items())
    target_db.commit()
    assert target_db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    target_db.close()
    source_db.close()
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

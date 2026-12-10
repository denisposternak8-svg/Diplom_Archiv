"""Единые ID, исходные номера с пространством имён, осторожная дедупликация."""
import csv
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent / "НАРАБОТКИ"
OUT = ROOT / "Единая база"
OLD = OUT / "Единая база физических эффектов_v01.sqlite"
NEW = OUT / "Единый справочник ФЭ_v02.building.sqlite"
FINAL = OUT / "Единый справочник ФЭ_v02.sqlite"


def norm(text):
    # Preserve punctuation, formula signs, units and letter case in formulas.
    return " ".join(str(text or "").split())


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    if NEW.exists() or FINAL.exists():
        raise FileExistsError(NEW)
    src = sqlite3.connect(OLD.resolve().as_uri() + "?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    db = sqlite3.connect(NEW)
    src.backup(db)
    db.executescript("""
    CREATE TABLE unified_effects(id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT,
       input TEXT, output TEXT, object TEXT, application TEXT, literature TEXT, status TEXT NOT NULL);
    CREATE TABLE unified_sources(source TEXT NOT NULL, number TEXT NOT NULL, record_key TEXT NOT NULL,
       unified_id TEXT REFERENCES unified_effects(id), relation TEXT NOT NULL, payload TEXT NOT NULL,
       PRIMARY KEY(source,record_key));
    CREATE TABLE unified_review(unified_id TEXT, candidate_id TEXT, reason TEXT,
       PRIMARY KEY(unified_id,candidate_id));
    """)
    cards = {}
    exact = {}
    names = defaultdict(set)
    fetext = {}

    def add(name, description, fields, status):
        key = (norm(name), norm(description))
        if all(key) and key in exact:
            return exact[key]
        uid = f"FE{len(cards)+1:05d}"
        card = dict(id=uid, name=name, description=description, **fields, status=status)
        cards[uid] = card
        if all(key):
            exact[key] = uid
        name_key = re.sub(r"[^а-яa-z0-9]+", "", name.casefold().replace("ё", "е"))
        if name_key:
            for other in names[name_key]:
                db.execute("INSERT OR IGNORE INTO unified_review VALUES(?,?,?)",
                           (uid, other, "Совпало название, описание требует сверки"))
            names[name_key].add(uid)
        db.execute("INSERT INTO unified_effects VALUES(?,?,?,?,?,?,?,?,?)",
                   tuple(card[k] for k in ("id", "name", "description", "input", "output", "object", "application", "literature", "status")))
        return uid

    def link(source, number, record, uid, relation, payload):
        db.execute("INSERT INTO unified_sources VALUES(?,?,?,?,?,?)",
                   (source, str(number), str(record), uid, relation, json.dumps(payload, ensure_ascii=False)))

    def fields(inp="", out="", obj="", app="", lit=""):
        return dict(input=inp or "", output=out or "", object=obj or "", application=app or "", literature=lit or "")

    file = WORK / "Экспертный тест RAG_v01/physical_effect_rag-main/data/parsed_effects.csv"
    with file.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            uid = add(row["name"], row["description"], fields(row["input_params"], row["output_params"], row["object"], row["application"], row["literature"]), "основной FEText")
            fetext[row["id"]] = uid
            link("FEText", row["id"], row["id"], uid, "исходная карточка", row)

    for r in src.execute("SELECT * FROM effect_records ORDER BY record_id"):
        payload = json.loads(r["payload_json"])
        source = r["source_id"] + "/" + r["source_table"]
        name = payload.get("name") or payload.get("TITLE") or ""
        desc = payload.get("text") or payload.get("ESSEN") or ""
        if not name.strip() or not desc.strip():
            link(source, r["source_effect_id"], r["record_id"], None, "неполная исходная запись", payload)
            continue
        key = (norm(name), norm(desc))
        relation = "точное совпадение названия и описания" if key in exact else "дополнительная карточка, сверить"
        uid = add(name, desc, fields(payload.get("textInp") or payload.get("VXOD"), payload.get("textOut") or payload.get("EXIT"),
                                     payload.get("textObj") or payload.get("OBJ"), payload.get("textApp") or payload.get("APL"),
                                     payload.get("textLit") or "\n".join(str(payload.get(f"LIT{i}") or "") for i in range(1,7))),
                  "дополнительный источник — сверить")
        link(source, r["source_effect_id"], r["record_id"], uid, relation, payload)

    registry = read(WORK / "Экспертный тест RAG_v01/expert.json")
    crosswalk = read(WORK / "Экспертный тест RAG_v11/Сверка_экспертных_эффектов_FEText_v01.json")
    mapping = {(r["patent"], r["number"], r["name"]): r for r in crosswalk}
    for r in registry:
        for index, effect in enumerate(r["effects"]):
            m = mapping.get((r["patent"], effect["number"], effect["name"]), {})
            ids = [fetext[k] for k in m.get("equivalent_ids", []) if k in fetext]
            evidence = m.get("evidence", [])
            description = "\n".join(str(f.get("text", "")) for f in evidence if f.get("field") == "Суть ФЭ")
            if len(set(ids)) == 1:
                uid = ids[0]
                relation = "предварительная экспертная сверка"
            else:
                uid = add(effect["name"], description, fields(), "экспертная запись — проверить физический смысл")
                relation = "экспертная карточка, сверить"
            link("Эксперт/" + r["source"], effect["number"], f'{r["patent"]}:{index}', uid, relation,
                 dict(patent=r["patent"], effect=effect, crosswalk=m))
    for r in src.execute("SELECT * FROM src_indexFE__NameEffect"):
        link("indexFE/NameEffect", r["Id"], r["Id"], None, "указатель названий, требует привязки", dict(r))
    db.execute("CREATE INDEX unified_sources_by_id ON unified_sources(unified_id)")
    db.commit()
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    summary = dict(cards=len(cards), statuses=dict(db.execute("SELECT status,count(*) FROM unified_effects GROUP BY status")),
                   source_records=db.execute("SELECT count(*) FROM unified_sources").fetchone()[0],
                   review_pairs=db.execute("SELECT count(*) FROM unified_review").fetchone()[0],
                   unlinked=db.execute("SELECT count(*) FROM unified_sources WHERE unified_id IS NULL").fetchone()[0])
    for card in cards.values():
        card["sources"] = [dict(source=s, number=n, record_key=k, relation=rel)
                           for s,n,k,rel in db.execute("SELECT source,number,record_key,relation FROM unified_sources WHERE unified_id=?", (card["id"],))]
    (OUT / "Единый справочник ФЭ_v02.json").write_text(json.dumps(dict(summary=summary, effects=list(cards.values())), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    db.close()
    src.close()
    NEW.replace(FINAL)


if __name__ == "__main__":
    main()

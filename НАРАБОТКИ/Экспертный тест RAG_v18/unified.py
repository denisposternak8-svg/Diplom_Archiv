"""Поиск по единому справочнику с сохранением происхождения карточек."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from validation import aliases, name_quote

BASE = Path(__file__).resolve().parents[1]
FILE = BASE.parent / "БД/Единая база/Единый справочник ФЭ_v02.json"


def load_catalog():
    rows = json.loads(FILE.read_text(encoding="utf8"))["effects"]
    cards = {}
    mapping = {}
    for row in rows:
        for source in row["sources"]:
            if source["source"].startswith("Эксперт/"):
                patent, _, index = source["record_key"].partition(":")
                mapping[(patent, source["number"])] = row["id"]
        # Expert-only descriptions were derived from these benchmark patents.
        if row["status"].startswith("экспертная"):
            continue
        cards[row["id"]] = {"name": row["name"], "definition": row["description"][:450],
                            "catalog_status": row["status"]}
    return cards, mapping


class UnifiedRetriever:
    def __init__(self, embedding_model):
        from sentence_transformers import SentenceTransformer
        self.cards, _ = load_catalog()
        self.ids = list(self.cards)
        self.embedder = SentenceTransformer(embedding_model)
        fingerprint = hashlib.sha256(FILE.read_bytes()).hexdigest()[:16]
        cache = Path(__file__).parent / f"e5_{fingerprint}.npy"
        if cache.exists():
            self.vectors = np.load(cache, allow_pickle=False)
        else:
            texts = ["passage: " + c["name"] + ". " + c["definition"] for c in self.cards.values()]
            self.vectors = self.embedder.encode(texts, batch_size=16, normalize_embeddings=True,
                                                show_progress_bar=True)
            np.save(cache, self.vectors)
        assert len(self.vectors) == len(self.ids)

    def candidates(self, source):
        found = {}
        for key, card in self.cards.items():
            if any(name_quote(a, s) for a in aliases(card["name"]) for s in source["sentences"].values()):
                found[key] = {**card, "search": "название"}
        passages = ["query: " + " ".join(source["sentences"][str(i)] for i in group)
                    for group in source["paragraphs"].values()]
        query = self.embedder.encode(passages, normalize_embeddings=True)
        scores = query @ self.vectors.T
        # Prefer direct names, then best semantic neighbour per passage.
        ranked = np.argsort(-scores, axis=1)[:, :3]
        for depth in range(3):
            for index in ranked[:, depth]:
                key = self.ids[int(index)]
                if len(found) >= 10:
                    break
                found.setdefault(key, {**self.cards[key], "search": "E5"})
        return dict(list(found.items())[:10])


ANALOG = re.compile(r"\b(?:известен|известна|известно|известны|известный|прототип[а-я]*|аналог[а-я]*)\b", re.I)
APPLICATION = re.compile(r"\b(?:предлагаем[а-я]*|заявляем[а-я]*|настоящее изобретение|согласно изобретению|в данном изобретении)\b", re.I)
NEGATIVE = re.compile(r"\b(?:нежелательн[а-я]*|недостат[а-я]*|вредн[а-я]*|паразитн[а-я]*)\b", re.I)
PHYSICAL_CHANGE = re.compile(r"измен|возник|увелич|уменьш|сниж|повыш|поворот|вращ|отраж|прелом|поглощ|выдел|выталки|индуц|преобраз|разлага|завис|нагрев|охлаж|деформ|сжим|расшир", re.I)
PHYSICAL_TERM = re.compile(r"температур|давлен|свет|поляризац|магнит|электр|ток|тепл|луч|волна|сопротивлен|вязкост|плотност|сил[ауые]|напряж|заряд|пол[еяю]|излучен", re.I)


def validate(item, source, cards):
    key = item["id"]
    card = cards.get(key)
    evidence = {}
    witnesses = []
    for i in sorted(set(item["sentences"])):
        sentence = source["sentences"].get(str(i), "")
        if not re.search(r"[а-яё]{3,}", sentence, re.I):
            continue
        evidence[str(i)] = sentence
        literal = next((q for a in aliases(card["name"]) if (q := name_quote(a, sentence))), "") if card else ""
        # A mechanism must be quoted verbatim. Its physical equivalence still needs review.
        feature = item.get("feature", "").strip()
        feature_match = (re.search(re.escape(feature), sentence, re.I)
                         if len(feature.split()) >= 3 and PHYSICAL_CHANGE.search(feature)
                         and PHYSICAL_TERM.search(feature) else None)
        if not literal and not feature_match:
            continue
        context = {}
        for group in source["paragraphs"].values():
            if i in group:
                pos = group.index(i)
                context = {str(j): source["sentences"][str(j)] for j in group[max(0,pos-1):pos+2]}
                break
        previous = context.get(str(i-1), "")
        role = item["role"]
        if NEGATIVE.search(sentence):
            role = "нежелательное"
        elif APPLICATION.search(sentence) and not ANALOG.search(sentence):
            role = "применение"
        elif ANALOG.search(sentence) and not APPLICATION.search(sentence):
            role = "аналог"
        elif not APPLICATION.search(sentence) and ANALOG.search(previous):
            role = "аналог"
        witnesses.append(dict(sentence=i, quote=literal or feature_match.group(), type="название" if literal else "физический признак",
                              role=role, context=context))
    named = any(w["type"] == "название" for w in witnesses)
    status = "название подтверждено текстом" if named else "требует смысловой проверки" if witnesses else "отклонено"
    return dict(item=item, evidence=evidence, witnesses=witnesses, proposed_id=key if card and witnesses else None,
                status=status, reason=None if witnesses else "Нет дословного названия или конкретного признака в указанных предложениях")

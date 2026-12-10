"""Результат содержательной сверки, без автоматического назначения тождества."""
import collections
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "Единая база"
rows = json.loads((ROOT / "Кандидаты сверки 74_v01.json").read_text(encoding="utf8"))
catalog = json.loads((ROOT / "Единый справочник ФЭ_v03.json").read_text(encoding="utf8"))
mapping = {(s["record_key"].split(":")[0], s["number"]): c["id"]
           for c in catalog["effects"] for s in c["sources"] if s["source"].startswith("Эксперт/")}

# The classification concerns what the expert entry describes, not whether the
# mechanism was independently experimentally demonstrated.
physical = {1312,1314,1316,1334,1335,1337,1342,1352,1359,1360,1362,1367,1368,1369,1370,1371,
            1372,1373,1374,1375,1376,401,402,407}
broad = {1315,1319,1320,1327,1330,1331,1339,1340,1343,1350,1351,1354,361,1364,1365,1377,1378,382,391,395}
method = {1317,1318,1321,1324,1326,1328,1329,1336,1338,1344,1345,1346,1347,1348,1349,1353,1355,
          383,384,385,386,387,388,389,390,392,393,394}
unclear = {1313,1356}
assert len(physical | broad | method | unclear) == len(rows) == 74

extra_notes = {
    1340: "FE01587 имеет совпадающее название, но описывает просветление тонкого слоя кристалла под давлением. Это недостаточно для тождества с общей рефракцией и дифракцией на акустической волне. FE02111 также является частным акусторефрактивным процессом.",
    1368: "FE01496 — магниторезистивный эффект. Изменение сопротивления отличается от изменения показателя преломления.",
    407: "FE01331 — эффект Кондо. Сходство написания не является физическим соответствием.",
    1313: "Нужно согласовать название со смыслом экспертной карточки: описание образования доменов не устанавливает преобразование частоты.",
    1356: "Требуется подтверждение термина «масляная абляция» по документу руководителя.",
}
for row in rows:
    number = int(row["number"])
    if number in physical:
        category = "Самостоятельное явление — подготовить независимое описание"
        action = "Сохранить отдельную карточку, проверить определение и отличительные признаки по независимому источнику."
    elif number in broad:
        category = "Общее явление или группа механизмов"
        action = "Уточнить разновидность и уровень детализации; при необходимости связать с несколькими частными эффектами."
    elif number in method:
        category = "Техническая функция, процесс или вычислительный метод"
        action = "Выделить физический принцип отдельно; согласовать допустимость исходной экспертной метки."
    else:
        assert number in unclear
        category = "Неоднозначное описание"
        action = "Уточнить название и описание у эксперта перед назначением карточки."
    row.update(unified_id=mapping[(row["patent"], row["number"])], category=category,
               decision="Новое тождество не установлено", action=action,
               additional_note=extra_notes.get(number, "Дополнительные карточки проверены по названиям и поисковой выдаче E5; достаточного основания для нового тождества не выявлено."))
summary = dict(total=len(rows), category_counts=dict(collections.Counter(r["category"] for r in rows)),
               newly_confirmed_equivalents=0, previously_confirmed=20)
result = dict(summary=summary, records=rows)
(ROOT / "Сверка экспертных эффектов 74_v01.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
esc = html.escape
page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Сверка экспертных эффектов</title><style>body{font:16px/1.5 system-ui;margin:2em auto;max-width:1200px;padding:0 16px;color:#163134}table{border-collapse:collapse;width:100%}td,th{padding:10px;border:1px solid #cdd8d4;vertical-align:top;text-align:left}th{background:#e5efeb}details{margin:10px 0}input{font:inherit;padding:8px;width:90%}pre{white-space:pre-wrap}</style>
<h1>Сверка 74 экспертных записей с единым справочником v03</h1>
<p>Предыдущая проверка дала 20 соответствий из 94. Для остальных записей повторно рассмотрены названия, экспертные описания, ранее найденные связанные карточки и шесть наиболее близких карточек по E5. Дополнительные кандидаты из Access рассмотрены с учётом физического смысла. Новых однозначных тождеств в этом проходе не установлено. Выводы предварительные, требуют согласования научным руководителем. E5-оценка близости служит только для отбора кандидатов.</p>"""
page += "<ul>" + "".join("<li>"+esc(k)+" — "+str(v)+"</li>" for k,v in summary["category_counts"].items()) + "</ul>"
page += '<input id="search" placeholder="Поиск по названию, номеру, патенту, категории"><table><thead><tr><th>Патент / номера</th><th>Эффект и решение</th><th>Причина и проверка кандидатов</th></tr></thead><tbody id="rows">'
for r in rows:
    page += f'<tr><td>{esc(r["patent"])}<br>№ {esc(r["number"])}<br>{esc(r["unified_id"])}</td>'
    page += f'<td><b>{esc(r["name"])}</b><p>{esc(r["category"])}</p><p>{esc(r["action"])}</p></td>'
    page += f'<td>{esc(r["note"])}<p>{esc(r["additional_note"])}</p><details><summary>Кандидаты E5 и определения</summary>'
    for c in r["candidates"]:
        page += f'<p><b>{esc(c["id"])} · {esc(c["name"])}</b><br>{esc(c["definition"])}</p>'
    page += '</details></td></tr>'
page += """</tbody></table><script>document.getElementById('search').oninput=function(){const q=this.value.toLowerCase();for(const row of document.querySelectorAll('#rows tr'))row.hidden=!row.textContent.toLowerCase().includes(q)}</script></html>"""
(ROOT / "Сверка экспертных эффектов 74_v01.html").write_text(page, encoding="utf8")
print(json.dumps(summary, ensure_ascii=False))

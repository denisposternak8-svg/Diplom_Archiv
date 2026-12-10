import json,html
from pathlib import Path
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def esc(x):return html.escape(str(x))
rows=read(root/'Отбор.json'); inputs=read(root/'Вход.json')
body=['<h1>Извлечение физических эффектов. Сравнение v08 и v09</h1><p>Отбор проверен на всех доступных описаниях. Полное экспертное название искали с нормализацией регистра, пробелов, пунктуации и ё. Такое сравнение проверяет попадание названия во вход, но пропускает часть смысловых совпадений.</p>']
for n in (50,len(rows)):
    block=rows[:n];full,old,new=(sum(len(r[k]) for r in block) for k in ('full','old','new'))
    body.append(f'<p><b>{n} документов.</b> В описании прямо названы {full} экспертных эффектов. Во входе v08 — {old}, v09 — {new}. Отобрано символов: {sum(r["old_chars"] for r in block)} и {sum(r["new_chars"] for r in block)} соответственно.</p>')
body.append('<h2>Два промта на одинаковом входе</h2><p>Целевая диагностическая подборка. A — прежний запрос, B — тот же запрос с примерами. Прогоны последовательные, сервер может повторно использовать контекст. Время приведено справочно.</p>')
for pid,label in [('RU2504006C1','Экспертный контроль без эффекта'),('RU2445654C2','Двойное лучепреломление и полное внутреннее отражение'),('RU2521146C1','Эффект Пельтье')]:
    body.append(f'<h3>{pid}</h3><p>{label}</p>')
    sentences=inputs[pid]['sentences']
    body.append('<details><summary>Текст, полученный моделью</summary><ol>'+''.join('<li>'+esc(s)+'</li>' for s in sentences.values())+'</ol></details>')
    for variant in ('A','B'):
        path=root/f'{pid}_{variant}.json'
        if not path.exists():continue
        d=read(path); c=d['raw']['choices'][0]; obj=json.loads(c['message']['content'])
        body.append(f'<h4>{variant} · {d["seconds"]} с · <a href="{path.name}">Полный протокол</a></h4>')
        for group, title in [('mentions','Упоминания'),('mechanisms','Механизмы')]:
            body.append(f'<p>{title}: {len(obj[group])}</p>')
            for item in obj[group]:
                val=item.get('name') or ' → '.join(item.get(k,'') for k in ('input','object','change'))
                q=' '.join(sentences.get(str(i),'[неверная ссылка]') for i in item['ids'])
                body.append(f'<p>{esc(val)} ({esc(item["context"])})</p><blockquote>{esc(q)}</blockquote>')
if (root/'Выводы.txt').exists():body.append('<h2>Содержательная проверка</h2><p>'+esc((root/'Выводы.txt').read_text(encoding='utf-8-sig')).replace('\n','<br>')+'</p>')
body.append('<h2>Отбор по документам</h2><table><tr><th>Патент<th>В описании<th>Прежний вход<th>Новый вход')
for r in rows:
    body.append('<tr><td>'+esc(r['patent'])+''.join('<td>'+esc(', '.join(r[k]) or '—') for k in ('full','old','new')))
(root/'Отчёт.html').write_text('<!doctype html><meta charset=utf-8><title>Проверка v09</title><style>body{font:16px system-ui;max-width:1040px;margin:2em auto;color:#173342}td,th{padding:.6em;border:1px solid #ccc}table{border-collapse:collapse}blockquote{border-left:3px solid #aaa;padding-left:1em}</style>'+''.join(body)+'</table>',encoding='utf8')

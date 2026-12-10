from pathlib import Path
import json,html
root=Path(__file__).resolve().parent/'Новый прогон'
prev=root.parent.with_name('Экспертный тест RAG_v05')/'Новый прогон'
def load(p):return json.loads(p.read_text(encoding='utf8'))
out=['<!doctype html><meta charset=utf-8><style>body{font:16px system-ui;max-width:1000px;margin:30px auto}td,th{padding:8px;border:1px solid #aaa;vertical-align:top}table{border-collapse:collapse}</style><h1>Один абзац и до трёх абзацев</h1><table><tr><th>Патент и экспертные эффекты<th>Предыдущий прогон<th>Новый прогон']
experts=load(root.parent.with_name('Экспертный тест RAG_v01')/'expert.json')
for f in sorted(prev.glob('*_автоматический.json')):
 a=load(f);pid=a['patent'];new=root/(pid+'_три абзаца.json')
 def cell(x):
  vals=[html.escape(y.get('name') or y.get('change',''))+' — '+html.escape(y.get('context','контекст не запрашивался')) for group in x['checked'].values() for y in group]
  return f"{x['seconds']} с · {x['status']}<br>"+'<br>'.join(vals)
 labels=', '.join(e['name'] for r in experts if r['patent']==pid for e in r['effects'])
 out.append('<tr><td>'+pid+'<br>'+html.escape(labels)+'<td>'+cell(a)+'<td>'+(cell(load(new)) if new.exists() else 'В очереди'))
(root/'Сравнение.html').write_text('\n'.join(out)+'</table>',encoding='utf8')

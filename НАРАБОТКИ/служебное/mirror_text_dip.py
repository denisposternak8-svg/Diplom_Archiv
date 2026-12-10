from pathlib import Path
import os, shutil, json
src=Path(r'C:\Users\rpden\OneDrive\Desktop\Диплом')
dst=src/'НАРАБОТКИ'/'служебное'/'TEXT_DIP_git'
exclude_dirs={'.git','.venv','venv','node_modules','__pycache__','runtime','models','Модели','Программы','embeddings_cache','Code_DIP_git','Code_DIP_v22_publish','TEXT_DIP_git','PrismCUDA_20261208','rag_20261204'}
exclude_prefix=('Комплект для ПК руководителя','Комплект v21','Комплект v22','Комплект_v21','Комплект_v22')
allow={'.docx','.doc','.md','.txt','.py','.js','.html','.css','.cs','.cmd','.ps1','.json','.xml','.yaml','.yml','.toml','.ini','.sql','.ipynb','.csv','.tsv','.sqlite','.mdb','.accdb','.bat','.java','.owl','.rdf','.ttl','.png','.jpg','.jpeg','.svg','.pdf'}
excluded=[];copied=[]
for base, dirs, files in os.walk(src):
    p=Path(base)
    if p==dst or dst in p.parents: dirs[:]=[];continue
    rel=p.relative_to(src)
    if any(part in exclude_dirs or (part.startswith(exclude_prefix) and rel.parts and rel.parts[0]=='НАРАБОТКИ') for part in rel.parts):
        dirs[:]=[];continue
    dirs[:]=[d for d in dirs if d not in exclude_dirs and not (d.startswith(exclude_prefix) and (not rel.parts or rel.parts[0]=='НАРАБОТКИ'))]
    for name in files:
        f=p/name;r=f.relative_to(src);ext=f.suffix.lower()
        if ext not in allow or name.startswith('~$') or name.lower().startswith('.env') or name.lower() in {'launch_settings.json'}:
            excluded.append((str(r),'type'));continue
        try:size=f.stat().st_size
        except OSError:excluded.append((str(r),'stat'));continue
        if size>100*1024*1024:
            excluded.append((str(r),'large'));continue
        t=dst/r;t.parent.mkdir(parents=True,exist_ok=True)
        try:shutil.copy2(f,t);copied.append((str(r),size))
        except OSError as e:excluded.append((str(r),str(e)[:100]))
manifest={'copied_count':len(copied),'copied_bytes':sum(x[1] for x in copied),'excluded_count':len(excluded),'excluded_large':[x for x in excluded if x[1]=='large'],'copied_by_top':{k:sum(1 for x,_ in copied if x.split(os.sep)[0]==k) for k in sorted({x.split(os.sep)[0] for x,_ in copied})}}
(dst/'Публикация_состав.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))

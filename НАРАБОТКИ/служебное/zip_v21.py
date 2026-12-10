from pathlib import Path
import zipfile,time
root=Path('НАРАБОТКИ/Комплект v21 для ПК руководителя').resolve()
out=root.parent/'Комплект_v21_для_руководителя.zip'
temp=out.with_suffix('.partial')
started=time.monotonic()
files=0
with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
    for path in root.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':
            z.write(path,str(Path(root.name)/path.relative_to(root)))
            files+=1
            if files%5000==0:print('Archived',files,flush=True)
    z.writestr(root.name+'/results/','')
with zipfile.ZipFile(temp) as z:
    names=set(z.namelist())
    for f in ['1_Запуск_v21.exe','2_Запуск_v21.1.exe','3_Просмотр_результатов.exe','data/catalog.json','data/v20.json','data/v20.1.json','runtime/python/python.exe','runtime/e5/model.safetensors','app/external.py','app/retrieval21.py']:
        assert root.name+'/'+f in names, f
    assert z.testzip() is None
temp.replace(out)
print(out,files,out.stat().st_size,round(time.monotonic()-started,1))

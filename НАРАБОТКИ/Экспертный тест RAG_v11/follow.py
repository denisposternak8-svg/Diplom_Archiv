import subprocess,time
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
while True:
    finished=(root/'Отчёт.html').exists() and 'Извлечение завершено' in (root/'Отчёт.html').read_text(encoding='utf8')
    if finished:
        break
    if (root/'run.err').exists() and (root/'run.err').stat().st_size:
        raise RuntimeError('Ошибка этапа извлечения')
    time.sleep(5)
time.sleep(2)
with (root/'follow.err').open('w') as err:
    subprocess.run([sys.executable,str(root/'run.py')],cwd=root,stderr=err,check=True)

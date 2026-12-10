from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[3]
STUDY=ROOT/'НАРАБОТКИ/Изучение приложения'
sys.path.insert(0,str(STUDY/'Рабочая копия'))
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['MPLCONFIGDIR']=str(Path(__file__).parent/'mpl')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase, QFont
from app.ui.main_window import MainWindow
app=QApplication([])
for name in ('arial.ttf','arialbd.ttf','ariali.ttf'):
    print('font',name,QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name))
app.setFont(QFont('Arial',10))
w=MainWindow(); w.show()
for i in range(w.tabs.count()):
    w.tabs.setCurrentIndex(i); app.processEvents()
    w.grab().save(str(STUDY/f'Результаты/gui_tab_{i}.png'))
w.close()

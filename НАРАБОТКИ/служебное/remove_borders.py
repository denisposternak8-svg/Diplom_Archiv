from docx import Document
from pathlib import Path
p=Path('НАРАБОТКИ/Объяснение темы диплома_v01.docx');d=Document(p)
for root in [d._element,d.styles.element]:
 for e in list(root.iter()):
  if e.tag.endswith('}pBdr'):
   e.getparent().remove(e)
d.save(p)

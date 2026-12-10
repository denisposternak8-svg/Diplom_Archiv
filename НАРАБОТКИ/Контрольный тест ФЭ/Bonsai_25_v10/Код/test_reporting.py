import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
import reporting

class PersistenceChecks(unittest.TestCase):
    def test_locked_result_is_readable_after_restart(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.json'
            reporting.save(p,{'version':1})
            with patch('reporting.os.replace',side_effect=PermissionError('locked')),patch('reporting.time.sleep'):
                pending=reporting.save(p,{'version':2,'input':'электрическое поле'})
            self.assertTrue(Path(pending).exists())
            self.assertEqual(json.loads(p.read_text(encoding='utf8'))['version'],1)
            self.assertEqual(reporting.load(p)['version'],2)
    def test_error_answer_does_not_hide_transport_failure(self):
        self.assertEqual(reporting.answer({'error':'timeout'}),'timeout')
    def test_cyrillic_pdf_text_and_long_paragraph(self):
        from pypdf import PdfReader
        from io import BytesIO
        data=reporting.pdf_bytes('Проверка отчёта',[('p','Температура масла'),('p','Длинный текст. '*1000)])
        pdf=PdfReader(BytesIO(data))
        self.assertIn('Температура масла',''.join(p.extract_text() for p in pdf.pages))
        self.assertGreater(len(pdf.pages),1)

if __name__=='__main__':unittest.main()

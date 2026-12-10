import unittest,json
from pathlib import Path
import core

ROOT=Path(__file__).resolve().parents[1].parent
class EvidenceTests(unittest.TestCase):
    def test_exact_spans_including_decimal_and_long_paragraph(self):
        text='Температура 20.5 градусов. При давлении 1.2 Па возникает движение.\n'+('Предложение с длинным описанием '*80)
        for s in core.sentences(text):self.assertEqual(text[s['start']:s['end']],s['text'])
    def test_noncontiguous_citations_remain_separate(self):
        text='Ток подается на нагреватель. В другом узле находится клапан. Нагреватель выделяет тепло.'
        value=dict(input='ток',object='нагреватель',output='тепло',effect_name=None,evidence_ids=[1,3])
        value=core.materialize(value,text)
        self.assertEqual(core.validate_extraction(value,text),'needs_review')
        self.assertEqual(len(value['evidence_spans']),2)
        self.assertNotIn('клапан',value['evidence'])
    def test_invalid_sentence_number_is_rejected(self):
        v=dict(input='ток',object='проводник',output='тепло',effect_name=None,evidence_ids=[99])
        with self.assertRaises(ValueError):core.materialize(v,'Ток нагревает проводник.')
    def test_evidence_without_mechanism_is_rejected(self):
        v=dict(input=None,object=None,output=None,effect_name=None,evidence_ids=[1])
        with self.assertRaises(ValueError):core.materialize(v,'Устройство описано в патенте.')
    def test_explicit_refusal(self):
        v=dict(input=None,object=None,output=None,effect_name=None,evidence_ids=[])
        self.assertEqual(core.validate_extraction(core.materialize(v,'Устройство описано в патенте.'),'Устройство описано в патенте.'),'insufficient')

class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards=json.loads((ROOT/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json').read_text(encoding='utf-8'))
    def test_known_reverse_piezo_regression(self):
        # Development case RU2191942C2: correct card was discarded by old top-six limit.
        q=dict(input='импульсная электрическая нагрузка',object='пьезоэлектрический элемент',output='изменение расстояния между торцами',effect_name=None)
        ranked=core.shortlist(q,self.cards,12)
        self.assertEqual(len(ranked),12)
        self.assertEqual(ranked[0]['IDFE'],'244')
    def test_opposite_directions_are_not_ranked_identically(self):
        a=core.shortlist(dict(input='электрическое поле',object='пьезоэлектрик',output='деформация'),self.cards)
        b=core.shortlist(dict(input='деформация',object='пьезоэлектрик',output='поляризованность'),self.cards)
        self.assertEqual(a[0]['IDFE'],'244')
        self.assertEqual(b[0]['IDFE'],'26')

if __name__=='__main__':unittest.main()

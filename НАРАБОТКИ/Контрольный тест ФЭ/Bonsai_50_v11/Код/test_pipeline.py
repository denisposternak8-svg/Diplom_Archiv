import unittest,json
from pathlib import Path
import strict_match as sm
import unified,numbered

class EvidenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[4]
        cls.cards={c['IDFE']:c for c in json.loads((root/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json').read_text(encoding='utf8'))}
        cls.m=dict(input='ультразвуковые колебания',object='моторное масло',output='снижение вязкости')
        cls.text='Под воздействием ультразвуковых колебаний снижается вязкость масла.'
    def test_frequency_dependence_requires_frequency_change(self):
        v=sm.feature_gate(self.cards['180'],self.m,self.text)
        self.assertFalse(v['eligible'])
        self.assertTrue(any('частоты' in s for s in v['reasons']))
    def test_holography_is_not_oil_viscosity(self):
        self.assertFalse(sm.feature_gate(self.cards['142'],self.m,self.text)['eligible'])
    def test_metal_hardening_is_not_oil_viscosity(self):
        self.assertFalse(sm.feature_gate(self.cards['218'],self.m,self.text)['eligible'])
    def test_thermal_viscosity_not_acoustic(self):
        c=dict(name='Вязкость',textInp='Повышение температуры',textObj='Жидкость',textOut='Снижение вязкости')
        self.assertFalse(sm.feature_gate(c,self.m,self.text)['eligible'])
    def test_supported_card_remains_eligible(self):
        # Synthetic unit case; not a claimed reference entry or experimental result.
        c=dict(name='Изменение вязкости',textInp='Ультразвук',textObj='Жидкость',textOut='Снижение вязкости')
        self.assertTrue(sm.feature_gate(c,self.m,self.text)['eligible'])
    def test_no_mechanism_does_not_discard_operating_fact(self):
        text='Рабочая температура масла составляет 80 °C.'
        m=dict(input=None,object=None,output=None,effect_name=None,evidence_ids=[])
        f=dict(category='operating_condition',subject='масло',parameter='температура',value_text='80',unit='°C',role='operation',context='application',relation='uncertain',sentence_ids=[1])
        r=unified.parse(dict(mechanism=m,facts=[f]),dict(text=text,field='description',start=0))
        self.assertEqual(r['extract_validation'],'insufficient');self.assertEqual(len(r['facts']),1)
    def test_fabricated_value_cannot_become_fact(self):
        text='Рабочая температура масла составляет 80 °C.'
        m=dict(input=None,object=None,output=None,effect_name=None,evidence_ids=[])
        f=dict(category='operating_condition',subject='масло',parameter='температура',value_text='900',unit='°C',role='operation',context='application',relation='uncertain',sentence_ids=[1])
        r=unified.parse(dict(mechanism=m,facts=[f]),dict(text=text,field='description',start=0))
        self.assertEqual(r['facts_validation'],'invalid');self.assertEqual(r['facts'],[])

if __name__=='__main__':unittest.main()

import json
import unittest
from pathlib import Path
from unittest.mock import patch

import run
import strict_match
import unified


class ExtractionChangesTests(unittest.TestCase):
    def setUp(self):
        self.window = dict(text='При нагревании стержень удлиняется. Температура хранения составляет 15 °C.',
                           field='description',start=10)
        self.mechanism = dict(input='нагрев',object='стержень',output='увеличение длины',effect_name=None,evidence_ids=[1])
        self.fact = dict(category='operating_condition',subject='стержень',parameter='температура хранения',
                         value_text='15',unit='°C',sentence_ids=[2])

    def test_schema_has_no_causal_quote_and_six_fact_fields(self):
        self.assertNotIn('causal_quote',unified.SCHEMA['properties'])
        self.assertEqual(len(unified.FACT['required']),6)

    def test_exact_evidence_reconstructed_without_quote_generation(self):
        result=unified.parse(dict(mechanism=self.mechanism,facts=[self.fact]),self.window)
        self.assertEqual(result['extract_validation'],'needs_review')
        self.assertEqual(result['causal_evidence'],['При нагревании стержень удлиняется.'])
        fact=result['facts'][0]
        self.assertEqual(fact['role'],'unspecified')
        self.assertEqual(fact['relation'],'uncertain')
        self.assertEqual(fact['criteria'],['K5'])
        self.assertEqual(fact['evidence'][0]['start'],46)

    def test_old_response_remains_readable(self):
        fact=dict(self.fact,role='storage',context='application',relation='uncertain')
        result=unified.parse(dict(mechanism=self.mechanism,facts=[fact],causal_quote=None),self.window)
        self.assertEqual(result['facts'][0]['role'],'storage')
        self.assertEqual(result['extract_validation'],'needs_review')

    def test_invalid_sentence_does_not_discard_valid_fact_in_normal_runner(self):
        mechanism=dict(self.mechanism,evidence_ids=[99])
        value=dict(mechanism=mechanism,facts=[self.fact])
        call=dict(call_id='regression',response={'choices':[dict(finish_reason='stop',message={'content':json.dumps(value)})]})
        window=dict(self.window,end=100,attempts=[],candidate_checks=[])
        record=dict(number=1,patent_id='UNIT',windows=[window])
        stub=type('ThesaurusStub',(),{'hints':lambda self,text:[]})()
        with patch.object(run,'invoke',return_value=call),patch.object(run,'checkpoint'):
            run.process_window(record,window,[],stub)
        self.assertEqual(window['extract_validation'],'invalid')
        self.assertIn('Номер вне',window['validation_error'])
        self.assertEqual(len(record['facts']),1)

    def test_invalid_fact_does_not_discard_valid_fact(self):
        result=unified.parse(dict(mechanism=self.mechanism,facts=[dict(self.fact,value_text='900'),self.fact]),self.window)
        self.assertEqual(len(result['facts']),1)
        self.assertEqual(len(result['rejected_facts']),1)

    def test_soft_motion_deformation_stays_a_candidate(self):
        card=dict(IDFE='1',name='Учебная карточка',textInp='Электрическое поле',textObj='Пьезоэлектрик',textOut='Деформация',retrieval_score=10)
        mechanism=dict(input='электрическое поле',object='пьезоэлемент',output='движение')
        selected,audit=strict_match.select([card],mechanism,'Пьезоэлемент движется.')
        self.assertEqual(len(selected),1)
        self.assertGreater(audit[0]['ranking_penalty'],0)
        self.assertTrue(audit[0]['warnings'])

    def test_clear_output_conflict_remains_blocked(self):
        card=dict(name='Голография',textInp='Ультразвук',textObj='Жидкость',textOut='Интерференция волн')
        mechanism=dict(input='ультразвук',object='моторное масло',output='снижение вязкости')
        self.assertFalse(strict_match.feature_gate(card,mechanism,'Снижается вязкость масла.')['eligible'])

    def test_prompt_examples_do_not_supply_current_patent_answer(self):
        self.assertIn('Учебные искусственные примеры',unified.PROMPT)
        self.assertNotIn('RU170616',unified.PROMPT)
        self.assertNotIn('244',unified.PROMPT)


if __name__=='__main__':
    unittest.main()

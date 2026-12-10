import json
import unittest
from pathlib import Path
from unittest.mock import patch

import run
import unified


class RejectedMechanismTests(unittest.TestCase):
    def test_rejected_mechanism_preserves_reason_and_valid_fact(self):
        text='Элемент прикреплён к корпусу. Рабочая температура составляет 80 °C.'
        response={
            'mechanism':dict(input='магнитное поле',object='элемент',output='деформация',effect_name=None,evidence_ids=[1]),
            'causal_quote':'эта фраза отсутствует в патенте',
            'facts':[dict(category='operating_condition',subject='элемент',parameter='температура',
                          value_text='80',unit='°C',role='operation',context='application',relation='uncertain',sentence_ids=[2])],
        }
        window=dict(text=text,field='abstract',start=0,end=len(text),attempts=[],candidate_checks=[])
        record=dict(number=1,patent_id='REGRESSION',windows=[window])
        call=dict(call_id='test',response={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(response,ensure_ascii=False)}}]})
        with patch.object(run,'invoke',return_value=call),patch.object(run,'checkpoint'):
            run.process_window(record,window,[],type('ThesaurusStub',(),{'hints':lambda self,text:[]})())
        self.assertEqual(window['extract_validation'],'invalid')
        self.assertIn('причинной фразы',window['validation_error'])
        self.assertEqual(window['evidence_source_spans'],[])
        self.assertEqual(len(window['facts']),1)
        self.assertEqual(len(record['facts']),1)
        self.assertTrue(window['complete'])

    def test_valid_abstention_remains_insufficient(self):
        text='Описание крепления детали.'
        value=dict(mechanism=dict(input=None,object=None,output=None,effect_name=None,evidence_ids=[]),facts=[],causal_quote=None)
        result=unified.parse(value,dict(text=text,field='abstract',start=0))
        self.assertEqual(result['extract_validation'],'insufficient')
        self.assertEqual(result['extraction']['evidence_spans'],[])

    def test_replay_previously_masked_errors(self):
        source=Path(__file__).resolve().parents[2]/'Bonsai_25_v10'/'Результаты'
        restored=0
        for path in source.glob('*.json'):
            record=json.loads(path.read_text(encoding='utf8'))
            for window in record['windows']:
                if window.get('validation_error')!="'evidence_spans'":
                    continue
                call=next(c for c in window['attempts'] if c['stage']=='extract')
                choice=call['response']['choices'][0]
                result=unified.parse(json.loads(choice['message']['content']),window)
                self.assertIsInstance(result['extraction']['evidence_spans'],list)
                self.assertNotEqual(result.get('validation_error'),"'evidence_spans'")
                self.assertTrue(result.get('validation_error') or result['extract_validation']=='insufficient')
                restored+=1
        self.assertGreater(restored,0)
        print('Restored original outcomes from',restored,'previously masked windows')


if __name__=='__main__':
    unittest.main()

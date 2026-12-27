from unittest import TestCase
import json
from analyze import read, DATA, metrics, paired
from ngram_replay import suggest, replay
from benchmark import validate, ARMS
import hashlib

class Study(TestCase):
    def setUp(self):
        self.rows=read()

    def test_population(self):
        inputs=json.loads((DATA/'prompt_ids.json').read_text())
        self.assertEqual(len(inputs),26)
        self.assertEqual(set(inputs),{r['id'] for r in self.rows})
        self.assertTrue(all(v[0]==200000 and v[-1]==200023 for v in inputs.values()))
        self.assertEqual(sum(r['regular']=='1' and r['arm']=='original' for r in self.rows),20)

    def test_prose(self):
        regular=[r for r in self.rows if r['regular']=='1' and r['id'].startswith('V')]
        orig={r['id']:float(r['total']) for r in regular if r['arm']=='original'}
        variant=[r for r in regular if r['arm']=='big_now']
        self.assertEqual(sum(float(r['total'])<orig[r['id']] for r in variant),20)
        self.assertEqual([round(x,2) for x in paired(regular,'big_now','original')],[16.63,14.42,18.35])
        self.assertEqual([round(x,2) for x in paired(regular,'big_pair','big_q8')],[2.22,1.65,2.73])

    def test_json(self):
        for arm,rate in [('orig',12.76),('new',32.29)]:
            data=[r for r in self.rows if r['arm']==arm]
            self.assertEqual({r['id'] for r in data},{'R12DE1','R12HU6'})
            self.assertEqual(round(metrics(data)[1],2),rate)

    def test_ngram(self):
        self.assertEqual(suggest([8,1,2,3,4,5,6,1],2,2,3),[3,4,5])
        self.assertEqual(suggest([1,2,3,4,5,6,7,1],2,2,3),[])
        self.assertEqual(replay([8,1,2,3,4,5,6,1],[2,3,4,7],2,3),(2,2,2))

    def test_validation(self):
        ref=dict(stop='eog',bytes_sha256=hashlib.sha256(b'x').hexdigest())
        good=dict(stop_type='eos',tokens=[5],content='x')
        self.assertTrue(validate(good,[5,9],ref)['exact'])
        for bad in [dict(content='y'),dict(tokens=[6]),dict(stop_type='limit'),dict(truncated=True)]:
            self.assertFalse(validate(good|bad,[5,9],ref)['exact'])
        self.assertEqual(ARMS['df7'][-1],'7')
        self.assertEqual(ARMS['df15'][-1],'15')

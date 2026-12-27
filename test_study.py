from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from analyze import read, DATA, metrics, paired
from ngram_replay import suggest, replay
from benchmark import validate, ARMS, check
import hashlib

class Study(TestCase):
    def test_disk_reserve(self):
        with TemporaryDirectory() as tmp, patch('benchmark.resources') as resources:
            for disk in (20, 10.1):
                resources.return_value=dict(ssd=disk,ram=12,commit=25)
                self.assertEqual(check(Path(tmp),float('inf'))['ssd'],disk)
            for disk,ram,commit in [(10,12,25),(9.9,12,25),(18,9.9,25),(18,12,9.9)]:
                resources.return_value=dict(ssd=disk,ram=ram,commit=commit)
                with self.assertRaises(RuntimeError):check(Path(tmp),float('inf'))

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

    def test_vulkan_mismatch_reports_rate_and_position(self):
        from summarize import measure
        def row(k, ids, n, ms):
            return dict(id=k, wall=2, exact=True, response=dict(tokens=ids, content="x", stop_type="eos",
                        timings=dict(predicted_n=n, predicted_ms=ms, predicted_per_second=1000*(n-1)/ms)))
        a=row("A",[1,2],2,100)
        b=row("B",[1,2,3],3,400)
        c=row("B",[1,4,3],3,400)
        diff=measure([a,b],[a,c])
        self.assertEqual(diff["server_decode_tps"],6)
        self.assertEqual(diff["count_over_time_tps"],10)
        self.assertEqual(diff["differences"],1)
        self.assertEqual(diff["positions"][0]["panel_position"],2)
        self.assertEqual(diff["positions"][0]["first_token"],2)
        self.assertIsNone(diff["saved_pct"])
        self.assertEqual(measure([a,b],[a,b])["saved_pct"],0)
        for issue in [dict(content="y"),dict(stop_type="limit"),dict(truncated=True),dict(tokens=[])]:
            v=dict(a,response=a["response"]|issue)
            self.assertIsNone(measure([v],[a])["saved_pct"])

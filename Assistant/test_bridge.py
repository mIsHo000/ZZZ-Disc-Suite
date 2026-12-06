import json, tempfile, unittest
from unittest.mock import patch
import os
from pathlib import Path
from gamebar_bridge import Bridge, encode, VALID
from overlay_core import normalize, SUPPORTED
from PIL import Image

class BridgeTests(unittest.TestCase):
    def test_all_verdicts(self):
        for v in VALID:
            record=json.loads(encode({'verdict':v,'identity':'Disc [1]','points':4,'max_points':6,'detail':'Agent','reason':'Reason'}, 1234))
            self.assertEqual(record,dict(version=1,timestamp_ms=1234,visible=True,verdict=v,identity='Disc [1] · T1 4 · Max T1 6',detail='Agent · Reason'))
    def test_invalid_verdict(self):
        with self.assertRaises(ValueError):encode({'verdict':'BAD'},0)
    def test_heartbeat_change_and_clear(self):
        with tempfile.TemporaryDirectory() as d:
            now=[10.0];path=Path(d)/'state.json'
            b=Bridge(path,clock=lambda:now[0],monotonic=lambda:now[0])
            b.clear();self.assertFalse(json.loads(path.read_text())['visible'])
            b.set({'verdict':'DISCARD'});old=json.loads(path.read_text());self.assertEqual(old['verdict'],'DISCARD')
            now[0]+=0.1;b.flush();self.assertEqual(json.loads(path.read_text()),old)
            now[0]+=0.2;b.flush();self.assertGreater(json.loads(path.read_text())['timestamp_ms'],old['timestamp_ms'])
            b.set(None);self.assertEqual(json.loads(path.read_text()),dict(version=1,timestamp_ms=int(now[0]*1000),visible=False))
            b.set({'verdict':'GREAT'});self.assertEqual(json.loads(path.read_text())['verdict'],'GREAT')
            self.assertEqual(list(Path(d).iterdir()),[path])
    def test_transient_replace_retries_without_losing_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';b=Bridge(path)
            b.set({'verdict':'GREAT'})
            original=os.replace
            attempts=[]
            def replace(src,dst):
                attempts.append(1)
                if len(attempts)==1:raise PermissionError('simulated sharing conflict')
                return original(src,dst)
            with patch('gamebar_bridge.os.replace',side_effect=replace):
                self.assertTrue(b.flush(force=True))
            self.assertEqual(len(attempts),2)
            self.assertEqual(json.loads(path.read_text())['verdict'],'GREAT')
            self.assertFalse(b.dirty)
            self.assertEqual(list(Path(d).iterdir()),[path])
    def test_failed_heartbeat_recovers_without_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';now=[100.0]
            b=Bridge(path,clock=lambda:now[0],monotonic=lambda:now[0])
            b.set({'verdict':'GOD'});old=json.loads(path.read_text());now[0]+=.3
            with patch('gamebar_bridge.os.replace',side_effect=PermissionError('busy')):
                self.assertFalse(b.flush())
            self.assertEqual(b.result,{'verdict':'GOD'})
            self.assertEqual(json.loads(path.read_text()),old)
            self.assertTrue(b.dirty)
            self.assertTrue(b.flush())
            self.assertGreater(json.loads(path.read_text())['timestamp_ms'],old['timestamp_ms'])
    def test_clear_retry_does_not_republish_old_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';b=Bridge(path);b.set({'verdict':'DISCARD'})
            with patch('gamebar_bridge.os.replace',side_effect=PermissionError('busy')):
                self.assertFalse(b.clear())
            self.assertIsNone(b.result);self.assertTrue(b.dirty)
            self.assertTrue(b.flush())
            self.assertFalse(json.loads(path.read_text())['visible'])
    def test_new_verdict_replaces_pending_update(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';b=Bridge(path);b.set({'verdict':'GOOD'})
            with patch('gamebar_bridge.os.replace',side_effect=PermissionError('busy')):
                b.set({'verdict':'DISCARD'});b.set(None)
            b.set({'verdict':'GREAT'})
            self.assertEqual(json.loads(path.read_text())['verdict'],'GREAT')
    def test_heartbeat_stays_visible_for_100_cycles(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';now=[100.0];b=Bridge(path,clock=lambda:now[0],monotonic=lambda:now[0]);b.set({'verdict':'GREAT'})
            for i in range(100):
                now[0]+=.1
                if i%5==0:
                    with patch('gamebar_bridge.os.replace',side_effect=PermissionError('busy')):b.flush(force=True)
                else:b.flush()
                data=json.loads(path.read_text());self.assertTrue(data['visible']);self.assertEqual(data['verdict'],'GREAT')
                self.assertLess((now[0]*1000)-data['timestamp_ms'],1000)
    def test_brace_ocr(self):
        from overlay_core import parse_identity
        from test_reader import TEXT
        text=TEXT.rsplit("\n",1)[0]
        self.assertEqual(parse_identity(text.replace("[2]","[2}")),parse_identity(text))
        with self.assertRaises(ValueError):parse_identity(text.replace("[2]","[2} {3}"))
    def test_4k(self):
        self.assertIn((3840,2160),SUPPORTED)
        self.assertEqual(normalize(Image.new('RGB',(3840,2160))).size,(1600,900))

if __name__=='__main__':unittest.main()

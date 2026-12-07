import json, tempfile, unittest
from pathlib import Path
from gamebar_bridge import read_widget_state, widget_state_message, STATE_FILENAME

class WidgetStateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.verdict=Path(self.temp.name)/'disc-verdict-v1.json'
        self.path=self.verdict.with_name(STATE_FILENAME)
        self.now=1_800_000_000_000
    def record(self,**changes):
        state=dict(version=1,timestamp_ms=self.now,pinned=True,click_through=True);state.update(changes)
        self.path.write_text(json.dumps(state),encoding='utf-8')
        return read_widget_state(self.verdict,self.now)
    def test_all_states(self):
        for pinned in (False,True):
            for enabled in (False,True):
                with self.subTest(pinned=pinned,enabled=enabled):
                    state=self.record(pinned=pinned,click_through=enabled)
                    self.assertEqual(state,(pinned,enabled))
                    kind,msg=widget_state_message(state)
                    self.assertEqual(kind,'ready' if pinned and enabled else 'warning')
                    if not enabled:self.assertIn('disabled',msg)
    def test_stale_future_missing(self):
        self.assertIsNone(read_widget_state(None,self.now))
        self.assertIsNone(read_widget_state(self.verdict,self.now))
        self.assertIsNone(self.record(timestamp_ms=self.now-3501))
        self.assertIsNone(self.record(timestamp_ms=self.now+251))
        self.assertEqual(widget_state_message(None)[0],'unknown')
    def test_malformed_data(self):
        for update in (dict(version=True),dict(version=2),dict(pinned=1),dict(click_through='true'),dict(timestamp_ms=float('nan')),dict(timestamp_ms=float('inf'))):
            self.assertIsNone(self.record(**update))
        for raw in (b'{',b'[]',b'\xff',b' '*4097):
            self.path.write_bytes(raw);self.assertIsNone(read_widget_state(self.verdict,self.now))
    def test_winrt_numeric_json_and_state_changes(self):
        self.assertEqual(self.record(version=1.0,timestamp_ms=float(self.now)),(True,True))
        self.assertEqual(self.record(click_through=False),(True,False))
        self.assertEqual(self.record(click_through=True),(True,True))
        self.path.unlink();self.assertIsNone(read_widget_state(self.verdict,self.now))
    def test_does_not_modify_verdict_mailbox(self):
        self.verdict.write_bytes(b'original verdict');self.record()
        self.assertEqual(self.verdict.read_bytes(),b'original verdict')

import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from PIL import Image
from overlay_core import ScreenGate, Selection, fingerprint, ANCHORS
from gui import App, Capture
from capture_worker import CaptureWorker

class FlickerTests(unittest.TestCase):
    def setUp(self):
        self.gate=ScreenGate()
        self.frame=Image.new('RGB',(1600,900))
        for template,box in zip(self.gate.templates,ANCHORS):
            self.frame.paste(template.convert('RGB'),box[:2])
        # Distinct text-like identity content, outside the three anchors.
        self.frame.paste('white',(1195,475,1205,485))
        self.hidden=self.frame.copy()
        self.hidden.paste('green',(0,0,1600,155))
        self.hidden.paste('green',(0,740,1600,900))
        self.ref=fingerprint(self.frame)
    def test_bands_do_not_affect_gate(self):
        self.assertEqual(self.gate.scores(self.frame),self.gate.scores(self.hidden))
        self.assertTrue(self.gate.matches(self.hidden))
        self.assertEqual([x.tobytes() for x in self.ref],[x.tobytes() for x in fingerprint(self.hidden)])
    def test_missing_panel_anchor(self):
        for box in ANCHORS:
            other=self.frame.copy();other.paste('black',box)
            self.assertFalse(self.gate.matches(other))
    def test_invalid_scores(self):
        for scores in ([0,0,0],[.0033,.85,.85],[.55,0,0],[.99,.99,0]):
            self.assertFalse(self.gate.full_match(scores))
    def test_scroll_grid_ignored(self):
        other=self.hidden.copy();other.paste('white',(70,165,1100,735))
        self.assertTrue(self.gate.matches(other))
        self.assertEqual([x.tobytes() for x in self.ref],[x.tobytes() for x in fingerprint(other)])
    def app(self):
        a=App.__new__(App);r=(1,0,0,1600,900)
        a.active=True;a.closed=False;a.root=Mock();a.win=Mock();a.win.region.return_value=(r,'Game detected')
        a.capture=Mock();a.capture.backend='GDI';a.capture.region=r;a.capture.dxgi_missing=None;a.capture.fallback_reason='Test fallback'
        a.last_backend='GDI';a.last_capture_info=None;a.capture_status=Mock();a.last_slow_log=0;a.gate=self.gate;a.selection=Selection();a.tracker=a.selection.tracker
        a.selection.observe(r,self.ref);a.selection.observe(r,self.ref);a.tracker.begin()
        a.last_result={'verdict':'GREAT'};a.selection.remember(a.last_result);a.visible=True;a.bridge=Mock();a.future=None
        worker=CaptureWorker.__new__(CaptureWorker);worker.capture=a.capture;worker.gate=a.gate;worker.win=a.win;worker.clock=__import__('time').monotonic;worker.com_initialized=True;worker.expired=False;worker.changed=False
        worker.poll=lambda region: worker._read(region,0)[2] if region else None
        a.capture_worker=worker
        a.last_diag='';a.last_status='';a.status=Mock();a.last=Mock();a.overlay=Mock();a.index=Mock();a.pool=Mock();a.exe='tesseract'
        return a
    def test_feedback_loop_retains_and_heartbeat(self):
        a=self.app();generation=a.tracker.generation;a.capture.grab.return_value=self.hidden
        for _ in range(100):a.tick()
        self.assertTrue(a.visible);self.assertEqual(a.tracker.generation,generation)
        self.assertEqual(a.bridge.flush.call_count,100);a.bridge.set.assert_not_called();a.pool.submit.assert_not_called()
    def test_new_verdict_allowed_with_bands_covered(self):
        a=self.app();a.selection.observe(None,None);a.last_result=None;a.visible=False;a.capture.grab.return_value=self.hidden
        a.tick();self.assertFalse(a.visible);a.tick();self.assertTrue(a.visible);a.bridge.set.assert_called_with({'verdict':'GREAT'})
    def test_changed_disc_under_occlusion_clears(self):
        a=self.app();other=self.hidden.copy();other.paste('white',(1208,475,1218,485));a.capture.grab.return_value=other;a.tick()
        self.assertFalse(a.visible);self.assertIsNotNone(a.tracker.key);a.bridge.set.assert_called_with(None)
        a.tick();a.pool.submit.assert_called_once()
    def test_panel_occlusion_clears(self):
        a=self.app();other=self.hidden.copy();other.paste('black',ANCHORS[0]);a.capture.grab.return_value=other;a.tick()
        self.assertFalse(a.visible);self.assertIsNone(a.tracker.key);a.bridge.set.assert_called_with(None)
    def test_fallback_reason_visible(self):
        a=self.app();a.capture.grab.return_value=self.hidden;a.tick()
        a.capture_status.set.assert_called_with('Capture: GDI | Test fallback')
    def test_exit_clears(self):
        a=self.app();a.capture.grab.return_value=Image.new('RGB',(1600,900));a.tick()
        self.assertFalse(a.visible);a.bridge.set.assert_called_with(None)
    def test_focus_loss_clears(self):
        a=self.app();a.win.region.return_value=(None,'Waiting for game in foreground');a.tick()
        self.assertFalse(a.visible);a.bridge.set.assert_called_with(None)
    def test_missing_cv2_not_retried(self):
        win=SimpleNamespace(u=SimpleNamespace(GetSystemMetrics=lambda x: (1920,1080)[x]));cap=Capture(win)
        with patch.dict('sys.modules',{'cv2':None}),patch('gui.ImageGrab.grab',return_value=self.frame) as grab:
            cap.grab((1,0,0,1600,900));self.assertIsNotNone(cap.dxgi_missing)
            cap.grab((1,0,0,1600,900));cap.reset();cap.grab((2,0,0,1600,900));self.assertEqual(grab.call_count,3)
        self.assertEqual(cap.backend,'GDI')

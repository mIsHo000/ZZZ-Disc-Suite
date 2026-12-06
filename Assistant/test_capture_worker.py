import unittest, threading, time
from unittest.mock import Mock
from PIL import Image
from capture_worker import CaptureWorker

class CaptureWorkerTests(unittest.TestCase):
    def setUp(self):
        self.region=(1,0,0,1600,900);self.win=Mock();self.win.region.return_value=(self.region,'Game detected')
        self.cap=Mock();self.cap.backend='GDI';self.cap.fallback_reason='';self.cap.dxgi_missing=None
        self.cap.grab.return_value=Image.new('RGB',(1600,900));self.gate=Mock();self.gate.full_match.return_value=True
        self.worker=CaptureWorker(self.cap,self.gate,self.win)
    def tearDown(self):self.worker.close();self.worker.pool.shutdown(wait=True)
    def test_slow_capture_does_not_block_poll(self):
        event=threading.Event();entered=threading.Event()
        def grab(region):
            entered.set();event.wait(2);return Image.new('RGB',(1600,900))
        self.cap.grab.side_effect=grab
        try:
            self.assertIsNone(self.worker.poll(self.region));self.assertTrue(entered.wait(1))
            start=time.monotonic();self.assertIsNone(self.worker.poll(self.region));self.assertLess(time.monotonic()-start,.2)
            self.assertTrue(self.worker.expired)
        finally:event.set()
    def test_ready_frame(self):
        self.worker.poll(self.region);self.worker.future.result(timeout=2)
        frame=self.worker.poll(self.region);self.assertEqual(frame[0].size,(1600,900));self.assertFalse(self.worker.expired)
    def test_focus_change_discards_old_result(self):
        self.worker.poll(self.region);self.worker.future.result(timeout=2)
        self.win.region.return_value=(None,'Lost focus');self.assertIsNone(self.worker.poll(None));self.assertTrue(self.worker.expired)
    def test_new_session_discards_previous_result(self):
        self.worker.poll(self.region);self.worker.future.result(timeout=2);self.worker.new_session();self.worker.future.result(timeout=2)
        self.assertIsNone(self.worker.poll(self.region));self.assertTrue(self.worker.expired)

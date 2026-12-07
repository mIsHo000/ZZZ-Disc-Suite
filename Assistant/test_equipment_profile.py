import unittest
from PIL import Image
from equipment_profile import ANCHORS, shifted, boxes
from overlay_core import ScreenGate, Selection, fingerprint, exact_key, VerdictIndex, parse_identity

class EquipmentProfileTests(unittest.TestCase):
    def setUp(self):self.gate=ScreenGate()
    def frame(self,offset):
        im=Image.new('RGB',(1600,900))
        for i,(template,b) in enumerate(zip(self.gate.equipment.templates,ANCHORS)):
            im.paste(template.convert('RGB'),shifted(b,offset if i<2 else 0)[:2])
        return im
    def test_detect_both_title_heights(self):
        for off in (0,-28):
            im=self.frame(off);self.assertEqual(self.gate.equipment_profile(im),off);self.assertFalse(self.gate.matches(im))
    def test_blank_or_obscured_anchors_rejected(self):
        self.assertIsNone(self.gate.equipment_profile(Image.new('RGB',(1600,900))))
        for b in ANCHORS:
            im=self.frame(0);im.paste('black',b);self.assertIsNone(self.gate.equipment_profile(im))
    def test_fingerprint_only_disc_details(self):
        im=self.frame(0);im.info['equipment_offset']=0;old=fingerprint(im)
        im.paste('white',(900,100,1500,800));self.assertEqual(exact_key(old),exact_key(fingerprint(im)))
        im.paste('white',boxes(0)[3]);self.assertNotEqual(exact_key(old),exact_key(fingerprint(im)))
    def test_switch_layout_invalidates_old_result(self):
        a=self.frame(0);b=a.copy();b.info['equipment_offset']=0
        s=Selection();s.observe('game',fingerprint(a));s.observe('game',fingerprint(a));gen=s.tracker.begin();s.remember({'verdict':'GREAT'})
        self.assertFalse(s.observe('game',fingerprint(b)));self.assertFalse(s.tracker.accepts(gen));self.assertIsNone(s.cached())
    def test_global_lookup(self):
        d=parse_identity('Chaos Jazz [4]\nLv. 15/15\nAnomaly Proficiency 92\nATK 19\nDEF +1 9.6%\nCRIT DMG +1 9.6%\nATK +2 9%')
        idx=VerdictIndex({'format':'ZZZ-DISC-DECISIONS','version':2,'discs':[{'disc':d,'classification':'GREAT','preset':'Any agent'}]})
        self.assertEqual(idx.verdict(d)['verdict'],'GREAT')

    def test_capture_worker_recognizes_equipment(self):
        from capture_worker import CaptureWorker
        from unittest.mock import Mock
        region=(1,0,0,1600,900);win=Mock();win.region.return_value=(region,'Game detected')
        cap=Mock();cap.backend='GDI';cap.fallback_reason='';cap.dxgi_missing=None
        cap.grab.return_value=self.frame(-28)
        worker=CaptureWorker(cap,self.gate,win)
        try:
            worker.poll(region);worker.future.result(timeout=2);frame=worker.poll(region)
            self.assertEqual(frame[0].info['equipment_offset'],-28)
            self.assertIn('Agent Equipment',frame[1])
        finally:
            worker.close();worker.pool.shutdown(wait=True)

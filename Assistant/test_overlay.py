import unittest
from PIL import Image
from overlay_core import ScreenGate, Tracker, VerdictIndex, fingerprint, normalize, FULL_SIZE
from disc_assistant import parse_text
from test_reader import TEXT

class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.d=parse_text(TEXT);self.d['equipped_hint']=False
    def index(self,*classes):
        return VerdictIndex({'format':'ZZZ-DISC-DECISIONS','version':2,'discs':[
            {'disc':self.d,'classification':c,'action':'NONE','preset':'Example','t1Points':4} for c in classes]})
    def test_labels(self):
        for old,new in [('KEEP','GOOD'),('LOCK','GREAT'),('GOD','GOD'),('DISCARD','DISCARD'),('MISMATCH','MISMATCH'),('UNCLASSIFIED','UNCLASSIFIED')]:
            self.assertEqual(self.index(old).verdict(self.d)['verdict'],new)
    def test_unknown(self):self.assertEqual(self.index('BAD').verdict(self.d)['verdict'],'UNREADABLE')
    def test_no_match(self):self.assertEqual(self.index('KEEP').verdict(dict(self.d,level=3))['verdict'],'NO MATCH')
    def test_duplicate(self):self.assertEqual(self.index('KEEP','GOOD').verdict(self.d)['verdict'],'GOOD')
    def test_conflict(self):self.assertEqual(self.index('GOD','DISCARD').verdict(self.d)['verdict'],'AMBIGUOUS')
    def test_manual_flag_changes(self):
        self.assertEqual(self.index('LOCK').verdict(dict(self.d,lock=True,trash=False))['verdict'],'GREAT')
    def test_inventory_rejected(self):
        with self.assertRaises(ValueError):VerdictIndex({'discs':[self.d]})
    def test_stability(self):
        t=Tracker();self.assertFalse(t.observe(b'a'));self.assertTrue(t.observe(b'a'));gen=t.begin()
        for _ in range(10):self.assertFalse(t.observe(b'a'));self.assertTrue(t.accepts(gen))
    def test_stale_worker(self):
        t=Tracker();t.observe(b'a');t.observe(b'a');old=t.begin();self.assertFalse(t.observe(b'b'));self.assertFalse(t.accepts(old));self.assertTrue(t.observe(b'b'));new=t.begin();self.assertTrue(t.accepts(new));t.observe(None);self.assertFalse(t.accepts(new))
    def test_focus_loss_reentry(self):
        t=Tracker();t.observe(b'a');t.observe(b'a');old=t.begin();t.observe(None);t.observe(b'a');self.assertFalse(t.accepts(old));self.assertTrue(t.observe(b'a'))
    def test_gate_blank(self):self.assertFalse(ScreenGate().matches(Image.new('RGB',(1600,900))))
    def test_fhd_normalize(self):self.assertEqual(normalize(Image.new('RGB',FULL_SIZE)).size,(1600,900))
    def test_changed_text(self):
        a=Image.new('RGB',(1600,900));b=a.copy();b.paste('white',(1195,475,1205,485));self.assertNotEqual(fingerprint(a),fingerprint(b))
    def test_overlay_outside_fingerprint(self):
        a=Image.new('RGB',(1600,900));b=a.copy();b.paste('white',(600,92,950,159));self.assertEqual(fingerprint(a),fingerprint(b))

class NewOverlayTests(unittest.TestCase):
    def test_1440_normalize(self):
        self.assertEqual(normalize(Image.new('RGB',(2560,1440))).size,(1600,900))
    def test_title_bracket_ocr(self):
        from overlay_core import parse_identity
        text=TEXT.rsplit("\n",1)[0]
        self.assertEqual(parse_identity(text.replace("[2]","(2]")),parse_identity(text))
    def test_title_artwork_ignored(self):
        a=Image.new("RGB",(1600,900));b=a.copy();b.paste("white",(1392,254,1408,277));self.assertEqual(fingerprint(a),fingerprint(b))
    def test_no_flags_required(self):
        from overlay_core import parse_identity
        d=parse_identity(TEXT.rsplit('\n',1)[0]);self.assertNotIn('lock',d);self.assertNotIn('trash',d)
    def test_omitted_roll_marker(self):
        from overlay_core import parse_identity
        text=TEXT.rsplit('\n',1)[0].replace('00/15','03/15').replace('PEN 9','PEN 18').replace('Set Effect','CRIT Rate 2.4%')
        self.assertEqual(parse_identity(text)['substats'][0]['upgrades'],2)
    def test_conflicting_roll_marker(self):
        from overlay_core import parse_identity
        text=TEXT.rsplit('\n',1)[0].replace('00/15','03/15').replace('PEN 9','PEN +2 18').replace('Set Effect','CRIT Rate 2.4%')
        with self.assertRaises(ValueError):parse_identity(text)
    def test_selection_persistent_and_stale(self):
        from overlay_core import Selection
        s=Selection();a=Image.new('RGB',(1600,900));p=fingerprint(a)
        self.assertFalse(s.observe('game',p));self.assertTrue(s.observe('game',p));g=s.tracker.begin()
        for _ in range(100):self.assertFalse(s.observe('game',p));self.assertTrue(s.tracker.accepts(g))
        a.paste('white',(1195,475,1205,485));s.observe('game',fingerprint(a));self.assertFalse(s.tracker.accepts(g))
    def test_cache(self):
        from overlay_core import Selection
        s=Selection();p=fingerprint(Image.new('RGB',(1600,900)));s.observe('game',p);s.observe('game',p);s.tracker.begin();s.remember({'verdict':'GREAT'});s.observe(None,None);s.observe('game',p);self.assertTrue(s.observe('game',p));self.assertEqual(s.cached()['verdict'],'GREAT')
    def test_exit_invalidates(self):
        from overlay_core import Selection
        s=Selection();p=fingerprint(Image.new('RGB',(1600,900)));s.observe('game',p);s.observe('game',p);g=s.tracker.begin();s.observe(None,None);self.assertFalse(s.tracker.accepts(g))


class Regression051(unittest.TestCase):
    def test_long_second_line_keeps_closing_bracket(self):
        from overlay_core import title_crop
        im=Image.new('RGB',(1600,900))
        im.paste('white',(1380,260,1387,272))
        self.assertEqual(title_crop(im).getpixel((203,38)),255)
        im.paste('white',(1392,260,1408,272))
        self.assertEqual(title_crop(im).getpixel((213,38)),0)

class Regression050(unittest.TestCase):
    def test_elemental_labels(self):
        from disc_assistant import stat
        for element in ('Physical','Fire','Ice','Electric','Ether','Wind'):
            self.assertEqual(stat(element+' DMG Bonus 30%'),element.lower()+'_dmg_')
            with self.assertRaises(ValueError):stat(element+' DMG Bonus 30')
    def test_title_noise(self):
        from overlay_core import parse_identity
        text=TEXT.rsplit('\n',1)[0]
        expected=parse_identity(text)
        self.assertEqual(parse_identity(text.replace('[2]','[2] _ om”')),expected)
        for bad in ('[2] [3]','[7]','[2] extra 3'):
            with self.assertRaises(ValueError):parse_identity(text.replace('[2]',bad))
        with self.assertRaises(ValueError):parse_identity(text.replace('Nocturne','Nocturn'))
    def test_bitmap(self):
        from native_overlay import render_verdict,premultiplied_bgra
        a,line=render_verdict(dict(verdict='DISCARD',identity='Old disc [1]',points=2),2560)
        old=a.tobytes()
        b,newline=render_verdict(dict(verdict='GREAT',identity='New disc [5]',points=7),2560)
        self.assertIn('New disc',newline);self.assertNotIn('Old disc',newline)
        self.assertNotEqual(a.tobytes(),b.tobytes());self.assertEqual(a.tobytes(),old)
        self.assertEqual(len(premultiplied_bgra(b)),b.width*b.height*4)
        self.assertEqual(premultiplied_bgra(Image.new('RGBA',(1,1),(100,200,50,128))),bytes((25,100,50,128)))

if __name__=='__main__':unittest.main()

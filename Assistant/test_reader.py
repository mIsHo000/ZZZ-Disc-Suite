import unittest
from disc_assistant import Index, parse_text
TEXT='Bloodwing\nNocturne [2]\nLv. 00/15\nATK 79\nPEN 9\nAnomaly Proficiency 9\nHP 3%\nSet Effect\nR Discard T Lock'
class Test(unittest.TestCase):
    def setUp(self):
        self.d=parse_text(TEXT);self.d['equipped_hint']=False
    def idx(self,*actions):
        rows=[{'disc':dict(self.d,location=''),'classification':'DISCARD','action':a} for a in actions]
        return Index({'format':'ZZZ-DISC-DECISIONS','version':2,'discs':rows})
    def test_match(self):self.assertEqual(self.idx('MARK_TRASH').lookup(self.d)['recommendation'],'MARK_TRASH')
    def test_duplicate(self):self.assertEqual(self.idx('MARK_TRASH','MARK_TRASH').lookup(self.d)['status'],'MATCH')
    def test_conflict(self):self.assertEqual(self.idx('NONE','MARK_TRASH').lookup(self.d)['status'],'AMBIGUOUS')
    def test_state_changed(self):self.assertEqual(self.idx('MARK_TRASH').lookup(dict(self.d,lock=True))['status'],'STATE_CHANGED')
    def test_no_match(self):self.assertEqual(self.idx('MARK_TRASH').lookup(dict(self.d,setKey='AstralVoice'))['status'],'NO_MATCH')
    def test_unknown_equipped(self):self.assertEqual(self.idx('MARK_TRASH').lookup(dict(self.d,equipped_hint=None))['recommendation'],'REVIEW')
    def test_bad_roll(self):
        with self.assertRaises(ValueError):parse_text(TEXT.replace('PEN 9','PEN 18'))
    def test_bad_level(self):
        with self.assertRaises(ValueError):parse_text(TEXT.replace('00/15','15/15'))
    def test_bad_stat(self):
        with self.assertRaises(ValueError):parse_text(TEXT.replace('HP 3%','DEF 3%'))
if __name__=='__main__':unittest.main()

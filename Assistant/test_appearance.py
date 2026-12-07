import tempfile,unittest
from pathlib import Path
import appearance as a
import icon_theme

class AppearanceTests(unittest.TestCase):
    def test_text_contrast(self):
        for name,p in a.PALETTES.items():
            with self.subTest(theme=name):
                for bg in ('bg','panel'):
                    for fg in ('fg','muted','accent','disabled'):
                        self.assertGreaterEqual(a.contrast(p[fg],p[bg]),4.5)
                    self.assertGreaterEqual(a.contrast(p['border'],p[bg]),3)
                    self.assertGreaterEqual(a.contrast(a.READY,p[bg]),4.5)
                    self.assertGreaterEqual(a.contrast(a.WARNING,p[bg]),4.5)
                self.assertGreaterEqual(a.contrast(p['disabled'],p['disabled_bg']),4.5)
                for color in ('accent','active'):
                    self.assertGreaterEqual(a.contrast(a.INK,p[color]),4.5)
    def test_theme_icon_independent(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(a.selected(d),a.DEFAULT)
            icon_theme.apply('nicole',d);a.save('miyabi',d)
            self.assertEqual(icon_theme.selected(d),'nicole');self.assertEqual(a.selected(d),'miyabi')
            icon_theme.apply('burnice',d);self.assertEqual(a.selected(d),'miyabi')
            a.save('classic',d);self.assertEqual(icon_theme.selected(d),'burnice')
    def test_invalid_theme(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):a.save('../bad',d)
            a.save('ellen',d);(Path(d)/'Appearance'/'ui-theme.txt').write_text('bad')
            self.assertEqual(a.selected(d),a.DEFAULT)

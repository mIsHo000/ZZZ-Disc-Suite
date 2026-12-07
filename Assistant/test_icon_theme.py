import tempfile, unittest, base64, re, io
from pathlib import Path
from PIL import Image
import icon_theme as t

class IconThemeTests(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(len(t.THEMES),12)
        self.assertFalse({'alice','astra-yao','zzz-electric'} & set(t.THEMES))
        for key in t.THEMES:
            with Image.open(t.asset(key,'png')) as im:
                self.assertEqual(im.size,(256,256));self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getpixel((0,0))[3],0)
            with Image.open(t.asset(key,'ico')) as im:
                self.assertTrue({(16,16),(32,32),(48,48),(256,256)}.issubset(im.ico.sizes()))
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.selected(d),t.DEFAULT)
            p=t.apply('miyabi',d);self.assertEqual(t.selected(d),'miyabi');self.assertEqual(p.read_bytes(),t.asset('miyabi','ico').read_bytes())
            self.assertEqual(t.apply('burnice',d),p);self.assertEqual(t.selected(d),'burnice')
            with self.assertRaises(ValueError):t.apply('../bad',d)
            self.assertEqual(t.selected(d),'burnice')
            (Path(d)/'Appearance'/'theme.txt').write_text('../bad')
            self.assertEqual(t.selected(d),t.DEFAULT)
    def test_favicon(self):
        html=(t.ASSETS/'manager.html').read_bytes()
        a=t.themed_html(html,'miyabi');b=t.themed_html(html,'burnice');self.assertNotEqual(a,b)
        m=re.search(rb'data:image/png;base64,([^" ]+)',a)
        with Image.open(io.BytesIO(base64.b64decode(m[1]))) as im:self.assertEqual(im.size,(48,48))

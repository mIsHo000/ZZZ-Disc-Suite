import base64, io, re, unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parent

class BrandingTests(unittest.TestCase):
    def test_icon_assets(self):
        with Image.open(ROOT/'app_icon.png') as im:
            self.assertEqual(im.size,(256,256));self.assertEqual(im.mode,'RGBA')
        with Image.open(ROOT/'app_icon.ico') as im:
            self.assertTrue({(16,16),(32,32),(48,48),(256,256)}.issubset(im.ico.sizes()))
    def test_favicon_local_and_valid(self):
        html=(ROOT/'manager.html').read_text(encoding='utf-8')
        m=re.search(r'<link rel="icon" type="image/png" href="data:image/png;base64,([^" ]+)">',html)
        self.assertIsNotNone(m)
        with Image.open(io.BytesIO(base64.b64decode(m.group(1),validate=True))) as im:
            self.assertEqual(im.size,(48,48));im.verify()
    def test_inventory_guidance_precedes_file_input(self):
        html=(ROOT/'manager.html').read_text(encoding='utf-8')
        start=html.index('id="inventoryStart"');upload=html.index('id="upload"')
        self.assertLess(start,upload)
        guide=html[start:upload]
        for term in ('https://github.com/davezli/hollow-archive/releases/latest','ZOD JSON','rel="noopener noreferrer"','Tesseract OCR'):
            self.assertIn(term,guide)
    def test_version_consistency(self):
        self.assertIn('Beta 0.1.14',(ROOT/'gui.py').read_text(encoding='utf-8'))
        self.assertIn('v1.2.16 · Suite Beta',(ROOT/'manager.html').read_text(encoding='utf-8'))

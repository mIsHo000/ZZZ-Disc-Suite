import tkinter as tk
import unittest
from types import SimpleNamespace
from PIL import Image
from suite_viewport import Viewport, WindowAutoFit, fit_height
from ui_glyphs import tinted, mask
from suite_storage import ASSETS
import appearance

class GlyphTests(unittest.TestCase):
    def test_assets_and_tint(self):
        for p in (ASSETS/'ui_icons').glob('*.svg'):
            with self.subTest(icon=p.stem):
                self.assertIn('Font Awesome',p.read_text())
                im=tinted(p.stem,'#F47582');self.assertEqual(im.size,(96,96));self.assertIsNotNone(im.getbbox())
                self.assertEqual(im.getchannel('A').tobytes(),mask(p.stem).tobytes())
                x,y=next((x,y) for y in range(96) for x in range(96) if im.getpixel((x,y))[3]==255)
                self.assertEqual(im.getpixel((x,y))[:3],(244,117,130))

class FitHeightTests(unittest.TestCase):
    def test_fit_uses_full_work_area_and_dpi(self):
        self.assertEqual(fit_height(950,1,1440),952)
        self.assertEqual(fit_height(1425,1.5,1600),952)
        self.assertEqual(fit_height(1800,1.5,1080),650)
        self.assertEqual(fit_height(100,1,1080),420)

class ViewportTests(unittest.TestCase):
    def test_scroll_and_resize(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('No desktop display')
        try:
            root.geometry('400x280');host=tk.Frame(root);host.pack(fill='both',expand=True)
            v=Viewport(host,root,appearance.PALETTES['classic']);content=tk.Frame(v.canvas);v.attach(content)
            large=tk.Frame(content,height=1100,width=200);large.pack(fill='x');root.update();v.restore()
            self.assertLess(v.canvas.yview()[1],1)
            self.assertTrue(v.bar.winfo_ismapped());full_width=v.canvas.winfo_width()
            # Standard ttk drag command uses relative offset in the scrollbar binding.
            v.canvas.yview_moveto(.1);before=v.position();v._wheel(SimpleNamespace(widget=large,delta=-120,num=None));self.assertGreater(v.position(),before)
            v.canvas.yview_moveto(.05);root.update();before=v.position()
            x=v.bar.winfo_width()//2;y=next(y for y in range(v.bar.winfo_height()) if 'thumb' in v.bar.identify(x,y)) + 4
            v.bar.event_generate('<ButtonPress-1>',x=x,y=y);v.bar.event_generate('<B1-Motion>',x=x,y=y+12);v.bar.event_generate('<ButtonRelease-1>',x=x,y=y+12);root.update()
            self.assertGreater(v.position(),before,'Dragging the thumb a short distance must scroll')
            large.pack_forget();tk.Frame(content,height=100,width=100).pack();root.update();v.restore();root.update();self.assertEqual(v.canvas.yview(),(0.0,1.0))
            self.assertFalse(v.bar.winfo_ismapped());self.assertEqual(v.position(),0.0)
            self.assertEqual(v.canvas.winfo_width(),full_width)
            large.pack(fill='x');root.update();self.assertTrue(v.bar.winfo_ismapped())
            root.geometry('400x1400');root.update();self.assertFalse(v.bar.winfo_ismapped())
            root.geometry('400x280');root.update();self.assertTrue(v.bar.winfo_ismapped())
            self.assertEqual(v.canvas.winfo_width(),full_width)
        finally:root.destroy()

    def test_page_change_and_exact_fit(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('No desktop display')
        try:
            root.geometry('400x300');host=tk.Frame(root);host.pack(fill='both',expand=True)
            v=Viewport(host,root,appearance.PALETTES['classic']);content=tk.Frame(v.canvas);v.attach(content)
            tall=tk.Frame(content,height=900);short=tk.Frame(content,height=300)
            tall.pack(fill='x');root.update();v.canvas.yview_moveto(.5)
            self.assertTrue(v.bar.winfo_ismapped())
            tall.pack_forget();short.pack(fill='x');root.update()
            self.assertFalse(v.bar.winfo_ismapped());self.assertEqual(v.position(),0.0)
            v._wheel(SimpleNamespace(widget=short,delta=-120,num=None));self.assertEqual(v.position(),0.0)
            short.configure(height=301);root.update();self.assertTrue(v.bar.winfo_ismapped())
            short.pack_forget();tall.pack(fill='x');root.update();v.restore(.5)
            self.assertGreater(v.position(),.4)
        finally:root.destroy()


class WindowAutoFitTests(unittest.TestCase):
    def test_delayed_map_startup_only_and_manual_resize(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('No desktop display')
        def settle(ms=500):
            flag=tk.BooleanVar(root,False);root.after(ms,lambda:flag.set(True));root.wait_variable(flag);root.update()
        try:
            root.withdraw();root.geometry('500x420')
            host=tk.Frame(root);host.pack(fill='both',expand=True)
            v=Viewport(host,root,appearance.PALETTES['classic']);content=tk.Frame(v.canvas);v.attach(content)
            base=tk.Frame(content,height=870,width=200);base.pack(fill='x')
            calls=[];limit=1400
            def resize(h,grow):
                desired=fit_height(h,1,limit,reserve=30)
                if grow and desired<=root.winfo_height():return
                calls.append((desired,grow));root.geometry(f'500x{desired}')
            auto=WindowAutoFit(root,v,resize)
            settle(200);self.assertEqual(calls,[]);self.assertTrue(auto.initial)
            root.deiconify();settle();self.assertFalse(auto.initial)
            self.assertGreaterEqual(v.canvas.winfo_height(),870);self.assertFalse(v.bar.winfo_ismapped())
            extra=tk.Frame(content,height=190,width=200);extra.pack(fill='x');settle()
            self.assertEqual(root.winfo_height(),872);self.assertTrue(v.bar.winfo_ismapped())
            self.assertEqual(len(calls),3)
            root.geometry('500x480');settle();self.assertTrue(v.bar.winfo_ismapped());self.assertEqual(root.winfo_height(),480)
            extra.configure(height=250);settle();self.assertEqual(root.winfo_height(),480)
            root.geometry('500x1200');settle();self.assertFalse(v.bar.winfo_ismapped())
            extra.configure(height=650);settle();self.assertEqual(root.winfo_height(),1200);self.assertTrue(v.bar.winfo_ismapped())
            self.assertEqual(len(calls),3)
        finally:root.destroy()

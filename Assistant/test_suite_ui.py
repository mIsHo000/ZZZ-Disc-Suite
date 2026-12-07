"""Real CustomTkinter smoke test on Windows; no game, network or live user data writes."""
import sys,tempfile,unittest
from unittest.mock import patch,Mock
from pathlib import Path
from types import SimpleNamespace

@unittest.skipUnless(sys.platform=='win32','Requires Windows with a real CustomTkinter UI')
class SuiteUiTests(unittest.TestCase):
    def test_construct_theme_mode_and_icon_dialog(self):
        import customtkinter as ctk
        import gui,appearance,icon_theme
        ctk.set_appearance_mode('dark')
        with tempfile.TemporaryDirectory() as d:
            with patch.object(gui,'NativeOverlay',return_value=Mock()), \
                 patch.object(gui.App,'ocr_setup'),patch.object(gui.App,'tick'), \
                 patch.object(gui.App,'poll_widget_state'), \
                 patch.object(icon_theme,'selected',return_value=icon_theme.DEFAULT), \
                 patch.object(icon_theme,'apply',side_effect=lambda key:Path(d)/'app.ico'), \
                 patch.object(appearance,'selected',return_value='classic'):
                root=ctk.CTk();root.withdraw();app=None
                errors=[];root.report_callback_exception=lambda *args:errors.append(str(args[1]))
                try:
                    app=gui.App(root,SimpleNamespace(u=SimpleNamespace(SystemParametersInfoW=lambda *a:0)))
                    root.update_idletasks()
                    self.assertEqual(app.start_button.cget('state'),'disabled')
                    app.start_button.config(state='normal');self.assertEqual(app.start_button.cget('state'),'normal')
                    app.start_button.config(state='disabled')
                    app.mode.set('Native window');self.assertEqual(app.widget_button.winfo_manager(),'');self.assertEqual(app.gamebar_status_box.winfo_manager(),'')
                    app.mode.set('Game Bar');self.assertEqual(app.widget_button.winfo_manager(),'pack');self.assertEqual(app.gamebar_status_box.winfo_manager(),'pack')
                    from gamebar_bridge import widget_state_message
                    for state in (None,(True,False),(False,True),(True,True)):
                        kind,msg=widget_state_message(state);app.gamebar_status.set(msg);app.widget_state_key=kind;app.paint_widget_state(kind)
                        self.assertEqual(app.gamebar_status_label.cget('text_color'),appearance.READY if kind=='ready' else appearance.WARNING if kind=='warning' else app.palette['muted'])
                    app.toggle_ocr(True);app.toggle_ocr(False)
                    app.open_settings();self.assertIs(app.current_page,app.settings_dialog)
                    self.assertIs(app.settings_dialog.winfo_toplevel(),root)
                    app.choose_icon();dialog=app.icon_dialog
                    self.assertIs(app.current_page,dialog);self.assertIs(dialog.winfo_toplevel(),root)
                    app.back_page();self.assertIs(app.current_page,app.settings_dialog)
                    app.back_page();self.assertIs(app.current_page,app.main_page)
                    self.assertEqual(len(app.icon_tiles),12)
                    app.choose_icon(show=False);self.assertIs(dialog,app.icon_dialog)
                    self.assertIs(app.current_page,app.main_page)
                    for key,p in appearance.PALETTES.items():
                        app.theme_key=key;app.palette=p;app.paint_theme();root.update_idletasks()
                        self.assertEqual(root.cget('fg_color'),p['bg'])
                    # The prior one-shot startup fit was lost if the window was
                    # still withdrawn. Verify that real CTk mapping triggers it.
                    import tkinter as tk
                    import time
                    root.deiconify()
                    deadline=time.monotonic()+3
                    while app.auto_fit.initial and time.monotonic()<deadline:
                        flag=tk.BooleanVar(root,False);root.after(50,lambda f=flag:f.set(True));root.wait_variable(flag)
                    root.update_idletasks()
                    self.assertFalse(app.auto_fit.initial,'Fit must complete after mapping')
                    if app.viewport.content_height()<=app.viewport.canvas.winfo_height():
                        self.assertFalse(app.viewport.bar_visible)
                    self.assertFalse(errors,errors)
                finally:
                    if app is not None:app.close()
                    else:root.destroy()

    def test_icon_only_buttons_render_at_scaled_sizes(self):
        import customtkinter as ctk
        import gui,appearance
        ctk.set_appearance_mode('dark')
        root=ctk.CTk();root.geometry('420x360')
        app=gui.App.__new__(gui.App);app.palette=appearance.PALETTES['classic'];app.glyph_cache={}
        try:
            buttons=[]
            for name,size,width,height in [('gear',20,44,36),('chevron-down',13,32,32),('arrow-left',16,36,36)]:
                b=gui.ThemedButton(root,app,text='',glyph=name,glyph_size=size,width=width,height=height,corner_radius=8)
                b.pack(padx=8,pady=4);buttons.append(b)
            for scale in (1,1.25,1.5,2):
                ctk.set_widget_scaling(scale)
                for palette in appearance.PALETTES.values():
                    app.palette=palette
                    for b in buttons:b.recolor()
                    root.update_idletasks();root.update()
                    for b in buttons:
                        # Check the real Tk image label, not just the PIL asset.
                        label=b._image_label
                        self.assertIsNotNone(label,b.glyph)
                        self.assertTrue(label.winfo_ismapped(),b.glyph)
                        photo=str(label.cget('image'));self.assertTrue(photo,b.glyph)
                        iw=int(root.tk.call('image','width',photo));ih=int(root.tk.call('image','height',photo))
                        self.assertGreaterEqual(label.winfo_width(),iw,b.glyph)
                        self.assertGreaterEqual(label.winfo_height(),ih,b.glyph)
            buttons[1].set_glyph('chevron-up');root.update_idletasks()
            self.assertTrue(buttons[1]._image_label.winfo_ismapped())
        finally:
            ctk.set_widget_scaling(1);root.destroy()

"""Frozen GUI entry point. No terminal; no administrator privileges."""
import ctypes, sys, os, logging
from suite_storage import LOGS, init_dirs

def main():
    init_dirs()
    # Windowed PyInstaller sets stdout/stderr to None. Some native libraries expect streams.
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
    # Named per-session mutex prevents competing autosave / widget writers.
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p];k.CreateMutexW.restype=ctypes.c_void_p
    k.CloseHandle.argtypes=[ctypes.c_void_p]
    h=k.CreateMutexW(None,False,'Local\\ZZZDiscSuiteBeta')
    if not h:raise ctypes.WinError(ctypes.get_last_error())
    try:
        if ctypes.get_last_error()==183:
            ctypes.windll.user32.MessageBoxW(None,'Disc Suite is already running.','ZZZ Disc Suite',0x40);return
        from gui import main as gui_main
        gui_main()
    finally:k.CloseHandle(h)

def build_smoke_test():
    # Build-only test: no Tk window, no screen capture, no network.
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
    from pathlib import Path
    import cv2, dxcam, numpy as np
    from PIL import Image
    import tkinter
    import customtkinter
    from customtkinter import CTk, CTkButton, CTkScrollableFrame
    # Verify theme assets are in the frozen runtime, not only the build venv.
    assert (Path(customtkinter.__file__).parent / "assets" / "themes" / "blue.json").is_file()
    from overlay_core import ScreenGate
    from suite_storage import ASSETS
    for name in ('app_icon.png','app_icon.ico'):
        with Image.open(ASSETS/name) as icon:
            icon.verify()
    from icon_theme import THEMES, asset
    for key in THEMES:
        for ext in ('png','ico'):
            with Image.open(asset(key,ext)) as icon: icon.verify()
    from ui_glyphs import tinted
    for name in ('gear','chevron-down','chevron-up','arrow-left','arrow-up-right-from-square','gamepad','window-maximize','play','stop'):
        assert tinted(name,'#FFFFFF').getbbox() is not None
    assert 'data:image/png;base64,' in (ASSETS/'manager.html').read_text(encoding='utf-8')
    x=np.array([[[1,2,3]]],dtype=np.uint8)
    assert cv2.cvtColor(x,cv2.COLOR_BGR2RGB).tolist()==[[[3,2,1]]]
    ScreenGate()
    Path(os.environ['ZZZ_BUILD_SMOKE']).write_text('OK',encoding='utf-8')

if __name__=='__main__':
    if sys.argv[1:]==['--build-smoke-test'] and os.environ.get('ZZZ_BUILD_SMOKE'):
        try:build_smoke_test()
        except Exception:
            import traceback
            from pathlib import Path
            Path(os.environ['ZZZ_BUILD_SMOKE']).write_text(traceback.format_exc(),encoding='utf-8');sys.exit(1)
        sys.exit(0)
    try:main()
    except Exception as e:
        import traceback
        try:(LOGS/'startup-error.log').write_text(traceback.format_exc(),encoding='utf-8')
        except Exception:pass
        ctypes.windll.user32.MessageBoxW(None,str(e)+'\nSee the Logs folder for details.','Disc Suite startup error',0x10)

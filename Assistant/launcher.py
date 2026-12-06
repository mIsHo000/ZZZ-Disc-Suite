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

if __name__=='__main__':
    try:main()
    except Exception as e:
        import traceback
        try:(LOGS/'startup-error.log').write_text(traceback.format_exc(),encoding='utf-8')
        except Exception:pass
        ctypes.windll.user32.MessageBoxW(None,str(e)+'\nSee the Logs folder for details.','Disc Suite startup error',0x10)

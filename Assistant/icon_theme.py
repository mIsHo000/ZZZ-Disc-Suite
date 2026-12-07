"""Local icon preference. No network, executable changes, or arbitrary asset paths."""
from pathlib import Path
from suite_storage import ROOT, ASSETS, atomic_write
import base64, io, re
from PIL import Image

THEMES = {'zzz-classic': 'ZZZ Classic', 'miyabi': 'Miyabi', 'ellen-joe': 'Ellen Joe', 'jane-doe': 'Jane Doe', 'yanagi': 'Yanagi', 'burnice': 'Burnice', 'nicole': 'Nicole', 'anby': 'Anby', 'zhu-yuan': 'Zhu Yuan', 'evelyn': 'Evelyn', 'yixuan': 'Yixuan', 'zzz-monochrome': 'ZZZ Monochrome'}
DEFAULT = 'zzz-classic'

def selected(root=ROOT):
    try: key=(Path(root)/'Appearance'/'theme.txt').read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError): return DEFAULT
    return key if key in THEMES else DEFAULT

def asset(key, ext):
    if key not in THEMES or ext not in ('png','ico','svg'):
        raise ValueError('Unknown icon variant')
    return ASSETS/'icons'/f'{key}.{ext}'

def apply(key, root=ROOT):
    data=asset(key,'ico').read_bytes()
    folder=Path(root)/'Appearance'
    # Stable icon path referenced by the installed Desktop/Start shortcuts.
    ico=folder/'app.ico'
    if not ico.is_file() or ico.read_bytes()!=data: atomic_write(ico,data)
    atomic_write(folder/'theme.txt',key.encode('utf-8'))
    return ico

def themed_html(html, key):
    with Image.open(asset(key,'png')) as im:
        out=io.BytesIO(); im.resize((48,48),Image.Resampling.LANCZOS).save(out,format='PNG')
    value=base64.b64encode(out.getvalue()).decode('ascii')
    return re.sub(rb'(<link rel="icon" type="image/png" href="data:image/png;base64,)[^" ]+',lambda m:m[1]+value.encode('ascii'),html,count=1)


def refresh_window_icon(tk_hwnd, path):
    """Set both window icons on the native top-level. Return owned HICONs.

    Explorer may still prefer the pinned shortcut's cached image.
    """
    import ctypes
    from ctypes import wintypes
    u=ctypes.WinDLL('user32',use_last_error=True)
    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
    u.LoadImageW.argtypes=[wintypes.HINSTANCE,wintypes.LPCWSTR,wintypes.UINT,ctypes.c_int,ctypes.c_int,wintypes.UINT];u.LoadImageW.restype=wintypes.HANDLE
    u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];u.SendMessageW.restype=ctypes.c_ssize_t
    u.GetSystemMetrics.argtypes=[ctypes.c_int];u.GetSystemMetrics.restype=ctypes.c_int
    hwnd=u.GetAncestor(tk_hwnd,2) or tk_hwnd  # GA_ROOT, Tk wrapper HWND
    handles=[]
    try:
        for x,y in ((49,50),(11,12)):  # SM_CXSMICON, SM_CYSMICON; SM_CXICON, SM_CYICON
            h=u.LoadImageW(None,str(path),1,u.GetSystemMetrics(x),u.GetSystemMetrics(y),0x10)
            if not h:raise ctypes.WinError(ctypes.get_last_error())
            handles.append(h)
    except OSError:
        release_window_icons(handles);raise
    for kind,h in enumerate(handles):u.SendMessageW(hwnd,0x0080,kind,h)  # WM_SETICON
    return handles


def release_window_icons(handles):
    if not handles:return
    import ctypes
    from ctypes import wintypes
    destroy=ctypes.WinDLL('user32').DestroyIcon
    destroy.argtypes=[wintypes.HANDLE];destroy.restype=wintypes.BOOL
    for h in handles:destroy(h)


def notify_icon_change(path):
    import ctypes, logging, os
    try:
        notify=ctypes.WinDLL('shell32').SHChangeNotify
        notify.argtypes=[ctypes.c_long,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p];notify.restype=None
        paths=[Path(path)]
        # Notify only Suite shortcuts, including the conventional pinned shortcut location.
        # No Explorer restarts, global icon-cache deletion, or pin manipulation.
        if os.environ.get('APPDATA'):
            roaming=Path(os.environ['APPDATA'])
            paths.extend((roaming/'Microsoft/Windows/Start Menu/Programs/ZZZ Disc Suite/ZZZ Disc Suite.lnk',roaming/'Microsoft/Internet Explorer/Quick Launch/User Pinned/TaskBar/ZZZ Disc Suite.lnk'))
        if os.environ.get('USERPROFILE'):paths.append(Path(os.environ['USERPROFILE'])/'Desktop/ZZZ Disc Suite.lnk')
        if os.environ.get('OneDrive'):paths.append(Path(os.environ['OneDrive'])/'Desktop/ZZZ Disc Suite.lnk')
        for item in paths:
            if item.is_file():
                value=ctypes.c_wchar_p(str(item))
                notify(0x00002000,0x2005,ctypes.cast(value,ctypes.c_void_p),None)  # UPDATEITEM, PATHW, FLUSHNOWAIT
    except (OSError,AttributeError):logging.warning('Shortcut refresh notification failed',exc_info=True)

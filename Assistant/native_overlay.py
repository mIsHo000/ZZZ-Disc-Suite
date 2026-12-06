"""Atomic bitmap overlay, independent of Tk and game rendering. Windows only for presentation."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import os
from PIL import Image, ImageDraw, ImageFont
from overlay_core import COLORS


def font(size, bold=False):
    win=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'/('segoeuib.ttf' if bold else 'segoeui.ttf')
    for path in (str(win), 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'):
        try:return ImageFont.truetype(path,size)
        except OSError:pass
    return ImageFont.load_default(size=size)


def render_verdict(result, client_width):
    """One fully composed immutable image; no incremental label paints."""
    width=min(520,max(340,round(client_width*.27)))
    head,small=font(40,True),font(15)
    detail=result.get('detail','') or '';identity=result.get('identity','') or ''
    points=result.get('points');maximum=result.get('max_points')
    line=' · '.join(str(x) for x in (identity, f'T1 {points}' if points is not None else '',f'Max T1 {maximum}' if maximum is not None and maximum!=points else '') if x)
    extra=' · '.join(v for v in (detail if line else '',result.get('reason','') or '') if v)
    measure=ImageDraw.Draw(Image.new('RGBA',(1,1)))
    def wrap(text):
        rows=[];current=''
        for word in text.split():
            candidate=(current+' '+word).strip()
            if measure.textlength(candidate,font=small)>width-24 and current:rows.append(current);current=word
            else:current=candidate
            # Break unspaced long text as well.
            while measure.textlength(current,font=small)>width-24:
                i=1
                while i<len(current) and measure.textlength(current[:i+1],font=small)<=width-24:i+=1
                rows.append(current[:i]);current=current[i:]
        if current:rows.append(current)
        return rows
    rows=wrap(line or detail)+wrap(extra)
    row_h=20
    top_pad=18
    verdict_y=31
    first_row_y=56
    height=top_pad+28+len(rows)*row_h+14
    im=Image.new('RGBA',(width,height),(0,0,0,0));d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,width-1,height-1),radius=10,fill=(16,22,32,150))
    d.text((width/2,verdict_y),result['verdict'],font=head,fill=COLORS.get(result['verdict'],'#a1aab8'),anchor='mm')
    for i,row in enumerate(rows):d.text((width/2,first_row_y+i*row_h),row,font=small,fill=(228,235,243,255),anchor='mt')
    return im,line


def premultiplied_bgra(im):
    r,g,b,a=im.convert('RGBa').split()
    return Image.merge('RGBA',(b,g,r,a)).tobytes()


class BitmapHeader(C.Structure):
    _fields_=[('size',C.c_uint32),('width',C.c_int32),('height',C.c_int32),('planes',C.c_uint16),('bits',C.c_uint16),('compression',C.c_uint32),('sizeImage',C.c_uint32),('xppm',C.c_int32),('yppm',C.c_int32),('used',C.c_uint32),('important',C.c_uint32)]

class Blend(C.Structure):
    _fields_=[('op',C.c_ubyte),('flags',C.c_ubyte),('alpha',C.c_ubyte),('format',C.c_ubyte)]


class NativeOverlay:
    def __init__(self):
        u=self.u=C.WinDLL('user32',use_last_error=True);g=self.g=C.WinDLL('gdi32',use_last_error=True);k=C.WinDLL('kernel32',use_last_error=True)
        def bind(lib,name,args,ret):
            f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
        H=W.HANDLE;P=C.c_void_p;I=C.c_int;U=W.UINT
        bind(k,'GetModuleHandleW',[W.LPCWSTR],H)
        bind(u,'CreateWindowExW',[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,I,I,I,I,H,H,H,P],H)
        bind(u,'DestroyWindow',[H],W.BOOL);bind(u,'ShowWindow',[H,I],W.BOOL)
        bind(u,'SetWindowPos',[H,H,I,I,I,I,U],W.BOOL)
        bind(u,'GetDC',[H],H);bind(u,'ReleaseDC',[H,H],I)
        bind(u,'UpdateLayeredWindow',[H,H,C.POINTER(W.POINT),C.POINTER(W.SIZE),H,C.POINTER(W.POINT),W.DWORD,C.POINTER(Blend),W.DWORD],W.BOOL)
        bind(g,'CreateCompatibleDC',[H],H);bind(g,'DeleteDC',[H],W.BOOL)
        bind(g,'CreateDIBSection',[H,C.POINTER(BitmapHeader),U,C.POINTER(P),H,W.DWORD],H)
        bind(g,'SelectObject',[H,H],H);bind(g,'DeleteObject',[H],W.BOOL)
        # WS_EX_LAYERED | TRANSPARENT | NOACTIVATE | TOOLWINDOW | TOPMOST
        self.hwnd=u.CreateWindowExW(0x80000|0x20|0x08000000|0x80|0x8,'Static','',0x80000000,0,0,1,1,None,None,k.GetModuleHandleW(None),None)
        if not self.hwnd:raise C.WinError(C.get_last_error())
    def hide(self):
        if self.hwnd:self.u.ShowWindow(self.hwnd,0)
    def show(self,im,x,y):
        # Update the entire backing surface while hidden, then show without activation.
        self.hide();u,g=self.u,self.g;w,h=im.size
        dc=u.GetDC(None)
        if not dc:raise C.WinError(C.get_last_error())
        mem=bmp=old=None
        try:
            mem=g.CreateCompatibleDC(dc)
            if not mem:raise C.WinError(C.get_last_error())
            bits=C.c_void_p();header=BitmapHeader(40,w,-h,1,32,0,w*h*4,0,0,0,0)
            bmp=g.CreateDIBSection(mem,C.byref(header),0,C.byref(bits),None,0)
            if not bmp or not bits.value:raise C.WinError(C.get_last_error())
            old=g.SelectObject(mem,bmp)
            if not old or old==C.c_void_p(-1).value:old=None;raise C.WinError(C.get_last_error())
            C.memmove(bits,premultiplied_bgra(im),w*h*4)
            dst=W.POINT(x,y);src=W.POINT(0,0);size=W.SIZE(w,h);blend=Blend(0,0,255,1)
            if not u.UpdateLayeredWindow(self.hwnd,dc,C.byref(dst),C.byref(size),mem,C.byref(src),0,C.byref(blend),2):raise C.WinError(C.get_last_error())
            if not u.SetWindowPos(self.hwnd,C.c_void_p(-1),x,y,w,h,0x0010|0x0200|0x0040):raise C.WinError(C.get_last_error())
        finally:
            if old:g.SelectObject(mem,old)
            if bmp:g.DeleteObject(bmp)
            if mem:g.DeleteDC(mem)
            u.ReleaseDC(None,dc)
    def close(self):
        if self.hwnd:self.hide();self.u.DestroyWindow(self.hwnd);self.hwnd=None

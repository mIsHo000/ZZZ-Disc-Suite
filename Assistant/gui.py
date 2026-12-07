"""Smart Auto overlay for Windows; capture only, no game input or process injection."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys
import time
import logging
import math
import os
import subprocess
import webbrowser
from datetime import datetime
from logging.handlers import RotatingFileHandler
from widget_install import bundle_info, start_process, error_summary, NEEDS_TRUST
from suite_storage import ROOT, LOGS, EXPORTS, DIAGNOSTICS, LATEST, STATE, APP, ASSETS, init_dirs
from manager_server import ManagerServer
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from concurrent.futures import ThreadPoolExecutor
from capture_worker import CaptureWorker
from PIL import ImageGrab
from ocr_setup import check_ocr, DOWNLOAD_URL, RELEASE_URL
from suite_storage import atomic_write
import icon_theme
import appearance
from suite_viewport import Viewport, WindowAutoFit, fit_height
from ui_glyphs import tinted
from PIL import Image, ImageTk
from native_overlay import NativeOverlay, render_verdict
from gamebar_bridge import Bridge, discover_path, read_widget_state, widget_state_message
from overlay_core import SUPPORTED, ScreenGate, Selection, VerdictIndex, fingerprint, normalize, read_verdict, COLORS, exact_key

INTERVAL=100
HOLLOW_ARCHIVE_URL='https://github.com/davezli/hollow-archive/releases/latest'
WINDOWS_APP_ID='ZZZDiscSuite.Beta'
init_dirs()
LOG=LOGS/"assistant.log"
logging.basicConfig(handlers=[RotatingFileHandler(LOG,maxBytes=2_000_000,backupCount=2,encoding="utf-8")],level=logging.INFO,format="%(asctime)s %(message)s")

class Windows:
    def __init__(self):
        if sys.platform!='win32':raise RuntimeError('Live overlay requires Windows.')
        self.u=ctypes.windll.user32;u=self.u
        try:u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:u.SetProcessDPIAware()
        u.GetForegroundWindow.restype=wintypes.HWND
        u.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
        u.GetClientRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
        u.ClientToScreen.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.POINT)]
        u.GetSystemMetrics.argtypes=[ctypes.c_int]
    def region(self):
        u=self.u; hwnd=u.GetForegroundWindow();title=ctypes.create_unicode_buffer(256);u.GetWindowTextW(hwnd,title,256)
        if title.value.lower().replace(' ','')!='zenlesszonezero':return None,'Waiting for game in foreground'
        r=wintypes.RECT();p=wintypes.POINT(0,0)
        if not u.GetClientRect(hwnd,ctypes.byref(r)) or not u.ClientToScreen(hwnd,ctypes.byref(p)):return None,'Cannot locate game window'
        w,h=r.right-r.left,r.bottom-r.top
        if (w,h) not in SUPPORTED:return None,f'Expected 1600x900, 1920x1080, 2560x1440 or 3840x2160; detected {w}x{h}'
        return (hwnd,p.x,p.y,w,h),'Game detected'

class Capture:
    """DXGI on the primary display; Pillow fallback for other displays/errors."""
    def __init__(self,win):self.win=win;self.camera=None;self.region=None;self.retry_at=0;self.backend='GDI';self.dxgi_missing=None;self.fallback_reason='Not initialized'
    def reset(self):
        if self.camera is not None:
            try:self.camera.release()
            except Exception:pass
        self.camera=None;self.region=None
    def grab(self,region):
        _,x,y,w,h=region
        if region!=self.region:self.reset();self.region=region;self.retry_at=0
        sw=self.win.u.GetSystemMetrics(0);sh=self.win.u.GetSystemMetrics(1)
        primary=x>=0 and y>=0 and x+w<=sw and y+h<=sh
        now=time.monotonic()
        if not primary:self.fallback_reason='Game client is not entirely on the primary display'
        elif self.dxgi_missing:self.fallback_reason='Missing DXGI dependency: '+self.dxgi_missing
        if primary and not self.dxgi_missing and now>=self.retry_at:
            try:
                if self.camera is None:
                    import cv2  # verify the DXcam RGB conversion dependency
                    import dxcam
                    info=dxcam.output_info()
                    # DXcam output index is per device, not the Windows monitor number.
                    import re
                    m=re.search(r'Device\[(\d+)\] Output\[(\d+)\]:[^\n]*Primary:\s*True',str(info),re.I)
                    kwargs={'device_idx':int(m[1]),'output_idx':int(m[2])} if m else {}
                    self.camera=dxcam.create(output_color='RGB',**kwargs)
                    if (self.camera.width,self.camera.height)!=(sw,sh):raise RuntimeError('DXGI output size differs from primary monitor')
                try:frame=self.camera.grab(region=(x,y,x+w,y+h),new_frame_only=False)
                except TypeError:frame=self.camera.grab(region=(x,y,x+w,y+h))
                if frame is not None:
                    from PIL import Image
                    self.backend='DXGI';self.fallback_reason='';return Image.fromarray(frame)
                # Never present a result using a cached half-second-old frame.
                # No fresh DXGI image: try a current GDI capture below.
                self.fallback_reason='DXGI returned no frame'
            except ModuleNotFoundError as e:
                self.dxgi_missing=str(e);self.fallback_reason='Missing DXGI dependency: '+str(e)
                logging.warning('DXGI disabled for this session: %s. Reinstall Disc Suite, then restart.',e)
                self.reset();self.region=region
            except Exception as e:
                self.fallback_reason=f'{type(e).__name__}: {e}';logging.warning('DXGI capture: %s',self.fallback_reason,exc_info=True);self.reset();self.region=region;self.retry_at=now+5
        self.backend='GDI'
        return ImageGrab.grab(bbox=(x,y,x+w,y+h),all_screens=True)

class ThemedButton(ctk.CTkButton):
    """Keep the existing controller's state API and explicit disabled colors."""
    def __init__(self, parent, app, role='secondary', glyph=None, glyph_size=16, **kw):
        self.app=app;self.role=role;self.glyph=glyph;self.glyph_size=glyph_size
        # Image-only buttons must not use the horizontal text/image grid:
        # the empty text column can take space from the icon at Windows DPI.
        if glyph and not kw.get('text'):
            kw['compound']='top'
            kw['anchor']='center'
            kw['border_spacing']=1
            kw['width']=max(kw.get('width',40),glyph_size+20)
            kw['height']=max(kw.get('height',36),glyph_size+10)
        # Supply the image before CTk creates its layout, not after first draw.
        if glyph:
            p=app.palette;off=kw.get('state')=='disabled'
            color=p['disabled'] if off else appearance.INK if role=='primary' else p['accent'] if role in ('accent','selected','link') else p['fg']
            kw['image']=app.glyph_image(glyph,color,glyph_size)
        super().__init__(parent, **kw)
        self.recolor()
    def recolor(self):
        p=self.app.palette; off=self.cget('state')=='disabled'; role=self.role
        primary=role=='primary'; accent=role in ('accent','selected','link'); link=role in ('link','plain')
        self.configure(fg_color=p['disabled_bg'] if off and primary else p['accent'] if primary else 'transparent',
            hover_color=p['active'] if primary else p['bg'], text_color=appearance.INK if primary else p['accent'] if accent else p['fg'],
            text_color_disabled=p['disabled'], border_width=0 if primary or link else 1,
            border_color=p['accent'] if accent and not off else p['card_border'] if off else p['border'])
        if self.glyph:self.configure(image=self.app.glyph_image(self.glyph,p['disabled'] if off else appearance.INK if primary else p['accent'] if accent else p['fg'],self.glyph_size))
    def set_glyph(self,glyph):
        self.glyph=glyph;self.recolor()
    def config(self, **kw):
        self.configure(**kw)
        if 'state' in kw:self.recolor()

class App:
    def __init__(self,root,win):
        self.root=root;self.win=win;self.manager=None;self.widget_process=None;self.index=None;self.exe=None;self.active=False;self.closed=False
        self.selection=Selection();self.tracker=self.selection.tracker;self.capture=Capture(win);self.gate=ScreenGate();self.capture_worker=CaptureWorker(self.capture,self.gate,win);self.last_image=None;self.last_diag="";self.last_status="";self.pool=ThreadPoolExecutor(max_workers=1);self.future=None;self.last_result=None;self.last_backend=None;self.last_capture_info=None;self.last_slow_log=0;self.bridge_path=None
        root.title('ZZZ Disc Suite — Beta 0.1.14')
        self.icon_key=icon_theme.selected()
        self.icon_dialog=None
        self.icon_previews={};self.native_icon_handles=[];self.glyph_cache={};self.settings_dialog=None;self.current_page=None;self.page_positions={}
        try:
            icon_theme.apply(self.icon_key)
            self.set_window_icon(self.icon_key)
        except (OSError,tk.TclError):logging.warning('Could not set the Suite window icon',exc_info=True)
        self.source=tk.StringVar(value='No decisions file loaded');self.status=tk.StringVar(value='Load a decisions JSON to begin.');self.last=tk.StringVar(value='No disc read yet.');self.capture_status=tk.StringVar(value='Capture: not initialized')
        self.theme_key=appearance.selected(); self.palette=appearance.PALETTES[self.theme_key]
        self.theme_widgets=[]
        self.widget_state_pool=ThreadPoolExecutor(max_workers=1);self.widget_state_future=None;self.widget_state_path=None;self.widget_state_retry=0;self.widget_state_generation=0;self.widget_state_key=None
        root.configure(fg_color=self.palette['bg'])
        self.build_ui()
        self.overlay=NativeOverlay();self.visible=False;self.bridge=None
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(INTERVAL,self.tick);root.after(50,self.ocr_setup);root.after(250,self.prepare_icon_picker);root.after(650,self.warm_icon_picker);root.after(400,self.refresh_current_icon);root.after(100,self.poll_widget_state)
    def register(self, widget, colors):
        self.theme_widgets.append((widget,colors));return widget
    def colors(self, mapping):
        return {k:self.palette.get(v,v) for k,v in mapping.items()}
    def frame(self,parent,role='panel',border=False,**kw):
        colors={'fg_color':role}
        if border:colors['border_color']='card_border'
        return self.register(ctk.CTkFrame(parent,corner_radius=12 if border else 0,border_width=int(border),**self.colors(colors),**kw),colors)
    def label(self,parent,text='',role='fg',size=13,bold=False,**kw):
        colors={'text_color':role}
        return self.register(ctk.CTkLabel(parent,text=text,height=max(18,size+5),font=ctk.CTkFont(family='Segoe UI',size=size,weight='bold' if bold else 'normal'),**self.colors(colors),**kw),colors)
    def button(self,parent,text,command,role='secondary',height=38,**kw):
        b=ThemedButton(parent,self,role,text=text,command=command,height=height,corner_radius=8,font=ctk.CTkFont(family='Segoe UI',size=14,weight='bold' if role in ('primary','accent') else 'normal'),**kw)
        return self.register(b,{})
    def glyph_image(self,name,color,size=16):
        key=(name,color,size)
        if key not in self.glyph_cache:
            im=tinted(name,color);self.glyph_cache[key]=ctk.CTkImage(light_image=im,dark_image=im,size=(size,size))
        return self.glyph_cache[key]
    def paint_theme(self):
        self.root.configure(fg_color=self.palette['bg'])
        self.viewport.recolor(self.palette)
        live=[]
        for w,colors in self.theme_widgets:
            if not w.winfo_exists():continue
            live.append((w,colors))
            if isinstance(w,ThemedButton):w.recolor()
            elif colors:w.configure(**self.colors(colors))
        self.theme_widgets=live
        self.ocr_status_label.configure(text_color=appearance.READY if self.exe else self.palette['fg'] if self.ocr_future is not None else appearance.WARNING)
        self.active_label.configure(text_color=appearance.READY if self.active else self.palette['muted'])
        if self.widget_state_key is not None:self.paint_widget_state(self.widget_state_key)
        if hasattr(self,'update_mode_buttons'):self.update_mode_buttons()
        if self.icon_dialog is not None and self.icon_dialog.winfo_exists():self.update_icon_tiles()
        if self.settings_dialog is not None and self.settings_dialog.winfo_exists():self.settings_dialog.configure(fg_color=self.palette['bg'])
    def build_ui(self):
        root=self.root;p=self.palette
        root.title('ZZZ Disc Suite — Beta 0.1.14')
        shell=self.frame(root,'bg');shell.pack(fill='both',expand=True)
        self.viewport=Viewport(shell,root,p)
        self.pages=self.frame(self.viewport.canvas,'bg');self.viewport.attach(self.pages)
        f=self.frame(self.pages,'bg');self.main_page=f;self.current_page=f
        f.pack(fill='both',expand=True,padx=16,pady=12)
        root.bind('<Escape>',self.back_page,add='+')
        def line(parent,text='',role='muted',**kw):
            el=self.label(parent,text,role,anchor='w',justify='left',wraplength=460,**kw)
            # Resize only the wrap width, not the requested window size.
            def resize_label(e):
                width=max(100,int(e.width/el._get_widget_scaling())-12)
                if el.cget('wraplength')!=width:el.configure(wraplength=width)
            parent.bind('<Configure>',resize_label,add='+')
            el.pack(fill='x',anchor='w',pady=(1,3));return el
        def card(step,title):
            pane=self.frame(f,border=True);pane.pack(fill='x',pady=(0,10))
            body=self.frame(pane);body.pack(fill='x',padx=13,pady=10)
            head=self.frame(body);head.pack(fill='x',pady=(0,7))
            badge=self.register(ctk.CTkLabel(head,text=step,width=30,height=30,corner_radius=7,fg_color=p['accent'],text_color=appearance.INK,font=ctk.CTkFont(size=15,weight='bold')),{'fg_color':'accent'})
            badge.pack(side='left',padx=(0,9));self.label(head,title,size=17,bold=True).pack(side='left')
            return body,head
        def pair(parent):
            bar=self.frame(parent);bar.pack(fill='x',pady=(4,0));bar.grid_columnconfigure((0,1),weight=1,uniform='pair');return bar
        def disclosure(parent,title,body):
            opened=False
            def toggle(force=None):
                nonlocal opened
                opened=not opened if force is None else bool(force)
                b.set_glyph('chevron-up' if opened else 'chevron-down')
                if opened:body.pack(fill='x',pady=(6,0))
                else:body.pack_forget()
            row=self.frame(parent);row.pack(fill='x')
            b=self.button(row,'',toggle,'plain',height=32,width=32,glyph='chevron-down',glyph_size=13);b.pack(side='right')
            self.button(row,title,toggle,'plain',height=32,anchor='w',glyph='chart-line').pack(side='left',fill='x',expand=True)
            return toggle
        header=self.frame(f,'bg');header.pack(fill='x',pady=(0,4))
        self.label(header,'ZZZ Disc Suite',size=26,bold=True).pack(side='left')
        self.label(header,'.','accent',size=26,bold=True).pack(side='left')
        self.settings_button=self.button(header,'',self.open_settings,height=36,width=44,glyph='gear',glyph_size=20);self.settings_button.pack(side='right')
        line(f,'BETA 0.1.14 · Drive Disc Management',size=12).pack_configure(pady=(0,10))
        manager,_=card('01','Disc Manager')
        line(manager,'Import your inventory, configure agent presets and analyze your Drive Discs.')
        self.button(manager,'Open Disc Manager',self.open_manager,'primary',height=44,glyph='arrow-up-right-from-square',glyph_size=14,compound='right').pack(fill='x',pady=(5,6))
        first=self.frame(manager);first.pack(fill='x')
        self.label(first,'First time? Export inventory with',role='muted',size=12).pack(side='left')
        self.button(first,'Hollow Archive',lambda:webbrowser.open(HOLLOW_ARCHIVE_URL),'link',height=25,width=110).pack(side='left',padx=(3,0))
        decisions,_=card('02','Analysis decisions')
        line(decisions,role='fg',textvariable=self.source,size=14)
        line(decisions,'Export decisions from Disc Manager first.',size=12)
        workflow=pair(decisions)
        self.latest_button=self.button(workflow,'Load latest decisions',self.load_latest,'accent');self.latest_button.grid(row=0,column=0,sticky='ew',padx=(0,5))
        self.load_button=self.button(workflow,'Browse JSON',self.load);self.load_button.grid(row=0,column=1,sticky='ew',padx=(5,0))
        smart,head=card('03','Smart Auto')
        self.active_label=self.label(head,'● Idle','muted',size=12);self.active_label.pack(side='right')
        self.ocr_future=None;self.ocr_pool=ThreadPoolExecutor(max_workers=1);self.ocr_config=ROOT/'ocr-path.txt'
        self.ocr_status=tk.StringVar(value='Checking OCR engine…');self.ocr_heading=tk.StringVar(value='OCR Engine — Checking')
        ocrbox=self.frame(smart,'bg');ocrbox.configure(corner_radius=9);ocrbox.pack(fill='x',pady=(0,10))
        ocrinner=self.frame(ocrbox,'bg');ocrinner.pack(fill='x',padx=10,pady=6)
        ocrhead=self.frame(ocrinner,'bg');ocrhead.pack(fill='x')
        ocrtext=self.frame(ocrhead,'bg');ocrtext.pack(side='left',fill='x',expand=True)
        self.ocr_status_label=line(ocrtext,role='fg',textvariable=self.ocr_heading,size=14,bold=True)
        ocrdetail=line(ocrtext,textvariable=self.ocr_status,size=12)
        ocrbody=self.frame(ocrinner,'bg');ocr_open=False
        def toggle_ocr(force=None):
            nonlocal ocr_open
            ocr_open=not ocr_open if force is None else bool(force)
            arrow.set_glyph('chevron-up' if ocr_open else 'chevron-down')
            if ocr_open:ocrbody.pack(fill='x',pady=(6,0))
            else:ocrbody.pack_forget()
        arrow=self.button(ocrhead,'',toggle_ocr,'plain',height=35,width=32,glyph='chevron-down',glyph_size=14);arrow.pack(side='right')
        self.ocr_status_label.bind('<Button-1>',lambda e:toggle_ocr(),add='+');ocrdetail.bind('<Button-1>',lambda e:toggle_ocr(),add='+')
        self.toggle_ocr=toggle_ocr
        self.ocr_details=self.frame(ocrbody,'bg');self.ocr_details.pack(fill='x')
        line(self.ocr_details,'OCR reads Drive Disc stats locally. Required for Smart Auto, not for Disc Manager.')
        line(self.ocr_details,'Recommended: Tesseract 5.5.3 (64-bit). Keep English language data, then check installation.')
        self.ocr_download=self.button(self.ocr_details,'Download Tesseract 5.5.3 (x64)',lambda:webbrowser.open(DOWNLOAD_URL),'accent');self.ocr_download.pack(fill='x',pady=3)
        self.button(self.ocr_details,'Open release page',lambda:webbrowser.open(RELEASE_URL),'link').pack(anchor='w')
        ocrbar=pair(ocrbody)
        self.ocr_check=self.button(ocrbar,'Check OCR installation',self.ocr_setup);self.ocr_check.grid(row=0,column=0,sticky='ew',padx=(0,4))
        self.ocr_browse=self.button(ocrbar,'Browse tesseract.exe',self.ocr_choose);self.ocr_browse.grid(row=0,column=1,sticky='ew',padx=(4,0))
        line(smart,'DISPLAY MODE',size=11,bold=True)
        self.mode=tk.StringVar(value='Game Bar');modebar=pair(smart);self.mode_buttons=[]
        for i,(name,value) in enumerate((('Xbox Game Bar','Game Bar'),('Native window','Native window'))):
            b=self.button(modebar,name,lambda v=value:self.mode.set(v),height=40,glyph='gamepad' if i==0 else 'window-maximize');b.grid(row=0,column=i,sticky='ew',padx=(0,5) if i==0 else (5,0));self.mode_buttons.append(b)
        self.mode_help=tk.StringVar(value='Win+G: pin widget, enable click-through (mouse icon), then return to the game.')
        helpbar=self.frame(smart);helpbar.pack(fill='x',pady=(5,3))
        self.label(helpbar,role='muted',size=12,textvariable=self.mode_help,anchor='w',justify='left',wraplength=300).pack(side='left',fill='x',expand=True)
        self.widget_button=self.button(helpbar,'Install / update',self.install_widget,'link',height=30,width=112);self.widget_button.pack(side='right')
        self.gamebar_status_box=self.frame(smart,'bg');self.gamebar_status_box.configure(corner_radius=9)
        state_inner=self.frame(self.gamebar_status_box,'bg');state_inner.pack(fill='x',padx=10,pady=6)
        self.gamebar_status=tk.StringVar(value='Game Bar status unknown — open or update the Disc Assistant widget.')
        self.gamebar_status_label=line(state_inner,role='muted',textvariable=self.gamebar_status,size=12,bold=True)
        def update_mode(*_):
            gamebar=self.mode.get()=='Game Bar';self.mode_help.set('Win+G: pin widget, enable click-through (mouse icon), then return to the game.' if gamebar else 'Native overlay requires windowed mode.')
            if gamebar:
                self.widget_button.pack(side='right')
                self.gamebar_status_box.pack(fill='x',after=helpbar,pady=(2,4))
            else:
                self.widget_button.pack_forget();self.gamebar_status_box.pack_forget()
            for i,b in enumerate(self.mode_buttons):b.role='selected' if (i==0)==gamebar else 'secondary';b.recolor()
        self.update_mode_buttons=update_mode;self.mode.trace_add('write',update_mode);update_mode()
        bar=pair(smart)
        self.start_button=self.button(bar,'Start Smart Auto',self.start,'primary',height=44,state='disabled',glyph='play',glyph_size=14);self.start_button.grid(row=0,column=0,sticky='ew',padx=(0,5))
        self.stop_button=self.button(bar,'Stop Smart Auto',self.stop,height=44,state='disabled',glyph='stop',glyph_size=14);self.stop_button.grid(row=0,column=1,sticky='ew',padx=(5,0))
        line(smart,'1080p / 1440p / 2160p · English · Read-only',size=12).pack_configure(pady=(8,0))
        line(smart,'Supported screens: Inventory (B) / Agent Equipment',size=12)
        line(smart,role='fg',textvariable=self.status,size=12)
        line(smart,'OCR may fail if overlays cover disc details or other UI elements used for recognition. Move or hide obstructing overlays, including this widget.',role=appearance.WARNING,size=12)
        line(smart,'Alt+Tab back here to stop Smart Auto.',size=11)
        diag=self.frame(f,border=True);diag.pack(fill='x',pady=(0,10));di=self.frame(diag);di.pack(fill='x',padx=12,pady=6)
        diagbody=self.frame(di);disclosure(di,'Status & diagnostics',diagbody)
        line(diagbody,textvariable=self.capture_status);line(diagbody,textvariable=self.last)
        line(diagbody,'Alt+Tab back to this window to stop. No hotkeys or game inputs are sent.',size=12)
        diagbar=pair(diagbody)
        self.button(diagbar,'Save last diagnostic',self.save_diag).grid(row=0,column=0,sticky='ew',padx=(0,4))
        self.button(diagbar,'Save flicker report',self.save_flicker_report).grid(row=0,column=1,sticky='ew',padx=(4,0))
        footer=self.frame(f,'bg');footer.pack(fill='x');self.label(footer,'Local processing · No game inputs','muted',size=12).pack(side='left');self.label(footer,'v0.1.14','muted',size=12).pack(side='right')
        root.update_idletasks()
        scale=root._get_window_scaling();rect=wintypes.RECT()
        if self.win.u.SystemParametersInfoW(0x0030,0,ctypes.byref(rect),0):available_w=rect.right-rect.left;available_h=rect.bottom-rect.top;work_x=rect.left;work_y=rect.top
        else:available_w=root.winfo_screenwidth();available_h=root.winfo_screenheight();work_x=work_y=0
        width=min(610,max(300,int(available_w/scale)-60));height=min(815,max(1,int(available_h/scale)-70))
        # Set the width first so the layout has its final wrapping before measuring height.
        # The initial height is provisional, not an upper bound.
        root.geometry(f'{width}x{height}');root.minsize(min(480,width),min(420,height))
        # Measure the actual native window chrome and monitor work area on every
        # fit. The initial sizing above is only a provisional geometry for wrapping.
        def fit_content(content_height,grow_only):
            current_scale=root._get_window_scaling()
            aw,ah,wx,wy=available_w,available_h,work_x,work_y
            chrome=round(40*current_scale);hwnd=None;outer=None
            if sys.platform=='win32':
                try:
                    u=self.win.u
                    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
                    hwnd=u.GetAncestor(root.winfo_id(),2) or root.winfo_id()
                    class MonitorInfo(ctypes.Structure):
                        _fields_=[('cbSize',wintypes.DWORD),('rcMonitor',wintypes.RECT),('rcWork',wintypes.RECT),('dwFlags',wintypes.DWORD)]
                    u.MonitorFromWindow.argtypes=[wintypes.HWND,wintypes.DWORD];u.MonitorFromWindow.restype=wintypes.HANDLE
                    u.GetMonitorInfoW.argtypes=[wintypes.HANDLE,ctypes.POINTER(MonitorInfo)];u.GetMonitorInfoW.restype=wintypes.BOOL
                    mi=MonitorInfo();mi.cbSize=ctypes.sizeof(mi)
                    if u.GetMonitorInfoW(u.MonitorFromWindow(hwnd,2),ctypes.byref(mi)):
                        r=mi.rcWork;aw,ah,wx,wy=r.right-r.left,r.bottom-r.top,r.left,r.top
                    u.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)];u.GetWindowRect.restype=wintypes.BOOL
                    r=wintypes.RECT()
                    if u.GetWindowRect(hwnd,ctypes.byref(r)):
                        outer=r;chrome=max(0,r.bottom-r.top-root.winfo_height())
                except (OSError,AttributeError,TypeError):pass
            reserve=math.ceil((chrome+4)/current_scale)
            desired=fit_height(content_height,current_scale,ah,reserve=reserve)
            current_h=root.winfo_height();current_w=root.winfo_width()
            if grow_only and desired*current_scale<=current_h:return
            if abs(desired*current_scale-current_h)<=1:return
            # CTk geometry dimensions are logical; Win32 positions are physical.
            root.geometry(f'{max(1,round(current_w/current_scale))}x{desired}')
            if hwnd and outer is not None:
                x=max(wx,min(outer.left,wx+aw-(outer.right-outer.left)))
                y=max(wy,min(outer.top,wy+ah-round(desired*current_scale)-chrome))
                if (x,y)!=(outer.left,outer.top):
                    try:
                        u.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
                        u.SetWindowPos(hwnd,None,x,y,0,0,0x0001|0x0004|0x0010)
                    except (OSError,AttributeError):pass
        self.auto_fit=WindowAutoFit(root,self.viewport,fit_content)
        root.after(100,lambda:self.apply_dark_chrome(root))
    def apply_dark_chrome(self,window):
        if sys.platform!='win32' or not window.winfo_exists():return
        try:
            u=ctypes.windll.user32;u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
            hwnd=u.GetAncestor(window.winfo_id(),2) or window.winfo_id();value=ctypes.c_int(1)
            dwm=ctypes.windll.dwmapi;dwm.DwmSetWindowAttribute.argtypes=[wintypes.HWND,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD]
            for attr in (20,19):
                if dwm.DwmSetWindowAttribute(hwnd,attr,ctypes.byref(value),ctypes.sizeof(value))==0:break
        except (OSError,AttributeError):pass
    def show_page(self,page):
        if self.current_page is page:return
        if self.current_page is not None:
            self.page_positions[self.current_page]=self.viewport.position()
            self.current_page.pack_forget()
        self.current_page=page;page.pack(fill='both',expand=True,padx=16,pady=12)
        self.viewport.restore(self.page_positions.get(page,0.0))
    def back_page(self,event=None):
        if self.current_page is self.icon_dialog:self.open_settings()
        elif self.current_page is self.settings_dialog:self.show_page(self.main_page)
    def page_header(self,parent,title,back):
        row=self.frame(parent,'bg');row.pack(fill='x',pady=(0,12))
        self.button(row,'',back,width=36,height=36,glyph='arrow-left').pack(side='left',padx=(0,10))
        self.label(row,title,size=22,bold=True).pack(side='left')
    def open_settings(self):
        if self.settings_dialog is not None:
            self.icon_preference_label.configure(text='Current icon: '+icon_theme.THEMES[self.icon_key])
            self.show_page(self.settings_dialog);return
        f=self.frame(self.pages,'bg');self.settings_dialog=f
        self.page_header(f,'Settings',lambda:self.show_page(self.main_page))
        pane=self.frame(f,border=True);pane.pack(fill='x',pady=(0,10));body=self.frame(pane);body.pack(fill='x',padx=13,pady=10)
        self.label(body,'Appearance',size=17,bold=True).pack(anchor='w',pady=(0,6))
        def change(key):
            try:appearance.save(key)
            except OSError as e:self.dialog('showerror','Appearance',str(e));return
            self.theme_key=key;self.palette=appearance.PALETTES[key];self.paint_theme();self.update_theme_tiles()
        self.theme_tiles=[]
        for key,p in appearance.PALETTES.items():
            row=self.frame(body,border=True);row.pack(fill='x',pady=3)
            b=self.button(row,p['name'],lambda k=key:change(k),height=36,anchor='w');b.pack(side='left',fill='x',expand=True,padx=4,pady=3);self.theme_tiles.append((key,b))
            for color in (p['bg'],p['panel'],p['accent'],p['fg']):ctk.CTkFrame(row,fg_color=color,width=17,height=17,corner_radius=4).pack(side='right',padx=2)
        def update_tiles():
            for k,b in self.theme_tiles:b.role='selected' if k==self.theme_key else 'secondary';b.recolor()
        self.update_theme_tiles=update_tiles;update_tiles()
        self.label(body,'Theme and app icon are independent.','muted',size=12).pack(anchor='w',pady=(6,8))
        self.icon_preference_label=self.label(body,'Current icon: '+icon_theme.THEMES[self.icon_key],'muted',size=12);self.icon_preference_label.pack(anchor='w',pady=(0,3))
        self.button(body,'Change app icon',self.choose_icon,height=38,glyph='image',anchor='w').pack(fill='x',pady=3)
        pane=self.frame(f,border=True);pane.pack(fill='x');body=self.frame(pane);body.pack(fill='x',padx=13,pady=10)
        self.label(body,'General',size=17,bold=True).pack(anchor='w',pady=(0,6))
        for text,cmd,glyph in [('Open data folder',lambda:os.startfile(str(ROOT)),'folder-open'),('Copyright / third-party licenses',self.open_licenses,'shield-halved'),('Help & documentation',lambda:webbrowser.open('https://github.com/mIsHo000/ZZZ-Disc-Suite/blob/main/QUICK_START.md'),'book')]:self.button(body,text,cmd,height=36,glyph=glyph,anchor='w').pack(fill='x',pady=3)
        self.show_page(f)
    def set_window_icon(self,key):
        if sys.platform=='win32':
            path=str(icon_theme.asset(key,'ico'))
            self.root.iconbitmap(default=path)
            self.root.iconbitmap(path)
            # Tk's iconbitmap also sets defaults for future windows; explicitly
            # refresh the real top-level HWND for the currently running window.
            if self.root.winfo_ismapped():
                try:
                    handles=icon_theme.refresh_window_icon(self.root.winfo_id(),path)
                    icon_theme.release_window_icons(self.native_icon_handles)
                    self.native_icon_handles=handles
                except OSError:
                    logging.warning('Native taskbar icon refresh not available',exc_info=True)
        else:
            self.app_icon=tk.PhotoImage(master=self.root,file=str(icon_theme.asset(key,'png')))
            self.root.iconphoto(True,self.app_icon)
    def prepare_icon_picker(self):
        if self.closed:return
        try:
            for key in icon_theme.THEMES:
                if key not in self.icon_previews:
                    with Image.open(icon_theme.asset(key,'png')) as image:
                        self.icon_previews[key]=ctk.CTkImage(light_image=image.copy(),dark_image=image.copy(),size=(44,44))
        except (OSError,tk.TclError):logging.warning('Icon preview warmup failed',exc_info=True)
    def refresh_current_icon(self):
        if not self.closed:
            try:self.set_window_icon(self.icon_key)
            except (OSError,tk.TclError):logging.warning('Icon refresh failed',exc_info=True)
    def warm_icon_picker(self):
        if not self.closed and not self.active and self.icon_dialog is None:self.choose_icon(show=False)
    def choose_icon(self,show=True):
        if self.icon_dialog is not None and self.icon_dialog.winfo_exists():
            self.icon_choice=self.icon_key;self.update_icon_tiles()
            if show:self.show_page(self.icon_dialog)
            return
        self.prepare_icon_picker()
        dlg=self.frame(self.pages,'bg');self.icon_dialog=dlg;frame=dlg
        self.page_header(frame,'App icon',self.open_settings)
        self.label(frame,'The window icon updates immediately. If Windows caches a pinned taskbar icon, restart Suite or unpin and pin the shortcut again.','muted',size=12,wraplength=390,justify='left').pack(anchor='w',pady=(4,8))
        self.icon_choice=self.icon_key;self.icon_tiles={}
        grid=self.frame(frame,'bg');grid.pack(fill='both',expand=True)
        def select(key):self.icon_choice=key;self.update_icon_tiles()
        for i,(key,name) in enumerate(icon_theme.THEMES.items()):
            b=self.button(grid,name,lambda k=key:select(k),height=78,width=110,image=self.icon_previews.get(key),compound='top');b.grid(row=i//3,column=i%3,sticky='nsew',padx=3,pady=3);self.icon_tiles[key]=b
        for col in range(3):grid.grid_columnconfigure(col,weight=1,uniform='icon')
        def update():
            dlg.configure(fg_color=self.palette['bg'])
            for key,b in self.icon_tiles.items():b.role='selected' if key==self.icon_choice else 'secondary';b.recolor()
        self.update_icon_tiles=update;update()
        def save():
            key=self.icon_choice
            if key==self.icon_key:self.open_settings();return
            try:
                ico=icon_theme.apply(key);self.icon_key=key;self.set_window_icon(key)
            except (OSError,tk.TclError) as e:
                logging.exception('Icon change failed');messagebox.showerror('App icon',str(e),parent=self.root);return
            self.open_settings()
            if sys.platform=='win32':
                import threading
                threading.Thread(target=icon_theme.notify_icon_change,args=(ico,),daemon=True).start()
        bar=self.frame(frame,'bg');bar.pack(fill='x',pady=(8,0))
        self.button(bar,'Restore default',lambda:select(icon_theme.DEFAULT),width=118).pack(side='left')
        self.button(bar,'Apply',save,'primary',width=80).pack(side='right')
        self.button(bar,'Cancel',self.open_settings,width=80).pack(side='right',padx=6)
        if show:self.show_page(dlg)
    def dialog(self,method,*args,**kwargs):
        kwargs.setdefault('parent',self.root)
        return getattr(messagebox,method)(*args,**kwargs)
    def open_licenses(self):
        path=APP/'Copyright.txt'
        if path.is_file():os.startfile(str(path))
        else:self.dialog('showinfo','Copyright','Unofficial, free fan-made tool. Zenless Zone Zero assets belong to their respective rights holders. See COPYRIGHT_NOTICE.txt and THIRD_PARTY.md in the source kit.')
    def ocr_choose(self):
        if self.active or self.ocr_future is not None:return
        p=filedialog.askopenfilename(parent=self.root,title='Select tesseract.exe',filetypes=[('Tesseract executable','tesseract.exe')])
        if p:self.ocr_setup(p)
    def ocr_setup(self,explicit=None):
        if self.closed or self.active or self.ocr_future is not None:return
        if explicit is None:
            try:
                saved=self.ocr_config.read_text(encoding='utf-8').strip()
                if saved and Path(saved).is_file():explicit=saved
            except OSError:pass
        self.exe=None
        self.start_button.config(state='disabled')
        self.ocr_check.config(state='disabled');self.ocr_browse.config(state='disabled')
        self.ocr_heading.set('OCR Engine — Checking');self.ocr_status.set('Checking OCR engine…');self.ocr_status_label.configure(text_color=self.palette['fg'])
        self.ocr_future=self.ocr_pool.submit(check_ocr,explicit)
        self.root.after(100,self.ocr_poll)
    def ocr_poll(self):
        if self.closed:return
        if not self.ocr_future.done():self.root.after(100,self.ocr_poll);return
        job=self.ocr_future;self.ocr_future=None
        self.ocr_check.config(state='normal');self.ocr_browse.config(state='normal')
        try:exe,version=job.result()
        except Exception as e:
            self.exe=None;self.ocr_heading.set('OCR Engine — Setup required');self.ocr_status.set('Install or select Tesseract with English data.')
            self.ocr_details.pack(fill='x',before=self.ocr_check.master);self.toggle_ocr(True);self.ocr_status_label.configure(text_color=appearance.WARNING)
            logging.warning('OCR check failed: %s',e)
            self.status.set('OCR unavailable: '+str(e));return
        self.exe=exe;self.selection.cache.clear()
        try:atomic_write(self.ocr_config,exe.encode('utf-8'))
        except OSError:logging.exception('Could not save OCR path')
        self.ocr_heading.set('OCR Engine — Ready');self.ocr_status.set('Tesseract '+version+' · English data detected')
        self.ocr_details.pack_forget();self.toggle_ocr(False);self.ocr_status_label.configure(text_color=appearance.READY)
        if self.index:self.start_button.config(state='normal');self.status.set('Ready. Start, then open Inventory (B) or Agent Equipment.')
        else:self.status.set('Load a decisions JSON to begin.')
    def load(self):
        p=filedialog.askopenfilename(parent=self.root,initialdir=str(EXPORTS),filetypes=[('JSON files','*.json')]);
        if p:self.load_path(p)
    def load_latest(self):
        if not LATEST.exists():self.dialog("showinfo",'No decisions yet','First scan your inventory using Hollow Archive and export a ZOD JSON. Open Disc Manager, import the JSON, run analysis and click Export decisions (JSON). Then load the latest decisions here.');return
        if STATE.exists() and STATE.stat().st_mtime> LATEST.stat().st_mtime:
            if not self.dialog("askyesno",'Project changed after export','The project was saved after the last export. If the inventory or analysis settings changed, run analysis and export again. Load the older file anyway?',parent=self.root):return
        self.load_path(LATEST)
    def load_path(self,p):
        if self.active:return
        try:
            index=VerdictIndex(json.loads(Path(p).read_text(encoding='utf-8-sig')))
        except Exception as e:self.dialog("showerror",'Cannot load',str(e));return
        self.index=index;self.selection.cache.clear();self.source.set(f'{Path(p).name} | {sum(map(len,index.rows.values()))} discs | {datetime.fromtimestamp(Path(p).stat().st_mtime):%Y-%m-%d %H:%M}');self.start_button.config(state='normal' if self.exe else 'disabled');self.status.set('Ready. Start, then open Inventory (B) or Agent Equipment.' if self.exe else 'Decisions loaded. Complete OCR setup to start Smart Auto.')
    def open_manager(self):
        try:
            if self.manager is None:self.manager=ManagerServer()
            webbrowser.open(self.manager.url)
        except Exception as e:self.dialog("showerror",'Disc Manager',str(e))
    def paint_widget_state(self,kind):
        self.gamebar_status_label.configure(text_color=appearance.READY if kind=='ready' else appearance.WARNING if kind=='warning' else self.palette['muted'])
    def poll_widget_state(self):
        if self.closed:return
        try:
            now=time.monotonic()
            if self.widget_state_future is not None and self.widget_state_future.done():
                try:
                    path=self.widget_state_future.result()
                    if self.widget_state_pending_generation==self.widget_state_generation:self.widget_state_path=path
                except Exception:pass
                self.widget_state_future=None
            if self.mode.get()=='Game Bar':
                if self.widget_state_path is not None and not self.widget_state_path.parent.is_dir():self.widget_state_path=None
                if self.widget_state_path is None and self.widget_state_future is None and now>=self.widget_state_retry and self.widget_process is None:
                    self.widget_state_pending_generation=self.widget_state_generation
                    self.widget_state_future=self.widget_state_pool.submit(discover_path)
                    self.widget_state_retry=now+15
                kind,msg=widget_state_message(read_widget_state(self.widget_state_path) if self.widget_process is None else None)
                if self.gamebar_status.get()!=msg:self.gamebar_status.set(msg)
                if self.widget_state_key!=kind:self.widget_state_key=kind;self.paint_widget_state(kind)
        finally:
            if not self.closed:self.root.after(750,self.poll_widget_state)
    def install_widget(self):
        if self.widget_process is not None:return
        if self.active:
            self.dialog("showinfo",'Widget installation','Stop Smart Auto before installing or updating the widget.');return
        try:
            self.widget_log_path=LOGS/'widget-install.log'
            self.widget_log=self.widget_log_path.open('w',encoding='utf-8')
            self.widget_log.write(f'{datetime.now().astimezone().isoformat()} Widget installation attempt\n');self.widget_log.flush()
            self.widget_info=bundle_info(APP/'GameBar')
            self.widget_phase='check'
            self.widget_process=start_process(self.widget_info,self.widget_phase,self.widget_log)
        except Exception as e:
            if getattr(self,'widget_log',None) and not self.widget_log.closed:
                self.widget_log.write(f'{datetime.now().astimezone().isoformat()} FAILED: {e}\n');self.widget_log.close()
            self.dialog("showerror",'Widget installation',str(e));return
        self.widget_button.config(state='disabled');self.status.set('Checking Game Bar widget and beta certificate…');self.root.after(500,self.poll_widget)
    def finish_widget(self,status):
        self.widget_log.close();self.widget_process=None
        self.widget_state_path=None;self.widget_state_retry=0;self.widget_state_generation+=1
        self.widget_button.config(state='normal');self.status.set(status)
    def poll_widget(self):
        if self.widget_process.poll() is None:self.root.after(500,self.poll_widget);return
        code=self.widget_process.returncode
        if self.widget_phase=='check' and code in (0,NEEDS_TRUST):
            if code==NEEDS_TRUST:
                thumb=self.widget_info.thumb
                if not self.dialog("askyesno",'Trust private beta publisher',
                    'This optional widget requires trusting the private beta publisher on this computer. Windows will ask for administrator approval.\n\n'
                    'Only continue if you obtained the installer from a trusted source and verified this fingerprint with the developer:\n'+thumb+'\n\n'
                    'Trust applies to packages signed by this certificate, not just this widget. Native window mode works without it.\n\nContinue?'):
                    self.widget_log.write(f'{datetime.now().astimezone().isoformat()} User declined publisher trust. No certificate changes made.\n')
                    self.finish_widget('Widget installation cancelled. Native window mode remains available.');return
            self.widget_phase='trust-install' if code==NEEDS_TRUST else 'install'
            try:
                self.widget_process=start_process(self.widget_info,self.widget_phase,self.widget_log)
            except Exception as e:
                self.finish_widget('Widget installation failed.');self.dialog("showerror",'Widget installation',str(e));return
            self.status.set('Installing Game Bar widget…');self.root.after(500,self.poll_widget);return
        self.finish_widget('Widget installation failed.' if code else 'Game Bar widget installed.')
        if code:
            self.dialog("showerror",'Widget installation',error_summary(self.widget_log_path))
        else:
            self.dialog("showinfo",'Widget installed','Press Win+G, open ZZZ Disc Assistant (Beta) and pin it. Enable click-through using the mouse icon on the Game Bar toolbar. Return to the game. Suite will report the widget status automatically. If an older development widget is present, unpin the old one and use the beta widget. Then start Smart Auto.')
    def start(self):
        if self.widget_process is not None:
            self.dialog("showinfo",'Widget installation','Wait for the widget installation to finish before starting Smart Auto.');return
        if not self.index or not self.exe or self.ocr_future is not None:return
        try:
            self.bridge=Bridge(discover_path()) if self.mode.get()=='Game Bar' else None
            if self.bridge:self.bridge_path=self.bridge.path
            if self.bridge and not self.bridge.clear():
                raise RuntimeError("Cannot write to Game Bar mailbox: " + str(self.bridge.last_error))
        except Exception as e:
            self.bridge=None;self.dialog("showerror",'Game Bar connection',str(e));return
        self.ocr_check.config(state='disabled');self.ocr_browse.config(state='disabled')
        for button in self.mode_buttons:button.config(state='disabled')
        self.capture_worker.new_session();self.latest_button.config(state='disabled');self.active=True;self.active_label.configure(text='● Running',text_color=appearance.READY);self.selection.observe(None,None);self.last_result=None;self.load_button.config(state='disabled');self.start_button.config(state='disabled');self.stop_button.config(state='normal');self.status.set('Open Inventory (B) or Agent Equipment…')
    def hide(self,reason='Stopped or closed'):
        if self.visible:logging.info('Hide verdict: %s | capture=%s',reason,self.capture.backend)
        if self.visible and self.bridge is None:self.overlay.hide()
        self.visible=False
        if self.bridge:self.bridge.set(None)
    def show(self,result,region):
        _,x,y,w,h=region
        if self.bridge:
            self.bridge.set(result);line=result.get('identity','')
        else:
            bitmap,line=render_verdict(result,w)
            self.overlay.show(bitmap,x+(w-bitmap.width)//2,y+round(h*.035))
        self.visible=True
        self.last.set(f"Last read: {result['verdict']} — {line} — {result.get('detail','')}")
    def invalidate(self,reason='Selection invalidated'):
        self.selection.observe(None,None);self.last_result=None;self.hide(reason)
    def set_status(self,msg):
        if msg!=self.last_status:self.status.set(msg);self.last_status=msg;logging.info(msg)
    def save_diag(self):
        if self.last_image is None:self.dialog("showinfo",'Diagnostic','No supported disc screen captured yet.');return
        p=DIAGNOSTICS/f'disc_{datetime.now():%Y%m%d_%H%M%S_%f}.png'
        try:
            self.last_image.crop((1150,180,1560,755)).save(p)
            p.with_suffix('.txt').write_text(self.last_diag,encoding='utf-8')
            self.dialog("showinfo",'Diagnostic saved',str(p))
        except OSError as e:self.dialog("showerror",'Diagnostic error',str(e))
    def save_flicker_report(self):
        p=DIAGNOSTICS/f'flicker_{datetime.now():%Y%m%d_%H%M%S_%f}.txt'
        def tail(path):
            try:
                with Path(path).open('rb') as f:
                    f.seek(max(0,Path(path).stat().st_size-65536));return f.read().decode('utf-8',errors='replace')
            except OSError as e:return 'Log unavailable: '+str(e)
        widget_log='Not connected to Game Bar during this session.'
        if self.bridge_path:widget_log=tail(self.bridge_path.parent/'widget-hide.log')
        try:Path(p).write_text('ZZZ Disc Assistant 0.6.4 — Flicker report\nCapture: '+self.capture.backend+' | '+self.capture.fallback_reason+'\n\nAssistant log (local timestamps):\n'+tail(LOG)+'\n\nWidget hide events (UTC):\n'+widget_log,encoding='utf-8')
        except OSError as e:self.dialog("showerror",'Report error',str(e));return
        self.dialog("showinfo",'Flicker report','Report saved. No screenshot is included.\n'+str(p))
    def stop(self):
        self.active=False
        self.active_label.configure(text='● Idle',text_color=self.palette['muted'])
        self.ocr_check.config(state='normal');self.ocr_browse.config(state='normal')
        try:self.invalidate('Stopped')
        except OSError:logging.exception('Could not clear widget; heartbeat will expire')
        self.latest_button.config(state='normal');self.bridge=None;self.capture_worker.new_session();
        for button in self.mode_buttons:button.config(state='normal')
        self.load_button.config(state='normal');self.start_button.config(state='normal' if self.index and self.exe else 'disabled');self.stop_button.config(state='disabled');self.set_status('Stopped.')
    def tick(self):
        if self.closed:return
        started=time.monotonic()
        try:
            region=None;im=None;ready=False
            if self.active:
                region,msg=self.win.region()
                frame=self.capture_worker.poll(region)
                if region and frame is None:
                    # No fresh frame: never accept a stale OCR result or refresh an old verdict indefinitely.
                    if self.capture_worker.expired or self.capture_worker.changed:
                        self.invalidate('Waiting for fresh capture')
                    if self.active and self.bridge and not self.capture_worker.expired and not self.capture_worker.changed:
                        self.bridge.flush()
                    return
                if frame is not None:
                    im,msg,diag,backend,reason,missing=frame
                    if backend!=self.last_backend:
                        logging.info('Capture backend: %s | client=%sx%s',backend,region[3],region[4]);self.last_backend=backend
                        if missing:logging.warning('GDI fallback: %s',missing)
                    capture_info=backend + (' | '+reason if backend=='GDI' and reason else '')
                    if capture_info!=self.last_capture_info:
                        self.last_capture_info=capture_info;self.capture_status.set('Capture: '+capture_info);logging.info('Capture details: %s',capture_info)
                    if diag:self.last_diag=diag
                    if self.win.region()[0]!=region:im=None;msg='Game focus changed'
                if im is None:
                    self.invalidate(msg + (' | '+self.last_diag if 'Waiting for Drive Disc Storage' in msg else ''));self.set_status(msg)
                else:
                    self.last_image=im
                    parts=fingerprint(im);old=self.tracker.generation;ready=self.selection.observe(region,parts)
                    if old!=self.tracker.generation:
                        self.last_result=None;self.hide('Disc fingerprint changed');self.set_status('New selection; waiting for stable image…')
            if self.future and self.future.done():
                gen,job=self.future_generation,self.future;self.future=None
                try:result=job.result()
                except Exception as e:result={'verdict':'UNREADABLE','detail':str(e)}
                if self.active and im is not None and self.tracker.accepts(gen):
                    self.last_result=result;self.selection.remember(result)
                    self.last_diag=str(result);self.set_status('Monitoring at 10 Hz | '+self.capture.backend);self.show(result,region)
                    logging.info('OCR result %s in %.0f ms',result,(time.monotonic()-self.job_start)*1000)
            if self.active and im is not None:
                if ready and self.future is None:
                    cached=self.selection.cached();self.tracker.begin()
                    if cached is not None:
                        self.last_result=cached;self.last_diag=str(cached);self.show(cached,region);self.set_status('Cached verdict | '+self.capture.backend)
                    else:
                        self.future_generation=self.tracker.generation;self.job_start=time.monotonic();self.future=self.pool.submit(read_verdict,im,self.exe,self.index);self.set_status('Reading disc…')
                elif self.last_result is not None and not self.visible:self.show(self.last_result,region)
            if self.active and self.bridge:self.bridge.flush()
        except Exception as e:
            try:self.invalidate('Capture or display error: '+str(e))
            except OSError:logging.exception('Could not clear widget; heartbeat will expire')
            self.set_status(f'Capture or display error: {e}');logging.exception('Capture or display error')
        finally:
            elapsed=time.monotonic()-started
            if self.active and elapsed>.25 and started-self.last_slow_log>=2:
                logging.warning('Slow capture/UI tick: %.0f ms | backend=%s',elapsed*1000,self.capture.backend);self.last_slow_log=started
            if not self.closed:self.root.after(max(1,INTERVAL-int(elapsed*1000)),self.tick)
    def close(self):
        if self.widget_process is not None:self.dialog("showinfo",'Installing widget','Close this window after widget installation finishes.');return
        self.closed=True;self.active=False
        try:self.hide()
        except OSError:logging.exception('Could not clear widget; heartbeat will expire')
        self.overlay.close();self.capture_worker.close();self.ocr_pool.shutdown(wait=False,cancel_futures=True);self.widget_state_pool.shutdown(wait=False,cancel_futures=True);self.pool.shutdown(wait=False,cancel_futures=True);self.root.destroy()
        if sys.platform=='win32':icon_theme.release_window_icons(self.native_icon_handles)
        if self.manager is not None:self.manager.close()

def main():
    win=Windows()
    # Match the shortcut AppUserModelID so Windows uses the application's own taskbar identity.
    try:
        set_app_id=ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        set_app_id.argtypes=[ctypes.c_wchar_p];set_app_id.restype=ctypes.c_long
        hr=set_app_id(WINDOWS_APP_ID)
        if hr<0:logging.warning('Could not set taskbar identity: HRESULT %s',hex(hr & 0xffffffff))
    except (AttributeError,OSError):logging.warning('Could not set taskbar identity',exc_info=True)
    ctk.set_appearance_mode('dark');root=ctk.CTk();App(root,win);root.mainloop()
if __name__=='__main__':main()

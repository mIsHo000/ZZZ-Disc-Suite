"""Smart Auto overlay for Windows; capture only, no game input or process injection."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys
import time
import logging
import os
import subprocess
import webbrowser
from datetime import datetime
from logging.handlers import RotatingFileHandler
from widget_install import bundle_info, start_process, error_summary, NEEDS_TRUST
from suite_storage import ROOT, LOGS, EXPORTS, DIAGNOSTICS, LATEST, STATE, APP, init_dirs
from manager_server import ManagerServer
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from concurrent.futures import ThreadPoolExecutor
from capture_worker import CaptureWorker
from PIL import ImageGrab
from ocr_setup import check_ocr, DOWNLOAD_URL, RELEASE_URL
from suite_storage import atomic_write
from native_overlay import NativeOverlay, render_verdict
from gamebar_bridge import Bridge, discover_path
from overlay_core import SUPPORTED, ScreenGate, Selection, VerdictIndex, fingerprint, normalize, read_verdict, COLORS, exact_key

INTERVAL=100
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

class App:
    def __init__(self,root,win):
        self.root=root;self.win=win;self.manager=None;self.widget_process=None;self.index=None;self.exe=None;self.active=False;self.closed=False
        self.selection=Selection();self.tracker=self.selection.tracker;self.capture=Capture(win);self.gate=ScreenGate();self.capture_worker=CaptureWorker(self.capture,self.gate,win);self.last_image=None;self.last_diag="";self.last_status="";self.pool=ThreadPoolExecutor(max_workers=1);self.future=None;self.last_result=None;self.last_backend=None;self.last_capture_info=None;self.last_slow_log=0;self.bridge_path=None
        root.title('ZZZ Disc Suite — Beta 0.1.5')
        self.source=tk.StringVar(value='No decisions file loaded');self.status=tk.StringVar(value='Load a decisions JSON to begin.');self.last=tk.StringVar(value='No disc read yet.');self.capture_status=tk.StringVar(value='Capture: not initialized')
        # Size the content from Tk's measured layout, not a fixed pixel height.
        # Scroll only within this window if a high-DPI/small screen cannot fit it.
        shell=ttk.Frame(root);shell.pack(fill='both',expand=True)
        canvas=tk.Canvas(shell,highlightthickness=0,borderwidth=0,background=ttk.Style(root).lookup('TFrame','background') or root.cget('background'))
        scrollbar=ttk.Scrollbar(shell,orient='vertical',command=canvas.yview)
        scrollbar.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
        canvas.configure(yscrollcommand=scrollbar.set)
        pad=max(12,round(root.winfo_fpixels('1i')/96*18))
        f=ttk.Frame(canvas,padding=pad);content=canvas.create_window(0,0,window=f,anchor='nw')
        self.wrap_labels=[]
        def wrap_label(**kwargs):
            label=ttk.Label(f,justify='left',**kwargs);self.wrap_labels.append(label);return label
        def resize_content(event):
            canvas.itemconfigure(content,width=event.width)
            for label in self.wrap_labels:label.configure(wraplength=max(80,event.width-2*pad-8))
        canvas.bind('<Configure>',resize_content)
        f.bind('<Configure>',lambda event:canvas.configure(scrollregion=canvas.bbox('all')))
        root.bind('<MouseWheel>',lambda event:canvas.yview_scroll(-int(event.delta/120),'units'),add='+')
        ttk.Label(f,text='ZZZ Disc Suite',font=('Segoe UI',20,'bold')).pack(anchor='w')
        wrap_label(text='BETA 0.1.5  •  Disc Manager 1.2.15  •  Assistant 0.6.4').pack(anchor='w')
        workflow=ttk.Frame(f);workflow.pack(fill='x',pady=8)
        ttk.Button(workflow,text='1. Open Disc Manager',command=self.open_manager).pack(side='left')
        self.latest_button=ttk.Button(workflow,text='2. Load latest decisions',command=self.load_latest);self.latest_button.pack(side='left',padx=6)
        ttk.Button(f,text='Open data folder',command=lambda:os.startfile(str(ROOT))).pack(anchor='w',pady=3)
        self.widget_button=ttk.Button(f,text='Install / update Game Bar widget',command=self.install_widget);self.widget_button.pack(anchor='w',pady=3)
        self.ocr_future=None;self.ocr_pool=ThreadPoolExecutor(max_workers=1)
        self.ocr_config=ROOT/'ocr-path.txt'
        self.ocr_status=tk.StringVar(value='Checking OCR engine…')
        ocrbox=ttk.LabelFrame(f,text='OCR Engine',padding=8);ocrbox.pack(fill='x',pady=6)
        ocr_status_label=ttk.Label(ocrbox,textvariable=self.ocr_status,justify='left');self.wrap_labels.append(ocr_status_label);ocr_status_label.pack(anchor='w')
        self.ocr_details=ttk.Frame(ocrbox);self.ocr_details.pack(fill='x')
        def ocr_label(text):
            label=ttk.Label(self.ocr_details,text=text,justify='left');self.wrap_labels.append(label);label.pack(anchor='w',pady=2)
        ocr_label('OCR reads Drive Disc stats from your screen locally. It is required for Smart Auto, but not for Disc Manager.')
        ocr_label('Recommended tested version: Tesseract 5.5.3 (64-bit). Download and run the installer, keep English language data, then click Check OCR installation.')
        self.ocr_download=ttk.Button(self.ocr_details,text='Download Tesseract 5.5.3 (x64)',command=lambda:webbrowser.open(DOWNLOAD_URL));self.ocr_download.pack(anchor='w',pady=3)
        ttk.Button(self.ocr_details,text='Open release page',command=lambda:webbrowser.open(RELEASE_URL)).pack(anchor='w')
        ocrbar=ttk.Frame(ocrbox);ocrbar.pack(fill='x',pady=3)
        self.ocr_check=ttk.Button(ocrbar,text='Check OCR installation',command=self.ocr_setup);self.ocr_check.pack(side='left')
        self.ocr_browse=ttk.Button(ocrbar,text='Browse tesseract.exe',command=self.ocr_choose);self.ocr_browse.pack(side='left',padx=6)
        ttk.Button(f,text='Copyright / third-party licenses',command=self.open_licenses).pack(anchor='w',pady=3)
        wrap_label(text='SMART AUTO  •  1080p / 1440p / 2160p  •  10 Hz  •  English  •  Inventory (B)\nRead-only. Game Bar: fullscreen / windowed. Native: windowed only.').pack(anchor='w',pady=8)
        self.mode=tk.StringVar(value='Game Bar')
        modebar=ttk.Frame(f);modebar.pack(fill='x',pady=4)
        ttk.Label(modebar,text='Display: ').pack(side='left')
        self.mode_box=ttk.Combobox(modebar,textvariable=self.mode,values=('Game Bar','Native window'),state='readonly',width=19);self.mode_box.pack(side='left')
        wrap_label(text='Pin the widget via Win+G; then return to the game.').pack(anchor='w',pady=(0,4))
        bar=ttk.Frame(f);bar.pack(fill='x',pady=8)
        self.load_button=ttk.Button(bar,text='Browse decisions JSON',command=self.load);self.load_button.pack(side='left')
        self.start_button=ttk.Button(bar,text='3. Start Smart Auto',command=self.start,state='disabled');self.start_button.pack(side='left',padx=8)
        self.stop_button=ttk.Button(bar,text='Stop Smart Auto',command=self.stop,state='disabled');self.stop_button.pack(side='left')
        wrap_label(textvariable=self.source).pack(anchor='w',pady=4)
        ttk.Separator(f).pack(fill='x',pady=8)
        wrap_label(textvariable=self.status).pack(anchor='w',pady=5)
        wrap_label(textvariable=self.capture_status).pack(anchor='w',pady=3)
        wrap_label(textvariable=self.last).pack(anchor='w',pady=5)
        diagbar=ttk.Frame(f);diagbar.pack(fill='x',pady=4)
        ttk.Button(diagbar,text='Save last diagnostic',command=self.save_diag).pack(side='left')
        ttk.Button(diagbar,text='Save flicker report',command=self.save_flicker_report).pack(side='left',padx=8)
        wrap_label(text='Alt+Tab back to this window to stop. No hotkeys or game inputs are sent.').pack(anchor='w',pady=8)
        # Measure button rows and text after Tk has applied the active font/DPI.
        root.update_idletasks()
        scale=root.winfo_fpixels('1i')/96
        rect=wintypes.RECT()
        if win.u.SystemParametersInfoW(0x0030,0,ctypes.byref(rect),0):
            available_w=rect.right-rect.left;available_h=rect.bottom-rect.top
        else:available_w=root.winfo_screenwidth();available_h=root.winfo_screenheight()
        chrome=max(40,round(56*scale));scroll_w=scrollbar.winfo_reqwidth()
        min_w=max(row.winfo_reqwidth() for row in (workflow,modebar,bar,diagbar,ocrbar))+2*pad+scroll_w+8
        width=min(max(min_w,round(690*scale)),max(200,available_w-chrome))
        for label in self.wrap_labels:label.configure(wraplength=max(80,width-scroll_w-2*pad-8))
        canvas.itemconfigure(content,width=width-scroll_w)
        root.update_idletasks()
        height=min(f.winfo_reqheight()+8,max(160,available_h-chrome))
        root.geometry(f'{width}x{height}')
        root.minsize(min(min_w,width),min(height,round(420*scale)))
        self.overlay=NativeOverlay();self.visible=False;self.bridge=None
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(INTERVAL,self.tick);root.after(50,self.ocr_setup)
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
        self.ocr_status.set('Checking OCR engine…')
        self.ocr_future=self.ocr_pool.submit(check_ocr,explicit)
        self.root.after(100,self.ocr_poll)
    def ocr_poll(self):
        if self.closed:return
        if not self.ocr_future.done():self.root.after(100,self.ocr_poll);return
        job=self.ocr_future;self.ocr_future=None
        self.ocr_check.config(state='normal');self.ocr_browse.config(state='normal')
        try:exe,version=job.result()
        except Exception as e:
            self.exe=None;self.ocr_status.set('OCR unavailable — install or select Tesseract with English data.')
            self.ocr_details.pack(fill='x',before=self.ocr_check.master)
            logging.warning('OCR check failed: %s',e)
            self.status.set('OCR unavailable: '+str(e));return
        self.exe=exe;self.selection.cache.clear()
        try:atomic_write(self.ocr_config,exe.encode('utf-8'))
        except OSError:logging.exception('Could not save OCR path')
        self.ocr_status.set('OCR ready — Tesseract '+version+' | English data detected')
        self.ocr_details.pack_forget()
        if self.index:self.start_button.config(state='normal');self.status.set('Ready. Start, then switch to game inventory.')
        else:self.status.set('Load a decisions JSON to begin.')
    def load(self):
        p=filedialog.askopenfilename(parent=self.root,initialdir=str(EXPORTS),filetypes=[('JSON files','*.json')]);
        if p:self.load_path(p)
    def load_latest(self):
        if not LATEST.exists():self.dialog("showinfo",'No decisions yet','Open Disc Manager, import your inventory, run analysis and export decisions first.');return
        if STATE.exists() and STATE.stat().st_mtime> LATEST.stat().st_mtime:
            if not self.dialog("askyesno",'Project changed after export','The project was saved after the last export. If the inventory or analysis settings changed, run analysis and export again. Load the older file anyway?',parent=self.root):return
        self.load_path(LATEST)
    def load_path(self,p):
        if self.active:return
        try:
            index=VerdictIndex(json.loads(Path(p).read_text(encoding='utf-8-sig')))
        except Exception as e:self.dialog("showerror",'Cannot load',str(e));return
        self.index=index;self.selection.cache.clear();self.source.set(f'{Path(p).name} | {sum(map(len,index.rows.values()))} discs | {datetime.fromtimestamp(Path(p).stat().st_mtime):%Y-%m-%d %H:%M}');self.start_button.config(state='normal' if self.exe else 'disabled');self.status.set('Ready. Start, then switch to game inventory.' if self.exe else 'Decisions loaded. Complete OCR setup to start Smart Auto.')
    def open_manager(self):
        try:
            if self.manager is None:self.manager=ManagerServer()
            webbrowser.open(self.manager.url)
        except Exception as e:self.dialog("showerror",'Disc Manager',str(e))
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
            self.dialog("showinfo",'Widget installed','Press Win+G, open ZZZ Disc Assistant (Beta) and pin it. If an older development widget is present, unpin the old one and use the beta widget. Then start Smart Auto.')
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
        self.mode_box.config(state='disabled')
        self.capture_worker.new_session();self.latest_button.config(state='disabled');self.active=True;self.selection.observe(None,None);self.last_result=None;self.load_button.config(state='disabled');self.start_button.config(state='disabled');self.stop_button.config(state='normal');self.status.set('Switch to game inventory (B)…')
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
        if self.last_image is None:self.dialog("showinfo",'Diagnostic','No inventory frame captured yet.');return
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
        self.ocr_check.config(state='normal');self.ocr_browse.config(state='normal')
        try:self.invalidate('Stopped')
        except OSError:logging.exception('Could not clear widget; heartbeat will expire')
        self.latest_button.config(state='normal');self.bridge=None;self.capture_worker.new_session();self.mode_box.config(state='readonly');self.load_button.config(state='normal');self.start_button.config(state='normal');self.stop_button.config(state='disabled');self.set_status('Stopped.')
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
        self.overlay.close();self.capture_worker.close();self.ocr_pool.shutdown(wait=False,cancel_futures=True);self.pool.shutdown(wait=False,cancel_futures=True);self.root.destroy()
        if self.manager is not None:self.manager.close()

def main():
    win=Windows();root=tk.Tk();App(root,win);root.mainloop()
if __name__=='__main__':main()

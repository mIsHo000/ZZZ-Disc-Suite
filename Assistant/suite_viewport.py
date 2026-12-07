"""One native canvas/scrollbar pair; no CTk scrollbar's absolute thumb mapping."""
import math
import tkinter as tk
from tkinter import ttk

def fit_height(content_pixels, scaling, available_pixels, reserve=70):
    """Return a logical client height, leaving room for native window chrome."""
    limit=max(1,math.floor(available_pixels/scaling)-reserve)
    return min(limit,max(min(420,limit),math.ceil(content_pixels/scaling)+2))

class WindowAutoFit:
    """Fit only at startup after mapping and wrapping. Later overflow scrolls."""
    def __init__(self,root,viewport,resize):
        self.root=root;self.viewport=viewport;self.resize=resize
        self.pending=None;self.initial=True
        self.startup_passes=0
        viewport.on_layout=self.request
        tk.Misc.bind(root,'<Map>',self._mapped,add='+')
        self.request()
    def _mapped(self,event):
        if event.widget is self.root:self.request()
    def request(self):
        if self.initial and self.pending is None:self.pending=self.root.after(100,self._run)
    def _run(self):
        self.pending=None
        if not self.initial:return
        # A first idle callback can run before the toplevel is mapped. The Map
        # binding will schedule another measurement, rather than losing startup fit.
        if not self.root.winfo_ismapped():return
        if self.root.state()!='normal':return
        self.root.update_idletasks()
        v=self.viewport;h=v.content_height();visible=v.canvas.winfo_height();width=v.canvas.winfo_width()
        if visible<=1 or width<=1:self.request();return
        if self.initial:
            # Recheck after the actual geometry and CTk wrap/DPI callbacks settle.
            self.resize(h,False);self.startup_passes+=1
            if self.startup_passes<3:self.request()
            else:self.initial=False
            return


class Viewport:
    def __init__(self, parent, root, palette):
        self.root=root
        self.canvas=tk.Canvas(parent,highlightthickness=0,bd=0,background=palette['bg'],yscrollincrement=1)
        self.style=ttk.Style(root)
        # The Suite uses no other ttk controls. Clam honors palette colors on Windows.
        self.style.theme_use('clam')
        # Private style for the canvas thumb and track.
        self.style_name='SuiteViewport.Vertical.TScrollbar'
        self.style.layout(self.style_name,[('Vertical.Scrollbar.trough',{'sticky':'ns','children':[('Vertical.Scrollbar.thumb',{'expand':'1','sticky':'nswe'})]})])
        self.bar=ttk.Scrollbar(parent,orient='vertical',command=self.canvas.yview,style=self.style_name)
        self.canvas.configure(yscrollcommand=self.bar.set)
        parent.grid_columnconfigure(0,weight=1);parent.grid_rowconfigure(0,weight=1)
        self.canvas.grid(row=0,column=0,sticky='nsew')
        # Overlay the thumb in the Suite's existing right page margin (16 logical px).
        # The content width never changes when the bar appears/disappears, so wrapping
        # cannot cause scrollbar oscillation or change the fit decision.
        self.bar_visible=False
        self.on_layout=None;self.last_layout=None
        self.window=None;self.content=None;self.wheel_remainder=0.0;self.sync_pending=False
        self.recolor(palette)
        self.canvas.bind('<Configure>',self._resize,add='+')
        root.bind('<MouseWheel>',self._wheel,add='+')
        root.bind('<Button-4>',self._wheel,add='+');root.bind('<Button-5>',self._wheel,add='+')
        # A canvas window scrolled out of view may not get its own Configure event
        # when a hidden/shorter page changes its requested height. Observe descendant
        # geometry events as well and coalesce the recalculation after layout.
        for sequence in ('<Configure>','<Map>','<Unmap>'):
            tk.Misc.bind(root,sequence,self._content_event,add='+')
    def attach(self,content):
        self.content=content;self.window=self.canvas.create_window(0,0,anchor='nw',window=content)
        # CTkFrame's bind targets its internal canvas; bind the actual Tk frame instead.
        tk.Misc.bind(content,'<Configure>',self._sync,add='+')
        self._resize()
    def _content_event(self,event):
        if self.content is None:return
        path=str(event.widget);prefix=str(self.content)
        if path!=prefix and not path.startswith(prefix+'.'):return
        if not self.sync_pending:
            self.sync_pending=True;self.root.after_idle(self._deferred_sync)
    def _deferred_sync(self):
        self.sync_pending=False;self._sync()
    def recolor(self,palette):
        self.canvas.configure(background=palette['bg'])
        width=max(12,round(11*getattr(self.root,'_get_window_scaling',lambda:1.0)()))
        self.style.configure(self.style_name,background=palette['card_border'],troughcolor=palette['bg'],bordercolor=palette['bg'],lightcolor=palette['card_border'],darkcolor=palette['card_border'],width=width,arrowsize=width,relief='flat')
        self.style.map(self.style_name,background=[('pressed',palette['muted']),('active',palette['border'])])
    def _resize(self,event=None):
        if self.window is None:return
        self.canvas.itemconfigure(self.window,width=max(1,self.canvas.winfo_width()))
        self._sync()
    def _sync(self,event=None):
        if self.content is None:return
        h=self.content_height()
        visible_height=max(1,self.canvas.winfo_height())
        self.canvas.configure(scrollregion=(0,0,max(1,self.canvas.winfo_width()),max(h,visible_height)))
        overflow=h>visible_height
        if overflow and not self.bar_visible:
            self.bar.place(relx=1.0,x=-2,y=4,anchor='ne',relheight=1.0,height=-8)
            self.bar.lift()
        elif not overflow:
            if self.bar_visible:self.bar.place_forget()
            self.canvas.yview_moveto(0)
            self.wheel_remainder=0.0
        self.bar_visible=overflow
        layout=(h,visible_height,max(1,self.canvas.winfo_width()))
        if layout!=self.last_layout:
            self.last_layout=layout
            if self.on_layout:self.on_layout()
    def content_height(self):
        return max(1,self.content.winfo_reqheight()) if self.content is not None else 1
    def position(self):return self.canvas.yview()[0]
    def restore(self,fraction=0.0):
        self.root.update_idletasks();self._sync();self.canvas.yview_moveto(fraction)
    def _wheel(self,event):
        # Only the main viewport, not a file dialog or native overlay.
        widget=event.widget
        if not str(widget).startswith(str(self.canvas.master)+'.'):return
        if self.canvas.yview()==(0.0,1.0):return 'break'
        scale=getattr(self.root,'_get_window_scaling',lambda:1.0)()
        delta=(120 if getattr(event,'num',None)==4 else -120 if getattr(event,'num',None)==5 else getattr(event,'delta',0))
        self.wheel_remainder+=-delta/120*72*scale
        pixels=int(self.wheel_remainder);self.wheel_remainder-=pixels
        if pixels:self.canvas.yview_scroll(pixels,'units')
        return 'break'

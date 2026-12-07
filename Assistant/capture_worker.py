"""One in-flight capture, with session/focus invalidation. No Tk calls off its owner thread."""
from concurrent.futures import ThreadPoolExecutor
import time
import sys
import ctypes
from overlay_core import normalize

class CaptureWorker:
    def __init__(self, capture, gate, win, clock=time.monotonic):
        self.capture=capture; self.gate=gate; self.win=win; self.clock=clock
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='disc-capture')
        self.future=None; self.generation=0; self.region=None; self.last_frame=None
        self.changed=True; self.expired=True; self.closed=False; self.com_initialized=False; self.reset_pending=False
    def new_session(self):
        self.generation+=1; self.region=None; self.last_frame=None
        self.changed=True; self.expired=True
        # All camera access, including release, is serialized on the same thread.
        self.future=self.pool.submit(self._reset)
    def _reset(self):
        self.capture.reset(); return None
    def _read(self,region,generation):
        # Initialize COM on the camera-owning Windows thread, not Tk.
        if sys.platform=='win32' and not self.com_initialized:
            hr=ctypes.windll.ole32.CoInitializeEx(None,2)
            if hr in (0,1):self.com_initialized=True
            elif hr!=-2147417850:raise OSError(f'CoInitializeEx failed: {hr:#x}')
        if self.win.region()[0]!=region:return generation,region,None,self.clock()
        im=normalize(self.capture.grab(region));captured=self.clock()
        if self.win.region()[0]!=region:return generation,region,None,self.clock()
        im.info.pop("equipment_offset",None)
        scores=self.gate.scores(im)
        backend=self.capture.backend
        msg='Game detected';diag=''
        if not self.gate.full_match(scores):
            offset=self.gate.equipment_profile(im)
            if offset is not None:
                im.info['equipment_offset']=offset;msg='Agent Equipment detected'
            else:
                diag=f'Inventory gate scores: {scores}; Agent Equipment not confirmed; backend: {backend}'
                im=None;msg='Waiting for Drive Disc Storage (B) or Agent Equipment. Capture: '+backend
        return generation,region,(im,msg,diag,backend,self.capture.fallback_reason,self.capture.dxgi_missing),captured
    def poll(self,region):
        if self.closed:return None
        self.changed=region!=self.region
        if self.changed:
            self.region=region;self.generation+=1;self.last_frame=None
            if region is None:self.reset_pending=True
        result=None
        if self.future is not None and self.future.done():
            job=self.future;self.future=None
            value=job.result()
            if value is not None and value[:2]==(self.generation,region):
                if self.clock()-value[3]<=.35:
                    result=value[2]
                    if result is not None:self.last_frame=value[3]
        self.expired=self.last_frame is None or self.clock()-self.last_frame>.35
        if self.future is None:
            if self.reset_pending:
                self.future=self.pool.submit(self._reset);self.reset_pending=False
            elif region is not None:self.future=self.pool.submit(self._read,region,self.generation)
        return result
    def _release(self):
        try:self._reset()
        finally:
            if self.com_initialized:
                ctypes.windll.ole32.CoUninitialize();self.com_initialized=False
    def close(self):
        if self.closed:return
        self.closed=True
        self.pool.submit(self._release)
        self.pool.shutdown(wait=False)

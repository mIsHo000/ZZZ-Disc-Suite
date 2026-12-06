"""Local-only verdict mailbox. No game handles, sockets or elevated privileges."""
import json
import logging
import os
import subprocess
import tempfile
import time
from pathlib import Path

PACKAGE_NAME = 'ZZZDiscAssistant.GameBarBeta'
FILENAME = 'disc-verdict-v1.json'
HEARTBEAT = .25
RETRY_DELAYS = (0, .005, .010)
LOG = logging.getLogger(__name__)
VALID = {'GOD','GREAT','GOOD','DISCARD','MISMATCH','UNCLASSIFIED','NO MATCH','UNREADABLE','AMBIGUOUS'}


def discover_path():
    if os.name != 'nt':
        raise RuntimeError('Game Bar requires Windows.')
    command = "(Get-AppxPackage -Name '" + PACKAGE_NAME + "').PackageFamilyName"
    result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command], capture_output=True, text=True, timeout=10, creationflags=0x08000000)
    names = {s.strip() for s in result.stdout.splitlines() if s.strip().startswith(PACKAGE_NAME+'_')}
    if result.returncode or len(names) != 1:
        raise RuntimeError('Install the Game Bar widget using the Disc Suite main window first.')
    folder = Path(os.environ['LOCALAPPDATA'])/'Packages'/names.pop()/'LocalState'
    if not folder.is_dir():
        raise RuntimeError('Open the installed widget in Game Bar once, then try again.')
    return folder/FILENAME


def encode(result, now_ms):
    record = {'version':1, 'timestamp_ms':int(now_ms), 'visible':False}
    if result is not None:
        verdict = result.get('verdict')
        if verdict not in VALID:
            raise ValueError('Unknown verdict')
        points, maximum = result.get('points'), result.get('max_points')
        identity = ' · '.join(str(x) for x in (result.get('identity') or '', f'T1 {points}' if points is not None else '', f'Max T1 {maximum}' if maximum is not None and maximum != points else '') if x)
        detail = ' · '.join(str(x) for x in (result.get('detail') or '', result.get('reason') or '') if x)
        record.update(visible=True, verdict=verdict, identity=identity[:512], detail=detail[:1024])
    return json.dumps(record,ensure_ascii=False,separators=(',',':'))


class Bridge:
    def __init__(self,path,clock=time.time,monotonic=time.monotonic):
        self.path=Path(path);self.clock=clock;self.monotonic=monotonic
        self.result=None;self.last_write=float('-inf');self.dirty=True
        self.last_error=None;self.published_visible=None
    def set(self,result):
        if result != self.result:
            self.result=None if result is None else dict(result)
            self.dirty=True
        self.flush()
    def flush(self, force=False):
        now=self.monotonic()
        if not (force or self.dirty or now-self.last_write >= HEARTBEAT):return True
        # A concurrent reader or scanner may briefly block a Windows rename.
        # Do not let a mailbox error invalidate the OCR selection. Retain the
        # latest desired state, retry briefly, then retry on the next tick.
        error=None
        for delay in RETRY_DELAYS:
            if delay:time.sleep(delay)
            temp=None
            try:
                with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=self.path.parent,prefix='.disc-verdict-',suffix='.tmp',delete=False) as f:
                    temp=Path(f.name);f.write(encode(self.result,self.clock()*1000))
                os.replace(temp,self.path)
                self.last_write=self.monotonic();self.dirty=False
                if self.last_error is not None:LOG.info('Game Bar mailbox recovered')
                self.last_error=None
                visible=self.result is not None
                if visible!=self.published_visible:
                    LOG.info('Game Bar published %s', 'visible' if visible else 'hidden')
                    self.published_visible=visible
                return True
            except OSError as exc:
                error=exc
            finally:
                if temp is not None:
                    try:temp.unlink(missing_ok=True)
                    except OSError:pass
        self.dirty=True
        if str(error)!=self.last_error:
            self.last_error=str(error);LOG.warning('Game Bar mailbox write deferred: %s',error)
        return False
    def clear(self):
        self.result=None;self.dirty=True;return self.flush()

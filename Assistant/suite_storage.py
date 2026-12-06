"""Per-user data locations and atomic, allowlisted writes."""
import os, sys, tempfile
from pathlib import Path

ROOT = Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local'/'share') / 'ZZZDiscSuite' / 'Data'
IMPORTS = ROOT/'Imports'
PROJECTS = ROOT/'Projects'
EXPORTS = ROOT/'Exports'
LOGS = ROOT/'Logs'
DIAGNOSTICS = ROOT/'Diagnostics'
STATE = PROJECTS/'autosave.json'
LATEST = EXPORTS/'zzz_disc_decisions.json'
ASSETS = Path(__file__).resolve().parent
APP = Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else ASSETS

def init_dirs():
    for p in (IMPORTS, PROJECTS, EXPORTS, LOGS, DIAGNOSTICS): p.mkdir(parents=True, exist_ok=True)

def atomic_write(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.saving-', delete=False) as f:
            tmp = Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

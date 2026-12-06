"""ZZZ Disc Assistant 0.1.0: read-only screenshot recognition and JSON lookup."""
import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from PIL import Image, ImageGrab, ImageOps

SIZE = (1600, 900)
# Coordinates are relative to the game client, excluding the Windows frame.
BOXES = [(1180,226,1373,280),(1218,332,1348,367),
         (1189,406,1518,440),(1189,472,1518,507),
         (1189,515,1518,550),(1189,558,1518,593),
         (1189,600,1518,636),(1238,847,1563,883)]
SETS = '''AstralVoice BranchBladeSong WoodpeckerElectro MoonlightLullaby ShadowHarmony PhaethonsMelody FangedMetal YunkuiTales WhiteWaterBallad WutheringSalon HormonePunk PufferElectro SwingJazz ShiningAria FreedomBlues InfernoMetal DawnsBloom KingOfTheSummit ChaosJazz TheSkyAblaze MonumentOfTheStar FeatheredFate BloodwingNocturne SoulRock ShockstarDisco ProtoPunk BunnyInWonderland PolarMetal ThunderMetal ChaosMetal ThornedRose NotesFromTheChained'''.split()

def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())

SET_NAMES = {norm(x):x for x in SETS}
SET_NAMES['chaoticmetal'] = 'ChaosMetal'
STATS = {'hp':'hp','atk':'atk','def':'def','pen':'pen','critrate':'crit_',
         'critdmg':'crit_dmg_','anomalyproficiency':'anomProf','penratio':'pen_',
         'anomalymastery':'anomMas_','impact':'impact_','energyregen':'enerRegen_',
         'physicaldmg':'physical_dmg_','firedmg':'fire_dmg_','icedmg':'ice_dmg_',
         'electricdmg':'electric_dmg_','etherdmg':'ether_dmg_','winddmg':'wind_dmg_'}
# The game displays the suffix ‘DMG Bonus’ for elemental main stats.
STATS.update({element+'dmgbonus':element+'_dmg_' for element in ('physical','fire','ice','electric','ether','wind')})
ROLLS = {'hp':112,'hp_':3,'atk':19,'atk_':3,'def':15,'def_':4.8,
         'pen':9,'crit_':2.4,'crit_dmg_':4.8,'anomProf':9}

def client_image(im):
    if im.size == SIZE:
        return im.convert('RGB')
    # Only the exact supplied screenshot format is supported automatically.
    if im.size == (1604,947):
        return im.crop((2,45,1602,945)).convert('RGB')
    raise ValueError(f'Unsupported image size {im.size}; expected 1600x900 client or 1604x947 reference window.')

def find_tesseract(explicit=None):
    paths = [explicit,os.environ.get('TESSERACT_CMD'),shutil.which('tesseract'),
             str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tesseract-OCR'/'tesseract.exe'),
             str(Path(os.environ.get('LOCALAPPDATA',''))/'Programs'/'Tesseract-OCR'/'tesseract.exe'),
             r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe']
    for p in paths:
        if p and Path(p).is_file():
            exe=Path(p).resolve();data=exe.parent/'tessdata'
            if (data/'eng.traineddata').is_file():
                os.environ['TESSDATA_PREFIX']=str(data)
                return str(exe)
            if os.environ.get('TESSDATA_PREFIX') and (Path(os.environ['TESSDATA_PREFIX'])/'eng.traineddata').is_file():return str(exe)
    raise RuntimeError('Tesseract OCR with English data not found. Use the OCR Engine panel or set TESSERACT_CMD and TESSDATA_PREFIX.')

def ocr(im, exe):
    canvas = Image.new('L',(329,sum(y2-y1+8 for x1,y1,x2,y2 in BOXES)),255)
    y=0
    for box in BOXES:
        crop=ImageOps.invert(ImageOps.grayscale(im.crop(box)))
        canvas.paste(crop,(0,y)); y+=crop.height+8
    canvas=canvas.resize((987,canvas.height*3))
    import io
    buf=io.BytesIO(); canvas.save(buf,format='PNG')
    env=dict(os.environ,OMP_THREAD_LIMIT="1")
    proc=subprocess.run([exe,'stdin','stdout','-l','eng','--psm','6'],input=buf.getvalue(),capture_output=True,timeout=8,env=env,creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0))
    if proc.returncode: raise RuntimeError(proc.stderr.decode(errors='replace'))
    return proc.stdout.decode('utf-8',errors='strict')

def stat(line, sub=False):
    m=re.fullmatch(r'([A-Za-z ]+?)(?:\s*\+([0-5]))?\s+([0-9][0-9,]*(?:\.[0-9]+)?)(%)?',line.strip())
    if not m: raise ValueError('Unrecognized stat row: '+line)
    label,plus,value,pct=m.groups(); key=STATS.get(norm(label))
    if not key: raise ValueError('Unknown stat: '+label)
    if key in ('hp','atk','def') and pct: key+='_' 
    if bool(pct)!=key.endswith('_'): raise ValueError('Stat unit mismatch: '+line)
    number=Decimal(value.replace(',','')); upgrades=int(plus or 0)+1
    if not sub:
        if plus is not None: raise ValueError('Unexpected main stat upgrade marker')
        return key
    if key not in ROLLS or number!=Decimal(str(ROLLS[key]))*upgrades:
        raise ValueError('Substat value / roll count mismatch: '+line)
    return {'key':key,'upgrades':upgrades}

def parse_text(text):
    lines=[x.strip() for x in text.splitlines() if x.strip()]
    lv=next((i for i,x in enumerate(lines) if re.fullmatch(r'L[vVyY]\.\s*\d{1,2}/15',x)),None)
    if lv is None: raise ValueError('No supported S-rank level (Lv. NN/15)')
    title=' '.join(lines[:lv]); m=re.fullmatch(r'(.+?)\s*\[([1-6])\]',title)
    if not m: raise ValueError('Unknown set title / slot: '+title)
    name,slot=m.groups(); setkey=SET_NAMES.get(norm(name))
    if not setkey: raise ValueError('Unknown set: '+name)
    level=int(re.search(r'(\d{1,2})/15',lines[lv]).group(1))
    if not 0<=level<=15: raise ValueError('Invalid level')
    state=re.fullmatch(r'R\s+(Remove Discard|Discard)\s+T\s+(Unlock|Lock)',lines[-1],re.I)
    if not state: raise ValueError('Unknown game shortcut state')
    main=stat(lines[lv+1]); sublines=lines[lv+2:-1]
    if sublines and norm(sublines[-1])=='seteffect': sublines.pop()
    subs=[stat(x,True) for x in sublines]
    keys=[x['key'] for x in subs]
    start=sum(x['upgrades'] for x in subs)-level//3
    if start not in (3,4) or len(subs)!=min(4,start+level//3) or len(set(keys))!=len(keys) or main in keys:
        raise ValueError('Inconsistent substat count, rolls or level')
    if slot in '123' and main!={'1':'hp','2':'atk','3':'def'}[slot]: raise ValueError('Invalid main stat for slot')
    return dict(setKey=setkey,slotKey=slot,rarity='S',level=level,mainStatKey=main,substats=subs,
                lock=state[2].lower()=='unlock',trash=state[1].lower()=='remove discard')

def fraction(im,box,predicate):
    crop=im.crop(box); pixels=list(crop.get_flattened_data() if hasattr(crop,'get_flattened_data') else crop.getdata()); return sum(predicate(*p) for p in pixels)/len(pixels)

def recognize(im, exe):
    im=client_image(im); text=ocr(im,exe); d=parse_text(text)
    gold=fraction(im,(1183,335,1214,365),lambda r,g,b: r>130 and g>80 and r-b>55 and g-b>35)
    if gold<.15: raise ValueError('S-rank gold icon not confirmed')
    # Independent secondary signals, calibrated on four examples only.
    bright=lambda r,g,b:max(r,g,b)>105
    for key,box in [('lock',(1256,675,1292,715)),('trash',(1188,675,1224,715))]:
        f=fraction(im,box,bright)
        visual=False if f<.35 else True if f>.45 else None
        if visual is None or visual!=d[key]: raise ValueError(f'{key} icon / shortcut disagreement ({f:.2f})')
    a=fraction(im,(1216,286,1246,317),bright)
    d['equipped_hint']=False if a<.03 else True if a>.15 else None
    return d,text

def signature(d):
    return (d['setKey'],str(d['slotKey']),d['rarity'],int(d['level']),d['mainStatKey'],tuple(sorted((s['key'],int(s['upgrades'])) for s in d['substats'])))

class Index:
    def __init__(self,data):
        self.decisions=data.get('format')=='ZZZ-DISC-DECISIONS'
        if self.decisions and data.get('version')!=2: raise ValueError('Unsupported decisions version')
        if not isinstance(data.get('discs'),list): raise ValueError('Missing discs array')
        self.rows=defaultdict(list)
        for row in data['discs']:
            disc=row['disc'] if self.decisions else row
            self.rows[signature(disc)].append((disc,row))
    def lookup(self,d):
        allrows=self.rows.get(signature(d),[])
        if not allrows: return {'status':'NO_MATCH','recommendation':None}
        matches=[(a,b) for a,b in allrows if a.get('lock')==d['lock'] and a.get('trash')==d['trash'] and (d['equipped_hint'] is None or bool(a.get('location'))==d['equipped_hint'])]
        if not matches: return {'status':'STATE_CHANGED','signature_matches':len(allrows),'recommendation':None}
        if not self.decisions: return {'status':'MATCH_INVENTORY_ONLY','signature_matches':len(allrows),'state_matches':len(matches),'recommendation':None}
        # Do not resolve conflicting manual overrides by source order.
        actions={b.get('action') for a,b in matches}; classes={b.get('classification') for a,b in matches}
        if len(actions)!=1 or len(classes)!=1: return {'status':'AMBIGUOUS','state_matches':len(matches),'recommendation':None}
        action=next(iter(actions)); cls=next(iter(classes))
        if action not in ('NONE','LOCK','MARK_TRASH','REVIEW'): return {'status':'UNKNOWN_ACTION','recommendation':None}
        if action=='MARK_TRASH' and (d['equipped_hint'] is not False or d['lock'] or d['trash'] or any(a.get('location') for a,b in matches)):
            action='REVIEW'
        if action=='LOCK' and (d['lock'] or d['trash']): action='REVIEW'
        return {'status':'MATCH','signature_matches':len(allrows),'state_matches':len(matches),'classification':cls,'recommendation':action}

def capture(delay):
    if sys.platform!='win32': raise RuntimeError('Live capture is Windows only')
    from ctypes import wintypes
    u=ctypes.windll.user32
    try: u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError: u.SetProcessDPIAware()
    print(f'Switch to the Drive Disc Storage screen (B) within {delay} seconds.',file=sys.stderr,flush=True)
    time.sleep(delay)
    u.GetForegroundWindow.restype=wintypes.HWND
    u.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    u.GetClientRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    u.ClientToScreen.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.POINT)]
    hwnd=u.GetForegroundWindow(); title=ctypes.create_unicode_buffer(256);u.GetWindowTextW(hwnd,title,256)
    if title.value!='ZenlessZoneZero': raise RuntimeError('Foreground window is not ZenlessZoneZero')
    rect=wintypes.RECT(); pt=wintypes.POINT(0,0)
    if not u.GetClientRect(hwnd,ctypes.byref(rect)) or not u.ClientToScreen(hwnd,ctypes.byref(pt)): raise RuntimeError('Cannot locate game client')
    if (rect.right,rect.bottom)!=SIZE: raise RuntimeError(f'Game client must be 1600x900; got {rect.right}x{rect.bottom}')
    return ImageGrab.grab(bbox=(pt.x,pt.y,pt.x+1600,pt.y+900),all_screens=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('images',nargs='*'); ap.add_argument('--capture',action='store_true'); ap.add_argument('--delay',type=int,default=5);ap.add_argument('--json',type=Path);ap.add_argument('--tesseract');ap.add_argument('--debug',action='store_true');args=ap.parse_args()
    if not args.images and not args.capture: ap.error('Supply screenshots or --capture')
    exe=find_tesseract(args.tesseract); index=Index(json.loads(args.json.read_text(encoding='utf-8-sig'))) if args.json else None
    failed=False
    for name in args.images+(['LIVE'] if args.capture else []):
        try:
            im=capture(args.delay) if name=='LIVE' else Image.open(name)
            d,text=recognize(im,exe); result={'input':name,'disc':d,'lookup':index.lookup(d) if index else None}
            if args.debug: result['ocr']=text
        except Exception as e: failed=True; result={'input':name,'status':'UNREADABLE','error':str(e)}
        print(json.dumps(result,ensure_ascii=False,indent=2))
    return int(failed)

if __name__=='__main__': sys.exit(main())

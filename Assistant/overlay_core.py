"""Read-only overlay: normalized capture, strict identity, cached verdicts."""
from PIL import Image, ImageOps, ImageChops, ImageFilter
from pathlib import Path
from collections import OrderedDict
import hashlib, io, os, subprocess, sys, re
from disc_assistant import BOXES, Index, signature, parse_text, client_image, fraction, norm, ROLLS, STATS, SET_NAMES
from decimal import Decimal
import equipment_profile as equipment

FULL_SIZE=(1920,1080)
SUPPORTED=((1600,900),(1920,1080),(2560,1440),(3840,2160))
ANCHORS=((1190,378,1295,400),(1190,447,1295,467),(1382,682,1464,708))  # Main Stat, Sub-Stats, View; fixed right panel only
CLASSES={'KEEP':'GOOD','LOCK':'GREAT','GOOD':'GOOD','GREAT':'GREAT','GOD':'GOD','DISCARD':'DISCARD','MISMATCH':'MISMATCH','UNCLASSIFIED':'UNCLASSIFIED'}
COLORS={'GOOD':'#8eb9fa','GREAT':'#b9e86d','GOD':'#d49aff','DISCARD':'#ff9a9a','MISMATCH':'#ffb35c','UNCLASSIFIED':'#a1aab8'}
IDENTITY_BOXES=((1180,226,1412,280),)+tuple(BOXES[1:-1])

def normalize(im):
    if im.size in SUPPORTED:return im.convert('RGB').resize((1600,900),Image.Resampling.BILINEAR) if im.size!=(1600,900) else im.convert('RGB')
    return client_image(im)

def mask_image(im,box,threshold=125):
    return ImageOps.grayscale(im.crop(box)).point([0]*threshold+[255]*(256-threshold))

def similarity(a,b):
    union=ImageChops.lighter(a,b).histogram()[255]
    return ImageChops.darker(a,b).histogram()[255]/union if union else 0

class ScreenGate:
    def __init__(self):
        with Image.open(Path(__file__).with_name('anchors.png')) as a:
            self.templates=[];y=0
            for x1,y1,x2,y2 in ANCHORS:
                h=y2-y1;w=x2-x1
                self.templates.append(mask_image(a,(0,y,w,y+h),100));y+=h
        self.equipment=equipment.EquipmentGate()
    def equipment_profile(self,im):
        return self.equipment.detect(im)
    def scores(self,im):
        return [similarity(t,mask_image(im,b,100)) for t,b in zip(self.templates,ANCHORS)]
    def matches(self,im):
        # The three static labels are inside the details panel, not the scrollable
        # grid or the top/bottom bands where a pinned widget normally sits.
        return self.full_match(self.scores(im))
    @staticmethod
    def full_match(scores):
        return len(scores)==3 and min(scores)>=.45 and sum(scores)/3>=.57

def title_crop(im):
    crop=ImageOps.grayscale(im.crop(IDENTITY_BOXES[0]))
    # Full first title line; retain the complete slot marker on long second lines.
    # The artwork starts to the right of this boundary in the reference layout.
    crop.paste(0,(210,25,crop.width,crop.height))
    return crop.point([0]*185+[255]*71)

def fingerprint(im):
    if "equipment_offset" in im.info:
        return (Image.new("L",(1,1),255),)+equipment.crops(im,im.info["equipment_offset"],True)
    return (title_crop(im),)+tuple(mask_image(im,b,145) for b in IDENTITY_BOXES[1:])

def exact_key(parts):
    h=hashlib.sha256()
    for p in parts:h.update(p.tobytes())
    return h.digest()

def same_selection(a,b):
    if a is None or b is None:return a is b
    if len(a)!=len(b) or any(x.size!=y.size for x,y in zip(a,b)):return False
    # Compare each row to the stable reference, not the previous frame. Only tiny
    # pixel differences are allowed; never ignore an entire stat/number change.
    for x,y in zip(a,b):
        diff=ImageChops.difference(x,y).histogram()[255]
        if diff<=2:continue
        # Permit antialiasing/brightness changes only near existing glyph edges.
        # Compare small tiles too, so a change of one number cannot be hidden
        # by a long line of otherwise unchanged text.
        if diff>max(6,ImageChops.lighter(x,y).histogram()[255]*.10):return False
        unmatched=ImageChops.lighter(ImageChops.subtract(x,y.filter(ImageFilter.MaxFilter(3))),
                                     ImageChops.subtract(y,x.filter(ImageFilter.MaxFilter(3))))
        if unmatched.histogram()[255]>1:return False
        for l in range(0,x.width,24):
            b=(l,0,min(l+24,x.width),x.height)
            xx,yy=x.crop(b),y.crop(b)
            n=ImageChops.difference(xx,yy).histogram()[255]
            if n>max(4,ImageChops.lighter(xx,yy).histogram()[255]*.18):return False
    return True

class VerdictIndex(Index):
    def __init__(self,data):
        super().__init__(data)
        if not self.decisions:raise ValueError('Load Export decisions JSON from Disc Manager, not the Hollow Archive inventory.')
    def verdict(self,d):
        rows=self.rows.get(signature(d),[])
        if not rows:return {'verdict':'NO MATCH','detail':'Disc not present in analysis'}
        classes={CLASSES.get(row.get('classification')) for _,row in rows}
        if None in classes:return {'verdict':'UNREADABLE','detail':'Unknown classification in export'}
        if len(classes)!=1:return {'verdict':'AMBIGUOUS','detail':'Identical discs have different verdicts'}
        def common(key):
            v={row.get(key) for _,row in rows}
            return next(iter(v)) if len(v)==1 else None
        return {'verdict':classes.pop(),'detail':common('preset') or ('Multiple presets' if len(rows)>1 else 'No matching preset'),
                'points':common('t1Points'),'t2':common('t2Points'),'max_points':common('maxT1Points'),
                'reason':common('reason') or '', 'matches':len(rows)}

class Tracker:
    def __init__(self):self.generation=0;self.key=None;self.count=0;self.started=False
    def observe(self,key):
        if key!=self.key:
            self.generation+=1;self.key=key;self.count=0;self.started=False
        if key is not None:self.count+=1
        return self.key is not None and self.count>=2 and not self.started
    def begin(self):self.started=True;return self.generation
    def accepts(self,generation):return self.key is not None and generation==self.generation

class Selection:
    def __init__(self):self.tracker=Tracker();self.reference=None;self.region=None;self.cache=OrderedDict()
    def observe(self,region,parts):
        if parts is None:self.reference=None;self.region=None;return self.tracker.observe(None)
        if self.region!=region or not same_selection(self.reference,parts):self.reference=parts;self.region=region
        return self.tracker.observe((region,exact_key(self.reference)))
    def cached(self):return self.cache.get(self.tracker.key[1]) if self.tracker.key else None
    def remember(self,result):
        if self.tracker.key and result['verdict'] in COLORS:
            k=self.tracker.key[1];self.cache[k]=result;self.cache.move_to_end(k)
            if len(self.cache)>512:self.cache.popitem(last=False)

def ocr_identity(im,exe,variant=0):
    # Exclude mutable shortcut text. Compact strip, 2x first, 3x fallback.
    boxes=IDENTITY_BOXES
    if "equipment_offset" in im.info:
        crops=equipment.crops(im,im.info["equipment_offset"],variant==1)
    else:
        crops=tuple(title_crop(im) if i==0 else ImageOps.grayscale(im.crop(box)) for i,box in enumerate(boxes))
    canvas=Image.new('L',(329,sum(c.height+8 for c in crops)),255);y=0
    for crop in crops:
        if variant==0:crop=ImageOps.invert(crop)
        else:crop=ImageOps.invert(crop).point(lambda p:255 if p>175 else 0 if p<125 else p)
        canvas.paste(crop,(0,y));y+=crop.height+8
    scale=2 if variant==0 else 3
    canvas=canvas.resize((329*scale,canvas.height*scale),Image.Resampling.BICUBIC)
    buf=io.BytesIO();canvas.save(buf,format='PNG',compress_level=1)
    proc=subprocess.run([exe,'stdin','stdout','-l','eng','--psm','6'],input=buf.getvalue(),capture_output=True,timeout=4,env=dict(os.environ,OMP_THREAD_LIMIT='1'),creationflags=(subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0))
    if proc.returncode:raise RuntimeError(proc.stderr.decode(errors='replace'))
    return proc.stdout.decode('utf-8',errors='replace')

def parse_identity(text):
    # Strict parser first. If OCR omitted a roll marker, recover it only from
    # an exact recognized stat label and exact legal numeric roll value.
    def strict(t):
        # OCR occasionally reads square brackets as round brackets or braces; preserve
        # the exact slot digit and require an otherwise exact known set title.
        lines=[l.strip() for l in t.splitlines() if l.strip()]
        lv=next((i for i,l in enumerate(lines) if re.fullmatch(r'L[vVyY]\.\s*\d{1,2}/15',l)),None)
        if lv is not None:
            # A complete known set and slot may occupy one or two title lines.
            # Ignore a short trailing OCR fragment only after that complete marker;
            # never substitute digits or approximate a set name.
            title=' '.join(lines[:lv])
            for end in range(1,lv+1):
                prefix=' '.join(lines[:end]);tail=' '.join(lines[end:lv])
                m=re.fullmatch(r'(.+?)\s*[\[({]\s*([1-6])\s*[\])}](.*)',prefix)
                if not m or norm(m[1]) not in SET_NAMES:continue
                inline=m[3].strip()
                if len(inline)>16 or re.search(r'[0-9\[\](){}]',inline):continue
                if len(tail)>16 or re.search(r'[\[({]\s*[0-9]+\s*[\])}]',tail):continue
                lines[:lv]=[m[1]+' ['+m[2]+']'];t='\n'.join(lines);break
        d=parse_text(t+'\nR Discard T Lock');d.pop('lock');d.pop('trash');return d
    try:return strict(text)
    except ValueError as original:
        lines=[l.strip() for l in text.splitlines() if l.strip()]
        lv=next((i for i,l in enumerate(lines) if re.fullmatch(r'L[vVyY]\.\s*\d{1,2}/15',l)),None)
        if lv is None:raise original
        for i in range(lv+1,len(lines)):
            l=lines[i]
            m=re.fullmatch(r'([A-Za-z ]+?)(?:\s*\+\s*([0-5]))?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(%)?',l)
            if not m:continue
            label,plus,value,pct=m.groups();key=STATS.get(norm(label))
            if key in ('hp','atk','def') and pct:key+='_' 
            if i>lv+1 and plus is None and key in ROLLS and bool(pct)==key.endswith('_'):
                count=Decimal(value.replace(',',''))/Decimal(str(ROLLS[key]))
                if count==int(count) and 2<=count<=6:plus=str(int(count)-1)
            lines[i]=label.strip()+(' +'+plus if plus is not None else '')+' '+value+(pct or '')
        return strict('\n'.join(lines))

def read_verdict(im,exe,index):
    errors=[];nomatch=None
    rank=equipment.rank_box(im.info["equipment_offset"]) if "equipment_offset" in im.info else (1183,335,1214,365)
    if fraction(im,rank,lambda r,g,b:r>130 and g>80 and r-b>55 and g-b>35)<.10:
        return {'verdict':'UNREADABLE','detail':'S-rank icon not confirmed'}
    for variant in (0,1):
        text=''
        try:
            text=ocr_identity(im,exe,variant);d=parse_identity(text);result=index.verdict(d)
            result['identity']=f"{d['setKey']} [{d['slotKey']}] +{d['level']}"
            result['identity']=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',result['identity'])
            if result['verdict']!='NO MATCH':return result
            nomatch=result
        except Exception as e:errors.append(f'{e} | OCR: {text.strip()}')
    if nomatch:return nomatch
    return {'verdict':'UNREADABLE','detail':errors[0].split(' | OCR:')[0] if errors else 'No readable disc','diagnostic':'\n'.join(errors)}

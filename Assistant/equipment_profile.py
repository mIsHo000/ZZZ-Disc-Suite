"""Read-only Agent Equipment layout, normalized to the 1600x900 client.
Static UI label templates only; no account or character recognition.
"""
from PIL import Image, ImageOps, ImageChops
from pathlib import Path

ANCHORS=((510,224,605,246),(510,301,610,324),(1380,840,1510,878))
OFFSETS=(0,-28) # two-line and one-line titles

def shifted(box,dy):
    x1,y1,x2,y2=box
    return x1,y1+dy,x2,y2+dy

def mask(im,box,threshold=110):
    return ImageOps.grayscale(im.crop(box)).point(lambda p:255 if p>=threshold else 0)

def similarity(a,b):
    union=ImageChops.lighter(a,b).histogram()[255]
    return ImageChops.darker(a,b).histogram()[255]/union if union else 0

class EquipmentGate:
    def __init__(self):
        with Image.open(Path(__file__).with_name('equipment_anchors.png')) as im:
            y=0;self.templates=[]
            for x1,y1,x2,y2 in ANCHORS:
                w=x2-x1;h=y2-y1;self.templates.append(im.crop((0,y,w,y+h)).convert('L'));y+=h
    def detect(self,im):
        bottom=similarity(self.templates[2],mask(im,ANCHORS[2]))
        if bottom<.65:return None
        candidates=[]
        for dy in OFFSETS:
            for tweak in (0,-1,1,-2,2):
                offset=dy+tweak
                scores=[similarity(t,mask(im,shifted(b,offset))) for t,b in zip(self.templates[:2],ANCHORS[:2])]
                if min(scores)>=.52 and sum(scores)/2>=.62:candidates.append((sum(scores),offset))
        if not candidates:return None
        return max(candidates)[1]

def boxes(dy):
    # The character portrait is outside the level crop. The right-hand build is ignored.
    return ((510,103,808,163+dy),)+tuple(shifted(b,dy) for b in (
        (572,174,715,210),(519,253,808,287),(519,330,808,365),
        (519,372,808,408),(519,414,808,450),(519,456,808,492)))

def rank_box(dy):return shifted((514,175,546,207),dy)

def crops(im,dy,thresholded=False):
    out=[]
    for i,b in enumerate(boxes(dy)):
        c=ImageOps.grayscale(im.crop(b))
        # Title uses white glyphs; colored substats remain readable with a lower threshold.
        if i==0:c=c.point(lambda p:255 if p>=185 else 0)
        elif thresholded:c=c.point(lambda p:255 if p>=125 else 0)
        out.append(c)
    return tuple(out)

"""Independent Suite UI palette (not the icon preference)."""
from pathlib import Path
from suite_storage import ROOT, atomic_write

PALETTES = {
    'classic': dict(name='ZZZ Classic', bg='#141414', panel='#202020', border='#777777', card_border='#363636', accent='#FFE126', fg='#F3F3F3', muted='#B0B0B0', active='#FFF075', disabled='#AAAAAA', disabled_bg='#363636'),
    'miyabi': dict(name='Miyabi', bg='#101925', panel='#192738', border='#7891AC', card_border='#30455C', accent='#A4E8FF', fg='#F0F7FF', muted='#AABED2', active='#D1F3FF', disabled='#A0B1C4', disabled_bg='#26394B'),
    'ellen': dict(name='Ellen Joe', bg='#16191F', panel='#22262F', border='#828895', card_border='#393E49', accent='#F47582', fg='#F3F5F8', muted='#B4BDCA', active='#FF9BA5', disabled='#A0A9B7', disabled_bg='#343945'),
}
DEFAULT='classic'
INK='#141414'
READY='#79D3A4'
WARNING='#FFC66D'

def selected(root=ROOT):
    try:key=(Path(root)/'Appearance'/'ui-theme.txt').read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):return DEFAULT
    return key if key in PALETTES else DEFAULT

def save(key, root=ROOT):
    if key not in PALETTES:raise ValueError('Unknown appearance theme')
    atomic_write(Path(root)/'Appearance'/'ui-theme.txt',key.encode('utf-8'))

def contrast(a,b):
    def lum(h):
        c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
        return sum(v*w for v,w in zip((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c),(.2126,.7152,.0722)))
    x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)

def style(root,key):
    from tkinter import ttk
    p=PALETTES[key];s=ttk.Style(root);s.theme_use('clam')
    root.configure(background=p['bg'])
    s.configure('.',background=p['bg'],foreground=p['fg'],font=('Segoe UI',10),bordercolor=p['border'],lightcolor=p['border'],darkcolor=p['border'],troughcolor=p['bg'],focuscolor=p['accent'],selectbackground=p['accent'],selectforeground=INK)
    s.configure('TFrame',background=p['bg']);s.configure('Card.TFrame',background=p['panel'],borderwidth=1,relief='solid',bordercolor=p['border']);s.configure('Inner.TFrame',background=p['panel'])
    s.configure('TLabel',background=p['bg'],foreground=p['fg']);s.configure('Card.TLabel',background=p['panel'],foreground=p['fg']);s.configure('Muted.TLabel',background=p['bg'],foreground=p['muted']);s.configure('CardMuted.TLabel',background=p['panel'],foreground=p['muted']);s.configure('Heading.TLabel',background=p['bg'],font=('Segoe UI',22,'bold'));s.configure('Section.TLabel',background=p['panel'],font=('Segoe UI',12,'bold'));s.configure('Step.TLabel',background=p['accent'],foreground=INK,font=('Segoe UI',10,'bold'),padding=(6,3));s.configure('Ready.TLabel',background=p['panel'],foreground=READY);s.configure('Warning.TLabel',background=p['panel'],foreground=WARNING)
    for name in ('TButton','Primary.TButton','Accent.TButton','Mode.TRadiobutton','TRadiobutton'):
        primary=name=='Primary.TButton';accent=name=='Accent.TButton';mode=name=='Mode.TRadiobutton'
        s.configure(name,background=p['accent'] if primary else p['panel'],foreground=INK if primary else p['accent'] if accent else p['fg'],bordercolor=p['accent'] if primary or accent else p['border'],padding=(9,5),borderwidth=1,relief='solid',anchor='center')
        s.map(name,background=[('disabled',p['panel']),('selected',p['accent']),('pressed',p['active'] if primary else p['bg']),('active',p['active'] if primary else p['bg'])],foreground=[('disabled',p['disabled']),('selected',INK),('active',INK if primary else p['accent'] if accent else p['fg'])],bordercolor=[('focus',p['accent']),('selected',p['accent']),('active',p['accent'])])
    s.configure('TScrollbar',background=p['panel'],arrowcolor=p['fg'],troughcolor=p['bg']);s.map('TScrollbar',background=[('active',p['border'])])
    s.configure('TSeparator',background=p['border']);s.configure('TLabelframe',background=p['panel']);s.configure('TLabelframe.Label',background=p['panel'],foreground=p['fg'])
    return p

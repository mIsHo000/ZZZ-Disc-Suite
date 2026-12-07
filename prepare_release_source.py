"""Verify local audit records and make a source-only publication archive; no network."""
from pathlib import Path
import csv, hashlib, sys, re, contextlib, io
from export_source import export, paths

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def verify(root,evidence):
    root=Path(root).resolve();evidence=Path(evidence).resolve()
    listed=dict(paths(root))
    with (evidence/'source-hashes.csv').open(encoding='utf-8-sig',newline='') as f:
        audited={row['File'].replace('\\','/').casefold():row['SHA256'].upper() for row in csv.DictReader(f)}
    required={n for n in listed if n.startswith(('Assistant/','Widget/')) or n in {'Build_Beta.ps1','Build_Beta.bat','Installer.iss','BETA_TERMS.txt','COPYRIGHT_NOTICE.txt','THIRD_PARTY.md'}}
    for n in required:
        if audited.get(n.casefold())!=digest(listed[n]):raise ValueError(f'Source differs from audited source or is missing: {n}')
    for n in audited:
        if n not in {x.casefold() for x in listed}:raise ValueError(f'Audited source absent from publication allowlist: {n}')
    with (evidence/'stage-files.csv').open(encoding='utf-8-sig',newline='') as f:
        names=[row['File'].replace('\\','/').casefold() for row in csv.DictReader(f)]
    for font_notice in ('Roboto-LICENSE.txt','CustomTkinter-Fonts-NOTICE.txt'):
        if ('licenses/'+font_notice).casefold() not in names or not (evidence/'Licenses'/font_notice).is_file():
            raise ValueError(f'Missing font license evidence: {font_notice}. Rebuild and recollect evidence.')
    if not names or not any(x.endswith('/discwidget.msix') or x.endswith('/discwidget.appx') for x in names):raise ValueError('Missing widget in stage evidence')
    if any('ffmpeg' in x and x.endswith('.dll') or x.startswith('ocr/') or ('debug' in x or 'microsoft.net.coreruntime' in x) and x.endswith(('.appx','.msix')) for x in names):raise ValueError('Unexpected FFmpeg, bundled OCR or debug/JIT package in stage evidence')
    with (evidence/'widget-packages.csv').open(encoding='utf-8-sig',newline='') as f:packages=list(csv.DictReader(f))
    main=[r for r in packages if re.search(r'discwidget\.(msix|appx)$',r['File'],re.I)]
    if len(main)!=1 or main[0]['Thumbprint'].upper()!='98107FD525372A93D7EF7B987ECBCFFAFCA04985' or any(r['Signature']!='Valid' for r in packages):raise ValueError('Unexpected widget certificate or signature status in evidence')
    return True
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    verify(root,sys.argv[1])
    with contextlib.redirect_stdout(io.StringIO()):archive=export(root)
    print(archive)

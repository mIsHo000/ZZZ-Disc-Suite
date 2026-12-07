"""Local source-only archive; no Git, authentication, upload or network access."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED
from datetime import datetime
import re

ROOT=Path(__file__).resolve().parent
ALLOWED_EXT={'.py','.html','.png','.ico','.svg','.txt','.md','.ps1','.bat','.iss','.json','.cs','.csproj','.sln','.xaml','.appxmanifest'}
BLOCKED_PARTS={'build','signing','release','releaseevidence','sourceexports','obj','bin','.git','.vs','__pycache__','data','logs','diagnostics','venv','.venv'}

def paths(root):
    root=root.resolve()
    seen=set()
    for line in (root/'SOURCE_FILES.txt').read_text(encoding='utf-8-sig').splitlines():
        rel=PurePosixPath(line.strip())
        if not line.strip():continue
        parts=rel.parts
        if (rel.is_absolute() or '..' in parts or any(x.casefold() in BLOCKED_PARTS for x in parts)
                or (rel.suffix.lower() not in ALLOWED_EXT and rel.name!='.gitignore')):
            raise ValueError(f'Unsafe source manifest entry: {rel}')
        if rel.as_posix().casefold() in seen:raise ValueError(f'Duplicate source entry: {rel}')
        seen.add(rel.as_posix().casefold())
        p=root.joinpath(*parts)
        # Reject symlinks/junctions that could point outside the source root.
        if not p.is_file() or not p.resolve().is_relative_to(root) or any(root.joinpath(*parts[:i]).is_symlink() for i in range(1,len(parts)+1)):
            raise ValueError(f'Missing or unsafe source file: {rel}')
        yield rel.as_posix(),p

def export(root=ROOT):
    root=Path(root).resolve()
    m=re.search(r'^AppVersion=([0-9.]+)$',(root/'Installer.iss').read_text(encoding='utf-8-sig'),re.M)
    if not m:raise ValueError('AppVersion missing')
    files=list(paths(root));out=root/'SourceExports';out.mkdir(exist_ok=True)
    archive=out/f'ZZZ_Disc_Suite_{m.group(1)}_Source_{datetime.now():%Y%m%d_%H%M%S_%f}.zip'
    with ZipFile(archive,'x',ZIP_DEFLATED) as z:
        for rel,p in files:z.write(p,rel)
    with ZipFile(archive) as z:
        if z.testzip() is not None:raise RuntimeError('Source ZIP CRC check failed')
        if z.namelist()!=[rel for rel,p in files]:raise RuntimeError('Unexpected archive members')
    print(f'Created {archive} ({len(files)} source files). Nothing uploaded.')
    return archive

if __name__=='__main__':export()

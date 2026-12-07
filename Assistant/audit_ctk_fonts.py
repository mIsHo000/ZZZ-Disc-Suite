"""Record the exact bundled fonts and embedded licensing metadata without loading them."""
from pathlib import Path
import hashlib
import struct
import sys

# Hashes from the 0.1.14 release evidence, not from an independent upstream download.
EXPECTED = {
    'Roboto/Roboto-Regular.ttf': '319cff6e7a31f0f2a41c475dca42890aa5d19fe16017e2290f8c1d4e14f76481',
    'Roboto/Roboto-Medium.ttf': '4ac8e03606ffa4c37f61a6510a2080f1f37a7054f4726c214887d3b23f72e369',
    'CustomTkinter_shapes_font.otf': 'fad67e2b060c318b6c8646d087fbd3add938b6676243f14b0c52623179641274',
}
LABELS = {0:'Copyright', 1:'Family', 5:'Version', 7:'Trademark', 8:'Manufacturer', 9:'Designer', 11:'Vendor URL', 12:'Designer URL', 13:'License description', 14:'License URL'}


def names(data):
    if data[:4] not in (b'\x00\x01\x00\x00', b'OTTO', b'true'):
        raise ValueError('Not a supported SFNT font')
    tables = struct.unpack_from('>H', data, 4)[0]
    for i in range(tables):
        tag, _, offset, size = struct.unpack_from('>4sIII', data, 12 + 16*i)
        if tag != b'name':
            continue
        table = data[offset:offset+size]
        if len(table) != size:
            raise ValueError('Truncated font name table')
        _, count, start = struct.unpack_from('>HHH', table)
        result = {}
        for j in range(count):
            platform, _, _, name_id, length, pos = struct.unpack_from('>HHHHHH', table, 6+12*j)
            if name_id not in LABELS:
                continue
            raw = table[start+pos:start+pos+length]
            if len(raw) != length:
                raise ValueError('Truncated font name record')
            value = raw.decode('utf-16-be' if platform in (0, 3) else 'mac_roman' if platform == 1 else 'latin1', errors='replace').strip('\x00 \r\n')
            if value:
                result.setdefault(name_id, set()).add(value)
        return result
    raise ValueError('No font name table')


def audit(stage):
    stage = Path(stage)
    root = stage/'_internal'/'customtkinter'/'assets'/'fonts'
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.suffix.lower() in ('.otf','.ttf','.ttc','.woff','.woff2')}
    if actual != set(EXPECTED):
        raise ValueError(f'Unexpected bundled fonts; review before publishing: {sorted(actual)}')
    report = ['CustomTkinter 5.2.2 bundled fonts — exact staged binaries',
              'Roboto Regular and Medium: legacy Google Roboto, Apache-2.0.',
              'Upstream: https://github.com/googlefonts/roboto-2',
              'Full license: Roboto-LICENSE.txt. Fonts redistributed without changes by ZZZ Disc Suite.',
              'CustomTkinter shapes font: internal rendering asset; see the CustomTkinter MIT LICENSE already in Licenses.',
              'Upstream: https://github.com/TomSchimansky/CustomTkinter',
              'Hash reference: original 0.1.14 build evidence; not an independent upstream authentication.',
              'Review embedded metadata below for conflicting or additional terms before publication.']
    for rel, expected in EXPECTED.items():
        data = (root/rel).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected:
            raise ValueError(f'Font changed since audited build: {rel}: {digest}')
        meta = names(data)
        report.extend(['', rel, 'SHA256: '+digest])
        for key, label in LABELS.items():
            for value in sorted(meta.get(key, ())):
                report.append(label+': '+value)
        if not meta.get(13) and not meta.get(14):
            report.append('No embedded license description/URL; refer to upstream project license.')
        license_text = ' '.join(v for key in (13,14) for v in meta.get(key, ())).lower()
        if any(s in license_text for s in ('open font license','openfontlicense','scripts.sil.org/ofl','openfontlicense.org','reserved font name','non-commercial','noncommercial','not for redistribution')):
            raise ValueError(f'Font licensing metadata requires additional review: {rel}: {license_text}')
    (stage/'Licenses'/'CustomTkinter-Fonts-NOTICE.txt').write_text('\n'.join(report)+'\n', encoding='utf-8')
    print('Bundled font hashes verified; font attribution and metadata saved.')


if __name__ == '__main__':
    audit(sys.argv[1])

"""Validate the independently installed OCR engine without blocking the GUI."""
import os
import re
import subprocess
import sys
from pathlib import Path
from disc_assistant import find_tesseract

DOWNLOAD_URL = 'https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe'
RELEASE_URL = 'https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.3'


def check_ocr(explicit=None):
    if explicit:
        path = Path(explicit).resolve()
        if not path.is_file() or path.name.lower() != 'tesseract.exe':
            raise RuntimeError('Select an installed tesseract.exe.')
        exe = find_tesseract(str(path))
        if Path(exe) != path:
            raise RuntimeError('Selected Tesseract has no English language data.')
    else:
        exe = find_tesseract()
    def run(*args):
        result = subprocess.run([exe, *args], capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=8,
                                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout or 'OCR check failed').strip())
        return result.stdout + '\n' + result.stderr
    version = run('--version')
    match = re.search(r'^tesseract\s+(\S+)', version, re.M | re.I)
    if not match:
        raise RuntimeError('Could not identify Tesseract version.')
    if 'eng' not in run('--list-langs').splitlines():
        raise RuntimeError('English language data (eng) is missing.')
    return exe, match.group(1)

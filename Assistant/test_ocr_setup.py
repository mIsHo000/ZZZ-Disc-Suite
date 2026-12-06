import subprocess
import unittest
from unittest.mock import patch
from ocr_setup import check_ocr

class OCRSetupTests(unittest.TestCase):
    @patch('ocr_setup.find_tesseract',return_value='tesseract')
    @patch('ocr_setup.subprocess.run')
    def test_ready(self,run,find):
        run.side_effect=[subprocess.CompletedProcess([],0,'tesseract 5.5.3',''),subprocess.CompletedProcess([],0,'List of available languages (1):\neng\n','')]
        self.assertEqual(check_ocr(),('tesseract','5.5.3'))
    @patch('ocr_setup.find_tesseract',return_value='tesseract')
    @patch('ocr_setup.subprocess.run')
    def test_missing_english(self,run,find):
        run.side_effect=[subprocess.CompletedProcess([],0,'tesseract 5.5.3',''),subprocess.CompletedProcess([],0,'deu\n','')]
        with self.assertRaisesRegex(RuntimeError,'English'):check_ocr()
    @patch('ocr_setup.find_tesseract',return_value='tesseract')
    @patch('ocr_setup.subprocess.run')
    def test_broken_engine(self,run,find):
        run.return_value=subprocess.CompletedProcess([],1,'','missing DLL')
        with self.assertRaisesRegex(RuntimeError,'missing DLL'):check_ocr()
    def test_invalid_manual_path(self):
        with self.assertRaisesRegex(RuntimeError,'tesseract.exe'):check_ocr('/nonexistent/invalid.exe')

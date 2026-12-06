import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_widget_install import package, MS
import widget_install as wi
import validate_public_bundle as public

class PublicBundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.deps = self.folder / 'Dependencies'; self.deps.mkdir()
        self.cert = b'test certificate, not a real certificate'
        self.thumb = hashlib.sha1(self.cert).hexdigest().upper()
        (self.folder/'BetaPublisher.cer').write_bytes(self.cert)
    def tearDown(self): self.tmp.cleanup()
    def main(self,requirements):
        pkg = package(self.folder,wi.PACKAGE_NAME,wi.PACKAGE_VERSION,publisher=wi.PUBLISHER,framework=False,requirements=requirements)
        (self.folder/'Release-fingerprints.txt').write_text(f'Certificate thumbprint: {self.thumb}\nCertificate SHA256: {hashlib.sha256(self.cert).hexdigest().upper()}\nPackage SHA256: {wi.digest(pkg.path)}\n')
    def run_guard(self):
        with patch.object(wi,'EXPECTED_THUMBPRINT',self.thumb):
            return public.validate(self.folder)
    def test_native_passes(self):
        native=package(self.deps,'Microsoft.NET.Native.Framework.2.2')
        self.main(((native.name,MS,'1.0.0.0'),))
        self.assertEqual(len(self.run_guard()),1)
    def test_debug_required_rejected(self):
        self.main((('Microsoft.NET.CoreFramework.Debug.2.2',MS,'1.0.0.0'),))
        with self.assertRaisesRegex(ValueError,'debug/JIT'):self.run_guard()
    def test_unused_debug_rejected(self):
        package(self.deps,'Microsoft.VCLibs.140.00.Debug');self.main(())
        with self.assertRaisesRegex(ValueError,'debug/JIT'):self.run_guard()
    def test_jit_rejected(self):
        package(self.deps,'Microsoft.NET.CoreRuntime.2.2');self.main(())
        with self.assertRaisesRegex(ValueError,'debug/JIT'):self.run_guard()
    def test_missing_native_rejected(self):
        self.main((('Microsoft.NET.Native.Runtime.2.2',MS,'1.0.0.0'),))
        with self.assertRaisesRegex(ValueError,'Missing required framework'):self.run_guard()

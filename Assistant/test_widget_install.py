"""Offline deployment planner, bundle integrity and workflow regression tests."""
import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import widget_install as wi

MS = 'CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US'
BASE = 'http://schemas.microsoft.com/appx/manifest/foundation/windows10'


def package(folder,name,ver='1.0.0.0',arch='x64',publisher=MS,requirements=(),framework=True):
    p=Path(folder)/(name+'_'+ver+'_'+arch+'.appx')
    deps=''.join(f'<PackageDependency Name="{n}" Publisher="{pub}" MinVersion="{v}"/>' for n,pub,v in requirements)
    with zipfile.ZipFile(p,'w') as z:
        z.writestr('AppxManifest.xml',f'<Package xmlns="{BASE}"><Identity Name="{name}" Publisher="{publisher}" Version="{ver}" ProcessorArchitecture="{arch}"/><Properties><Framework>{str(framework).lower()}</Framework></Properties><Dependencies>{deps}</Dependencies></Package>')
        z.writestr('AppxSignature.p7x',b'PKCXfake-for-unit-tests-only')
    return wi.read_package(p)


def framework(name,ver,arch='X64',publisher=MS,status='Ok'):
    return dict(Name=name,Publisher=publisher,Version=ver,Architecture=arch,Status=status)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.main=package(self.root,wi.PACKAGE_NAME,wi.PACKAGE_VERSION,publisher=wi.PUBLISHER,framework=False,requirements=(('Microsoft.VCLibs.140.00',MS,'14.0.33519.0'),('Microsoft.NET.CoreRuntime.2.2',MS,'2.2.27902.3'),('Microsoft.NET.CoreFramework.Debug.2.2',MS,'2.2.27909.0')))
        self.vc=package(self.root,'Microsoft.VCLibs.140.00','14.0.33519.0')
        self.runtime=package(self.root,'Microsoft.NET.CoreRuntime.2.2','2.2.27902.3')
        self.debug=package(self.root,'Microsoft.NET.CoreFramework.Debug.2.2','2.2.27909.0')
        self.options=[self.vc,self.runtime,self.debug]
        self.installed=[framework(p.name,'.'.join(map(str,p.version))) for p in self.options]
    def tearDown(self):self.tmp.cleanup()
    def test_existing_msi_all_satisfied(self):self.assertEqual(wi.dependency_plan(self.main,self.options,self.installed),[])
    def test_clean_asus(self):self.assertEqual(set(wi.dependency_plan(self.main,self.options,[])),set(self.options))
    def test_only_missing(self):self.assertEqual(wi.dependency_plan(self.main,self.options,self.installed[:2]),[self.debug])
    def test_wrong_arch_and_old_version_and_bad_status(self):
        bad=[framework(self.vc.name,'14.0.33519.0','X86'),framework(self.runtime.name,'2.2.27902.2'),framework(self.debug.name,'2.2.27909.0',status='Modified')]
        self.assertEqual(set(wi.dependency_plan(self.main,self.options,bad)),set(self.options))
    def test_newer_version_satisfies(self):
        newer=[framework(p.name,'.'.join(map(str,p.version[:3]+(p.version[3]+1,)))) for p in self.options]
        self.assertEqual(wi.dependency_plan(self.main,self.options,newer),[])
    def test_wrong_publisher_rejected(self):
        bad=framework(self.debug.name,'2.2.27909.0',publisher='CN=Different')
        self.assertEqual(wi.dependency_plan(self.main,self.options,self.installed[:2]+[bad]),[self.debug])
    def test_missing_bundle_fails(self):
        with self.assertRaisesRegex(ValueError,'Missing required framework'):wi.dependency_plan(self.main,[self.vc,self.runtime],[])
    def test_nonframework_candidate_rejected(self):
        fake=package(self.root,self.debug.name,'2.2.27910.0',framework=False)
        with self.assertRaisesRegex(ValueError,'Missing required framework'):wi.dependency_plan(self.main,[self.vc,self.runtime,fake],[])
    def test_select_latest_compatible(self):
        new=package(self.root,self.debug.name,'2.2.27910.0')
        wrong=package(self.root,self.debug.name,'2.2.27911.0','x86')
        self.assertEqual(wi.dependency_plan(self.main,self.options+[new,wrong],self.installed[:2]),[new])
    def test_transitive_dependency(self):
        child=package(self.root,'Microsoft.Other','1.0.0.0')
        debug=package(self.root,self.debug.name,'2.2.27910.0',requirements=((child.name,MS,'1.0.0.0'),))
        self.assertEqual(wi.dependency_plan(self.main,[debug,child,self.vc,self.runtime],self.installed[:2]),[debug,child])
    def test_neutral_framework(self):
        neutral=framework(self.debug.name,'2.2.27909.0','Neutral')
        self.assertEqual(wi.dependency_plan(self.main,self.options,self.installed[:2]+[neutral]),[])
    def test_manifest_identity_and_version(self):
        self.assertEqual(self.main.name,wi.PACKAGE_NAME);self.assertEqual(self.main.version,wi.version(wi.PACKAGE_VERSION));self.assertEqual(len(self.main.dependencies),3)
    def test_fingerprints_and_pinned_certificate(self):
        folder=self.root/'GameBar';folder.mkdir();p=folder/'DiscWidget.msix';p.write_bytes(self.main.path.read_bytes());raw=b'fake-der-test-only';(folder/'BetaPublisher.cer').write_bytes(raw)
        thumb=hashlib.sha1(raw).hexdigest().upper();meta=folder/'Release-fingerprints.txt'
        meta.write_text(f'Certificate thumbprint: {thumb}\nCertificate SHA256: {hashlib.sha256(raw).hexdigest().upper()}\nPackage SHA256: {wi.digest(p)}\n',encoding='utf-8-sig')
        with self.assertRaisesRegex(ValueError,'Unexpected beta publisher'):wi.bundle_info(folder)
        with patch.object(wi,'EXPECTED_THUMBPRINT',thumb):
            info=wi.bundle_info(folder);self.assertEqual(info.thumb,thumb);self.assertEqual(info.package.name,wi.PACKAGE_NAME)
            p.write_bytes(p.read_bytes()+b'tamper')
            with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):wi.bundle_info(folder)
    def test_encoded_command_unicode(self):self.assertEqual(base64.b64decode(wi.encoded("print('Łódź')")).decode('utf-16-le'),"print('Łódź')")
    def test_error_code_message(self):
        p=self.root/'log';p.write_text('FAILED: error 0x80073D02\nActivityId: 123',encoding='utf-8');self.assertIn('0x80073D02',wi.error_summary(p));self.assertIn('Close the apps named',wi.error_summary(p))
    def test_preflight_returns_need_consent_no_deploy(self):
        info=wi.Bundle(self.main,b'cert',wi.EXPECTED_THUMBPRINT,'hash')
        with patch.object(wi,'check',return_value=({'Trusted':False,'Status':'NotTrusted'},{})),patch.object(wi,'ps') as ps:
            self.assertEqual(wi.execute(info,'check',lambda _:None),wi.NEEDS_TRUST);ps.assert_not_called()
    def test_install_without_consent_rejected(self):
        info=wi.Bundle(self.main,b'cert',wi.EXPECTED_THUMBPRINT,'hash')
        with patch.object(wi,'check',return_value=({'Trusted':False,'Status':'NotTrusted'},{})),patch.object(wi,'ps') as ps:
            with self.assertRaisesRegex(RuntimeError,'not trusted'):wi.execute(info,'install',lambda _:None)
            ps.assert_not_called()
    def test_clean_install_uses_uac_then_missing_frameworks(self):
        info=wi.Bundle(self.main,b'cert',wi.EXPECTED_THUMBPRINT,'hash')
        env={'ZZZ_CERT':base64.b64encode(info.cert).decode(),'ZZZ_THUMB':info.thumb};before={'User':'Tester','Frameworks':[],'Beta':[],'Demo':[]};after={'User':'Tester','Frameworks':self.installed,'Beta':[dict(Name=wi.PACKAGE_NAME,Publisher=wi.PUBLISHER,Architecture='X64',Status='Ok',Version=wi.PACKAGE_VERSION,FullName='beta')],'Demo':[]}
        calls=[]
        def fake_ps(script,params,log,**kwargs):
            calls.append((script,params))
            if script==wi.QUERY:return before if sum(s==wi.QUERY for s,p in calls)==1 else after
            return ''
        with patch.object(wi,'check',side_effect=[({'Trusted':False,'Status':'NotTrusted'},env),({'Trusted':True,'Status':'Valid'},env)]),patch.object(wi,'ps',side_effect=fake_ps),patch.object(wi,'candidates_for',return_value=self.options):
            self.assertEqual(wi.execute(info,'trust-install',lambda _:None),0)
        self.assertEqual(sum(s==wi.TRUST for s,p in calls),1)
        self.assertEqual(sum(s==wi.VERIFY_DEPENDENCY for s,p in calls),3)
        deps=next(p['ZZZ_DEPS'] for s,p in calls if s==wi.DEPLOY);self.assertEqual(set(json.loads(deps)["Paths"]),{str(p.path) for p in self.options})
    def test_already_trusted_and_compatible_no_dependencies(self):
        info=wi.Bundle(self.main,b'cert',wi.EXPECTED_THUMBPRINT,'hash')
        before={'User':'Tester','Frameworks':self.installed,'Beta':[],'Demo':['old-demo']};after=dict(before,Beta=[dict(Name=wi.PACKAGE_NAME,Publisher=wi.PUBLISHER,Architecture='X64',Status='Ok',Version=wi.PACKAGE_VERSION,FullName='beta')]);calls=[]
        def fake_ps(script,params,log,**kwargs):
            calls.append((script,params))
            if script==wi.QUERY:return before if sum(s==wi.QUERY for s,p in calls)==1 else after
            return ''
        with patch.object(wi,'check',return_value=({'Trusted':True,'Status':'Valid'},{})),patch.object(wi,'ps',side_effect=fake_ps),patch.object(wi,'candidates_for',return_value=self.options):
            self.assertEqual(wi.execute(info,'install',lambda _:None),0)
        self.assertFalse(any(s in (wi.TRUST,wi.VERIFY_DEPENDENCY) for s,p in calls));self.assertEqual(json.loads(next(p['ZZZ_DEPS'] for s,p in calls if s==wi.DEPLOY))["Paths"],[])
    @unittest.skipUnless(os.name == 'nt', 'Requires Windows PowerShell 5.1')
    def test_windows_dependency_path_marshaling(self):
        folder=self.root/'with spaces';folder.mkdir()
        paths=[folder/'first framework.appx',folder/'second framework.appx',folder/'third framework.appx']
        for path in paths:path.touch()
        for count in range(4):
            with self.subTest(count=count):
                payload=json.dumps({'Paths':[str(p) for p in paths[:count]]})
                result=wi.ps(wi.DEPENDENCY_PATHS+"\nWrite-Output ('RESULT:' + (ConvertTo-Json -InputObject $deps -Compress))", {'ZZZ_DEPS':payload},lambda _:None)
                line=next(line for line in result.splitlines() if line.startswith('RESULT:'))
                self.assertEqual(json.loads(line[7:]),[str(p) for p in paths[:count]])
    def test_no_downgrade(self):
        info=wi.Bundle(self.main,b'cert',wi.EXPECTED_THUMBPRINT,'hash');inventory={'User':'Tester','Frameworks':[],'Beta':[dict(Name=wi.PACKAGE_NAME,Publisher=wi.PUBLISHER,Architecture='X64',Status='Ok',Version='0.6.8.0',FullName='newer')],'Demo':[]}
        with patch.object(wi,'check',return_value=({'Trusted':True,'Status':'Valid'},{})),patch.object(wi,'ps',return_value=inventory) as ps:
            self.assertEqual(wi.execute(info,'install',lambda _:None),0);self.assertEqual(ps.call_count,1)

if __name__=='__main__':unittest.main()

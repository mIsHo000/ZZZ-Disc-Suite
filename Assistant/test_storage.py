import json, tempfile, unittest, urllib.request, urllib.error
from pathlib import Path
from manager_server import ManagerServer

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.server=ManagerServer(projects=self.root/'Projects',exports=self.root/'Exports')
    def tearDown(self): self.server.close();self.tmp.cleanup()
    def get(self,path=''):return urllib.request.urlopen(self.server.url+path,timeout=5).read()
    def post(self,path,obj,origin=None,header='1'):
        data=json.dumps(obj).encode() if not isinstance(obj,bytes) else obj
        r=urllib.request.Request(self.server.url+path,data=data,headers={'Origin':origin or self.server.origin,'X-ZZZ-Local':header,'Content-Type':'application/octet-stream'},method='POST')
        return json.loads(urllib.request.urlopen(r,timeout=5).read())
    def test_autosave_roundtrip(self):
        self.assertEqual(self.get('api/state'),b'null');s={'discs':[],'presets':[],'rules':[]}
        self.post('api/state',s);self.assertEqual(json.loads(self.get('api/state')),s)
        self.assertTrue((self.root/'Projects'/'autosave.json').exists())
        self.assertEqual(len(list((self.root/'Projects').iterdir())),1)
    def test_export_allowlist(self):
        for name,fmt in [('zzz_disc_decisions.json','ZZZ-DISC-DECISIONS'),('zzz_inventory.json','ZOD')]:
            p=Path(self.post('api/export/'+name,{'format':fmt})['path']);self.assertEqual(p,self.root/'Exports'/name)
        p=Path(self.post('api/export/zzz_disc_results.csv',b'one;two\n1;2')['path']);self.assertEqual(p.read_bytes(),b'one;two\n1;2')
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('api/export/evil.json',{})
        self.assertEqual(e.exception.code,404)
    def test_backup_unique(self):
        p=[self.post('api/export/zzz_disc_project.json',{'format':'ZZZ-DISC-PROJECT'})['path'] for _ in range(2)]
        self.assertNotEqual(*p);self.assertTrue(all(Path(x).exists() for x in p))
    def test_cross_origin_denied(self):
        for origin,header in [('http://example.org','1'),(self.server.origin,'0')]:
            with self.assertRaises(urllib.error.HTTPError) as e:self.post('api/state',{},origin,header)
            self.assertEqual(e.exception.code,403)
        self.assertFalse((self.root/'Projects').exists())
    def test_unauthorized_url(self):
        with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(self.server.origin+'/bad/api/state')
        self.assertEqual(e.exception.code,404)
    def test_invalid_export_does_not_replace_valid(self):
        p=Path(self.post('api/export/zzz_disc_decisions.json',{'format':'ZZZ-DISC-DECISIONS'})['path']);old=p.read_bytes()
        with self.assertRaises(urllib.error.HTTPError):self.post('api/export/zzz_disc_decisions.json',{'format':'bad'})
        self.assertEqual(p.read_bytes(),old)
    def test_html(self):self.assertIn(b'ZZZ Disc Manager',self.get())

import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from package import build

class PackageTests(unittest.TestCase):
    def test_runtime_is_deterministic_and_allowlisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'root'; root.mkdir()
            for name in ['maps/mp/bots/_bot.gsc','maps/mp/bots/_bot_internal.gsc',
                         'scripts/mp/bots.gsc','scripts/mp/bots_adapter_iw4x.gsc',
                         'scriptdata/waypoints/mp_test_wp.csv','config/compatibility.cfg',
                         'scriptdata/learned/private_policy.csv','minimaps/mp_test.png','.env',
                         'userraw/server.cfg','models/model.pt']:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
            a=Path(tmp)/'a.zip';b=Path(tmp)/'b.zip'
            self.assertEqual(build(a,root),6)
            build(b,root)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with ZipFile(a) as z:
                self.assertIsNone(z.testzip())
                self.assertIn('userraw/scripts/mp/bots.gsc',z.namelist())
                self.assertFalse(any('private' in n or n.endswith('.env') or n.endswith('.pt') for n in z.namelist()))
            with self.assertRaises(FileExistsError):build(a,root)

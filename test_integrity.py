import tempfile
import unittest
from pathlib import Path
from reprostamp import compare,load_manifest,snapshot,write_manifest,digest

class IntegrityTests(unittest.TestCase):
    def test_manifest_validation(self):
        valid={"version":1,"algorithm":"sha256","files":{}}
        for entry in ({"sha256":"bad","bytes":0},{"sha256":"0"*64,"bytes":True},{"sha256":"0"*64,"bytes":-1}):
            with self.assertRaises(ValueError):
                compare({**valid,"files":{"x":entry}},valid)
        for path in ("../x","/x","a//b","a/./b","a\\b"):
            with self.assertRaises(ValueError):
                compare({**valid,"files":{path:{"sha256":"0"*64,"bytes":0}}},valid)
    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"m.json"
            p.write_text('{"version":1,"version":1,"algorithm":"sha256","files":{}}')
            with self.assertRaisesRegex(ValueError,"duplicate"): load_manifest(p)
    def test_atomic_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"m.json"
            p.write_text("keep")
            with self.assertRaises(FileExistsError):
                write_manifest(p,{"version":1,"algorithm":"sha256","files":{}})
            self.assertEqual(p.read_text(),"keep")
            self.assertEqual(list(root.iterdir()),[p])
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"x").write_bytes(b"abc")
            data=snapshot(root)
            p=root/"manifest.json"
            write_manifest(p,data)
            self.assertEqual(load_manifest(p),data)
    def test_directory_not_regular(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): digest(Path(d))

import json
import tempfile
import unittest
from pathlib import Path
from reprostamp import snapshot, compare, main

class ManifestTests(unittest.TestCase):
    def test_stable_order_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"z").write_bytes(b"")
            (p/"a").write_bytes(b"abc")
            result=snapshot(p)
            self.assertEqual(list(result["files"]),["a","z"])
            self.assertEqual(result["files"]["a"]["sha256"],"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
            self.assertEqual(result,snapshot(p))
    def test_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"a").write_bytes(b"a")
            (p/"b").write_bytes(b"b")
            before=snapshot(p)
            (p/"a").write_bytes(b"changed")
            (p/"b").unlink()
            (p/"c").write_bytes(b"new")
            self.assertEqual(compare(before,snapshot(p)),{"added":["c"],"missing":["b"],"changed":["a"]})
    def test_manifest_inside_root(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"data").write_bytes(b"sample")
            m=p/"manifest.json"
            self.assertEqual(main(["create",d,str(m)]),0)
            self.assertEqual(main(["verify",d,str(m)]),0)
            self.assertEqual(main(["create",d,str(m)]),2)
            (p/"data").write_bytes(b"other")
            self.assertEqual(main(["verify",d,str(m)]),1)
    def test_reject_unsupported(self):
        with self.assertRaises(ValueError):
            compare({"version":2},{"files":{}})
    def test_symlinks_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"a").write_bytes(b"a")
            try:
                (p/"link").symlink_to(p/"a")
            except OSError:
                self.skipTest("symlinks unavailable")
            with self.assertRaises(ValueError):
                snapshot(p)
if __name__=="__main__":
    unittest.main()

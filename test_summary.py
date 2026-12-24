import unittest,tempfile
from pathlib import Path
from reprostamp import snapshot,compare_summary
class SummaryTests(unittest.TestCase):
    def test_exact_byte_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"a").write_bytes(b"123");(p/"b").write_bytes(b"12")
            a=snapshot(p);(p/"a").write_bytes(b"12345");(p/"b").unlink();(p/"c").write_bytes(b"1")
            r=compare_summary(a,snapshot(p))
            self.assertEqual(r["counts"],{"added":1,"missing":1,"changed":1,"unchanged":0})
            self.assertEqual(r["net_bytes"],1)
            self.assertEqual(r["added_bytes"],1)
            self.assertEqual(r["removed_bytes"],2)
            self.assertEqual(r["changed_bytes_delta"],2)

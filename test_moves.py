import unittest
from reprostamp import move_candidates
def manifest(files):
    return {"version":1,"algorithm":"sha256","files":{k:{"sha256":c*64,"bytes":n} for k,(c,n) in files.items()}}
class MoveTests(unittest.TestCase):
    def test_unique_and_ambiguous(self):
        a=manifest({"old":("a",4),"a":("b",2),"b":("b",2),"same":("c",1)})
        b=manifest({"new":("a",4),"c":("b",2),"same":("c",1)})
        r=move_candidates(a,b)
        self.assertEqual(r["unique_matches"],[{"before":"old","after":"new","bytes":4}])
        self.assertEqual(r["ambiguous_groups"],1)
        self.assertEqual(r["unmatched_missing"],2)
        self.assertEqual(r["unmatched_added"],1)
    def test_never_matches_modified_or_different_size(self):
        a=manifest({"same":("a",4),"old":("b",2)})
        b=manifest({"same":("b",2),"new":("b",3)})
        self.assertEqual(move_candidates(a,b)["unique_matches"],[])

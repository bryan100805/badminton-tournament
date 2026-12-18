import unittest
import tempfile
from pathlib import Path
import tournament as t
from storage import Store, ConflictError

class TournamentTests(unittest.TestCase):
    def setUp(self):
        self.s=t.new_state()
        for i in range(4):
            t.save_team(self.s,f"Team {i+1}",[f"Player {i*4+j+1}" for j in range(4)])
        self.ids=[x["id"] for x in self.s["teams"]]
        t.generate_fixtures(self.s)
    def fixture(self,a,b):
        return next(m for m in self.s["matches"] if {m["a"],m["b"]}=={self.ids[a],self.ids[b]})
    def play(self,m,w,court=1):
        t.assign(self.s,m["id"],court)
        t.declare(self.s,m["id"],w)
    def test_fixtures(self):
        self.assertEqual(len(self.s["matches"]),6)
        with self.assertRaises(ValueError): t.generate_fixtures(self.s)
    def test_court_conflicts_and_release(self):
        a=self.fixture(0,1)
        b=self.fixture(0,2)
        c=self.fixture(2,3)
        t.assign(self.s,a["id"],1)
        with self.assertRaises(ValueError): t.assign(self.s,b["id"],2)
        with self.assertRaises(ValueError): t.assign(self.s,c["id"],1)
        t.assign(self.s,c["id"],4)
        with self.assertRaises(ValueError): t.set_courts(self.s,3)
        t.release(self.s,c["id"])
        t.set_courts(self.s,3)
        t.declare(self.s,a["id"],self.ids[0])
        self.assertIsNone(a["court"])
        self.assertEqual(a["status"],"Completed")
        t.assign(self.s,b["id"],1)
    def test_rankings_and_correction(self):
        a=self.fixture(0,1)
        self.play(a,self.ids[0])
        self.assertEqual(t.standings(self.s,"A")[0]["id"],self.ids[0])
        t.correct(self.s,a["id"],self.ids[1])
        self.assertEqual(t.standings(self.s,"A")[0]["id"],self.ids[1])
    def test_complete_playoffs(self):
        for m in list(self.s["matches"]):
            self.play(m,m["a"])
        seeds=t.recommended_seeds(self.s)
        t.create_playoffs(self.s,seeds)
        semis=[m for m in self.s["matches"] if m["stage"]=="Semi-final"]
        for m in semis: self.play(m,m["a"])
        final=next(m for m in self.s["matches"] if m["stage"]=="Final")
        third=next(m for m in self.s["matches"] if m["stage"]=="Third place")
        self.assertEqual(final["a"],semis[0]["winner"])
        self.assertNotEqual(third["a"],final["a"])
        self.play(final,final["a"])
        self.play(third,third["a"])
        with self.assertRaises(ValueError): t.correct(self.s,semis[0]["id"],semis[0]["b"])
    def test_two_groups(self):
        t.reset_matches(self.s)
        self.s["teams"][2]["group"]="B"
        self.s["teams"][3]["group"]="B"
        t.generate_fixtures(self.s)
        self.assertEqual(len(self.s["matches"]),2)
        for m in self.s["matches"]: self.play(m,m["a"])
        seeds=t.recommended_seeds(self.s)
        t.create_playoffs(self.s,seeds)
        for m in self.s["matches"][2:]:
            self.assertNotEqual(t.team(self.s,m["a"])["group"],t.team(self.s,m["b"])["group"])
    def test_three_way_tie(self):
        self.play(self.fixture(0,1),self.ids[0])
        self.play(self.fixture(1,2),self.ids[1])
        self.play(self.fixture(0,2),self.ids[2])
        self.play(self.fixture(0,3),self.ids[0])
        self.play(self.fixture(1,3),self.ids[1])
        self.play(self.fixture(2,3),self.ids[2])
        self.assertEqual([r["rank"] for r in t.standings(self.s,"A")],[1,1,1,4])
        with self.assertRaises(ValueError): t.recommended_seeds(self.s)
    def test_validation(self):
        with self.assertRaises(ValueError): t.save_team(self.s,"Bad",["A","A","B","C"])
        with self.assertRaises(ValueError): t.set_courts(self.s,5)

class StorageTests(unittest.TestCase):
    def test_persistent_and_stale_write(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.db"
            a=Store(db_path=p)
            a.mutate(0,lambda s:t.set_courts(s,2))
            b=Store(db_path=p)
            self.assertEqual(b.load()["courts"],2)
            with self.assertRaises(ConflictError): b.mutate(0,lambda s:t.set_courts(s,3))
            self.assertEqual(b.load()["version"],1)
            with self.assertRaises(ValueError): b.mutate(1,lambda s:t.set_courts(s,9))
            self.assertEqual(b.load()["version"],1)

if __name__=="__main__": unittest.main()

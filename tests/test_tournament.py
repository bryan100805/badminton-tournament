import unittest
import tempfile
from pathlib import Path
import tournament as t
from storage import Store, ConflictError


class TournamentTests(unittest.TestCase):
    def setUp(self):
        self.s = t.new_state()
        for i in range(4):
            t.save_team(self.s, f"Team {i+1}", [f"Player {i*4+j+1}" for j in range(4)])
        self.ids = [x["id"] for x in self.s["teams"]]
        t.generate_fixtures(self.s)

    def fixture(self, a, b):
        return next(
            m
            for m in self.s["matches"]
            if {m["a"], m["b"]} == {self.ids[a], self.ids[b]}
        )

    def play(self, m, w, court=1):
        t.assign(self.s, m["id"], court)
        t.declare(self.s, m["id"], w)

    def test_fixtures(self):
        self.assertEqual(len(self.s["matches"]), 6)
        with self.assertRaises(ValueError):
            t.generate_fixtures(self.s)

    def test_court_conflicts_and_release(self):
        a = self.fixture(0, 1)
        b = self.fixture(0, 2)
        c = self.fixture(2, 3)
        t.assign(self.s, a["id"], 1)
        with self.assertRaises(ValueError):
            t.assign(self.s, b["id"], 2)
        with self.assertRaises(ValueError):
            t.assign(self.s, c["id"], 1)
        t.assign(self.s, c["id"], 4)
        with self.assertRaises(ValueError):
            t.set_courts(self.s, 3)
        t.release(self.s, c["id"])
        t.set_courts(self.s, 3)
        t.declare(self.s, a["id"], self.ids[0])
        self.assertIsNone(a["court"])
        self.assertEqual(a["status"], "Completed")
        t.assign(self.s, b["id"], 1)

    def test_rankings_and_correction(self):
        a = self.fixture(0, 1)
        self.play(a, self.ids[0])
        self.assertEqual(t.standings(self.s)[0]["id"], self.ids[0])
        t.correct(self.s, a["id"], self.ids[1])
        self.assertEqual(t.standings(self.s)[0]["id"], self.ids[1])

    def test_complete_playoffs(self):
        for m in list(self.s["matches"]):
            self.play(m, m["a"])
        seeds = t.recommended_seeds(self.s)
        t.create_playoffs(self.s, seeds)
        semis = [m for m in self.s["matches"] if m["stage"] == "Semi-final"]
        for m in semis:
            self.play(m, m["a"])
        final = next(m for m in self.s["matches"] if m["stage"] == "Final")
        third = next(m for m in self.s["matches"] if m["stage"] == "Third place")
        self.assertEqual(final["a"], semis[0]["winner"])
        self.assertNotEqual(third["a"], final["a"])
        self.play(final, final["a"])
        self.play(third, third["a"])
        with self.assertRaises(ValueError):
            t.correct(self.s, semis[0]["id"], semis[0]["b"])

    def test_overall_knockout_rankings_and_corrections(self):
        for m in list(self.s["matches"]):
            self.play(m, m["a"])
        before = t.standings(self.s)
        seeds = t.recommended_seeds(self.s)
        t.create_playoffs(self.s, seeds)
        self.assertTrue(all(r["rank"] is None for r in t.overall_standings(self.s)))
        semis = [m for m in self.s["matches"] if m["stage"] == "Semi-final"]
        for m in semis:
            self.play(m, m["b"])
        final = next(m for m in self.s["matches"] if m["stage"] == "Final")
        third = next(m for m in self.s["matches"] if m["stage"] == "Third place")
        self.assertTrue(all(r["played"] == 4 for r in t.overall_standings(self.s)))
        self.play(third, third["b"])
        partial = {r["id"]: r for r in t.overall_standings(self.s)}
        self.assertEqual(partial[third["b"]]["rank"], 3)
        self.assertIsNone(partial[final["a"]]["rank"])
        self.play(final, final["b"])
        rows = t.overall_standings(self.s)
        self.assertEqual([r["rank"] for r in rows], [1, 2, 3, 4])
        self.assertEqual(rows[0]["id"], final["b"])
        self.assertTrue(
            all(r["played"] == 5 and r["won"] + r["lost"] == 5 for r in rows)
        )
        t.correct(self.s, final["id"], final["a"])
        t.correct(self.s, third["id"], third["a"])
        rows = t.overall_standings(self.s)
        self.assertEqual(rows[0]["id"], final["a"])
        self.assertEqual(rows[2]["id"], third["a"])
        self.assertEqual(t.standings(self.s), before)
        t.reset_matches(self.s)
        self.assertTrue(
            all(
                r["rank"] is None and r["played"] == 0
                for r in t.overall_standings(self.s)
            )
        )

    def test_nonqualifier_has_no_overall_placement(self):
        t.reset_matches(self.s)
        t.save_team(self.s, "Team 5", [f"Extra {i}" for i in range(4)])
        t.generate_fixtures(self.s)
        for m in list(self.s["matches"]):
            self.play(m, m["a"])
        t.create_playoffs(self.s, t.recommended_seeds(self.s))
        row = next(r for r in t.overall_standings(self.s) if r["name"] == "Team 5")
        self.assertIsNone(row["rank"])
        self.assertEqual(row["status"], "Did not qualify")
        self.assertEqual(row["played"], 4)

    def test_single_league_ignores_legacy_groups(self):
        t.reset_matches(self.s)
        self.s["teams"][2]["group"] = "B"
        self.s["teams"][3]["group"] = "B"
        t.generate_fixtures(self.s)
        self.assertEqual(len(self.s["matches"]), 6)
        self.assertEqual(len(t.standings(self.s)), 4)
        for m in list(self.s["matches"]):
            self.play(m, m["a"])
        seeds = t.recommended_seeds(self.s)
        self.assertEqual(seeds, self.ids)
        self.assertTrue(t.league_complete(self.s))
        t.create_playoffs(self.s, seeds)

    def test_complete_legacy_schedule_without_deleting_results(self):
        t.reset_matches(self.s)
        self.s["teams"][2]["group"] = "B"
        self.s["teams"][3]["group"] = "B"
        a = t.make_match(self.ids[0], self.ids[1], label="Group A")
        b = t.make_match(self.ids[2], self.ids[3], label="Group B")
        self.s["matches"] = [a, b]
        self.play(a, a["a"])
        self.play(b, b["a"])
        self.assertFalse(t.league_complete(self.s))
        self.assertEqual(len(t.missing_league_pairs(self.s)), 4)
        self.assertEqual(t.match_label(a), "League match")
        with self.assertRaises(ValueError):
            t.create_playoffs(self.s, self.ids)
        t.add_missing_league_fixtures(self.s)
        self.assertEqual(len(self.s["matches"]), 6)
        self.assertEqual(a["winner"], self.ids[0])
        self.assertEqual(b["winner"], self.ids[2])
        self.assertFalse(t.missing_league_pairs(self.s))
        for m in self.s["matches"][2:]:
            self.play(m, m["a"])
        self.assertTrue(t.league_complete(self.s))

    def test_three_way_tie(self):
        self.play(self.fixture(0, 1), self.ids[0])
        self.play(self.fixture(1, 2), self.ids[1])
        self.play(self.fixture(0, 2), self.ids[2])
        self.play(self.fixture(0, 3), self.ids[0])
        self.play(self.fixture(1, 3), self.ids[1])
        self.play(self.fixture(2, 3), self.ids[2])
        self.assertEqual([r["rank"] for r in t.standings(self.s)], [1, 1, 1, 4])
        with self.assertRaises(ValueError):
            t.recommended_seeds(self.s)

    def test_validation(self):
        with self.assertRaises(ValueError):
            t.save_team(self.s, "Bad", ["A", "A", "B", "C"])
        with self.assertRaises(ValueError):
            t.set_courts(self.s, 5)


class StorageTests(unittest.TestCase):
    def test_persistent_and_stale_write(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "state.db"
            a = Store(db_path=p)
            a.mutate(0, lambda s: t.set_courts(s, 2))
            b = Store(db_path=p)
            self.assertEqual(b.load()["courts"], 2)
            with self.assertRaises(ConflictError):
                b.mutate(0, lambda s: t.set_courts(s, 3))
            self.assertEqual(b.load()["version"], 1)
            with self.assertRaises(ValueError):
                b.mutate(1, lambda s: t.set_courts(s, 9))
            self.assertEqual(b.load()["version"], 1)


if __name__ == "__main__":
    unittest.main()

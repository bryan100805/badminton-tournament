import unittest
import tournament as t
import ui


class WinnerOnlyTests(unittest.TestCase):
    def setUp(self):
        self.s = t.new_state()
        for i in range(4):
            t.save_team(self.s, f"Team {i+1}", [f"P{i}-{j}" for j in range(4)])
        t.generate_fixtures(self.s)

    def test_winner_only_releases_court_and_updates_rank(self):
        m = self.s["matches"][0]
        t.assign(self.s, m["id"], 1)
        t.declare(self.s, m["id"], m["a"])
        self.assertEqual(m["status"], "Completed")
        self.assertIsNone(m["court"])
        self.assertNotIn("score_a", m)
        self.assertNotIn("score_b", m)
        rows = t.standings(self.s)
        self.assertEqual(rows[0]["points"], 1)
        self.assertIsNone(rows[0]["score_diff"])
        self.assertNotIn(">Diff<", ui.ranking_table(rows))
        t.correct(self.s, m["id"], m["b"])
        self.assertEqual(t.standings(self.s)[0]["id"], m["b"])

    def test_optional_scores_and_correction(self):
        m = self.s["matches"][0]
        t.assign(self.s, m["id"], 1)
        t.declare(self.s, m["id"], m["a"])
        t.correct(self.s, m["id"], m["a"], 12, 10)
        self.assertIn(">Diff<", ui.ranking_table(t.standings(self.s)))
        t.correct(self.s, m["id"], m["a"])
        self.assertEqual(m["score_a"], 12)
        t.correct(self.s, m["id"], m["b"])
        self.assertNotIn("score_a", m)
        self.assertNotIn(">Diff<", ui.ranking_table(t.standings(self.s)))


if __name__ == "__main__":
    unittest.main()

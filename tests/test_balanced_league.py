import unittest
from collections import Counter
import tournament as t


def roster(n):
    s = t.new_state()
    for i in range(n):
        t.save_team(s, f"Team {i+1}", [f"Player {i}-{j}" for j in range(4)])
    return s


class BalancedLeagueTests(unittest.TestCase):
    def test_all_feasible_schedules(self):
        for n in range(2, 25):
            for k in t.possible_match_counts(n):
                s = roster(n)
                t.generate_fixtures(s, k)
                self.assertEqual(len(s["matches"]), n * k // 2)
                self.assertEqual(
                    len({frozenset((m["a"], m["b"])) for m in s["matches"]}), n * k // 2
                )
                self.assertEqual(
                    set(
                        Counter(
                            x for m in s["matches"] for x in (m["a"], m["b"])
                        ).values()
                    ),
                    {k},
                )
                self.assertTrue(t.league_schedule_valid(s))
                self.assertFalse(t.league_complete(s))

    def test_13_team_default_and_playoffs(self):
        s = roster(13)
        self.assertEqual(t.possible_match_counts(13), [2, 4, 6, 8, 10, 12])
        with self.assertRaises(ValueError):
            t.generate_fixtures(s, 5)
        t.generate_fixtures(s)
        self.assertEqual(t.league_target(s), 6)
        self.assertEqual(len(s["matches"]), 39)
        with self.assertRaises(ValueError):
            t.add_missing_league_fixtures(s)
        for m in s["matches"]:
            t.assign(s, m["id"], 1)
            t.declare(s, m["id"], m["a"], 11, 5)
        self.assertTrue(t.league_complete(s))
        self.assertTrue(all(r["played"] == 6 for r in t.standings(s)))
        seeds = [r["id"] for r in t.standings(s)[:4]]
        t.create_playoffs(s, seeds)
        for m in list(s["matches"])[39:]:
            t.assign(s, m["id"], 1)
            t.declare(s, m["id"], m["a"])
        for m in list(s["matches"])[41:]:
            t.assign(s, m["id"], 1)
            t.declare(s, m["id"], m["a"])
        self.assertEqual(len(s["matches"]), 43)
        self.assertEqual([r["rank"] for r in t.overall_standings(s)[:4]], [1, 2, 3, 4])
        t.reset_matches(s)
        self.assertNotIn("league_matches_per_team", s)
        self.assertEqual(len(s["teams"]), 13)

    def test_score_validation_and_correction(self):
        s = roster(4)
        t.generate_fixtures(s)
        m = s["matches"][0]
        t.assign(s, m["id"], 1)
        for scores in [(None, 1), (1, 1), (5, 11), (-1, 0)]:
            with self.assertRaises(ValueError):
                t.declare(s, m["id"], m["a"], *scores)
        self.assertEqual(m["status"], "In play")
        t.declare(s, m["id"], m["a"], 11, 5)
        self.assertEqual(t.standings(s)[0]["score_diff"], 6)
        t.correct(s, m["id"], m["a"], 11, 8)
        self.assertEqual(t.standings(s)[0]["score_diff"], 3)
        t.correct(s, m["id"], m["b"])
        self.assertIsNone(t.standings(s)[0]["score_diff"])

    def test_three_way_tie_score_diff(self):
        s = roster(4)
        t.generate_fixtures(s)
        ids = [x["id"] for x in s["teams"]]
        for a, b, w, sa, sb in [
            (0, 1, 0, 11, 5),
            (0, 2, 2, 9, 11),
            (0, 3, 0, 11, 0),
            (1, 2, 1, 11, 9),
            (1, 3, 1, 11, 5),
            (2, 3, 2, 11, 8),
        ]:
            m = next(m for m in s["matches"] if (m["a"], m["b"]) == (ids[a], ids[b]))
            t.assign(s, m["id"], 1)
            t.declare(s, m["id"], ids[w], sa, sb)
        rows = t.standings(s)
        self.assertEqual([r["id"] for r in rows], [ids[i] for i in (0, 2, 1, 3)])
        self.assertEqual([r["rank"] for r in rows], [1, 2, 3, 4])
        m = s["matches"][0]
        t.correct(s, m["id"], m["winner"], None, None)
        self.assertEqual([r["rank"] for r in t.standings(s)], [1, 1, 1, 4])

    def test_invalid_schedule(self):
        s = roster(13)
        t.generate_fixtures(s)
        s["matches"].pop()
        self.assertFalse(t.league_schedule_valid(s))
        self.assertFalse(t.league_complete(s))

import unittest
import tournament as t
import ui


def roster(n):
    s = t.new_state()
    for i in range(1, n + 1):
        t.save_team(s, f"Team {i}", [f"P{i}-{j}" for j in range(4)])
    return s


def result(s, a, b):
    # Team a wins against team b.
    ids = [x["id"] for x in s["teams"]]
    m = t.make_match(ids[a - 1], ids[b - 1], label="League match")
    s["matches"].append(m)
    t.assign(s, m["id"], 1)
    t.declare(s, m["id"], m["a"])


class ProvisionalRankingsTests(unittest.TestCase):
    def test_screenshot_rankings_and_cutoff(self):
        s = roster(13)
        for a, b in [
            (4, 3),
            (4, 5),
            (10, 2),
            (10, 6),
            (1, 7),
            (2, 9),
            (8, 12),
            (11, 13),
        ]:
            result(s, a, b)
        rows = t.standings(s)
        self.assertEqual(
            [r["name"] for r in rows][:6],
            ["Team 4", "Team 10", "Team 1", "Team 8", "Team 11", "Team 2"],
        )
        self.assertEqual(
            [r["rank"] for r in rows], [1, 1, 3, 3, 3, 6, 7, 7, 7, 7, 7, 7, 7]
        )
        self.assertEqual(rows[5]["win_rate"], 50.0)
        html = ui.ranking_table(rows)
        self.assertEqual(html.count('class="bt-league-zone"'), 2)
        self.assertEqual(html.count('class="bt-league-cutoff"'), 3)
        self.assertIn("T-1st", html)
        self.assertIn("T-3rd", html)
        self.assertIn("T-7th", html)
        self.assertIn("50%", html)
        self.assertIn("Provisional", html)
        self.assertNotIn("bt-place-gold", html)

    def test_points_primary_and_win_rate_secondary(self):
        s = roster(6)
        for a, b in [(1, 3), (1, 4), (2, 5), (6, 1)]:
            result(s, a, b)
        rows = t.standings(s)
        self.assertEqual(rows[0]["name"], "Team 1")
        self.assertAlmostEqual(rows[0]["win_rate"], 2 / 3 * 100)
        self.assertEqual(rows[1]["points"], 1)

    def test_zero_matches_not_penalised(self):
        s = roster(4)
        result(s, 1, 2)
        rows = t.standings(s)
        self.assertEqual([r["rank"] for r in rows], [1, 2, 2, 2])
        self.assertIsNone(rows[2]["win_rate"])
        self.assertIn("—", ui.ranking_table(rows))

    def test_no_results_no_qualification_highlight(self):
        html = ui.ranking_table(t.standings(roster(13)))
        self.assertNotIn('class="bt-league-zone"', html)
        self.assertNotIn('class="bt-league-cutoff"', html)

    def test_head_to_head_after_equal_win_rates(self):
        s = roster(4)
        for a, b in [(2, 1), (1, 3), (4, 2)]:
            result(s, a, b)
        rows = t.standings(s)
        group = [r for r in rows if r["name"] in ("Team 1", "Team 2")]
        self.assertEqual([r["name"] for r in group], ["Team 2", "Team 1"])
        self.assertEqual([r["rank"] for r in group], [2, 3])

    def test_confirmed_medals_and_completed_league_label(self):
        s = roster(4)
        self.assertIn(
            "League complete", ui.ranking_table(t.standings(s), complete=True)
        )
        row = {
            "rank": 1,
            "name": "Team 1",
            "played": 6,
            "won": 5,
            "lost": 1,
            "status": "Champion",
        }
        html = ui.overall_table([row])
        self.assertIn("bt-place-gold", html)
        self.assertIn("🥇", html)
        self.assertEqual(ui.ordinal(11), "11th")
        self.assertEqual(ui.ordinal(21), "21st")

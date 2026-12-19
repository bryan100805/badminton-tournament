import unittest
import tournament as rules
import ui


class UiTests(unittest.TestCase):
    def setUp(self):
        self.s = rules.new_state()
        for i in (10, 2, 11, 1):
            rules.save_team(self.s, f"Team {i}", [f"Player {i}-{j}" for j in range(4)])

    def test_natural_order(self):
        self.assertEqual(
            sorted(["Team 1", "Team 10", "Team 11", "Team 2"], key=rules.team_sort_key),
            ["Team 1", "Team 2", "Team 10", "Team 11"],
        )
        self.assertEqual(
            [r["name"] for r in rules.standings(self.s)],
            ["Team 1", "Team 2", "Team 10", "Team 11"],
        )
        self.assertEqual([r["rank"] for r in rules.standings(self.s)], [1, 1, 1, 1])

    def test_team_cards(self):
        html = ui.teams(self.s)
        positions = [
            html.index(f">{n}</span>")
            for n in ("Team 1", "Team 2", "Team 10", "Team 11")
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(html.count('class="bt-member"'), 16)

    def test_played_match_stays_ranked_by_wins(self):
        a, b = self.s["teams"][:2]
        rules.generate_fixtures(self.s)
        m = next(m for m in self.s["matches"] if {m["a"], m["b"]} == {a["id"], b["id"]})
        rules.assign(self.s, m["id"], 1)
        self.assertIn("In play", ui.courts(self.s))
        rules.declare(self.s, m["id"], a["id"])
        rows = rules.standings(self.s)
        self.assertEqual(rows[0]["name"], "Team 10")
        self.assertEqual(rows[0]["rank"], 1)
        by_number = sorted(rows, key=lambda r: rules.team_sort_key(r["name"]))
        self.assertEqual(by_number[2]["rank"], 1)

    def test_overall_table(self):
        rows = [
            {
                "rank": 1,
                "name": "Champion <A>",
                "played": 5,
                "won": 4,
                "lost": 1,
                "status": "Champion",
            },
            {
                "rank": None,
                "name": "Team 2",
                "played": 4,
                "won": 1,
                "lost": 3,
                "status": "Did not qualify",
            },
        ]
        html = ui.overall_table(rows)
        self.assertIn("Champion &lt;A&gt;", html)
        self.assertIn("Did not qualify", html)
        self.assertIn(">—</span>", html)
        self.assertIn("🥇", html)

    def test_no_group_labels_and_points_order(self):
        self.s["teams"][1]["group"] = "B"
        a, b = self.s["teams"][:2]
        rules.generate_fixtures(self.s)
        m = next(m for m in self.s["matches"] if {m["a"], m["b"]} == {a["id"], b["id"]})
        rules.assign(self.s, m["id"], 1)
        m["label"] = "Group B"
        self.assertNotIn("Group B", ui.courts(self.s))
        self.assertNotIn("Group A", ui.teams(self.s))
        self.assertNotIn("Group B", ui.teams(self.s))
        rules.declare(self.s, m["id"], a["id"])
        rows = rules.standings(self.s)
        self.assertEqual(rows[0]["name"], "Team 10")
        self.assertEqual(rows[0]["points"], 1)
        html = ui.ranking_table(rows)
        self.assertIn(">Pts</th>", html)
        self.assertIn("League standings", html)
        self.assertNotIn("Group B", html)
        self.assertLess(html.index(">Team 10</td>"), html.index(">Team 2</td>"))

    def test_waiting_rally(self):
        html = ui.waiting_rally("Waiting <now>", "Finish & release")
        self.assertEqual(html.count('class="bt-rally-player '), 2)
        self.assertIn("bt-rally-right", html)
        self.assertIn("bt-rally-shuttle", html)
        self.assertIn("Waiting &lt;now&gt;", html)
        self.assertIn("Finish &amp; release", html)
        self.assertIn('aria-hidden="true"', html)
        self.assertIn("@keyframes bt-rally-flight", ui.CSS)
        self.assertIn("prefers-reduced-motion:reduce", ui.CSS)

    def test_knockout_bracket_live_progression(self):
        from copy import deepcopy

        s = self.s
        html = ui.knockout_bracket(s)
        self.assertIn("Awaiting qualification", html)
        self.assertIn("Winner of SF1", html)
        self.assertIn("Loser of SF2", html)
        rules.generate_fixtures(s)
        for m in list(s["matches"]):
            rules.assign(s, m["id"], 1)
            rules.declare(s, m["id"], m["a"])
        seeds = [t["id"] for t in s["teams"]]
        rules.create_playoffs(s, seeds)
        semis = [m for m in s["matches"] if m["stage"] == "Semi-final"]
        s1, s2 = semis
        html = ui.knockout_bracket(s)
        self.assertNotIn("Awaiting qualification", html)
        for t in s["teams"]:
            self.assertIn(t["name"], html)
        rules.assign(s, s1["id"], 2)
        self.assertIn("Court 2", ui.knockout_bracket(s))
        rules.declare(s, s1["id"], s1["a"])
        html = ui.knockout_bracket(s)
        final_section = html.split("bt-bracket-match bt-bracket-final", 1)[1].split(
            "bt-bracket-match bt-bracket-third", 1
        )[0]
        self.assertIn(rules.team(s, s1["a"])["name"], final_section)
        self.assertIn("Winner of SF2", final_section)
        self.assertIn("✓ Won", html)
        rules.assign(s, s2["id"], 1)
        rules.declare(s, s2["id"], s2["a"])
        final = next(m for m in s["matches"] if m["stage"] == "Final")
        third = next(m for m in s["matches"] if m["stage"] == "Third place")
        rules.assign(s, final["id"], 1)
        rules.declare(s, final["id"], final["a"])
        rules.assign(s, third["id"], 2)
        rules.declare(s, third["id"], third["b"])
        before = deepcopy(s)
        html = ui.knockout_bracket(s)
        self.assertEqual(html.count("✓ Won"), 4)
        self.assertNotIn("Awaiting results", html)
        self.assertEqual(s, before)
        rules.correct(s, final["id"], final["b"])
        changed = ui.knockout_bracket(s)
        self.assertNotEqual(html, changed)
        self.assertEqual(rules.overall_standings(s)[0]["id"], final["b"])

    def test_escape(self):
        self.s["teams"][0]["members"][0] = "<script> & name"
        self.assertNotIn("<script>", ui.teams(self.s))
        self.assertIn("&lt;script&gt; &amp; name", ui.teams(self.s))
        self.assertIn("&lt;test&gt;", ui.hero("<test>", "test"))


if __name__ == "__main__":
    unittest.main()

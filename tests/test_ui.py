import unittest
import tournament as rules
import ui

class UiTests(unittest.TestCase):
    def setUp(self):
        self.s=rules.new_state()
        for i in (10,2,11,1):
            rules.save_team(self.s,f"Team {i}",[f"Player {i}-{j}" for j in range(4)])

    def test_natural_order(self):
        self.assertEqual(sorted(["Team 1","Team 10","Team 11","Team 2"],key=rules.team_sort_key),
                         ["Team 1","Team 2","Team 10","Team 11"])
        self.assertEqual([r["name"] for r in rules.standings(self.s)],
                         ["Team 1","Team 2","Team 10","Team 11"])
        self.assertEqual([r["rank"] for r in rules.standings(self.s)],[1,1,1,1])

    def test_team_cards(self):
        html=ui.teams(self.s)
        positions=[html.index(f">{n}</span>") for n in ("Team 1","Team 2","Team 10","Team 11")]
        self.assertEqual(positions,sorted(positions))
        self.assertEqual(html.count('class="bt-member"'),16)

    def test_played_match_stays_ranked_by_wins(self):
        a,b=self.s["teams"][:2]
        rules.generate_fixtures(self.s)
        m=next(m for m in self.s["matches"] if {m["a"],m["b"]}=={a["id"],b["id"]})
        rules.assign(self.s,m["id"],1)
        self.assertIn("In play",ui.courts(self.s))
        rules.declare(self.s,m["id"],a["id"])
        rows=rules.standings(self.s)
        self.assertEqual(rows[0]["name"],"Team 10")
        self.assertEqual(rows[0]["rank"],1)
        by_number=sorted(rows,key=lambda r:rules.team_sort_key(r["name"]))
        self.assertEqual(by_number[2]["rank"],1)

    def test_overall_table(self):
        rows=[{"rank":1,"name":"Champion <A>","played":5,"won":4,"lost":1,"status":"Champion"},
              {"rank":None,"name":"Team 2","played":4,"won":1,"lost":3,"status":"Did not qualify"}]
        html=ui.overall_table(rows)
        self.assertIn("Champion &lt;A&gt;",html)
        self.assertIn("Did not qualify",html)
        self.assertIn(">—</span>",html)
        self.assertIn("🥇",html)

    def test_no_group_labels_and_points_order(self):
        self.s["teams"][1]["group"]="B"
        a,b=self.s["teams"][:2]
        rules.generate_fixtures(self.s)
        m=next(m for m in self.s["matches"] if {m["a"],m["b"]}=={a["id"],b["id"]})
        rules.assign(self.s,m["id"],1)
        m["label"]="Group B"
        self.assertNotIn("Group B",ui.courts(self.s))
        self.assertNotIn("Group A",ui.teams(self.s))
        self.assertNotIn("Group B",ui.teams(self.s))
        rules.declare(self.s,m["id"],a["id"])
        rows=rules.standings(self.s)
        self.assertEqual(rows[0]["name"],"Team 10")
        self.assertEqual(rows[0]["points"],1)
        html=ui.ranking_table(rows)
        self.assertIn(">Pts</th>",html)
        self.assertIn("League standings",html)
        self.assertNotIn("Group B",html)
        self.assertLess(html.index(">Team 10</td>"),html.index(">Team 2</td>"))

    def test_escape(self):
        self.s["teams"][0]["members"][0]="<script> & name"
        self.assertNotIn("<script>",ui.teams(self.s))
        self.assertIn("&lt;script&gt; &amp; name",ui.teams(self.s))
        self.assertIn("&lt;test&gt;",ui.hero("<test>","test"))

if __name__=="__main__":
    unittest.main()

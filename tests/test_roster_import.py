from io import BytesIO
from pathlib import Path
import unittest
from openpyxl import Workbook
from roster_import import read_roster, register_roster, HEADERS
import tournament as rules
from storage import Store
from tempfile import TemporaryDirectory


def make_roster(records, headers=HEADERS):
    wb = Workbook()
    sheet = wb.active
    sheet.title = "Participants"
    for col, value in enumerate(headers, 2):
        sheet.cell(8, col, value)
    for row, record in enumerate(records, 9):
        for col, value in enumerate(record, 2):
            sheet.cell(row, col, value)
    buf = BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def sample():
    rows = [
        (i + 1, "PTE", f"Player {i+1}", "Y", f"Team {i//4+1}", i + 2) for i in range(8)
    ]
    rows.extend(
        [
            (9, "ME1", "Judge", "Y", "Conducting", 10),
            (10, "PTE", "Absent", "N", "Team 1", 11),
        ]
    )
    return rows


class RosterTests(unittest.TestCase):
    def test_read_and_exclude(self):
        teams, excluded = read_roster(make_roster(sample()))
        self.assertEqual(list(teams), ["Team 1", "Team 2"])
        self.assertEqual([len(x) for x in teams.values()], [4, 4])
        self.assertEqual(excluded, ["ME1 Judge"])

    def test_duplicate(self):
        rows = sample()
        rows[1] = (2, "PTE", "player 1", "Y", "Team 1", 3)
        with self.assertRaisesRegex(ValueError, "Duplicate participant"):
            read_roster(make_roster(rows))

    def test_team_size(self):
        with self.assertRaisesRegex(ValueError, "exactly 4"):
            read_roster(make_roster(sample()[1:]))

    def test_headers(self):
        with self.assertRaisesRegex(ValueError, "Unexpected spreadsheet layout"):
            read_roster(make_roster(sample(), ("wrong",) + HEADERS[1:]))

    def test_register_and_persistence(self):
        teams, _ = read_roster(make_roster(sample()))
        with TemporaryDirectory() as temp:
            store = Store(db_path=Path(temp) / "tournament.db")
            store.mutate(0, lambda s: register_roster(s, teams))
            s = store.load()
            self.assertEqual(len(s["teams"]), 2)
            with self.assertRaises(ValueError):
                register_roster(s, teams)
            rules.generate_fixtures(s)
            self.assertEqual(len(s["matches"]), 1)
            m = s["matches"][0]
            rules.assign(s, m["id"], 1)
            rules.declare(s, m["id"], m["a"])
            self.assertEqual(m["status"], "Completed")

    def test_replace_roster_preserves_court_count_and_version(self):
        teams, _ = read_roster(make_roster(sample()))
        with TemporaryDirectory() as temp:
            store = Store(db_path=Path(temp) / "tournament.db")
            store.mutate(0, lambda s: register_roster(s, teams))
            store.mutate(1, lambda s: rules.set_courts(s, 2))
            updated = {"Team 9": [f"Player New {i}" for i in range(4)]}
            store.mutate(2, lambda s: register_roster(s, updated, replace=True))
            s = store.load()
            self.assertEqual(s["version"], 3)
            self.assertEqual(s["courts"], 2)
            self.assertEqual([t["name"] for t in s["teams"]], ["Team 9"])
            self.assertEqual(s["matches"], [])

    def test_replacement_with_results_requires_explicit_reset(self):
        teams, _ = read_roster(make_roster(sample()))
        s = rules.new_state()
        register_roster(s, teams)
        rules.generate_fixtures(s)
        m = s["matches"][0]
        rules.assign(s, m["id"], 1)
        rules.declare(s, m["id"], m["a"])
        from copy import deepcopy

        before = deepcopy(s)
        updated = {"Team 9": [f"Player New {i}" for i in range(4)]}
        with self.assertRaisesRegex(ValueError, "explicitly cleared"):
            register_roster(s, updated, replace=True)
        self.assertEqual(s, before)
        with self.assertRaises(ValueError):
            register_roster(
                s, {"Team 9": ["Only one"]}, replace=True, clear_matches=True
            )
        self.assertEqual(s, before)
        register_roster(s, updated, replace=True, clear_matches=True)
        self.assertEqual(s["matches"], [])
        self.assertEqual([t["name"] for t in s["teams"]], ["Team 9"])

    def test_supplied_roster_if_present(self):
        p = (
            Path(__file__).resolve().parents[1]
            / "private-data"
            / "Badminton_Tournament_Team_Allocations.xlsx"
        )
        if not p.exists():
            self.skipTest("Private dataset is not included in the GitHub source.")
        teams, excluded = read_roster(p.read_bytes())
        self.assertEqual(len(teams), 13)
        self.assertEqual(sum(map(len, teams.values())), 52)
        self.assertEqual(len(excluded), 3)
        self.assertEqual(
            len({x for members in teams.values() for x in members} | set(excluded)), 55
        )
        s = rules.new_state()
        register_roster(s, teams)
        rules.generate_fixtures(s)
        self.assertEqual(len(s["matches"]), 39)
        self.assertEqual(len(s["teams"]), 13)


if __name__ == "__main__":
    unittest.main()

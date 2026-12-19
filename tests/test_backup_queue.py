import json
import unittest
from copy import deepcopy
from io import BytesIO
from tempfile import TemporaryDirectory
from pathlib import Path
from openpyxl import load_workbook
import backup
import tournament as t
import ui
from storage import Store, ConflictError


def roster(n=8):
    s = t.new_state()
    for i in range(n):
        t.save_team(s, f"Team {i+1}", [f"Person {i}-{j}" for j in range(4)])
    return s


def fixture(s, a, b):
    ids = [x["id"] for x in s["teams"]]
    return next(m for m in s["matches"] if {m["a"], m["b"]} == {ids[a], ids[b]})


class QueueTests(unittest.TestCase):
    def test_eligible_disjoint_and_no_mutation(self):
        s = roster(13)
        t.generate_fixtures(s, 6)
        live = s["matches"][0]
        t.assign(s, live["id"], 1)
        before = deepcopy(s)
        queue = t.upcoming_queue(s)
        self.assertEqual(s, before)
        self.assertEqual(len(queue), 4)
        self.assertEqual(len({tid for m in queue for tid in (m["a"], m["b"])}), 8)
        self.assertTrue(
            all(
                m["status"] == "Pending"
                and not ({m["a"], m["b"]} & {live["a"], live["b"]})
                for m in queue
            )
        )
        self.assertEqual(queue, t.upcoming_queue(s))
        html = ui.upcoming_cards(s, queue)
        self.assertIn("Next 1", html)
        self.assertIn("Awaiting court", html)
        t.assign(s, queue[0]["id"], 2)
        self.assertNotIn(queue[0], t.upcoming_queue(s))
        t.declare(s, live["id"], live["a"])
        self.assertNotIn(live, t.upcoming_queue(s))

    def test_full_courts_queue_and_conflict(self):
        s = roster(8)
        t.generate_fixtures(s, 7)
        t.set_courts(s, 2)
        t.assign(s, fixture(s, 0, 1)["id"], 1)
        t.assign(s, fixture(s, 2, 3)["id"], 2)
        self.assertEqual(t.assignment_options(s)[1], [])
        q = t.upcoming_queue(s)
        self.assertEqual(len(q), 2)
        self.assertEqual(len({x for m in q for x in (m["a"], m["b"])}), 4)

    def test_maximise_wave_not_greedy(self):
        s = roster(4)
        t.set_courts(s, 2)
        ids = [x["id"] for x in s["teams"]]
        s["matches"] = [
            t.make_match(ids[a], ids[b]) for a, b in [(0, 1), (0, 2), (1, 3)]
        ]
        self.assertEqual(len(t.upcoming_queue(s)), 2)
        self.assertNotIn(s["matches"][0], t.upcoming_queue(s))

    def test_empty_or_all_busy(self):
        s = roster(4)
        self.assertEqual(t.upcoming_queue(s), [])
        t.generate_fixtures(s)
        t.assign(s, fixture(s, 0, 1)["id"], 1)
        t.assign(s, fixture(s, 2, 3)["id"], 2)
        self.assertEqual(t.upcoming_queue(s), [])


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.s = roster(4)
        t.generate_fixtures(self.s)
        live = self.s["matches"][0]
        t.assign(self.s, live["id"], 1)
        t.declare(self.s, live["id"], live["a"], 11, 7)
        t.assign(self.s, fixture(self.s, 2, 3)["id"], 2)

    def test_roundtrip_and_legacy(self):
        state = backup.read_backup(backup.backup_bytes(self.s))
        self.assertEqual(state, self.s)
        self.assertEqual(backup.read_backup(json.dumps(self.s).encode()), self.s)

    def test_restore_atomic_preserves_version(self):
        with TemporaryDirectory() as d:
            store = Store(db_path=Path(d) / "test.db")
            store.mutate(0, lambda s: t.set_courts(s, 2))
            snapshot = backup.read_backup(backup.backup_bytes(self.s))
            with self.assertRaises(ConflictError):
                store.mutate(0, lambda x: backup.restore_into(x, snapshot))
            invalid = deepcopy(snapshot)
            invalid["matches"][0]["winner"] = "not-team"
            with self.assertRaises(ValueError):
                store.mutate(1, lambda x: backup.restore_into(x, invalid))
            self.assertEqual(store.load()["version"], 1)
            store.mutate(1, lambda x: backup.restore_into(x, snapshot))
            restored = store.load()
            self.assertEqual(restored["version"], 2)
            self.assertEqual(
                {k: v for k, v in restored.items() if k != "version"},
                {k: v for k, v in self.s.items() if k != "version"},
            )

    def test_bad_data_rejected(self):
        variants = []
        for key, value in [
            ("courts", 9),
            ("version", True),
            ("teams", {}),
            ("league_matches_per_team", 1),
        ]:
            s = deepcopy(self.s)
            s[key] = value
            variants.append(s)
        s = deepcopy(self.s)
        s["matches"][0]["score_a"] = 2
        variants.append(s)
        s = deepcopy(self.s)
        s["matches"][1]["a"] = "unknown"
        variants.append(s)
        s = deepcopy(self.s)
        s["teams"][1]["members"] = s["teams"][0]["members"]
        variants.append(s)
        s = deepcopy(self.s)
        s["matches"].append(deepcopy(s["matches"][0]))
        variants.append(s)
        for s in variants:
            with self.assertRaises(ValueError):
                backup.read_backup(json.dumps(s).encode())
        for raw in (b"not json", b"[]", b'{"format":"other"}'):
            with self.assertRaises(ValueError):
                backup.read_backup(raw)

    def test_playoff_restore(self):
        # Finish existing live game, then finish all pending.
        live = fixture(self.s, 2, 3)
        t.declare(self.s, live["id"], live["a"])
        for m in self.s["matches"]:
            if m["status"] == "Pending":
                t.assign(self.s, m["id"], 1)
                t.declare(self.s, m["id"], m["a"])
        ids = [x["id"] for x in self.s["teams"]]
        t.create_playoffs(self.s, ids)
        for m in list(self.s["matches"])[-2:]:
            t.assign(self.s, m["id"], 1)
            t.declare(self.s, m["id"], m["a"])
        self.assertEqual(backup.read_backup(backup.backup_bytes(self.s)), self.s)

    def test_xlsx_results_only_and_formula_safe(self):
        self.s["teams"][0]["name"] = "=1+1"
        wb = load_workbook(BytesIO(backup.results_workbook(self.s)))
        self.assertEqual(
            wb.sheetnames,
            ["League standings", "Matches", "Overall standings", "Summary"],
        )
        self.assertEqual(wb["Matches"].max_row, len(self.s["matches"]) + 1)
        self.assertEqual(wb["League standings"].max_row, len(self.s["teams"]) + 1)
        for ws in wb:
            self.assertTrue(all(c.data_type != "f" for row in ws for c in row))
            self.assertTrue(
                all("Person " not in str(c.value) for row in ws for c in row)
            )
        self.assertIn("=1+1", [c.value for c in wb["League standings"]["B"]])

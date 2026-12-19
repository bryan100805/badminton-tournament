"""Portable tournament snapshot and spreadsheet export. No storage side effects."""

from copy import deepcopy
from datetime import datetime, timezone
from io import BytesIO
import json
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
import tournament as rules

FORMAT = "depot-badminton-backup"
SCHEMA = 1
MAX_BYTES = 1_000_000


def utc_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def backup_bytes(state):
    return json.dumps(
        {
            "format": FORMAT,
            "schema": SCHEMA,
            "exported_at": utc_timestamp(),
            "state": state,
        },
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    ).encode("utf-8")


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _str(v):
    return isinstance(v, str) and bool(v.strip()) and len(v) <= 500


def validate_snapshot(s):
    """Validate structural invariants without changing state or requiring new fixtures."""
    _check(isinstance(s, dict), "Backup must contain a tournament state.")
    _check(
        type(s.get("version")) is int and s["version"] >= 0, "Invalid state version."
    )
    _check(
        type(s.get("courts")) is int and 1 <= s["courts"] <= 4, "Invalid court count."
    )
    _check(
        isinstance(s.get("teams"), list) and isinstance(s.get("matches"), list),
        "Backup must contain teams and matches.",
    )
    _check(
        len(s["teams"]) <= 150 and len(s["matches"]) <= 12000,
        "Backup exceeds tournament limits.",
    )
    ids = set()
    names = set()
    members = set()
    teams = []
    for t in s["teams"]:
        _check(isinstance(t, dict), "Invalid team.")
        tid = t.get("id")
        name = t.get("name")
        people = t.get("members")
        group = t.get("group", "A")
        _check(_str(tid) and tid not in ids, "Duplicate or invalid team ID.")
        _check(
            _str(name) and name.strip().casefold() not in names,
            "Duplicate or invalid team name.",
        )
        _check(
            isinstance(people, list)
            and len(people) == 4
            and all(_str(p) for p in people),
            "Each team must have four valid members.",
        )
        keys = {p.strip().casefold() for p in people}
        _check(len(keys) == 4 and not (keys & members), "Team members must be unique.")
        _check(group in ("A", "B"), "Invalid legacy group.")
        ids.add(tid)
        names.add(name.strip().casefold())
        members.update(keys)
        teams.append({"id": tid, "name": name, "members": people[:], "group": group})
    mids = set()
    busy = set()
    courts = set()
    league_pairs = set()
    matches = []
    stages = {"Group", "Semi-final", "Final", "Third place"}
    for m in s["matches"]:
        _check(isinstance(m, dict), "Invalid match.")
        mid = m.get("id")
        a = m.get("a")
        b = m.get("b")
        status = m.get("status")
        stage = m.get("stage")
        _check(_str(mid) and mid not in mids, "Duplicate or invalid match ID.")
        _check(
            isinstance(a, str)
            and isinstance(b, str)
            and a in ids
            and b in ids
            and a != b,
            "Match references unknown or duplicate teams.",
        )
        _check(
            isinstance(stage, str)
            and stage in stages
            and isinstance(status, str)
            and status in ("Pending", "In play", "Completed"),
            "Invalid match stage or status.",
        )
        label = m.get("label", "")
        _check(isinstance(label, str) and len(label) <= 500, "Invalid match label.")
        court = m.get("court")
        winner = m.get("winner")
        if status == "In play":
            _check(
                type(court) is int
                and 1 <= court <= s["courts"]
                and court not in courts,
                "Invalid or occupied live court.",
            )
            _check(not ({a, b} & busy), "A team is assigned to multiple live courts.")
            courts.add(court)
            busy.update((a, b))
        else:
            _check(court is None, "Only live matches can have an assigned court.")
        _check(
            winner in (a, b) if status == "Completed" else winner is None,
            "Invalid match winner.",
        )
        score_a = m.get("score_a")
        score_b = m.get("score_b")
        if status == "Completed":
            rules.validate_scores(m, winner, score_a, score_b)
        else:
            _check(score_a is None and score_b is None, "Unfinished match has a score.")
        if stage == "Group":
            pair = frozenset((a, b))
            _check(pair not in league_pairs, "Duplicate league matchup.")
            league_pairs.add(pair)
        clean = {
            "id": mid,
            "a": a,
            "b": b,
            "stage": stage,
            "label": label,
            "status": status,
            "court": court,
            "winner": winner,
        }
        if score_a is not None:
            clean.update(score_a=score_a, score_b=score_b)
        matches.append(clean)
        mids.add(mid)
    out = {
        "version": s["version"],
        "courts": s["courts"],
        "teams": teams,
        "matches": matches,
    }
    if "league_matches_per_team" in s:
        k = s["league_matches_per_team"]
        _check(
            type(k) is int and k in rules.possible_match_counts(len(teams)),
            "Invalid configured league match count.",
        )
        out["league_matches_per_team"] = k
        _check(
            rules.league_schedule_valid(out),
            "Configured league fixture count is inconsistent.",
        )
    # Ensure the bracket can be resumed safely without changing approved seeds.
    semis = [m for m in matches if m["stage"] == "Semi-final"]
    final = [m for m in matches if m["stage"] == "Final"]
    third = [m for m in matches if m["stage"] == "Third place"]
    if semis or final or third:
        _check(
            len(semis) == 2 and len({x for m in semis for x in (m["a"], m["b"])}) == 4,
            "Invalid semi-final bracket.",
        )
        _check(
            all(m["status"] == "Completed" for m in matches if m["stage"] == "Group"),
            "Knockout bracket has unfinished league matches.",
        )
        ended = all(m["status"] == "Completed" for m in semis)
        _check(
            (len(final) == len(third) == 1) if ended else (not final and not third),
            "Invalid placement match sequence.",
        )
        if ended:
            winners = {m["winner"] for m in semis}
            losers = {m["b"] if m["winner"] == m["a"] else m["a"] for m in semis}
            _check(
                {final[0]["a"], final[0]["b"]} == winners
                and {third[0]["a"], third[0]["b"]} == losers,
                "Placement matches do not match semi-final results.",
            )
    return out


def read_backup(raw):
    _check(
        isinstance(raw, bytes) and len(raw) <= MAX_BYTES,
        "Backup must be a JSON file under 1 MB.",
    )
    try:
        doc = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid backup JSON.") from None
    _check(isinstance(doc, dict), "Backup must be a JSON object.")
    if "format" in doc:
        _check(
            doc.get("format") == FORMAT
            and type(doc.get("schema")) is int
            and doc["schema"] == SCHEMA,
            "Unsupported backup format.",
        )
        doc = doc.get("state")
    # Also support raw JSON snapshots from the older roster backup button.
    return validate_snapshot(doc)


def restore_into(current, snapshot):
    """Replace state within Store.mutate; preserve live version for stale-write protection."""
    validated = validate_snapshot(snapshot)
    version = current["version"]
    current.clear()
    current.update(deepcopy(validated))
    current["version"] = version


def summary(state):
    counts = Counter(m["status"] for m in state["matches"])
    return {
        "teams": len(state["teams"]),
        "matches": len(state["matches"]),
        "completed": counts["Completed"],
        "in_play": counts["In play"],
        "pending": counts["Pending"],
        "courts": state["courts"],
    }


def results_workbook(state):
    """Export matches, league and overall standings without private player names."""
    wb = Workbook()
    wb.remove(wb.active)

    def sheet(title, headers, rows):
        ws = wb.create_sheet(title)
        ws.append(headers)
        for row in rows:
            ws.append(row)
            # Team names and labels are plain text, never spreadsheet formulas.
            for c in ws[ws.max_row]:
                if isinstance(c.value, str):
                    c.data_type = "s"
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for c in ws[1]:
            c.fill = PatternFill("solid", fgColor="1F5547")
            c.font = Font(color="FFFFFF", bold=True)
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(
                48, max(12, max(len(str(c.value or "")) for c in col) + 3)
            )
        return ws

    names = {t["id"]: t["name"] for t in state["teams"]}
    ranks = rules.standings(state)
    ws = sheet(
        "League standings",
        [
            "Rank",
            "Team",
            "Played",
            "Won",
            "Lost",
            "Points",
            "Win %",
            "Score difference",
        ],
        [
            [
                r["rank"],
                r["name"],
                r["played"],
                r["won"],
                r["lost"],
                r["points"],
                None if r["win_rate"] is None else r["win_rate"] / 100,
                r["score_diff"],
            ]
            for r in ranks
        ],
    )
    for c in ws["G"][1:]:
        c.number_format = "0.0%"
    sheet(
        "Matches",
        [
            "Stage",
            "Match",
            "Team A",
            "Team B",
            "Status",
            "Court",
            "Winner",
            "Score A",
            "Score B",
        ],
        [
            [
                m["stage"] if m["stage"] != "Group" else "League",
                rules.match_label(m),
                names[m["a"]],
                names[m["b"]],
                m["status"],
                m["court"],
                names.get(m["winner"]),
                m.get("score_a"),
                m.get("score_b"),
            ]
            for m in state["matches"]
        ],
    )
    sheet(
        "Overall standings",
        ["Confirmed place", "Team", "Played", "Won", "Lost", "Points", "Status"],
        [
            [
                r["rank"],
                r["name"],
                r["played"],
                r["won"],
                r["lost"],
                r["points"],
                r["status"],
            ]
            for r in rules.overall_standings(state)
        ],
    )
    stats = summary(state)
    sheet(
        "Summary",
        ["Item", "Value"],
        [
            ["Exported at", utc_timestamp()],
            ["State version", state["version"]],
            ["League complete", "Yes" if rules.league_complete(state) else "No"],
            *[[k.replace("_", " ").title(), v] for k, v in stats.items()],
        ],
    )
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()

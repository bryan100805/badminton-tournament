"""Tournament rules independent of the web interface."""

from itertools import combinations
from fractions import Fraction
from uuid import uuid4
import re
import random


def team_sort_key(name):
    """Natural ordering: Team 2 precedes Team 10."""
    return tuple(
        (1, int(part)) if part.isascii() and part.isdigit() else (0, part.casefold())
        for part in re.split(r"([0-9]+)", str(name))
    )


def new_state():
    return {"version": 0, "courts": 4, "teams": [], "matches": []}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def team(state, tid):
    return next((t for t in state["teams"] if t["id"] == tid), None)


def match(state, mid):
    result = next((m for m in state["matches"] if m["id"] == mid), None)
    require(result is not None, "Match not found.")
    return result


def save_team(state, name, members, group="A", tid=None):
    name = name.strip()
    members = [m.strip() for m in members]
    require(
        name and len(members) == 4 and all(members),
        "Enter a team name and four members.",
    )
    require(len({m.casefold() for m in members}) == 4, "Enter four distinct members.")
    require(group in ("A", "B"), "Invalid group.")
    require(
        not any(
            t["name"].casefold() == name.casefold() and t["id"] != tid
            for t in state["teams"]
        ),
        "Team name already exists.",
    )
    require(
        not any(
            set(m.casefold() for m in members) & set(x.casefold() for x in t["members"])
            for t in state["teams"]
            if t["id"] != tid
        ),
        "A member is already registered in another team.",
    )
    if tid:
        t = team(state, tid)
        require(t is not None, "Team not found.")
        require(
            not state["matches"] or group == t["group"],
            "Cannot change groups after fixtures have been generated.",
        )
        t.update(name=name, members=members, group=group)
    else:
        require(not state["matches"], "Reset fixtures before adding teams.")
        state["teams"].append(
            {"id": uuid4().hex[:12], "name": name, "members": members, "group": group}
        )


def delete_team(state, tid):
    require(not state["matches"], "Reset fixtures before removing teams.")
    state["teams"] = [t for t in state["teams"] if t["id"] != tid]


def make_match(a, b, stage="Group", label=""):
    return {
        "id": uuid4().hex[:12],
        "a": a,
        "b": b,
        "stage": stage,
        "label": label,
        "status": "Pending",
        "court": None,
        "winner": None,
    }


def match_label(m):
    # Legacy stored stages and labels remain readable without a data migration.
    return "League match" if m["stage"] == "Group" else m["label"]


def missing_league_pairs(state):
    ids = [t["id"] for t in state["teams"]]
    existing = {
        frozenset((m["a"], m["b"])) for m in state["matches"] if m["stage"] == "Group"
    }
    return [
        (a, b) for a, b in combinations(ids, 2) if frozenset((a, b)) not in existing
    ]


def possible_match_counts(n):
    return [k for k in range(1, n) if n * k % 2 == 0]


def default_match_count(n):
    return max((k for k in possible_match_counts(n) if k <= 6), default=0)


def league_target(state):
    return state.get("league_matches_per_team", max(0, len(state["teams"]) - 1))


def generate_fixtures(state, matches_per_team=None):
    require(not state["matches"], "Fixtures already exist.")
    ids = [t["id"] for t in state["teams"]]
    n = len(ids)
    require(n >= 2, "Register at least two teams.")
    k = default_match_count(n) if matches_per_team is None else matches_per_team
    require(
        type(k) is int and k in possible_match_counts(n),
        "Choose a feasible equal number of matches per team.",
    )
    if k == n - 1:
        pairs = list(combinations(ids, 2))
    else:
        random.shuffle(ids)
        pairs = [
            (ids[i], ids[(i + d) % n]) for d in range(1, k // 2 + 1) for i in range(n)
        ]
        if k % 2:
            pairs.extend((ids[i], ids[i + n // 2]) for i in range(n // 2))
        random.shuffle(pairs)
    state["matches"] = [make_match(a, b, label="League match") for a, b in pairs]
    state["league_matches_per_team"] = k


def league_schedule_valid(state):
    ids = {t["id"] for t in state["teams"]}
    k = league_target(state)
    if k not in possible_match_counts(len(ids)):
        return False
    degrees = dict.fromkeys(ids, 0)
    pairs = set()
    for m in state["matches"]:
        if m["stage"] != "Group":
            continue
        a, b = m["a"], m["b"]
        pair = frozenset((a, b))
        if a not in ids or b not in ids or a == b or pair in pairs:
            return False
        pairs.add(pair)
        degrees[a] += 1
        degrees[b] += 1
    return all(d == k for d in degrees.values())


def add_missing_league_fixtures(state):
    """Complete an older split schedule without losing assignments or results."""
    require(
        "league_matches_per_team" not in state,
        "Reset to change a configured league schedule.",
    )
    require(
        not any(m["stage"] != "Group" for m in state["matches"]),
        "Remove unplayed playoffs before extending the schedule.",
    )
    pairs = missing_league_pairs(state)
    require(bool(pairs), "No missing league fixtures.")
    state["matches"].extend(make_match(a, b, label="League match") for a, b in pairs)


def set_courts(state, count):
    require(1 <= count <= 4, "Choose between one and four courts.")
    require(
        not any(
            m["status"] == "In play" and m["court"] > count for m in state["matches"]
        ),
        "Finish or release matches on the courts being closed first.",
    )
    state["courts"] = count


def assign(state, mid, court):
    m = match(state, mid)
    require(m["status"] == "Pending", "Only pending matches can be assigned.")
    require(1 <= court <= state["courts"], "Court is not active.")
    busy = [x for x in state["matches"] if x["status"] == "In play"]
    require(not any(x["court"] == court for x in busy), "Court is occupied.")
    require(
        not any({m["a"], m["b"]} & {x["a"], x["b"]} for x in busy),
        "One of these teams is already playing.",
    )
    m.update(status="In play", court=court)


def release(state, mid):
    m = match(state, mid)
    require(m["status"] == "In play", "Match is not in play.")
    m.update(status="Pending", court=None)


def validate_scores(m, winner, score_a, score_b):
    require(winner in (m["a"], m["b"]), "Invalid winner.")
    if score_a is None and score_b is None:
        return
    require(
        type(score_a) is int and type(score_b) is int and min(score_a, score_b) >= 0,
        "Enter both non-negative whole-number scores or leave both blank.",
    )
    require(
        score_a != score_b and (score_a > score_b) == (winner == m["a"]),
        "The winning team must have the higher score.",
    )


def store_scores(m, score_a, score_b):
    for key, value in (("score_a", score_a), ("score_b", score_b)):
        if value is None:
            m.pop(key, None)
        else:
            m[key] = value


def declare(state, mid, winner, score_a=None, score_b=None):
    m = match(state, mid)
    require(m["status"] == "In play", "Match is not in play.")
    validate_scores(m, winner, score_a, score_b)
    m.update(status="Completed", winner=winner, court=None)
    store_scores(m, score_a, score_b)
    advance_playoffs(state)


_UNSET = object()


def correct(state, mid, winner, score_a=_UNSET, score_b=_UNSET):
    m = match(state, mid)
    require(m["status"] == "Completed", "Only completed matches can be corrected.")
    if score_a is _UNSET and score_b is _UNSET:
        score_a, score_b = (
            (m.get("score_a"), m.get("score_b"))
            if winner == m["winner"]
            else (None, None)
        )
    validate_scores(m, winner, score_a, score_b)
    winner_changed = m["winner"] != winner
    if not winner_changed and (score_a, score_b) == (
        m.get("score_a"),
        m.get("score_b"),
    ):
        return
    if m["stage"] == "Group":
        require(
            not any(x["stage"] != "Group" for x in state["matches"]),
            "Remove unplayed playoffs first; league results are locked once playoffs start.",
        )
    if m["stage"] == "Semi-final" and winner_changed:
        later = [x for x in state["matches"] if x["stage"] in ("Final", "Third place")]
        require(
            all(x["status"] == "Pending" for x in later),
            "Cannot change a semi-final once a placement match has started.",
        )
        state["matches"] = [
            x for x in state["matches"] if x["stage"] not in ("Final", "Third place")
        ]
    m["winner"] = winner
    store_scores(m, score_a, score_b)
    advance_playoffs(state)


def standings(state, group=None):
    """Points first, then exact win rate, then eligible tie-breaks.

    A team without matches has no displayed rate; for sorting only, it shares
    the zero-win rate so it is not artificially rewarded or penalised.
    """
    rows = []
    for t in state["teams"]:
        if group is not None and t.get("group", "A") != group:
            continue
        games = [
            m
            for m in state["matches"]
            if m["stage"] == "Group"
            and m["status"] == "Completed"
            and t["id"] in (m["a"], m["b"])
        ]
        played = len(games)
        wins = sum(m["winner"] == t["id"] for m in games)
        scored = bool(games) and all(
            m.get("score_a") is not None and m.get("score_b") is not None for m in games
        )
        diff = (
            sum(
                (m["score_a"] - m["score_b"]) * (1 if m["a"] == t["id"] else -1)
                for m in games
            )
            if scored
            else None
        )
        rows.append(
            {
                "id": t["id"],
                "name": t["name"],
                "played": played,
                "won": wins,
                "points": wins,
                "lost": played - wins,
                "score_diff": diff,
                "win_rate": wins / played * 100 if played else None,
            }
        )

    # Compare exact fractions, not rounded display percentages.
    def key(r):
        return (r["points"], Fraction(r["won"], r["played"] or 1))

    rows.sort(key=lambda r: team_sort_key(r["name"]))
    resolved = []
    for score in sorted({key(r) for r in rows}, reverse=True):
        block = [r for r in rows if key(r) == score]
        if len(block) == 2:
            ids = {r["id"] for r in block}
            head = next(
                (
                    m
                    for m in state["matches"]
                    if m["stage"] == "Group"
                    and m["status"] == "Completed"
                    and {m["a"], m["b"]} == ids
                ),
                None,
            )
            if head:
                block.sort(key=lambda r: r["id"] != head["winner"])
                for r in block:
                    r["rank"] = len(resolved) + 1
                    resolved.append(r)
                continue
        if (
            all(r["score_diff"] is not None for r in block)
            and len({r["played"] for r in block}) == 1
        ):
            block.sort(key=lambda r: -r["score_diff"])
            for diff in sorted({r["score_diff"] for r in block}, reverse=True):
                tied = [r for r in block if r["score_diff"] == diff]
                rank = len(resolved) + 1
                for r in tied:
                    r["rank"] = rank
                resolved.extend(tied)
            continue
        rank = len(resolved) + 1
        for r in block:
            r["rank"] = rank
        resolved.extend(block)
    return resolved


def overall_standings(state):
    """All-stage match statistics and confirmed placements derived from playoff results.

    League standings remain separate. Unresolved placements and non-qualifiers have
    no confirmed knockout placement.
    """
    playoffs = [m for m in state["matches"] if m["stage"] != "Group"]
    status = {}
    positions = {}
    stages = {
        "Semi-final": "Semi-finalist",
        "Final": "Finalist",
        "Third place": "Third-place playoff",
    }
    for stage in ("Semi-final", "Final", "Third place"):
        for m in playoffs:
            if m["stage"] != stage:
                continue
            for tid in (m["a"], m["b"]):
                status[tid] = stages[stage]
            if m["status"] != "Completed" or m["winner"] not in (m["a"], m["b"]):
                continue
            winner = m["winner"]
            loser = m["b"] if winner == m["a"] else m["a"]
            if stage == "Semi-final":
                status[winner] = "Finalist"
                status[loser] = "Third-place playoff"
            elif stage == "Final":
                positions.update({winner: 1, loser: 2})
                status.update({winner: "Champion", loser: "Runner-up"})
            else:
                positions.update({winner: 3, loser: 4})
                status.update({winner: "Third place", loser: "Fourth place"})
    rows = []
    for t in state["teams"]:
        tid = t["id"]
        games = [
            m
            for m in state["matches"]
            if m["status"] == "Completed" and tid in (m["a"], m["b"])
        ]
        won = sum(m["winner"] == tid for m in games)
        rows.append(
            {
                "id": tid,
                "name": t["name"],
                "played": len(games),
                "won": won,
                "points": won,
                "lost": len(games) - won,
                "rank": positions.get(tid),
                "status": status.get(
                    tid, "Did not qualify" if playoffs else "League stage"
                ),
            }
        )
    order = {
        "Finalist": 0,
        "Third-place playoff": 1,
        "Semi-finalist": 2,
        "Did not qualify": 3,
        "League stage": 4,
    }
    return sorted(
        rows,
        key=lambda r: (
            r["rank"] is None,
            r["rank"] or 0,
            -r["points"],
            order.get(r["status"], 0),
            team_sort_key(r["name"]),
        ),
    )


def league_complete(state):
    games = [m for m in state["matches"] if m["stage"] == "Group"]
    return (
        bool(games)
        and league_schedule_valid(state)
        and all(m["status"] == "Completed" for m in games)
    )


def groups_complete(state):
    """Legacy API name retained for compatibility."""
    return league_complete(state)


def recommended_seeds(state):
    rows = standings(state)
    require(len(rows) >= 4, "At least four teams are needed for playoffs.")
    require(
        all(sum(r["rank"] == seed["rank"] for r in rows) == 1 for seed in rows[:4]),
        "Ranking tie needs an administrator-approved tie-break.",
    )
    return [r["id"] for r in rows[:4]]


def create_playoffs(state, seeds):
    require(league_complete(state), "Complete all league matches first.")
    require(
        not any(m["stage"] != "Group" for m in state["matches"]),
        "Playoffs already exist.",
    )
    require(
        len(seeds) == 4 and len(set(seeds)) == 4 and all(team(state, x) for x in seeds),
        "Select four distinct teams.",
    )
    state["matches"].extend(
        [
            make_match(seeds[0], seeds[3], "Semi-final", "Semi-final 1"),
            make_match(seeds[1], seeds[2], "Semi-final", "Semi-final 2"),
        ]
    )


def advance_playoffs(state):
    sf = [m for m in state["matches"] if m["stage"] == "Semi-final"]
    if len(sf) != 2 or any(m["status"] != "Completed" for m in sf):
        return
    if any(m["stage"] in ("Final", "Third place") for m in state["matches"]):
        return
    losers = [m["b"] if m["winner"] == m["a"] else m["a"] for m in sf]
    state["matches"].extend(
        [
            make_match(sf[0]["winner"], sf[1]["winner"], "Final", "Final"),
            make_match(*losers, "Third place", "Third-place playoff"),
        ]
    )


def remove_playoffs(state):
    require(
        all(
            m["status"] == "Pending" for m in state["matches"] if m["stage"] != "Group"
        ),
        "Playoff matches have already started.",
    )
    state["matches"] = [m for m in state["matches"] if m["stage"] == "Group"]


def reset_matches(state):
    state["matches"] = []
    state.pop("league_matches_per_team", None)


def assignment_options(state):
    """Return running matches, free courts and eligible pending fixtures."""
    running = [m for m in state["matches"] if m["status"] == "In play"]
    busy = {t for m in running for t in (m["a"], m["b"])}
    occupied = {m["court"] for m in running}
    free = [i for i in range(1, state["courts"] + 1) if i not in occupied]
    played = {r["id"]: r["played"] for r in standings(state)}
    available = [
        m
        for m in state["matches"]
        if m["status"] == "Pending" and not ({m["a"], m["b"]} & busy)
    ]
    available.sort(
        key=lambda m: (
            max(played[m["a"]], played[m["b"]]),
            played[m["a"]] + played[m["b"]],
        )
    )
    return running, free, available


def upcoming_queue(state):
    """Suggest a non-overlapping next wave, prioritising fewer completed games.

    Does not reserve courts or change fixtures. A bounded search finds the
    longest conflict-free wave up to the active court count, favouring earlier
    eligible fixtures. Recomputed whenever live matches/results change.
    """
    _, _, eligible = assignment_options(state)
    limit = min(
        state["courts"], len({tid for m in eligible for tid in (m["a"], m["b"])}) // 2
    )
    best = []
    budget = 20000

    def search(start, used, selected):
        nonlocal best, budget
        if len(selected) > len(best):
            best = selected[:]
        budget -= 1
        if budget <= 0:
            return True
        if len(best) == limit:
            return True
        if len(selected) + len(eligible) - start <= len(best):
            return False
        for i in range(start, len(eligible)):
            m = eligible[i]
            ids = {m["a"], m["b"]}
            if ids & used:
                continue
            if search(i + 1, used | ids, selected + [m]):
                return True
        return False

    search(0, set(), [])
    return best

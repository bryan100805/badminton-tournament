"""Tournament rules independent of the web interface."""
from itertools import combinations
from uuid import uuid4
import re

def team_sort_key(name):
    """Natural ordering: Team 2 precedes Team 10."""
    return tuple((1, int(part)) if part.isascii() and part.isdigit() else (0, part.casefold())
                 for part in re.split(r"([0-9]+)", str(name)))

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
    require(name and len(members) == 4 and all(members), "Enter a team name and four members.")
    require(len({m.casefold() for m in members}) == 4, "Enter four distinct members.")
    require(group in ("A", "B"), "Invalid group.")
    require(not any(t["name"].casefold() == name.casefold() and t["id"] != tid for t in state["teams"]), "Team name already exists.")
    require(not any(set(m.casefold() for m in members) & set(x.casefold() for x in t["members"]) for t in state["teams"] if t["id"] != tid), "A member is already registered in another team.")
    if tid:
        t = team(state, tid)
        require(t is not None, "Team not found.")
        require(not state["matches"] or group == t["group"], "Cannot change groups after fixtures have been generated.")
        t.update(name=name, members=members, group=group)
    else:
        require(not state["matches"], "Reset fixtures before adding teams.")
        state["teams"].append({"id": uuid4().hex[:12], "name": name, "members": members, "group": group})

def delete_team(state, tid):
    require(not state["matches"], "Reset fixtures before removing teams.")
    state["teams"] = [t for t in state["teams"] if t["id"] != tid]

def make_match(a, b, stage="Group", label=""):
    return {"id": uuid4().hex[:12], "a": a, "b": b, "stage": stage,
            "label": label, "status": "Pending", "court": None, "winner": None}

def match_label(m):
    # Legacy stored stages and labels remain readable without a data migration.
    return "League match" if m["stage"]=="Group" else m["label"]

def missing_league_pairs(state):
    ids=[t["id"] for t in state["teams"]]
    existing={frozenset((m["a"],m["b"])) for m in state["matches"] if m["stage"]=="Group"}
    return [(a,b) for a,b in combinations(ids,2) if frozenset((a,b)) not in existing]

def generate_fixtures(state):
    require(not state["matches"], "Fixtures already exist.")
    require(len(state["teams"])>=2, "Register at least two teams.")
    state["matches"].extend(make_match(a,b,label="League match") for a,b in missing_league_pairs(state))

def add_missing_league_fixtures(state):
    """Complete an older split schedule without losing assignments or results."""
    require(not any(m["stage"]!="Group" for m in state["matches"]),
            "Remove unplayed playoffs before extending the schedule.")
    pairs=missing_league_pairs(state)
    require(bool(pairs), "No missing league fixtures.")
    state["matches"].extend(make_match(a,b,label="League match") for a,b in pairs)

def set_courts(state, count):
    require(1 <= count <= 4, "Choose between one and four courts.")
    require(not any(m["status"] == "In play" and m["court"] > count for m in state["matches"]), "Finish or release matches on the courts being closed first.")
    state["courts"] = count

def assign(state, mid, court):
    m = match(state, mid)
    require(m["status"] == "Pending", "Only pending matches can be assigned.")
    require(1 <= court <= state["courts"], "Court is not active.")
    busy = [x for x in state["matches"] if x["status"] == "In play"]
    require(not any(x["court"] == court for x in busy), "Court is occupied.")
    require(not any({m["a"],m["b"]} & {x["a"],x["b"]} for x in busy), "One of these teams is already playing.")
    m.update(status="In play", court=court)

def release(state, mid):
    m = match(state, mid)
    require(m["status"] == "In play", "Match is not in play.")
    m.update(status="Pending", court=None)

def declare(state, mid, winner):
    m = match(state, mid)
    require(m["status"] == "In play", "Match is not in play.")
    require(winner in (m["a"],m["b"]), "Invalid winner.")
    m.update(status="Completed", winner=winner, court=None)
    advance_playoffs(state)

def correct(state, mid, winner):
    m = match(state, mid)
    require(m["status"] == "Completed", "Only completed matches can be corrected.")
    require(winner in (m["a"],m["b"]), "Invalid winner.")
    if m["winner"] == winner:
        return
    if m["stage"] == "Group":
        require(not any(x["stage"] != "Group" for x in state["matches"]), "Remove unplayed playoffs first; league results are locked once playoffs start.")
    if m["stage"] == "Semi-final":
        later = [x for x in state["matches"] if x["stage"] in ("Final","Third place")]
        require(all(x["status"] == "Pending" for x in later), "Cannot change a semi-final once a placement match has started.")
        state["matches"] = [x for x in state["matches"] if x["stage"] not in ("Final","Third place")]
    m["winner"] = winner
    advance_playoffs(state)

def standings(state, group=None):
    rows = []
    for t in state["teams"]:
        if group is not None and t.get("group","A") != group: continue
        games = [m for m in state["matches"] if m["stage"] == "Group" and m["status"] == "Completed" and t["id"] in (m["a"],m["b"])]
        wins = sum(m["winner"] == t["id"] for m in games)
        rows.append({"id":t["id"],"name":t["name"],"played":len(games),"won":wins,"points":wins,"lost":len(games)-wins})
    rows.sort(key=lambda r: (-r["won"],team_sort_key(r["name"])))
    # Only a direct completed head-to-head can resolve a two-team tie.
    resolved = []
    for w in sorted({r["won"] for r in rows},reverse=True):
        block=[r for r in rows if r["won"]==w]
        if len(block)==2:
            ids={r["id"] for r in block}
            head=next((m for m in state["matches"] if m["stage"]=="Group" and m["status"]=="Completed" and {m["a"],m["b"]}==ids),None)
            if head:
                block.sort(key=lambda r:r["id"]!=head["winner"])
                for r in block:
                    r["rank"]=len(resolved)+1
                    resolved.append(r)
                continue
        rank=len(resolved)+1
        for r in block:
            r["rank"]=rank
        resolved.extend(block)
    return resolved

def overall_standings(state):
    """All-stage match statistics and confirmed placements derived from playoff results.

    League standings remain separate. Unresolved placements and non-qualifiers have
    no confirmed knockout placement.
    """
    playoffs=[m for m in state["matches"] if m["stage"]!="Group"]
    status={}
    positions={}
    stages={"Semi-final":"Semi-finalist","Final":"Finalist","Third place":"Third-place playoff"}
    for stage in ("Semi-final","Final","Third place"):
        for m in playoffs:
            if m["stage"]!=stage:
                continue
            for tid in (m["a"],m["b"]):
                status[tid]=stages[stage]
            if m["status"]!="Completed" or m["winner"] not in (m["a"],m["b"]):
                continue
            winner=m["winner"]
            loser=m["b"] if winner==m["a"] else m["a"]
            if stage=="Semi-final":
                status[winner]="Finalist"
                status[loser]="Third-place playoff"
            elif stage=="Final":
                positions.update({winner:1,loser:2})
                status.update({winner:"Champion",loser:"Runner-up"})
            else:
                positions.update({winner:3,loser:4})
                status.update({winner:"Third place",loser:"Fourth place"})
    rows=[]
    for t in state["teams"]:
        tid=t["id"]
        games=[m for m in state["matches"] if m["status"]=="Completed" and tid in (m["a"],m["b"])]
        won=sum(m["winner"]==tid for m in games)
        rows.append({"id":tid,"name":t["name"],"played":len(games),
                     "won":won,"points":won,"lost":len(games)-won,"rank":positions.get(tid),
                     "status":status.get(tid,"Did not qualify" if playoffs else "League stage")})
    order={"Finalist":0,"Third-place playoff":1,"Semi-finalist":2,"Did not qualify":3,"League stage":4}
    return sorted(rows,key=lambda r:(r["rank"] is None,r["rank"] or 0,
                                     -r["points"],order.get(r["status"],0),team_sort_key(r["name"])))

def league_complete(state):
    games=[m for m in state["matches"] if m["stage"]=="Group"]
    return bool(games) and not missing_league_pairs(state) and all(m["status"]=="Completed" for m in games)

def groups_complete(state):
    """Legacy API name retained for compatibility."""
    return league_complete(state)

def recommended_seeds(state):
    rows=standings(state)
    require(len(rows)>=4, "At least four teams are needed for playoffs.")
    require(all(sum(r["rank"]==seed["rank"] for r in rows)==1 for seed in rows[:4]),
            "Ranking tie needs an administrator-approved tie-break.")
    return [r["id"] for r in rows[:4]]

def create_playoffs(state, seeds):
    require(league_complete(state), "Complete all league matches first.")
    require(not any(m["stage"]!="Group" for m in state["matches"]), "Playoffs already exist.")
    require(len(seeds)==4 and len(set(seeds))==4 and all(team(state,x) for x in seeds), "Select four distinct teams.")
    state["matches"].extend([make_match(seeds[0],seeds[3],"Semi-final","Semi-final 1"),make_match(seeds[1],seeds[2],"Semi-final","Semi-final 2")])

def advance_playoffs(state):
    sf=[m for m in state["matches"] if m["stage"]=="Semi-final"]
    if len(sf)!=2 or any(m["status"]!="Completed" for m in sf): return
    if any(m["stage"] in ("Final","Third place") for m in state["matches"]): return
    losers=[m["b"] if m["winner"]==m["a"] else m["a"] for m in sf]
    state["matches"].extend([make_match(sf[0]["winner"],sf[1]["winner"],"Final","Final"),make_match(*losers,"Third place","Third-place playoff")])

def remove_playoffs(state):
    require(all(m["status"]=="Pending" for m in state["matches"] if m["stage"]!="Group"), "Playoff matches have already started.")
    state["matches"]=[m for m in state["matches"] if m["stage"]=="Group"]

def reset_matches(state):
    state["matches"]=[]

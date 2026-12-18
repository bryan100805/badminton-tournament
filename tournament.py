"""Tournament rules independent of the web interface."""
from itertools import combinations
from uuid import uuid4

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

def generate_fixtures(state):
    require(not state["matches"], "Fixtures already exist.")
    groups = {g: [t["id"] for t in state["teams"] if t["group"] == g] for g in ("A", "B")}
    require(sum(map(len, groups.values())) >= 2, "Register at least two teams.")
    require(all(len(ids) != 1 for ids in groups.values()), "Each occupied group needs at least two teams.")
    for g, ids in groups.items():
        for a,b in combinations(ids, 2):
            state["matches"].append(make_match(a,b,label="Group "+g))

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
        require(not any(x["stage"] != "Group" for x in state["matches"]), "Remove unplayed playoffs first; group results are locked once playoffs start.")
    if m["stage"] == "Semi-final":
        later = [x for x in state["matches"] if x["stage"] in ("Final","Third place")]
        require(all(x["status"] == "Pending" for x in later), "Cannot change a semi-final once a placement match has started.")
        state["matches"] = [x for x in state["matches"] if x["stage"] not in ("Final","Third place")]
    m["winner"] = winner
    advance_playoffs(state)

def standings(state, group):
    rows = []
    for t in state["teams"]:
        if t["group"] != group: continue
        games = [m for m in state["matches"] if m["stage"] == "Group" and m["status"] == "Completed" and t["id"] in (m["a"],m["b"])]
        wins = sum(m["winner"] == t["id"] for m in games)
        rows.append({"id":t["id"],"name":t["name"],"played":len(games),"won":wins,"lost":len(games)-wins})
    rows.sort(key=lambda r: (-r["won"],r["name"].casefold()))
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

def groups_complete(state):
    games=[m for m in state["matches"] if m["stage"]=="Group"]
    return bool(games) and all(m["status"]=="Completed" for m in games)

def recommended_seeds(state):
    groups=[standings(state,g) for g in ("A","B")]
    groups=[g for g in groups if g]
    n=4 if len(groups)==1 else 2
    require(all(len(g)>=n for g in groups), "At least four teams in one group or two per group are needed for playoffs.")
    for g in groups:
        require(all(sum(r["rank"]==s["rank"] for r in g)==1 for s in g[:n]), "Ranking tie needs an administrator-approved tie-break.")
    if len(groups)==1:
        return [r["id"] for r in groups[0][:4]]
    a,b=groups
    return [a[0]["id"],b[0]["id"],a[1]["id"],b[1]["id"]]

def create_playoffs(state, seeds):
    require(groups_complete(state), "Complete all group matches first.")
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

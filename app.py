"""Run with: streamlit run app.py"""
import os
import hmac
import random
import streamlit as st
import tournament as rules
from storage import Store, ConflictError

st.set_page_config(page_title="Badminton Championship", page_icon="🏸", layout="wide")

def config(key, default=None):
    try:
        return st.secrets.get(key, default)
    except FileNotFoundError:
        return default

@st.cache_resource
def get_store():
    mode=config("storage", "sqlite")
    if mode=="sqlite":
        return Store()
    if mode=="sheets":
        import gspread
        client=gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
        sheet=client.open_by_key(st.secrets["spreadsheet_id"]).worksheet(config("worksheet_name","Tournament"))
        return Store(sheet=sheet)
    raise ValueError("Invalid storage mode.")

try:
    store=get_store()
except Exception:
    st.error("Storage is unavailable. Ask the administrator to check configuration.")
    st.stop()

@st.cache_data(ttl=8, show_spinner=False)
def public_data():
    return store.load()

def data(cached=False):
    try:
        return public_data() if cached else store.load()
    except Exception:
        st.error("Unable to load tournament data. Please refresh or contact the administrator.")
        st.stop()

def name(s, tid):
    t=rules.team(s,tid)
    return t["name"] if t else "TBD"

def matchup(s,m):
    return f"{name(s,m['a'])}  vs  {name(s,m['b'])}"

def change(s, fn, message):
    try:
        store.mutate(s["version"],fn)
    except (ValueError,ConflictError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("Unable to save. Refresh to check whether the change was applied.")
        return
    public_data.clear()
    st.session_state["notice"]=message
    st.rerun()

def court_view(s):
    st.subheader("Live courts")
    st.caption(f"{s['courts']} active courts")
    for start in (1,3):
        cols=st.columns(2)
        for court,col in zip(range(start,start+2),cols):
            with col:
                with st.container(border=True):
                    st.markdown(f"### Court {court}")
                    m=next((m for m in s["matches"] if m["status"]=="In play" and m["court"]==court),None)
                    if court>s["courts"]:
                        st.caption("🔒 Closed")
                    elif m:
                        st.caption("🟢 In play")
                        st.markdown(f"**{name(s,m['a'])}**")
                        st.caption("VS")
                        st.markdown(f"**{name(s,m['b'])}**")
                        st.caption(m["label"])
                    else:
                        st.success("Available")
    if not s["teams"]:
        st.info("The tournament is not yet set up.")

def rankings_view(s):
    st.subheader("Team rankings")
    st.caption("One win = one point. Equal wins are resolved by direct head-to-head for two tied teams when available; unresolved ties share a rank.")
    for g in ("A","B"):
        rows=rules.standings(s,g)
        if rows:
            st.markdown(f"### Group {g}")
            st.dataframe([{"Rank":r["rank"],"Team":r["name"],"P":r["played"],"W":r["won"],"L":r["lost"]} for r in rows],hide_index=True,use_container_width=True)
    st.caption("P = played · W = won · L = lost. Group-stage results only.")

def teams_view(s):
    st.subheader("Teams")
    if not s["teams"]: st.info("No teams registered yet.")
    for t in sorted(s["teams"],key=lambda x:(x["group"],x["name"].casefold())):
        with st.container(border=True):
            st.markdown(f"**{t['name']}** · Group {t['group']}")
            st.write("\n\n".join(f"{i+1}. {p}" for i,p in enumerate(t["members"])))

def fixtures_view(s):
    st.subheader("Matchups")
    options={t["id"]:t["name"] for t in s["teams"]}
    selected=st.selectbox("Filter by team",["All"]+list(options),format_func=lambda v:"All teams" if v=="All" else options[v],key="public_filter")
    rows=[m for m in s["matches"] if selected=="All" or selected in (m["a"],m["b"])]
    if not rows: st.info("No fixtures available.")
    for label in ("In play","Pending","Completed"):
        section=[m for m in rows if m["status"]==label]
        if not section: continue
        st.markdown(f"### {label}")
        for m in section:
            with st.container(border=True):
                st.caption(m["label"]+(f" · Court {m['court']}" if m["court"] else ""))
                st.write(matchup(s,m))
                if m["winner"]: st.success(f"Winner: {name(s,m['winner'])}")

def bracket_view(s):
    st.subheader("Knockout & prize winners")
    playoffs=[m for m in s["matches"] if m["stage"]!="Group"]
    if not playoffs:
        st.info("Playoff pairings will appear after the group stage when the administrator confirms the qualifiers.")
        return
    for title,stage in (("Semi-finals","Semi-final"),("Final","Final"),("Third-place playoff","Third place")):
        st.markdown(f"### {title}")
        selected=[m for m in playoffs if m["stage"]==stage]
        if not selected: st.caption("Awaiting semi-final results")
        for m in selected:
            with st.container(border=True):
                st.write(matchup(s,m))
                if m["winner"]: st.success(f"Winner: {name(s,m['winner'])}")
                else: st.caption(m["status"]+(f" · Court {m['court']}" if m["court"] else ""))
    f=next((m for m in playoffs if m["stage"]=="Final" and m["winner"]),None)
    third=next((m for m in playoffs if m["stage"]=="Third place" and m["winner"]),None)
    if f:
        st.markdown("### Final podium")
        st.write(f"🥇 {name(s,f['winner'])}")
        st.write(f"🥈 {name(s,f['b'] if f['winner']==f['a'] else f['a'])}")
        if third: st.write(f"🥉 {name(s,third['winner'])}")

@st.fragment(run_every="10s")
def public():
    s=data(cached=True)
    page=st.radio("Tournament",["Courts","Fixtures","Rankings","Teams","Knockout"],horizontal=True,label_visibility="collapsed",key="public_page")
    {"Courts":court_view,"Fixtures":fixtures_view,"Rankings":rankings_view,"Teams":teams_view,"Knockout":bracket_view}[page](s)
    st.caption("Automatically refreshes every 10 seconds while this page is open.")

def admin_teams(s):
    st.subheader("Team registration")
    options={t["id"]:t["name"] for t in s["teams"]}
    tid=st.selectbox("Edit team or register a new one",[None]+list(options),format_func=lambda x:"New team" if x is None else options[x])
    current=rules.team(s,tid) or {"name":"","members":[""]*4,"group":"A"}
    with st.form(f"team_form_{tid}"):
        nm=st.text_input("Team name",value=current["name"])
        members=[st.text_input(f"Member {i+1}",value=current["members"][i]) for i in range(4)]
        g=st.selectbox("Group",["A","B"],index=["A","B"].index(current["group"]))
        if st.form_submit_button("Save team",type="primary"):
            change(s,lambda x:rules.save_team(x,nm,members,g,tid),"Team saved.")
    if tid and not s["matches"]:
        if st.checkbox("Confirm removal of selected team"):
            if st.button("Remove team"): change(s,lambda x:rules.delete_team(x,tid),"Team removed.")
    teams_view(s)
    if not s["matches"] and len(s["teams"])>=4:
        if st.button("Randomise into two balanced groups"):
            def randomise(x):
                ids=x["teams"][:]
                random.shuffle(ids)
                for i,t in enumerate(ids): t["group"]="A" if i%2==0 else "B"
            change(s,randomise,"Groups randomised.")

def admin_courts(s):
    st.subheader("Court control")
    count=st.number_input("Active courts",1,4,value=s["courts"],step=1,key=f"count_{s['version']}")
    if st.button("Apply court count"):
        change(s,lambda x:rules.set_courts(x,int(count)),"Court availability updated.")
    running=[m for m in s["matches"] if m["status"]=="In play"]
    busy={t for m in running for t in (m["a"],m["b"])}
    free=[i for i in range(1,s["courts"]+1) if i not in {m["court"] for m in running}]
    available=[m for m in s["matches"] if m["status"]=="Pending" and not ({m["a"],m["b"]}&busy)]
    st.markdown("### Assign a match")
    if free and available:
        with st.form(f"assign_{s['version']}"):
            court=st.selectbox("Available court",free,format_func=lambda i:f"Court {i}")
            mid=st.selectbox("Matchup",[m["id"] for m in available],format_func=lambda mid:matchup(s,rules.match(s,mid))+" · "+rules.match(s,mid)["label"])
            if st.form_submit_button("Assign match",type="primary"):
                change(s,lambda x:rules.assign(x,mid,court),"Match assigned.")
    else:
        st.info("No available court or eligible pending matchup. Generate fixtures or finish a current match.")
    st.markdown("### Record match winner")
    if not running: st.caption("No matches currently in play.")
    for m in sorted(running,key=lambda x:x["court"]):
        with st.container(border=True):
            st.markdown(f"**Court {m['court']} · {m['label']}**")
            st.write(matchup(s,m))
            with st.form("winner_"+m["id"]):
                win=st.radio("Winning team",[None,m["a"],m["b"]],format_func=lambda t:"Select winner" if t is None else name(s,t))
                if st.form_submit_button("Confirm winner & release court",type="primary"):
                    if win is None: st.warning("Select a winner first.")
                    else: change(s,lambda x:rules.declare(x,m["id"],win),"Result saved; court released.")
            if st.button("Return match to pending",key="release_"+m["id"]):
                change(s,lambda x:rules.release(x,m["id"]),"Court released; matchup returned to pending.")
    court_view(s)

def admin_fixtures(s):
    st.subheader("Fixture management")
    if not s["matches"]:
        st.write("Generate every team-versus-team matchup within each group (round robin). Put all teams in Group A for a single league.")
        if st.button("Generate fixtures",type="primary"):
            change(s,rules.generate_fixtures,"Fixtures generated.")
    else:
        st.write(f"{sum(m['status']=='Completed' for m in s['matches'])} / {len(s['matches'])} matches completed")
    fixtures_view(s)

def admin_results(s):
    st.subheader("Correct completed result")
    finished=[m for m in s["matches"] if m["status"]=="Completed"]
    if finished:
        mid=st.selectbox("Completed match",[m["id"] for m in finished],format_func=lambda i:matchup(s,rules.match(s,i)))
        m=rules.match(s,mid)
        winner=st.radio("Correct winner",[m["a"],m["b"]],index=0 if m["winner"]==m["a"] else 1,format_func=lambda t:name(s,t),key="correct_"+mid)
        if st.button("Save correction"):
            change(s,lambda x:rules.correct(x,mid,winner),"Result corrected.")
    else: st.info("No completed matches.")
    rankings_view(s)

def admin_playoffs(s):
    st.subheader("Knockout stage")
    existing=any(m["stage"]!="Group" for m in s["matches"])
    if existing:
        bracket_view(s)
        if all(m["status"]=="Pending" for m in s["matches"] if m["stage"]!="Group"):
            if st.button("Remove unplayed playoffs"): change(s,rules.remove_playoffs,"Playoffs removed.")
        return
    if not rules.groups_complete(s):
        st.info("Finish all group-stage matches before creating semi-finals.")
        return
    try:
        seeds=rules.recommended_seeds(s)
        st.write(f"Semi-final 1: {name(s,seeds[0])} vs {name(s,seeds[3])}")
        st.write(f"Semi-final 2: {name(s,seeds[1])} vs {name(s,seeds[2])}")
        if st.button("Confirm qualifiers & generate semi-finals",type="primary"):
            change(s,lambda x:rules.create_playoffs(x,seeds),"Semi-finals generated.")
    except ValueError as e:
        st.warning(str(e))
        if len(s["teams"])>=4:
            st.write("If a tie remains, apply your agreed tie-break (e.g. a playoff conducted separately), then enter the four approved seeds. Seed 1 plays seed 4; seed 2 plays seed 3.")
            with st.form("manual_seeds"):
                ids=[t["id"] for t in s["teams"]]
                seeds=[st.selectbox(f"Seed {n+1}",ids,index=n,format_func=lambda t:name(s,t)) for n in range(4)]
                approved=st.checkbox("I confirm that these qualifiers were determined according to the agreed tournament rules.")
                if st.form_submit_button("Generate semi-finals"):
                    if approved: change(s,lambda x:rules.create_playoffs(x,seeds),"Semi-finals generated.")
                    else: st.warning("Confirm the qualifiers first.")
    rankings_view(s)

def admin():
    password=os.environ.get("TOURNAMENT_ADMIN_PASSWORD") or config("admin_password","")
    if not password or password.startswith("REPLACE_"):
        st.warning("Admin access is not configured. Set a strong admin_password in secrets.")
        return
    if not st.session_state.get("authenticated"):
        with st.form("login"):
            entered=st.text_input("Admin password",type="password")
            if st.form_submit_button("Sign in"):
                if hmac.compare_digest(entered.encode(),str(password).encode()):
                    st.session_state["authenticated"]=True
                    st.rerun()
                else: st.error("Incorrect password.")
        return
    left,right=st.columns(2)
    if left.button("Refresh data"): st.rerun()
    if right.button("Sign out"):
        st.session_state["authenticated"]=False
        st.rerun()
    s=data()
    if "notice" in st.session_state: st.success(st.session_state.pop("notice"))
    page=st.radio("Admin controls",["Courts","Teams","Fixtures","Results","Knockout","Reset"],horizontal=True,key="admin_page")
    if page=="Reset":
        st.warning("Reset clears every match and result but keeps team registration.")
        if st.text_input("Type RESET to confirm")=="RESET" and st.button("Reset all matches"):
            change(s,rules.reset_matches,"Matches and results reset.")
    else:
        {"Courts":admin_courts,"Teams":admin_teams,"Fixtures":admin_fixtures,"Results":admin_results,"Knockout":admin_playoffs}[page](s)

st.title("🏸 "+config("event_name","Depot Badminton Championship"))
st.caption(config("event_subtitle","Tournament dashboard"))
mode=st.radio("Access",["Participant","Admin"],horizontal=True,label_visibility="collapsed")
if mode=="Participant":
    public()
else:
    admin()

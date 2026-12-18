"""Escaped, responsive presentation helpers. No storage or tournament mutations."""
from html import escape
from tournament import team_sort_key, team, match_label

CSS = """<style>
.block-container {max-width: 1100px; padding-top: 2rem; padding-bottom: 3rem;}
.bt-hero {background: linear-gradient(120deg,#10253d 0%,#114c58 65%,#087f76 100%); padding: 28px 32px; border-radius: 22px; color: #fff; margin-bottom: 12px; display:flex; align-items:center; gap:20px; box-shadow:0 8px 25px #10253d18;}
.bt-hero-icon {font-size: 39px; width:68px; height:68px; display:grid; place-items:center; background:#ffffff20; border:1px solid #ffffff38; border-radius:18px; flex-shrink:0;}
.bt-hero-title {font-size:clamp(1.4rem,3vw,2.1rem); font-weight:800; line-height:1.2; letter-spacing:-.03em; color:white;}
.bt-hero-sub {color:#c8ede8; margin-top:6px; font-size:.95rem;}
.bt-grid {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; margin:4px 0 14px;}
.bt-card {background:#fff; color:#14273e; border:1px solid #dce6ee; border-radius:17px; padding:18px 20px; overflow-wrap:anywhere; box-shadow:0 3px 12px #21394c08;}
.bt-card-head {display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:12px;}
.bt-title {font-size:1.16rem; font-weight:800; line-height:1.25;}
.bt-pill {display:inline-block; border-radius:100px; font-size:.76rem; font-weight:750; padding:5px 10px; white-space:nowrap;}
.bt-a {--accent:#087b72; --tint:#e2f5f1;}
.bt-b {--accent:#7450bb; --tint:#f0eafb;}
.bt-team {border-top:4px solid var(--accent);}
.bt-group {background:var(--tint); color:var(--accent);}
.bt-member {display:flex; gap:10px; align-items:baseline; border-top:1px solid #edf1f5; padding:9px 0; font-size:.93rem; line-height:1.4;}
.bt-member:last-child {padding-bottom:0;}
.bt-member-num {color:var(--accent); background:var(--tint); border-radius:7px; font-size:.76rem; font-weight:750; min-width:24px; text-align:center; padding:3px 4px;}
.bt-live {border-left:5px solid #14a28e; background:linear-gradient(120deg,#fff,#f0fcf8);}
.bt-ready {border-left:5px solid #79b73d;}
.bt-closed {border-left:5px solid #a6b4c4; background:#edf2f7;}
.bt-pending {border-left:5px solid #d59124;}
.bt-done {border-left:5px solid #397ac4;}
.bt-live .bt-pill {background:#d6f4e8; color:#08745c;}
.bt-ready .bt-pill {background:#e9f5d8; color:#416b19;}
.bt-closed .bt-pill {background:#dbe3ed; color:#42546a;}
.bt-pending .bt-pill {background:#fff0d2; color:#88500b;}
.bt-done .bt-pill {background:#e1edff; color:#235c9d;}
.bt-versus {text-align:center; padding:12px 0 5px; font-size:1.1rem; font-weight:750; line-height:1.25;}
.bt-vs {display:block;font-size:.72rem; color:#64748b; letter-spacing:.14em; margin:7px 0; font-weight:700;}
.bt-meta {color:#63758b; font-size:.82rem; margin-top:9px; }
.bt-result {background:#e4f6eb; color:#176640; padding:9px 12px; border-radius:9px; margin-top:10px; font-weight:700; font-size:.9rem;}
.bt-count {display:flex; flex-wrap:wrap; gap:10px; margin:0 0 14px;}
.bt-count span {padding:8px 12px; border:1px solid #dce6ee; border-radius:11px; background:white; color:#42546a; font-size:.88rem;}
.bt-count strong {color:#14273e; margin-right:4px;}
.bt-standing {margin:10px 0 18px; padding:0; overflow:hidden;}
.bt-table-wrap {overflow-x:auto;}
.bt-table-head {padding:13px 17px; font-size:1.05rem; font-weight:800; background:var(--tint); color:var(--accent);}
.bt-table {border-collapse:collapse; width:100%; font-size:.95rem; color:#14273e; margin:0;}
.bt-table th {background:#f8fafc; color:#63758b; text-transform:uppercase; font-size:.75rem; letter-spacing:.04em;}
.bt-table th,.bt-table td {padding:11px 13px; text-align:center; border-bottom:1px solid #e7eef3;}
.bt-table th:nth-child(2),.bt-table td:nth-child(2) {text-align:left; font-weight:700;}
.bt-table tr:last-child td {border-bottom:0;}
.bt-placement {white-space:normal; font-size:.86rem; line-height:1.2; min-width:86px;}
.bt-placement-medal {color:#81520a; font-weight:800;}
.bt-placement-neutral {color:#60738a;}
.bt-table .bt-win {color:#08745c; font-weight:800;}
.bt-table .bt-loss {color:#b44646; font-weight:700;}
.bt-rank {display:inline-grid; min-width:28px; min-height:28px; place-items:center; border-radius:8px; background:#edf2f7; color:#42546a; font-weight:800;}
.bt-rank-first {background:#fceab5;color:#81520a;}
.bt-podium {grid-template-columns:repeat(3,minmax(0,1fr));}
.bt-prize {text-align:center; font-weight:800; border-top:4px solid #d6a640;}
.bt-prize-2 {border-top-color:#a4adbc;} .bt-prize-3 {border-top-color:#b8774a;}
.bt-medal {display:block; font-size:2rem; margin-bottom:6px;}
@media(max-width:650px){.block-container{padding-top:1rem;} .bt-grid{grid-template-columns:1fr; gap:10px;} .bt-hero{padding:20px 16px;gap:12px;border-radius:16px;} .bt-hero-icon{width:46px;height:46px;font-size:28px;} .bt-card{padding:14px;} .bt-standing{padding:0;} .bt-table th,.bt-table td{padding:9px 8px;} .bt-podium{grid-template-columns:1fr;}}
/* Top-down doubles court: markings are relative to the court boundary. */
.bt-court-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
.bt-court-grid .bt-card {min-width:0;}
.bt-court-floor {position:relative; isolation:isolate; width:100%; aspect-ratio:2.45; min-height:136px; border-radius:13px; overflow:hidden; background:linear-gradient(135deg,#287f64,#196b54); color:#fff;}
.bt-court-floor.bt-court-idle {background:linear-gradient(135deg,#40896c,#33795f);}
.bt-court-floor.bt-court-off {background:linear-gradient(135deg,#8293a5,#66778b);}
.bt-court-lines {position:absolute; inset:9% 4%; border:2px solid #d9eee4; box-sizing:border-box; pointer-events:none;}
.bt-court-line {position:absolute; background:#d9eee4; display:block;}
.bt-court-h {height:2px; left:0; right:0;}
.bt-court-v {width:2px; top:0; bottom:0; transform:translateX(-50%);}
.bt-court-net {position:absolute; left:50%; top:-6%; bottom:-6%; width:0; border-left:3px dashed #f4fff9; transform:translateX(-50%);}
.bt-court-centre {top:50%; height:2px; width:35%; transform:translateY(-50%);}
.bt-court-sides {position:absolute; inset:0; display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); align-items:center; justify-items:center;}
.bt-court-team {box-sizing:border-box; width:79%; min-width:0; padding:10px 5px; border-radius:10px; background:#104d3e; border:1px solid #ffffff20; color:#fff; text-align:center; line-height:1.18; font-weight:800; font-size:clamp(.87rem,1.8vw,1.22rem); overflow-wrap:anywhere; box-shadow:0 3px 9px #133f332b;}
.bt-court-message {position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); max-width:78%; white-space:normal; text-align:center; background:#174c40; color:#fff; border-radius:9px; padding:9px 14px; font-weight:700; font-size:.86rem; line-height:1.3;}
.bt-court-off .bt-court-message {background:#3b4e62;}
.bt-court-grid .bt-meta {min-height:1.2em;}
@media(max-width:800px){.bt-court-grid{grid-template-columns:1fr;}}
@media(max-width:400px){.bt-court-floor{min-height:125px;} .bt-court-team{padding:8px 4px; font-size:.84rem;}}
</style>"""

def esc(value):
    return escape(str(value), quote=True)

def hero(title, subtitle):
    return f'<div class="bt-hero"><div class="bt-hero-icon" aria-hidden="true">🏸</div><div><div class="bt-hero-title">{esc(title)}</div><div class="bt-hero-sub">{esc(subtitle)}</div></div></div>'

def grid(cards, extra=""):
    return '<div class="bt-grid '+extra+'">' + "".join(cards) + '</div>'

def team_name(s, tid):
    t=team(s,tid)
    return esc(t["name"] if t else "TBD")

def versus(s,m):
    return f'<div class="bt-versus">{team_name(s,m["a"])}<span class="bt-vs">VS</span>{team_name(s,m["b"])}</div>'

def card(title, status, style, content=""):
    return f'<div class="bt-card {style}"><div class="bt-card-head"><span class="bt-title">{esc(title)}</span><span class="bt-pill">{esc(status)}</span></div>{content}</div>'

def court_diagram(s, m=None, closed=False):
    """A schematic doubles court, with live team names on opposite halves."""
    markings = (
        '<div class="bt-court-lines" aria-hidden="true">'
        '<span class="bt-court-line bt-court-h" style="top:8%"></span>'
        '<span class="bt-court-line bt-court-h" style="bottom:8%"></span>'
        '<span class="bt-court-line bt-court-v" style="left:5.7%"></span>'
        '<span class="bt-court-line bt-court-v" style="left:94.3%"></span>'
        '<span class="bt-court-line bt-court-v" style="left:35%"></span>'
        '<span class="bt-court-line bt-court-v" style="left:65%"></span>'
        '<span class="bt-court-line bt-court-centre" style="left:0"></span>'
        '<span class="bt-court-line bt-court-centre" style="right:0"></span>'
        '<span class="bt-court-net"></span></div>'
    )
    if m is not None and not closed:
        left, right = team_name(s,m["a"]), team_name(s,m["b"])
        content = (f'<div class="bt-court-sides">'
                   f'<div class="bt-court-team">{left}</div>'
                   f'<div class="bt-court-team">{right}</div></div>')
        label = f"{left} versus {right}"
        style = ""
    else:
        label = "Court closed" if closed else "Available"
        style = "bt-court-off" if closed else "bt-court-idle"
        content = f'<div class="bt-court-message">{label}</div>'
    return (f'<div class="bt-court-floor {style}" role="img" aria-label="{label}">'
            f'{markings}{content}</div>')

def courts(s):
    running={m["court"]:m for m in s["matches"] if m["status"]=="In play"}
    cards=[]
    for i in range(1,5):
        if i>s["courts"]:
            cards.append(card(f"Court {i}","Closed","bt-closed",court_diagram(s,closed=True)+'<div class="bt-meta">Not in use</div>'))
        elif i in running:
            m=running[i]
            cards.append(card(f"Court {i}","In play","bt-live",court_diagram(s,m)+f'<div class="bt-meta">{esc(match_label(m))}</div>'))
        else:
            cards.append(card(f"Court {i}","Available","bt-ready",court_diagram(s)+'<div class="bt-meta">Awaiting next matchup</div>'))
    stats=f'<div class="bt-count"><span><strong>{s["courts"]}</strong> Active courts</span><span><strong>{len(running)}</strong> In play</span><span><strong>{s["courts"]-len(running)}</strong> Available</span></div>'
    return stats+grid(cards,"bt-court-grid")

def teams(s):
    cards=[]
    for t in sorted(s["teams"],key=lambda t:team_sort_key(t["name"])):
        members="".join(f'<div class="bt-member"><span class="bt-member-num">{i}</span><span>{esc(p)}</span></div>' for i,p in enumerate(t["members"],1))
        cards.append(f'<div class="bt-card bt-team bt-a"><div class="bt-card-head"><span class="bt-title">{esc(t["name"])}</span></div>{members}</div>')
    return grid(cards)

def ranking_table(rows):
    body=[]
    for r in rows:
        rank_class=" bt-rank-first" if r["rank"]==1 and r["won"]>0 else ""
        body.append(f'<tr><td><span class="bt-rank{rank_class}">{r["rank"]}</span></td><td>{esc(r["name"])}</td><td>{r["played"]}</td><td class="bt-win">{r["won"]}</td><td class="bt-loss">{r["lost"]}</td><td class="bt-win">{r.get("points",r["won"])}</td></tr>')
    return f'<div class="bt-card bt-standing bt-a"><div class="bt-table-head">League standings</div><div class="bt-table-wrap"><table class="bt-table" aria-label="League standings rankings"><thead><tr><th scope="col">Rank</th><th scope="col">Team</th><th scope="col">P</th><th scope="col">W</th><th scope="col">L</th><th scope="col">Pts</th></tr></thead><tbody>{"".join(body)}</tbody></table></div></div>'

def overall_table(rows):
    """Show positions only when confirmed; include completed games in all stages."""
    body=[]
    medals={1:"🥇",2:"🥈",3:"🥉"}
    for r in rows:
        rank=r["rank"]
        rank_text=esc(rank) if rank is not None else "—"
        medal=medals.get(rank,"")
        rank_class=" bt-rank-first" if rank==1 else ""
        status_class="bt-placement-medal" if rank in (1,2,3) else "bt-placement-neutral"
        body.append(f'<tr><td><span class="bt-rank{rank_class}">{rank_text}</span></td>'
                    f'<td>{esc(r["name"])}</td><td>{r["played"]}</td>'
                    f'<td class="bt-win">{r["won"]}</td><td class="bt-loss">{r["lost"]}</td>'
                    f'<td class="bt-win">{r.get("points",r["won"])}</td><td class="bt-placement {status_class}">{medal} {esc(r["status"])}</td></tr>')
    return ('<div class="bt-card bt-standing bt-a"><div class="bt-table-head">Overall tournament standings</div>'
            '<div class="bt-table-wrap"><table class="bt-table" aria-label="Overall tournament standings">'
            '<thead><tr><th scope="col">Place</th><th scope="col">Team</th><th scope="col">P</th>'
            '<th scope="col">W</th><th scope="col">L</th><th scope="col">Pts</th><th scope="col">Status</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div></div>')

def match_cards(s,matches):
    cards=[]
    styles={"In play":"bt-live","Pending":"bt-pending","Completed":"bt-done"}
    for m in matches:
        extra=versus(s,m)
        if m["court"]:
            extra+=f'<div class="bt-meta">Court {esc(m["court"])}</div>'
        if m["winner"]:
            extra+=f'<div class="bt-result">Winner: {team_name(s,m["winner"])}</div>'
        cards.append(card(match_label(m),m["status"],styles.get(m["status"],"bt-closed"),extra))
    return grid(cards)

def podium(prizes):
    medals={1:"🥇",2:"🥈",3:"🥉"}
    names={1:"Champion",2:"Runner-up",3:"Third place"}
    return grid([f'<div class="bt-card bt-prize bt-prize-{place}"><span class="bt-medal">{medals[place]}</span><div class="bt-meta">{names[place]}</div><div class="bt-title">{esc(name)}</div></div>' for place,name in prizes],"bt-podium")

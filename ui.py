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

/* Dark surface palette; native widgets follow .streamlit/config.toml. */
.bt-hero {background:linear-gradient(125deg,#162b43,#134d52 68%,#116858); box-shadow:0 8px 26px #0004; border:1px solid #25605e;}
.bt-card {background:#192431; color:#E7EFF7; border-color:#304153; box-shadow:0 4px 14px #0003;}
.bt-a {--accent:#55D6BE; --tint:#213D3B;}
.bt-b {--accent:#C4A9FF; --tint:#352B49;}
.bt-team {border-top-color:var(--accent);}
.bt-member {border-color:#2E3D4C;}
.bt-live {border-left-color:#36C9AF; background:linear-gradient(125deg,#192B2D,#17272D);}
.bt-ready {border-left-color:#94CD62;}
.bt-closed {background:#222D3A; border-left-color:#718397;}
.bt-pending {border-left-color:#E9AE51;}
.bt-done {border-left-color:#75AEF3;}
.bt-live .bt-pill {background:#1D463D; color:#8AF0CC;}
.bt-ready .bt-pill {background:#324326; color:#C0EA8E;}
.bt-closed .bt-pill {background:#344353; color:#D0DAE7;}
.bt-pending .bt-pill {background:#4B3922; color:#FFD28C;}
.bt-done .bt-pill {background:#233F61; color:#B4D6FF;}
.bt-vs,.bt-meta,.bt-placement-neutral {color:#A9B9C9;}
.bt-result {background:#204337; color:#A4F4CD;}
.bt-count span {background:#192431; border-color:#304153; color:#B8C7D7;}
.bt-count strong {color:#F0F6FC;}
.bt-table {color:#E7EFF7; background:#192431;}
.bt-table th {background:#23313F; color:#B7C8D7;}
.bt-table th,.bt-table td {border-color:#314051;}
.bt-table .bt-win {color:#7DE2B3;}
.bt-table .bt-loss {color:#FF9C9C;}
.bt-rank {background:#304053; color:#E0E9F4;}
.bt-rank-first {background:#5A4523; color:#FFE2A0;}
.bt-placement-medal {color:#F8D68D;}
.bt-court-floor.bt-court-off {background:linear-gradient(135deg,#586779,#3F4D5E);}
.bt-prize {border-top-color:#D6A640;}
.bt-prize-2 {border-top-color:#A4ADBC;}
.bt-prize-3 {border-top-color:#B8774A;}
/* Animated waiting-state rally. All art is HTML/CSS; no network or assets needed. */
.bt-wait {display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.3fr); align-items:center; gap:18px; background:#192431; border:1px solid #304153; border-radius:17px; padding:16px; margin:4px 0 12px; color:#E7EFF7;}
.bt-wait-copy {min-width:0; padding:4px; line-height:1.45;}
.bt-wait-copy .bt-title {margin-bottom:7px; color:#E7EFF7;}
.bt-wait-detail {color:#B3C4D3; font-size:.89rem;}
.bt-rally {position:relative; width:100%; height:190px; overflow:hidden; isolation:isolate; border-radius:12px; background:radial-gradient(ellipse at 50% 8%,#284553 0%,#122634 61%,#101C29 100%); border:1px solid #314B5C;}
.bt-rally-light {position:absolute; height:2px; width:23%; top:12%; left:38.5%; background:#6BE2D5; opacity:.7; box-shadow:0 0 15px #41DCB9; border-radius:5px;}
.bt-rally-floor {position:absolute; left:6%; right:6%; bottom:6%; height:30%; background:linear-gradient(#2C806C,#1B504B); border:1px solid #8CC8B5; transform:perspective(130px) rotateX(24deg); border-radius:2px;}
.bt-rally-floor:before,.bt-rally-floor:after {content:""; position:absolute; background:#8CC8B5; opacity:.75;}
.bt-rally-floor:before {top:50%; height:1px; left:0; right:0;}
.bt-rally-floor:after {left:50%; width:1px; top:0; bottom:0;}
.bt-rally-net {position:absolute; top:43%; height:37%; width:8%; left:46%; border-top:2px solid #E0EAE9; border-right:2px solid #B0C8C9; border-left:2px solid #B0C8C9; background:repeating-linear-gradient(0deg,transparent 0 6px,#85B6BC70 6px 7px),repeating-linear-gradient(90deg,transparent 0 7px,#85B6BC70 7px 8px); transform:skewY(-7deg);}
.bt-rally-player {position:absolute; bottom:13%; left:23%; width:66px; height:109px; transform:translateX(-50%); --shirt:#55D6BE; --skin:#EBCAB2; --pants:#89A5C4; --swing:bt-swing-left;}
.bt-rally-player.bt-rally-right {left:77%; transform:translateX(-50%) scaleX(-1); --shirt:#8EAEFF; --skin:#C99373; --pants:#A2B4DA; --swing:bt-swing-right;}
.bt-rally-player span {display:block; position:absolute; box-sizing:border-box;}
.bt-rally-shadow {bottom:-3px; left:0; width:60px; height:10px; border-radius:50%; background:#081F2377; filter:blur(2px);}
.bt-rally-head {top:6px; left:23px; width:20px; height:23px; border-radius:45% 45% 48% 48%; background:var(--skin); border-top:6px solid #253447;}
.bt-rally-neck {top:25px; left:29px; width:8px; height:12px; background:var(--skin);}
.bt-rally-body {top:33px; left:17px; width:31px; height:34px; background:var(--shirt); border-radius:8px 9px 6px 5px; transform:rotate(6deg); box-shadow:inset -5px -3px 0 #0002;}
.bt-rally-leg {top:64px; height:35px; width:11px; background:var(--pants); border-radius:5px; transform-origin:top center;}
.bt-rally-leg.back {left:21px; transform:rotate(19deg);}
.bt-rally-leg.front {left:36px; transform:rotate(-20deg);}
.bt-rally-shoe {width:19px; height:7px; border-radius:4px; background:#ECFAF7; bottom:-2px; left:0;}
.bt-rally-arm-back {top:35px; left:16px; width:9px; height:32px; border-radius:5px; background:var(--skin); transform:rotate(43deg); transform-origin:top center;}
.bt-rally-arm {top:36px; left:40px; width:9px; height:28px; background:var(--skin); border-radius:6px; transform-origin:top center; animation:var(--swing) 3.6s ease-in-out infinite;}
.bt-rally-racket {top:23px; left:2px; width:4px; height:26px; background:#D1DFE8; border-radius:2px;}
.bt-rally-racket:after {content:""; position:absolute; top:16px; left:-7px; width:18px; height:24px; border:2px solid #D1DFE8; border-radius:48%; background:repeating-linear-gradient(90deg,transparent 0 3px,#9DB7C060 3px 4px),repeating-linear-gradient(0deg,transparent 0 3px,#9DB7C060 3px 4px);}
.bt-rally-shuttle {position:absolute; top:29%; left:34%; width:15px; height:11px; background:#F3FFF9; clip-path:polygon(0 30%,42% 0,100% 0,73% 50%,100% 100%,42% 100%,0 70%); filter:drop-shadow(0 0 4px #FFF); animation:bt-rally-flight 3.6s linear infinite;}
@keyframes bt-swing-left {0%,96%,100%{transform:rotate(-132deg);} 12%,80%{transform:rotate(-48deg);} 50%{transform:rotate(-70deg);} 90%{transform:rotate(-168deg);}}
@keyframes bt-swing-right {0%,48%,100%{transform:rotate(-48deg);} 39%{transform:rotate(-166deg);} 50%{transform:rotate(-132deg);} 62%{transform:rotate(-48deg);}}
@keyframes bt-rally-flight {0%{left:34%;top:29%;transform:rotate(160deg);} 12.5%{left:42%;top:15%;transform:rotate(180deg);} 25%{left:51%;top:11%;transform:rotate(190deg);} 37.5%{left:60%;top:15%;transform:rotate(200deg);} 49.9%{left:66%;top:29%;transform:rotate(215deg);} 50%{left:66%;top:29%;transform:rotate(-15deg);} 62.5%{left:59%;top:15%;transform:rotate(0deg);} 75%{left:50%;top:11%;transform:rotate(10deg);} 87.5%{left:41%;top:15%;transform:rotate(20deg);} 100%{left:34%;top:29%;transform:rotate(35deg);}}
@media(max-width:650px){.bt-wait{grid-template-columns:1fr; gap:10px; padding:12px;} .bt-rally{height:168px;}}
@media(prefers-reduced-motion:reduce){.bt-rally-player .bt-rally-arm,.bt-rally-shuttle{animation:none;} .bt-rally-arm{transform:rotate(-130deg);}}

/* Knockout bracket: live match cards with branch/merge connectors. */
.bt-bracket {--bracket-line:#7893A3; max-width:810px; margin:6px auto 18px; padding:20px 12px; background:#131E29; border:1px solid #314354; border-radius:20px;}
.bt-bracket-root {width:66%; margin:auto; padding:15px 10px; text-align:center; color:#C5F5E9; background:linear-gradient(120deg,#1B4945,#203B41); border:1px solid #40796F; border-radius:14px;}
.bt-bracket-root-title {font-weight:800; font-size:1.12rem;}
.bt-bracket-root-info {color:#A8D7CC; font-size:.85rem; margin-top:5px;}
.bt-bracket-pair {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px;}
.bt-bracket-match {min-width:0; background:#1D3447; border:1px solid #456A84; border-radius:14px; padding:14px 12px; color:#E7EFF7; text-align:center;}
.bt-bracket-match.bt-bracket-final {background:#42351F; border-color:#92723D;}
.bt-bracket-match.bt-bracket-third {background:#3D2E28; border-color:#805840;}
.bt-bracket-title {font-size:1.05rem; font-weight:800; line-height:1.15; color:#C8E6FF;}
.bt-bracket-final .bt-bracket-title {color:#FFE2A0;}
.bt-bracket-third .bt-bracket-title {color:#F6CAA7;}
.bt-bracket-route {color:#BDCCD9; margin:7px 0 10px; font-size:.76rem; line-height:1.25; min-height:1.3em;}
.bt-bracket-matchup {display:flex; flex-direction:column; gap:5px; text-align:left;}
.bt-bracket-team {display:flex; justify-content:space-between; gap:6px; align-items:center; background:#111E2C99; border:1px solid #ffffff14; padding:9px 10px; border-radius:8px; font-size:.97rem; font-weight:700; overflow-wrap:anywhere; min-width:0; line-height:1.2;}
.bt-bracket-team-name {min-width:0;}
.bt-bracket-team.bt-bracket-tbd {color:#A9B8C8; font-size:.85rem; font-weight:500;}
.bt-bracket-team.bt-bracket-winner {background:#1F513E; border-color:#4D9B79; color:#BBF7D4;}
.bt-bracket-win-label {flex-shrink:0; color:#B8F5D5; font-size:.68rem; font-weight:800;}
.bt-bracket-vs {font-size:.66rem; text-align:center; font-weight:700; color:#B6C4D3; letter-spacing:.08em;}
.bt-bracket-status {margin-top:10px; display:flex; flex-wrap:wrap; gap:6px; align-items:center; justify-content:center;}
.bt-bracket-chip {border-radius:999px; padding:4px 8px; font-size:.72rem; font-weight:700; line-height:1.2; background:#3D4B59; color:#DFE9F3;}
.bt-bracket-chip.bt-bracket-live {background:#214E3F; color:#90F0CC;}
.bt-bracket-chip.bt-bracket-done {background:#244C5F; color:#B6E9FD;}
.bt-bracket-chip.bt-bracket-pending {background:#534321; color:#FFDB8E;}
.bt-bracket-court {color:#CFDAE4; font-size:.75rem;}
.bt-bracket-split,.bt-bracket-join {height:33px; position:relative;}
.bt-bracket-split:before,.bt-bracket-join:before {content:""; position:absolute; left:50%; width:2px; height:50%; background:var(--bracket-line); transform:translateX(-50%);}
.bt-bracket-split:before {top:0;}
.bt-bracket-join:before {bottom:0;}
.bt-bracket-split:after,.bt-bracket-join:after {content:""; position:absolute; left:calc(25% - 4px); right:calc(25% - 4px); height:50%; border-left:2px solid var(--bracket-line); border-right:2px solid var(--bracket-line);}
.bt-bracket-split:after {bottom:0; border-top:2px solid var(--bracket-line);}
.bt-bracket-join:after {top:0; border-bottom:2px solid var(--bracket-line);}
@media(max-width:650px){
 .bt-bracket {padding:14px 8px; border-radius:14px;}
 .bt-bracket-root {width:80%;}
 .bt-bracket-pair {gap:8px;}
 .bt-bracket-match {padding:11px 6px;}
 .bt-bracket-title {font-size:.87rem;}
 .bt-bracket-route {font-size:.69rem; min-height:2.5em;}
 .bt-bracket-team {font-size:.85rem; padding:8px 5px; flex-wrap:wrap;}
 .bt-bracket-team.bt-bracket-tbd {font-size:.75rem;}
 .bt-bracket-split:after,.bt-bracket-join:after {left:calc(25% - 2px);right:calc(25% - 2px);}
}

/* Distinct rank treatments, with restrained tinted rows in dark mode. */
.bt-table tr.bt-place-gold {--place-fg:#FFE6A0;--place-bg:#5A4523;--place-edge:#DBAB48;--place-row:#322C23;}
.bt-table tr.bt-place-silver {--place-fg:#E4F0FF;--place-bg:#40516A;--place-edge:#B8C9DE;--place-row:#273443;}
.bt-table tr.bt-place-bronze {--place-fg:#FFD4B2;--place-bg:#66432D;--place-edge:#D49A6B;--place-row:#352B29;}
.bt-table tr.bt-place-fourth {--place-fg:#DDD1FF;--place-bg:#473765;--place-edge:#A990E6;--place-row:#302C40;}
.bt-table tr.bt-place-highlight td {background:var(--place-row);}
.bt-table tr.bt-place-highlight td:first-child {box-shadow:inset 3px 0 var(--place-edge);}
.bt-table tr.bt-place-highlight td:nth-child(2) {color:var(--place-fg);font-weight:800;}
.bt-table .bt-rank-special {display:inline-flex; align-items:center; justify-content:center; gap:5px; white-space:nowrap; min-width:45px; border:1px solid var(--place-edge); color:var(--place-fg); background:var(--place-bg); border-radius:9px; padding:5px 8px; font-size:.82rem; font-weight:850; line-height:1.2;}
.bt-rank-symbol {font-size:1rem; line-height:1;}
.bt-table .bt-placement-special {color:var(--place-fg);font-weight:800;}
@media(max-width:480px){.bt-table .bt-rank-special{min-width:36px;padding:4px 5px;gap:3px;font-size:.76rem;} .bt-rank-symbol{font-size:.88rem;}}
/* Provisional league ranks use a distinct teal qualification treatment. */
.bt-league-status {font-size:.76rem;color:#A9B9C9;font-weight:600;margin-left:10px;}
.bt-table tr.bt-league-zone td {background:#19352f;}
.bt-table tr.bt-league-zone td:first-child {box-shadow:inset 3px 0 #4BC9A2;}
.bt-table tr.bt-league-cutoff td {background:#34312a;}
.bt-table tr.bt-league-cutoff td:first-child {box-shadow:inset 3px 0 #D7C58B;}
.bt-table .bt-league-rank {display:inline-flex;align-items:center;justify-content:center;white-space:nowrap;min-width:42px;padding:5px 8px;font-size:.82rem;}
.bt-table .bt-league-zone .bt-league-rank {background:#225d4c;color:#B6F0D8;}
.bt-table .bt-league-cutoff .bt-league-rank {background:#4b4533;color:#F1E0AD;}
.bt-league-legend {padding:10px 15px;color:#A9B9C9;font-size:.80rem;display:flex;flex-wrap:wrap;gap:8px 16px;}
.bt-legend-key {display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:5px;}
.bt-legend-zone {background:#4BC9A2;}
.bt-legend-cutoff {background:#D7C58B;}
.bt-cutoff-label {display:block;font-size:.68rem;color:#F1E0AD;font-weight:600;margin-top:3px;}
</style>"""


def esc(value):
    return escape(str(value), quote=True)


def hero(title, subtitle):
    return f'<div class="bt-hero"><div class="bt-hero-icon" aria-hidden="true">🏸</div><div><div class="bt-hero-title">{esc(title)}</div><div class="bt-hero-sub">{esc(subtitle)}</div></div></div>'


def grid(cards, extra=""):
    return '<div class="bt-grid ' + extra + '">' + "".join(cards) + "</div>"


def team_name(s, tid):
    t = team(s, tid)
    return esc(t["name"] if t else "TBD")


def versus(s, m):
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
        left, right = team_name(s, m["a"]), team_name(s, m["b"])
        content = (
            f'<div class="bt-court-sides">'
            f'<div class="bt-court-team">{left}</div>'
            f'<div class="bt-court-team">{right}</div></div>'
        )
        label = f"{left} versus {right}"
        style = ""
    else:
        label = "Court closed" if closed else "Available"
        style = "bt-court-off" if closed else "bt-court-idle"
        content = f'<div class="bt-court-message">{label}</div>'
    return (
        f'<div class="bt-court-floor {style}" role="img" aria-label="{label}">'
        f"{markings}{content}</div>"
    )


def courts(s):
    running = {m["court"]: m for m in s["matches"] if m["status"] == "In play"}
    cards = []
    for i in range(1, 5):
        if i > s["courts"]:
            cards.append(
                card(
                    f"Court {i}",
                    "Closed",
                    "bt-closed",
                    court_diagram(s, closed=True)
                    + '<div class="bt-meta">Not in use</div>',
                )
            )
        elif i in running:
            m = running[i]
            cards.append(
                card(
                    f"Court {i}",
                    "In play",
                    "bt-live",
                    court_diagram(s, m)
                    + f'<div class="bt-meta">{esc(match_label(m))}</div>',
                )
            )
        else:
            cards.append(
                card(
                    f"Court {i}",
                    "Available",
                    "bt-ready",
                    court_diagram(s)
                    + '<div class="bt-meta">Awaiting next matchup</div>',
                )
            )
    stats = f'<div class="bt-count"><span><strong>{s["courts"]}</strong> Active courts</span><span><strong>{len(running)}</strong> In play</span><span><strong>{s["courts"]-len(running)}</strong> Available</span></div>'
    return stats + grid(cards, "bt-court-grid")


def waiting_rally(title, message):
    """A decorative, accessible animation for the unavailable-match state."""

    def player(side):
        return (
            f'<div class="bt-rally-player {side}">'
            '<span class="bt-rally-shadow"></span><span class="bt-rally-leg back"><span class="bt-rally-shoe"></span></span>'
            '<span class="bt-rally-leg front"><span class="bt-rally-shoe"></span></span>'
            '<span class="bt-rally-neck"></span><span class="bt-rally-head"></span><span class="bt-rally-arm-back"></span>'
            '<span class="bt-rally-body"></span><span class="bt-rally-arm"><span class="bt-rally-racket"></span></span></div>'
        )

    return (
        f'<div class="bt-wait"><div class="bt-wait-copy"><div class="bt-title">{esc(title)}</div>'
        f'<div class="bt-wait-detail">{esc(message)}</div></div>'
        '<div class="bt-rally" aria-hidden="true"><div class="bt-rally-light"></div><div class="bt-rally-floor"></div>'
        '<div class="bt-rally-net"></div>'
        + player("")
        + player("bt-rally-right")
        + '<span class="bt-rally-shuttle"></span></div></div>'
    )


def teams(s):
    cards = []
    for t in sorted(s["teams"], key=lambda t: team_sort_key(t["name"])):
        members = "".join(
            f'<div class="bt-member"><span class="bt-member-num">{i}</span><span>{esc(p)}</span></div>'
            for i, p in enumerate(t["members"], 1)
        )
        cards.append(
            f'<div class="bt-card bt-team bt-a"><div class="bt-card-head"><span class="bt-title">{esc(t["name"])}</span></div>{members}</div>'
        )
    return grid(cards)


def place_style(rank, highlight=True):
    """A row treatment keyed to rank, never to a team's identity."""
    tiers = {1: "gold", 2: "silver", 3: "bronze", 4: "fourth"}
    if highlight and rank in tiers:
        return f' class="bt-place-highlight bt-place-{tiers[rank]}"'
    return ""


def place_badge(rank, highlight=True, confirmed=False):
    """Use medals only for confirmed podium places; league ranks are provisional."""
    ordinals = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}
    if highlight and rank in ordinals:
        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        medal = medals.get(rank, "") if confirmed else ""
        icon = (
            f'<span class="bt-rank-symbol" aria-hidden="true">{medal}</span>'
            if medal
            else ""
        )
        return f'<span class="bt-rank bt-rank-special">{icon}{ordinals[rank]}</span>'
    return f'<span class="bt-rank">{esc(rank) if rank is not None else "—"}</span>'


def ordinal(rank):
    if 11 <= rank % 100 <= 13:
        return f"{rank}th"
    return f"{rank}{ {1:'st',2:'nd',3:'rd'}.get(rank % 10,'th')}"


def ranking_table(rows, complete=False):
    """League ranks and tentative qualification zone, without podium colours."""
    body = []
    has_results = any(r["played"] > 0 for r in rows)
    show_diff = any(r.get("score_diff") is not None for r in rows)
    diff_header = '<th scope="col">Diff</th>' if show_diff else ""
    counts = {}
    for r in rows:
        counts[r["rank"]] = counts.get(r["rank"], 0) + 1
    cutoff_exists = False
    for r in rows:
        rank = r["rank"]
        tied = counts[rank] > 1
        label = ("T-" if tied else "") + ordinal(rank)
        # A tie spanning place 4 is not a confirmed qualification.
        cutoff = has_results and rank <= 4 < rank + counts[rank] - 1
        zone = has_results and rank + counts[rank] - 1 <= 4
        cutoff_exists = cutoff_exists or cutoff
        cls = (
            ' class="bt-league-cutoff"'
            if cutoff
            else ' class="bt-league-zone"' if zone else ""
        )
        boundary = '<span class="bt-cutoff-label">Cutoff tie</span>' if cutoff else ""
        diff = r.get("score_diff")
        diff_label = "—" if diff is None else f"{diff:+d}"
        diff_cell = f"<td>{diff_label}</td>" if show_diff else ""
        percent = r.get(
            "win_rate", r["won"] / r["played"] * 100 if r["played"] else None
        )
        win_label = (
            "—" if percent is None else f"{percent:.1f}".rstrip("0").rstrip(".") + "%"
        )
        body.append(
            f'<tr{cls}><td><span class="bt-rank bt-league-rank">{esc(label)}</span></td><td>{esc(r["name"])}{boundary}</td><td>{r["played"]}</td><td class="bt-win">{r["won"]}</td><td class="bt-loss">{r["lost"]}</td><td class="bt-win">{r.get("points",r["won"])}</td><td>{esc(win_label)}</td>{diff_cell}</tr>'
        )
    status = "League complete" if complete else "Provisional"
    legend = '<div class="bt-league-legend"><span>T = tied position</span>'
    if has_results:
        legend += '<span><i class="bt-legend-key bt-legend-zone"></i>Current top-four zone</span>'
        if cutoff_exists:
            legend += '<span><i class="bt-legend-key bt-legend-cutoff"></i>Cutoff tie — qualification unresolved</span>'
    legend += "</div>"
    return f'<div class="bt-card bt-standing bt-a"><div class="bt-table-head">League standings <span class="bt-league-status">{status}</span></div><div class="bt-table-wrap"><table class="bt-table" aria-label="League standings rankings"><thead><tr><th scope="col">Rank</th><th scope="col">Team</th><th scope="col">P</th><th scope="col">W</th><th scope="col">L</th><th scope="col">Pts</th><th scope="col">Win %</th>{diff_header}</tr></thead><tbody>{"".join(body)}</tbody></table></div>{legend}</div>'


def overall_table(rows):
    """Show positions only when confirmed; include completed games in all stages."""
    body = []
    for r in rows:
        rank = r["rank"]
        status_class = (
            "bt-placement-special" if rank in (1, 2, 3, 4) else "bt-placement-neutral"
        )
        body.append(
            f"<tr{place_style(rank)}><td>{place_badge(rank,confirmed=True)}</td>"
            f'<td>{esc(r["name"])}</td><td>{r["played"]}</td>'
            f'<td class="bt-win">{r["won"]}</td><td class="bt-loss">{r["lost"]}</td>'
            f'<td class="bt-win">{r.get("points",r["won"])}</td><td class="bt-placement {status_class}">{esc(r["status"])}</td></tr>'
        )
    return (
        '<div class="bt-card bt-standing bt-a"><div class="bt-table-head">Overall tournament standings</div>'
        '<div class="bt-table-wrap"><table class="bt-table" aria-label="Overall tournament standings">'
        '<thead><tr><th scope="col">Place</th><th scope="col">Team</th><th scope="col">P</th>'
        '<th scope="col">W</th><th scope="col">L</th><th scope="col">Pts</th><th scope="col">Status</th></tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div></div>'
    )


def match_cards(s, matches):
    cards = []
    styles = {"In play": "bt-live", "Pending": "bt-pending", "Completed": "bt-done"}
    for m in matches:
        extra = versus(s, m)
        if m["court"]:
            extra += f'<div class="bt-meta">Court {esc(m["court"])}</div>'
        if m.get("score_a") is not None and m.get("score_b") is not None:
            extra += f'<div class="bt-meta">Score: {esc(m["score_a"])} – {esc(m["score_b"])}</div>'
        if m["winner"]:
            extra += f'<div class="bt-result">Winner: {team_name(s,m["winner"])}</div>'
        cards.append(
            card(
                match_label(m), m["status"], styles.get(m["status"], "bt-closed"), extra
            )
        )
    return grid(cards)


def knockout_bracket(s):
    """Read-only visual bracket based on saved qualifiers and actual match winners."""
    playoffs = [m for m in s["matches"] if m["stage"] != "Group"]
    semis = sorted(
        (m for m in playoffs if m["stage"] == "Semi-final"),
        key=lambda m: team_sort_key(m["label"]),
    )
    semi1 = semis[0] if len(semis) > 0 else None
    semi2 = semis[1] if len(semis) > 1 else None
    final = next((m for m in playoffs if m["stage"] == "Final"), None)
    third = next((m for m in playoffs if m["stage"] == "Third place"), None)

    def semifinal_outcome(m, winner):
        if (
            m is None
            or m["status"] != "Completed"
            or m["winner"] not in (m["a"], m["b"])
        ):
            return None
        if winner:
            return m["winner"]
        return m["b"] if m["winner"] == m["a"] else m["a"]

    def match_box(title, route, style, m, slots, placeholder):
        ids = (m["a"], m["b"]) if m else slots
        rows = []
        for tid, fallback in zip(ids, placeholder):
            won = bool(
                m
                and m["status"] == "Completed"
                and tid is not None
                and tid == m["winner"]
            )
            row_class = (
                " bt-bracket-winner"
                if won
                else " bt-bracket-tbd" if tid is None else ""
            )
            label = team_name(s, tid) if tid is not None else esc(fallback)
            rows.append(
                f'<div class="bt-bracket-team{row_class}"><span class="bt-bracket-team-name">{label}</span>'
                + ('<span class="bt-bracket-win-label">✓ Won</span>' if won else "")
                + "</div>"
            )
        status = (
            m["status"]
            if m
            else (
                "Awaiting qualification"
                if style == "bt-bracket-semi"
                else "Awaiting results"
            )
        )
        chip_style = {
            "In play": "bt-bracket-live",
            "Completed": "bt-bracket-done",
            "Pending": "bt-bracket-pending",
        }.get(status, "")
        court = (
            f'<span class="bt-bracket-court">Court {esc(m["court"])}</span>'
            if m and m["status"] == "In play" and m["court"]
            else ""
        )
        return (
            f'<div class="bt-bracket-match {style}"><div class="bt-bracket-title">{esc(title)}</div>'
            f'<div class="bt-bracket-route">{esc(route)}</div><div class="bt-bracket-matchup">'
            + rows[0]
            + '<div class="bt-bracket-vs">VS</div>'
            + rows[1]
            + "</div>"
            f'<div class="bt-bracket-status"><span class="bt-bracket-chip {chip_style}">{esc(status)}</span>{court}</div></div>'
        )

    a = match_box(
        "Semi-final 1",
        "1st vs 4th",
        "bt-bracket-semi",
        semi1,
        (None, None),
        ("1st place", "4th place"),
    )
    b = match_box(
        "Semi-final 2",
        "2nd vs 3rd",
        "bt-bracket-semi",
        semi2,
        (None, None),
        ("2nd place", "3rd place"),
    )
    f = match_box(
        "Final",
        "Semi-final winners · 1st & 2nd",
        "bt-bracket-final",
        final,
        (semifinal_outcome(semi1, True), semifinal_outcome(semi2, True)),
        ("Winner of SF1", "Winner of SF2"),
    )
    p = match_box(
        "Third-place playoff",
        "Semi-final losers · 3rd & 4th",
        "bt-bracket-third",
        third,
        (semifinal_outcome(semi1, False), semifinal_outcome(semi2, False)),
        ("Loser of SF1", "Loser of SF2"),
    )
    target = s.get("league_matches_per_team")
    count_label = f" · {target} each" if target is not None else ""
    root = (
        f'<div class="bt-bracket-root"><div class="bt-bracket-root-title">Single league</div>'
        f'<div class="bt-bracket-root-info">{len(s["teams"])} teams{count_label} · Top 4 qualify</div></div>'
    )
    split = '<div class="bt-bracket-split" aria-hidden="true"></div>'
    join = '<div class="bt-bracket-join" aria-hidden="true"></div>'
    return (
        '<div class="bt-bracket" aria-label="Knockout bracket">'
        + root
        + split
        + '<div class="bt-bracket-pair">'
        + a
        + b
        + "</div>"
        + join
        + split
        + '<div class="bt-bracket-pair">'
        + f
        + p
        + "</div></div>"
    )


def podium(prizes):
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    names = {1: "Champion", 2: "Runner-up", 3: "Third place"}
    return grid(
        [
            f'<div class="bt-card bt-prize bt-prize-{place}"><span class="bt-medal">{medals[place]}</span><div class="bt-meta">{names[place]}</div><div class="bt-title">{esc(name)}</div></div>'
            for place, name in prizes
        ],
        "bt-podium",
    )


def upcoming_cards(s, matches):
    """Suggested matches, without reserving courts or displaying a time."""
    return grid(
        [
            card(
                f"Next {i}",
                "Get ready",
                "bt-ready",
                versus(s, m)
                + f'<div class="bt-meta">{esc(match_label(m))} · Awaiting court</div>',
            )
            for i, m in enumerate(matches, 1)
        ]
    )

"""Read-only participant guide with self-contained vector court illustrations."""

from html import escape
from tournament import league_target, default_match_count

CSS = """
<style>
.bg-guide {color:#e7f3ef;line-height:1.55;font-family:inherit}
.bg-guide * {box-sizing:border-box}
.bg-guide .bg-intro {background:linear-gradient(120deg,#123c36,#16334c);border:1px solid #35685b;border-radius:18px;padding:22px;margin:0 0 22px}
.bg-guide h2 {font-size:1.65rem;color:#f1faf6;margin:0 0 8px;line-height:1.2}
.bg-guide h3 {font-size:1.25rem;color:#e4f8eb;margin:27px 0 12px}
.bg-guide h4 {font-size:1rem;color:#f1faf6;margin:0 0 7px}
.bg-guide p {margin:5px 0 9px;color:#d7e9e2}
.bg-guide .bg-muted {color:#a9c6bb;font-size:.89rem}
.bg-guide .bg-grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.bg-guide .bg-card {background:#162924;border:1px solid #325249;border-radius:15px;padding:15px;min-width:0}
.bg-guide .bg-metrics {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:16px}
.bg-guide .bg-metric {background:#102a2a;border:1px solid #376157;border-radius:10px;padding:10px;text-align:center}
.bg-guide .bg-metric strong {display:block;color:#82e1b7;font-size:1.45rem;line-height:1.2}
.bg-guide .bg-metric span {display:block;font-size:.79rem;color:#b6d4cb;margin-top:3px}
.bg-guide .bg-court {display:block;width:100%;max-width:300px;height:auto;margin:0 auto 10px}
.bg-guide .bg-callout {border-left:4px solid #55c997;background:#183a30;padding:12px 14px;border-radius:8px;margin:14px 0}
.bg-guide .bg-callout strong {color:#9ce8bc}
.bg-guide .bg-warn {border-left-color:#f1c777;background:#382f24}
.bg-guide .bg-warn strong {color:#f4d498}
.bg-guide .bg-table-wrap {overflow-x:auto;border:1px solid #325249;border-radius:12px;margin:10px 0}
.bg-guide table {border-collapse:collapse;width:100%;color:#e7f3ef;background:#162924;font-size:.91rem}
.bg-guide td,.bg-guide th {text-align:left;border-bottom:1px solid #325249;padding:10px 12px;vertical-align:top}
.bg-guide th {background:#203c32;color:#a9e4c6;font-weight:650}
.bg-guide tr:last-child td {border-bottom:0}
.bg-guide ul,.bg-guide ol {margin:6px 0;padding-left:1.4rem;color:#d7e9e2}
.bg-guide li {padding:3px 0}
.bg-guide .bg-legend {display:flex;flex-wrap:wrap;gap:12px;align-items:center;color:#bcd4ca;font-size:.86rem}
.bg-guide .bg-dot {display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;background:#b8e98b}
.bg-guide .bg-blue {background:#619aff}.bg-guide .bg-orange {background:#f6b54d}.bg-guide .bg-yellow {background:#fce67a}
@media(max-width:620px){.bg-guide .bg-grid{grid-template-columns:1fr}.bg-guide .bg-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.bg-guide .bg-intro{padding:15px}.bg-guide .bg-card{padding:12px}.bg-guide td,.bg-guide th{padding:8px}.bg-guide .bg-court{max-width:245px}}
</style>
"""

RULES_SUMMARY = """- **League:** one game to 11, maximum score 15; 10-minute time limit.
- **Semi-finals:** one game to 15, maximum score 19.
- **Final and third-place playoff:** one game to 21, maximum score 25.
- Deuce: win by two points unless the score cap is reached. At the league time limit, the leading team wins; if tied, play one deciding rally.
- Rotate doubles pairs between matches. A league win earns one point; the top four advance to the knockouts.
- Report the winner to conducting personnel. Recording individual rally scores is optional."""


def _svg(body, label, view="0 0 242 360"):
    return f'<svg xmlns="http://www.w3.org/2000/svg" class="bg-court" viewBox="{view}" role="img" aria-label="{escape(label,quote=True)}"><title>{escape(label)}</title>{body}</svg>'


def _player(x, y, label, team="A"):
    fill = "#3878e6" if team == "A" else "#c47b17"
    return (
        f'<circle cx="{x}" cy="{y}" r="13" fill="{fill}" stroke="#fff" stroke-width="1.5"/>'
        f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="#fff" font-size="11" font-weight="700">{escape(label)}</text>'
    )


def _court(mode):
    # Court: 6.1 m x 13.4 m, scaled to a 146 x 320 illustration.
    # Short service lines ~1.98 m from net; long doubles service lines ~0.76 m from baselines.
    b = '<rect x="37" y="10" width="168" height="340" rx="10" fill="#154736"/><rect x="48" y="20" width="146" height="320" fill="#28845f"/>'
    if mode == "rally":
        b += '<rect x="48" y="20" width="146" height="320" fill="#9fda79" opacity=".82"/>'
    elif mode in ("even", "odd"):
        x = 48 if mode == "even" else 121
        b += f'<rect x="{x}" y="38" width="73" height="95" fill="#b4e989" opacity=".95"/>'
    b += '<g stroke="#eaf8e9" stroke-width="1.6" fill="none"><rect x="48" y="20" width="146" height="320"/><path d="M59 20V340 M183 20V340 M48 38H194 M48 322H194 M48 133H194 M48 227H194 M121 20V133 M121 227V340"/><path d="M37 180H205" stroke-width="3" stroke-dasharray="5 3"/></g>'
    if mode == "rally":
        b += '<text x="121" y="102" text-anchor="middle" fill="#153b22" font-weight="700" font-size="16">IN</text><text x="121" y="271" text-anchor="middle" fill="#153b22" font-weight="700" font-size="16">IN</text><circle cx="49" cy="25" r="4" stroke="#fff" fill="#206940"/><circle cx="211" cy="68" r="5" fill="#fa7777"/><circle cx="138" cy="347" r="5" fill="#fa7777"/>'
        return _svg(
            b, "Full doubles rally area, including outer sidelines and back lines"
        )
    even = mode == "even"
    sx = 157 if even else 85
    rx = 85 if even else 157
    b += (
        f'<path d="M{sx} 243 Q121 171 {rx} 106" stroke="#ffe27b" stroke-width="3" stroke-dasharray="6 4" fill="none"/><path d="M{rx} 106 l-2 12 10 -5 z" fill="#ffe27b"/>'
        if even
        else f'<path d="M{sx} 243 Q121 171 {rx} 106" stroke="#ffe27b" stroke-width="3" stroke-dasharray="6 4" fill="none"/><path d="M{rx} 106 l-9 7 10 5 z" fill="#ffe27b"/>'
    )
    b += (
        _player(sx, 257, "S")
        + _player(242 - sx, 291, "A2")
        + _player(rx, 92, "R", "B")
        + _player(242 - rx, 67, "B2", "B")
    )
    b += '<text x="85" y="218" fill="#fff" text-anchor="middle" font-size="10">LEFT</text><text x="157" y="218" fill="#fff" text-anchor="middle" font-size="10">RIGHT</text>'
    return _svg(
        b,
        ("Even score: server on right" if even else "Odd score: server on left")
        + ", serving diagonally to the designated receiver",
    )


def _formation(attack):
    body = '<rect x="37" y="10" width="168" height="188" rx="9" fill="#154736"/><rect x="48" y="20" width="146" height="168" fill="#28845f"/><g stroke="#eaf8e9" stroke-width="1.6" fill="none"><rect x="48" y="20" width="146" height="168"/><path d="M59 20V188 M183 20V188 M48 170H194 M48 69H194 M121 69V188"/><path d="M37 20H205" stroke-width="3" stroke-dasharray="5 3"/></g>'
    body += (
        _player(121, 53, "A1") + _player(121, 145, "A2")
        if attack
        else _player(84, 104, "A1") + _player(158, 104, "A2")
    )
    return _svg(
        body,
        (
            "Attacking front and back formation"
            if attack
            else "Defensive side-by-side formation"
        ),
        "0 0 242 208",
    )


def _card(title, content):
    return f'<div class="bg-card"><h4>{title}</h4>{content}</div>'


def _table(headers, rows):
    return (
        '<div class="bg-table-wrap"><table><thead><tr>'
        + "".join(f'<th scope="col">{escape(str(h))}</th>' for h in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def render(state):
    """Generate participant guide without altering state or exposing names."""
    n = len(state["teams"])
    # Before generation show recommended count; after generation respect stored/legacy schedule.
    target = league_target(state) if state["matches"] else default_match_count(n)
    metrics = [
        (n or "—", "Registered teams"),
        (target or "—", "League matches / team"),
        (state["courts"], "Active courts"),
        (4, "Knockout qualifiers"),
    ]
    intro = (
        '<div class="bg-intro"><h2>How to play doubles badminton</h2><p>Learn the court, serving rotation and depot tournament rules before your match.</p><div class="bg-metrics">'
        + "".join(
            f'<div class="bg-metric"><strong>{value}</strong><span>{escape(label)}</span></div>'
            for value, label in metrics
        )
        + "</div></div>"
    )
    body = [
        intro,
        '<h3>Team composition</h3><div class="bg-grid">'
        + _card(
            "Two on court, two resting",
            "<p>Four members per team. Select two to play each match; rotate pairs between matches so everyone participates. With six league matches, aim for three appearances per person.</p>",
        )
        + _card(
            "Find your matchup",
            "<p>Check live courts and fixtures. Be ready when assigned, choose your pair and report the winner to conducting personnel after play.</p>",
        )
        + "</div>",
        '<h3>Court boundaries</h3><div class="bg-grid">'
        + _card(
            "During service",
            _court("even")
            + "<p>Serve into the highlighted diagonal box. The doubles service area is wide but stops at the inner back service line.</p>",
        )
        + _card(
            "During a rally",
            _court("rally")
            + "<p>The full outer court is in play, including both side alleys and the area behind the long service line.</p>",
        )
        + '</div><div class="bg-callout"><strong>On the line = IN.</strong> A valid boundary line is part of the playing area.</div>',
        '<h3>Serving: odd or even?</h3><p>Use your own team’s score to choose the serving side, not the combined score.</p><div class="bg-grid">'
        + _card(
            "Even score · 0, 2, 4, …",
            _court("even") + "<p>Serve from your right service court.</p>",
        )
        + _card(
            "Odd score · 1, 3, 5, …",
            _court("odd") + "<p>Serve from your left service court.</p>",
        )
        + '</div><div class="bg-legend"><span><i class="bg-dot bg-blue"></i>Serving team: S = server</span><span><i class="bg-dot bg-orange"></i>Receiving team: R = receiver</span><span><i class="bg-dot"></i>Valid target</span><span><i class="bg-dot bg-yellow"></i>Serve direction</span></div><ul><li>At 0–0, start service on the right. Serve diagonally to the designated receiver.</li><li>Strike the shuttle below 1.15 m; keep both feet stationary and in contact with the court until service is delivered.</li><li>The designated receiver returns the serve. After that, either partner can hit the shuttle.</li></ul>',
        '<h3>Who serves next?</h3><div class="bg-grid">'
        + _card(
            "Serving team wins a rally",
            "<p>Gain one point. The same server switches service sides with their partner and serves again.</p>",
        )
        + _card(
            "Receiving team wins a rally",
            "<p>Gain one point and take over service. Keep the previous service positions; the player on the correct odd/even side serves next.</p>",
        )
        + '</div><div class="bg-callout"><strong>Remember:</strong> only switch service positions when your team wins a rally while serving.</div><p class="bg-muted">Example: Team A starts with A1 on the right, Team B starts with B1 on its right. Scores shown as A–B.</p>',
        _table(
            ["Score (A–B)", "Rally outcome", "Next server"],
            [
                ("0–0", "Start", "A1 · Right"),
                ("1–0", "A wins", "A1 · Left"),
                ("2–0", "A wins", "A1 · Right"),
                ("2–1", "B wins", "B2 · Left"),
                ("2–2", "B wins", "B2 · Right"),
                ("3–2", "A wins", "A2 · Left"),
            ],
        ),
        '<h3>Movement and positioning</h3><p>After the serve is returned, both partners may move freely on their side of the court.</p><div class="bg-grid">'
        + _card(
            "Attack · front and back",
            _formation(True)
            + "<p>One player covers the net; the other covers the rear and attacks from behind.</p>",
        )
        + _card(
            "Defend · side by side",
            _formation(False)
            + "<p>Each player covers one half of the court to defend incoming shots.</p>",
        )
        + '</div><p class="bg-muted">Communicate with your partner: call “mine” or “yours” to avoid racket clashes.</p>',
        '<h3>Common faults</h3><div class="bg-card"><p>The opponent wins the rally if:</p><ul><li>The shuttle lands out, fails to cross the net, or hits a wall or ceiling.</li><li>A player touches the net with their body, clothing or racket while the shuttle is in play.</li><li>The shuttle touches a player or their clothes.</li><li>Either player strikes the shuttle twice in succession, or both teammates strike it consecutively.</li><li>The serve is illegal or the receiving partner returns it instead of the designated receiver.</li></ul></div>',
        "<h3>Tournament scoring</h3><p>Each match is one game. Every rally earns one point for the side that wins it.</p>",
        _table(
            ["Stage", "Target", "Deuce at", "Score cap"],
            [
                ("League", 11, "10–10", 15),
                ("Semi-finals", 15, "14–14", 19),
                ("Final / third place", 21, "20–20", 25),
            ],
        ),
        '<div class="bg-grid">'
        + _card(
            "Deuce example · league",
            "<p>At 10–10, play on. 11–10 is not enough; 12–10 wins. At 14–14, the next rally decides the game at 15–14.</p>",
        )
        + _card(
            "Time limit · league",
            "<p>At 10 minutes, the leading team wins even without a two-point advantage. If tied, play one deciding rally. Follow the judges’ time signal.</p>",
        )
        + '</div><div class="bg-callout bg-warn"><strong>House rules:</strong> the target scores, score caps and league time limit are specific to this depot tournament.</div>',
        '<h3>League and knockout format</h3><div class="bg-card"><ul><li>Each team plays the same number of distinct opponents, based on the administrator’s chosen league match count.</li><li>Each league victory earns one ranking point. Optional rally scores are used only for eligible tie-breaks.</li><li>For equal points: win percentage, then two-team head-to-head if available; otherwise comparable complete rally-score difference. Judges resolve remaining ties before qualification.</li><li>Top four qualify: seed 1 vs 4 and seed 2 vs 3. Semi-final winners play the final; losers play for third place.</li><li>Only the winning team must be reported for each match; score entry is optional.</li></ul></div>',
        '<h3>Before and after each match</h3><div class="bg-card"><ol><li>Check the assigned court and opposing team.</li><li>Choose your doubles pair; toss for the initial choice of serving, receiving or court end.</li><li>Follow the scoring rules and call the score before serving.</li><li>Report the winner promptly and free the court for the next teams.</li><li>Rotate players for the next match. Ask a neutral judge to resolve any dispute.</li></ol></div>',
        '<p class="bg-muted" style="margin-top:18px">Standard doubles playing rules adapted from the <a style="color:#9ce8bc" href="https://extranet.bwf.sport/docs/document-system/81/1466/1470/Section%204.1%20-%20Laws%20of%20Badminton%20-%2004%20January%202027%20V6.0.pdf" target="_blank" rel="noopener noreferrer">BWF Laws of Badminton, sections 9, 11 and 13</a>. Tournament scoring and format follow the depot house rules.</p>',
    ]
    return CSS + '<div class="bg-guide">' + "".join(body) + "</div>"


# PNGs rendered through Streamlit's native image widget: no SVG/HTML
# sanitisation or external URL needed. Paths resolve relative to this file.
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent / "assets" / "guide"


def show(st, state):
    """Render the guide using Streamlit's native layout and image widgets."""
    st.subheader("How to play doubles badminton")
    st.caption(
        "Court markings, service rotation and the rules of the depot tournament."
    )
    n = len(state["teams"])
    target = league_target(state) if state["matches"] else default_match_count(n)
    for col, (label, value) in zip(
        st.columns(4),
        [
            ("Teams", n or "—"),
            ("Matches / team", target or "—"),
            ("Active courts", state["courts"]),
            ("Qualifiers", 4),
        ],
    ):
        col.metric(label, value)

    def picture(container, filename, caption):
        path = ASSET_DIR / (filename + ".png")
        if path.is_file():
            container.image(str(path), caption=caption, use_container_width=True)
        else:
            container.warning(
                "Diagram unavailable. Copy the assets/guide folder into the project."
            )
            container.caption(caption)

    def pair(left, right):
        a, b = st.columns(2)
        for col, (filename, caption) in zip((a, b), (left, right)):
            picture(col, filename, caption)

    st.markdown("### Teams and match conduct")
    st.markdown(
        "- Four players per team; two play while two rest. Rotate doubles pairs between matches so everyone participates.\n- Check your assigned court and opponents, toss for the initial choice of serving, receiving or court end, and report the winning team after the match.\n- With six league matches, aim for three appearances per member."
    )
    st.markdown("### Court boundaries")
    pair(
        (
            "service",
            "Service: serve diagonally into the short, wide doubles service box. The inner back service line is the limit.",
        ),
        (
            "rally",
            "Rally: the full outer court, including the outer sidelines and back boundary, is in play.",
        ),
    )
    st.info("A shuttle landing on a valid boundary line is IN.")
    st.markdown("### Serving: odd or even?")
    pair(
        ("even", "Even score (0, 2, 4, …): serve from your right service court."),
        ("odd", "Odd score (1, 3, 5, …): serve from your left service court."),
    )
    st.markdown(
        "- Use your own team's score. At 0–0, start on the right.\n- Serve diagonally to the designated receiver, striking below 1.15 m with both feet stationary and in contact with the court until the serve is delivered.\n- Only the designated receiver may return the serve. After that, either partner may hit the shuttle."
    )
    st.markdown("### Who serves next?")
    picture(
        st,
        "rotation",
        "Example: A1 starts at 0–0 and wins a rally. A1 moves from right to left and serves again at 1–0; A2 takes the opposite side.",
    )
    st.markdown(
        "**Serving team wins:** one point, same server, alternate service court.\n\n**Receiving team wins:** one point and takes over service. Neither player exchanges service positions; the player on the correct odd/even side serves."
    )
    st.info(
        "Only exchange service positions when your team wins a rally while serving."
    )
    st.markdown(
        "Example: Team A starts with A1 on its right; Team B starts with B1 on its right."
    )
    st.markdown(
        "| Score (A–B) | Rally outcome | Next server |\n|---|---|---|\n| 0–0 | Start | A1 · Right |\n| 1–0 | A wins | A1 · Left |\n| 2–0 | A wins | A1 · Right |\n| 2–1 | B wins | B2 · Left |\n| 2–2 | B wins | B2 · Right |\n| 3–2 | A wins | A2 · Left |"
    )
    st.markdown("### Movement and positioning")
    pair(
        (
            "attack",
            "Attack: front and back. One player covers the net, the other covers the rear.",
        ),
        ("defence", "Defence: side by side. Each player covers one half of the court."),
    )
    st.caption(
        "During rallies, move freely on your side. Call “mine” or “yours” to prevent racket clashes."
    )
    st.markdown("### Common faults")
    st.markdown(
        "- Shuttle lands out, fails to cross the net, or hits a wall or ceiling.\n- Player touches the net with body, clothing or racket while the shuttle is in play.\n- Shuttle touches a player or their clothing.\n- A player hits twice in succession, or both teammates hit consecutively.\n- Illegal service, or the receiving partner returns the initial serve instead of its designated receiver."
    )
    st.markdown("### Tournament scoring")
    st.markdown(
        "| Stage | Target | Deuce | Score cap |\n|---|---:|---:|---:|\n| League | 11 | 10–10 | 15 |\n| Semi-finals | 15 | 14–14 | 19 |\n| Final / third place | 21 | 20–20 | 25 |"
    )
    st.markdown(
        "- One game per match; every rally earns one point.\n- At deuce, win by two points unless the score cap is reached. Example: 10–10 → 11–10 (continue) → 12–10 (win); at 14–14, 15–14 wins.\n- League matches have a 10-minute cap. The leading team wins at the time limit, even without a two-point lead. If tied, play one deciding rally."
    )
    st.caption(
        "The targets, score caps and time limit are depot tournament house rules."
    )
    st.markdown("### League and knockout format")
    picture(
        st,
        "knockout",
        "Top four league teams qualify. Winners of the semi-finals contest the final; losers contest third place.",
    )
    st.markdown(
        "- Equal numbers of league matches with distinct opponents. One win earns one league ranking point.\n- Equal points: win percentage, then two-team head-to-head where available, otherwise comparable complete scores. Judges settle unresolved ties before seeding.\n- Only report the winning team; recording rally scores is optional. Final placements follow knockout results."
    )
    st.markdown("### After each match")
    st.markdown(
        "1. Report the winner to conducting personnel.\n2. Vacate the court for the next matchup.\n3. Rotate pairs for your next match.\n4. Ask a neutral judge to resolve any disputes."
    )
    st.caption(
        "Standard doubles playing rules adapted from the [BWF Laws of Badminton](https://extranet.bwf.sport/docs/document-system/81/1466/1470/Section%204.1%20-%20Laws%20of%20Badminton%20-%2004%20January%202027%20V6.0.pdf), sections 9, 11 and 13."
    )

"""Run with: streamlit run app.py"""

import os
import hmac
import hashlib
import json
import streamlit as st
import tournament as rules
import ui
import guide
import backup
from storage import Store, ConflictError
from roster_import import read_roster, register_roster

st.set_page_config(page_title="Badminton Championship", page_icon="🏸", layout="wide")


def config(key, default=None):
    try:
        return st.secrets.get(key, default)
    except FileNotFoundError:
        return default


@st.cache_resource
def get_store():
    mode = config("storage", "sqlite")
    if mode == "sqlite":
        return Store()
    if mode == "sheets":
        import gspread

        client = gspread.service_account_from_dict(
            dict(st.secrets["gcp_service_account"])
        )
        sheet = client.open_by_key(st.secrets["spreadsheet_id"]).worksheet(
            config("worksheet_name", "Tournament")
        )
        return Store(sheet=sheet)
    raise ValueError("Invalid storage mode.")


try:
    store = get_store()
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
        st.error(
            "Unable to load tournament data. Please refresh or contact the administrator."
        )
        st.stop()


def name(s, tid):
    t = rules.team(s, tid)
    return t["name"] if t else "TBD"


def matchup(s, m):
    return f"{name(s,m['a'])}  vs  {name(s,m['b'])}"


def change(s, fn, message):
    try:
        store.mutate(s["version"], fn)
    except (ValueError, ConflictError) as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("Unable to save. Refresh to check whether the change was applied.")
        return
    public_data.clear()
    st.session_state["notice"] = message
    st.rerun()


def court_view(s):
    st.subheader("Live courts")
    st.markdown(ui.courts(s), unsafe_allow_html=True)
    if not s["teams"]:
        st.info("The tournament is not yet set up.")


def assignment_options(s):
    """Use the same eligible fixtures and suggested priority in admin and participant views."""
    running, free, available = rules.assignment_options(s)
    queued = rules.upcoming_queue(s)
    ids = {m["id"] for m in queued}
    return running, free, queued + [m for m in available if m["id"] not in ids]


def upcoming_view(s):
    st.subheader("Upcoming matches")
    queue = rules.upcoming_queue(s)
    if queue:
        st.caption(
            "Suggested next matchups · Be ready nearby. Courts and order are confirmed by the admin."
        )
        st.markdown(ui.upcoming_cards(s, queue), unsafe_allow_html=True)
    elif any(m["status"] == "Pending" for m in s["matches"]):
        st.info("No eligible matchups yet. Teams currently in play must finish first.")
    else:
        st.caption(
            "No pending fixtures. The queue will update when new matches are available."
        )


def participant_courts(s):
    court_view(s)
    upcoming_view(s)
    running, free, available = assignment_options(s)
    if free and available:
        return
    if not free:
        title = "All courts are in play"
        detail = "Check the upcoming matches above and wait for an assigned court."
    elif any(m["status"] == "Pending" for m in s["matches"]):
        title = "Waiting for teams to finish"
        detail = "The next matchups will appear when the competing teams are available."
    elif not s["matches"]:
        title = "Waiting for the tournament to begin"
        detail = "Court assignments will appear here once the matches are ready."
    elif running:
        title = "Matches in progress"
        detail = "Follow the live courts above while the current matches finish."
    else:
        title = "No upcoming matches"
        detail = "Check the Rankings and Knockout pages for the latest results."
    st.markdown(ui.waiting_rally(title, detail), unsafe_allow_html=True)


def league_progress(s):
    games = [m for m in s["matches"] if m["stage"] == "Group"]
    if games:
        done = sum(m["status"] == "Completed" for m in games)
        target = rules.league_target(s)
        total = len(s["teams"]) * target // 2
        st.progress(
            min(1.0, done / max(1, total)),
            text=f"League progress: {done} / {total} matches · {target} per team",
        )


def rankings_view(s):
    st.subheader("Team rankings")
    if not s["teams"]:
        st.info("No teams registered yet.")
        return
    playoffs = any(m["stage"] != "Group" for m in s["matches"])
    league_progress(s)
    if s["matches"] and not rules.league_schedule_valid(s):
        st.warning(
            "The league schedule is incomplete or invalid. Existing results are retained."
            + (
                " Knockout placements continue to follow the existing bracket."
                if playoffs
                else " The administrator can review the schedule in Fixtures."
            )
        )
    if playoffs:
        st.caption(
            "Knockout results determine final placements. Points and match statistics include all completed matches."
        )
        st.markdown(
            ui.overall_table(rules.overall_standings(s)), unsafe_allow_html=True
        )
        st.caption(
            "Confirmed placements appear first. Remaining teams are sorted by points; a dash means no confirmed knockout place."
        )
        with st.expander("League-stage standings"):
            st.markdown(
                ui.ranking_table(rules.standings(s), complete=rules.league_complete(s)),
                unsafe_allow_html=True,
            )
    else:
        st.caption(
            "One win = one point. Equal points use win percentage, then head-to-head for two tied teams when available, then comparable complete score difference. Unresolved ties share a rank. Qualification is confirmed only after the league ends and the administrator approves the seeds."
        )
        st.markdown(
            ui.ranking_table(rules.standings(s), complete=rules.league_complete(s)),
            unsafe_allow_html=True,
        )
    legend = "P = played · W = won · L = lost · Pts = points · Win % = wins / matches played (— before the first match)."
    if any(r.get("score_diff") is not None for r in rules.standings(s)):
        legend += " Diff = rally-point difference (— if scores are incomplete)."
    st.caption(legend)


def teams_view(s):
    st.subheader("Teams")
    if not s["teams"]:
        st.info("No teams registered yet.")
        return
    st.caption(
        f"{len(s['teams'])} teams · {sum(len(t['members']) for t in s['teams'])} players"
    )
    st.markdown(ui.teams(s), unsafe_allow_html=True)


def fixtures_view(s):
    st.subheader("Matchups")
    league_progress(s)
    with st.expander("Tournament rules"):
        st.markdown(guide.RULES_SUMMARY)
    options = {
        t["id"]: t["name"]
        for t in sorted(s["teams"], key=lambda t: rules.team_sort_key(t["name"]))
    }
    selected = st.selectbox(
        "Filter by team",
        ["All"] + list(options),
        format_func=lambda v: "All teams" if v == "All" else options[v],
        key="public_filter",
    )
    rows = [
        m for m in s["matches"] if selected == "All" or selected in (m["a"], m["b"])
    ]
    if not rows:
        st.info("No fixtures available.")
    for label in ("In play", "Pending", "Completed"):
        section = [m for m in rows if m["status"] == label]
        if not section:
            continue
        st.markdown(f"### {label}")
        st.markdown(ui.match_cards(s, section), unsafe_allow_html=True)


def bracket_view(s):
    st.subheader("Knockout & prize winners")
    st.markdown(ui.knockout_bracket(s), unsafe_allow_html=True)
    if not any(m["stage"] != "Group" for m in s["matches"]):
        st.info(
            "The qualified teams will appear once the administrator confirms the top four."
        )
        return
    overall = rules.overall_standings(s)
    prizes = [(r["rank"], r["name"]) for r in overall if r["rank"] in (1, 2, 3)]
    if prizes:
        st.markdown(
            "### Final podium" if len(prizes) == 3 else "### Confirmed prize winners"
        )
        st.markdown(ui.podium(prizes), unsafe_allow_html=True)


def guide_view(s):
    guide.show(st, s)


@st.fragment(run_every="10s")
def public():
    s = data(cached=True)
    page = st.radio(
        "Tournament",
        ["Courts", "Fixtures", "Rankings", "Teams", "Knockout", "How to Play"],
        horizontal=True,
        label_visibility="collapsed",
        key="public_page",
    )
    {
        "Courts": participant_courts,
        "Fixtures": fixtures_view,
        "Rankings": rankings_view,
        "Teams": teams_view,
        "Knockout": bracket_view,
        "How to Play": guide_view,
    }[page](s)
    st.caption("Automatically refreshes every 10 seconds while this page is open.")


def import_excel_teams(s):
    st.subheader("Import allocated teams from Excel")
    replacing = bool(s["teams"] or s["matches"])
    has_matches = bool(s["matches"])
    if replacing:
        st.info(
            f"{len(s['teams'])} teams are currently saved in tournament storage. You can upload a new roster below to replace them."
        )
        if has_matches:
            completed = sum(m["status"] == "Completed" for m in s["matches"])
            running = sum(m["status"] == "In play" for m in s["matches"])
            st.warning(
                f"Replacing this roster will remove all {len(s['matches'])} existing fixtures "
                f"({completed} completed, {running} in play), including results and court assignments. "
                "Download a backup first if you need to retain the existing record."
            )
        st.download_button(
            "Download current tournament backup (JSON)",
            data=json.dumps(s, ensure_ascii=False, indent=2),
            file_name="tournament-backup.json",
            mime="application/json",
            key=f"roster_backup_{s['version']}",
        )
    uploaded_file = st.file_uploader(
        "Upload the Participants workbook",
        type=["xlsx"],
        key=f"roster_upload_{s['version']}",
        help="Use the supplied allocated roster. Judges marked Conducting are excluded.",
    )
    if uploaded_file is None:
        return

    file_bytes = uploaded_file.getvalue()
    # Bind confirmations to this file and saved revision, not a previous upload.
    confirmation_key = f"{s['version']}_{hashlib.sha256(file_bytes).hexdigest()}"
    try:
        teams, excluded = read_roster(file_bytes)
    except ValueError as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("The workbook could not be read. Upload a valid .xlsx file.")
        return

    a, b, c = st.columns(3)
    a.metric("Teams", len(teams))
    b.metric("Players", sum(len(members) for members in teams.values()))
    c.metric("Not competing", len(excluded))
    preview = [
        {"Team": name, **{f"Member {i+1}": person for i, person in enumerate(members)}}
        for name, members in teams.items()
    ]
    st.dataframe(preview, hide_index=True, use_container_width=True)
    exclusions_approved = True
    if excluded:
        with st.expander("Personnel not competing"):
            for person in excluded:
                st.text(person)
        exclusions_approved = st.checkbox(
            "Confirm these personnel are intentionally excluded from competition.",
            key=f"roster_exclusions_{confirmation_key}",
        )

    replacement_approved = not replacing
    if replacing:
        if has_matches:
            confirmation = st.text_input(
                "Type REPLACE to confirm removal of all existing teams, fixtures and results",
                key=f"roster_replace_text_{confirmation_key}",
            )
            replacement_approved = confirmation.strip() == "REPLACE"
        else:
            replacement_approved = st.checkbox(
                "Replace all currently saved teams with this Excel roster.",
                key=f"roster_replace_check_{confirmation_key}",
            )
    label = (
        "Replace roster and reset matches"
        if has_matches
        else ("Replace roster" if replacing else "Confirm and import teams")
    )
    if st.button(
        label,
        type="primary",
        disabled=not (exclusions_approved and replacement_approved),
        key=f"roster_confirm_{confirmation_key}",
    ):
        change(
            s,
            lambda x: register_roster(
                x,
                teams,
                replace=replacing,
                clear_matches=has_matches and replacement_approved,
            ),
            f"{'Replaced roster with' if replacing else 'Imported'} {len(teams)} teams successfully."
            + (" Previous fixtures and results cleared." if has_matches else ""),
        )
    st.caption(
        "All imported teams compete in a single league. Generate fixtures when the roster is ready."
    )


def admin_teams(s):
    import_excel_teams(s)
    st.divider()
    st.subheader("Team registration")
    options = {
        t["id"]: t["name"]
        for t in sorted(s["teams"], key=lambda t: rules.team_sort_key(t["name"]))
    }
    tid = st.selectbox(
        "Edit team or register a new one",
        [None] + list(options),
        format_func=lambda x: "New team" if x is None else options[x],
    )
    current = rules.team(s, tid) or {"name": "", "members": [""] * 4, "group": "A"}
    with st.form(f"team_form_{tid}"):
        nm = st.text_input("Team name", value=current["name"])
        members = [
            st.text_input(f"Member {i+1}", value=current["members"][i])
            for i in range(4)
        ]
        if st.form_submit_button("Save team", type="primary"):
            change(
                s,
                lambda x: rules.save_team(
                    x, nm, members, current.get("group", "A"), tid
                ),
                "Team saved.",
            )
    if tid and not s["matches"]:
        if st.checkbox("Confirm removal of selected team"):
            if st.button("Remove team"):
                change(s, lambda x: rules.delete_team(x, tid), "Team removed.")
    teams_view(s)


def score_inputs(s, m, prefix):
    st.caption("Optional: enter both final rally scores or leave both blank.")
    a, b = st.columns(2)
    score_a = a.number_input(
        f"{name(s,m['a'])} score",
        min_value=0,
        max_value=999,
        step=1,
        value=m.get("score_a"),
        key=f"{prefix}_a_{m['id']}_{s['version']}",
    )
    score_b = b.number_input(
        f"{name(s,m['b'])} score",
        min_value=0,
        max_value=999,
        step=1,
        value=m.get("score_b"),
        key=f"{prefix}_b_{m['id']}_{s['version']}",
    )
    return score_a, score_b


def admin_courts(s):
    st.subheader("Court control")
    count = st.number_input(
        "Active courts", 1, 4, value=s["courts"], step=1, key=f"count_{s['version']}"
    )
    if st.button("Apply court count"):
        change(
            s, lambda x: rules.set_courts(x, int(count)), "Court availability updated."
        )
    running, free, available = assignment_options(s)
    upcoming_view(s)
    st.markdown("### Assign a match")
    if free and available:
        with st.form(f"assign_{s['version']}"):
            court = st.selectbox(
                "Available court", free, format_func=lambda i: f"Court {i}"
            )
            mid = st.selectbox(
                "Matchup",
                [m["id"] for m in available],
                format_func=lambda mid: matchup(s, rules.match(s, mid))
                + " · "
                + rules.match_label(rules.match(s, mid)),
            )
            if st.form_submit_button("Assign match", type="primary"):
                change(s, lambda x: rules.assign(x, mid, court), "Match assigned.")
    else:
        if not free:
            title = "All courts are occupied"
            detail = (
                "Record a match winner or release a court to assign the next matchup."
            )
        elif not any(m["status"] == "Pending" for m in s["matches"]):
            title = "No pending matchups"
            detail = "Generate fixtures, or advance to the knockout stage when the league is complete."
        else:
            title = "Waiting for eligible teams"
            detail = "Pending matchups involve teams currently in play. Finish a current match to continue."
        st.info(f"{title}. {detail}")
    st.markdown("### Record match winner")
    if not running:
        st.caption("No matches currently in play.")
    for m in sorted(running, key=lambda x: x["court"]):
        with st.container(border=True):
            st.markdown(f"**Court {m['court']} · {rules.match_label(m)}**")
            st.write(matchup(s, m))
            with st.form("winner_" + m["id"]):
                win = st.radio(
                    "Winning team",
                    [None, m["a"], m["b"]],
                    format_func=lambda t: "Select winner" if t is None else name(s, t),
                )
                with st.expander("Record scores (optional)", expanded=False):
                    score_a, score_b = score_inputs(s, m, "winner")
                if st.form_submit_button(
                    "Confirm winner & release court", type="primary"
                ):
                    if win is None:
                        st.warning("Select a winner first.")
                    else:
                        change(
                            s,
                            lambda x: rules.declare(x, m["id"], win, score_a, score_b),
                            "Result saved; court released.",
                        )
            if st.button("Return match to pending", key="release_" + m["id"]):
                change(
                    s,
                    lambda x: rules.release(x, m["id"]),
                    "Court released; matchup returned to pending.",
                )
    court_view(s)


def admin_fixtures(s):
    st.subheader("Fixture management")
    if not s["matches"]:
        n = len(s["teams"])
        options = rules.possible_match_counts(n)
        if options:
            k = st.selectbox(
                "League matches per team",
                options,
                index=options.index(rules.default_match_count(n)),
            )
            st.caption(
                f"{n} teams · {k} matches each · {n*k//2} league matches. Opponents are randomly balanced without repeat matchups."
            )
            if st.button("Generate fixtures", type="primary"):
                change(
                    s, lambda x: rules.generate_fixtures(x, k), "Fixtures generated."
                )
        else:
            st.info("Register at least two teams first.")
    else:
        st.caption(
            "The match count is fixed after generation. To change it, use Reset (clears all results but keeps teams)."
        )
        if not rules.league_schedule_valid(s):
            if "league_matches_per_team" in s:
                st.warning(
                    "The configured schedule is invalid. Review before resetting; existing results are preserved."
                )
            elif any(m["stage"] != "Group" for m in s["matches"]):
                st.warning(
                    "This older schedule has missing league matchups. Existing knockout fixtures are preserved."
                )
            else:
                missing = rules.missing_league_pairs(s)
                if missing:
                    st.warning(
                        f"{len(missing)} legacy league matchups are missing. Add them without changing saved results."
                    )
                    if st.button(
                        f"Add {len(missing)} missing fixtures", type="primary"
                    ):
                        change(
                            s,
                            rules.add_missing_league_fixtures,
                            "Missing league fixtures added.",
                        )
                else:
                    st.warning("Legacy schedule is invalid; review your data.")
    fixtures_view(s)


def admin_results(s):
    st.subheader("Correct completed result")
    finished = [m for m in s["matches"] if m["status"] == "Completed"]
    if finished:
        mid = st.selectbox(
            "Completed match",
            [m["id"] for m in finished],
            format_func=lambda i: matchup(s, rules.match(s, i)),
        )
        m = rules.match(s, mid)
        winner = st.radio(
            "Correct winner",
            [m["a"], m["b"]],
            index=0 if m["winner"] == m["a"] else 1,
            format_func=lambda t: name(s, t),
            key="correct_" + mid,
        )
        if st.button("Save winner", type="primary"):
            change(s, lambda x: rules.correct(x, mid, winner), "Winner corrected.")
        with st.expander("Add or edit scores (optional)", expanded=False):
            with st.form(f"edit_scores_{mid}_{s['version']}"):
                st.caption(
                    f"Recorded winner: {name(s,m['winner'])}. Save any winner correction first."
                )
                score_a, score_b = score_inputs(s, m, "correct")
                if st.form_submit_button("Save scores"):
                    change(
                        s,
                        lambda x: rules.correct(x, mid, m["winner"], score_a, score_b),
                        "Scores updated.",
                    )
    else:
        st.info("No completed matches.")
    rankings_view(s)


def admin_playoffs(s):
    st.subheader("Knockout stage")
    existing = any(m["stage"] != "Group" for m in s["matches"])
    if existing:
        bracket_view(s)
        if all(m["status"] == "Pending" for m in s["matches"] if m["stage"] != "Group"):
            if st.button("Remove unplayed playoffs"):
                change(s, rules.remove_playoffs, "Playoffs removed.")
        return
    if not rules.league_complete(s):
        st.info(
            "Finish all scheduled league matches before creating semi-finals. Review any schedule issues under Fixtures."
        )
        return
    try:
        seeds = rules.recommended_seeds(s)
        st.write(f"Semi-final 1: {name(s,seeds[0])} vs {name(s,seeds[3])}")
        st.write(f"Semi-final 2: {name(s,seeds[1])} vs {name(s,seeds[2])}")
        if st.button("Confirm qualifiers & generate semi-finals", type="primary"):
            change(
                s, lambda x: rules.create_playoffs(x, seeds), "Semi-finals generated."
            )
    except ValueError as e:
        st.warning(str(e))
        if len(s["teams"]) >= 4:
            st.write(
                "If a tie remains, apply your agreed tie-break (e.g. a playoff conducted separately), then enter the four approved seeds. Seed 1 plays seed 4; seed 2 plays seed 3."
            )
            with st.form("manual_seeds"):
                ids = [t["id"] for t in s["teams"]]
                seeds = [
                    st.selectbox(
                        f"Seed {n+1}", ids, index=n, format_func=lambda t: name(s, t)
                    )
                    for n in range(4)
                ]
                approved = st.checkbox(
                    "I confirm that these qualifiers were determined according to the agreed tournament rules."
                )
                if st.form_submit_button("Generate semi-finals"):
                    if approved:
                        change(
                            s,
                            lambda x: rules.create_playoffs(x, seeds),
                            "Semi-finals generated.",
                        )
                    else:
                        st.warning("Confirm the qualifiers first.")
    rankings_view(s)


def backup_view(s):
    st.subheader("Export & backup")
    stats = backup.summary(s)
    for col, (label, value) in zip(
        st.columns(3),
        [
            ("Teams", stats["teams"]),
            ("Completed", stats["completed"]),
            ("Fixtures", stats["matches"]),
        ],
    ):
        col.metric(label, value)
    st.caption(
        "Download a backup after setup, periodically during the tournament and after the final. Files reflect the saved state at the time this page was loaded."
    )
    a, b = st.columns(2)
    a.download_button(
        "Export results (.xlsx)",
        data=backup.results_workbook(s),
        file_name=f"badminton-results-v{s['version']}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"export_results_{s['version']}",
    )
    b.download_button(
        "Full backup (.json)",
        data=backup.backup_bytes(s),
        file_name=f"badminton-backup-v{s['version']}.json",
        mime="application/json",
        key=f"export_backup_{s['version']}",
    )
    st.caption(
        "Excel: league standings, all fixtures and results, overall placements and summary. JSON: complete tournament state, including rosters and active court assignments. Keep JSON private; it contains names."
    )
    st.divider()
    st.markdown("### Restore tournament backup")
    st.warning(
        "Restoring replaces the current teams, fixtures, results and court assignments. Download the current backup first. This does not change your admin password or hosting settings."
    )
    uploaded = st.file_uploader(
        "Upload a tournament backup (.json)",
        type=["json"],
        key=f"restore_upload_{s['version']}",
    )
    if uploaded is None:
        return
    raw = uploaded.getvalue()
    try:
        snapshot = backup.read_backup(raw)
    except ValueError as e:
        st.error(str(e))
        return
    saved = backup.summary(snapshot)
    st.success(
        f"Validated backup: {saved['teams']} teams · {saved['matches']} fixtures · {saved['completed']} completed · {saved['in_play']} in play · {saved['courts']} courts."
    )
    if saved["in_play"]:
        st.info(
            "This backup includes live assignments. Verify the courts before resuming play."
        )
    key = f"{s['version']}_{hashlib.sha256(raw).hexdigest()}"
    with st.form(f"restore_confirm_{key}"):
        acknowledged = st.checkbox(
            "I downloaded the current backup (or accept replacing the current tournament)."
        )
        confirm = st.text_input("Type RESTORE to confirm")
        if st.form_submit_button("Restore backup", type="primary"):
            if not acknowledged or confirm != "RESTORE":
                st.warning("Confirm both steps before restoring.")
            else:
                change(
                    s,
                    lambda x: backup.restore_into(x, snapshot),
                    "Tournament backup restored.",
                )


def admin():
    password = os.environ.get("TOURNAMENT_ADMIN_PASSWORD") or config(
        "admin_password", ""
    )
    if not password or password.startswith("REPLACE_"):
        st.warning(
            "Admin access is not configured. Set a strong admin_password in secrets."
        )
        return
    if not st.session_state.get("authenticated"):
        with st.form("login"):
            entered = st.text_input("Admin password", type="password")
            if st.form_submit_button("Sign in"):
                if hmac.compare_digest(entered.encode(), str(password).encode()):
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Incorrect password.")
        return
    left, right = st.columns(2)
    if left.button("Refresh data"):
        st.rerun()
    if right.button("Sign out"):
        st.session_state["authenticated"] = False
        st.rerun()
    s = data()
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    page = st.radio(
        "Admin controls",
        [
            "Courts",
            "Teams",
            "Fixtures",
            "Results",
            "Knockout",
            "Backup & Export",
            "Reset",
        ],
        horizontal=True,
        key="admin_page",
    )
    if page == "Reset":
        st.warning("Reset clears every match and result but keeps team registration.")
        if st.text_input("Type RESET to confirm") == "RESET" and st.button(
            "Reset all matches"
        ):
            change(s, rules.reset_matches, "Matches and results reset.")
    else:
        {
            "Courts": admin_courts,
            "Teams": admin_teams,
            "Fixtures": admin_fixtures,
            "Results": admin_results,
            "Knockout": admin_playoffs,
            "Backup & Export": backup_view,
        }[page](s)


st.markdown(ui.CSS, unsafe_allow_html=True)
st.markdown(
    ui.hero(
        config("event_name", "Depot Badminton Championship"),
        config("event_subtitle", "Tournament dashboard"),
    ),
    unsafe_allow_html=True,
)
mode = st.radio(
    "Access", ["Participant", "Admin"], horizontal=True, label_visibility="collapsed"
)
if mode == "Participant":
    public()
else:
    admin()

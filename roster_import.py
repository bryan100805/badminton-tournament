"""Import the supplied roster's preallocated teams, without importing judges."""

from collections import defaultdict
from io import BytesIO
import re
from openpyxl import load_workbook
import tournament as rules

HEADERS = ("S/N", "Rank", "Name", "Attending", "Team", "Source row")
EXCLUSIONS = {"", "conducting", "reserve", "reserves", "neutral judge", "judge"}


def read_roster(file_bytes):
    """Return (team-to-members mapping, attending but excluded personnel)."""
    if len(file_bytes) > 5 * 1024 * 1024:
        raise ValueError("Upload an Excel roster smaller than 5 MB.")
    workbook = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)
    teams = defaultdict(list)
    excluded = []
    seen_names = set()
    team_labels = {}
    try:
        if "Participants" not in workbook.sheetnames:
            raise ValueError("The Participants worksheet is missing.")
        sheet = workbook["Participants"]
        headers = next(
            sheet.iter_rows(
                min_row=8, max_row=8, min_col=2, max_col=7, values_only=True
            )
        )
        if tuple(str(v or "").strip().casefold() for v in headers) != tuple(
            h.casefold() for h in HEADERS
        ):
            raise ValueError(
                "Unexpected spreadsheet layout. Keep the supplied headings in cells B8:G8."
            )
        for serial, rank, name, attending, team, source in sheet.iter_rows(
            min_row=9, min_col=2, max_col=7, values_only=True
        ):
            if str(attending or "").strip().upper() != "Y":
                continue
            name = str(name or "").strip()
            rank = str(rank or "").strip()
            team = str(team or "").strip()
            if not name or not rank:
                raise ValueError("Every attending row must contain a rank and name.")
            name_key = " ".join(name.split()).casefold()
            if name_key in seen_names:
                raise ValueError(f"Duplicate participant: {name}")
            seen_names.add(name_key)
            display = f"{rank} {name}"
            team_key = " ".join(team.split()).casefold()
            if team_key in EXCLUSIONS:
                excluded.append(display)
                continue
            label = team_labels.setdefault(team_key, team)
            teams[label].append(display)
        if not teams:
            raise ValueError(
                "No completed team allocations found. Fill the Team column first."
            )
        errors = [
            f"{name}: {len(members)} members (exactly 4 required)"
            for name, members in teams.items()
            if len(members) != 4
        ]
        if errors:
            raise ValueError("Invalid team allocation:\n" + "\n".join(errors))

        # Sort numbered team labels naturally so Team 2 appears before Team 10.
        def sort_key(label):
            match = re.fullmatch(r"team\s+(\d+)", label, re.I)
            return (0, int(match.group(1)), "") if match else (1, 0, label.casefold())

        return {name: teams[name] for name in sorted(teams, key=sort_key)}, excluded
    finally:
        workbook.close()


def register_roster(state, teams, *, replace=False, clear_matches=False):
    """Import a validated roster; replacement and match deletion require explicit approval."""
    rules.require(
        replace or (not state["teams"] and not state["matches"]),
        "Tournament already contains data. Choose Replace roster to continue.",
    )
    rules.require(
        not state["matches"] or (replace and clear_matches),
        "Existing fixtures and results must be explicitly cleared before roster replacement.",
    )
    rules.require(bool(teams), "No teams provided.")
    # Stage all validation before changing the live in-memory state.
    staged = rules.new_state()
    for name, members in teams.items():
        rules.save_team(staged, name, members, group="A")
    # Commit only after every new team validates. Keep court settings and state version.
    state["teams"] = staged["teams"]
    if replace:
        rules.reset_matches(state)

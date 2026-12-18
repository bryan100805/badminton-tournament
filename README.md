# Depot Badminton Championship

A mobile-friendly Python/Streamlit tournament dashboard. No individual player assignments, match times, or numeric scores. Each team has exactly four members. Only teams are assigned to courts; the admin records the winning team.

## What is included
- Participant view: live courts, all matchups (filter by team), group rankings, team directory, completed results and knockout/podium.
- Admin view: password gate, team registration and editing, one or two groups, balanced random grouping, round-robin fixtures, 1–4 courts, assignment and release, winner recording, correction, semi-finals/final/third-place matches and a confirmed reset.
- Automatic rank and court updates after each result. Participant page refreshes every 10 seconds.
- Persistent SQLite storage locally; private Google Sheets storage for deployment.
- Excel team importer with preview, four-person team validation, duplicate-name detection and explicit confirmation of excluded judges.
- Fourteen automated engine/storage/import tests (one optional test uses the private dataset when present).

## Included private roster (do not upload to GitHub)

The private-data folder includes Badminton_Tournament_Team_Allocations.xlsx: 55 attendees, 13 teams of four (52 competitors), and three neutral judges marked Conducting. Team allocations are already filled and editable. The workbook is not automatically loaded at startup.

Keep private-data on your own computer and use the admin upload only on authorised hosting. The .gitignore excludes this folder and spreadsheet files. Do not upload it through GitHub's web upload, which may not honor .gitignore.

### Import the Excel roster

1. Open the running app and sign in under Admin.
2. Choose Teams and upload the allocated workbook from private-data.
3. Confirm that the preview shows 13 teams, 52 players and 3 excluded personnel. Confirm the excluded judge names.
4. Click Confirm and import teams. The import is atomic and available only while the tournament is empty.
5. Randomise into two balanced groups (recommended: 7 teams in A, 6 teams in B) before generating fixtures. This creates 36 group matches instead of 78 in one group. Confirm the format suits your booked time. With three judges, use three active courts if each court requires a dedicated neutral judge.
6. Generate fixtures in the Fixtures tab, then use Courts to assign matches and declare winners.

The file format remains the Participants worksheet with columns B:G and headers on row 8. Rows marked Y are considered; Conducting, Judge, Reserve and blank allocations are excluded after your explicit confirmation. Each team must have four distinct people. Rank and name are displayed together. The neutral judges are shown during the import preview, not stored as competing teams.

## Option 1 — Run on your laptop first

Install Python 3.11 or 3.12 and download/unzip this project. Open a terminal in the folder containing app.py.

Windows PowerShell:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .streamlit/secrets.example.toml .streamlit/secrets.toml
.\.venv\Scripts\python.exe -m streamlit run app.py
```

macOS/Linux:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .streamlit/secrets.example.toml .streamlit/secrets.toml
.venv/bin/python -m streamlit run app.py
```

**Before launching**, edit the new .streamlit/secrets.toml, replacing the example admin password with a long unique password. Keep storage = "sqlite". Optionally add these at the top:
```toml
event_name = "Depot Badminton Championship"
event_subtitle = "15 Jan 2027 • Temasek Club"
```
Open http://localhost:8501. Select Admin to sign in or Participant for the read-only view. Local data is saved under data/tournament.db. It survives laptop app restarts.

You can alternatively set the environment variable TOURNAMENT_ADMIN_PASSWORD instead of including admin_password in a local secrets file.

## Option 2 — Deploy from GitHub for participants' phones

GitHub stores the code; Streamlit Community Cloud runs the Python app. GitHub Pages by itself does not run this Python backend.

### A. Create persistent cloud data storage (Google Sheets)

1. Sign in to Google Sheets, create a new private spreadsheet, and rename one worksheet tab exactly **Tournament**. Leave A1 empty. The app stores tournament data as JSON in A1; do not manually change that cell or share the sheet publicly.
2. Open https://console.cloud.google.com/ and create/select a project.
3. Enable **Google Sheets API** and **Google Drive API** in APIs & Services.
4. In IAM & Admin > Service Accounts, create a service account. Under Keys, add a new JSON key and download it. If your organisation disallows service-account keys, do not bypass that policy; use an approved storage option instead.
5. Share the spreadsheet with the service account's client_email as Editor (not with the public).
6. From https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit copy the text in place of SPREADSHEET_ID.
7. Keep the JSON key private. Copy its fields into a TOML table for Streamlit secrets as shown below. Use literal escaped newlines (backslash-n) in the private key, just as in the downloaded JSON string.

```toml
admin_password = "YOUR_LONG_UNIQUE_PASSWORD"
storage = "sheets"
spreadsheet_id = "YOUR_SPREADSHEET_ID"
worksheet_name = "Tournament"
event_name = "Depot Badminton Championship"
event_subtitle = "15 Jan 2027 • Temasek Club"

[gcp_service_account]
type = "service_account"
project_id = "YOUR_PROJECT_ID"
private_key_id = "FROM_JSON"
private_key = "-----BEGIN PRIVATE KEY-----\nYOUR_KEY\n-----END PRIVATE KEY-----\n"
client_email = "FROM_JSON"
client_id = "FROM_JSON"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "FROM_JSON"
```

The spreadsheet needs no public sharing. The website reads/writes it server-side. Store the TOML in Streamlit Secrets, not GitHub. Local SQLite data is not automatically migrated; set up teams on the deployed app separately.

### B. Upload code to GitHub

1. Create a new GitHub repository, preferably private.
2. Upload the **contents** of the extracted folder, including .streamlit/config.toml and .gitignore. Keep app.py at repository root. GitHub's web upload may skip hidden files; using Git or GitHub Desktop preserves them.
3. Never upload .streamlit/secrets.toml, a downloaded service account JSON key, data/tournament.db or the private-data folder. The example secrets file contains placeholders only.
4. If you already pushed the first version, copy app.py, roster_import.py, requirements.txt, .gitignore, README.md and tests/test_roster_import.py into your existing local repository. Keep your existing .git folder and deployed settings. Copy private-data into the local project only; do not commit it. Check the staged paths before pushing.

```bash
git add app.py roster_import.py requirements.txt .gitignore README.md tests/test_roster_import.py
git status
git diff --cached --name-only
git commit -m "Add Excel roster import"
git push origin main
```

Check that no real roster or credentials are already tracked. If a private workbook was previously committed, do not rely on .gitignore to remove it from Git history; follow your organisation's approved remediation process.

### C. Deploy the app

1. Sign in at https://share.streamlit.io/ with GitHub.
2. Choose Deploy an app and select the repository, branch (usually main), and app.py.
3. In Advanced settings choose Python 3.12 if available, and paste the real TOML from section A into Secrets.
4. Deploy. Copy the resulting .streamlit.app URL.
5. Test on a second phone: participant display, admin login, registering four members, fixture generation, assignment, winner confirmation and automatic refresh. Restart the app and verify results persist.

You can generate a QR code for the URL using an approved QR generator and share it with participants. Keep the admin password only with conducting personnel.

## How to operate the tournament

1. Import the prepared Excel roster or manually register teams (exactly four members each). Use Group A for one league, or A and B for two groups. Randomise into two balanced groups if desired.
2. Generate fixtures once. Each pair within a group plays once.
3. Under Courts choose the number of active courts (1–4). Select an available court and an eligible pending matchup, then Assign match. A court with an active match must be released/finished before it can be closed.
4. Once the teams finish, choose the winning team and confirm. Court becomes available; rankings and results update. You can return an unplayed match to pending without recording a winner.
5. Repeat until all group matches finish. Rankings are based on wins; head-to-head resolves a two-way tie when a direct match has completed. Multi-way or otherwise unresolved ties share a rank. Apply your agreed tie-breaker outside the app if needed.
6. Optional: in Knockout, confirm four qualifiers (top four from one group or top two from each of two groups), then allocate semi-final matches as usual. If qualification is tied, the admin must confirm manually determined seeds. Final and third-place fixtures are created automatically once both semi-finals finish. Record winners to display gold, silver and bronze.
7. Use Results to correct a wrong winner. Group-stage corrections are locked once playoff fixtures exist; remove unplayed playoffs before correcting. Semi-final corrections are locked after a placement match has started, preventing invalid brackets. Reset all matches only if intentionally starting again; it removes every result while retaining teams.

## Privacy, security and service limits

- For an internal military-unit event, confirm the use of external public hosting and the publication of names is authorised. Use aliases or approved display names. The participant view is not access-controlled within the app; a public deployment can be viewed by anyone with its URL. A private GitHub repository does NOT automatically make a deployed website private.
- If access should be restricted, configure Streamlit app sharing/access controls or use an organisation-approved internal hosting service. A shared admin password is a simple event control, not enterprise identity management; use one designated admin, strong password, and sign out on shared devices.
- Google Sheets stores a single compact state document. It is practical for a small one-day tournament, not a large multi-instance production app. Writes are serialized within one Streamlit process, and stale writes are rejected. Multiple independent app deployments writing to the same sheet are unsupported. Do not manually edit A1 while the app runs.
- The participant read cache reduces API calls. Hosting and Sheets quotas, internet connection and sleep/restart behavior may affect availability. Test on site and maintain a paper fallback.
- The code does not require numerical scores, player pairing information or match times. Court assignments are manual; there is no automatic schedule.
- Tests cover Python rules, local persistence, and the roster import (including the actual allocated workbook when present). The Streamlit UI and live Google Sheets service have not been run in the authoring environment. Cloud service credentials are not included.

## Files
- app.py — Streamlit user interface and admin controls
- tournament.py — fixtures, assignments, winners, rankings and playoffs
- storage.py — persistence and stale-write protection
- roster_import.py — Excel roster reader and registration validation
- private-data/Badminton_Tournament_Team_Allocations.xlsx — local-only allocated roster, excluded from Git
- requirements.txt — Python dependencies
- .streamlit/config.toml — visual theme
- .streamlit/secrets.example.toml — example configuration
- tests/test_tournament.py — standard-library tests
- tests/test_roster_import.py — roster parsing, exclusion, registration and integration tests
- .gitignore — excludes secret and local data files

Run tests from project root:
```bash
python -m unittest discover -s tests -v
```

Official guides:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
- https://docs.gspread.org/en/latest/oauth2.html

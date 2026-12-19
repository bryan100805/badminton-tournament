# 🏸 Depot Badminton Championship

A mobile-friendly tournament dashboard built with Python and Streamlit. Participants can follow live matches and rankings, while administrators manage the competition.

**[Open the tournament website](https://bappton-tournament-npgfvnbwvvpq9ljrvovbzi.streamlit.app/)**

## Features

| Participants | Administrators |
|---|---|
| Live courts, upcoming queue and matchups | Import and edit teams |
| Team directory and league rankings | Configure 1–4 courts and league match count |
| League progress and knockout bracket | Generate balanced fixtures and assign courts |
| Illustrated doubles guide and tournament rules | Record winners, correct results, export and restore backups |

## Tournament format

- Four members per team; two play each match, with pairs rotating.
- Single league with equal match counts (six per team by default for 13 teams).
- One point per league win; equal points use win percentage, head-to-head and optional comparable score difference. Unresolved ties are judge-approved. Top four qualify for the semi-finals.
- Semi-final winners contest the final; losers contest third place.

| Stage | Target score | Deuce | Score cap |
|---|---:|---:|---:|
| League | 11 | 10–10 | 15 |
| Semi-finals | 15 | 14–14 | 19 |
| Final / third place | 21 | 20–20 | 25 |

League matches have a 10-minute time limit. Full house rules are available under **How to Play** in the app.

## Run locally

Install Python 3.11 or 3.12, then run these commands in the project folder:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For admin access, create `.streamlit/secrets.toml` using a unique password:

```toml
admin_password = "YOUR_UNIQUE_PASSWORD"
storage = "sqlite"
```

## Admin workflow

1. Sign in under **Admin** and import or create teams.
2. Generate fixtures using the preferred number of league matches.
3. Assign matches to courts and record each winner.
4. Confirm the top four and complete the knockout matches.
5. Use **Backup & Export** to download Excel results and private JSON backups throughout the tournament. Restore JSON only if needed; it replaces the current tournament.

## Deploy or update

Deploy on [Streamlit Community Cloud](https://share.streamlit.io/) using your GitHub repository, the `main` branch and `app.py` as the entry point. Configure admin credentials in Streamlit Secrets.

To update an existing deployment, commit and push your changed files to GitHub. Include `assets/guide/` when updating the illustrated guide. Reboot the Streamlit app if changes do not appear.

## Data and privacy

SQLite stores data locally; cloud-local data may be lost on restarts or redeployment. Private Google Sheets storage is also supported when configured in Streamlit Secrets. Download a JSON backup regularly to recover after data loss.

Keep secrets, databases, service-account keys and personnel spreadsheets out of GitHub. Share participant information only as authorised.

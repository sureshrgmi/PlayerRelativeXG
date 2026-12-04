# Premier League xG Outperformers

A Streamlit dashboard showing which Premier League players score more (or fewer) goals than their expected goals (xG), from 2023-24 to the current season.

- **Overview**: every player's goals minus xG plotted against xG, plus top 10 over- and under-performer rankings
- **Player explorer**: running goals vs xG for any player, with a season-by-season breakdown
- **Full table**: sortable, filterable, downloadable as CSV

Filter by season, position, team and minimum minutes, or split players by season.

## Screenshots

**Overview**: goals minus xG for every player

![Overview](screenshots/overview.png)

**Player explorer**: running goals vs xG and a season-by-season breakdown

![Player explorer](screenshots/player.png)

**Full table**

![Full table](screenshots/table.png)

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The first run downloads the season files (about 16 MB) into `soccerdata/`. Use **Download latest gameweeks** in the sidebar to pick up new matches.

## Data

Official Fantasy Premier League match data (Opta xG), archived by [vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League). FPL's xG includes penalties, so goals minus xG does too.

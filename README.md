# על הקו

Personal commute PWA: next 3 Tel Aviv Red Line departures, Arlozorov ⇄ Ben Gurion. Plain HTML/CSS/JS, works offline, data from the official MoT GTFS feed.

```
site/       static PWA (Netlify publish dir)
scripts/    discover_stops.py · build_schedule.py · gtfs_common.py · make_icons.py · publish_data.ps1
config.json stop ids
tests/      node --test + python unittest
.github/workflows/update-schedule.yml   nightly data build → `data` branch
```

Requirements: Python 3.11+ (standard library only), Node 18+ for the tests.

## 1. Stop discovery (already done)

```
python scripts/discover_stops.py          # downloads ~330 MB feed into %LOCALAPPDATA%\next-train\gtfs.zip (outside OneDrive)
python scripts/discover_stops.py --zip path/to/gtfs.zip
```

Prints the light-rail stops named ארלוזורוב / בן גוריון (Red Line only) with the lines, headsigns and directions that call there.

Results as of 2026-12-01, already in `config.json`:

| Station | stop_id |
|---|---|
| Arlozorov, platform 1 (→ Petah Tikva) | 46681 |
| Arlozorov, platform 2 (→ Bat Yam) | 46932 |
| Ben Gurion, platform 1 (→ Petah Tikva) | 46684 |
| Ben Gurion, platform 2 (→ Bat Yam) | 46935 |

## 2. config.json

Each light-rail direction has `from`/`to` stations. A trip belongs to the direction if it stops at `from` and later (higher `stop_sequence`) at `to` — no `direction_id` guessing. Departures are computed for **both** stations, so the station switch in the app works in either direction.

## 3. Build the schedule locally

```
python scripts/build_schedule.py                       # → out/schedule.json
python scripts/build_schedule.py --zip path/to/gtfs.zip --today 2026-12-02
```

The job exits non-zero (and writes nothing) if any leg has no departures on today/tomorrow while that mode runs on that day.

Preview the site with real data:

```
python scripts/build_schedule.py --out site/schedule.json
python -m http.server 8080 -d site                      # http://localhost:8080
```

(`site/schedule.json` is git-ignored; it's only a local fallback.)

## 4. Tests

```
node --test tests/
python -m unittest discover -s tests -v
```

## 5. GitHub repo + nightly Action

1. Create a **public** repo named `next-train` under `NotNadav` (if you choose another name, change `SCHEDULE_URLS` at the top of `site/app.js`).
2. Push this folder to its `main` branch.
3. Repo → Settings → Actions → General → Workflow permissions → **Read and write**.
4. Actions → *Update schedule* → **Run workflow** once. It runs tests, builds, and force-pushes a single-commit `data` branch containing `schedule.json`.
5. Check `https://raw.githubusercontent.com/NotNadav/next-train/refs/heads/data/schedule.json` loads.

Cron runs at 01:30 and 03:30 UTC (03:30/05:30 Israel winter, 04:30/06:30 summer). Netlify builds only `main`, so data updates cost no deploy credits.

**If the Action can't download the feed** (gov.il sometimes blocks foreign IPs), use the Windows fallback below and disable the workflow.

## 6. Windows Task Scheduler fallback

`scripts/publish_data.ps1` builds the schedule and force-pushes it to the `data` branch of `origin` (your normal git credentials are used). Test it once by hand:

```
powershell -ExecutionPolicy Bypass -File scripts\publish_data.ps1
```

Then register it daily at 04:30:

```
schtasks /Create /TN "NextTrain schedule" /SC DAILY /ST 04:30 /F ^
  /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"C:\Users\nadav\OneDrive\Documents\helpers\rakevet\scripts\publish_data.ps1\""
```

Log: `out\publish.log`. In Task Scheduler, tick "Run task as soon as possible after a scheduled start is missed".

## 7. Netlify

Either connect the repo in the Netlify UI (production branch `main`, publish dir `site`, no build command — `netlify.toml` already sets this), or from the CLI:

```
npm i -g netlify-cli
netlify login
netlify init            # link to the GitHub repo, branch main, publish dir site
```

Avoid `netlify deploy --prod` for routine work — each production deploy costs 15 credits on the Free plan.

## 8. On the iPhone

Safari → open the Netlify URL → Share → **Add to Home Screen**. Open it once online so the service worker caches the app and the schedule; after that it works in airplane mode.

## Regenerating icons

```
python scripts/make_icons.py      # needs Pillow; output in site/icons/
```

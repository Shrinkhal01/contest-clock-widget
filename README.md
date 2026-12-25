<img src="assets/icon.png" width="96" alt="Contest Clock icon">

# Contest Clock widget

[![Tests](https://github.com/Shrinkhal01/contest-clock-widget/actions/workflows/tests.yml/badge.svg)](https://github.com/Shrinkhal01/contest-clock-widget/actions/workflows/tests.yml)

A **macOS desktop widget** with live countdowns to upcoming **Codeforces, LeetCode, CodeChef and AtCoder** contests.
GitHub dark theme, matches [**Repo Radar**](https://github.com/Shrinkhal01/repo-radar-widget). **No Claude, no Xcode** at runtime.

## How it works (the alarm-clock picture)

- **Reporter** = `backend/contests.py`: asks the 4 sites → saves **`~/.contest-clock/contests.json`**
- **Clock face** = Übersicht widget: redraws **every minute** → countdowns tick
- **Alarm** = a macOS **notification 30 min before** each contest

Why ask the sites only **once an hour**? → schedules rarely change → the widget runs the script every minute but it just reads the saved copy (fast, polite to the sites).

## Install (one time)

You need macOS and [Übersicht](https://tracesof.net/uebersicht/), which is free.

```bash
brew install --cask ubersicht
git clone https://github.com/Shrinkhal01/contest-clock-widget.git
cd contest-clock-widget
bash install.sh
```

`install.sh` links the widget into Übersicht and does a first check (prints a table).
The card appears **to the right of Repo Radar**.

## Use it

- **Click a contest** → opens it in your browser (register there)
- **Drag the header** to move it · **double-click the header** → back to default spot
- **Resize it: drag the grip ⌟ in the bottom-right corner** → taller card = more rows · double-click the header also resets the size
- **Scroll the list** with the trackpad / mouse wheel to see the rest · the bottom fades while there is more below
- Chips: **LIVE** (solid green) · **in 3h 16m** (green = within 24 h) · **in 3d** (grey)
- Badges: **CF** Codeforces · **LC** LeetCode · **CC** CodeChef · **AC** AtCoder  → acronym **C-L-C-A**
- Footer says **offline: …** if a site did not answer (its last known contests stay on screen)

## Run the backend alone

```bash
cd contest-clock-widget/backend
python3 contests.py --print               # table in the terminal
python3 contests.py --max-age 0 --print   # ignore the saved copy, ask the sites now
python3 contests.py --notify 0            # no notifications
python3 -m unittest -v test_contests.py   # tests (16), no internet needed
```

## Where the data comes from

| Site | How | If it fails |
|---|---|---|
| Codeforces | official API `contest.list` (JSON) | keep last known contests |
| LeetCode | GraphQL `topTwoContests` | **guess**: Weekly = every Sunday 08:00 IST, 90 min |
| CodeChef | `api/list/contests/all` (JSON) | keep last known contests |
| AtCoder | reads the "Upcoming Contests" table on atcoder.jp | keep last known contests |

## Files

```
backend/contests.py            the reporter (one parser per site)
backend/test_contests.py       16 tests with saved sample answers
ubersicht/contest-clock.widget/index.jsx   the widget
install.sh                     links the widget into Übersicht
~/.contest-clock/              contests.json, notified.json, error.log  (not in git)
```

## Settings

- Days ahead, notification minutes → flags of `contests.py` (`--days 7`, `--notify 15`)
- Rows shown, position → top of `index.jsx` (`MAX_ROWS`, `top`/`left` in `className`)

## Credits

- **Shrinkhal** ([@Shrinkhal01](https://github.com/Shrinkhal01)): idea, testing on a real Mac, every git command
- **Claude** (Anthropic): pair programmer; wrote the backend, tests and widget with Shrinkhal

## Licence

MIT. See [LICENSE](LICENSE).

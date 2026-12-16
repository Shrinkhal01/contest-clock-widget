#!/usr/bin/env python3
"""
Contest Clock - backend

What it does:
  1. Asks Codeforces, LeetCode, CodeChef and AtCoder for their upcoming contests.
  2. Keeps the ones in the next 14 days (and any running right now), sorted by start time.
  3. Saves them to ONE json file that the desktop widget reads.
  4. Pops up a macOS notification 30 minutes before a contest starts.

The internet is asked at most once an hour (saved copy in between),
so the widget can run this every minute for a live countdown.

Run it:
  python3 contests.py --print
  python3 contests.py --max-age 0 --print     # ignore the saved copy, ask now
  python3 contests.py --notify 0              # no notifications

Uses only the Python standard library.
"""

import argparse
import datetime
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

OUT_FILE = "~/.contest-clock/contests.json"
NOTIFIED_FILE = "~/.contest-clock/notified.json"
MAX_AGE_MIN = 60        # ask the internet at most this often
DAYS_AHEAD = 14         # show contests starting within this many days
NOTIFY_MIN = 30         # notification this many minutes before the start
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ContestClock/1.0"


# ------------------------------------------------------------------
# Downloading
# ------------------------------------------------------------------

def http_get(url, body=None, headers=None, timeout=15):
    """Download a page (or POST `body`) and return its text."""
    all_headers = {"User-Agent": USER_AGENT}
    if headers:
        all_headers.update(headers)
    data = body.encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, headers=all_headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def contest(platform, short, name, start, duration, url):
    """One contest, the same shape for every platform."""
    return {
        "platform": platform,
        "short": short,
        "name": name.strip(),
        "start": int(start),          # unix seconds (UTC)
        "duration": int(duration),    # seconds
        "url": url,
    }


# ------------------------------------------------------------------
# One parser per platform (each takes raw text, returns a list)
# ------------------------------------------------------------------

def parse_codeforces(text):
    """codeforces.com/api/contest.list -> {"status": "OK", "result": [ ... ]}"""
    data = json.loads(text)
    found = []
    for c in data["result"]:
        if c.get("phase") not in ("BEFORE", "CODING"):
            continue
        found.append(contest("Codeforces", "CF", c["name"], c["startTimeSeconds"],
                             c["durationSeconds"], "https://codeforces.com/contests/" + str(c["id"])))
    return found


def parse_leetcode(text):
    """leetcode.com/graphql -> {"data": {"topTwoContests": [ ... ]}}"""
    data = json.loads(text)["data"]
    items = data.get("topTwoContests") or data.get("upcomingContests") or []
    found = []
    for c in items:
        found.append(contest("LeetCode", "LC", c["title"], c["startTime"], c["duration"],
                             "https://leetcode.com/contest/" + c["titleSlug"]))
    return found


def leetcode_weekly_guess(now):
    """Backup if LeetCode refuses us: the Weekly Contest is every Sunday 02:30 UTC
    (08:00 in India) and lasts 90 minutes."""
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
    days_to_sunday = (6 - today.weekday()) % 7
    start = (today + datetime.timedelta(days=days_to_sunday)).replace(hour=2, minute=30, second=0, microsecond=0)
    if start.timestamp() + 90 * 60 <= now:
        start = start + datetime.timedelta(days=7)
    return [contest("LeetCode", "LC", "Weekly Contest (time estimated)", start.timestamp(), 90 * 60,
                    "https://leetcode.com/contest/")]


def parse_codechef(text):
    """codechef.com/api/list/contests/all -> {"present_contests": [...], "future_contests": [...]}"""
    data = json.loads(text)
    found = []
    for c in (data.get("present_contests") or []) + (data.get("future_contests") or []):
        start = datetime.datetime.fromisoformat(c["contest_start_date_iso"])
        minutes = int(c["contest_duration"])
        found.append(contest("CodeChef", "CC", c["contest_name"], start.timestamp(), minutes * 60,
                             "https://www.codechef.com/" + c["contest_code"]))
    return found


def parse_atcoder(page):
    """atcoder.jp/contests/ is a web page, not an API.
    We read the rows of the table with id="contest-table-upcoming"."""
    begin = page.find('id="contest-table-upcoming"')
    if begin == -1:
        return []
    end = page.find("</table>", begin)
    table = page[begin:end]

    found = []
    for row in table.split("<tr")[1:]:
        when = re.search(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d[+-]\d{4})", row)
        link = re.search(r'<a href="(/contests/[^"/]+)">([^<]+)</a>', row)
        length = re.search(r'<td class="text-center">\s*(\d+):(\d\d)\s*</td>', row)
        if not (when and link and length):
            continue
        start = datetime.datetime.strptime(when.group(1), "%Y-%m-%d %H:%M:%S%z")
        seconds = int(length.group(1)) * 3600 + int(length.group(2)) * 60
        found.append(contest("AtCoder", "AC", html.unescape(link.group(2)), start.timestamp(), seconds,
                             "https://atcoder.jp" + link.group(1)))
    return found


# ------------------------------------------------------------------
# Asking every platform
# ------------------------------------------------------------------

LEETCODE_QUERY = '{"query": "{ topTwoContests { title titleSlug startTime duration } }"}'


def fetch_codeforces():
    return parse_codeforces(http_get("https://codeforces.com/api/contest.list?gym=false"))


def fetch_leetcode():
    text = http_get("https://leetcode.com/graphql", body=LEETCODE_QUERY,
                    headers={"Content-Type": "application/json", "Referer": "https://leetcode.com/contest/"})
    return parse_leetcode(text)


def fetch_codechef():
    url = "https://www.codechef.com/api/list/contests/all?sort_by=START&sorting_order=asc&offset=0&mode=all"
    return parse_codechef(http_get(url))


def fetch_atcoder():
    return parse_atcoder(http_get("https://atcoder.jp/contests/?lang=en"))


FETCHERS = {
    "Codeforces": fetch_codeforces,
    "LeetCode": fetch_leetcode,
    "CodeChef": fetch_codechef,
    "AtCoder": fetch_atcoder,
}


def fetch_all(fetchers, previous, now):
    """Ask each platform. If one fails, keep its contests from last time
    (or, for LeetCode, our weekly guess) so the widget never goes empty."""
    contests = []
    errors = {}
    for platform, fetch in fetchers.items():
        try:
            contests.extend(fetch())
        except Exception as problem:          # network down, site changed, ...
            errors[platform] = str(problem)[:120]
            old = [c for c in previous.get("contests", []) if c["platform"] == platform]
            if old:
                contests.extend(old)
            elif platform == "LeetCode":
                contests.extend(leetcode_weekly_guess(now))
    return contests, errors


def select(contests, now, days=DAYS_AHEAD):
    """Keep running + upcoming (within `days`), no duplicates, soonest first."""
    seen = set()
    kept = []
    for c in sorted(contests, key=lambda c: c["start"]):
        ends = c["start"] + c["duration"]
        if ends <= now or c["start"] > now + days * 86400:
            continue
        key = (c["url"], c["start"])
        if key in seen:
            continue
        seen.add(key)
        kept.append(c)
    return kept


# ------------------------------------------------------------------
# Saved copy (so the internet is asked once an hour, not every minute)
# ------------------------------------------------------------------

def read_json(path, default):
    try:
        with open(os.path.expanduser(path)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    """Temp file first, then swap: the widget never reads a half file."""
    path = os.path.expanduser(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(temp, path)


def is_fresh(previous, max_age_min, now):
    fetched = previous.get("fetched_at")
    return fetched is not None and now - fetched < max_age_min * 60


def build_report(previous, now, max_age_min=MAX_AGE_MIN, fetchers=None, days=DAYS_AHEAD):
    if is_fresh(previous, max_age_min, now):
        contests = previous.get("contests", [])
        errors = previous.get("errors", {})
        fetched_at = previous["fetched_at"]
    else:
        contests, errors = fetch_all(fetchers or FETCHERS, previous, now)
        fetched_at = now
    return {
        "version": 1,
        "generated_at": int(now),
        "fetched_at": int(fetched_at),
        "contests": select(contests, now, days),
        "errors": errors,
    }


# ------------------------------------------------------------------
# Reminders
# ------------------------------------------------------------------

def due_reminders(contests, notified, now, minutes):
    """Contests starting within `minutes` that we have not announced yet."""
    due = []
    for c in contests:
        key = c["url"] + "@" + str(c["start"])
        starts_in = c["start"] - now
        if 0 < starts_in <= minutes * 60 and key not in notified:
            due.append((key, c))
    return due


def mac_notify(title, message):
    """Show a macOS notification (does nothing on other systems)."""
    if sys.platform != "darwin":
        return
    script = 'display notification {} with title {} sound name "Glass"'.format(
        json.dumps(message), json.dumps(title))
    subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10)


def send_reminders(report, now, minutes, notified_path=NOTIFIED_FILE, notify=mac_notify):
    if minutes <= 0:
        return []
    notified = set(read_json(notified_path, []))
    sent = []
    for key, c in due_reminders(report["contests"], notified, now, minutes):
        left = max(1, round((c["start"] - now) / 60))
        notify("Contest Clock", c["platform"] + ": " + c["name"] + " starts in " + str(left) + " min")
        notified.add(key)
        sent.append(key)
    # forget contests that are over (keeps the file tiny)
    still_relevant = {c["url"] + "@" + str(c["start"]) for c in report["contests"]}
    write_json(notified_path, sorted(notified & still_relevant))
    return sent


# ------------------------------------------------------------------
# Command line
# ------------------------------------------------------------------

def nice_time(seconds):
    seconds = int(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return str(days) + "d " + str(hours) + "h"
    if hours:
        return str(hours) + "h " + str(minutes) + "m"
    return str(minutes) + "m"


def print_summary(report, now):
    print("Contest Clock  |  " + str(len(report["contests"])) + " contests in the next " + str(DAYS_AHEAD) + " days")
    print("-" * 72)
    for c in report["contests"]:
        local = datetime.datetime.fromtimestamp(c["start"]).strftime("%a %d %b %H:%M")
        if c["start"] <= now:
            when = "LIVE"
        else:
            when = "in " + nice_time(c["start"] - now)
        print("  " + c["short"] + "  " + local + "  " + when.ljust(10) + c["name"][:40])
    for platform, error in report["errors"].items():
        print("  ! " + platform + ": " + error)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Contest Clock backend")
    parser.add_argument("--out", default=OUT_FILE, help="where to save the JSON")
    parser.add_argument("--max-age", type=int, default=MAX_AGE_MIN, help="minutes to reuse the saved copy (0 = always ask)")
    parser.add_argument("--days", type=int, default=DAYS_AHEAD, help="how many days ahead to show")
    parser.add_argument("--notify", type=int, default=NOTIFY_MIN, help="minutes before start to notify (0 = off)")
    parser.add_argument("--print", action="store_true", help="also print a table")
    args = parser.parse_args(argv)

    now = time.time()
    previous = read_json(args.out, {})
    report = build_report(previous, now, args.max_age, days=args.days)
    write_json(args.out, report)
    send_reminders(report, now, args.notify)
    if args.print:
        print_summary(report, now)
    return 0


if __name__ == "__main__":
    sys.exit(main())

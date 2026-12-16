"""
Tests for contests.py.  Run:  python3 -m unittest -v test_contests.py

No internet needed: each platform's answer is a small saved sample below,
shaped like the real one.
"""

import datetime
import json
import os
import tempfile
import unittest

import contests as cc

# Wed 16 Dec 2026 12:00 UTC (17:30 in India)
NOW = datetime.datetime(2026, 12, 16, 12, 0, tzinfo=datetime.timezone.utc).timestamp()
HOUR = 3600
DAY = 86400

CODEFORCES = json.dumps({"status": "OK", "result": [
    {"id": 2301, "name": "Good Bye 2026", "type": "CF", "phase": "BEFORE",
     "durationSeconds": 10800, "startTimeSeconds": int(NOW + 13 * DAY)},
    {"id": 2300, "name": "Codeforces Round 1144 (Div. 2)", "type": "CF", "phase": "BEFORE",
     "durationSeconds": 7200, "startTimeSeconds": int(NOW + 3 * DAY)},
    {"id": 2299, "name": "Running Round", "type": "CF", "phase": "CODING",
     "durationSeconds": 7200, "startTimeSeconds": int(NOW - HOUR)},
    {"id": 2290, "name": "Old Round", "type": "CF", "phase": "FINISHED",
     "durationSeconds": 7200, "startTimeSeconds": int(NOW - 5 * DAY)},
]})

LEETCODE = json.dumps({"data": {"topTwoContests": [
    {"title": "Weekly Contest 480", "titleSlug": "weekly-contest-480", "startTime": int(NOW + 4 * DAY), "duration": 5400},
    {"title": "Biweekly Contest 172", "titleSlug": "biweekly-contest-172", "startTime": int(NOW + 3 * DAY), "duration": 5400},
]}})

CODECHEF = json.dumps({"status": "success", "present_contests": [], "future_contests": [
    {"contest_code": "START269", "contest_name": "Starters 269",
     "contest_start_date_iso": "2026-12-16T20:00:00+05:30", "contest_duration": "120"},
]})

ATCODER = """
<div id="contest-table-upcoming"><table class="table">
<thead><tr><th>Start Time</th><th>Contest Name</th><th>Duration</th><th>Rated Range</th></tr></thead>
<tbody>
<tr>
  <td class="text-center"><a href='http://www.timeanddate.com/worldclock/fixedtime.html?iso=20261220T2100&p1=248' target='blank'><time class='fixtime fixtime-full'>2026-12-20 21:00:00+0900</time></a></td>
  <td><span aria-hidden='true' data-toggle='tooltip' title="Algorithm">&#9398;</span> <span class="user-blue">&#9673;</span>
      <a href="/contests/abc489">UNIQUE VISION Programming Contest 2026 (AtCoder Beginner Contest 489)</a></td>
  <td class="text-center">01:40</td>
  <td class="text-center"> - 1999</td>
</tr>
</tbody></table></div>
<div id="contest-table-recent"><table><tr><td><a href="/contests/abc400">Old one</a></td></tr></table></div>
"""


class ParserTests(unittest.TestCase):
    def test_codeforces_keeps_before_and_coding(self):
        found = cc.parse_codeforces(CODEFORCES)
        self.assertEqual([c["name"] for c in found],
                         ["Good Bye 2026", "Codeforces Round 1144 (Div. 2)", "Running Round"])
        self.assertEqual(found[1]["url"], "https://codeforces.com/contests/2300")
        self.assertEqual(found[1]["duration"], 7200)

    def test_leetcode(self):
        found = cc.parse_leetcode(LEETCODE)
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0]["url"], "https://leetcode.com/contest/weekly-contest-480")
        self.assertEqual(found[0]["short"], "LC")

    def test_codechef_time_zone(self):
        found = cc.parse_codechef(CODECHEF)
        self.assertEqual(found[0]["name"], "Starters 269")
        # 20:00 in India = 14:30 UTC
        self.assertEqual(found[0]["start"], int(NOW + 2.5 * HOUR))
        self.assertEqual(found[0]["duration"], 120 * 60)

    def test_atcoder_upcoming_table_only(self):
        found = cc.parse_atcoder(ATCODER)
        self.assertEqual(len(found), 1)
        c = found[0]
        self.assertEqual(c["url"], "https://atcoder.jp/contests/abc489")
        self.assertIn("Beginner Contest 489", c["name"])
        # 21:00 Japan (+9) = 12:00 UTC on the 20th
        self.assertEqual(c["start"], int(NOW + 4 * DAY))
        self.assertEqual(c["duration"], 100 * 60)

    def test_atcoder_without_table(self):
        self.assertEqual(cc.parse_atcoder("<html>maintenance</html>"), [])

    def test_leetcode_guess_is_next_sunday_0230_utc(self):
        guess = cc.leetcode_weekly_guess(NOW)[0]
        start = datetime.datetime.fromtimestamp(guess["start"], datetime.timezone.utc)
        self.assertEqual((start.weekday(), start.hour, start.minute), (6, 2, 30))   # Sunday
        self.assertEqual(start.day, 20)


def fake_fetchers(broken=()):
    """Fetchers that return the samples above; names in `broken` raise an error."""
    samples = {
        "Codeforces": lambda: cc.parse_codeforces(CODEFORCES),
        "LeetCode": lambda: cc.parse_leetcode(LEETCODE),
        "CodeChef": lambda: cc.parse_codechef(CODECHEF),
        "AtCoder": lambda: cc.parse_atcoder(ATCODER),
    }

    def fail():
        raise OSError("network down")

    return {name: (fail if name in broken else fetch) for name, fetch in samples.items()}


class ReportTests(unittest.TestCase):
    def test_sorted_running_first_and_window(self):
        report = cc.build_report({}, NOW, fetchers=fake_fetchers())
        names = [c["name"] for c in report["contests"]]
        self.assertEqual(names[0], "Running Round")        # started an hour ago, still on
        self.assertEqual(names[1], "Starters 269")          # in 2.5 hours
        self.assertNotIn("Old Round", names)
        starts = [c["start"] for c in report["contests"]]
        self.assertEqual(starts, sorted(starts))
        self.assertEqual(report["errors"], {})

    def test_days_window(self):
        report = cc.build_report({}, NOW, fetchers=fake_fetchers(), days=7)
        self.assertNotIn("Good Bye 2026", [c["name"] for c in report["contests"]])

    def test_fresh_copy_is_reused(self):
        first = cc.build_report({}, NOW, fetchers=fake_fetchers())

        def explode():
            raise AssertionError("should not ask the internet")

        later = cc.build_report(first, NOW + 10 * 60, max_age_min=60,
                                fetchers={"Codeforces": explode})
        self.assertEqual(later["fetched_at"], first["fetched_at"])
        self.assertEqual(len(later["contests"]), len(first["contests"]))

    def test_broken_platform_keeps_old_contests(self):
        first = cc.build_report({}, NOW, fetchers=fake_fetchers())
        later = cc.build_report(first, NOW + 2 * HOUR, max_age_min=60,
                                fetchers=fake_fetchers(broken=["AtCoder"]))
        self.assertIn("AtCoder", later["errors"])
        self.assertIn("AtCoder", [c["platform"] for c in later["contests"]])

    def test_leetcode_falls_back_to_guess(self):
        report = cc.build_report({}, NOW, fetchers=fake_fetchers(broken=["LeetCode"]))
        names = [c["name"] for c in report["contests"]]
        self.assertIn("Weekly Contest (time estimated)", names)


class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = os.path.join(self.tmp.name, "notified.json")
        self.report = cc.build_report({}, NOW, fetchers=fake_fetchers())
        self.shown = []

    def tearDown(self):
        self.tmp.cleanup()

    def notify(self, title, message):
        self.shown.append(message)

    def test_reminds_once_30_min_before(self):
        starters = NOW + 2.5 * HOUR
        too_early = cc.send_reminders(self.report, starters - 40 * 60, 30, self.state, self.notify)
        self.assertEqual(too_early, [])
        sent = cc.send_reminders(self.report, starters - 25 * 60, 30, self.state, self.notify)
        self.assertEqual(len(sent), 1)
        self.assertIn("Starters 269 starts in 25 min", self.shown[0])
        again = cc.send_reminders(self.report, starters - 20 * 60, 30, self.state, self.notify)
        self.assertEqual(again, [])                       # not twice

    def test_running_contest_gets_no_reminder(self):
        cc.send_reminders(self.report, NOW, 30, self.state, self.notify)
        self.assertFalse(any("Running Round" in m for m in self.shown))

    def test_zero_turns_off(self):
        self.assertEqual(cc.send_reminders(self.report, NOW, 0, self.state, self.notify), [])


class SmallTests(unittest.TestCase):
    def test_nice_time(self):
        self.assertEqual(cc.nice_time(2 * DAY + 3 * HOUR + 5), "2d 3h")
        self.assertEqual(cc.nice_time(HOUR + 15 * 60), "1h 15m")
        self.assertEqual(cc.nice_time(9 * 60), "9m")

    def test_write_json_whole(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "x", "c.json")
            cc.write_json(path, {"a": 1})
            self.assertEqual(cc.read_json(path, None), {"a": 1})
            self.assertFalse(os.path.exists(path + ".tmp"))


if __name__ == "__main__":
    unittest.main()

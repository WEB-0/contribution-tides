from collections import Counter
import csv
from datetime import date, datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import tides


class WeeklyExportTests(unittest.TestCase):
    def test_boundary_days_and_empty_weeks(self):
        start = date(2024, 2, 23)
        end = start + timedelta(days=363)
        commits = Counter({date(2024, 2, 29): 2, end: 5})
        pulls = Counter({start: 1, date(2024, 3, 1): 3, end: 2})
        rows = list(csv.reader(StringIO(tides.weekly_csv(start, commits, pulls))))
        self.assertEqual(len(rows), 53)
        self.assertEqual(rows[1], ["2024-02-23", "2024-02-29", "2", "1", "3"])
        self.assertEqual(rows[2], ["2024-03-01", "2024-03-07", "0", "3", "3"])
        self.assertEqual(rows[3][2:], ["0", "0", "0"])
        self.assertEqual(rows[-1][1:], [str(end), "5", "2", "7"])

    def test_daily_export_matches_all_weekly_totals_including_leap_day(self):
        with TemporaryDirectory() as tmp:
            card, table = Path(tmp) / "card.svg", Path(tmp) / "days.csv"
            args = ["tides", "Octo", "--through", "2024-03-01", "--daily-csv", str(table),
                    "--output", str(card)]
            commits = {date(2023, 3, 4): 1, date(2024, 2, 29): 4}
            pulls = {date(2024, 2, 29): 1, date(2024, 3, 1): 2}
            with patch("sys.argv", args), patch("tides.collect", return_value=(commits, pulls, {})) as fetch:
                tides.main()
            fetch.assert_called_once()
            rows = list(csv.reader(StringIO(table.read_text())))
            self.assertEqual(rows.pop(0), ["date_utc", "commits", "pull_requests", "total"])
            self.assertEqual(len(rows), 364)
            self.assertEqual(rows[0], ["2023-03-04", "1", "0", "1"])
            self.assertEqual(rows[1][1:], ["0", "0", "0"])
            self.assertEqual(rows[-2], ["2024-02-29", "4", "1", "5"])
            self.assertEqual(rows[-1], ["2024-03-01", "0", "2", "2"])
            buckets = tides.weekly_totals(date(2023, 3, 4), commits, pulls)
            for i, (_, _, *totals) in enumerate(buckets):
                week = rows[i * 7:i * 7 + 7]
                self.assertEqual([sum(int(row[k]) for row in week) for k in (1, 2, 3)], totals)

    def test_reject_conflicting_daily_files_before_collection(self):
        for flag in ["--weekly-csv", "--output"]:
            with patch("sys.argv", ["tides", "Octo", "--daily-csv", "days.csv", flag, "./days.csv"]), \
                 patch("sys.stderr", StringIO()), patch("tides.collect") as collect:
                with self.assertRaises(SystemExit):
                    tides.main()
                collect.assert_not_called()

    def test_csv_and_svg_share_one_snapshot(self):
        with TemporaryDirectory() as tmp:
            svg = Path(tmp) / "out.svg"
            table = Path(tmp) / "weeks.csv"
            args = ["tides", "Octo", "--weekly-csv", str(table), "--output", str(svg)]
            with patch("sys.argv", args), patch("tides.datetime") as clock, \
                 patch("tides.collect") as collect:
                clock.now.return_value = datetime(2025, 1, 1, tzinfo=timezone.utc)
                collect.return_value = Counter({date(2024, 12, 30): 5}), Counter({date(2025, 1, 1): 2}), {}
                tides.main()
                collect.assert_called_once()
            self.assertEqual(table.read_text().splitlines()[-1], "2024-12-26,2025-01-01,5,2,7")
            labels = [e.text for e in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}title")]
            self.assertIn("2024-12-26 ~ 2025-01-01 · 7건", labels)

    def test_reject_same_paths_before_collecting(self):
        args = ["tides", "Octo", "--output", "./card.svg", "--weekly-csv", "card.svg"]
        with patch("sys.argv", args), patch("tides.collect") as collect, patch("sys.stderr", StringIO()):
            with self.assertRaises(SystemExit) as err:
                tides.main()
            self.assertEqual(err.exception.code, 2)
            collect.assert_not_called()

    def test_past_cutoff_includes_leap_day_in_both_outputs(self):
        with TemporaryDirectory() as tmp:
            svg, table = Path(tmp) / "past.svg", Path(tmp) / "past.csv"
            args = ["tides", "Octo", "--through", "2024-02-29", "--output", str(svg),
                    "--weekly-csv", str(table)]
            with patch("sys.argv", args), patch("tides.collect") as collect:
                collect.return_value = {date(2024, 2, 29): 4}, {}, {}
                tides.main()
            collect.assert_called_once_with("Octo", date(2023, 3, 3), date(2024, 2, 29), exclude=[])
            self.assertEqual(table.read_text().splitlines()[-1], "2024-02-23,2024-02-29,4,0,4")
            self.assertIn("2024-02-23 ~ 2024-02-29 · 4건", svg.read_text())

    def test_invalid_cutoffs_never_collect(self):
        for day in ["2025-02-29", "20240302", "0001-01-01", "9999-12-31"]:
            with self.subTest(day=day), patch("sys.argv", ["tides", "Octo", "--through", day]), \
                 patch("tides.collect") as collect, patch("sys.stderr", StringIO()):
                with self.assertRaises(SystemExit) as err:
                    tides.main()
                self.assertEqual(err.exception.code, 2)
                collect.assert_not_called()

    def test_exclusions_accept_repeated_names_but_not_repository_paths(self):
        args = ["tides", "Octo", "--exclude-repo", "mirror", "--exclude-repo", ".github"]
        with patch("sys.argv", args), patch("tides.collect", return_value=({}, {}, {})) as collect, \
             patch("tides.save_output"), patch("sys.stderr", StringIO()):
            tides.main()
            self.assertEqual(collect.call_args.kwargs["exclude"], ["mirror", ".github"])
            args.extend(["--exclude-repo", "octo/elsewhere"])
            with self.assertRaises(SystemExit):
                tides.main()
            collect.assert_called_once()

    def test_static_card_omits_animation_without_changing_chart(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "still.svg"
            with patch("sys.argv", ["tides", "Octo", "--still", "--output", str(output)]), \
                 patch("tides.collect", return_value=({}, {}, {"Python": 12})), \
                 patch("tides.motion_fields") as motion:
                tides.main()
                motion.assert_not_called()
            svg = output.read_text()
            root = ElementTree.fromstring(svg)
            self.assertNotIn("<animate", svg)
            self.assertNotIn("rolling-water", svg)
            self.assertNotIn("움직임을 더했습니다", svg)
            self.assertIn("data:image/jpeg;base64,", svg)
            self.assertIn("Python 100.0%", svg)
            self.assertEqual(len(root.findall(".//{*}g/{*}title")), 52)

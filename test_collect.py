"""Offline checks for activity collected from the GitHub API."""
from datetime import date
import unittest
from unittest.mock import patch

import tides


class ActivityTests(unittest.TestCase):
    def test_unattributed_items_do_not_hide_later_activity(self):
        day = date(2026, 1, 2)
        stamp = "2026-01-02T14:30:00Z"
        owner = {"login": "Octo"}
        commits = [
            {"author": None}, {"author": {"login": None}},
            {"author": owner, "sha": "abc", "commit": {"committer": {"date": stamp}}},
        ]
        pulls = [
            {"id": i, "created_at": stamp, "user": user}
            for i, user in enumerate([None, {}, {"login": None}, {"login": "other"}, owner])
        ]
        repos = [{"visibility": "public", "full_name": "octo/project",
                  "fork": False, "default_branch": "main"}]
        with patch("tides.pages", side_effect=[repos, commits, pulls]), \
             patch("tides.subprocess.check_output", return_value='{"Python": 80}'):
            by_commit, by_pr, languages = tides.collect("octo", day, day)
        self.assertEqual(by_commit, {day: 1})
        self.assertEqual(by_pr, {day: 1})
        self.assertEqual(languages, {"Python": 80})

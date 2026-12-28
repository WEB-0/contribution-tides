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

    def test_overlapping_pages_do_not_inflate_language_shares(self):
        day = date(2026, 1, 2)
        repo = dict(id=7, visibility="public", full_name="octo/first",
                    fork=False, default_branch="main")
        repos = [repo, dict(repo, full_name="octo/renamed"),
                 dict(repo, id=8, full_name="octo/other")]
        with patch("tides.pages", side_effect=[iter(repos), [], [], [], []]) as pages, \
             patch("tides.subprocess.check_output", side_effect=['{"Go": 50}', '{"Rust": 50}']) as sizes:
            self.assertEqual(tides.collect("octo", day, day)[2], {"Go": 50, "Rust": 50})
        self.assertEqual(sizes.call_count, 2)
        self.assertEqual([call.args[0] for call in pages.call_args_list],
                         ["users/octo/repos", "repos/octo/first/commits", "repos/octo/first/pulls",
                          "repos/octo/other/commits", "repos/octo/other/pulls"])

    def test_skip_matching_repositories_before_fetching_any_of_their_metrics(self):
        day = date(2026, 1, 3)
        repos = [dict(visibility="public", full_name=f"Octo/{name}", fork=False,
                      default_branch="main") for name in ("Build", "build-tools", "docs")]
        with patch("tides.pages", side_effect=[repos, [], []]) as pages, \
             patch("tides.subprocess.check_output", return_value='{"Go": 20}') as languages:
            result = tides.collect("octo", day, day, exclude=["BUILD", "Docs"])
        self.assertEqual(result, ({}, {}, {"Go": 20}))
        self.assertEqual([call.args[0] for call in pages.call_args_list],
                         ["users/octo/repos", "repos/Octo/build-tools/commits",
                          "repos/Octo/build-tools/pulls"])
        languages.assert_called_once_with(["gh", "api", "repos/Octo/build-tools/languages"], text=True)

    def test_only_selected_projects_feed_the_card(self):
        day = date(2026, 2, 1)
        repos = [dict(visibility="public", full_name=f"Octo/{name}", fork=False,
                      default_branch="main") for name in ("cards", "art", "cards-old")]
        stamp = "2026-02-01T00:00:00Z"
        owner = {"login": "Octo"}
        changes = [{"sha": "abc", "author": owner, "commit": {"committer": {"date": stamp}}}]
        prs = [{"id": 22, "created_at": stamp, "user": owner}]
        with patch("tides.pages", side_effect=[repos, changes, [], [], prs]) as pages, \
             patch("tides.subprocess.check_output", side_effect=['{"Go": 1}', '{"Rust": 2}']):
            actual = tides.collect("octo", day, day, only=["CARDS", "cards", "art"])
        self.assertEqual(actual, ({day: 1}, {day: 1}, {"Go": 1, "Rust": 2}))
        self.assertEqual(pages.call_count, 5)

    def test_missing_project_cannot_overwrite_a_working_card(self):
        with patch("sys.argv", ["tides", "octo", "--only-repo", "missing"]), \
             patch("tides.pages", return_value=[]), patch("sys.stderr"), \
             patch("tides.save_output") as save, self.assertRaises(SystemExit) as err:
            tides.main()
        self.assertEqual(err.exception.code, 2)
        save.assert_not_called()

    def test_project_scope_is_unambiguous(self):
        for options in (["--only-repo", "a/b"], ["--only-repo", "a", "--exclude-repo", "b"]):
            with patch("sys.argv", ["tides", "octo", *options]), patch("sys.stderr"), \
                 patch("tides.collect") as collect, self.assertRaises(SystemExit):
                tides.main()
            collect.assert_not_called()

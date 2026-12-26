import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tides import save_output, save_report


class OutputTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "Requires POSIX mode bits")
    def test_refresh_keeps_existing_read_permissions(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "profile.svg"
            target.write_text("previous", encoding="utf-8")
            target.chmod(0o640)
            save_output(target, "<svg>파도</svg>")
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)
            self.assertEqual(target.read_bytes(), "<svg>파도</svg>".encode())

    def test_failed_swap_leaves_only_the_original_card(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "profile.svg"
            target.write_bytes(b"previous")
            with patch.object(Path, "replace", side_effect=OSError("busy")):
                with self.assertRaisesRegex(OSError, "busy"):
                    save_output(target, "new")
            self.assertEqual(target.read_bytes(), b"previous")
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_failed_csv_swap_restores_the_card_and_keeps_the_table(self):
        with TemporaryDirectory() as folder:
            card = Path(folder) / "profile.svg"
            table = Path(folder) / "weeks.csv"
            card.write_text("old card")
            card.chmod(0o640)
            table.write_text("old table")
            replace = Path.replace

            def reject_table(path, target):
                if target == table:
                    raise PermissionError("busy table")
                return replace(path, target)

            with patch.object(Path, "replace", reject_table), self.assertRaises(PermissionError):
                save_report(card, "new card", table, "new table")
            self.assertEqual(card.read_text(), "old card")
            if os.name == "posix":
                self.assertEqual(card.stat().st_mode & 0o777, 0o640)
            self.assertEqual(table.read_text(), "old table")
            self.assertEqual(set(Path(folder).iterdir()), {card, table})

    def test_bad_csv_directory_does_not_leave_a_first_card(self):
        with TemporaryDirectory() as folder:
            card = Path(folder) / "profile.svg"
            with self.assertRaises(FileNotFoundError):
                save_report(card, "new card", Path(folder) / "missing" / "weeks.csv", "new table")
            self.assertEqual(list(Path(folder).iterdir()), [])

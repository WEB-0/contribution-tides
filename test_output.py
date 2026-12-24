import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tides import save_output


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

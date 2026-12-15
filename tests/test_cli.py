import argparse
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opentfc import cli, paths


def _fake_targets(root: Path) -> list[paths.CleanTarget]:
    return [paths.CleanTarget(root, "Fake Temp", "temp")]


class HeadlessCleanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "junk.txt").write_text("x" * 100)

    def tearDown(self):
        self._tmp.cleanup()

    def _args(self, **overrides):
        base = dict(clean=True, browsers=False, all_users=False, dry_run=False)
        base.update(overrides)
        return argparse.Namespace(**base)

    def test_dry_run_leaves_files_in_place(self):
        with patch.object(paths, "collect_targets", return_value=_fake_targets(self.root)):
            exit_code = cli._run_headless(self._args(dry_run=True))

        self.assertEqual(exit_code, 0)
        self.assertTrue((self.root / "junk.txt").exists())

    def test_real_run_deletes_files(self):
        with patch.object(paths, "collect_targets", return_value=_fake_targets(self.root)):
            exit_code = cli._run_headless(self._args())

        self.assertEqual(exit_code, 0)
        self.assertFalse((self.root / "junk.txt").exists())
        self.assertTrue(self.root.is_dir())


if __name__ == "__main__":
    unittest.main()

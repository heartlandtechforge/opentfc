import tempfile
import unittest
from pathlib import Path

from opentfc.cleaner import clean_directory, human_size


class CleanDirectoryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_empties_files_and_subdirs_but_keeps_root(self):
        (self.root / "a.txt").write_text("hello")
        sub = self.root / "sub"
        sub.mkdir()
        (sub / "b.txt").write_text("world")

        result = clean_directory(self.root, log=lambda msg: None)

        self.assertTrue(self.root.is_dir())
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(result.deleted_count, 2)
        self.assertEqual(result.freed_bytes, len("hello") + len("world"))
        self.assertEqual(result.skipped_count, 0)

    def test_refuses_root_filesystem(self):
        messages = []
        result = clean_directory(Path("/"), log=messages.append)
        self.assertEqual(result.deleted_count, 0)
        self.assertTrue(any("refused" in m for m in messages))

    def test_refuses_home_directory_itself(self):
        messages = []
        result = clean_directory(Path.home(), log=messages.append)
        self.assertEqual(result.deleted_count, 0)
        self.assertTrue(any("refused" in m for m in messages))

    def test_missing_directory_is_a_noop(self):
        result = clean_directory(self.root / "does-not-exist", log=lambda msg: None)
        self.assertEqual(result.deleted_count, 0)
        self.assertEqual(result.skipped_count, 0)

    def test_dry_run_reports_without_deleting(self):
        (self.root / "a.txt").write_text("hello")

        result = clean_directory(self.root, log=lambda msg: None, dry_run=True)

        self.assertEqual(result.deleted_count, 1)
        self.assertEqual(result.freed_bytes, len("hello"))
        self.assertTrue((self.root / "a.txt").exists())


class HumanSizeTests(unittest.TestCase):
    def test_formats_bytes_up_to_terabytes(self):
        self.assertEqual(human_size(0), "0 B")
        self.assertEqual(human_size(512), "512 B")
        self.assertEqual(human_size(2048), "2.0 KB")
        self.assertEqual(human_size(5 * 1024 * 1024), "5.0 MB")


if __name__ == "__main__":
    unittest.main()

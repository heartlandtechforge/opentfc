import unittest
from pathlib import Path

from opentfc import paths


class CollectTargetsTests(unittest.TestCase):
    def test_always_includes_shared_temp(self):
        targets = paths.collect_targets(include_browsers=False, all_users=False)
        labels = {t.label for t in targets}
        self.assertTrue(any("tmp" in label.lower() or "temp" in label.lower() for label in labels))

    def test_no_duplicate_paths(self):
        targets = paths.collect_targets(include_browsers=True, all_users=False)
        resolved = [str(t.path) for t in targets]
        self.assertEqual(len(resolved), len(set(resolved)))

    def test_all_categories_are_known(self):
        targets = paths.collect_targets(include_browsers=True, all_users=False)
        for target in targets:
            self.assertIn(target.category, {"temp", "browser"})

    def test_without_browsers_no_browser_targets(self):
        targets = paths.collect_targets(include_browsers=False, all_users=False)
        self.assertTrue(all(t.category == "temp" for t in targets))


if __name__ == "__main__":
    unittest.main()

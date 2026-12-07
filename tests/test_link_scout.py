"""Tests for link_scout. Run: python3 -m unittest discover -s tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import link_scout


class ExtractLinksTest(unittest.TestCase):
    def test_inline_and_image_links(self):
        text = "See [docs](docs/guide.md) and ![logo](img/logo.png)."
        self.assertEqual(link_scout.extract_links(text), ["docs/guide.md", "img/logo.png"])

    def test_link_with_title(self):
        text = '[site](https://example.com "Example")'
        self.assertEqual(link_scout.extract_links(text), ["https://example.com"])

    def test_reference_and_autolinks(self):
        text = "[mlh]: https://www.mlh.com\n\nVisit <https://github.com> today."
        links = link_scout.extract_links(text)
        self.assertIn("https://www.mlh.com", links)
        self.assertIn("https://github.com", links)

    def test_links_inside_code_are_ignored(self):
        text = "Example: `[x](missing.md)`\n\n```md\n[y](also-missing.md)\n```\n\nReal: [z](real.md)"
        self.assertEqual(link_scout.extract_links(text), ["real.md"])


class ClassifyTest(unittest.TestCase):
    def test_buckets(self):
        self.assertEqual(link_scout.classify("#section"), "anchor")
        self.assertEqual(link_scout.classify("https://example.com"), "external")
        self.assertEqual(link_scout.classify("mailto:a@b.c"), "mailto")
        self.assertEqual(link_scout.classify("../README.md"), "file")


class ScoutTest(unittest.TestCase):
    def test_flags_missing_file_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "exists.md").write_text("# hi\n", encoding="utf-8")
            (root / "index.md").write_text(
                "[ok](exists.md) [bad](missing.md) [anchor](#top) "
                "[ext](https://example.com)\n",
                encoding="utf-8",
            )
            checked, problems = link_scout.scout([str(root)], online=False)
            self.assertEqual(checked, 2)  # anchor skipped, external skipped offline
            self.assertEqual(problems, [(str(root / "index.md"), "missing.md")])

    def test_fragment_links_resolve_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guide.md").write_text("# Guide\n", encoding="utf-8")
            self.assertTrue(link_scout.check_file_link("guide.md#setup", root))
            self.assertFalse(link_scout.check_file_link("nope.md#setup", root))


if __name__ == "__main__":
    unittest.main()

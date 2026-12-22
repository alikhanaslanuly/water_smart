import tempfile
import unittest
from pathlib import Path

import audit


def make_repo(files):
    root = Path(tempfile.mkdtemp())
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


class Slugs(unittest.TestCase):
    def test_github_style_slugs(self):
        self.assertEqual(audit.slug("4. Contract and semantics decisions"), "4-contract-and-semantics-decisions")
        self.assertEqual(audit.slug("Traceability: requirement → component → test"), "traceability-requirement--component--test")
        self.assertEqual(audit.slug("ADR-01 · Go server"), "adr-01--go-server")
        self.assertEqual(audit.slug("`code` and [link](x.md)"), "code-and-link")


class Links(unittest.TestCase):
    def test_missing_file_and_anchor_are_reported(self):
        root = make_repo({
            "docs/a.md": "# A\n\n[ok](b.md#target-heading) [bad file](missing.md) [bad anchor](b.md#nope) [web](https://example.com)\n",
            "docs/b.md": "# B\n\n## Target heading\n",
        })
        problems = audit.check_links(root, audit.collect_files(root))
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("missing.md" in p for p in problems))
        self.assertTrue(any("#nope" in p for p in problems))

    def test_links_inside_code_fences_are_ignored(self):
        root = make_repo({"docs/a.md": "# A\n\n```\n[x](missing.md)\n```\n"})
        self.assertEqual(audit.check_links(root, audit.collect_files(root)), [])


class Ids(unittest.TestCase):
    def test_undefined_and_defined_ids(self):
        root = make_repo({
            "docs/a.md": "# A\n\n| ID | Text |\n| --- | --- |\n| FR-01 | Defined here |\n\nSee FR-01 and FR-02, VT-03.\n",
            "docs/b.md": "## E-01 — Someone\n\nRefers to E-01 and DIP-9.\n",
        })
        undefined, _ = audit.check_ids(root, audit.collect_files(root))
        self.assertEqual(sorted(undefined), ["DIP-9", "FR-02", "VT-03"])

    def test_source_ranges_expand(self):
        root = make_repo({"docs/a.md": "# A\n\n- **[T1]** One\n- **[T2]** Two\n\nCovers T1–T3.\n"})
        undefined, _ = audit.check_ids(root, audit.collect_files(root))
        self.assertEqual(sorted(undefined), ["T3"])


class Confirmations(unittest.TestCase):
    TABLE = "| Record | Sent | Confirmation |\n| --- | --- | --- |\n| E-01 | `[date]` | `[date / pending]` |\n| E-02 | 2026-11-01 | 2026-11-02 |\n| E-03 | 2026-11-01 | 2026-11-02 |\n"

    def test_confirmed_needs_a_file_and_pending_is_open(self):
        root = make_repo({"docs/evidence/records.md": self.TABLE, "docs/evidence/confirmations/E-02-confirmation.png": "x"})
        problems, open_items = audit.check_confirmations(root / "docs/evidence/records.md", root / "docs/evidence/confirmations")
        self.assertEqual(problems, ["E-03: table says confirmed but no docs/evidence/confirmations/E-03-confirmation.* file exists"])
        self.assertIn("E-01: confirmation pending", open_items)
        self.assertIn("E-01: date the written record was sent is not filled in", open_items)

    def test_pending_with_a_file_is_inconsistent(self):
        root = make_repo({"docs/evidence/records.md": self.TABLE, "docs/evidence/confirmations/E-01-confirmation.png": "x"})
        problems, _ = audit.check_confirmations(root / "docs/evidence/records.md", root / "docs/evidence/confirmations")
        self.assertTrue(any(p.startswith("E-01: table says pending") for p in problems))


class RecordComparison(unittest.TestCase):
    def test_qa_extraction_and_loose_matching(self):
        md = "**Q1. Is it fine?**\n**Answer:** Yes, ready-to-use.\n"
        items = audit.extract_qa(md)
        self.assertEqual(items, [("question", "Q1. Is it fine?"), ("answer", "Yes, ready-to-use.")])
        self.assertIn(audit.loose("Yes, ready-to-use."), audit.loose("Q1. Is it fine?\n\nAnswer: Yes, readyto-use.\n"))

    def test_changed_wording_is_not_matched(self):
        self.assertNotIn(audit.loose("Yes, definitely."), audit.loose("Answer: Yes, probably."))


class Report(unittest.TestCase):
    def test_clean_repo_has_no_errors(self):
        root = make_repo({"docs/a.md": "# A\n\n| FR-01 | ok |\n\nFR-01\n"})
        report, errors = audit.build_report(root)
        self.assertEqual(errors, 0)
        self.assertIn("**Errors: 0.**", report)


if __name__ == "__main__":
    unittest.main()

import unittest

from backend.app.github.diff import changed_file


class DiffTests(unittest.TestCase):
    def test_maps_rename_and_separate_hunk_line_numbers(self):
        file = changed_file({
            "filename": "new.py", "previous_filename": "old.py", "status": "renamed",
            "additions": 2, "deletions": 1,
            "patch": "@@ -2,2 +2,2 @@\n unchanged\n-before\n+after\n@@ -9,0 +10 @@\n+new\n\\ No newline at end of file",
        })
        self.assertEqual(file.previous_path, "old.py")
        self.assertEqual(file.added, {3: "after", 10: "new"})
        self.assertEqual(file.removed, {3: "before"})
        self.assertIsNone(file.limitation)

    def test_zero_context_new_file_and_deleted_file(self):
        added = changed_file({"filename": "new.py", "status": "added", "additions": 1, "deletions": 0,
                              "patch": "@@ -0,0 +1 @@\n+print('hello')"})
        deleted = changed_file({"filename": "gone.py", "status": "removed", "additions": 0, "deletions": 1,
                                "patch": "@@ -1 +0,0 @@\n-print('hello')"})
        self.assertEqual(added.added, {1: "print('hello')"})
        self.assertEqual(deleted.removed, {1: "print('hello')"})

    def test_missing_and_truncated_patches_report_coverage_limits(self):
        metadata = {"filename": "image.png", "status": "modified", "additions": 1, "deletions": 0}
        self.assertIsNotNone(changed_file(metadata).limitation)
        file = changed_file({**metadata, "patch": "@@ -1,0 +2,2 @@\n+first"})
        self.assertIsNotNone(file.limitation)
        self.assertEqual(file.added, {})

    def test_rejects_traversal(self):
        with self.assertRaises(ValueError):
            changed_file({"filename": "src/../outside.py", "status": "modified"})

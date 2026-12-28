import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from utils.safe_paths import (
    safe_archive_member,
    safe_child,
    safe_join,
    safe_zip_basename,
)


class SafePathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        (self.base / "dir").mkdir()
        (self.base / "dir" / "file.pdf").write_text("x")

    def tearDown(self):
        self.tmp.cleanup()

    def test_safe_join_allows_nested_relative_path(self):
        target = safe_join(self.base, "dir", "file.pdf", must_exist=True)
        self.assertEqual(target, (self.base / "dir" / "file.pdf").resolve())

    def test_safe_join_rejects_parent_traversal(self):
        for value in ("../x", "dir/../../x", "..\\x", "/etc/passwd", "C:\\x", "a\x00b"):
            with self.subTest(value=value):
                with self.assertRaises(HTTPException):
                    safe_join(self.base, value)

    def test_safe_child_rejects_nested_name(self):
        for value in ("", ".", "..", "a/b", "a\\b", "a\x00b"):
            with self.subTest(value=value):
                with self.assertRaises(HTTPException):
                    safe_child(self.base, value)

    def test_safe_child_enforces_type(self):
        self.assertEqual(
            safe_child(self.base, "dir", want_dir=True).name,
            "dir",
        )
        with self.assertRaises(HTTPException):
            safe_child(self.base, "dir", want_file=True)

    def test_archive_member_rejects_traversal(self):
        for value in ("../x", "/etc/passwd", "a/../../x", "C:\\x", "a\x00b"):
            with self.subTest(value=value):
                with self.assertRaises(HTTPException):
                    safe_archive_member(value)

    def test_archive_member_accepts_nested(self):
        self.assertEqual(safe_archive_member("dir/sub/file.pdf"), "dir/sub/file.pdf")

    def test_zip_basename_is_safe(self):
        result = safe_zip_basename("班级 1/../../x")
        self.assertNotIn("/", result)
        self.assertNotIn("..", result)
        self.assertTrue(result)
        self.assertTrue(safe_zip_basename("").startswith("graded_"))


if __name__ == "__main__":
    unittest.main()

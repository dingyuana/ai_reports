import tempfile
import unittest
import zipfile
from pathlib import Path

from fastapi import HTTPException

from api_server import _extract_archive


class ArchiveSecurityTests(unittest.TestCase):
    def test_zip_slip_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "evil.zip"
            destination = root / "out"
            destination.mkdir()
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../escaped.txt", "x")

            with self.assertRaises(HTTPException):
                _extract_archive(str(archive), str(destination))

            self.assertFalse((root / "escaped.txt").exists())

    def test_safe_zip_extracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "safe.zip"
            destination = root / "out"
            destination.mkdir()
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("dir/file.txt", "ok")

            self.assertEqual(_extract_archive(str(archive), str(destination)), 1)
            self.assertEqual((destination / "dir" / "file.txt").read_text(), "ok")


if __name__ == "__main__":
    unittest.main()

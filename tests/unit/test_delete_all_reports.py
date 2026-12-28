import os
import tempfile
import unittest
from pathlib import Path

from api_server import delete_all_report_directories


class DeleteAllReportsTests(unittest.IsolatedAsyncioTestCase):
    async def test_deletes_directory_and_root_file_for_current_user(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous_cwd = os.getcwd()
            os.chdir(tmp)
            try:
                root = Path(tmp) / "student_reports" / "123"
                (root / "class-a").mkdir(parents=True)
                (root / "class-a" / "report.pdf").write_text("pdf")
                (root / "standalone.docx").write_text("doc")

                result = await delete_all_report_directories({"id": 123, "username": "test"})

                self.assertEqual(result["deleted"], 2)
                self.assertFalse((root / "class-a").exists())
                self.assertFalse((root / "standalone.docx").exists())
                self.assertTrue(root.is_dir())
            finally:
                os.chdir(previous_cwd)

    async def test_missing_user_directory_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous_cwd = os.getcwd()
            os.chdir(tmp)
            try:
                result = await delete_all_report_directories({"id": 999, "username": "test"})
                self.assertEqual(result["deleted"], 0)
            finally:
                os.chdir(previous_cwd)


if __name__ == "__main__":
    unittest.main()

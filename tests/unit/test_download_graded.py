import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, Request

from api_server import download_graded_directory


def make_request():
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/download-graded",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("127.0.0.1", 1234),
            "scheme": "http",
        }
    )


class DownloadGradedTests(unittest.IsolatedAsyncioTestCase):
    async def test_download_returns_archive_and_logs_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous_cwd = os.getcwd()
            os.chdir(tmp)
            try:
                report_dir = Path("graded_reports/123/class-a")
                report_dir.mkdir(parents=True)
                (report_dir / "report.pdf").write_bytes(b"report")

                with patch("api_server.log_manager.log_file_download") as log_download:
                    response = await download_graded_directory(
                        make_request(),
                        "class-a",
                        {"id": 123, "username": "test"},
                    )

                self.assertTrue(Path(response.path).is_file())
                with zipfile.ZipFile(response.path) as archive:
                    self.assertEqual(archive.namelist(), ["report.pdf"])
                    self.assertEqual(archive.read("report.pdf"), b"report")
                self.assertEqual(log_download.call_count, 1)
                self.assertEqual(response.filename, "class-a_graded.zip")
            finally:
                os.chdir(previous_cwd)

    async def test_directory_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous_cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(HTTPException):
                    await download_graded_directory(
                        make_request(),
                        "../outside",
                        {"id": 123, "username": "test"},
                    )
            finally:
                os.chdir(previous_cwd)


if __name__ == "__main__":
    unittest.main()

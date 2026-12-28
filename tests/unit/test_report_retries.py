import csv
import contextlib
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import Request

import api_server


def make_request():
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/annotate",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("127.0.0.1", 1234),
            "scheme": "http",
        }
    )


class ReportRetriesTests(unittest.IsolatedAsyncioTestCase):
    def test_only_failed_or_ai_failed_reports_are_retryable(self):
        self.assertTrue(api_server.is_retryable_report_result({"status": "未知"}))
        self.assertTrue(
            api_server.is_retryable_report_result(
                {"status": "合格", "ai_failed": True}
            )
        )
        self.assertTrue(api_server.is_retryable_report_result({"status": "rate_limited"}))
        self.assertFalse(
            api_server.is_retryable_report_result({"status": "不合格", "ai_failed": False})
        )
        self.assertFalse(
            api_server.is_retryable_report_result({"status": "合格", "ai_failed": False})
        )

    async def test_batch_retries_errors_after_initial_pass_up_to_three_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_root = root / "student_reports" / "7" / "class-a"
            report_root.mkdir(parents=True)
            files = []
            for filename in (
                "good.pdf",
                "transient.pdf",
                "persistent.pdf",
                "unqualified.pdf",
            ):
                path = report_root / filename
                path.write_bytes(b"report")
                files.append((filename, str(path)))

            output_root = root / "output" / "7" / "class-a"
            output_root.mkdir(parents=True)
            score_csv = output_root / "合格报告分数.csv"
            with score_csv.open("w", newline="", encoding="utf-8-sig") as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=["学号", "姓名", "分数"])
                writer.writeheader()
                writer.writerow({"学号": "old", "姓名": "旧记录", "分数": 80})

            attempts = {}
            attempts_lock = threading.Lock()

            def process_file(filename, file_path, *_args):
                with attempts_lock:
                    attempts[filename] = attempts.get(filename, 0) + 1
                    attempt = attempts[filename]

                if filename == "good.pdf":
                    status = "合格"
                elif filename == "unqualified.pdf":
                    status = "不合格"
                elif filename == "transient.pdf" and attempt > 1:
                    status = "合格"
                elif filename == "persistent.pdf":
                    status = "未知"
                else:
                    status = "未知"

                return {
                    "filename": filename,
                    "type": "PDF",
                    "content": "",
                    "status": status,
                    "score": 90 if status == "合格" else 0,
                    "comments": "评估过程中出错" if status == "未知" else "完成",
                    "size": 6,
                    "ai_failed": False,
                    "score_recorded": True,
                }

            async def no_wait(_delay):
                return None

            with contextlib.chdir(root):
                with (
                    patch.object(api_server, "GRADED_DIR", str(root / "graded")),
                    patch.object(api_server, "OUTPUT_DIR", str(root / "output")),
                    patch.object(api_server, "scan_report_files", return_value=files),
                    patch.object(
                        api_server, "process_single_file", side_effect=process_file
                    ),
                    patch.object(api_server.log_manager, "log_grading_start"),
                    patch.object(api_server.asyncio, "sleep", side_effect=no_wait),
                ):
                    result = await api_server.annotate_report(
                        make_request(),
                        api_server.AnnotateScanModel(
                            directory="class-a",
                            add_markings=False,
                            ai_review=True,
                            auto_grading=True,
                        ),
                        {"id": 7, "username": "tester"},
                    )

            self.assertEqual(attempts, {
                "good.pdf": 1,
                "transient.pdf": 2,
                "persistent.pdf": 4,
                "unqualified.pdf": 1,
            })
            self.assertEqual(len(result["documents"]), 4)
            self.assertEqual(result["failed_count"], 2)
            self.assertEqual(result["progress"]["completed"], 4)
            self.assertEqual(result["progress"]["pending"], 0)
            persistent = next(
                doc for doc in result["documents"] if doc["filename"] == "persistent.pdf"
            )
            self.assertEqual(persistent["retry_attempts"], 3)

            with score_csv.open(newline="", encoding="utf-8-sig") as csvfile:
                score_rows = list(csv.DictReader(csvfile))
            self.assertEqual(len(score_rows), 5)
            self.assertEqual(score_rows[0]["学号"], "old")


if __name__ == "__main__":
    unittest.main()

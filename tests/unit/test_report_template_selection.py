import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import Request

import api_server


class ReportTemplateSelectionTests(unittest.IsolatedAsyncioTestCase):
    def test_builtin_templates_are_loaded_from_prompt_markdown(self):
        self.assertEqual(
            set(api_server.REPORT_TEMPLATES),
            set(api_server.REPORT_TEMPLATE_HEADINGS),
        )
        self.assertIn("需求分析书", api_server.REPORT_TEMPLATES["requirements_analysis"])
        self.assertIn("系统测试报告", api_server.REPORT_TEMPLATES["system_test_report"])

    async def test_criteria_list_exposes_unsaved_builtin_templates(self):
        with patch.object(api_server.config_manager, "get_all_criteria", return_value=[]):
            result = await api_server.get_criteria_list({"id": 9})

        self.assertEqual(result["data"], [])
        self.assertEqual(
            {template["report_type"] for template in result["templates"]},
            set(api_server.REPORT_TEMPLATES),
        )

    async def test_saved_builtin_template_is_not_duplicated_in_template_options(self):
        saved_template = {
            "id": 123,
            "name": "内置模板 - 技术白皮书",
            "criteria": api_server.REPORT_TEMPLATES["technical_whitepaper"],
            "is_active": True,
        }
        with patch.object(
            api_server.config_manager, "get_all_criteria", return_value=[saved_template]
        ):
            result = await api_server.get_criteria_list({"id": 9})

        self.assertEqual(result["data"][0]["report_type"], "technical_whitepaper")
        self.assertNotIn(
            "technical_whitepaper",
            {template["report_type"] for template in result["templates"]},
        )

    async def test_activating_builtin_template_saves_and_activates_it(self):
        with (
            patch.object(api_server.config_manager, "get_all_criteria", return_value=[]),
            patch.object(
                api_server.config_manager, "create_criteria", return_value=123
            ) as create_criteria,
            patch.object(
                api_server.config_manager, "set_active_criteria", return_value=True
            ) as set_active,
        ):
            result = await api_server.activate_builtin_criteria(
                "technical_whitepaper", {"id": 9, "username": "tester"}
            )

        self.assertEqual(result["message"], "已激活批阅模板：技术白皮书")
        self.assertEqual(
            create_criteria.call_args.kwargs["criteria"],
            api_server.REPORT_TEMPLATES["technical_whitepaper"],
        )
        set_active.assert_called_once_with(9, 123)

    async def test_preview_applies_manually_selected_template_to_whole_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_dir = root / "student_reports" / "9" / "batch"
            report_dir.mkdir(parents=True)
            files = [
                ("requirements.pdf", str(report_dir / "requirements.pdf")),
                ("manual.pdf", str(report_dir / "manual.pdf")),
                ("unknown.pdf", str(report_dir / "unknown.pdf")),
                ("notes.txt", str(report_dir / "notes.txt")),
            ]

            preview_store = {}
            with contextlib.chdir(root):
                with (
                    patch.object(api_server, "scan_report_files", return_value=files),
                    patch.object(api_server, "invoke_ark_model") as generate_template,
                    patch.object(api_server, "grading_previews", preview_store),
                ):
                    result = await api_server.preview_annotate_report(
                        api_server.AnnotatePreviewModel(
                            directory="batch",
                            report_type="technical_whitepaper",
                        ),
                        {"id": 9, "username": "tester"},
                    )

            previews = {
                document["filename"]: document for document in result["documents"]
            }
            for filename in ("requirements.pdf", "manual.pdf", "unknown.pdf"):
                self.assertEqual(
                    previews[filename]["report_type"], "technical_whitepaper"
                )
                self.assertEqual(
                    previews[filename]["criteria"],
                    api_server.REPORT_TEMPLATES["technical_whitepaper"],
                )
                self.assertEqual(previews[filename]["template_source"], "builtin")
            self.assertEqual(previews["notes.txt"]["template_source"], "unsupported")
            generate_template.assert_not_called()
            self.assertIn(result["preview_token"], preview_store)

    async def test_preview_uses_current_custom_standard_for_whole_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_dir = root / "student_reports" / "9" / "batch"
            report_dir.mkdir(parents=True)
            files = [
                ("first.pdf", str(report_dir / "first.pdf")),
                ("second.docx", str(report_dir / "second.docx")),
            ]
            preview_store = {}
            with contextlib.chdir(root):
                with (
                    patch.object(api_server, "scan_report_files", return_value=files),
                    patch.object(
                        api_server.config_manager,
                        "get_criteria_with_score_range",
                        return_value="当前用户标准",
                    ),
                    patch.object(api_server, "grading_previews", preview_store),
                ):
                    result = await api_server.preview_annotate_report(
                        api_server.AnnotatePreviewModel(
                            directory="batch",
                            report_type="custom_active",
                        ),
                        {"id": 9, "username": "tester"},
                    )

            self.assertEqual(
                [document["criteria"] for document in result["documents"]],
                ["当前用户标准", "当前用户标准"],
            )

    async def test_grading_requires_confirmed_preview_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "student_reports" / "9" / "batch").mkdir(parents=True)
            request = Request(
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
            with contextlib.chdir(root):
                with self.assertRaises(api_server.HTTPException) as error:
                    await api_server.annotate_report(
                        request,
                        api_server.AnnotateScanModel(
                            directory="batch",
                            add_markings=False,
                            ai_review=True,
                            auto_grading=True,
                        ),
                        {"id": 9, "username": "tester"},
                    )

            self.assertEqual(error.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()

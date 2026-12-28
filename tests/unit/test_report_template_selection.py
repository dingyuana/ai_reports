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

    def test_report_type_detection_prefers_specific_types(self):
        examples = {
            ("学生每日Prompt-AI.pdf", "AI回答考核"): "prompt_ai_daily",
            ("项目文档.pdf", "大学系统测试报告"): "system_test_report",
            ("技术白皮书.pdf", "技术方案"): "technical_whitepaper",
            ("需求分析书.pdf", "项目需求"): "requirements_analysis",
            ("报告.pdf", "内蒙古民族大学实验报告"): "nmg_experiment_report",
            ("实验报告.pdf", "实验目的、实验步骤和结果"): "experiment_report",
            ("说明.pdf", "没有明确类型"): None,
        }
        for (filename, content), expected in examples.items():
            with self.subTest(filename=filename):
                self.assertEqual(
                    api_server.detect_report_type(filename, content), expected
                )

    async def test_preview_matches_builtin_and_generates_unknown_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_dir = root / "student_reports" / "9" / "batch"
            report_dir.mkdir(parents=True)
            files = [
                ("requirements.pdf", str(report_dir / "requirements.pdf")),
                ("manual.pdf", str(report_dir / "manual.pdf")),
                ("custom.pdf", str(report_dir / "custom.pdf")),
                ("unknown.pdf", str(report_dir / "unknown.pdf")),
            ]
            contents = {
                "requirements.pdf": "需求分析书：项目目标、功能需求和验收标准。",
                "manual.pdf": "普通文档内容，由用户手动选择模板。",
                "custom.pdf": "当前用户自定义标准的手动覆盖。",
                "unknown.pdf": "某种新的项目交付文档，尚无对应类型。",
            }
            generated = "# 新类型评分标准\n" + "评分维度及可执行评分细则。" * 20

            async def extract_content(_extractor, filename, _path):
                return contents[filename]

            async def generate_template(*_args, **_kwargs):
                return generated

            preview_store = {}
            with contextlib.chdir(root):
                with (
                    patch.object(api_server, "scan_report_files", return_value=files),
                    patch.object(
                        api_server, "run_in_threadpool", new=extract_content
                    ),
                    patch.object(
                        api_server, "invoke_ark_model", new=generate_template
                    ),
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
                            report_type_overrides={
                                "manual.pdf": "technical_whitepaper",
                                "custom.pdf": "custom_active",
                            },
                        ),
                        {"id": 9, "username": "tester"},
                    )

            previews = {
                document["filename"]: document for document in result["documents"]
            }
            self.assertEqual(
                previews["requirements.pdf"]["report_type"],
                "requirements_analysis",
            )
            self.assertEqual(
                previews["manual.pdf"]["report_type"],
                "technical_whitepaper",
            )
            self.assertEqual(previews["custom.pdf"]["template_source"], "custom")
            self.assertEqual(previews["custom.pdf"]["criteria"], "当前用户标准")
            self.assertEqual(previews["unknown.pdf"]["template_source"], "generated")
            self.assertEqual(previews["unknown.pdf"]["criteria"], generated)
            self.assertIn(result["preview_token"], preview_store)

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

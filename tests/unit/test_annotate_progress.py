import unittest

from api_server import grading_progress, grading_tasks_lock, get_annotate_progress


class AnnotateProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_counts_for_current_user_and_directory(self):
        task_key = "123:class-a"
        with grading_tasks_lock:
            grading_progress[task_key] = {
                "total": 8,
                "completed": 3,
                "status": "running",
            }
        try:
            progress = await get_annotate_progress(
                directory="class-a",
                current_user={"id": 123},
            )

            self.assertEqual(progress, {
                "total": 8,
                "completed": 3,
                "pending": 5,
                "status": "running",
            })
        finally:
            with grading_tasks_lock:
                grading_progress.pop(task_key, None)

    async def test_does_not_expose_another_users_progress(self):
        progress = await get_annotate_progress(
            directory="class-a",
            current_user={"id": 456},
        )

        self.assertEqual(progress, {
            "total": 0,
            "completed": 0,
            "pending": 0,
            "status": "idle",
        })


if __name__ == "__main__":
    unittest.main()

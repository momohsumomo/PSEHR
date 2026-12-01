# -*- coding: utf-8 -*-
"""Mediedu lesson shape, public view, and edit protection."""

import tempfile
import unittest
from pathlib import Path

from src.mediedu.convert import lessons_ready, verify_sources
from src.mediedu.schema import audit_lesson, to_public
from src.mediedu.seed_lessons import build_lessons
from src.mediedu.store import MedieduStore


class MedieduLessonTest(unittest.TestCase):
    def test_three_reviewed_lessons_pass_audit(self) -> None:
        lessons = build_lessons()
        self.assertEqual(len(lessons), 3)
        for lesson in lessons:
            self.assertEqual(audit_lesson(lesson), [])
            public = to_public(lesson)
            self.assertNotIn("imagePrompt", public["comic"]["panels"][0])
            self.assertIn("\u672c\u5167\u5bb9\u662f\u9580\u8a3a\u885b\u6559\u901a\u5247", public["disclaimer"])
            self.assertTrue(public["questions"][0]["options"][1]["correct"])

    def test_public_hides_unpublished_and_keeps_edits(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            store = MedieduStore(Path(folder) / "shadow.db")
            store.initialize()
            added = store.seed_missing(lessons_ready())
            self.assertEqual(added, 3)
            self.assertEqual(store.seed_missing(lessons_ready()), 0)

            draft = store.get("flare-stop-skincare")
            assert draft is not None
            draft["isPublished"] = False
            draft["title"] = "\u91ab\u5e2b\u6539\u904e\u7684\u6a19\u984c"
            store.upsert(draft, overwrite=True)
            self.assertEqual(store.seed_missing(lessons_ready()), 0)
            kept = store.get("flare-stop-skincare")
            assert kept is not None
            self.assertEqual(kept["title"], "\u91ab\u5e2b\u6539\u904e\u7684\u6a19\u984c")
            self.assertIsNone(store.get_public("flare-stop-skincare"))
            ids = [item["id"] for item in store.list_public()]
            self.assertNotIn("flare-stop-skincare", ids)
            self.assertEqual(len(ids), 2)

    def test_update_rejects_chinese_in_image_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            store = MedieduStore(Path(folder) / "shadow.db")
            store.initialize()
            store.seed_missing(lessons_ready())
            lesson = store.get("short-steroid-course")
            assert lesson is not None
            lesson["comic"]["panels"][0]["imagePrompt"] = "\u52a0\u4e0a\u4e2d\u6587"
            with self.assertRaises(Exception):
                store.upsert(lesson, overwrite=True)

    def test_verify_sources_checks_topic_without_returning_body(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            samples = (
                ("posts/0212-2023-12-13-\u4fdd\u990a\u7522\u54c1", "\u81c9\u4e0a\u4fdd\u990a\u7522\u54c1\u5148\u505c"),
                (
                    "posts/0126-2024-11-16-\u64e6\u50b7\u7684\u50b7\u53e3\u5fc5\u5b9a\u8981\u6bcf\u5929\u512a\u7898\u6d88\u6bd2\u4e0a\u85e5\u818f\u55ce\uff1f",
                    "\u512a\u7898\u4e0d\u5fc5\u5929\u5929",
                ),
                (
                    "posts/0318-2023-03-25--\u81ea\u4ee5\u70ba\u7fa9\u7684\u985e\u56fa\u9187\u62d2\u7d55\u5f80\u4f86\u6236",
                    "\u985e\u56fa\u9187\u526f\u4f5c\u7528\u4f86\u81ea\u9577\u671f",
                ),
            )
            for folder_name, body in samples:
                path = root / folder_name
                path.mkdir(parents=True)
                (path / "post.md").write_text(body, encoding="utf-8")
            self.assertEqual(verify_sources(root), [])
            (root / samples[0][0] / "post.md").write_text("unrelated", encoding="utf-8")
            problems = verify_sources(root)
            self.assertEqual(len(problems), 1)
            self.assertNotIn("unrelated", problems[0])

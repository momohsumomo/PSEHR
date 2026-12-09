import os
import tempfile
import unittest
from pathlib import Path

os.environ["STUDIO_DB"] = str(Path(tempfile.gettempdir()) / "mediedu-studio-test.db")

from app.gate import review
from app.script import build_script


class GateTest(unittest.TestCase):
    def test_blocks_a_guarantee_until_the_word_is_gone(self) -> None:
        result = review("這個偏方保證根治，而且完全無副作用。")
        self.assertEqual(result["lamp"], "red")
        self.assertNotIn("保證", result["revised"])
        self.assertNotIn("根治", result["revised"])
        self.assertNotIn("完全無副作用", result["revised"])
        self.assertIn("就醫", result["disclaimer"])

    def test_script_keeps_chinese_out_of_the_scene(self) -> None:
        script = build_script("乾淨的淺擦傷", "不必每天消毒。乾了就少去翻它。", "quiz", "\u6234\u5713\u6846\u773c\u93e1\u3001\u7a7f\u767d\u888d\u7684\u89aa\u5207\u91ab\u5e2b")
        self.assertEqual(len(script["panels"]), 4)
        self.assertEqual(len(script["questions"]), 2)
        for panel in script["panels"]:
            self.assertIn("no text", panel["scene"])
            self.assertLessEqual(len(panel["bubble"]), 25)
            self.assertNotRegex(panel["scene"], r"[\u4e00-\u9fff]")


if __name__ == "__main__":
    unittest.main()

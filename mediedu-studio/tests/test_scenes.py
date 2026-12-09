import unittest

from app.scenes import SCENES, render


class SceneTest(unittest.TestCase):
    def test_each_step_is_a_different_picture_without_words(self) -> None:
        keys = (
            "look-scrape",
            "wet-cloth",
            "iodine-aside",
            "nail-quiet",
            "part-hair",
            "wash-face",
            "face-not-shoe",
            "zoster-band",
            "thick-sole",
            "cream-on-nail",
            "tablet-nail",
        )
        pictures = [render("scene:" + key) for key in keys]
        self.assertEqual(len(pictures), len(set(pictures)))
        for key in SCENES:
            picture = render("scene:" + key)
            self.assertNotIn("<text", picture.lower())
            self.assertNotIn("<script", picture.lower())
            self.assertTrue(picture.startswith("<svg"))
        self.assertIn("#D5CCE8", pictures[1])
        self.assertIn("#8C5A2A", pictures[2])
        self.assertNotEqual(render("scene:part-hair"), render("scene:cream-on-hair"))
        self.assertNotEqual(render("scene:nail-picking"), render("scene:look-scrape"))


if __name__ == "__main__":
    unittest.main()

import os
import unittest

os.environ.pop("GOOGLE_CLIENT_ID", None)
os.environ["ALLOWED_GOOGLE_EMAILS"] = "wmhsu82@gmail.com, ry820117@gmail.com, hsu.minglong55@gmail.com"

from app.google_auth import allowed, allowed_emails, enabled


class GoogleAllowTest(unittest.TestCase):
    def test_only_the_three_mailboxes(self) -> None:
        self.assertFalse(enabled())
        self.assertEqual(
            allowed_emails(),
            {"wmhsu82@gmail.com", "ry820117@gmail.com", "hsu.minglong55@gmail.com"},
        )
        self.assertTrue(allowed("Hsu.Minglong55@gmail.com"))
        self.assertFalse(allowed("someone@example.com"))


if __name__ == "__main__":
    unittest.main()

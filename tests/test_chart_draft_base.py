import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.api.routers import clinic_settings as route
from src.infrastructure.sqlite_shadow_store import SqliteShadowStore


class ChartDraftBaseTest(unittest.TestCase):
    def test_draft_keeps_the_chart_it_was_edited_from(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = SqliteShadowStore(Path(tmp) / "t.db")
            store.initialize()
            with mock.patch.object(route, "get_shadow_store", return_value=store):
                route.put_chart_draft("enc-1", {"draft": {"cc": "x", "dx": [], "rx": [{"nhiCode": "A"}], "base": "sig-0"}})
                kept = route.get_chart_draft("enc-1")["draft"]
                route.put_chart_draft("enc-2", {"draft": {"cc": "y", "dx": [], "rx": []}})
                old = route.get_chart_draft("enc-2")["draft"]
                route.put_chart_draft("enc-1", {"draft": None})
                cleared = route.get_chart_draft("enc-1")["draft"]
        self.assertEqual(kept["base"], "sig-0")
        self.assertNotIn("base", old)
        self.assertIsNone(cleared)


if __name__ == "__main__":
    unittest.main()

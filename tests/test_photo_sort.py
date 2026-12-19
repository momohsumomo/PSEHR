# -*- coding: utf-8 -*-
"""Photo import matches the chosen day's register list."""

import tempfile
import unittest
from pathlib import Path

from src.core.photo_sort import _is_info_sheet, _parse, _patients
from src.infrastructure.sqlite_shadow_store import SqliteShadowStore


class PhotoSortDayListTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = SqliteShadowStore(Path(tempfile.mkdtemp()) / "t.db")
        self.store.initialize()
        with self.store._connect() as conn:
            conn.execute(
                """
                INSERT INTO patient_index (resource_id, family_name, given_name, id_no, medical_no)
                VALUES ('p-today', 'A', 'One', 'A123456789', '000111'),
                       ('p-other', 'B', 'Two', 'B123456789', '000222'),
                       ('p-cancel', 'C', 'Three', 'C123456789', '000333')
                """
            )
            conn.execute(
                """
                INSERT INTO encounter_index
                    (resource_id, patient_id, encounter_date, queue_number, queue_status, fhir_status)
                VALUES
                    ('e-today', 'p-today', '2026-12-19', 1, 'finished', 'finished'),
                    ('e-other', 'p-other', '2026-12-18', 1, 'finished', 'finished'),
                    ('e-cancel', 'p-cancel', '2026-12-19', 2, 'cancelled', 'cancelled')
                """
            )

    def tearDown(self) -> None:
        held = getattr(self.store._local, "conn", None)
        if held is not None:
            held.close()
            self.store._local.conn = None

    def test_only_chosen_day_and_not_cancelled(self) -> None:
        rows = _patients(self.store, "2026-12-19")
        charts = sorted(row["chart"] for row in rows)
        self.assertEqual(charts, ["000111"])

    def test_short_date_stamp_is_not_an_info_sheet(self) -> None:
        text = '\n"20261219"'
        chart, id_no, _name = _parse(text)
        self.assertEqual(chart, "026121")
        self.assertFalse(_is_info_sheet(chart, id_no, text))

    def test_long_sheet_text_is_an_info_sheet(self) -> None:
        text = "x" * 219
        self.assertTrue(_is_info_sheet("000111", None, text))


if __name__ == "__main__":
    unittest.main()

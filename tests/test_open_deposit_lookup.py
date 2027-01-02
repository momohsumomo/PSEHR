"""The refund dialog looks up one person. It must not walk every stored visit."""

import contextlib
import json
import sqlite3
import unittest
from datetime import date

from src.claims.deposit_refund import list_open_deposits
from src.core.encounter_extensions import attach_reg_extension


class _Store:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.sql = []
        self.conn.executescript(
            """
            CREATE TABLE patient_index (resource_id TEXT PRIMARY KEY, family_name TEXT, given_name TEXT,
                medical_no TEXT, id_no TEXT);
            CREATE TABLE encounter_index (resource_id TEXT PRIMARY KEY, patient_id TEXT, encounter_date TEXT,
                queue_number INTEGER, queue_status TEXT, fee_deposit INTEGER);
            CREATE INDEX idx_encounter_patient ON encounter_index(patient_id);
            CREATE TABLE resource_cache (resource_type TEXT, resource_id TEXT, payload_json TEXT, updated_at TEXT,
                PRIMARY KEY (resource_type, resource_id));
            CREATE INDEX idx_resource_cache_type_updated ON resource_cache(resource_type, updated_at);
            """
        )
        self.conn.set_trace_callback(self.sql.append)
        self.settings = {}

    def get_json_setting(self, key, default=None):
        return self.settings.get(key, default)

    @contextlib.contextmanager
    def _connect(self):
        yield self.conn

    def person(self, pid, id_no):
        self.conn.execute("INSERT INTO patient_index VALUES (?, 'A', 'B', '000001', ?)", (pid, id_no))

    def visit(self, eid, pid, day, *, deposit=500, status="finished", **reg):
        payload = attach_reg_extension({"resourceType": "Encounter", "id": eid}, {"deposit": str(deposit), **reg})
        self.conn.execute("INSERT INTO encounter_index VALUES (?, ?, ?, 1, ?, ?)", (eid, pid, day, status, deposit))
        self.conn.execute("INSERT INTO resource_cache VALUES ('Encounter', ?, ?, '')", (eid, json.dumps(payload)))


class OpenDepositLookupTest(unittest.TestCase):
    def setUp(self):
        self.store = _Store()
        self.store.person("p1", "A223456781")
        self.store.person("p2", "B223456780")
        self.store.visit("earlier", "p1", "2026-12-26", icException="deposit")
        self.store.visit("card", "p1", "2026-12-20", icException="ic", treatSeq="0007")
        self.store.visit("dropped", "p1", "2026-12-21", status="cancelled", icException="deposit")
        self.store.visit("other", "p2", "2026-12-26", icException="deposit")

    def test_an_earlier_day_is_found_without_changing_the_date(self):
        rows = list_open_deposits(self.store, "a223456781", date(2027, 1, 2))
        self.assertEqual([r["encounterId"] for r in rows], ["earlier"])
        self.assertEqual(rows[0]["amount"], 500)

    def test_last_month_closes_once_its_claim_file_is_made(self):
        self.store.visit("new", "p1", "2027-01-01", icException="deposit")
        self.store.settings["claims_export_log:2026-12"] = {"filed": [], "history": [{"kind": "songhe"}]}
        rows = list_open_deposits(self.store, "A223456781", date(2027, 1, 2))
        self.assertEqual([r["encounterId"] for r in rows], ["new"])

    def test_two_months_back_is_never_searched(self):
        self.store.visit("old", "p1", "2026-11-30", icException="deposit")
        rows = list_open_deposits(self.store, "A223456781", date(2027, 1, 2))
        self.assertEqual([r["encounterId"] for r in rows], ["earlier"])

    def test_lookup_starts_from_the_person(self):
        self.store.sql.clear()
        list_open_deposits(self.store, "A223456781", date(2027, 1, 2))
        query = next(s for s in self.store.sql if "fee_deposit > 0" in s)
        plan = [row[3] for row in self.store.conn.execute("EXPLAIN QUERY PLAN " + query)]
        self.assertRegex(plan[0], r"\bpi\b|patient_index")
        self.assertTrue(any("resource_type=? AND resource_id=?" in step for step in plan), plan)


if __name__ == "__main__":
    unittest.main()

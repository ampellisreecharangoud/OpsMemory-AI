import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api import index


class PublicApiTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.connection.__enter__.return_value = self.connection
        self.cursor = MagicMock()
        self.connection.cursor.return_value.__enter__.return_value = self.cursor

    def test_vercel_rewrite_and_direct_routes_are_recognized(self):
        request = object.__new__(index.handler)
        request.path = "/api/index.py?route=records"
        self.assertEqual(request._route(), "records")
        request.path = "/api/analyse"
        self.assertEqual(request._route(), "analyse")

    def test_analysis_is_limited_to_sample_incidents_and_offline_matching(self):
        with self.assertRaises(index.InputError):
            index.analyse("production outage; token=secret")

        self.cursor.fetchall.return_value = []
        with patch.object(index, "open_connection", return_value=self.connection):
            result = index.analyse(index.SAMPLE_INCIDENTS[0])

        self.assertEqual(result["records"][0]["incident"], index.SAMPLE_INCIDENTS[0])
        self.assertEqual(result["records"][0]["evidence"], [])
        self.assertIn("No similar local record", result["records"][0]["advice"])
        insert = next(call for call in self.cursor.execute.call_args_list if "INSERT INTO" in call.args[0])
        self.assertIn("::jsonb", insert.args[0])

    def test_offline_matching_uses_only_prior_resolved_samples(self):
        prior = {
            "id": "INC-ABC123",
            "incident": index.SAMPLE_INCIDENTS[0],
            "record": f"Synthetic INC-ABC123. {index.SAMPLE_CAUSE} {index.SAMPLE_FIX}",
        }
        self.assertEqual(
            index.offline_match(index.SAMPLE_INCIDENTS[1], [prior]),
            [prior["record"]],
        )
        self.assertEqual(index.offline_match("Synthetic unrelated image issue.", [prior]), [])

    def test_outcome_requires_sampled_cause_fix_and_confirmation(self):
        invalid = {
            "ticket": "INC-ABC123", "cause": "real incident details", "fix": index.SAMPLE_FIX,
            "outcome": "resolved", "confirm": True,
        }
        with self.assertRaises(index.InputError):
            index.save_outcome(invalid)

    def test_outcome_updates_an_open_synthetic_ticket_once(self):
        created = index.ticket_from_row((
            "INC-ABC123", index.datetime.now(index.timezone.utc), index.SAMPLE_INCIDENTS[0],
            [], "No similar local record.", None, None,
        ))
        self.cursor.fetchall.return_value = [(
            created["id"], index.datetime.now(index.timezone.utc), created["incident"],
            [], created["advice"], None, None,
        )]
        self.cursor.fetchone.return_value = ("INC-ABC123",)
        payload = {
            "ticket": "INC-ABC123", "cause": index.SAMPLE_CAUSE, "fix": index.SAMPLE_FIX,
            "outcome": "resolved", "confirm": True,
        }
        with patch.object(index, "open_connection", return_value=self.connection):
            result = index.save_outcome(payload)

        self.assertEqual(result["records"][0]["outcome"], "resolved")
        self.assertIn("UPDATE opsmemory_demo_incidents", self.cursor.execute.call_args.args[0])


if __name__ == "__main__":
    unittest.main()

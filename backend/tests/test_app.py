import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_PUBLISHABLE_KEY", "test-publishable-key")
os.environ.setdefault("LOCAL_EPHEMERAL", "1")

import app as backend


class ApiValidationTests(unittest.TestCase):
    def setUp(self):
        backend.app.config.update(TESTING=True)
        self.client = backend.app.test_client()

    def test_events_reject_invalid_pagination(self):
        response = self.client.get("/api/events?limit=0")
        self.assertEqual(response.status_code, 400)
        self.assertIn("limit", response.get_json()["error"])

    def test_event_detail_rejects_invalid_uuid(self):
        response = self.client.get("/api/events/not-a-uuid")
        self.assertEqual(response.status_code, 400)

    def test_registration_rejects_invalid_ids(self):
        response = self.client.post("/api/registrations", json={"event_id": "bad", "user_id": "bad"})
        self.assertEqual(response.status_code, 400)

    def test_preflight_allows_mutation_methods(self):
        response = self.client.options("/api/events")
        self.assertIn(response.status_code, (200, 204))
        self.assertIn("POST", response.headers["Access-Control-Allow-Methods"])


if __name__ == "__main__":
    unittest.main()

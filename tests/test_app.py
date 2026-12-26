"""Unit, integration, and end-to-end tests for Disaster Relief Resource Finder."""

import unittest

from app import create_app, seed_sample_data
from models import Resource, db


class DisasterReliefTestCase(unittest.TestCase):
    """Test suite aligned with the project's Testing & Validation plan."""

    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            }
        )
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    # 1. Unit Testing — Model validation & defaults
    def test_resource_model_defaults(self):
        item = Resource(
            name="Test Water Camp",
            type="Water",
            location="Indiranagar, Bengaluru",
            description="Clean drinking water tankers available.",
            contact_info="+91 90000 11111",
        )
        db.session.add(item)
        db.session.commit()

        saved = db.session.get(Resource, item.id)
        self.assertIsNotNone(saved)
        self.assertEqual(saved.status, "Available")
        self.assertEqual(saved.verifications, 0)
        self.assertIsNotNone(saved.created_at)
        self.assertEqual(saved.to_dict()["name"], "Test Water Camp")

    # 2. Seed helper idempotency
    def test_seed_sample_data_runs_once(self):
        inserted_first = seed_sample_data()
        inserted_second = seed_sample_data()
        self.assertGreater(inserted_first, 0)
        self.assertEqual(inserted_second, 0)

    # 3. Integration & Template Rendering
    def test_home_page_renders_categories_and_stats(self):
        seed_sample_data()
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        for category in ("Food", "Water", "Shelter", "Medical"):
            self.assertIn(category, body)
        self.assertIn("Active Relief Points", body)

    # 4. Route Logic — Search & category/status filters
    def test_search_filters_by_keyword_type_and_status(self):
        seed_sample_data()

        res_keyword = self.client.get("/search?q=NHCE")
        self.assertEqual(res_keyword.status_code, 200)
        self.assertIn("NHCE Relief Shelter", res_keyword.get_data(as_text=True))

        res_type = self.client.get("/search?type=Medical")
        self.assertEqual(res_type.status_code, 200)
        text = res_type.get_data(as_text=True)
        self.assertIn("Whitefield Mobile Medical Unit", text)
        self.assertNotIn("Marathahalli Community Kitchen", text)

        res_status = self.client.get("/search?status=Out+of+Stock")
        self.assertEqual(res_status.status_code, 200)
        self.assertIn("Koramangala Indoor Stadium Shelter", res_status.get_data(as_text=True))

    def test_no_results_fallback_state(self):
        seed_sample_data()
        response = self.client.get("/search?q=zzzznonexistentplace")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("No matching resources found", body)
        self.assertIn("Back to Home", body)

    # 5. End-to-End CRUD — Add, Verify, Update Status, Edit, Delete
    def test_full_crud_and_verification_flow(self):
        # Create
        add_resp = self.client.post(
            "/add",
            data={
                "name": "BTM Emergency Aid Tent",
                "type": "Medical",
                "location": "BTM Layout 2nd Stage, Bengaluru",
                "description": "Bandages, ORS, and basic checkups.",
                "contact_info": "+91 80 2222 3333",
                "status": "Available",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_resp.status_code, 200)
        self.assertIn("BTM Emergency Aid Tent", add_resp.get_data(as_text=True))

        item = Resource.query.filter_by(name="BTM Emergency Aid Tent").first()
        self.assertIsNotNone(item)

        # Verify
        verify_resp = self.client.post(
            f"/resource/{item.id}/verify",
            follow_redirects=True,
        )
        self.assertEqual(verify_resp.status_code, 200)
        db.session.refresh(item)
        self.assertEqual(item.verifications, 1)

        # Quick status update
        status_resp = self.client.post(
            f"/resource/{item.id}/status",
            data={"status": "Low Stock"},
            follow_redirects=True,
        )
        self.assertEqual(status_resp.status_code, 200)
        db.session.refresh(item)
        self.assertEqual(item.status, "Low Stock")

        # Edit
        edit_resp = self.client.post(
            f"/resource/{item.id}/edit",
            data={
                "name": "BTM Emergency Medical Hub",
                "type": "Medical",
                "location": "BTM Layout 2nd Stage, Bengaluru",
                "description": "Expanded capacity with 2 doctors on duty.",
                "contact_info": "+91 80 2222 4444",
                "status": "Available",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertIn("BTM Emergency Medical Hub", edit_resp.get_data(as_text=True))

        # Delete
        del_resp = self.client.post(
            f"/resource/{item.id}/delete",
            follow_redirects=True,
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertIsNone(db.session.get(Resource, item.id))

    # 6. Validation & Error Handling
    def test_add_resource_validation_rejects_empty_fields(self):
        response = self.client.post(
            "/add",
            data={"name": "", "type": "Invalid", "location": "", "description": "", "contact_info": ""},
        )
        self.assertEqual(response.status_code, 400)
        body = response.get_data(as_text=True)
        self.assertIn("Resource name is required.", body)
        self.assertIn("Please select a valid resource category.", body)

    def test_404_page_renders_gracefully(self):
        response = self.client.get("/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn("Page Not Found", response.get_data(as_text=True))

    def test_api_resources_endpoint(self):
        seed_sample_data()
        response = self.client.get("/api/resources?type=Food")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["count"], len(payload["resources"]))
        self.assertTrue(all(r["type"] == "Food" for r in payload["resources"]))


if __name__ == "__main__":
    unittest.main()

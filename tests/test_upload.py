"""Uploading a holdings CSV: a private, temporary database that never touches the sample data."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from portfolio_agent.database import PortfolioDatabase
from portfolio_api.app import create_app
from portfolio_api.service import PortfolioService

CSV = """symbol,company_name,asset_type,sector,quantity,price
AAA,Alpha Works,Stock,Technology,10,60
BBB,Beta Fuel,stock,energy,10,20
CCC,Gov Bond,Bond,,2,100
"""


class TestUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "sample.db"
        db = PortfolioDatabase(cls.db_path)
        db.initialize_database(reset=True)
        db.close()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def client(self, enabled=True):
        service = PortfolioService(db_path=self.db_path, use_llm=False, use_intent_classifier=False)
        self.addCleanup(service.close)
        app = create_app(service, uploads_enabled=enabled)
        self.addCleanup(app.state.uploads.close)
        return TestClient(app)

    def upload(self, client, text=CSV):
        response = client.post("/api/upload", json={"csv": text})
        self.assertEqual(response.status_code, 200, response.text)
        return {"X-Upload-Id": response.json()["upload_id"]}

    def test_exposure_is_computed_from_the_uploaded_holdings(self):
        client = self.client()
        headers = self.upload(client)
        body = client.post("/api/exposure", json={"portfolio_name": "Uploaded Portfolio"}, headers=headers).json()
        # values 600, 200 and 200 (bond): weights 60%, 20% and 20%, bond excluded, not renormalised
        self.assertEqual({e["sector"]: e["exposure_pct"] for e in body["exposures"]}, {"Technology": 60.0, "Energy": 20.0})
        self.assertEqual(body["verification"]["status"], "verified")

    def test_every_data_view_uses_the_upload_and_other_visitors_still_see_the_sample(self):
        client = self.client()
        headers = self.upload(client)
        self.assertEqual([p["portfolio_name"] for p in client.get("/api/portfolios", headers=headers).json()], ["Uploaded Portfolio"])
        self.assertEqual(len(client.get("/api/portfolios/1", headers=headers).json()["holdings"]), 3)
        self.assertEqual(len(client.get("/api/portfolios").json()), 13)
        answer = client.post("/api/ask", json={"question": "How many portfolios do we have in total?"}, headers=headers).json()
        self.assertEqual(list(answer["result"]["rows"][0].values()), [1])
        scenario = client.post("/api/scenario", json={"portfolio_name": "Uploaded Portfolio", "market_shock_pct": -10}, headers=headers).json()
        self.assertEqual((scenario["estimated_portfolio_impact_pct"], scenario["verification"]["status"]), (-8.0, "verified"))

    def test_removing_an_upload_and_using_an_unknown_id_are_reported(self):
        client = self.client()
        headers = self.upload(client)
        self.assertEqual(client.delete("/api/upload", headers=headers).status_code, 200)
        gone = client.get("/api/portfolios", headers=headers)
        self.assertEqual(gone.status_code, 404)
        self.assertIn("expired", gone.json()["detail"])

    def test_bad_files_are_rejected_with_the_line_at_fault(self):
        client = self.client()
        cases = {
            "symbol,quantity\nAAA,1\n": "Missing column",
            "symbol,asset_type,sector,quantity,price\n": "no holdings",
            "symbol,asset_type,sector,quantity,price\nAAA,Fund,Energy,1,1\n": "Line 2",
            "symbol,asset_type,sector,quantity,price\nAAA,Stock,Energy,-1,1\n": "Line 2",
            "symbol,asset_type,sector,quantity,price\nAAA,Stock,Energy,1,nan\n": "Line 2",
            "symbol,asset_type,sector,quantity,price\nAAA,Stock,Energy,1,1\naaa,Stock,Energy,1,1\n": "Line 3",
            "symbol,asset_type,sector,quantity,price\n" + "".join(f"S{i},Stock,Energy,1,1\n" for i in range(501)): "500",
        }
        for text, expected in cases.items():
            with self.subTest(expected=expected):
                response = client.post("/api/upload", json={"csv": text})
                self.assertEqual(response.status_code, 422)
                self.assertIn(expected, response.json()["detail"])

    def test_only_a_few_uploads_are_kept(self):
        client = self.client()
        first = self.upload(client)
        for _ in range(5):
            self.upload(client)
        self.assertEqual(client.get("/api/portfolios", headers=first).status_code, 404)

    def test_disabled_by_default(self):
        client = self.client(enabled=False)
        self.assertEqual(client.get("/api/upload").json(), {"enabled": False})
        self.assertEqual(client.post("/api/upload", json={"csv": CSV}).status_code, 403)


class TestFollowUpThroughTheApi(unittest.TestCase):
    def test_a_follow_up_is_answered_as_a_full_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = PortfolioDatabase(Path(tmp) / "f.db")
            db.initialize_database(reset=True)
            db.close()
            service = PortfolioService(db_path=Path(tmp) / "f.db", use_llm=False, use_intent_classifier=False)
            try:
                client = TestClient(create_app(service))
                body = client.post("/api/ask", json={"question": "and for the Harbor Income Fund?",
                                   "previous_question": "What are the sector exposures for the Summit Leaders Fund?"}).json()
                self.assertEqual(body["interpreted_question"], "What are the sector exposures for the Harbor Income Fund?")
                self.assertEqual(body["result"]["portfolio_name"], "Harbor Income Fund")
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()

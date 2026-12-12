import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from api import app


class WebTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = patch.object(app, "DB", Path(temp.name) / "test.db")
        db.start()
        self.addCleanup(db.stop)
        self.client = TestClient(app.app)
        self.data = dict(event="Trial", currency="INR", target="200", lag=14,
                         as_of="2026-11-29", unrelated="careers", verified="true")
        self.terms = (app.ROOT / "fixtures/terms.csv").read_bytes()

    def upload(self):
        return self.client.post("/api/audits", data=self.data, files={"terms": ("terms.csv",self.terms)})

    def test_review(self):
        report = self.upload().json()
        url = "/api/audits/" + report["snapshot"]
        self.assertEqual(self.client.get(url + "/export").status_code, 400)
        self.assertEqual(self.client.put(url + "/0", json={"decision":"accepted"}).status_code, 200)
        self.assertEqual(self.client.get(url).json()["decisions"], {"0":"accepted"})
        self.assertIn("invoice software careers,exact", self.client.get(url + "/export").text)
        self.data["target"] = "201"
        self.upload().raise_for_status()
        self.assertEqual(self.client.get(url + "/export").status_code, 409)
        self.assertEqual(len(self.client.get("/api/audits").json()), 2)

    def test_invalid(self):
        self.terms = b"invalid"
        self.assertEqual(self.upload().status_code, 400)
        self.assertEqual(self.client.get("/api/audits").json(), [])

    def test_demo(self):
        report = self.client.get("/api/audits/demo").json()
        self.assertGreater(len(report["findings"]), 2)
        self.assertEqual(sum(int(d["review"]) for d in report["daily"]), int(report["under_review_micros"]))
        i = next(i for i,f in enumerate(report["findings"]) if "approval_id" not in f)
        self.assertEqual(self.client.put(f"/api/audits/demo/{i}",json={"decision":"accepted"}).status_code,400)

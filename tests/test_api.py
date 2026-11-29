import unittest
from fastapi.testclient import TestClient
from backend.main import app


class TestDigitalTwinAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_simulate_and_scenarios_flow(self):
        sim_res = self.client.post(
            "/api/simulate",
            json={"hours": 8, "cnc_changeover_reduction_pct": 30, "qa_automation_boost_pct": 20},
        )
        self.assertEqual(sim_res.status_code, 200)
        payload = sim_res.json()
        self.assertIn("kpis", payload)
        self.assertIn("hourly", payload)

        sc_res = self.client.post(
            "/api/scenarios",
            json={
                "name": "CI Test Scenario",
                "hours": 8,
                "cnc_changeover_reduction_pct": 30,
                "qa_automation_boost_pct": 20,
                "improved_throughput": payload["kpis"]["improved_throughput"],
                "total_annual_roi_usd": payload["kpis"]["total_annual_roi_usd"],
            },
        )
        self.assertEqual(sc_res.status_code, 200)
        list_res = self.client.get("/api/scenarios")
        self.assertEqual(list_res.status_code, 200)
        self.assertTrue(any(s["name"] == "CI Test Scenario" for s in list_res.json()))


if __name__ == "__main__":
    unittest.main()

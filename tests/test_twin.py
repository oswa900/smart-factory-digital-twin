import unittest
from src.alert_engine import generate_work_orders
from src.what_if import evaluate_what_if


class TestDigitalTwin(unittest.TestCase):
    def test_what_if_improves_throughput_and_generates_orders(self):
        res = evaluate_what_if(hours=8, cnc_changeover_reduction_pct=40.0, qa_automation_boost_pct=25.0)
        self.assertGreaterEqual(res["improved_throughput"], res["base_throughput"])
        orders = generate_work_orders(res["baseline_df"])
        self.assertFalse(orders.empty)


if __name__ == "__main__":
    unittest.main()

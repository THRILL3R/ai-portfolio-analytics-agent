"""The committed sample data is synthetic, reproducible and internally consistent."""

import csv
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from scripts.generate_sample_data import generate

DATA = Path(__file__).resolve().parent.parent / "data"


def rows(name, folder=DATA):
    with open(folder / f"{name}.csv", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class TestSampleData(unittest.TestCase):
    def test_committed_files_match_the_generator(self):
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp))
            made = sorted(p.name for p in Path(tmp).glob("*.csv"))
            self.assertEqual(made, sorted(p.name for p in DATA.glob("*.csv")))
            for name in made:
                self.assertEqual(rows(name[:-4], Path(tmp)), rows(name[:-4]), name)

    def test_holding_weights_of_each_portfolio_sum_to_one(self):
        totals = defaultdict(float)
        for h in rows("holdings"):
            totals[h["portfolio_id"]] += float(h["current_weight"])
        self.assertEqual(len(totals), 13)
        for portfolio_id, total in totals.items():
            self.assertAlmostEqual(total, 1.0, places=9, msg=portfolio_id)

    def test_position_values_agree_with_weights_and_aum(self):
        aum = {p["portfolio_id"]: float(p["total_aum"]) for p in rows("portfolios")}
        price = {s["security_id"]: float(s["current_price"]) for s in rows("securities")}
        for h in rows("holdings"):
            value = float(h["quantity"]) * price[h["security_id"]]
            expected = float(h["current_weight"]) * aum[h["portfolio_id"]]
            self.assertLess(abs(value - expected), price[h["security_id"]], h["holding_id"])

    def test_history_spans_two_years_and_ends_at_the_current_price(self):
        prices = rows("historical_prices")
        dates = sorted({p["price_date"] for p in prices})
        self.assertEqual((dates[0], dates[-1]), ("2024-01-01", "2025-12-31"))
        last = {p["security_id"]: float(p["close_price"]) for p in prices if p["price_date"] == dates[-1]}
        for s in rows("securities"):
            self.assertEqual(last[s["security_id"]], float(s["current_price"]), s["symbol"])

    def test_every_portfolio_has_performance_and_risk_history(self):
        for table in ("portfolio_performance", "risk_metrics"):
            self.assertEqual(len({r["portfolio_id"] for r in rows(table)}), 13, table)


if __name__ == "__main__":
    unittest.main()

"""A plain-language summary derived from the SQL that ran, never from model text."""

import unittest

from portfolio_agent.query_summary import summarise_sql


class TestQuerySummary(unittest.TestCase):
    def test_total_with_a_bound_filter(self):
        self.assertEqual(
            summarise_sql("SELECT SUM(total_aum) FROM portfolios WHERE target_risk_level = ?", ["High"]),
            "Total of total_aum; from portfolios; only where target_risk_level = 'High'",
        )

    def test_count_of_rows(self):
        self.assertEqual(summarise_sql("SELECT COUNT(*) FROM portfolios", []), "Number of rows; from portfolios")

    def test_joins_grouping_ordering_and_limit(self):
        text = summarise_sql(
            "SELECT x.sector_name, AVG(s.current_price) AS a FROM securities s JOIN sectors x ON s.sector_id = x.sector_id "
            "WHERE s.asset_type = 'Stock' GROUP BY x.sector_name ORDER BY a DESC LIMIT ?", [3])
        self.assertEqual(text, "Sector_name, Average of current_price; from securities, sectors; only where "
                               "asset_type = 'Stock'; per sector_name; sorted by a (highest first); first 3")

    def test_parameters_are_placed_in_the_order_they_appear(self):
        text = summarise_sql("SELECT symbol FROM securities WHERE asset_type = ? AND current_price > ? LIMIT ?", ["Stock", 100, 5])
        self.assertIn("asset_type = 'Stock' AND current_price > 100", text)
        self.assertTrue(text.endswith("first 5"))

    def test_unreadable_sql_gives_no_summary(self):
        self.assertIsNone(summarise_sql("not sql at all (", []))
        self.assertIsNone(summarise_sql(None, []))


if __name__ == "__main__":
    unittest.main()

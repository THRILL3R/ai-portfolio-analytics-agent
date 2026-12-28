"""Cost limits on read-only queries: a safe SELECT can still be far too expensive."""

import shutil
import tempfile
import unittest
from pathlib import Path

from portfolio_agent.database import PortfolioDatabase, ReadOnlyQueryError


class TestQueryLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="portfolio_limits_test_")
        cls.db_path = Path(cls.temp_dir) / "limits.db"
        db = PortfolioDatabase(cls.db_path)
        db.initialize_database(reset=True)
        db.close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def setUp(self):
        self.db = PortfolioDatabase(self.db_path)
        self.addCleanup(self.db.close)

    def test_query_returning_too_many_rows_is_rejected_not_truncated(self):
        self.db.max_result_rows = 10
        with self.assertRaisesRegex(ReadOnlyQueryError, "more than 10 rows"):
            self.db.execute_read_only("SELECT holding_id FROM holdings")

    def test_result_exactly_at_the_row_limit_is_returned(self):
        self.db.max_result_rows = 95
        self.assertEqual(self.db.execute_read_only("SELECT holding_id FROM holdings")["row_count"], 95)

    def test_query_running_too_long_is_interrupted(self):
        self.db.query_timeout_seconds = 0.2
        sql = ("SELECT COUNT(*) FROM historical_prices a, historical_prices b, "
               "historical_prices c, historical_prices d")
        with self.assertRaisesRegex(ReadOnlyQueryError, "time limit"):
            self.db.execute_read_only(sql)

    def test_connection_still_works_after_an_interrupted_query(self):
        self.db.query_timeout_seconds = 0.2
        with self.assertRaises(ReadOnlyQueryError):
            self.db.execute_read_only("SELECT COUNT(*) FROM historical_prices a, historical_prices b, historical_prices c, historical_prices d")
        self.assertEqual(self.db.execute_read_only("SELECT COUNT(*) AS n FROM portfolios")["rows"], [{"n": 13}])


if __name__ == "__main__":
    unittest.main()

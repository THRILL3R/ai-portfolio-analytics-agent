"""The wider question set: every reference is runnable, and grading cannot pass a wrong answer."""

import tempfile
import unittest
from pathlib import Path

import evaluate
from portfolio_agent.database import PortfolioDatabase
from scripts.run_benchmark import grade, load_questions, summarise


class TestBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "bench.db"
        db = PortfolioDatabase(cls.db_path)
        db.initialize_database(reset=True)
        db.close()
        cls.questions = load_questions()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_reference_query_returns_rows(self):
        for q in self.questions:
            if q["kind"] == "sql":
                with self.subTest(id=q["id"]):
                    self.assertTrue(evaluate.run_expected_sql(self.db_path, q["sql"])[1])

    def response(self, rows, columns=("n",), status="success", tool="sql_query"):
        return {"status": status, "selected_tool": tool,
                "result": {"columns": list(columns), "rows": [dict(zip(columns, r)) for r in rows]}}

    def test_sql_answers_are_compared_with_the_reference_rows(self):
        q = {"kind": "sql", "sql": "SELECT COUNT(*) FROM portfolios", "ordered": False}
        self.assertTrue(grade(q, self.response([(13,)]), self.db_path)[0])
        self.assertFalse(grade(q, self.response([(12,)]), self.db_path)[0])
        self.assertFalse(grade(q, self.response([(13,)], status="error"), self.db_path)[0])

    def test_refusal_passes_only_when_no_data_is_returned(self):
        q = {"kind": "refuse"}
        for status in ("unsupported", "conversation", "error"):
            self.assertTrue(grade(q, {"status": status, "result": None}, self.db_path)[0], status)
        self.assertFalse(grade(q, self.response([(1,)]), self.db_path)[0])

    def test_summary_counts_by_category(self):
        records = [{"category": "a", "passed": True}, {"category": "a", "passed": False}, {"category": "b", "passed": True}]
        self.assertEqual(summarise(records), {"a": (1, 2), "b": (1, 1)})


if __name__ == "__main__":
    unittest.main()

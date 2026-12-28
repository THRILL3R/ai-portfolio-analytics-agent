"""
Run the wider question set (benchmark/questions.json) and report accuracy by category.

    python scripts/run_benchmark.py                        # rule-based, no API calls
    python scripts/run_benchmark.py --use-llm --runs 3     # live Gemini (uses your quota)

A SQL answer passes when its rows match the reference query (extra columns and column names are ignored).
An exposure answer is compared with figures recomputed from the CSV files. A question that should be refused
passes only when no data is returned.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import evaluate  # noqa: E402
from portfolio_agent.database import PortfolioDatabase  # noqa: E402

QUESTIONS = ROOT / "benchmark" / "questions.json"


def load_questions():
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]


def grade(question, response, db_path):
    """Return (passed, reason)."""
    status, result = response.get("status"), response.get("result") or {}
    if question["kind"] == "refuse":
        if status == "success" and (result.get("rows") or result.get("exposures")):
            return False, "returned data instead of refusing"
        return True, ""
    if status != "success":
        return False, f"status {status}: {response.get('error') or result.get('error') or ''}"[:160]
    if question["kind"] == "exposure":
        if response.get("selected_tool") != "exposure_calculator":
            return False, f"routed to {response.get('selected_tool')}"
        expected = evaluate.compute_expected_exposure(ROOT / "data", question["portfolio"])["exposures_pct"]
        actual = {e["sector"]: e["exposure_pct"] for e in result.get("exposures", [])}
        same = expected.keys() == actual.keys() and all(abs(expected[k] - actual[k]) < 1e-4 for k in expected)
        return same, "" if same else f"expected {expected}, got {actual}"
    if response.get("selected_tool") != "sql_query":
        return False, f"routed to {response.get('selected_tool')}"
    columns, rows = evaluate.run_expected_sql(db_path, question["sql"])
    got_columns = result.get("columns") or []
    got_rows = [tuple(row[c] for c in got_columns) for row in result.get("rows") or []]
    passed, failures, _ = evaluate.compare_tables(columns, rows, got_columns, got_rows, question["ordered"])
    return passed, "; ".join(failures)[:160]


def summarise(records):
    totals, passes = Counter(r["category"] for r in records), Counter(r["category"] for r in records if r["passed"])
    return {category: (passes[category], total) for category, total in totals.items()}


def run(use_llm, delay, db_path):
    db = PortfolioDatabase(db_path)
    agent, state, model = evaluate.build_agent(db, use_llm)
    if use_llm and state != "live":
        raise SystemExit("Gemini is not configured; nothing was run.")
    records = []
    for q in load_questions():
        started = time.monotonic()
        response = agent.answer_question(q["question"])
        result = response.get("result") or {}
        passed, reason = grade(q, response, db_path)
        records.append({**q, "passed": passed, "reason": reason, "method": result.get("generation_method"),
                        "fallback": result.get("fallback_reason"), "sql_used": result.get("generated_sql")})
        print(f"{q['id']:3d} {'PASS' if passed else 'FAIL'} {q['question'][:60]}", flush=True)
        if use_llm and result.get("generation_method") and q["kind"] != "exposure":
            time.sleep(max(0.0, delay - (time.monotonic() - started)))  # stay under the per-minute quota
    db.close()
    return records, model


def report(runs, model, use_llm):
    mode = f"Gemini `{model}`" if use_llm else "rule-based only (no API calls)"
    lines = ["# Benchmark report", "", f"Run {datetime.now():%Y-%m-%d %H:%M} · {mode} · {len(runs)} run(s) · "
             f"{len(runs[0])} questions", "", "| Category | " + " | ".join(f"Run {i}" for i in range(1, len(runs) + 1)) + " |",
             "|---|" + "---|" * len(runs)]
    summaries = [summarise(r) for r in runs]
    for category in summaries[0]:
        lines.append(f"| {category} | " + " | ".join("{}/{}".format(*s[category]) for s in summaries) + " |")
    lines.append("| **Total** | " + " | ".join(f"**{sum(r['passed'] for r in run_)}/{len(run_)}**" for run_ in runs) + " |")
    if use_llm:
        lines += ["", "Questions answered by the fallback because Gemini's call or SQL failed: "
                  + ", ".join(str(sum(bool(r["fallback"]) for r in run_)) for run_ in runs) + " (per run)."]
    lines += ["", "## Failures", ""]
    for i, records in enumerate(runs, 1):
        for r in records:
            if not r["passed"]:
                lines.append(f"- Run {i}, Q{r['id']} ({r['category']}): {r['question']}  \n  {r['reason']}")
                if r["sql_used"]:
                    lines.append(f"  `{' '.join(r['sql_used'].split())}`")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--use-llm", action="store_true")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--delay", type=float, default=4.5, help="minimum seconds per Gemini question")
    parser.add_argument("--report", default=None)
    args = parser.parse_args(argv)
    if args.use_llm:
        evaluate._load_env_for_llm()
    db_path = PortfolioDatabase.resolve_database_path(None)
    runs, model = [], None
    for _ in range(args.runs):
        records, model = run(args.use_llm, args.delay, db_path)
        runs.append(records)
    out = Path(args.report or ROOT / "docs" / ("BENCHMARK_GEMINI.md" if args.use_llm else "BENCHMARK_RULE_BASED.md"))
    out.write_text(report(runs, model, args.use_llm), encoding="utf-8", newline="\n")
    print(f"Report written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

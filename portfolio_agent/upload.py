"""
Build a temporary portfolio database from a user's holdings CSV.

Columns: symbol, asset_type (Stock or Bond), sector, quantity, price; optional company_name and cost_basis.
Weights are each holding's share of the total value. The file is untrusted input: it is size-limited, validated
line by line and only ever bound as parameters.
"""

from __future__ import annotations

import csv
import io
import math
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

from .database import PortfolioDatabase

UPLOAD_PORTFOLIO_NAME = "Uploaded Portfolio"
MAX_UPLOAD_CHARS = 200_000
MAX_UPLOAD_ROWS = 500
_REQUIRED = ("symbol", "asset_type", "sector", "quantity", "price")
_STANDARD_SECTORS = (
    "Technology", "Consumer Discretionary", "Automotive", "Financials", "Healthcare",
    "Consumer Staples", "Energy", "Industrials", "Real Estate", "Utilities",
)


class UploadError(ValueError):
    """The file cannot be used; the message is safe to show to the user."""


def _number(value: str, field: str, line: int) -> float:
    try:
        number = float(value)
    except ValueError:
        number = math.nan
    if not math.isfinite(number) or not 0 < number <= 1e12:
        raise UploadError(f"Line {line}: {field} must be a number greater than zero.")
    return number


def _text(value: str, field: str, line: int, limit: int) -> str:
    if len(value) > limit:
        raise UploadError(f"Line {line}: {field} is longer than {limit} characters.")
    return value


def parse_holdings_csv(text: str) -> List[Dict[str, Any]]:
    if len(text) > MAX_UPLOAD_CHARS:
        raise UploadError(f"The file is too large (limit {MAX_UPLOAD_CHARS:,} characters).")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    try:
        reader.fieldnames = [(name or "").strip().lower() for name in (reader.fieldnames or [])]
        missing = [name for name in _REQUIRED if name not in reader.fieldnames]
        if missing:
            raise UploadError(f"Missing column(s): {', '.join(missing)}.")
        holdings: List[Dict[str, Any]] = []
        seen = set()
        for row in reader:
            line = reader.line_num
            cell = {key: (value or "").strip() for key, value in row.items() if isinstance(key, str)}
            if not any(cell.values()):
                continue
            if len(holdings) >= MAX_UPLOAD_ROWS:
                raise UploadError(f"The file has more than {MAX_UPLOAD_ROWS} holdings.")
            symbol = _text(cell["symbol"], "symbol", line, 20).upper()
            if not symbol or symbol in seen:
                raise UploadError(f"Line {line}: symbol is empty or listed twice.")
            seen.add(symbol)
            asset_type = cell["asset_type"].capitalize()
            if asset_type not in ("Stock", "Bond"):
                raise UploadError(f"Line {line}: asset_type must be Stock or Bond.")
            holdings.append({
                "symbol": symbol,
                "company_name": _text(cell.get("company_name", ""), "company_name", line, 100) or symbol,
                "asset_type": asset_type,
                "sector": _text(cell["sector"], "sector", line, 60),
                "quantity": _number(cell["quantity"], "quantity", line),
                "price": _number(cell["price"], "price", line),
                "cost_basis": _number(cell["cost_basis"], "cost_basis", line) if cell.get("cost_basis") else None,
            })
    except csv.Error as exc:
        raise UploadError("The file is not a readable CSV.") from exc
    if not holdings:
        raise UploadError("The file has no holdings.")
    return holdings


def build_upload_database(holdings: List[Dict[str, Any]], db_path: Path) -> None:
    schema = PortfolioDatabase.resolve_schema_path().read_text(encoding="utf-8")
    total = sum(h["quantity"] * h["price"] for h in holdings)
    sectors = {name.lower(): (i, name) for i, name in enumerate(_STANDARD_SECTORS, 1)}
    for h in holdings:
        if h["sector"] and h["sector"].lower() not in sectors:
            sectors[h["sector"].lower()] = (len(sectors) + 1, h["sector"])
    with closing(sqlite3.connect(str(db_path))) as conn, conn:
        conn.executescript(schema)
        conn.executemany("INSERT INTO sectors (sector_id, sector_name) VALUES (?, ?)", list(sectors.values()))
        conn.execute(
            "INSERT INTO portfolios (portfolio_id, portfolio_name, creation_date, target_risk_level, total_aum, "
            "strategy_type, status) VALUES (1, ?, ?, 'Not set', ?, 'Uploaded', 'Active')",
            (UPLOAD_PORTFOLIO_NAME, date.today().isoformat(), total),
        )
        for i, h in enumerate(holdings, 1):
            sector_id = sectors[h["sector"].lower()][0] if h["sector"] and h["asset_type"] == "Stock" else None
            conn.execute(
                "INSERT INTO securities (security_id, symbol, company_name, asset_type, sector_id, current_price) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (i, h["symbol"], h["company_name"], h["asset_type"], sector_id, h["price"]),
            )
            conn.execute(
                "INSERT INTO holdings (holding_id, portfolio_id, security_id, quantity, current_weight, cost_basis) "
                "VALUES (?, 1, ?, ?, ?, ?)",
                (i, i, h["quantity"], h["quantity"] * h["price"] / total, h["cost_basis"]),
            )

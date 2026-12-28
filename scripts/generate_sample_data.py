"""
Generate the synthetic sample dataset (data/*.csv). Every company, fund and figure is fictional.

    python scripts/generate_sample_data.py

Deterministic: a fixed seed always produces the same files.
"""

from __future__ import annotations

import csv
import math
import random
import statistics
from datetime import date, timedelta
from pathlib import Path

SEED = 2024
START, END = date(2024, 1, 1), date(2025, 12, 31)

SECTORS = [
    ("Technology", "Software, hardware and digital services", "Tech"),
    ("Consumer Discretionary", "Non-essential goods and services", "Consumer"),
    ("Automotive", "Vehicle makers and suppliers", "Industrial"),
    ("Financials", "Banks, insurers and payment services", "Financial"),
    ("Healthcare", "Pharmaceuticals, biotech and care providers", "Healthcare"),
    ("Consumer Staples", "Everyday goods and household products", "Consumer"),
    ("Energy", "Conventional and renewable energy", "Energy"),
    ("Industrials", "Manufacturing, aerospace and business services", "Industrial"),
    ("Real Estate", "Property owners and developers", "Real Estate"),
    ("Utilities", "Electricity, gas and water", "Utilities"),
]

# (symbol, company, sector_id, current price)
STOCKS = [
    ("NVLX", "Novalux Systems", 1, 212.40), ("CRDT", "Cordant Software", 1, 388.15),
    ("HLXD", "Helix Data", 1, 164.70), ("MRDN", "Meridian Marketplaces", 2, 97.35),
    ("VLTA", "Voltaire Motors", 3, 231.80), ("PLSR", "Pulsar Networks", 1, 289.60),
    ("QNTA", "Quanta Forge Chips", 1, 512.25), ("LDGR", "Ledgerstone Bank", 4, 128.45),
    ("ASPN", "Aspen Therapeutics", 5, 154.20), ("CLRP", "Clearpath Payments", 4, 203.90),
    ("HMSD", "Homestead Goods", 6, 141.55), ("VTLC", "Vitalcore Health", 5, 438.10),
    ("BRCK", "Brickyard Supply", 6, 276.30), ("TNDM", "Tandem Card Group", 4, 332.75),
    ("CURA", "Curative Labs", 5, 41.85), ("FZZY", "Fizzwell Beverages", 6, 63.20),
    ("GNVA", "Genova Biosciences", 5, 172.65), ("SLCN", "Silicon Arbor", 1, 645.40),
    ("NMBS", "Nimbus Cloudworks", 1, 187.05), ("TRRA", "Terrafuel Energy", 7, 88.60),
    ("MKTR", "Marketrow Stores", 6, 119.90), ("ORCH", "Orchard Pharma", 5, 397.45),
    ("RVRB", "Riverbend Bancorp", 4, 37.15), ("DTMS", "Datumstream", 1, 124.80),
    ("SOLC", "Solcrest Power", 7, 142.30),
]

# (symbol, name, price, coupon, maturity)
BONDS = [
    ("GOV-10Y", "Government Bond 10-Year", 101.20, 4.10, "2034-06-15"),
    ("GOV-5Y", "Government Bond 5-Year", 99.80, 3.85, "2029-06-15"),
    ("GOV-2Y", "Government Bond 2-Year", 100.10, 4.30, "2027-06-15"),
    ("CRP-AAA-5Y", "AAA Corporate Bond 5-Year", 98.90, 4.60, "2029-09-01"),
    ("CRP-A-10Y", "A-Rated Corporate Bond 10-Year", 96.40, 5.20, "2034-09-01"),
]

# (name, symbol, type, description)
BENCHMARKS = [
    ("Broad Market 500", "BM500", "Equity", "Large-company equity benchmark"),
    ("Composite Bond Index", "CBI", "Fixed Income", "Investment-grade bond benchmark"),
    ("Tech 100", "T100", "Technology", "Technology-heavy equity benchmark"),
    ("Developed World ex-Home", "DWX", "International", "Developed markets benchmark"),
    ("Small Company 2000", "SC2000", "Equity", "Small-company benchmark"),
    ("Emerging Opportunity Index", "EOI", "International", "Emerging markets benchmark"),
    ("Sustainable Leaders", "SUSL", "ESG", "Sustainability-screened equity benchmark"),
    ("Dividend Payers Index", "DIVP", "Equity", "Dividend-paying companies benchmark"),
    ("Balanced 60/40", "BAL6040", "Balanced", "60% equity, 40% bond blend"),
    ("Total Equity Market", "TEQ", "Equity", "Whole equity market benchmark"),
    ("Total Bond Market", "TBD", "Fixed Income", "Whole bond market benchmark"),
    ("Total International", "TIN", "International", "All non-domestic equities"),
    ("Cash Rate", "CASH", "Cash", "Short-term cash benchmark"),
]

# (name, risk, AUM, strategy, benchmark symbol, status, created, security ids, equity share)
PORTFOLIOS = [
    ("Summit Leaders Fund", "High", 41_000_000, "Growth", "BM500", "Active", "2023-02-06",
     [1, 2, 7, 6, 18, 19, 24, 4], 1.0),
    ("Harbor Income Fund", "Low", 23_500_000, "Income", "CBI", "Active", "2023-02-20",
     [8, 9, 26, 27, 28, 29, 11], 0.30),
    ("Quantum Systems Fund", "High", 36_500_000, "Sector", "T100", "Active", "2023-03-13",
     [1, 2, 3, 7, 18, 19, 24, 6], 1.0),
    ("Keystone Blend Portfolio", "Medium", 27_000_000, "Balanced", "BAL6040", "Active", "2023-04-03",
     [1, 2, 8, 9, 26, 27, 28, 29], 0.44),
    ("Evergreen Impact Fund", "Medium", 17_500_000, "ESG", "SUSL", "Active", "2023-04-24",
     [1, 2, 9, 11, 12, 16, 21], 1.0),
    ("Micro Value Fund", "High", 9_500_000, "Value", "SC2000", "Active", "2023-05-15",
     [15, 23, 17, 22, 14], 1.0),
    ("Global Horizons Fund", "Medium", 33_000_000, "International", "DWX", "Active", "2023-06-05",
     [1, 2, 3, 18, 5, 20, 25, 13], 1.0),
    ("Anchor Bond Fund", "Low", 48_000_000, "Income", "CBI", "Active", "2023-06-26",
     [26, 27, 28, 29, 30], 0.0),
    ("Steady Dividend Fund", "Low", 21_500_000, "Dividend", "DIVP", "Active", "2023-07-17",
     [11, 12, 16, 21], 1.0),
    ("Rising Economies Fund", "High", 14_000_000, "International", "EOI", "Active", "2023-08-07",
     [4, 5, 20, 25, 18, 19, 3, 7], 1.0),
    ("Broad Equity Index Fund", "Medium", 62_000_000, "Index", "TEQ", "Passive", "2023-09-04",
     [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 1.0),
    ("Broad Bond Index Fund", "Low", 39_000_000, "Index", "TBD", "Passive", "2023-10-02",
     [26, 27, 28, 29, 30], 0.0),
    ("World Index Fund", "Medium", 29_000_000, "Index", "TIN", "Passive", "2023-11-06",
     [1, 2, 3, 20, 25, 18, 19, 5, 4, 7], 1.0),
]


def _trading_days():
    day = START
    while day <= END:
        if day.weekday() < 5:
            yield day.isoformat()
        day += timedelta(days=1)


def _walk(rng, days, final, drift, vol):
    """A random walk rescaled so that its last value is exactly ``final``."""
    level, path = 1.0, []
    for _ in range(days):
        level *= math.exp(rng.gauss(drift, vol))
        path.append(level)
    scale = final / path[-1]
    return [round(v * scale, 2) for v in path[:-1]] + [round(final, 2)]


def _split(rng, total_points, count):
    """Split ``total_points`` whole percentage points into ``count`` positive parts."""
    if count == 0:
        return []
    raw = [rng.uniform(1, 3) for _ in range(count)]
    points = [max(1, int(total_points * r / sum(raw))) for r in raw]
    points[points.index(max(points))] += total_points - sum(points)
    return points


def generate(out_dir: Path) -> None:
    rng = random.Random(SEED)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def write(name, header, data):
        with open(out_dir / f"{name}.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(header.split(","))
            writer.writerows(data)

    days = list(_trading_days())
    write("sectors", "sector_id,sector_name,sector_description,industry_group",
          [(i, *s) for i, s in enumerate(SECTORS, 1)])

    securities, prices = [], {}
    for i, (symbol, company, sector_id, price) in enumerate(STOCKS, 1):
        securities.append((i, symbol, company, "Stock", sector_id, rng.randrange(8_000, 900_000, 100), f"{price:.2f}",
                           "USD", "NXSE", "US", f"{rng.randint(1985, 2018)}-{rng.randint(1, 12):02d}-15", "", ""))
        prices[i] = _walk(rng, len(days), price, 0.0004, 0.017)
    for i, (symbol, name, price, coupon, maturity) in enumerate(BONDS, len(STOCKS) + 1):
        securities.append((i, symbol, name, "Bond", "", "", f"{price:.2f}", "USD", "OTC", "US", "2023-01-03",
                           maturity, coupon))
        prices[i] = _walk(rng, len(days), price, 0.0, 0.002)
    write("securities", "security_id,symbol,company_name,asset_type,sector_id,market_cap,current_price,currency,"
          "exchange,country,listing_date,maturity_date,coupon_rate", securities)
    write("benchmarks", "benchmark_id,benchmark_name,benchmark_symbol,benchmark_type,description,inception_date",
          [(i, *b, "2000-01-03") for i, b in enumerate(BENCHMARKS, 1)])
    write("portfolios", "portfolio_id,portfolio_name,creation_date,target_risk_level,total_aum,strategy_type,"
          "benchmark_index,status",
          [(i, p[0], p[6], p[1], f"{p[2]:.2f}", p[3], p[4], p[5]) for i, p in enumerate(PORTFOLIOS, 1)])

    holdings, transactions = [], []
    for portfolio_id, p in enumerate(PORTFOLIOS, 1):
        aum, members, equity_share = p[2], p[7], p[8]
        stocks = [s for s in members if s <= len(STOCKS)]
        bonds = [s for s in members if s > len(STOCKS)]
        equity_points = round(equity_share * 100)
        weights = dict(zip(stocks, _split(rng, equity_points, len(stocks))))
        weights.update(zip(bonds, _split(rng, 100 - equity_points, len(bonds))))
        for security_id in members:
            weight = weights[security_id] / 100
            price = float(securities[security_id - 1][6])
            quantity = round(weight * aum / price)
            paid = prices[security_id][rng.randrange(0, 20)]
            bought = days[rng.randrange(0, 20)]
            holdings.append((len(holdings) + 1, portfolio_id, security_id, quantity, f"{paid:.2f}", bought,
                             f"{weight:.2f}", f"{quantity * paid:.2f}"))
    write("holdings", "holding_id,portfolio_id,security_id,quantity,purchase_price,purchase_date,current_weight,"
          "cost_basis", holdings)

    for holding in rng.sample(holdings, 40):
        when = rng.randrange(20, len(days) - 5)
        kind = "SELL" if rng.random() < 0.3 else "BUY"
        quantity = max(1, holding[3] // rng.randint(8, 20))
        transactions.append((holding[1], holding[2], kind, quantity, f"{prices[holding[2]][when]:.2f}", days[when],
                             f"{rng.uniform(5, 40):.2f}", days[when + 2],
                             "Rebalance" if kind == "SELL" else "Position increase"))
    transactions.sort(key=lambda t: t[5])
    write("transactions", "transaction_id,portfolio_id,security_id,transaction_type,quantity,price,transaction_date,"
          "fees,settlement_date,notes", [(i, *t) for i, t in enumerate(transactions, 1)])

    price_rows = []
    for security_id, series in prices.items():
        previous = series[0]
        for day, close in zip(days, series):
            opened = round(previous * (1 + rng.uniform(-0.004, 0.004)), 2)
            high = round(max(opened, close) * (1 + rng.uniform(0, 0.008)), 2)
            low = round(min(opened, close) * (1 - rng.uniform(0, 0.008)), 2)
            price_rows.append((len(price_rows) + 1, security_id, day, opened, high, low, close,
                               rng.randrange(200_000, 30_000_000), close))
            previous = close
    write("historical_prices", "price_id,security_id,price_date,open_price,high_price,low_price,close_price,volume,"
          "adjusted_close", price_rows)

    # Monthly snapshots, taken from a daily NAV built from each portfolio's own holdings.
    month_ends = [i for i, d in enumerate(days) if i + 1 == len(days) or days[i + 1][:7] != d[:7]]
    performance, risk = [], []
    for portfolio_id in range(1, len(PORTFOLIOS) + 1):
        own = [(float(h[6]), prices[h[2]]) for h in holdings if h[1] == portfolio_id]
        nav = [100 * sum(w * s[i] / s[0] for w, s in own) for i in range(len(days))]
        for i in month_ends:
            def change(back):
                return round((nav[i] / nav[max(0, i - back)] - 1) * 100, 2)
            window = nav[max(0, i - 252): i + 1]
            daily = [window[k] / window[k - 1] - 1 for k in range(1, len(window))]
            vol = statistics.pstdev(daily) * math.sqrt(252) * 100
            peak, drawdown = window[0], 0.0
            for value in window:
                peak = max(peak, value)
                drawdown = min(drawdown, value / peak - 1)
            annual = statistics.fmean(daily) * 252 * 100
            sharpe = (annual - 3.0) / vol if vol else 0.0
            performance.append((len(performance) + 1, portfolio_id, days[i], round(nav[i], 2), change(21), change(63),
                                change(126), change(252), round(vol, 2), round(sharpe, 2), round(drawdown * 100, 2)))
            ordered = sorted(daily)
            var95 = ordered[int(len(ordered) * 0.05)] * 100
            var99 = ordered[int(len(ordered) * 0.01)] * 100
            tail = [r for r in ordered if r * 100 <= var95]
            risk.append((len(risk) + 1, portfolio_id, days[i], round(var95, 2), round(var99, 2),
                         round(statistics.fmean(tail) * 100, 2), round(rng.uniform(0.6, 1.3), 2),
                         round(rng.uniform(0.6, 0.95), 2), round(rng.uniform(1.5, 6.0), 2),
                         round(rng.uniform(-0.3, 0.9), 2), round(sharpe * rng.uniform(1.1, 1.4), 2)))
    write("portfolio_performance", "performance_id,portfolio_id,performance_date,nav,total_return_1m,total_return_3m,"
          "total_return_6m,total_return_1y,volatility,sharpe_ratio,max_drawdown", performance)
    write("risk_metrics", "risk_id,portfolio_id,calculation_date,var_95,var_99,cvar_95,beta,correlation_sp500,"
          "tracking_error,information_ratio,sortino_ratio", risk)


if __name__ == "__main__":
    generate(Path(__file__).resolve().parent.parent / "data")

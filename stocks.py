# stocks.py
# Load stock symbols for the dropdown

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Tuple


_FALLBACK = [
    ("AAPL", "Apple Inc."),
    ("MSFT", "Microsoft Corporation"),
    ("GOOGL", "Alphabet Inc. (Class A)"),
    ("AMZN", "Amazon.com, Inc."),
    ("META", "Meta Platforms, Inc."),
    ("NVDA", "NVIDIA Corporation"),
    ("TSLA", "Tesla, Inc."),
    ("BRK.B", "Berkshire Hathaway Inc. Class B"),
    ("JPM", "JPMorgan Chase & Co."),
    ("V", "Visa Inc."),
    ("UNH", "UnitedHealth Group Incorporated"),
    ("XOM", "Exxon Mobil Corporation"),
    ("JNJ", "Johnson & Johnson"),
    ("PG", "Procter & Gamble Company"),
    ("HD", "Home Depot, Inc."),
    ("MA", "Mastercard Incorporated"),
    ("PFE", "Pfizer Inc."),
    ("KO", "Coca-Cola Company"),
    ("PEP", "PepsiCo, Inc."),
    ("BAC", "Bank of America Corporation"),
    ("NFLX", "Netflix, Inc."),
    ("DIS", "Walt Disney Company"),
    ("INTC", "Intel Corporation"),
    ("CSCO", "Cisco Systems, Inc."),
    ("ORCL", "Oracle Corporation"),
]


def load_symbols(csv_path: str) -> List[Tuple[str, str]]:
    p = Path(csv_path)
    if not p.exists():
        return _FALLBACK

    out: List[Tuple[str, str]] = []
    with p.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sym = (row.get("symbol") or row.get("Symbol") or "").strip()
            name = (row.get("name") or row.get("Name") or "").strip()
            if sym:
                out.append((sym, name or sym))
    return out or _FALLBACK

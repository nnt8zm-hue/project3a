# charts.py
# Alpha Vantage fetch + Pygal SVG rendering

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, List, Tuple, Optional

import requests
import pygal
from pygal.style import DefaultStyle
from dotenv import load_dotenv

load_dotenv()

ALPHAVANTAGE_URL = "https://www.alphavantage.co/query"


class AlphaVantageError(Exception):
    pass


class APIRateLimitError(AlphaVantageError):
    pass


def _get_api_key() -> str:
    key = os.getenv("ALPHAVANTAGE_API_KEY", "").strip()
    if not key:
        raise AlphaVantageError("Missing ALPHAVANTAGE_API_KEY in environment.")
    return key


def _endpoint_and_key(series: str) -> Tuple[str, str]:
    series = (series or "").lower()
    if series == "daily":
        return "TIME_SERIES_DAILY_ADJUSTED", "Time Series (Daily)"
    if series == "weekly":
        return "TIME_SERIES_WEEKLY_ADJUSTED", "Weekly Adjusted Time Series"
    if series == "monthly":
        return "TIME_SERIES_MONTHLY_ADJUSTED", "Monthly Adjusted Time Series"
    raise AlphaVantageError("Invalid series. Choose daily, weekly, or monthly.")


def _fetch_timeseries(symbol: str, series: str) -> Dict[str, Dict[str, str]]:
    function, key = _endpoint_and_key(series)
    params = {
        "function": function,
        "symbol": symbol.upper(),
        "apikey": _get_api_key(),
    }
    r = requests.get(ALPHAVANTAGE_URL, params=params, timeout=30)
    if r.status_code != 200:
        raise AlphaVantageError(f"HTTP {r.status_code} from Alpha Vantage")

    data = r.json()

    if "Note" in data:
        raise APIRateLimitError(data["Note"])

    if "Error Message" in data:
        raise AlphaVantageError(data["Error Message"])

    if key not in data:
        # Only comment on why: surface raw keys to aid debugging
        raise AlphaVantageError(f"Unexpected response format. Keys: {list(data.keys())}")

    return data[key]  # {"2024-10-01": { "1. open": "...", "4. close": "..." }, ...}


def _rows_from_series(series_data: Dict[str, Dict[str, str]]) -> List[Tuple[datetime, float]]:
    rows: List[Tuple[datetime, float]] = []
    for dstr, payload in series_data.items():
        try:
            dt = datetime.strptime(dstr, "%Y-%m-%d")
            close = float(payload.get("4. close") or payload.get("5. adjusted close") or 0.0)
            rows.append((dt, close))
        except Exception:
            continue
    rows.sort(key=lambda x: x[0])
    return rows


def _filter_by_date(
    rows: List[Tuple[datetime, float]], start: Optional[datetime], end: Optional[datetime]
) -> List[Tuple[datetime, float]]:
    if not rows:
        return rows
    out = []
    for dt, val in rows:
        if start and dt < start:
            continue
        if end and dt > end:
            continue
        out.append((dt, val))
    return out


def _svg_chart(
    rows: List[Tuple[datetime, float]], symbol: str, series: str, chart_type: str
) -> str:
    if not rows:
        return ""

    dates = [dt.strftime("%Y-%m-%d") for dt, _ in rows]
    values = [val for _, val in rows]

    title = f"{symbol.upper()} — {series.capitalize()} Close"

    # Keep style minimal and readable
    style = DefaultStyle(
        font_family='"Inter","Segoe UI","Helvetica Neue",Arial,sans-serif',
        tooltip_font_size=12,
        legend_font_size=12,
        label_font_size=10,
        value_font_size=10,
    )

    if chart_type == "bar":
        chart = pygal.Bar(show_legend=False, x_label_rotation=20, style=style, show_x_guides=False)
    else:
        chart = pygal.Line(show_legend=False, x_label_rotation=20, style=style, show_x_guides=False)

    chart.title = title
    chart.x_labels = dates
    chart.y_title = "Price (USD)"
    chart.add(symbol.upper(), values)

    return chart.render(is_unicode=True).decode("utf-8")  # SVG string


def fetch_series_and_svg(
    symbol: str,
    series: str = "daily",
    chart_type: str = "line",
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
) -> str:
    if not symbol:
        raise AlphaVantageError("Symbol is required.")

    raw = _fetch_timeseries(symbol, series)
    rows = _rows_from_series(raw)
    rows = _filter_by_date(rows, start, end)
    return _svg_chart(rows, symbol, series, chart_type)

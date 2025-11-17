# app.py
# Flask web app to visualize stock data from Alpha Vantage using Pygal

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional, Dict, List, Tuple

from flask import Flask, render_template, request, flash
from dotenv import load_dotenv

from charts import fetch_series_and_svg, APIRateLimitError, AlphaVantageError
from stocks import load_symbols

load_dotenv()  # loads ALPHAVANTAGE_API_KEY

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret")
app.config["TEMPLATES_AUTO_RELOAD"] = True

ASSETS_STOCK_CSV = os.getenv("STOCK_CSV_PATH", os.path.join("assets", "stocks.csv"))


def get_symbol_choices() -> List[Tuple[str, str]]:
    # Returns [(symbol, label)]
    symbols = load_symbols(ASSETS_STOCK_CSV)
    return [(sym, f"{sym} — {name}") for sym, name in symbols]


@app.get("/")
def index():
    return render_template(
        "index.html",
        symbols=get_symbol_choices(),
        svg=None,
        params=None,
        api_key_present=bool(os.getenv("ALPHAVANTAGE_API_KEY")),
    )


@app.post("/")
def generate():
    symbol = request.form.get("symbol", "").strip().upper()
    series = request.form.get("series", "daily")
    chart_type = request.form.get("chart_type", "line")
    start_date = request.form.get("start_date") or None
    end_date = request.form.get("end_date") or None

    # Validate dates
    def parse_date(s: Optional[str]) -> Optional[datetime]:
        if not s:
            return None
        try:
            return datetime.strptime(s, "%Y-%m-%d")
        except ValueError:
            return None

    start_dt = parse_date(start_date)
    end_dt = parse_date(end_date)

    if start_dt and end_dt and start_dt > end_dt:
        flash("Start date must be before end date.", "warning")
        return render_template(
            "index.html",
            symbols=get_symbol_choices(),
            svg=None,
            params=request.form,
            api_key_present=bool(os.getenv("ALPHAVANTAGE_API_KEY")),
        )

    try:
        svg = fetch_series_and_svg(
            symbol=symbol,
            series=series,
            chart_type=chart_type,
            start=start_dt,
            end=end_dt,
        )
        if not svg:
            flash("No data returned for the selected inputs.", "warning")
    except APIRateLimitError as e:
        flash(str(e), "warning")
        svg = None
    except AlphaVantageError as e:
        flash(str(e), "danger")
        svg = None
    except Exception as e:
        # Only comment on why: prevent crashes and surface useful info
        flash(f"Unexpected error: {e}", "danger")
        svg = None

    return render_template(
        "index.html",
        symbols=get_symbol_choices(),
        svg=svg,
        params=request.form,
        api_key_present=bool(os.getenv("ALPHAVANTAGE_API_KEY")),
    )


if __name__ == "__main__":
    # Dev server
    app.run(host="0.0.0.0", port=5000, debug=True)

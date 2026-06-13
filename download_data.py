# Run this once to save price history and fundamentals locally, after that the main tool will work offline.
#used because of the API limit from yfinance


import os
import json
import time

import yfinance as yf


WATCHLIST = [
    "AAPL",    
    "MSFT",    
    "NVDA",    
    "GOOGL",   
    "META",    
    "NESN.SW", 
    "NOVN.SW", 
    "GS", 
    "JNJ",     
    "PG",      
    "GLD",     
]

BENCHMARKS     = ["^GSPC", "^VIX"]
HISTORY_PERIOD = "10y"        #10 years to capture Covid, 2022 crash, 2025 tariff shock
DATA_DIR       = "data"
PRICES_DIR     = os.path.join(DATA_DIR, "prices")


def price_path(ticker):
    return os.path.join(PRICES_DIR, ticker.replace("^", "IDX_") + ".csv")


def pull_prices(ticker):
    hist = yf.Ticker(ticker).history(period=HISTORY_PERIOD, interval="1d", auto_adjust=True)
    if hist.empty:
        print(f"  [!] no data for {ticker}")
        return None
    closes = hist["Close"].copy()
    closes.index = closes.index.tz_localize(None)
    closes.name  = ticker
    return closes


def pull_fundamentals(ticker):
    info = yf.Ticker(ticker).info
    if not info or len(info) < 5:
        return {}
    return {
        "company_name":   info.get("longName", ticker),
        "sector":         info.get("sector",   "N/A"),
        "industry":       info.get("industry", "N/A"),
        "current_price":  info.get("currentPrice") or info.get("regularMarketPrice"),
        "market_cap":     info.get("marketCap"),
        "52w_high":       info.get("fiftyTwoWeekHigh"),
        "52w_low":        info.get("fiftyTwoWeekLow"),
        "pe_ratio":       info.get("trailingPE"),
        "pb_ratio":       info.get("priceToBook"),
        "ps_ratio":       info.get("priceToSalesTrailing12Months"),
        "ev_ebitda":      info.get("enterpriseToEbitda"),
        "eps_ttm":        info.get("trailingEps"),
        "eps_growth":     info.get("earningsGrowth"),
        "revenue_growth": info.get("revenueGrowth"),
        "profit_margin":  info.get("profitMargins"),
        "roe":            info.get("returnOnEquity"),
        "beta":           info.get("beta"),
        "dividend_yield": info.get("dividendYield"),
    }


def run():
    os.makedirs(PRICES_DIR, exist_ok=True)

    all_tickers  = WATCHLIST + BENCHMARKS
    fundamentals = {}
    skipped      = []

    print(f"\n  pulling {len(all_tickers)} tickers  ({HISTORY_PERIOD} of daily closes)\n")

    for i, ticker in enumerate(all_tickers):
        print(f"  [{i+1}/{len(all_tickers)}]  {ticker:<12}", end=" ", flush=True)

        closes = pull_prices(ticker)
        if closes is None:
            skipped.append(ticker)
            continue

        closes.to_csv(price_path(ticker))
        print(f"prices saved ({len(closes)} rows)", end="   ", flush=True)

        if not ticker.startswith("^"):
            time.sleep(1)
            fundamentals[ticker] = pull_fundamentals(ticker)
            print("fundamentals saved")
        else:
            print("index, no fundamentals")

        if i < len(all_tickers) - 1:
            time.sleep(2)

    fund_path = os.path.join(DATA_DIR, "fundamentals.json")
    with open(fund_path, "w") as f:
        json.dump(fundamentals, f, indent=2)

    print(f"\n  prices       -> {PRICES_DIR}/")
    print(f"  fundamentals -> {fund_path}")
    if skipped:
        print(f"  skipped: {', '.join(skipped)}")
    print()


if __name__ == "__main__":
    run()

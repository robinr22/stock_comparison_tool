#handles all data reading from local files
#no API calls to yfinance here, everything comes from what download_data.py saved

import os
import json
import sys

import pandas as pd


DATA_DIR   = "data"
PRICES_DIR = os.path.join(DATA_DIR, "prices")


def price_path(ticker):
    #^ is not valid in filenames on Windows
    return os.path.join(PRICES_DIR, ticker.replace("^", "IDX_") + ".csv")


def available_tickers():
    #reads what CSVs are actually on disk instead of a hardcoded list
    #this way adding a ticker to download_data.py is enough, no changes needed here
    if not os.path.isdir(PRICES_DIR):
        return []
    tickers = []
    for fname in sorted(os.listdir(PRICES_DIR)):
        if fname.endswith(".csv"):
            ticker = fname[:-4].replace("IDX_", "^")
            tickers.append(ticker)
    return tickers


def check_data_folder():
    #called before any read to give a clear error if the user forgot to download
    if not os.path.isdir(PRICES_DIR):
        print("  data/ folder not found -- run download_data.py first")
        sys.exit(1)


def load_fund_file():
    #loads the full fundamentals dict once and returns it
    path = os.path.join(DATA_DIR, "fundamentals.json")
    if not os.path.isfile(path):
        print(f"  {path} missing -- run download_data.py to rebuild")
        sys.exit(1)
    with open(path) as f:
        return json.load(f)


def ask_for_tickers():
    #prompts the user for two tickers and validates them against what's on disk
    check_data_folder()
    all_t  = available_tickers()
    stocks = [t for t in all_t if not t.startswith("^")]
    print(f"\n  available: {', '.join(stocks)}\n")

    while True:
        t1 = input("  first ticker:   ").strip().upper()
        t2 = input("  second ticker:  ").strip().upper()

        if not t1 or not t2:
            print("  both fields required\n")
            continue
        if t1 == t2:
            print("  pick two different tickers\n")
            continue

        missing = [t for t in (t1, t2) if t not in all_t]
        if missing:
            print(f"  not in local data: {', '.join(missing)}")
            print(f"  add to WATCHLIST in download_data.py and re-run it\n")
            continue

        return t1, t2


#alias so other files can import under the old name
get_ticker_input = ask_for_tickers


def read_prices(ticker):
    # reads one ticker's CSV and returns a clean dated Series
    path = price_path(ticker)
    if not os.path.isfile(path):
        print(f"  {path} not found -- run download_data.py")
        sys.exit(1)
    s = pd.read_csv(path, index_col=0, parse_dates=True).squeeze()
    s.index = pd.to_datetime(s.index)
    s.name  = ticker
    return s


def get_fundamentals(ticker, fund_data):
    #index tickers like ^VIX don't have earnings or valuation data
    if ticker.startswith("^"):
        return {k: None for k in [
            "company_name", "sector", "industry", "current_price", "market_cap",
            "52w_high", "52w_low", "pe_ratio", "pb_ratio", "ps_ratio", "ev_ebitda",
            "eps_ttm", "eps_growth", "revenue_growth", "profit_margin",
            "roe", "beta", "dividend_yield",
        ]} | {"company_name": ticker, "sector": "Index", "industry": "Index"}

    entry = fund_data.get(ticker, {})
    keys  = [
        "company_name", "sector", "industry", "current_price", "market_cap",
        "52w_high", "52w_low", "pe_ratio", "pb_ratio", "ps_ratio", "ev_ebitda",
        "eps_ttm", "eps_growth", "revenue_growth", "profit_margin",
        "roe", "beta", "dividend_yield",
    ]
    return {k: entry.get(k) for k in keys}


def load_stocks(ticker1, ticker2):
    #loads prices and fundamentals for both tickers and aligns them to the same date range
    check_data_folder()
    fund_data = load_fund_file()

    stocks      = {}
    series_list = []

    for ticker in (ticker1, ticker2):
        print(f"  loading {ticker:<12}", end=" ", flush=True)
        closes = read_prices(ticker)
        fund   = get_fundamentals(ticker, fund_data)

        stocks[ticker] = {"prices": closes, "fundamentals": fund}
        series_list.append(closes)
        print(f"ok  ({len(closes)} rows,  "
              f"{closes.index[0].date()} - {closes.index[-1].date()})")

    #inner join keeps only dates where both series have a value
    prices_df = pd.concat(series_list, axis=1, join="inner")
    prices_df.columns = [ticker1, ticker2]

    print(f"\n  {prices_df.index[0].date()} - {prices_df.index[-1].date()}"
          f"  ({len(prices_df)} trading days)\n")

    return stocks, prices_df


if __name__ == "__main__":
    t1, t2 = ask_for_tickers()
    data, prices = load_stocks(t1, t2)
    print(prices.tail())

#calculates all metrics used in the analysis:
#performance, beta vs S&P 500, VIX correlation and stress phase behaviour

import numpy as np
import pandas as pd
from scipy import stats
from load_data import get_ticker_input, load_stocks, read_prices

TRADING_DAYS = 252  #number of trading dayss per year, standard
VIX_STRESS   = 25   #VIX threshold for stress classification
MIN_PHASE    = 5    #minimum days for a period to have a VIX over the threshold to be a stress phase


def daily_returns(prices, ticker):
    #log returns are time-additive and better behaved than simple returns
    p = prices[ticker].dropna()
    return np.log(p / p.shift(1)).dropna()


def performance(prices, ticker):
    #annualised return and volatility scaled from daily figures
    p       = prices[ticker].dropna()
    ret     = daily_returns(prices, ticker)
    ann_ret = (1 + ret.mean()) ** TRADING_DAYS - 1
    ann_vol = ret.std() * np.sqrt(TRADING_DAYS)
    return {
        "total_return": (p.iloc[-1] / p.iloc[0]) - 1,
        "ann_return":   ann_ret,
        "ann_vol":      ann_vol,
        "sharpe":       ann_ret / ann_vol if ann_vol else None,  # risk-free rate assumed 0
        "log_returns":  ret,
    }


def beta_vs_sp500(prices, ticker, sp500):
    #OLS regression of stock returns on market returns, slope = beta
    df = pd.concat([prices[ticker], sp500], axis=1, join="inner")
    df.columns = [ticker, "sp"]
    r1  = np.log(df[ticker] / df[ticker].shift(1)).dropna()
    r2  = np.log(df["sp"]   / df["sp"].shift(1)).dropna()
    idx = r1.index.intersection(r2.index)
    slope, *_ = stats.linregress(r2[idx], r1[idx])
    return slope


def vix_correlation(prices, ticker, vix):
    #pearson correlation between daily stock returns and daily VIX % changes
    ret    = daily_returns(prices, ticker)
    vix_ch = vix.pct_change().dropna()
    both   = pd.concat([ret, vix_ch], axis=1, join="inner")
    both.columns = [ticker, "vix"]
    corr, _ = stats.pearsonr(both[ticker], both["vix"])
    return corr


def find_stress_phases(vix, threshold=VIX_STRESS, min_days=MIN_PHASE):
    #finds contiguous blocks where VIX stays above the threshold for long enough
    above  = vix >= threshold
    phases = []
    start  = None
    for date, val in above.items():
        if val and start is None:
            start = date
        elif not val and start is not None:
            if len(vix[start:date]) >= min_days:
                phases.append((start, date))
            start = None
    #catch a phase that runs to the end of the data
    if start is not None and len(vix[start:]) >= min_days:
        phases.append((start, vix.index[-1]))
    return phases


def stress_drawdown(prices, ticker, start, end):
    #worst peak-to-trough decline within a given stress window
    p = prices[ticker].loc[start:end].dropna()
    if len(p) < 2:
        return None
    return ((p - p.cummax()) / p.cummax()).min()


def stress_phase_returns(prices, ticker, phases):
    #computes return and max drawdown for each stress phase
    results = []
    for start, end in phases:
        p = prices[ticker].loc[start:end].dropna()
        if len(p) < 2:
            continue
        results.append({
            "start":    start,
            "end":      end,
            "days":     len(p),
            "return":   (p.iloc[-1] / p.iloc[0]) - 1,
            "drawdown": stress_drawdown(prices, ticker, start, end),
        })
    return results


def run_analysis(ticker1, ticker2, prices):
    #load benchmark series and align to the same dates as the stock prices
    sp500 = read_prices("^GSPC").reindex(prices.index, method="ffill")
    vix   = read_prices("^VIX").reindex(prices.index,  method="ffill")

    p1 = performance(prices, ticker1)
    p2 = performance(prices, ticker2)
    b1 = beta_vs_sp500(prices, ticker1, sp500)
    b2 = beta_vs_sp500(prices, ticker2, sp500)
    c1 = vix_correlation(prices, ticker1, vix)
    c2 = vix_correlation(prices, ticker2, vix)

    phases  = find_stress_phases(vix)
    stress1 = stress_phase_returns(prices, ticker1, phases)
    stress2 = stress_phase_returns(prices, ticker2, phases)

    def avg(lst, key):
        #helper to average a metric across all stress phases
        vals = [x[key] for x in lst if x[key] is not None]
        return sum(vals) / len(vals) if vals else None

    print(f"\n  {'':12} {'total ret':>10}  {'ann. vol':>9}  {'sharpe':>7}  {'beta':>6}  {'corr/VIX':>9}")
    print(f"  {'':-<58}")
    for t, p, b, c in [(ticker1, p1, b1, c1), (ticker2, p2, b2, c2)]:
        print(f"  {t:<12} {p['total_return']*100:>9.1f}%  "
              f"{p['ann_vol']*100:>8.1f}%  "
              f"{p['sharpe']:>7.2f}  "
              f"{b:>6.2f}  "
              f"{c:>9.2f}")

    print(f"\n  stress phases found (VIX >= {VIX_STRESS}):  {len(phases)}")
    for s, e in phases:
        print(f"    {s.strftime('%b %Y')} - {e.strftime('%b %Y')}")

    print(f"\n  avg return during stress phases:")
    for t, s in [(ticker1, stress1), (ticker2, stress2)]:
        a = avg(s, "return")
        d = avg(s, "drawdown")
        print(f"  {t:<12}  return {a*100:+.1f}%   max drawdown {d*100:.1f}%")
    print()

    return {
        "p1": p1, "p2": p2,
        "b1": b1, "b2": b2,
        "c1": c1, "c2": c2,
        "sp500":   sp500,
        "vix":     vix,
        "phases":  phases,
        "stress1": stress1,
        "stress2": stress2,
    }


if __name__ == "__main__":
    t1, t2 = get_ticker_input()
    _, prices = load_stocks(t1, t2)
    run_analysis(t1, t2, prices)

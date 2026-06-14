#Stock Comparison Tool

A Python tool to compare two stocks against each other and the S&P 500, with a focus on how they behave during periods of market stress.

Built by Maximilian Zschokke, Vincent von Schulthess and Robin Reinhart.

#What it does

You pick two stock tickers and the tool calculates the following over a 10-year period:

- Total return, annualised volatility and Sharpe ratio for both stocks
- Beta vs the S&P 500 (how much the stock moves relative to the market)
- Correlation with daily VIX moves (how sensitive the stock is to fear spikes)
- All stress phases in the data (periods where the VIX stayed above 25 for at least 5 consecutive days)
- For each stress phase: the return and max drawdown of both stocks

The output is a terminal summary and a three-panel chart saved as a PNG file.

#note on the data

We originally fetched everything live from Yahoo Finance using the `yfinance` library. In practice this caused problems, after one or two runs the API started rate-limiting requests and returning empty data. To get around this we split the process into two steps: `download_data.py` runs once and saves everything locally as CSV files, and the rest of the tool reads only from those local files. This way the analysis always runs reliably with no internet connection needed.

#Project files

| File | What it does |

| `download_data.py`| Downloads 10 years of daily prices and fundamentals from Yahoo Finance and saves them locally. Run this once. |
| `load_data.py` |Reads the local CSV files. Automatically detects which tickers are available based on what is in the data folder. |
| `analyse.py` | Calculates all the metrics (performance, beta, VIX correlation and the stress phase analysis). |
| `recommendation.py` | Entry point. Asks for two tickers, runs the analysis, prints a summary and saves the chart. |

#How to run it

Install dependencies:

-pip install yfinance pandas numpy matplotlib scipy


Download the data (only needed once, or to refresh):

-python3 download_data.py

This takes about a minute and saves price CSVs to `data/prices/` and fundamentals to `data/fundamentals.json`.

Run the analysis:

-python3 recommendation.py

--> A pre-downloaded data/ folder is included in the repository, so you can skip this step and run recommendation.py directly if you just want to try it out.

#Available tickers

`AAPL` `GLD` `GOOGL` `GS` `JNJ` `META` `MSFT` `NESN.SW` `NOVN.SW` `NVDA` `PG`

To add more tickers, add them to the `WATCHLIST` in `download_data.py` and re-run it. The tool picks them up automatically.

#Example output: GS vs JNJ (Jun 2016 – Jun 2026)

This comparison illustrates the difference between a cyclical stock (Goldman Sachs) and a defensive one (Johnson & Johnson).


               total ret   ann. vol   sharpe    beta   corr/VIX
  GS              712.5%      29.8%     0.78    1.20      -0.55
  JNJ             164.3%      18.5%     0.55    0.45      -0.28

  stress phases found (VIX >= 25):  16

  avg return during stress phases:
  GS            return +1.7%   max drawdown -8.7%
  JNJ           return +0.7%   max drawdown -5.5%


GS delivered far higher returns over the full period (+712% vs +164%) but with significantly higher volatility and a beta of 1.20 vs 0.45 for JNJ. The VIX correlation tells a similar story, GS moves much more strongly with fear spikes (-0.55) than JNJ (-0.28). During stress phases GS also suffered deeper drawdowns on average (-8.7% vs -5.5%), confirming that the higher long-term return came with meaningfully more risk in turbulent markets.

The chart shows the full price history with VIX overlay (top), returns per stress phase (bottom left), and max drawdowns per stress phase (bottom right). Red shading marks all periods where the VIX exceeded 25.



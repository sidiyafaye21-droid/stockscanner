import yfinance as yf
import pandas as pd
import numpy as np
import time
import requests
from bs4 import BeautifulSoup

# ====================================
#  STEP 1 — Fetch All Stock Tickers
# ====================================
def get_all_tickers():
    tickers = set()

    # Use headers to avoid getting blocked
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        # --- NASDAQ-100 tickers ---
        url = "https://en.wikipedia.org/wiki/NASDAQ-100"
        html = requests.get(url, headers=headers).text
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table", {"class": "wikitable"})
        if table:
            for row in table.find_all("tr")[1:]:
                cols = row.find_all("td")
                if len(cols) > 1:
                    tickers.add(cols[1].text.strip())
        print(f"✅ Pulled {len(tickers)} NASDAQ tickers")
    except Exception as e:
        print(f"⚠️ NASDAQ fetch failed: {e}")

    try:
        # --- S&P 500 tickers ---
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        html = requests.get(url, headers=headers).text
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table", {"class": "wikitable"})
        if table:
            for row in table.find_all("tr")[1:]:
                cols = row.find_all("td")
                if cols:
                    tickers.add(cols[0].text.strip())
        print(f"✅ Total combined tickers: {len(tickers)}")
    except Exception as e:
        print(f"⚠️ S&P 500 fetch failed: {e}")

    # Fallback if both fail
    if not tickers:
        print("⚠️ Wikipedia fetch failed, loading fallback tickers...")
        tickers = {"AAPL", "MSFT", "TSLA", "NVDA", "GOOGL", "AMZN", "META", "JPM", "BAC", "V", "KO", "PEP"}

    return sorted(list(tickers))


# ====================================
#  STEP 2 — Compute Stock Health Score
# ====================================
def get_stock_score(symbol):
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period="1mo", interval="1d")
        info = stock.info

        if data.empty:
            return None

        latest_close = data["Close"].iloc[-1]
        avg_close = data["Close"].mean()
        momentum = ((latest_close - avg_close) / avg_close) * 100

        pe = info.get("trailingPE", np.nan)
        peg = info.get("pegRatio", np.nan)
        debt_eq = info.get("debtToEquity", np.nan)
        profit_margin = info.get("profitMargins", np.nan)

        score = 0
        if not np.isnan(momentum): score += np.clip(momentum + 10, 0, 20)
        if not np.isnan(pe): score += np.clip(50 / pe, 0, 20)
        if not np.isnan(peg): score += np.clip(20 / peg, 0, 20)
        if not np.isnan(profit_margin): score += np.clip(profit_margin * 100, 0, 20)
        if not np.isnan(debt_eq): score += np.clip(10 - (debt_eq / 50), 0, 20)

        return round(score, 2)
    except Exception:
        return None


# ====================================
#  STEP 3 — Run Continuous Engine Loop
# ====================================
tickers = get_all_tickers()
print(f"✅ Loaded {len(tickers)} tickers total")

while True:
    results = []
    for i, symbol in enumerate(tickers[:100]):  # keep limit for now
        score = get_stock_score(symbol)
        if score is not None:
            results.append({"Symbol": symbol, "Score": score})
            print(f"{i+1}/{len(tickers)} {symbol}: {score}")

    df = pd.DataFrame(results)
    df.to_csv("live_stock_scores.csv", index=False)
    print(f"\n✅ Updated {len(results)} stocks. Waiting 5 min before next cycle.\n")

    time.sleep(300)
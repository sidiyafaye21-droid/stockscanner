import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import datetime
import requests
import os
import json

# ====================================
#  Load Data
# ====================================
@st.cache_data
def load_scores():
    try:
        df = pd.read_csv("live_stock_scores.csv")
        return df
    except FileNotFoundError:
        return pd.DataFrame(columns=["Symbol", "Score"])

# ====================================
#  Helper: Get stock info
# ====================================
@st.cache_data
def get_stock_details(symbol):
    stock = yf.Ticker(symbol)
    info = stock.info
    hist = stock.history(period="1mo", interval="1d")
    return info, hist

# ====================================
#  Sidebar Navigation
# ====================================
st.sidebar.title("📊 Navigation")
tab = st.sidebar.radio("Go to:", [
    "Live Scoreboard",
    "Stock Deep Dive",
    "Market Sentiment Radar",
    "Smart DCA Engine",
    "Insider & Macro Watch",
    "Global Economic Dashboard"
])

# ====================================
#  TAB 1: LIVE SCOREBOARD
# ====================================
if tab == "Live Scoreboard":
    st.title("💹 Live Stock Scoreboard")

    df = load_scores()
    if df.empty:
        st.warning("No data yet. Run the engine.py script to populate scores.")
    else:
        # Add sectors via yfinance dynamically
        st.write("🔄 Fetching sector info... (this updates live)")

        df["Sector"] = None
        for i, sym in enumerate(df["Symbol"]):
            try:
                info = yf.Ticker(sym).info
                df.loc[i, "Sector"] = info.get("sector", "Unknown")
            except:
                df.loc[i, "Sector"] = "Unknown"

        # Dropdown filter
        sectors = ["All"] + sorted(df["Sector"].dropna().unique().tolist())
        selected_sector = st.selectbox("Select Sector:", sectors)

        if selected_sector != "All":
            df = df[df["Sector"] == selected_sector]

        # Search box
        search = st.text_input("🔍 Search by Symbol:")
        if search:
            df = df[df["Symbol"].str.contains(search.upper(), na=False)]

        # Color by score
        def color_score(val):
            if val >= 75:
                color = "#00FF00"  # Green
            elif val >= 50:
                color = "#FFFF00"  # Yellow
            else:
                color = "#FF4C4C"  # Red
            return f"background-color: {color}; color: black;"

        st.dataframe(df.style.applymap(color_score, subset=["Score"]))

        st.info("✅ Click a stock symbol on the left sidebar → 'Stock Deep Dive' to view full analysis.")

# ====================================
#  TAB 2: STOCK DEEP DIVE
# ====================================
if tab == "Stock Deep Dive":
    st.title("🔍 Stock Deep Dive")

    symbol = st.text_input("Enter Stock Symbol (e.g. AAPL, TSLA, MSFT):").upper()

    if symbol:
        info, hist = get_stock_details(symbol)

        # --- Company Overview ---
        st.header(f"{info.get('shortName', symbol)}")
        st.write(f"**Sector:** {info.get('sector', 'N/A')}")
        st.write(f"**Industry:** {info.get('industry', 'N/A')}")
        st.write(f"**Website:** {info.get('website', 'N/A')}")
        st.write(f"**Country:** {info.get('country', 'N/A')}")
        st.write(f"**Summary:** {info.get('longBusinessSummary', 'N/A')}")

        # --- Financial Metrics ---
        st.subheader("📈 Key Financial Metrics")
        metrics = {
            "P/E Ratio": info.get("trailingPE"),
            "PEG Ratio": info.get("pegRatio"),
            "Profit Margin": info.get("profitMargins"),
            "Operating Margin": info.get("operatingMargins"),
            "Gross Margins": info.get("grossMargins"),
            "Return on Assets": info.get("returnOnAssets"),
            "Return on Equity": info.get("returnOnEquity"),
            "Debt/Equity": info.get("debtToEquity"),
            "Free Cash Flow": info.get("freeCashflow"),
        }

        df_metrics = pd.DataFrame(list(metrics.items()), columns=["Metric", "Value"])
        st.dataframe(df_metrics)

        # --- Price Chart ---
        st.subheader("📊 Recent 1-Month Trend")
        st.line_chart(hist["Close"])

        # --- Quick Insight ---
        if info.get("trailingPE") and info.get("profitMargins"):
            st.success(f"🧠 {symbol} shows a P/E of {info['trailingPE']:.2f} and profit margin of {info['profitMargins']*100:.1f}%.")
        
        # ====================================
#  TAB 3: MARKET SENTIMENT RADAR
# ====================================
if tab == "Market Sentiment Radar":
    st.title("🧭 Market Sentiment Radar")
    st.write("Monitor real-time fear, greed, and market energy levels.")

    # --- 1. Get VIX Index Data ---
    st.subheader("📈 Volatility Index (VIX)")
    vix = yf.Ticker("^VIX")
    vix_hist = vix.history(period="1mo", interval="1d")

    if not vix_hist.empty:
        st.line_chart(vix_hist["Close"])
        latest_vix = vix_hist["Close"].iloc[-1]
        st.write(f"**Current VIX:** {latest_vix:.2f}")
        if latest_vix > 30:
            st.error("😨 Extreme Fear in the market — possible buy zone.")
        elif latest_vix > 20:
            st.warning("😟 Elevated fear — watch closely.")
        else:
            st.success("😌 Calm markets — possible profit-taking zone.")
    else:
            st.write("⚠️ VIX data not available right now.")

    st.subheader("🧠 Fear & Greed Index (Auto Source)")
    try:
        fg_url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        fg_data = requests.get(fg_url, timeout=5).json()
        latest_fg = fg_data["fear_and_greed"]["score"]
        label = fg_data["fear_and_greed"]["rating"]
        source_used = "CNN"
    except Exception:
        try:
            alt_url = "https://api.alternative.me/fng/?limit=1&format=json"
            alt_data = requests.get(alt_url, timeout=5).json()
            latest_fg = int(alt_data["data"][0]["value"])
            label = alt_data["data"][0]["value_classification"]
            source_used = "Alternative.me"
        except Exception:
            latest_fg = 50
            label = "Neutral"
            source_used = "Default"

    st.metric("Fear & Greed Score", f"{latest_fg}/100", f"{label} ({source_used})")

    # --- Share Fear & Greed globally ---
    st.session_state["latest_fg"] = latest_fg

    # --- 3. Market Headlines ---
    st.subheader("📰 Market Headlines (CNBC Snapshot)")
    try:
        headlines_url = "https://www.cnbc.com/world/?region=world"
        page = requests.get(headlines_url, headers={"User-Agent": "Mozilla/5.0"})
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(page.text, "html.parser")
        headlines = [h.text.strip() for h in soup.select("a.Card-title")][:5]
        for h in headlines:
            st.write(f"• {h}")
    except Exception:
        st.write("⚠️ Could not load headlines right now.")
        # --- Share Fear & Greed globally ---
if "latest_fg" in locals():
    st.session_state["latest_fg"] = latest_fg
else:
    st.session_state["latest_fg"] = 50  # default neutral

    # --- 4. Summary / Interpretation ---
st.subheader("💬 Market Mood Summary")

# Default placeholders if API fails
try:
    fg_value = latest_fg
except NameError:
    fg_value = 50  # neutral placeholder

try:
    vix_value = latest_vix
except NameError:
    vix_value = 20  # calm market placeholder

# Sentiment logic
if vix_value > 30 or fg_value < 25:
    st.error("🔥 Market in FEAR phase — best DCA entry window approaching.")
elif 25 <= fg_value <= 60:
    st.warning("😐 Neutral sentiment — watch technicals for confirmation.")
else:
    st.success("🚀 Greed phase — take profits or tighten stop losses.")
   
# ==========================================
# TAB 4: SMART DCA ENGINE – FULL SIMULATOR (Investor AI Mode)
# ==========================================
if tab == "Smart DCA Engine":
    import yfinance as yf
    import pandas as pd
    import datetime, json, os, requests
    import matplotlib.pyplot as plt
    import streamlit as st

    st.title("💎 Smart DCA & Stock Simulator")
    st.caption("Live-priced trading simulator with AI-style market logic, insider sentiment, and macro radar.")

    SAVE_FILE = "portfolio_data.json"

    # ---------- LOAD SAVED DATA ----------
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                saved = json.load(f)
            st.session_state.cash_balance = saved.get("cash_balance", 100000.0)
            st.session_state.portfolio = saved.get("portfolio", {})
            st.session_state.history = saved.get("history", [])
            st.session_state.trade_log = pd.DataFrame(saved.get("trade_log", []))
            st.toast("💾 Portfolio data loaded successfully.")
        except Exception:
            st.warning("Couldn't load portfolio data. Starting fresh.")

    # ---------- INITIAL STATE ----------
    if "cash_balance" not in st.session_state:
        st.session_state.cash_balance = 100000.0
    if "portfolio" not in st.session_state:
        st.session_state.portfolio = {}
    if "history" not in st.session_state:
        st.session_state.history = []
    if "trade_log" not in st.session_state:
        st.session_state.trade_log = pd.DataFrame(
            columns=["Date", "Action", "Ticker", "Shares", "Price", "Total", "Cash_After"]
        )

    # ---------- INPUTS ----------
    ticker = st.text_input("🔍 Enter stock symbol", "AAPL").upper()
    invest_amount = st.number_input("💰 Amount per trade ($)", value=1000.0, step=100.0)
    action = st.radio("Trade Action", ["BUY", "SELL", "HOLD"])
    range_days = st.slider("📆 Price history (days)", 30, 365, 180)

    # ---------- FETCH LIVE DATA ----------
    data = yf.Ticker(ticker)
    hist = data.history(period=f"{range_days}d")
    try:
        current_price = float(data.info.get("regularMarketPrice", hist["Close"].iloc[-1]))
        st.metric("Current Price", f"${current_price:,.2f}")
    except Exception:
        current_price = 0
        st.error("Couldn't fetch live price.")

    # ---------- MOVING AVERAGES ----------
    if not hist.empty:
        hist["MA50"] = hist["Close"].rolling(50).mean()
        hist["MA200"] = hist["Close"].rolling(200).mean()
        ma50, ma200 = hist["MA50"].iloc[-1], hist["MA200"].iloc[-1]
        trend = "Bullish 📈" if ma50 > ma200 else "Bearish 📉"
        st.info(f"Trend Signal: **{trend}**  (MA50: {ma50:.2f}, MA200: {ma200:.2f})")

    # ---------- EXECUTE TRADE ----------
    if st.button("🚀 Execute Trade"):
        if current_price == 0:
            st.error("No valid price data.")
        else:
            today = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if action == "BUY":
                if st.session_state.cash_balance >= invest_amount:
                    shares = invest_amount / current_price
                    st.session_state.cash_balance -= invest_amount
                    p = st.session_state.portfolio.get(ticker, {"shares": 0, "avg_price": 0})
                    total_cost = p["shares"] * p["avg_price"] + invest_amount
                    total_shares = p["shares"] + shares
                    p["avg_price"] = total_cost / total_shares
                    p["shares"] = total_shares
                    st.session_state.portfolio[ticker] = p
                    st.success(f"✅ Bought {shares:.3f} shares of {ticker} at ${current_price:.2f}")
                else:
                    st.error("Insufficient cash.")

            elif action == "SELL":
                if ticker in st.session_state.portfolio:
                    p = st.session_state.portfolio[ticker]
                    sell_value = p["shares"] * current_price
                    st.session_state.cash_balance += sell_value
                    del st.session_state.portfolio[ticker]
                    st.success(f"💰 Sold all {p['shares']:.3f} shares for ${sell_value:,.2f}")
                else:
                    st.warning("You don't own that stock.")

            else:
                st.info("No trade executed.")

            # Record trade
            new_trade = pd.DataFrame([{
                "Date": today,
                "Action": action,
                "Ticker": ticker,
                "Shares": round(invest_amount / current_price, 3) if action == "BUY" else 0,
                "Price": current_price,
                "Total": invest_amount if action == "BUY" else sell_value if action == "SELL" else 0,
                "Cash_After": st.session_state.cash_balance
            }])
            st.session_state.trade_log = pd.concat([st.session_state.trade_log, new_trade], ignore_index=True)

    # ---------- PORTFOLIO SUMMARY ----------
    st.divider()
    st.subheader("📊 Portfolio Overview")
    total_value = 0
    for sym, p in st.session_state.portfolio.items():
        try:
            latest = yf.Ticker(sym).history(period="1d")["Close"].iloc[-1]
            pos_val = p["shares"] * latest
            gain = (latest - p["avg_price"]) / p["avg_price"] * 100
            total_value += pos_val
            st.write(f"**{sym}** — {p['shares']:.3f} shares @ ${p['avg_price']:.2f} → "
                     f"Value ${pos_val:,.2f} ({gain:+.2f}%)")
        except Exception:
            pass

    net_worth = total_value + st.session_state.cash_balance
    st.metric("💰 Cash Balance", f"${st.session_state.cash_balance:,.2f}")
    st.metric("📈 Portfolio Value", f"${total_value:,.2f}")
    st.metric("🏦 Net Worth", f"${net_worth:,.2f}")

    # ---------- PERFORMANCE CHART ----------
    st.session_state.history.append({"time": datetime.datetime.now(), "net": net_worth})
    if len(st.session_state.history) > 1:
        hist_df = pd.DataFrame(st.session_state.history)
        plt.figure(figsize=(8, 3))
        plt.plot(hist_df["time"], hist_df["net"], linewidth=2, color="gold")
        plt.title("Net Worth Over Time")
        plt.xlabel("Time")
        plt.ylabel("Value ($)")
        st.pyplot(plt)

    # ---------- AI STRATEGY RECOMMENDER ----------
    st.divider()
    st.subheader("🧠 Market Strategy Advisor")
    suggestion = ""
    if ma50 > ma200:
        suggestion = "📈 Market momentum is positive. Consider steady DCA into Tech/AI leaders (AAPL, NVDA, MSFT)."
    elif ma50 < ma200:
        suggestion = "⚠️ Downtrend forming. Accumulate defensive stocks (XOM, JNJ) or increase cash position."
    if net_worth < 90000:
        suggestion += " Portfolio drawdown >10%. Rebalance or cut weak tickers."
    st.info(suggestion or "Neutral setup — hold steady until clear signal.")

    # ---------- MARKET & MACRO FEED ----------
    st.divider()
    st.subheader("🌐 Macro & Market Pulse")
    try:
        fred_api = "https://api.stlouisfed.org/fred/series/observations"
        key = "YOUR_FRED_KEY"
        gdp = requests.get(f"{fred_api}?series_id=GDP&api_key={key}&file_type=json").json()
        if "observations" in gdp:
            st.success("GDP data active — Macro feed running.")
    except Exception:
        st.warning("Macro data feed offline.")

    # ---------- TRADE LOG ----------
    st.divider()
    st.subheader("🧾 Trade Log")
    st.dataframe(st.session_state.trade_log.sort_values("Date", ascending=False), use_container_width=True)
        # ---------- SAVE ----------
    save_data = {
        "cash_balance": st.session_state.cash_balance,
        "portfolio": st.session_state.portfolio,
        # convert datetimes into strings for JSON compatibility
        "history": [
            {"time": str(entry["time"]), "net": entry["net"]}
            for entry in st.session_state.history
        ],
        "trade_log": st.session_state.trade_log.to_dict(orient="records"),
    }

    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(save_data, f, indent=2)
        st.toast("✅ Data saved successfully.")
    except Exception as e:
        st.warning(f"Couldn't save portfolio data: {e}")
# ====================================
#  TAB 5: INSIDER & MACRO WATCH
# ====================================
if tab == "Insider & Macro Watch":
    st.title("🕵️ Insider & Macro Watch")
    st.write("Track insider buying/selling, macroeconomic indicators, and key U.S. market signals.")

    api_key = "d51lmphr01qiitupk3j0d51lmphr01qiitupk3jg"

    # --- 1️⃣ Insider Lookup by Symbol ---
    st.subheader("📊 Insider Transactions (Lookup)")
    symbol = st.text_input("Enter a stock symbol (e.g. AAPL, NVDA, TSLA):").upper()

    if symbol:
        try:
            url = f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={symbol}&token={api_key}"
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json().get("data", [])
                if data:
                    df = pd.DataFrame(data)
                    df = df[["name", "symbol", "transactionCode", "share", "transactionPrice", "transactionDate"]]
                    df.columns = ["Name", "Symbol", "Type", "Shares", "Price", "Date"]
                    st.dataframe(df.head(10))
                else:
                    st.warning("No recent insider transactions found.")
            else:
                st.error("Failed to fetch data from Finnhub. Check API key or connection.")
        except Exception as e:
            st.error(f"Error fetching insider data: {e}")

    # --- 2️⃣ Auto Feed: Top Insider Activity ---
    st.subheader("🔥 Top Insider Buys & Sells (Auto Feed)")

    tickers = ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL", "META", "NFLX", "AMD", "INTC"]
    combined_data = []

    for symbol in tickers:
        url = f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={symbol}&token={api_key}"
        try:
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json().get("data", [])
                for d in data[:3]:  # Get latest 3 insider trades per stock
                    combined_data.append({
                        "Symbol": symbol,
                        "Name": d.get("name", ""),
                        "Transaction": d.get("transactionCode", ""),
                        "Shares": d.get("share", ""),
                        "Price": d.get("transactionPrice", ""),
                        "Date": d.get("transactionDate", "")
                    })
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")

    if combined_data:
        df_insiders = pd.DataFrame(combined_data)
        df_insiders["Shares"] = pd.to_numeric(df_insiders["Shares"], errors="coerce")
        df_insiders = df_insiders.sort_values(by="Shares", ascending=False)
        st.dataframe(df_insiders.head(15))
    else:
        st.warning("No insider data found across top tickers.")

    # --- 3️⃣ Placeholder for Next: Macroeconomic Indicators ---
    st.subheader("📈 Macroeconomic Indicators (Coming Next)")
    st.info("GDP growth, unemployment rate, federal debt, and interest rate data coming soon.")
    # ====================================
#  TAB 6: GLOBAL ECONOMIC DASHBOARD (FRED Edition)
# ====================================
if tab == "Global Economic Dashboard":
    st.title("🌎 Global Economic Dashboard (FRED Live)")
    st.write("Live U.S. economic indicators pulled directly from the Federal Reserve (FRED API).")

    fred_key = "779ee3d6f6203db4e7c78e40891d210b"  

    # --- Function to fetch FRED series ---
    def get_fred_data(series_id):
        url = f"https://api.stlouisfed.org/fred/series/observations?series_id={series_id}&api_key={fred_key}&file_type=json"
        r = requests.get(url).json()
        if "observations" in r:
            df = pd.DataFrame(r["observations"])
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df["date"] = pd.to_datetime(df["date"])
            return df
        return pd.DataFrame()

    # --- GDP (Quarterly) ---
    st.subheader("📈 U.S. GDP Growth (Quarterly)")
    gdp = get_fred_data("A191RL1Q225SBEA")
    if not gdp.empty:
        st.line_chart(gdp.set_index("date")["value"])
        st.write(f"**Latest GDP Growth:** {gdp['value'].iloc[-1]:.2f}%")
    else:
        st.warning("GDP data unavailable.")

    # --- Inflation (CPI YoY) ---
    st.subheader("🔥 Inflation (CPI Year-over-Year)")
    cpi = get_fred_data("CPIAUCSL")
    if not cpi.empty:
        cpi["YoY"] = cpi["value"].pct_change(12) * 100
        st.line_chart(cpi.set_index("date")["YoY"])
        st.write(f"**Latest CPI YoY:** {cpi['YoY'].iloc[-1]:.2f}%")
    else:
        st.warning("CPI data unavailable.")

    # --- Unemployment Rate ---
    st.subheader("💼 Unemployment Rate")
    unemp = get_fred_data("UNRATE")
    if not unemp.empty:
        st.line_chart(unemp.set_index("date")["value"])
        st.write(f"**Current Unemployment:** {unemp['value'].iloc[-1]:.2f}%")
    else:
        st.warning("Unemployment data unavailable.")

    # --- Fed Funds Rate ---
    st.subheader("🏦 Federal Funds Rate")
    rate = get_fred_data("FEDFUNDS")
    if not rate.empty:
        st.line_chart(rate.set_index("date")["value"])
        st.write(f"**Current Fed Rate:** {rate['value'].iloc[-1]:.2f}%")
    else:
        st.warning("Rate data unavailable.")

    # --- 10Y-2Y Spread (Yield Curve) ---
    st.subheader("🚨 Yield Curve (10Y - 2Y Spread)")
    yield_spread = get_fred_data("T10Y2Y")
    if not yield_spread.empty:
        st.line_chart(yield_spread.set_index("date")["value"])
        spread = yield_spread["value"].iloc[-1]
        if spread < 0:
            st.error(f"**Inverted Yield Curve:** {spread:.2f}% → Recession Risk Elevated.")
        else:
            st.success(f"**Positive Spread:** {spread:.2f}% → Normal Curve.")
    else:
        st.warning("Yield curve data unavailable.")

    # --- Money Supply (M2) ---
    st.subheader("💵 Money Supply (M2)")
    m2 = get_fred_data("M2SL")
    if not m2.empty:
        st.line_chart(m2.set_index("date")["value"])
        st.write(f"**Latest M2:** {m2['value'].iloc[-1]:,.0f}")
    else:
        st.warning("M2 data unavailable.")

    # --- Recession Probability Summary ---
    st.subheader("📊 Recession Probability Summary")
    try:
        gdp_latest = gdp['value'].iloc[-1]
        unemp_latest = unemp['value'].iloc[-1]
        spread_latest = yield_spread['value'].iloc[-1]
        cpi_latest = cpi['YoY'].iloc[-1]

        if spread_latest < 0 or gdp_latest < 0 or unemp_latest > 5:
            st.error("🚨 High Recession Risk — Defensive Market Stance Advised.")
        elif cpi_latest > 4:
            st.warning("⚠️ Inflation pressure high — watch for Fed tightening.")
        else:
            st.success("✅ Stable Conditions — Expansion Phase Continuing.")
    except:
        st.info("Awaiting full data fetch...")
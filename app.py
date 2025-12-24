# ====================================
#  FINANCE TERMINAL 2028 — OFFICIAL V1
#  PART 1: SETUP + TAB 1 (Live Scoreboard)
# ====================================

import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import datetime
import os
import json
import sqlite3
from sqlite3 import Connection
from bs4 import BeautifulSoup

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="Finance Terminal 2028",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- STYLE ----------
st.markdown("""
    <style>
    body {
        background-color: #0e1117;
        color: #f1f1f1;
        font-family: 'Inter', sans-serif;
    }
    .stDataFrame {border-radius: 8px; overflow: hidden;}
    .metric-label {font-weight: bold;}
    </style>
""", unsafe_allow_html=True)

# ====================================
#  DATABASE / STORAGE SETUP
# ====================================
DB_PATH = "finance_terminal.db"

def get_connection() -> Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tab_name TEXT,
            data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn

conn = get_connection()

def save_to_db(tab_name, data):
    conn.execute("INSERT INTO user_data (tab_name, data) VALUES (?, ?)", (tab_name, json.dumps(data)))
    conn.commit()

def load_latest_data(tab_name):
    cursor = conn.execute("SELECT data FROM user_data WHERE tab_name = ? ORDER BY id DESC LIMIT 1", (tab_name,))
    result = cursor.fetchone()
    return json.loads(result[0]) if result else None

# ====================================
#  SIDEBAR NAVIGATION
# ====================================
st.sidebar.title("📊 Navigation")
tab = st.sidebar.radio("Go to:", [
    "Live Scoreboard",
    "Stock Deep Dive",
    "Market Sentiment Radar",
    "Smart DCA Engine",
    "Insider & Macro Watch",
    "Global Economic Dashboard",
    "Crash Course & How-To (Finance 2028 Survival)",
    "Market Strategy Advisor"
])

# ====================================
#  TAB 1: LIVE SCOREBOARD (Enhanced)
# ====================================
if tab == "Live Scoreboard":
    st.title("💹 Live Stock Scoreboard")
    st.caption("Real-time snapshot of stock strength, trends, and sectors.")

    # --- LOAD SCORE DATA ---
    @st.cache_data
    def load_scores():
        try:
            df = pd.read_csv("live_stock_scores.csv")
            return df
        except FileNotFoundError:
            return pd.DataFrame(columns=["Symbol", "Score"])

    df = load_scores()

    if df.empty:
        st.warning("No data found. Run your engine.py or data fetcher to populate scores.")
    else:
        with st.spinner("🔄 Loading sector info..."):
            df["Sector"] = None
            for i, sym in enumerate(df["Symbol"]):
                try:
                    info = yf.Ticker(sym).info
                    df.loc[i, "Sector"] = info.get("sector", "Unknown")
                except:
                    df.loc[i, "Sector"] = "Unknown"

        # --- FILTERS ---
        sectors = ["All"] + sorted(df["Sector"].dropna().unique().tolist())
        selected_sector = st.selectbox("Select Sector:", sectors)

        if selected_sector != "All":
            df = df[df["Sector"] == selected_sector]

        search = st.text_input("🔍 Search Symbol:")
        if search:
            df = df[df["Symbol"].str.contains(search.upper(), na=False)]

        # --- COLOR FUNCTION ---
        def color_score(val):
            if val >= 75:
                return "background-color: #00FF00; color: black;"
            elif val >= 50:
                return "background-color: #FFFF00; color: black;"
            else:
                return "background-color: #FF4C4C; color: white;"

        # --- DISPLAY ---
        st.dataframe(
            df.style.applymap(color_score, subset=["Score"]),
            use_container_width=True
        )

        st.info("✅ Click any stock name and open 'Stock Deep Dive' to explore it further.")

        # --- SAVE SNAPSHOT ---
        if st.button("💾 Save Current View"):
            save_to_db("Live Scoreboard", df.to_dict())
            st.success("Live scoreboard snapshot saved!")
# ====================================
#  TAB 2: STOCK DEEP DIVE (Upgraded)
# ====================================
if tab == "Stock Deep Dive":
    st.title("🔍 Stock Deep Dive")
    st.caption("Detailed analysis, metrics, and sentiment for any stock.")

    symbol = st.text_input("Enter Stock Symbol (e.g. AAPL, TSLA, MSFT):").upper()

    if symbol:
        try:
            stock = yf.Ticker(symbol)
            info = stock.info
            hist = stock.history(period="6mo", interval="1d")

            # --- COMPANY OVERVIEW ---
            st.header(f"{info.get('shortName', symbol)}")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Sector:** {info.get('sector', 'N/A')}")
                st.write(f"**Industry:** {info.get('industry', 'N/A')}")
                st.write(f"**Country:** {info.get('country', 'N/A')}")
                st.write(f"**Employees:** {info.get('fullTimeEmployees', 'N/A')}")
            with col2:
                st.write(f"**Website:** {info.get('website', 'N/A')}")
                st.write(f"**Market Cap:** {info.get('marketCap', 'N/A'):,}")
                st.write(f"**52W Range:** {info.get('fiftyTwoWeekLow', 'N/A')} - {info.get('fiftyTwoWeekHigh', 'N/A')}")
                st.write(f"**Dividend Yield:** {info.get('dividendYield', 0) * 100:.2f}%")

            # --- SUMMARY ---
            with st.expander("📄 Company Summary"):
                st.write(info.get("longBusinessSummary", "No summary available."))

            # --- PRICE CHART ---
            st.subheader("📊 6-Month Price Trend")
            st.line_chart(hist["Close"])

            # --- MOVING AVERAGES & SIGNAL ---
            hist["MA20"] = hist["Close"].rolling(20).mean()
            hist["MA50"] = hist["Close"].rolling(50).mean()
            ma20, ma50 = hist["MA20"].iloc[-1], hist["MA50"].iloc[-1]
            if ma20 > ma50:
                st.success(f"📈 Short-term trend is Bullish (MA20: {ma20:.2f} > MA50: {ma50:.2f})")
            else:
                st.error(f"📉 Short-term trend is Bearish (MA20: {ma20:.2f} < MA50: {ma50:.2f})")

            # --- FINANCIAL METRICS ---
            st.subheader("💰 Key Financial Metrics")
            metrics = {
                "P/E Ratio": info.get("trailingPE"),
                "PEG Ratio": info.get("pegRatio"),
                "Profit Margin": info.get("profitMargins"),
                "Operating Margin": info.get("operatingMargins"),
                "Return on Equity": info.get("returnOnEquity"),
                "Debt/Equity": info.get("debtToEquity"),
                "Free Cash Flow": info.get("freeCashflow"),
            }
            df_metrics = pd.DataFrame(list(metrics.items()), columns=["Metric", "Value"])
            st.dataframe(df_metrics, use_container_width=True)

            # --- NEWS FEED ---
            st.subheader("📰 Latest Company News")
            try:
                url = f"https://query1.finance.yahoo.com/v1/finance/search?q={symbol}"
                res = requests.get(url)
                if res.status_code == 200:
                    articles = res.json().get("news", [])
                    if articles:
                        for a in articles[:5]:
                            st.markdown(f"**[{a['title']}]({a['link']})** — {a.get('publisher', '')}")
                    else:
                        st.info("No recent news found.")
                else:
                    st.warning("Unable to fetch news.")
            except:
                st.info("Couldn’t load news feed.")

            # --- SAVE SNAPSHOT ---
            if st.button("💾 Save Stock Snapshot"):
                save_to_db("Stock Deep Dive", info)
                st.success(f"Saved snapshot for {symbol}.")

        except Exception as e:
            st.error(f"⚠️ Error loading stock data: {e}")

# ====================================
#  TAB 3: MARKET SENTIMENT RADAR (Refreshed)
# ====================================
if tab == "Market Sentiment Radar":
    st.title("🧭 Market Sentiment Radar")
    st.caption("Track fear, volatility, and overall market psychology.")

    # --- VIX DATA ---
    st.subheader("📈 Volatility Index (VIX)")
    vix = yf.Ticker("^VIX")
    vix_hist = vix.history(period="1mo", interval="1d")

    if not vix_hist.empty:
        st.line_chart(vix_hist["Close"])
        latest_vix = vix_hist["Close"].iloc[-1]
        st.metric("VIX Index", f"{latest_vix:.2f}")
    else:
        latest_vix = 20
        st.warning("⚠️ Could not load VIX data.")

    # --- FEAR & GREED INDEX ---
    st.subheader("🧠 Fear & Greed Index")
    try:
        fg_url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        fg_data = requests.get(fg_url, timeout=5).json()
        fg_score = fg_data["fear_and_greed"]["score"]
        fg_label = fg_data["fear_and_greed"]["rating"]
        st.metric("Fear & Greed Score", f"{fg_score}/100", fg_label)
    except Exception:
        st.warning("Could not fetch Fear & Greed Index. Defaulting to Neutral.")
        fg_score, fg_label = 50, "Neutral"

    # --- MARKET MOOD SUMMARY ---
    st.subheader("💬 Sentiment Summary")
    if fg_score < 25 or latest_vix > 30:
        st.error("😨 Market in FEAR phase — accumulation opportunity forming.")
    elif 25 <= fg_score <= 60:
        st.warning("😐 Neutral — sideways movement expected.")
    else:
        st.success("🚀 Greed phase — take profits cautiously.")

    # --- MARKET HEADLINES ---
    st.subheader("📰 Top Headlines (CNBC Snapshot)")
    try:
        headlines_url = "https://www.cnbc.com/world/?region=world"
        page = requests.get(headlines_url, headers={"User-Agent": "Mozilla/5.0"})
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(page.text, "html.parser")
        headlines = [h.text.strip() for h in soup.select("a.Card-title")][:5]
        for h in headlines:
            st.write(f"• {h}")
    except Exception:
        st.info("Unable to load live headlines right now.")

    # --- SAVE SENTIMENT SNAPSHOT ---
    if st.button("💾 Save Sentiment Snapshot"):
        snapshot = {"VIX": latest_vix, "FearGreed": fg_score, "Label": fg_label}
        save_to_db("Market Sentiment Radar", snapshot)
        st.success("Sentiment data saved.")
# ==========================================
# TAB 4: SMART DCA ENGINE — FULL SIMULATOR (AI TRADING LAB)
# ==========================================
if tab == "Smart DCA Engine":
    import matplotlib.pyplot as plt

    st.title("💎 Smart DCA & Stock Simulator")
    st.caption("Your AI-style investment sandbox — live market data, fake cash, real learning.")

    SAVE_FILE = "portfolio_data.json"

    # ---------- LOAD / RESTORE ----------
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                saved = json.load(f)
            st.session_state.cash_balance = saved.get("cash_balance", 100000.0)
            st.session_state.portfolio = saved.get("portfolio", {})
            st.session_state.history = saved.get("history", [])
            st.session_state.trade_log = pd.DataFrame(saved.get("trade_log", []))
            st.toast("💾 Portfolio loaded successfully.")
        except:
            st.warning("Couldn't load portfolio data, starting fresh.")

    # ---------- DEFAULT STATES ----------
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

    # ---------- FETCH DATA ----------
    data = yf.Ticker(ticker)
    hist = data.history(period=f"{range_days}d")
    try:
        current_price = float(data.info.get("regularMarketPrice", hist["Close"].iloc[-1]))
        st.metric("Current Price", f"${current_price:,.2f}")
    except:
        current_price = 0
        st.error("Couldn't fetch price.")

    # ---------- ANALYTICS ----------
    if not hist.empty:
        hist["MA50"] = hist["Close"].rolling(50).mean()
        hist["MA200"] = hist["Close"].rolling(200).mean()
        ma50, ma200 = hist["MA50"].iloc[-1], hist["MA200"].iloc[-1]
        trend = "Bullish 📈" if ma50 > ma200 else "Bearish 📉"
        st.info(f"Trend Signal: **{trend}** (MA50: {ma50:.2f} | MA200: {ma200:.2f})")
    # ---- SIGNAL STRENGTH ----
    if not hist.empty and not pd.isna(ma50) and not pd.isna(ma200):
        diff = ((ma50 - ma200) / ma200) * 100  # percentage difference
        if diff > 10:
            st.success(f"🟢 Strong Bullish Momentum (+{diff:.2f}%)")
        elif diff > 3:
            st.info(f"🟩 Mild Bullish (+{diff:.2f}%)")
        elif diff < -10:
            st.error(f"🔴 Strong Bearish Momentum ({diff:.2f}%)")
        elif diff < -3:
             st.warning(f"🟠 Mild Bearish ({diff:.2f}%)")
        else:
            st.write(f"⚪ Neutral Momentum ({diff:.2f}%)")    
    # ---------- EXECUTE TRADES ----------
    if st.button("🚀 Execute Trade"):
        if current_price == 0:
            st.error("Invalid price data.")
        else:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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
                    st.error("Insufficient funds.")

            elif action == "SELL":
                if ticker in st.session_state.portfolio:
                    p = st.session_state.portfolio[ticker]
                    sell_value = p["shares"] * current_price
                    st.session_state.cash_balance += sell_value
                    del st.session_state.portfolio[ticker]
                    st.success(f"💰 Sold {p['shares']:.3f} shares for ${sell_value:,.2f}")
                else:
                    st.warning("No position to sell.")

            st.session_state.trade_log = pd.concat([
                st.session_state.trade_log,
                pd.DataFrame([{
                    "Date": now,
                    "Action": action,
                    "Ticker": ticker,
                    "Shares": round(invest_amount / current_price, 3) if action == "BUY" else 0,
                    "Price": current_price,
                    "Total": invest_amount if action == "BUY" else sell_value if action == "SELL" else 0,
                    "Cash_After": st.session_state.cash_balance
                }])
            ], ignore_index=True)

    # ---------- PORTFOLIO SUMMARY ----------
    st.divider()
    st.subheader("📊 Portfolio Overview")

    total_value = 0
    for sym, p in st.session_state.portfolio.items():
        try:
            price = yf.Ticker(sym).history(period="1d")["Close"].iloc[-1]
            value = p["shares"] * price
            gain = (price - p["avg_price"]) / p["avg_price"] * 100
            total_value += value
            st.write(f"**{sym}** — {p['shares']:.3f} shares @ ${p['avg_price']:.2f} → ${value:,.2f} ({gain:+.2f}%)")
        except:
            pass

    net_worth = total_value + st.session_state.cash_balance
    st.metric("💰 Cash", f"${st.session_state.cash_balance:,.2f}")
    st.metric("📈 Portfolio", f"${total_value:,.2f}")
    st.metric("🏦 Net Worth", f"${net_worth:,.2f}")

    st.session_state.history.append({"time": datetime.datetime.now(), "net": net_worth})

    if len(st.session_state.history) > 1:
        hist_df = pd.DataFrame(st.session_state.history)
        plt.figure(figsize=(8, 3))
        hist_df["time"] = pd.to_datetime(hist_df["time"])  # ensure datetime type
        plt.plot(hist_df["time"], hist_df["net"], color="gold", linewidth=2)
        plt.title("Net Worth Over Time")
        plt.xlabel("Time")
        plt.ylabel("Value ($)")
        st.pyplot(plt)

    # ---------- AI STRATEGY SUGGESTIONS ----------
    st.subheader("🧠 Market Strategy Advisor")
    advice = []
    if ma50 > ma200:
        advice.append("Market trending up — focus on Tech/AI sector leaders (AAPL, NVDA, MSFT).")
    elif ma50 < ma200:
        advice.append("Downtrend forming — DCA into energy, utilities, or gold ETFs.")
    if net_worth < 90000:
        advice.append("⚠️ 10% drawdown detected — reduce exposure or rebalance to stable assets.")
    if not advice:
        advice.append("Neutral outlook — hold positions, monitor sentiment.")
    st.info("\n".join(advice))

    # ---------- SAVE ----------
    save_data = {
        "cash_balance": st.session_state.cash_balance,
        "portfolio": st.session_state.portfolio,
        "history": [{"time": str(x["time"]), "net": x["net"]} for x in st.session_state.history],
        "trade_log": st.session_state.trade_log.to_dict(orient="records")
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(save_data, f, indent=2)
    st.toast("✅ Data saved successfully.")

# ====================================
#  TAB 5: INSIDER & MACRO WATCH (Enhanced)
# ====================================
if tab == "Insider & Macro Watch":
    st.title("🕵️ Insider & Macro Watch")
    st.caption("Track where the real money’s moving — insider trades, trends, and global signals.")

    api_key = "d51lmphr01qiitupk3j0d51lmphr01qiitupk3jg"

    # --- INSIDER LOOKUP ---
    st.subheader("📊 Insider Transactions by Company")
    symbol = st.text_input("Enter Stock Symbol:", "AAPL").upper()

    if symbol:
        try:
            url = f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={symbol}&token={api_key}"
            r = requests.get(url)
            if r.status_code == 200:
                data = r.json().get("data", [])
                if data:
                    df = pd.DataFrame(data)[["name", "symbol", "transactionCode", "share", "transactionPrice", "transactionDate"]]
                    df.columns = ["Name", "Symbol", "Type", "Shares", "Price", "Date"]
                    st.dataframe(df.head(10))
                else:
                    st.warning("No recent insider transactions found.")
        except Exception as e:
            st.error(f"Error: {e}")

    # --- TOP INSIDER BUYS/SELLS ---
    st.subheader("🔥 Top Insider Activity — Major Companies")
    tickers = ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "META"]
    combo = []
    for sym in tickers:
        try:
            data = requests.get(f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={sym}&token={api_key}").json().get("data", [])
            for d in data[:3]:
                combo.append({
                    "Symbol": sym,
                    "Name": d.get("name", ""),
                    "Transaction": d.get("transactionCode", ""),
                    "Shares": d.get("share", ""),
                    "Price": d.get("transactionPrice", ""),
                    "Date": d.get("transactionDate", "")
                })
        except:
            continue
    if combo:
        df_insiders = pd.DataFrame(combo)
        df_insiders["Shares"] = pd.to_numeric(df_insiders["Shares"], errors="coerce")
        st.dataframe(df_insiders.sort_values(by="Shares", ascending=False).head(15))
    else:
        st.warning("No insider data available.")

    # --- MACRO SNAPSHOT ---
    st.subheader("🌐 Macro Economic Pulse")
    try:
        fred_url = "https://api.stlouisfed.org/fred/series/observations"
        key = "779ee3d6f6203db4e7c78e40891d210b"
        unemp = requests.get(f"{fred_url}?series_id=UNRATE&api_key={key}&file_type=json").json()
        cpi = requests.get(f"{fred_url}?series_id=CPIAUCSL&api_key={key}&file_type=json").json()
        if "observations" in unemp and "observations" in cpi:
            u = float(unemp["observations"][-1]["value"])
            c = float(cpi["observations"][-1]["value"])
            st.metric("Unemployment Rate", f"{u:.2f}%")
            st.metric("CPI Level", f"{c:,.0f}")
            if u > 5 or c > 310:
                st.error("⚠️ Warning: Inflationary or recessionary pressure detected.")
            else:
                st.success("✅ Macro indicators stable.")
    except:
        st.warning("Macro data feed unavailable.")
# ====================================
#  TAB 6: GLOBAL ECONOMIC DASHBOARD
# ====================================
if tab == "Global Economic Dashboard":
    st.title("🌎 Global Economic Dashboard (FRED Live)")
    st.caption("Real-time U.S. and global macro indicators")

    fred_key = "779ee3d6f6203db4e7c78e40891d210b"

    def get_fred_data(series_id):
        url = f"https://api.stlouisfed.org/fred/series/observations?series_id={series_id}&api_key={fred_key}&file_type=json"
        r = requests.get(url).json()
        if "observations" in r:
            df = pd.DataFrame(r["observations"])
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df["date"] = pd.to_datetime(df["date"])
            return df
        return pd.DataFrame()

    st.subheader("📈 U.S. GDP Growth (Quarterly)")
    gdp = get_fred_data("A191RL1Q225SBEA")
    if not gdp.empty:
        st.line_chart(gdp.set_index("date")["value"])
        st.write(f"**Latest GDP Growth:** {gdp['value'].iloc[-1]:.2f}%")
    else:
        st.warning("GDP data unavailable.")

    st.subheader("🔥 Inflation (CPI YoY)")
    cpi = get_fred_data("CPIAUCSL")
    if not cpi.empty:
        cpi["YoY"] = cpi["value"].pct_change(12) * 100
        st.line_chart(cpi.set_index("date")["YoY"])
        st.write(f"**Latest CPI YoY:** {cpi['YoY'].iloc[-1]:.2f}%")
    else:
        st.warning("CPI data unavailable.")

    st.subheader("💼 Unemployment Rate")
    unemp = get_fred_data("UNRATE")
    if not unemp.empty:
        st.line_chart(unemp.set_index("date")["value"])
        st.write(f"**Current Unemployment:** {unemp['value'].iloc[-1]:.2f}%")
    else:
        st.warning("Unemployment data unavailable.")

    st.subheader("🏦 Federal Funds Rate")
    rate = get_fred_data("FEDFUNDS")
    if not rate.empty:
        st.line_chart(rate.set_index("date")["value"])
        st.write(f"**Fed Rate:** {rate['value'].iloc[-1]:.2f}%")
    else:
        st.warning("Fed rate unavailable.")

    st.subheader("🚨 Yield Curve (10Y - 2Y Spread)")
    yield_spread = get_fred_data("T10Y2Y")
    if not yield_spread.empty:
        st.line_chart(yield_spread.set_index("date")["value"])
        spread = yield_spread["value"].iloc[-1]
        if spread < 0:
            st.error(f"Inverted Yield Curve ({spread:.2f}%) — Recession Warning ⚠️")
        else:
            st.success(f"Positive Spread ({spread:.2f}%) — Normal Curve ✅")
    else:
        st.warning("Yield curve data unavailable.")

    st.subheader("💵 Money Supply (M2)")
    m2 = get_fred_data("M2SL")
    if not m2.empty:
        st.line_chart(m2.set_index("date")["value"])
        st.write(f"**Latest M2 Supply:** {m2['value'].iloc[-1]:,.0f}")
    else:
        st.warning("M2 data unavailable.")

    # Recession Summary
    st.subheader("📊 Recession Probability Summary")
    try:
        gdp_latest = gdp['value'].iloc[-1]
        unemp_latest = unemp['value'].iloc[-1]
        spread_latest = yield_spread['value'].iloc[-1]
        cpi_latest = cpi['YoY'].iloc[-1]

        if spread_latest < 0 or gdp_latest < 0 or unemp_latest > 5:
            st.error("🚨 Elevated Recession Risk — stay defensive.")
        elif cpi_latest > 4:
            st.warning("⚠️ Inflation still high — Fed tightening possible.")
        else:
            st.success("✅ Stable Conditions — Expansion Phase")
    except:
        st.info("Awaiting all data to load...")

# ====================================
#  TAB 7: CRASH COURSE & HOW-TO GUIDE
# ====================================
if tab == "Crash Course & How-To (Finance 2028 Survival)":
    st.title("📚 Crash Course & Survival Playbook")
    st.caption("Understand your tools, the market, and how to stay ready for 2028+.")

    st.header("🧭 How to Use This App")
    st.markdown("""
    - **Live Scoreboard:** See strongest stocks and filter by sector.
    - **Stock Deep Dive:** Research any company — metrics, charts, summaries.
    - **Sentiment Radar:** Read real market emotions (fear vs greed).
    - **Smart DCA Engine:** Train trading with fake $100K & live prices.
    - **Insider Watch:** Spot real insider moves and warning signals.
    - **Global Dashboard:** Watch macro data: GDP, inflation, rates, and more.
    """)

    st.divider()
    st.header("💼 2025–2030 Financial Timeline")
    st.write("""
    | Year | Global Trend | Smart Move |
    |------|---------------|-------------|
    | 2025 | Quiet Rewiring (FedNow, CBDCs) | Keep cash + start side income |
    | 2026 | IDs Merge with Wallets | Stack silver, keep alt accounts |
    | 2027 | CBDCs Scale Abroad | Secure docs + build 2+ incomes |
    | 2028 | Incentive Digital Rails | Split cash/bank/wallet bills |
    | 2029–2030 | Opt-Out Costs Rise | Own skills + real assets |
    """)

    st.divider()
    st.header("📊 Stock Market Basics (Explained Simply)")
    st.markdown("""
    - **Stock = Pizza Slice 🍕:** You own part of a company’s profit pie.  
    - **ETF = Basket 🧺:** Safer, diversified ownership of many companies.  
    - **Key Metrics:**
        - **P/E Ratio:** Price vs profit (lower = cheaper).
        - **PEG Ratio:** Growth vs value.
        - **Debt/Equity:** How much the company owes.
        - **Margins:** The higher the margin, the stronger the company.
    - **Simple Rule:** Boring ETFs (VOO, VTI, QQQ) win long-term.
    """)

    st.divider()
    st.header("📉 Crash Entry Strategy — When Fear Pays")
    st.markdown("""
    | Mood | Headline Type | Strategy |
    |-------|----------------|-----------|
    | 😰 Fear Building | “Markets tumble” | Save cash |
    | 😱 Panic Peak | “Worst week since…” | Start small DCA buys |
    | 🏛️ Policy Reaction | “Fed considers support” | Increase DCA |
    | 🌤️ Recovery | “Markets rebound” | Hold steady |
    | 🚀 Euphoria | “All-time highs!” | Take profits |
    """)

    st.divider()
    st.header("💡 Winning Philosophy")
    st.markdown("""
    - **Optionality > Prediction:** Build flexibility — multiple income streams.
    - **Skills > Speculation:** Invest in yourself first.
    - **Portable Work:** Make money independent of one platform.
    - **Buffer Rule:** 3–6 months of expenses + real assets (silver/gold).
    - **Discipline:** Consistency beats timing — always.
    """)

    st.divider()
    st.header("🔐 Summary: 2028 Survival Formula")
    st.success("""
    🧱 Cash + 🪙 Silver + 💻 Skills + 📚 Knowledge = Financial Freedom.
    Start small. Learn fast. Stay calm when others panic.
    """)

    if st.button("💾 Save Learning Snapshot"):
        notes = {
            "lesson": "Finance 2028 Survival",
            "timestamp": str(datetime.datetime.now()),
            "status": "Completed"
        }
        save_to_db("Crash Course", notes)
        st.toast("✅ Crash Course progress saved.")
        # ====================================
#  FOOTER: LIVE SCROLLING MARKET TICKER
# ====================================

@st.cache_data(ttl=60)
def get_ticker_data():
    tickers = ["SPY", "QQQ", "DIA", "BTC-USD", "ETH-USD", "GLD", "USO", "^VIX"]
    data = []
    for t in tickers:
        try:
            stock = yf.Ticker(t)
            info = stock.info
            price = info.get("regularMarketPrice", None)
            change = info.get("regularMarketChangePercent", 0)
            symbol_display = t.replace("-USD", "")
            color = "#00FF00" if change > 0 else "#FF4C4C" if change < 0 else "#FFFF00"
            data.append(f"<span style='color:{color}; font-weight:600;'>{symbol_display}: {price:,.2f} ({change:+.2f}%)</span>")
        except:
            continue
    return " | ".join(data)

ticker_html = f"""
<div style="
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background-color: #0e1117;
    color: #f1f1f1;
    border-top: 1px solid #333;
    font-family: 'Inter', sans-serif;
    padding: 6px 0;
    z-index: 9999;
    white-space: nowrap;
    overflow: hidden;
">
  <marquee behavior="scroll" direction="left" scrollamount="4" style="font-size:15px;">
    💹 {get_ticker_data()}
  </marquee>
</div>
"""

st.markdown(ticker_html, unsafe_allow_html=True)

# ====================================
#  TAB 8: ADVANCED MARKET STRATEGY ADVISOR (Bulletproof Final Version)
# ====================================
if tab == "Market Strategy Advisor":
    import yfinance as yf
    import pandas as pd
    import numpy as np
    import datetime as dt
    import requests
    import time

    st.title("🧠 AI Market Strategy Advisor")
    st.caption("Smart scans across market data, momentum, and sentiment to recommend top trades.")

    # --- Parameters ---
    symbols = [
        "AAPL", "MSFT", "TSLA", "NVDA", "AMZN", "GOOG", "META", "SPY", "QQQ",
        "NFLX", "INTC", "BA", "F", "T", "XOM", "CVX", "JPM", "V", "MA", "KO", "PEP",
        "COST", "NKE", "AMD", "RIVN", "SOFI", "UBER", "LYFT", "ZM", "PYPL", "SQ", "SHOP", "ADBE",
        "CRM", "ORCL", "IBM", "QCOM", "TSM", "BABA", "JD", "PFE", "MRNA", "JNJ", "WMT", "DIS", "MCD", "SBUX",
        "CVS", "TGT", "HD", "LOW", "GS", "MS", "BAC", "WFC", "C", "AXP", "BK", "SPG", "PLD", "AMT", "CCI", "DLR", "EQIX",
        "VZ", "TMUS", "CMCSA", "DISCA", "FOX", "FOXA", "NOK", "ERIC", "SIRI", "DAL", "UAL", "LUV", "AAL", "MAR", "HLT", "WYNN", "CZR", "MGM", "RCL",
        "SPY", "DIA", "IWM", "VTI", "VOO", "GLD", "SLV", "USO", "UNG", "TLT", "SHY", "IEF", "HYG", "JNK", "BND", "AGG", "LQD", "MUB", "TIP", "VT", "VEA", "VWO", "EMB", "GDX", "GDXJ", "DBC", "USDU", "UUP", "FXE", "FXY", "CNYA", "EWZ", "EEM", "EWG", "EWJ", "EWA", "EWC", "EWH", "EWI", "EWL", "EWS", "EWT", "EPU", "EPOL", "RSX", "TUR",
        "BTC-USD", "ETH-USD", "LTC-USD", "XRP-USD", "BCH-USD", "ADA-USD", "DOT-USD", "SOL-USD", "DOGE-USD", "AVAX-USD", "MATIC-USD", "SHIB-USD", "UNI-USD", "LINK-USD", "XLM-USD", "ATOM-USD", "ALGO-USD", "VET-USD", "ICP-USD", "FIL-USD", "TRX-USD", "EOS-USD", "AAVE-USD", "XTZ-USD", "NEO-USD", "KSM-USD", "ZEC-USD", "DASH-USD", "MKR-USD", "COMP-USD", "SNX-USD", "YFI-USD",
        "SPX", "NDX", "RUT", "DJI", "VIX", "FTSE", "DAX", "CAC", "NIKKEI", "HANGSENG", "SSE", "ASX200", "TSX", "BOVESPA", "IPC", "MXX", "KOSPI", "SET", "NZ50", "SHCOMP", "SZCOMP", "TWII", "IBOV", "MERVAL", "IPSA", "COLCAP", "JSE", "EGX30", "TA35", "TASI", "ADX", "DFM", "QSI",
        "ARKK", "ARKG", "ARKQ", "ARKW", "ARKF", "ARKX"
    ]

    end = dt.datetime.now()
    start = end - dt.timedelta(days=200)

    # --- Finnhub Sentiment Helper ---
    def get_sentiment_score(symbol):
        try:
            finnhub_key = "d51lmphr01qiitupk3j0d51lmphr01qiitupk3jg"
            url = f"https://finnhub.io/api/v1/news-sentiment?symbol={symbol}&token={finnhub_key}"
            data = requests.get(url, timeout=5).json()
            score = data.get("sentiment", {}).get("bullishPercent", 50)
            return float(score)
        except Exception:
            return 50.0  # neutral fallback

    # --- Core Analysis ---
    def analyze_stock(symbol):
        try:
            print(f"🟡 Fetching {symbol}...")
            df = yf.download(symbol, start=start, end=end, progress=False, threads=False)

            if df is None or df.empty or len(df) < 30:
                print(f"⚠️ Skipping {symbol}: insufficient or missing data.")
                return None

            df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
            df = df.dropna(subset=["Close"])

            # --- Indicators ---
            df["MA20"] = df["Close"].rolling(20).mean()
            df["MA50"] = df["Close"].rolling(50).mean()
            df["MA200"] = df["Close"].rolling(200).mean()
            df["Returns"] = df["Close"].pct_change()
            df["Volatility"] = df["Returns"].rolling(20).std() * np.sqrt(252)

            # --- RSI ---
            delta = df["Close"].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = -delta.where(delta < 0, 0).rolling(14).mean()
            rs = gain / (loss + 1e-6)
            df["RSI"] = 100 - (100 / (1 + rs))

            # --- Signals ---
            momentum = (df["Close"].iloc[-1] / df["Close"].iloc[-20] - 1) * 100 if len(df) > 20 else 0
            ma_signal = 1 if df["MA20"].iloc[-1] > df["MA50"].iloc[-1] > df["MA200"].iloc[-1] else -1
            rsi_signal = 1 if df["RSI"].iloc[-1] < 40 else -1 if df["RSI"].iloc[-1] > 70 else 0
            sentiment = get_sentiment_score(symbol)

            score = (momentum * 0.3) + ((sentiment - 50) * 0.2) + (rsi_signal * 10) + (ma_signal * 20)

            print(f"✅ {symbol}: OK | Momentum={momentum:.2f} | Score={score:.2f}")

            return {
                "Symbol": symbol,
                "Momentum": round(momentum, 2),
                "Volatility": round(df["Volatility"].iloc[-1], 3) if not np.isnan(df["Volatility"].iloc[-1]) else 0,
                "Sentiment": round(sentiment, 2),
                "MA_Signal": ma_signal,
                "RSI_Signal": rsi_signal,
                "Score": round(score, 2)
            }

        except Exception as e:
            print(f"💥 Error fetching {symbol}: {e}")
            return None

    # ---------- RUN SCAN ----------
    with st.spinner("🔎 Scanning live markets... please wait (large dataset)"):
        results = []
        for sym in symbols:
            res = analyze_stock(sym)
            time.sleep(0.25)  # gentle rate limiter
            if res:
                results.append(res)

        print(f"🧾 Collected {len(results)} total valid results.")

        if not results:
            st.error("⚠️ No valid data returned. Check your terminal for skipped symbols.")
        else:
            df = pd.DataFrame(results)
            df["Score"] = pd.to_numeric(df["Score"], errors="coerce")
            df = df.dropna(subset=["Score"]).sort_values(by="Score", ascending=False).reset_index(drop=True)

            st.subheader("📊 Ranked Trade Opportunities")
            st.dataframe(df, use_container_width=True)

            # --- Recommendations ---
            st.markdown("### 🎯 AI Strategy Summary")
            top_bullish = df.head(3)["Symbol"].tolist()
            top_bearish = df.tail(3)["Symbol"].tolist()
            top_hedge = [s for s in df["Symbol"].tolist() if s in ["SPY", "QQQ", "DIA"]]

            st.success(f"**Short-Term Momentum Plays:** {', '.join(top_bullish)}")
            st.warning(f"**Defensive / Hedge Candidates:** {', '.join(top_hedge)}")
            st.error(f"**Potential Shorts:** {', '.join(top_bearish)}")

    st.markdown("""
    ---
    **How It Works:**
    - 📈 *Momentum:* 20-day trend strength  
    - 🔍 *RSI:* Detects overbought / oversold  
    - 🧠 *Sentiment:* News mood from Finnhub  
    - ⚙️ *Score:* Weighted by logic — no bias, just math  

    🟢 **Bullish:** Trending up, strong sentiment  
    🔴 **Bearish:** Losing steam, overheated RSI  
    🟠 **Hedge:** Stable ETF fallback  
    """)
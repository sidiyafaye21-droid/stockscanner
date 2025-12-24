# Stock Analyzer Base Setup
# -----------------------------------
# This script will pull real stock data and do simple checks
# like price trends, P/E ratio, and performance signals.

import pandas as pd
import yfinance as yf

# Ask user for a stock symbol
symbol = input("Enter stock symbol (example: AAPL, TSLA, MSFT): ").upper()

# Download recent stock data (last 30 days)
data = yf.download(symbol, period="1mo", interval="1d")

# Show the first few rows
print("\nRecent Stock Data:")
print(data.tail())

# Basic quick stats
latest_close = data["Close"].iloc[-1]
average_close = data["Close"].mean()
price_change = ((latest_close - average_close) / average_close) * 100

print(f"\nLatest Close: ${latest_close:.2f}")
print(f"30-day Average: ${average_close:.2f}")
print(f"Change from Avg: {price_change:.2f}%")
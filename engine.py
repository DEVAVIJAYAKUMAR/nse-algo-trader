import numpy as np
import pandas as pd
import yfinance as yf

DEFAULT_SYMBOLS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS",
    "HDFCBANK.NS", "ICICIBANK.NS"
]

def download_history(symbol, period="1y", interval="1d"):
    try:
        data = yf.download(symbol, period=period, interval=interval,
                           auto_adjust=True, progress=False, threads=False)
        if data is None or data.empty:
            return None
        if isinstance(data.columns, pd.MultiIndex):
            # yfinance may return (field, ticker) or (ticker, field)
            if symbol in data.columns.get_level_values(-1):
                data = data.xs(symbol, axis=1, level=-1)
            elif symbol in data.columns.get_level_values(0):
                data = data.xs(symbol, axis=1, level=0)
            else:
                data.columns = data.columns.get_level_values(0)
        required = ["Open", "High", "Low", "Close", "Volume"]
        if not all(c in data.columns for c in required):
            return None
        data = data[required].dropna()
        return data if len(data) >= 50 else None
    except Exception:
        return None

def analyse_history(data):
    df = data.copy()
    close = df["Close"].astype(float)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))
    df.loc[(avg_loss == 0) & (avg_gain > 0), "RSI"] = 100
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["RESISTANCE"] = df["High"].shift(1).rolling(20).max()
    df["SUPPORT"] = df["Low"].shift(1).rolling(20).min()
    df["BREAKOUT"] = close > df["RESISTANCE"]
    # Simple rolling structure proxy, not a formal swing-pivot algorithm.
    df["HH"] = df["High"].rolling(20).max() > df["High"].shift(20).rolling(20).max()
    df["HL"] = df["Low"].rolling(20).min() > df["Low"].shift(20).rolling(20).min()
    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    return df

def make_signal(df):
    row = df.iloc[-1]
    values = [row.get("RSI"), row.get("MACD"), row.get("MACD_SIGNAL"),
              row.get("SUPPORT"), row.get("RESISTANCE")]
    if any(pd.isna(x) for x in values):
        return "HOLD"
    trend = bool(row["HH"] and row["HL"])
    macd_up = row["MACD"] > row["MACD_SIGNAL"]
    rsi_up = row["RSI"] > 50
    breakout = bool(row["BREAKOUT"])
    score = sum([trend, macd_up, rsi_up, breakout])
    if score >= 3 and trend and macd_up:
        return "BUY"
    if row["RSI"] < 45 or row["MACD"] < row["MACD_SIGNAL"]:
        return "SELL"
    return "HOLD"

def scan_symbol(symbol):
    raw = download_history(symbol)
    if raw is None:
        return {"symbol": symbol, "available": False,
                "error": "No usable data returned by the market-data provider."}
    df = analyse_history(raw)
    row = df.iloc[-1]
    signal = make_signal(df)
    def number(value):
        return None if pd.isna(value) else round(float(value), 2)
    summary = {
        "symbol": symbol,
        "available": True,
        "date": str(df.index[-1].date()),
        "price": number(row["Close"]),
        "change_pct": number((df["Close"].iloc[-1] / df["Close"].iloc[-2] - 1) * 100),
        "volume": int(row["Volume"]),
        "rsi": number(row["RSI"]),
        "macd": number(row["MACD"]),
        "macd_signal": number(row["MACD_SIGNAL"]),
        "support": number(row["SUPPORT"]),
        "resistance": number(row["RESISTANCE"]),
        "hh": bool(row["HH"]) if not pd.isna(row["HH"]) else False,
        "hl": bool(row["HL"]) if not pd.isna(row["HL"]) else False,
        "breakout": bool(row["BREAKOUT"]) if not pd.isna(row["BREAKOUT"]) else False,
        "signal": signal,
    }, df
    return summary

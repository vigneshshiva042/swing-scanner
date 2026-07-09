from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

DEFAULT_SYMBOLS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "BHARTIARTL.NS",
    "LT.NS",
    "AXISBANK.NS",
    "KOTAKBANK.NS",
    "SBIN.NS",
    "ITC.NS",
    "MARUTI.NS",
    "HCLTECH.NS",
    "WIPRO.NS",
    "ULTRACEMCO.NS",
    "ASIANPAINT.NS",
    "NTPC.NS",
    "POWERGRID.NS",
    "SUNPHARMA.NS",
    "DRREDDY.NS",
]


def _synthetic_ohlcv(symbol: str, start_price: float, seed: int) -> pd.DataFrame:
    end_date = datetime.today().date()
    dates = pd.date_range(end=end_date, periods=260, freq="B")
    rng = np.random.default_rng(seed)
    drift = np.cumsum(rng.normal(0.0, 1.4, size=len(dates))) + start_price

    open_prices = drift + rng.normal(0.0, 0.8, size=len(dates))
    high_prices = np.maximum(open_prices, drift) + np.abs(rng.normal(0.0, 1.2, size=len(dates)))
    low_prices = np.minimum(open_prices, drift) - np.abs(rng.normal(0.0, 1.0, size=len(dates)))
    close_prices = drift + rng.normal(0.0, 0.7, size=len(dates))
    close_prices = np.clip(close_prices, low_prices + 1, high_prices - 1)
    volume = np.maximum(800000, (1_200_000 + rng.exponential(220_000, size=len(dates))).astype(int))

    df = pd.DataFrame(
        {
            "date": dates,
            "open": open_prices,
            "high": high_prices,
            "low": low_prices,
            "close": close_prices,
            "volume": volume,
        }
    )
    df["symbol"] = symbol
    return df


def _load_with_yfinance(symbols: List[str]) -> pd.DataFrame | None:
    try:
        import yfinance as yf
    except Exception:
        return None

    frames: List[pd.DataFrame] = []
    for symbol in symbols:
        try:
            data = yf.download(symbol, period="2y", auto_adjust=False, progress=False, timeout=15)
        except Exception:
            continue
        if data.empty:
            continue
        data = data.reset_index()
        if "Date" in data.columns:
            data = data.rename(columns={"Date": "date"})
        if "Close" not in data.columns:
            continue
        data = data[["Date" if "Date" in data.columns else "date", "Open", "High", "Low", "Close", "Volume"]].copy()
        data.columns = ["date", "open", "high", "low", "close", "volume"]
        data["symbol"] = symbol
        frames.append(data)
    if not frames:
        return None
    combined = pd.concat(frames, ignore_index=True)
    combined["date"] = pd.to_datetime(combined["date"])
    return combined


def load_market_data(symbols: List[str] | None = None) -> tuple[pd.DataFrame, str]:
    symbols = symbols or DEFAULT_SYMBOLS
    cache_file = Path("data") / "market_data.parquet"
    cache_file.parent.mkdir(exist_ok=True)

    cached_frame = None
    if cache_file.exists():
        cached_frame = pd.read_parquet(cache_file)

    frame = _load_with_yfinance(symbols)
    if frame is not None and not frame.empty:
        frame = frame.sort_values(["symbol", "date"]).reset_index(drop=True)
        frame["date"] = pd.to_datetime(frame["date"])
        frame.to_parquet(cache_file, index=False)
        return frame, "Live yfinance data"

    if cached_frame is not None:
        return cached_frame, "Cached market data"

    frames = []
    for idx, symbol in enumerate(symbols):
        frames.append(_synthetic_ohlcv(symbol, 120 + idx * 10, idx + 7))
    frame = pd.concat(frames, ignore_index=True)
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values(["symbol", "date"]).reset_index(drop=True)
    frame.to_parquet(cache_file, index=False)
    return frame, "Synthetic fallback data"


def calculate_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.sort_values(["symbol", "date"]).copy()
    out["ema20"] = out.groupby("symbol")["close"].transform(lambda s: s.ewm(span=20, adjust=False).mean())
    out["ema50"] = out.groupby("symbol")["close"].transform(lambda s: s.ewm(span=50, adjust=False).mean())
    out["ema200"] = out.groupby("symbol")["close"].transform(lambda s: s.ewm(span=200, adjust=False).mean())
    out["sma20"] = out.groupby("symbol")["close"].transform(lambda s: s.rolling(20).mean())
    out["sma50"] = out.groupby("symbol")["close"].transform(lambda s: s.rolling(50).mean())

    delta = out.groupby("symbol")["close"].diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["rsi"] = 100 - (100 / (1 + rs))
    out["rsi"] = out["rsi"].fillna(50)

    ema12 = out.groupby("symbol")["close"].transform(lambda s: s.ewm(span=12, adjust=False).mean())
    ema26 = out.groupby("symbol")["close"].transform(lambda s: s.ewm(span=26, adjust=False).mean())
    out["macd"] = ema12 - ema26
    out["macdsignal"] = out.groupby("symbol")["macd"].transform(lambda s: s.ewm(span=9, adjust=False).mean())

    high_low = out["high"] - out["low"]
    high_prev_close = (out["high"] - out["close"].shift(1)).abs()
    low_prev_close = (out["low"] - out["close"].shift(1)).abs()
    tr = pd.concat([high_low, high_prev_close, low_prev_close], axis=1).max(axis=1)
    out["atr"] = tr.groupby(out["symbol"]).rolling(14).mean().reset_index(level=0, drop=True)

    out["avg_volume"] = out.groupby("symbol")["volume"].transform(lambda s: s.rolling(20).mean())
    out["high20"] = out.groupby("symbol")["high"].transform(lambda s: s.rolling(20).max())
    out["high50"] = out.groupby("symbol")["high"].transform(lambda s: s.rolling(50).max())
    out["low20"] = out.groupby("symbol")["low"].transform(lambda s: s.rolling(20).min())
    out["pivot"] = (out["high"] + out["low"] + out["close"]) / 3
    return out


def detect_pattern(series: pd.Series) -> str:
    current = series.iloc[-1]
    prev = series.iloc[-2] if len(series) > 1 else current
    recent_high = series["high"].tail(20).max()
    recent_low = series["low"].tail(20).min()
    volume_spike = current["volume"] > 1.5 * series["volume"].tail(20).mean()

    breakout = current["close"] > recent_high * 0.998 and volume_spike
    consolidation = (recent_high - recent_low) / current["close"] < 0.08
    higher_high_higher_low = current["close"] > prev["close"] and current["low"] > prev["low"]
    flag = current["close"] > current["ema20"] and current["close"] > current["sma20"] and volume_spike

    if breakout:
        return "Breakout"
    if higher_high_higher_low and current["close"] > current["ema20"]:
        return "Higher High Higher Low"
    if flag:
        return "Flag"
    if consolidation:
        return "Consolidation"
    return "None"


def _score_row(row: pd.Series) -> int:
    score = 0
    if row["close"] > row["ema20"]:
        score += 20
    if row["ema20"] > row["ema50"]:
        score += 20
    if row["ema50"] > row["ema200"]:
        score += 15
    if 55 <= row["rsi"] <= 70:
        score += 10
    elif row["rsi"] > 70:
        score += 8
    if row["macd"] > row["macdsignal"]:
        score += 10
    if row["volume"] > 1.5 * row["avg_volume"]:
        score += 10
    if row["pattern"] == "Breakout":
        score += 20
    elif row["pattern"] == "Higher High Higher Low":
        score += 15
    elif row["pattern"] == "Flag":
        score += 10
    if row["close"] > row["high20"] * 0.998:
        score += 10
    if row["close"] > row["high50"] * 0.998:
        score += 5
    if row["atr"] > 0 and row["risk_reward"] >= 2.0:
        score += 10
    return int(min(score, 100))


def _risk_metrics(row: pd.Series) -> dict:
    entry = float(row["close"])
    support = float(row["low20"])
    atr = max(float(row["atr"]), 1.0)
    sl = round(max(support, entry - 1.5 * atr), 2)
    risk = max(entry - sl, atr)
    target1 = round(entry + 2 * risk, 2)
    target2 = round(entry + 4 * risk, 2)
    risk_reward = round((target1 - entry) / max(risk, 1e-6), 2)
    position_size = round(1000 / max(risk, 1), 2)
    return {
        "entry": round(entry, 2),
        "sl": sl,
        "target1": target1,
        "target2": target2,
        "risk_reward": risk_reward,
        "position_size": position_size,
    }


def run_scan(symbols: List[str] | None = None, top_n: int = 10) -> tuple[pd.DataFrame, str]:
    data, data_source = load_market_data(symbols)
    enriched = calculate_indicators(data)

    rows = []
    for symbol in enriched["symbol"].dropna().unique():
        bucket = enriched[enriched["symbol"] == symbol].tail(60).copy()
        if len(bucket) < 50:
            continue
        pattern = detect_pattern(bucket)
        bucket = bucket.iloc[-1:].copy()
        bucket["pattern"] = pattern
        metric = _risk_metrics(bucket.iloc[0])
        bucket["entry"] = metric["entry"]
        bucket["sl"] = metric["sl"]
        bucket["target1"] = metric["target1"]
        bucket["target2"] = metric["target2"]
        bucket["risk_reward"] = metric["risk_reward"]
        bucket["position_size"] = metric["position_size"]
        bucket["score"] = _score_row(bucket.iloc[0])
        bucket["symbol"] = symbol
        if bucket.iloc[0]["score"] >= 70:
            rows.append(bucket.iloc[0])

    if not rows:
        empty = pd.DataFrame(columns=["symbol", "score", "entry", "sl", "target1", "target2", "risk_reward", "pattern", "position_size"])
        return empty, data_source

    result = pd.DataFrame(rows)
    result = result.sort_values(["score", "risk_reward"], ascending=[False, False]).head(top_n).reset_index(drop=True)
    result.index = range(1, len(result) + 1)
    result.index.name = "rank"
    return result, data_source


if __name__ == "__main__":
    report = run_scan()
    print(report[["symbol", "score", "entry", "sl", "target1", "target2", "risk_reward", "pattern"]].to_string())

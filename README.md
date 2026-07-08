# AI Swing Trading Scanner

This project is a lightweight prototype for an AI-style swing trading scanner for Indian equities.

## What it does

- Builds a quality market universe from a curated list of large-cap and liquid Indian stocks
- Downloads market data when available or falls back to synthetic sample data for offline use
- Calculates trend, momentum, volatility, and volume indicators
- Detects simple breakout-style patterns
- Scores each stock and ranks the best swing setups for the day

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## CLI mode

```bash
python scanner.py
```

## Next steps

- Replace the synthetic fallback with live NSE/BSE market data
- Add sector strength and relative strength analysis
- Integrate Telegram or email alerts
- Backtest the scoring method on historical data

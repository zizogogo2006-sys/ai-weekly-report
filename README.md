# Open Report

A local web application that generates quantitative trading reports. It fetches live market data, calculates mathematical edges, and uses Gemini to synthesize the data into a readable HTML dashboard. 

## How it works

1. `data_fetcher.py` pulls price action, CFTC positioning, options flow, and microstructure data (VWAP, Initial Balance).
2. It calculates a 60-day empirical probability model to determine structural bias.
3. `ai_analyzer.py` feeds the raw numbers into Gemini using a strict formatting prompt.
4. Gemini returns transparent HTML.
5. `app.py` serves the report on a glassmorphism UI and caches the result for an hour.

## Quick Start

1. Install the requirements.
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your Gemini API key.
3. Start the server.
   ```bash
   python app.py
   ```
4. Open `http://localhost:5000` in your browser.

## Supported Assets

- **Nasdaq 100** (NQ)
- **S&P 500** (ES)
- **Gold** (GC)

## Tests

The project includes a robust test suite that mocks external API calls (Yahoo Finance, Gemini) to prevent rate limits and ensure deterministic runs.

1. Install development dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```
2. Run the test suite:
   ```bash
   python -m pytest tests/ -v
   ```

## Notes

The system uses ETF proxies (like QQQ for NQ) to pull accurate options chain data and intraday volume, bypassing the limitations of continuous futures contracts on free data feeds.

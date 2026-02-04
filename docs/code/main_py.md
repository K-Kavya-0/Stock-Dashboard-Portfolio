# 🐍 Backend: `main.py`

The `main.py` file is the central nervous system of FinWiz. It handles all API requests, data orchestration from external sources (yfinance), and serves the frontend templates.

## ⛓️ Logic Flow: AI Analyst Verdict

```mermaid
graph TD
    A[Start: /stock/symbol] --> B[Fetch 3mo History]
    B --> C{Data Found?}
    C -- No --> D[Return 404]
    C -- Yes --> E[Calculate MA20]
    E --> F[Calculate RSI]
    F --> G[Generate Verdict based on RSI/Price]
    G --> H[Format Markdown Summary]
    H --> I[Return JSON Payload]
```

## 📥 Imports & Initial Setup
- **Line 1-13**: Core dependencies including `FastAPI` for the web framework, `yfinance` for market data, and `pydantic` for data validation.
- **Line 24-28**: Application initialization and CORS setup.

## 🌉 Core API Endpoints

### 1. Smart Analysis (`/stock/{symbol}`)
- **Logic**: This is where the AI Analyst Verdict is computed.
- **Process**:
  - Fetches 3 months of OHLC data.
  - Calculates **MA20** (20-day Simple Moving Average).
  - Calculates **RSI** (Relative Strength Index).
  - Generates a `smart_summary` string in Markdown format.

### 2. Portfolio Management (`/portfolio`)
- **GET**: Retrieves all holdings for the logged-in user.
- **Unlimited Discovery**: Performs a high-speed batch download of prices and indicators for the entire portfolio at once.
- **Dynamic Names**: Use official ticker symbols to maintain a clean and accurate record.
- **POST (`/portfolio/add`)**: Saves a new purchase to the SQLite database.

### 3. Market Awareness (`/api/market-pulse`)
- Returns a curated list of global indices (S&P 500, Nifty 50, Bitcoin) to give users a high-level view of current market sentiment.

### 4. Market Discovery (`/api/scanner`)
- **Wikipedia Scraper**: Implements a robust `pandas` HTML parser that fetches the **Official Nifty 50** and **S&P 500** constituent tables directly from Wikipedia.
- **Auto-Conversion**: Automatically appends Yahoo Finance suffixes (e.g., `.NS`) to ensure 100% compatibility with price fetchers.

### 5. Smart Search (`/api/search`)
- Aggregates portfolio data to calculate:
  - Total Net Worth (INR/USD).
  - **Health Score**: A diversity calculation based on sector concentration.
  - Sector Allocation Breakdown for visualization.

---
*FinWiz Backend: Performant & Data-Driven*

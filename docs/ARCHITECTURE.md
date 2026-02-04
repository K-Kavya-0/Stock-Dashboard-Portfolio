# 🏗️ FinWiz Architecture

This document describes the technical design and data flow of the FinWiz Intelligent Dashboard.

## 🌉 System Overview

FinWiz follows a standard **Client-Server Architecture** with a lightweight FastAPI backend and a dynamic Vanilla JS frontend.

```mermaid
graph TD
    User((User))
    Web[Web Dashboard]
    API[FastAPI Backend]
    DB[(SQLite DB)]
    YF[Yahoo Finance API]
    
    User <--> Web
    Web <--> API
    API <--> DB
    API <--> YF
```

## 📂 Component Breakdown

### 1. Backend (FastAPI)
- **`main.py`**: The heart of the application. It contains all API routes, data orchestration, and authentication logic.
- **`auth.py`**: Handles JWT token generation, password hashing (bcrypt), and OAuth2 security.
- **`models.py`**: Defines the SQLAlchemy database schema for `User` and `Portfolio`.
- **`database.py`**: Manages the SQLite connection and session local instances.

### 2. Frontend (HTML5 / Vanilla JS)
- **`index.html`**: A single-page application (SPA) architecture that uses a Tab-based logic to switch between Dashboard, Explore, and Analytics.
- **`stock_details.html`**: The deep-dive page for specific stocks, fetching high-resolution history and AI verdicts.
- **`Chart.js`**: Used for the High-impact Sector Doughnut and Portfolio Concentration charts.
- **`Plotly`**: Used for advanced market pulse graphs.

### 3. Data layer
- **finwiz.db**: SQLite database storing user profiles and portfolio holdings.
- **Dynamic Discovery Engine**: A module within `main.py` that fetches live constituents for Nifty 50 and S&P 500 from secure remote sources on-the-fly.
- **yfinance**: Real-time market data bridge.
- **Proxy Pattern**: The backend acts as a proxy for Yahoo Finance Autocomplete to avoid CORS issues and provide a faster experience for the user.

## 🔄 Data Flow: AI Verdict
1. User clicks on a Stock.
2. Frontend calls `/stock/{symbol}`.
3. Backend fetches 3 months of history via `yfinance`.
4. Analytical Logic:
    - Calculates 20-day Moving Average (**MA20**).
    - Calculates 14-day **RSI** (Relative Strength Index).
5. Returns a structured JSON with `BUY`, `SELL`, or `HOLD` and the specific reasons.
6. Frontend parses the Markdown-formatted `smart_summary` using `marked.js`.

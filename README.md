# ⚡ FinWiz - Intelligent Investing Dashboard

FinWiz is a modern, AI-powered stock portfolio management dashboard that provides real-time insights, technical analysis, and portfolio health checks for both Indian and Global markets.

![Dashboard Preview](assets/Dashboard.png)

## 🌟 Key Features

- **AI Analyst Verdict**: Real-time Buy/Sell/Hold recommendations based on RSI and Moving Average (MA20).
- **Portfolio Health AI**: Detailed health score (0-100) analyzing diversification and concentration risk.
- **Dynamic Charting**: High-performance interactive charts using Chart.js for price history and sector allocation.
- **Smart Search**: Lightning-fast global stock search powered by Yahoo Finance proxy.
- **Market Pulse**: Real-time tracking of Gold, S&P 500, BTC, and USD/INR exchange rates.
- **Sector Allocation Index**: Visual breakdown of your portfolio's industry exposure with color-coded legends.

## 🛠️ Technical Stack

- **Backend**: FastAPI (Python 3.10+)
- **Database**: SQLite with SQLAlchemy ORM
- **Authentication**: JWT (JSON Web Tokens) with OAuth2
- **Frontend**: Vanilla JavaScript + CSS (Glassmorphism UI)
- **Data Engine**: `yfinance` & custom technical indicators
- **Visuals**: Chart.js & Plotly

## 🚀 Quick Start

### 1. Prerequisite
Ensure you have Python 3.10 or higher installed.

### 2. Setup Environment
```powershell
# Create venv
python -m venv venv

# Activate venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the App
```powershell
python -m uvicorn main:app --port 8000 --reload
```
Visit: [http://127.0.0.1:8000](http://127.0.0.1:8000)

## 📁 Project Documentation
For deeper technical insights, visit our [Docs Folder](./docs/):
- [Architecture & Design](./docs/ARCHITECTURE.md)
- [Individual Codebase Guide](./docs/CODEBASE_GUIDE.md)
- [Feature Deep Dive](./docs/FEATURES.md)
- [Troubleshooting & Setup](./docs/SETUP.md)

# ⚙️ Setup & Deployment Guide

This guide ensures you can get FinWiz running in any clean environment.

## 🐍 1. Environment Creation

We recommend using a Virtual Environment (venv) to keep dependencies isolated and avoid conflicts.

```bash
# Create the environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (Mac/Linux)
source venv/bin/activate
```

## 📦 2. Dependency Management

All required libraries are pinned to specific versions in `requirements.txt` to ensure stability.

```bash
pip install -r requirements.txt
```

### Key Libraries explained:
- **`fastapi`**: The high-performance web framework.
- **`uvicorn`**: The lightning-fast ASGI server for production.
- **`yfinance`**: reliably fetches financial data.
- **`python-jose`**: Handles secure JWT encryption for your login.
- **`passlib[bcrypt]`**: Best-in-class password hashing.

## 🗄️ 3. Database Initialization

The project uses **SQLite**, a file-based database that requires zero configuration.
- The first time you run `main.py`, it will automatically create `finwiz.db` in the root folder.
- All users and portfolio data are stored here.

## 🛠️ 4. Running the Project

For development with auto-reload:
```bash
python -m uvicorn main:app --port 8000 --reload
```

For production-like stable run:
```bash
python -m uvicorn main:app --port 8000 --host 0.0.0.0
```

## ❓ 5. Troubleshooting

- **Chart not loading?** Ensure you are connected to the internet (Chart.js and Plotly use CDNs).
- **Price is slightly old?** `yfinance` data can be delayed by 15 minutes for some markets.
- **Error: Secret Key?** In a production environment, you should set the `SECRET_KEY` in an `.env` file instead of hardcoding it in `auth.py`.

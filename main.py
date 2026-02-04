import json
import os
import random
import requests
import yfinance as yf
from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta

# Database & Auth Imports
from sqlalchemy.orm import Session
from sqlalchemy import func
import models, database, auth
from models import User, Portfolio

# Init DB
models.Base.metadata.create_all(bind=database.engine)

# --- Auto-Migration for Sector Column ---
# Simple check to add 'sector' column if it doesn't exist (for existing users)
from sqlalchemy import text
with database.engine.connect() as conn:
    try:
        conn.execute(text("ALTER TABLE portfolios ADD COLUMN sector VARCHAR DEFAULT 'General'"))
        print("Migrated: Added sector column to portfolios.")
    except Exception as e:
        # Column likely exists
        pass

app = FastAPI()

# Mount Static & Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Auth Scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- Dependency ---
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = auth.jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except auth.JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.email == username).first()
    if user is None:
        raise credentials_exception
    return user

# --- Pydantic Schemas ---
class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str

class Token(BaseModel):
    access_token: str
    token_type: str

class PortfolioAdd(BaseModel):
    symbol: str
    shares: int
    buy_price: float

# --- Auth Endpoints ---

@app.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    new_user = User(email=user.email, hashed_password=hashed_password, full_name=user.full_name)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Auto-login
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": new_user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(current_user: User = Depends(get_current_user)):
    return {"email": current_user.email, "full_name": current_user.full_name, "id": current_user.id}

# --- Pages ---

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    # For simplicity, we serve the same index.html but the frontend will handle showing login view
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/stock-view/{symbol}", response_class=HTMLResponse)
async def stock_details_page(request: Request, symbol: str):
    return templates.TemplateResponse("stock_details.html", {"request": request, "symbol": symbol})

# --- Portfolio Endpoints (DB) ---

@app.get("/portfolio")
async def get_portfolio(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    portfolio_items = db.query(Portfolio).filter(Portfolio.user_id == current_user.id).all()
    results = []
    
    if not portfolio_items:
        return []

    symbols = [p.symbol for p in portfolio_items]
    
    # Batch download current prices for recommendation
    # This is much faster than individual calls
    try:
        data = yf.download(symbols, period="1mo", interval="1d", group_by='ticker', threads=True, progress=False)
    except Exception as e:
        print(f"Portfolio Fetch Error: {e}")
        data = {}

    for p in portfolio_items:
        verdict = "Neutral"
        real_symbol = p.symbol
        try:
            # Extract data for this ticker
            stock_data = data[real_symbol] if len(symbols) > 1 else data
            
            if not stock_data.empty:
                current = float(stock_data['Close'].iloc[-1])
                ma20 = stock_data['Close'].rolling(window=20).mean().iloc[-1]
                if current > ma20 * 1.05: verdict = "BUY"
                elif current < ma20 * 0.95: verdict = "SELL"
                else: verdict = "HOLD"
        except: pass

        try:
            # Fetch sector if missing or ensure we have name
            t = yf.Ticker(p.symbol)
            info = t.info
            real_name = info.get("shortName") or info.get("longName") or p.symbol
            
            # If storing sector, we should have done it at 'add'. But for display here, we just use name.
            # Sector is used in analytics.
        except: pass
            
        results.append({
            "id": p.id,
            "symbol": p.symbol,
            "name": real_name, # Use official name if available
            "shares": p.shares,
            "buy_price": p.buy_price,
            "total_value": p.shares * p.buy_price,
            "recommendation": verdict
        })
    return results

@app.post("/portfolio/add")
async def add_portfolio(item: PortfolioAdd, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Fetch Meta for Sector
    sector = "General"
    try:
        ticker = yf.Ticker(item.symbol)
        info = ticker.info
        sector = info.get("sector", "General")
    except: pass

    new_item = Portfolio(
        user_id=current_user.id,
        symbol=item.symbol,
        shares=item.shares,
        buy_price=item.buy_price,
        sector=sector
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return {"message": "Success", "id": new_item.id}

@app.delete("/portfolio/{item_id}")
async def delete_portfolio(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Portfolio).filter(Portfolio.id == item_id, Portfolio.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item)
    db.commit()
    return {"message": "Deleted"}

# --- Stock Data Endpoints (Existing Logic) ---

@app.get("/stock/{symbol}")
async def get_stock_data(symbol: str):
    symbol = symbol.upper()
    try:
        stock = yf.Ticker(symbol)
        history = stock.history(period="3mo") # Need more data for indicators
        
        if history.empty:
             raise HTTPException(status_code=404, detail=f"No data found for symbol {symbol}")
        
        current_price = float(history['Close'].iloc[-1])
        
        # Technical Indicators Logic
        # 1. Moving Average (20 day)
        ma20 = history['Close'].rolling(window=20).mean().iloc[-1]
        
        # 2. RSI (14 day)
        delta = history['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs.iloc[-1]))
        
        # Create Recommendation
        verdict = "HOLD"
        reasons = []
        
        if rsi < 35:
            verdict = "BUY"
            reasons.append(f"RSI is at {rsi:.1f}, indicating the stock is oversold (cheap).")
        elif rsi > 70:
            verdict = "SELL"
            reasons.append(f"RSI is at {rsi:.1f}, indicating the stock is overbought (expensive).")
            
        if current_price > ma20 * 1.05 and verdict != "SELL":
            verdict = "BUY"
            reasons.append(f"Price is trending above its 20-day moving average (Bullish Momentum).")
        elif current_price < ma20 * 0.95 and verdict != "BUY":
            verdict = "SELL"
            reasons.append(f"Price has dropped significantly below its 20-day moving average (Bearish Trend).")
            
        if not reasons:
            verdict = "HOLD"
            reasons.append("The stock is trading within a stable range with no extreme indicators.")

        # Determine Market Type
        market_type = "Indian" if symbol.endswith(".NS") or symbol.endswith(".BO") else "Global"

        summary = f"### AI Recommendation: **{verdict}**\n\n"
        for r in reasons:
            summary += f"- {r}\n"
        summary += f"\n**Analysis context**: Based on {symbol} current price of {current_price:.2f} compared to its 20-day performance trends."

        return {
            "symbol": symbol,
            "price": current_price,
            "currency": stock.info.get('currency', 'USD'),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "market_type": market_type,
            "smart_summary": summary,
            "recommendation": verdict,
            "reasons": reasons
        }
    except Exception as e:
        print(f"Error: {e}")
        # Pass through 404s, wrap others
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=str(e))

# --- NEW: History Endpoint for Stock Details Page ---
@app.get("/api/stock/history/{symbol}")
async def get_stock_history_api(symbol: str, period: str = "1mo"):
    """
    Returns simple JSON arrays for Chart.js
    period options: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max, ytd
    """
    try:
        if period not in ["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "max", "ytd"]:
             period = "1mo"

        stock = yf.Ticker(symbol)
        # For 1d/5d we might want shorter interval (minutes), but let's stick to daily/auto for now 
        # except for 1d which needs minute data
        interval = "1d"
        if period in ["1d", "5d"]:
            interval = "15m" if period == "5d" else "5m"
            
        hist = stock.history(period=period, interval=interval)
        
        if hist.empty:
             return {"dates": [], "prices": []}

        # Format dates
        # If intraday, show time; else date
        is_intraday = period in ["1d", "5d"]
        fmt = '%H:%M' if is_intraday else '%Y-%m-%d'
        
        dates = hist.index.strftime(fmt).tolist()
        prices = hist['Close'].tolist()
        
        return {"dates": dates, "prices": prices}
    except Exception as e:
        print(f"History Error: {e}")
        return {"dates": [], "prices": []}

@app.get("/stock-chart/{symbol}")
async def get_stock_chart(symbol: str):
    try:
        stock = yf.Ticker(symbol)
        hist = stock.history(period="6mo")
        
        if hist.empty:
             raise HTTPException(status_code=404, detail="No chart data found")

        return {
            "data": [{
                "x": hist.index.strftime('%Y-%m-%d').tolist(),
                "y": hist['Close'].tolist(),
                "type": "scatter",
                "mode": "lines",
                "line": {"color": "#2563eb"}
            }],
            "layout": {
                "title": f"{symbol} Price History",
                "autosize": True,
                "margin": {"l": 50, "r": 50, "b": 50, "t": 50}
            }
        }
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=str(e))

# --- Real-Time Search Endpoint (Yahoo Proxy) ---
@app.get("/api/search")
async def search_stocks(q: str):
    """
    Proxies search requests to Yahoo Finance Autocomplete.
    Returns real-time suggestions for any market.
    """
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search"
        params = {
            "q": q,
            "lang": "en-US",
            "region": "US", # Helper for US stocks, but finds global too
            "quotesCount": 6,
            "newsCount": 0,
            "enableFuzzyQuery": "false",
            "quotesQueryId": "tss_match_phrase_query"
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        resp = requests.get(url, params=params, headers=headers)
        data = resp.json()
        
        results = []
        if "quotes" in data:
            for item in data["quotes"]:
                # Filter out irrelevant types if needed, keeping Equities & ETFs
                if item.get("quoteType") in ["EQUITY", "ETF", "MUTUALFUND"]:
                     results.append({
                         "symbol": item.get("symbol"),
                         "name": item.get("longname") or item.get("shortname"),
                         "exch": item.get("excerpt"), # Exchange
                         "type": item.get("quoteType"),
                         "sector": item.get("sector", "Unknown") # Yahoo search often omits sector, we might need secondary fetch if critical
                     })
        return results
    except Exception as e:
        print(f"Search Error: {e}")
        return []

@app.get("/api/market-pulse")
async def get_market_pulse():
    """Fetches key global metrics: Gold, S&P 500, BTC, USD/INR"""
    try:
        # Tickers: Gold, S&P 500, Bitcoin, USD/INR
        symbols = ["GC=F", "^GSPC", "BTC-USD", "INR=X"]
        names = {
            "GC=F": "Gold",
            "^GSPC": "S&P 500", 
            "BTC-USD": "Bitcoin",
            "INR=X": "USD/INR"
        }
        
        data = yf.download(symbols, period="5d", group_by='ticker', threads=True)
        results = []
        
        for sym in symbols:
            try:
                s_data = data[sym] if len(symbols) > 1 else data
                if s_data.empty: continue
                
                # Get latest close
                closes = s_data['Close'].dropna()
                if len(closes) < 2: continue
                
                current = float(closes.iloc[-1])
                prev = float(closes.iloc[-2])
                change = current - prev
                change_p = (change / prev) * 100
                
                results.append({
                    "symbol": sym,
                    "name": names.get(sym, sym),
                    "price": current,
                    "change": change,
                    "change_p": change_p
                })
            except: continue
            
        return results
    except Exception as e:
        print(f"Pulse Error: {e}")
        return []

# --- Stock History for Charts ---

# --- Analytics Endpoint ---
@app.get("/api/analytics")
async def get_analytics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    portfolio = db.query(Portfolio).filter(Portfolio.user_id == current_user.id).all()
    
    if not portfolio:
        return {
            "total_value_inr": 0,
            "total_value_usd": 0,
            "health_score": 0,
            "sector_allocation": {},
            "diversity_msg": "Portfolio is empty."
        }
    
    total_value_inr = 0
    total_value_usd = 0
    sector_counts = {}
    
    for item in portfolio:
        val = item.shares * item.buy_price
        
        # Currency Separation
        curr_code = "USD"
        if ".NS" in item.symbol or ".BO" in item.symbol:
            total_value_inr += val
            curr_code = "INR"
        else:
            total_value_usd += val
            curr_code = "USD"
        
        # Stored Sector Logic (Self-Healing)
        sec = item.sector if item.sector and item.sector != "General" else None
        
        if not sec:
            # Live Fetch & Update (Fixes legacy data permanently)
            try:
                print(f"Healing sector for {item.symbol}...")
                t_info = yf.Ticker(item.symbol).info
                real_sector = t_info.get("sector", "Other")
                
                # Update DB for future speed
                item.sector = real_sector
                sec = real_sector
                db.add(item) # Queue update
            except Exception as e:
                print(f"Sector Fetch Fail: {e}")
                sec = "Other"
        
        # Commit any healed sectors
        try: db.commit()
        except: pass
        
        # Normalize sector value to a single base (USD) for the Pie Chart share if needed
        # Or just sum raw values (Mixed currency pie charts are tricky, but simplest is raw number magnitude)
        # For Health Score, magnitude matters less than count/distribution.
        sector_counts[sec] = sector_counts.get(sec, 0) + val

    # Health Score uses combined magnitude roughly
    combined_total = total_value_usd + (total_value_inr / 83) # Approx convert to USD for score calc
    max_sector_share = 0
    
    if combined_total > 0:
         # Normalize sector counts for score
         # This is an approximation
         max_val = max(sector_counts.values())
         max_sector_share = max_val / (sum(sector_counts.values()))
    
    diversity_score = 100
    if max_sector_share > 0.5: diversity_score -= 40
    elif max_sector_share > 0.3: diversity_score -= 20
    if len(portfolio) < 3: diversity_score = max(0, diversity_score - 30)
    
    msg = "Great diversity!"
    if diversity_score < 50: msg = "High concentration risk detected."
    elif diversity_score < 75: msg = "Good start, consider more sectors."

    # concentration data: weight of each stock in the total magnitude
    concentration = {}
    if combined_total > 0:
        for item in portfolio:
            item_val_usd = (item.shares * item.buy_price) / (1 if curr_code == "USD" else 83)
            concentration[item.symbol] = concentration.get(item.symbol, 0) + (item_val_usd / combined_total) * 100

    top_sec = "None"
    if sector_counts:
        top_sec = max(sector_counts, key=sector_counts.get)

    return {
        "total_value_inr": total_value_inr,
        "total_value_usd": total_value_usd,
        "health_score": diversity_score,
        "sector_allocation": sector_counts,
        "concentration_data": concentration,
        "top_sector": top_sec,
        "diversity_msg": msg,
        "count": len(portfolio)
    }

# --- Market Status & Indices Endpoint ---
@app.get("/api/market-status")
async def get_market_status():
    """Fetches NIFTY 50 and SENSEX live data"""
    try:
        tickers = ["^NSEI", "^BSESN"]
        # period="5d" is safer to get a valid 'prev close' if today is holiday/weekend
        data = yf.download(tickers, period="5d", group_by='ticker', threads=True)
        results = []
        for symbol, label in [("^NSEI", "NIFTY 50"), ("^BSESN", "SENSEX")]:
             try:
                 s_data = data[symbol] if len(tickers) > 1 else data
                 if s_data.empty: continue
                 
                 # Get latest valid close
                 current = s_data['Close'].dropna().iloc[-1]
                 # Get prev valid close for change calc
                 prev = s_data['Close'].dropna().iloc[-2]
                 
                 change = current - prev
                 change_p = (change / prev) * 100
                 
                 results.append({
                     "name": label,
                     "price": float(current),
                     "change": float(change),
                     "change_p": float(change_p)
                 })
             except Exception: 
                 # Fallback for display if calculation fails
                 results.append({
                     "name": label, 
                     "price": 0.0, 
                     "change": 0.0, 
                     "change_p": 0.0 
                 })
                 continue
        return results
    except Exception: return []

# --- Stock History for Charts ---
@app.get("/api/stock/history/{symbol}")
async def get_stock_history(symbol: str):
    try:
        full_sym = symbol
        if "." not in symbol and " " not in symbol and len(symbol) < 6:
             pass # Assume US if no dot, logic handled elsewhere or passed directly
        
        # Download 1mo data
        # Interval 1d is standard for this dashboard chart
        df = yf.download(full_sym, period="1mo", interval="1d")
        if df.empty: return []
        
        dates = df.index.strftime('%Y-%m-%d').tolist()
        prices = df['Close'].tolist()
        
        return {"dates": dates, "prices": prices}
    except: return []

# --- Dynamic Market Discovery Logic ---
# --- Dynamic Market Discovery Logic ---
import pandas as pd
from io import StringIO

async def get_dynamic_tickers(market: str):
    """Fetches live ticker lists from safe public sources (Wikipedia) to avoid hardcodes."""
    try:
        if market == "Indian":
            # Access Wikipedia for Nifty 50
            url = "https://en.wikipedia.org/wiki/NIFTY_50"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code != 200: raise Exception(f"Wiki 403/404: {res.status_code}")
            
            # Parse Table 1 (Index 1 usually contains constituents)
            tables = pd.read_html(StringIO(res.text))
            df = tables[1] 
            
            tickers = []
            for _, row in df.iterrows():
                sym = str(row['Symbol'])
                name = str(row['Company name'])
                if not sym.endswith('.NS'): sym += '.NS'
                tickers.append({"symbol": sym, "name": name})
            return tickers
            
        else:
            # S&P 500 from Wikipedia
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            headers = {'User-Agent': 'Mozilla/5.0'}
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code != 200: raise Exception(f"Wiki 403/404: {res.status_code}")
            
            df = pd.read_html(StringIO(res.text))[0] # S&P 500 is usually Table 0
            
            tickers = []
            for _, row in df.iterrows():
                tickers.append({"symbol": str(row['Symbol']), "name": str(row['Security'])})
            return tickers
            
    except Exception as e:
        print(f"Discovery Error: {e}")
        return []

@app.get("/api/scanner")
async def scan_market(market: str = "Indian", sort_by: str = "gainers", count: int = 50):
    """
    Real-time Market Scanner that discovers stocks dynamically.
    """
    # 1. Get Live Universe
    raw_list = await get_dynamic_tickers(market)
    
    # Create map for quick lookup: symbol -> {name}
    meta_map = {item["symbol"]: item for item in raw_list}
    tickers = list(meta_map.keys())[:count] # Limit for performance
    
    results = []
    try:
        # 1. Fetch live price data (Batch)
        # Using period="1d" gives us Open/Close to calculate change
        data = yf.download(tickers, period="5d", group_by='ticker', threads=True)
        
        import math
        
        for symbol in tickers:
            try:
                # Extract data for this ticker
                # yfinance returns a DataFrame with MultiIndex if multiple tickers
                stock_data = data[symbol] if len(tickers) > 1 else data
                
                if stock_data.empty or len(stock_data) < 2: continue
                
                # Get latest close and previous close
                # using .iloc[-1] for current and .iloc[-2] for prev_close helps avoid 'NaN' open issues
                current = stock_data['Close'].iloc[-1]
                prev_close = stock_data['Close'].iloc[-2]
                
                # DEBUG: Print prices to see why change is 0
                # print(f"DEBUG {symbol}: Curr={current}, Prev={prev_close}")

                if math.isnan(current) or math.isnan(prev_close): continue
                
                change_pct = ((current - prev_close) / prev_close) * 100
                
                # Volume check (Rough categorization)
                volume = stock_data['Volume'].iloc[-1] if 'Volume' in stock_data else 0
                
                # Determine Category (Gainers/Losers) - computed live
                # Market Cap Proxy: We don't have Market Cap in batch download
                # We will classify by Price Range as a simple visual proxy for now or just skip it
                
                # Determine Sector (Heuristic to avoid 100 API calls for .info)
                # Ideally, we would fetch .info lazy but that is too slow.
                # For this "Scanner", we'll infer minimal tags or return "General"
                # User asked for no hardcodes, so we won't fake it. 
                # We'll just leave sector blank or fetch if needed in a 'detail' view.
                
                # Enhance with Real Metadata
                meta = meta_map.get(symbol, {})
                real_name = meta.get("name", symbol)
                exch_type = meta.get("type", "UNK")
                
                results.append({
                    "symbol": symbol,
                    "name": real_name,
                    "type": exch_type,
                    "price": float(current),
                    "change": 0.0, # Placeholder for abs change if needed, but not used by simple view
                    "change_p": float(change_pct),
                    "volume": int(volume)
                })
            except Exception:
                continue
                
        # 2. Sort/Filter Logic
        # Sort by Gainers (Desc) or Losers (Asc)
        if sort_by == "gainers":
            results.sort(key=lambda x: x["change_p"], reverse=True)
        elif sort_by == "losers":
            results.sort(key=lambda x: x["change_p"], reverse=False)
        elif sort_by == "active":
             results.sort(key=lambda x: x["volume"], reverse=True)

        return results[:count]

    except Exception as e:
        print(f"Scanner Error: {e}")
        return []

# --- Real Forecasting Endpoint ---
@app.get("/stock/forecast/{symbol}")
async def get_forecast(symbol: str):
    try:
        import pandas as pd
        from sklearn.linear_model import LinearRegression
        
        stock = yf.Ticker(symbol)
        hist = stock.history(period="6mo")
        
        if hist.empty:
            raise HTTPException(status_code=404, detail="Not enough data for forecasting")
            
        # Prepare Data
        hist = hist.reset_index()
        hist['DateOrdinal'] = pd.to_datetime(hist['Date']).map(datetime.toordinal)
        
        X = hist[['DateOrdinal']]
        y = hist['Close']
        
        model = LinearRegression()
        model.fit(X, y)
        
        # Predict next 30 days
        last_date = hist['DateOrdinal'].iloc[-1]
        future_dates_ordinal = [[last_date + i] for i in range(1, 31)]
        future_prices = model.predict(future_dates_ordinal)
        
        future_dates_str = [datetime.fromordinal(d[0]).strftime("%Y-%m-%d") for d in future_dates_ordinal]
        
        return {
            "dates": future_dates_str,
            "forecast": future_prices.tolist()
        }
    except Exception as e:
        print(f"Forecast Error: {e}")
        raise HTTPException(status_code=500, detail=f"Forecasting failed: {str(e)}")

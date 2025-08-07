from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yfinance as yf
from datetime import datetime
from bs4 import BeautifulSoup
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk
import os
import feedparser

# Setup
nltk.download("vader_lexicon")
app = FastAPI(title="Stock Market Portfolio Dashboard")
sia = SentimentIntensityAnalyzer()
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

portfolio = {}

class PortfolioItem(BaseModel):
    symbol: str
    shares: int

# News Sentiment

def get_news(symbol):
    try:
        url = f"https://www.bing.com/news/search?q={symbol}+stock&format=rss"
        feed = feedparser.parse(url)
        headlines = []

        for entry in feed.entries[:5]:
            title = entry.title
            score = sia.polarity_scores(title)["compound"]
            sentiment = (
                "Positive" if score >= 0.05 else
                "Negative" if score <= -0.05 else
                "Neutral"
            )
            headlines.append({"headline": title, "sentiment": sentiment, "score": score})

        return headlines if headlines else [{"headline": "No recent news", "sentiment": "Neutral", "score": 0}]
    except Exception as e:
        return [{"headline": "Error fetching news", "sentiment": "Neutral", "score": 0, "error": str(e)}]

# Recommendation Logic

def get_stock_recommendation(symbol):
    stock = yf.Ticker(symbol)
    hist = stock.history(period="6mo")
    if hist.empty:
        return {"recommendation": "HOLD", "reasons": ["No data"], "confidence": 0}

    hist["SMA_20"] = hist["Close"].rolling(window=20).mean()
    hist["SMA_50"] = hist["Close"].rolling(window=50).mean()
    hist["SMA_200"] = hist["Close"].rolling(window=200).mean()
    delta = hist["Close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = -delta.where(delta < 0, 0).rolling(14).mean()
    rs = gain / loss
    hist["RSI"] = 100 - (100 / (1 + rs))

    sma_20 = hist["SMA_20"].iloc[-1]
    sma_50 = hist["SMA_50"].iloc[-1]
    sma_200 = hist["SMA_200"].iloc[-1]
    last_price = hist["Close"].iloc[-1]
    rsi = hist["RSI"].iloc[-1]

    signals = []
    if sma_20 > sma_50 and sma_50 > sma_200:
        signals.append(1)
    elif sma_20 < sma_50 and sma_50 < sma_200:
        signals.append(-1)
    else:
        signals.append(0)

    if last_price > sma_20 * 1.02:
        signals.append(1)
    elif last_price < sma_20 * 0.98:
        signals.append(-1)
    else:
        signals.append(0)

    if rsi > 70:
        signals.append(-1)
    elif rsi < 30:
        signals.append(1)
    else:
        signals.append(0)

    avg_signal = sum(signals) / len(signals)
    reasons = []
    if sma_20 > sma_50:
        reasons.append("20-day MA above 50-day MA (bullish)")
    if sma_20 < sma_50:
        reasons.append("20-day MA below 50-day MA (bearish)")
    if last_price > sma_50:
        reasons.append("Price above 50-day MA (bullish)")
    if last_price < sma_50:
        reasons.append("Price below 50-day MA (bearish)")
    if rsi > 70:
        reasons.append("RSI overbought (bearish)")
    if rsi < 30:
        reasons.append("RSI oversold (bullish)")

    if avg_signal >= 0.5:
        return {"recommendation": "BUY", "reasons": reasons, "confidence": min(avg_signal * 100, 95)}
    elif avg_signal <= -0.5:
        return {"recommendation": "SELL", "reasons": reasons, "confidence": min(abs(avg_signal) * 100, 95)}
    else:
        return {"recommendation": "HOLD", "reasons": reasons, "confidence": min((1 - abs(avg_signal)) * 100, 90)}

# Portfolio metrics

def calculate_portfolio_metrics():
    total_value = 0
    total_cost = 0
    summary = []

    for symbol, entries in portfolio.items():
        try:
            stock = yf.Ticker(symbol)
            price = stock.info.get("currentPrice") or stock.info.get("regularMarketPrice")
            if price is None:
                continue

            shares = sum(e["shares"] for e in entries)
            cost = sum(e["shares"] * e["price"] for e in entries)
            value = shares * price
            pnl = value - cost
            pnl_pct = (pnl / cost) * 100 if cost else 0

            summary.append({
                "symbol": symbol,
                "shares": shares,
                "avg_cost": cost / shares,
                "current_price": price,
                "current_value": value,
                "pnl": pnl,
                "pnl_percent": pnl_pct
            })

            total_value += value
            total_cost += cost
        except Exception as e:
            print(f"Error calculating metrics for {symbol}: {e}")

    return {
        "summary": summary,
        "total_value": total_value,
        "total_investment": total_cost,
        "total_pnl": total_value - total_cost,
        "total_pnl_percent": ((total_value - total_cost) / total_cost) * 100 if total_cost else 0
    }

@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/stock/{symbol}")
def get_stock_data(symbol: str):
    try:
        stock = yf.Ticker(symbol)
        info = stock.info
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if price is None:
            raise HTTPException(status_code=404, detail="Price not found")

        now = datetime.now().isoformat()
        sentiment_news = get_news(symbol)
        recommendation = get_stock_recommendation(symbol)
        scores = [s["score"] for s in sentiment_news]
        avg_sentiment = sum(scores) / len(scores) if scores else 0
        sentiment = "Positive" if avg_sentiment >= 0.05 else "Negative" if avg_sentiment <= -0.05 else "Neutral"

        return {
            "symbol": symbol,
            "price": price,
            "currency": info.get("currency", "USD"),
            "recommendation": recommendation["recommendation"],
            "news_sentiments": sentiment_news,
            "company_name": info.get("longName", symbol),
            "timestamp": now,
            "sentiment": sentiment,
            "sentiment_score": avg_sentiment,
            "reasons": recommendation["reasons"],
            "confidence": recommendation["confidence"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching stock data: {e}")

@app.get("/stock-chart/{symbol}")
def get_stock_chart(symbol: str):
    try:
        stock = yf.Ticker(symbol)
        hist = stock.history(period="6mo")
        if hist.empty:
            raise HTTPException(status_code=404, detail="No chart data available")

        dates = hist.index.strftime('%Y-%m-%d').tolist()
        close_prices = hist['Close'].tolist()

        chart = {
            "data": [
                {
                    "x": dates,
                    "y": close_prices,
                    "type": "scatter",
                    "mode": "lines",
                    "name": symbol,
                    "line": {"color": "#3498db"}
                }
            ],
            "layout": {
                "title": f"{symbol} Price Chart",
                "xaxis": {"title": "Date"},
                "yaxis": {"title": "Price (USD)"}
            }
        }
        return chart
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chart fetch error: {e}")

@app.post("/portfolio/add")
def add_to_portfolio(item: PortfolioItem):
    try:
        symbol = item.symbol
        shares = item.shares

        stock = yf.Ticker(symbol)
        price = stock.info.get("currentPrice") or stock.info.get("regularMarketPrice")
        if price is None:
            raise HTTPException(status_code=404, detail="Stock price not available")

        entry = {
            "symbol": symbol,
            "shares": shares,
            "price": price,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "recommendation": get_stock_recommendation(symbol)["recommendation"]
        }

        if symbol not in portfolio:
            portfolio[symbol] = []
        portfolio[symbol].append(entry)

        return {
            "message": f"Added {shares} shares of {symbol} to portfolio.",
            "symbol": symbol,
            "shares": shares,
            "price": price
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add stock to portfolio. Error: {str(e)}")

@app.get("/portfolio-data")
def get_portfolio_data():
    return {"portfolio": portfolio}

# 📊 stock_details.html Documentation

This page provides the deep-dive analysis for an individual stock. It is accessed by clicking on any stock symbol in the dashboard or search results.

## 🔍 Data Fetching

### 1. Symbol Extraction

```mermaid
graph TD
    URL[Page URL] --> Path[Extract Ticker from Path]
    Path --> Init[init Function]
    Init --> Hist[Fetch History API]
    Init --> AI[Fetch AI Verdict API]
    Hist --> Chart[Render Chart.js]
    AI --> Markdown[Parse Markdown Bullet Points]
    Markdown --> UI[Display on Screen]
```

The script extracts the ticker symbol directly from the URL path:
```javascript
const symbol = window.location.pathname.split('/').pop();
```

### 2. Time-Range History (`updateRange`)
When a user clicks "1M", "1Y", etc., the `updateRange` function calls the backend endpoint `/api/stock/history/{symbol}?period={period}`.
- It destroys the old chart and creates a new one with the fresh dates and prices.

## 🎨 Visualization

### The Main Chart (`renderChart`)
- Uses **Chart.js** with a smooth "Line" type.
- **Gradient Fill**: Uses a linear gradient from the theme's primary blue to transparent, creating a professional "glow" under the price line.
- **Tooltips**: Customized to show the currency symbol (₹) and high-precision prices.

## 🤖 AI Integration
The page calls the `/stock/{symbol}` endpoint to get the **AI Analyst Verdict**.
- It uses **`marked.js`** to parse the AI's reasoning (which is written in Markdown) into beautiful HTML bullet points.
- It identifies if the stock is "Oversold" or "Bullish" and displays it in the centered AI Card.

## 💰 Trading Simulation
- **`handleBuy`**: A simple function that takes the current price and user-input quantity to "buy" the stock, adding it to the database portfolio.

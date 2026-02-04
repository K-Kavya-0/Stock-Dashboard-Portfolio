# 🖼️ index.html Documentation

The `index.html` is the primary interface for FinWiz, structured as a **Single-Page Application (SPA)**.

## 🏗️ UI Sections (Tabs)

The body is divided into several `<div class="tab-content">` blocks. Only one is visible at a time.
- **`#dashboard`**: Shows the Net Worth card, Top Movers, and Global Market Pulse.
- **`#explore`**: The search interface for finding new stocks.
- **`#analytics`**: Displays the AI Health Score, Sector Pie Chart, and Concentration Bar Chart.
- **`#portfolio`**: A table of all current holdings with real-time AI signals.
- **`#profile`**: Personal info and detailed net worth breakdown.

## ⚙️ Core JavaScript Logic

### 1. Tab Navigation (`switchTab`)

```mermaid
graph LR
    Nav[Click Nav Item] --> Switch[switchTab]
    Switch --> Hide[Hide All Tabs]
    Switch --> Show[Show Active Tab]
    Show --> Load{Lazy Load?}
    Load -- Yes --> Data[Fetch API for specific tab]
    Load -- No --> Idle[Tab Ready]
```

Changes the "active" class on sidebar items and content divs. It also triggers data loading for specific tabs (e.g., `loadAnalytics()` only runs when you click the Analytics tab to save performance).

### 2. Live Portfolio (`loadPortfolio`)
- Fetches data from `/portfolio`.
- Dynamically creates `<tr>` rows for the holdings table.
- **Name-Symbol Hierarchy**: Displays the bold Company Name with the ticker symbol underneath for easier reading.
- Colorizes the **AI Verdict** (Buy = Green, Sell = Red) to give instant visual feedback.

### 3. Market Pulse (`loadMarketPulse`)
Fetches global indices (Gold, BTC, etc.) and uses **Plotly.js** to render small context graphs for the dashboard.

### 4. Smart Scanner (`runScanner`)
Allows users to switch between "Indian" and "Global" markets and sort by "Gainers" or "Losers".

### 5. Sector Visuals (`renderSectorChart`)
- Uses **Chart.js**.
- Generates a Doughnut chart.
- **NEW**: Injects a custom HTML legend `#sectorLegend` so users can see exact percentage names and colors side-by-side with the chart.

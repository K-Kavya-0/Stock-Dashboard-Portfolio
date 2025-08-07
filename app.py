from flask import Flask, jsonify
import plotly.graph_objs as go

app = Flask(__name__)

@app.route('/stock/<symbol>', methods=['GET'])
def get_stock(symbol):
    # Replace this dummy data with your real logic (e.g., database call or external API)
    data = {
        "symbol": symbol.upper(),
        "currency": "USD",
        "price": 150.25,
        "recommendation": "Buy",
        "news_sentiments": [
            {"headline": "Market shows positive signs", "sentiment": "Positive"},
            {"headline": "Analysts optimistic about growth", "sentiment": "Positive"}
        ]
    }
    return jsonify(data)

@app.route('/stock_chart/<symbol>', methods=['GET'])
def get_stock_chart(symbol):
    # Create dummy chart data. Replace with your logic to fetch/generate actual chart data.
    dates = ["2025-03-17", "2025-03-18", "2025-03-19", "2025-03-20", "2025-03-21"]
    prices = [150, 152, 151, 153, 155]
    
    trace = go.Scatter(
        x=dates,
        y=prices,
        mode='lines+markers',
        name=f'{symbol.upper()} Price'
    )
    layout = go.Layout(
        title=f"{symbol.upper()} Stock Price Chart",
        xaxis={"title": "Date"},
        yaxis={"title": "Price (USD)"}
    )
    chart_data = {
        "data": [trace.to_plotly_json()],
        "layout": layout.to_plotly_json()
    }
    return jsonify(chart_data)

if __name__ == '__main__':
    # Run the backend server on port 8000
    app.run(debug=True, port=8000)

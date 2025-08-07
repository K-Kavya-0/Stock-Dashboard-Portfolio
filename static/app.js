// static/app.js
let currentPrice = 0;

async function fetchStockData() {
    const symbol = document.getElementById('stockSymbol').value.toUpperCase();
    
    try {
        const response = await fetch(`/stock/${symbol}`);
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        
        const data = await response.json();
        currentPrice = data.price;

        const stockDiv = document.getElementById('stockData');
        stockDiv.innerHTML = `
            <h2>Symbol: ${data.symbol}</h2>
            <p>Latest Price: ${data.price} ${data.currency}</p>
            <p>Recommendation: ${data.recommendation}</p>
            <p>Sentiment: ${data.sentiment}</p>
            <p>Timestamp: ${data.time}</p>
        `;

        // Display news if available
        if (data.news_sentiments && data.news_sentiments.length > 0) {
            let newsHtml = '<h3>Recent News:</h3><ul>';
            data.news_sentiments.forEach(item => {
                const sentimentClass = 
                    item.sentiment === 'Positive' ? 'positive-news' : 
                    item.sentiment === 'Negative' ? 'negative-news' : 'neutral-news';
                
                newsHtml += `<li class="${sentimentClass}">${item.headline} <span>[${item.sentiment}]</span></li>`;
            });
            newsHtml += '</ul>';
            stockDiv.innerHTML += newsHtml;
        }

        // Extract dates and close prices for the chart
        const dates = data.history.map(item => item.date);
        const closes = data.history.map(item => item.close);

        // Create an enhanced trace with hover information
        const trace = {
            x: dates,
            y: closes,
            type: 'scatter',
            mode: 'lines+markers',
            line: { color: 'blue', width: 2 },
            marker: { size: 6 },
            name: symbol,
            hoverinfo: 'x+y',
            hovertemplate: 'Date: %{x}<br>Price: %{y:.2f} ' + data.currency + '<extra></extra>'
        };

        const layout = {
            title: `${symbol} Stock Price (Last 6 Months)`,
            xaxis: { 
                title: 'Date',
                tickangle: -45
            },
            yaxis: { 
                title: 'Price (' + data.currency + ')',
                tickprefix: ''
            },
            hovermode: 'closest',
            hoverlabel: { 
                bgcolor: "#FFF",
                font: { size: 12, color: "#333" },
                bordercolor: "#D3D3D3",
            },
            showlegend: true,
            legend: {
                x: 0,
                y: 1
            },
            margin: { t: 50, b: 80, l: 80, r: 30 }
        };

        Plotly.newPlot('stockChart', [trace], layout);
        
        // Enable "Buy" section after data is loaded
        document.getElementById('buySection').style.display = 'block';
        
    } catch (error) {
        document.getElementById('stockData').innerHTML = `<p class="error">Error fetching data: ${error.message}</p>`;
        console.error("Error:", error);
    }
}

function calculateInvestment() {
    const qty = parseInt(document.getElementById('quantity').value);
    const output = document.getElementById('investmentOutput');

    if (isNaN(qty) || qty <= 0) {
        output.textContent = 'Please enter a valid quantity.';
        return;
    }

    const total = (qty * currentPrice).toFixed(2);
    output.textContent = `Total Investment: ${total} USD`;
    
    // Optional: Actually add to portfolio on the backend
    addToPortfolio(document.getElementById('stockSymbol').value.toUpperCase(), qty);
}

async function addToPortfolio(symbol, shares) {
    try {
        const response = await fetch(`/portfolio/add/${symbol}?shares=${shares}`, {
            method: 'POST'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log("Added to portfolio:", data);
        
        // Show a success message
        const output = document.getElementById('investmentOutput');
        output.innerHTML += `<br><span class="success">Added to portfolio successfully!</span>`;
        
    } catch (error) {
        console.error("Error adding to portfolio:", error);
        const output = document.getElementById('investmentOutput');
        output.innerHTML += `<br><span class="error">Failed to add to portfolio: ${error.message}</span>`;
    }
}

// Add event listener for Enter key in the stock symbol input
document.addEventListener('DOMContentLoaded', function() {
    const input = document.getElementById('stockSymbol');
    input.addEventListener('keypress', function(event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            fetchStockData();
        }
    });
    
    // Also add for quantity input
    const qtyInput = document.getElementById('quantity');
    qtyInput.addEventListener('keypress', function(event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            calculateInvestment();
        }
    });
});
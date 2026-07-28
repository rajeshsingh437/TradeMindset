from fastapi import APIRouter, Response

router = APIRouter(prefix="/trades", tags=["trades"])

trade_dashboard_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TradeMindset Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 20px; color: #333; }
        .container { max-width: 900px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h1, h2 { color: #1e293b; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .card { background: #f8fafc; border: 1px solid #e2e8f0; padding: 15px; border-radius: 6px; text-align: center; }
        .card h3 { margin: 0 0 10px; font-size: 14px; color: #64748b; }
        .card p { margin: 0; font-size: 20px; font-weight: bold; color: #0f172a; }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 20px; background: #f8fafc; padding: 15px; border-radius: 6px; border: 1px solid #e2e8f0; }
        .form-grid input, .form-grid button { padding: 10px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 14px; }
        .form-grid button { background: #2563eb; color: white; border: none; font-weight: bold; cursor: pointer; }
        .form-grid button:hover { background: #1d4ed8; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
        th { background-color: #f1f5f9; color: #475569; }
        .positive { color: #16a34a; font-weight: bold; }
        .negative { color: #dc2626; font-weight: bold; }
        .delete-btn { background: #dc2626; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; }
        .delete-btn:hover { background: #b91c1c; }
        .alert { padding: 10px 15px; margin-bottom: 15px; border-radius: 4px; font-size: 14px; display: none; }
        .alert-success { background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; }
        .alert-error { background: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
    </style>
</head>
<body>

<div class="container">
    <h1>TradeMindset Dashboard</h1>

    <h2>Log New Trade</h2>
    <div id="alert-box" class="alert"></div>
    <form id="trade-form" class="form-grid" onsubmit="submitTrade(event)">
        <input type="text" id="symbol" placeholder="Symbol (e.g. RELIANCE)" required>
        <input type="number" step="any" id="entry_price" placeholder="Entry Price" required>
        <input type="number" step="any" id="exit_price" placeholder="Exit Price" required>
        <input type="number" id="quantity" placeholder="Quantity" required>
        <input type="text" id="strategy" placeholder="Strategy" required>
        <button type="submit">Log Trade</button>
    </form>
    
    <h2>Performance Summary</h2>
    <div class="metrics-grid" id="metrics">
        <div class="card"><h3>Total Trades</h3><p id="total-trades">-</p></div>
        <div class="card"><h3>Total PnL</h3><p id="total-pnl">-</p></div>
        <div class="card"><h3>Win Rate</h3><p id="win-rate">-</p></div>
        <div class="card"><h3>Wins / Losses</h3><p id="win-loss">-</p></div>
    </div>

    <h2>Logged Trades</h2>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Symbol</th>
                <th>Strategy</th>
                <th>Quantity</th>
                <th>PnL</th>
                <th>Action</th>
            </tr>
        </thead>
        <tbody id="trades-table-body">
            <tr><td colspan="6" style="text-align: center;">Loading trades...</td></tr>
        </tbody>
    </table>
</div>

<script>
    function showAlert(message, type) {
        const alertBox = document.getElementById('alert-box');
        alertBox.innerText = message;
        alertBox.className = `alert alert-${type}`;
        alertBox.style.display = 'block';
        setTimeout(() => {
            alertBox.style.display = 'none';
        }, 4000);
    }

    async function fetchDashboardData() {
        try {
            const summaryRes = await fetch('http://127.0.0.1:8000/trades/summary');
            const summary = await summaryRes.json();
            
            document.getElementById('total-trades').innerText = summary.total_trades;
            
            const pnlElement = document.getElementById('total-pnl');
            pnlElement.innerText = `₹${summary.total_pnl}`;
            pnlElement.className = summary.total_pnl >= 0 ? 'positive' : 'negative';
            
            document.getElementById('win-rate').innerText = `${summary.win_rate}%`;
            document.getElementById('win-loss').innerText = `${summary.winning_trades} / ${summary.losing_trades}`;

            const tradesRes = await fetch('http://127.0.0.1:8000/trades/');
            const data = await tradesRes.json();
            
            const tbody = document.getElementById('trades-table-body');
            tbody.innerHTML = '';
            
            if (data.trades.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align: center;">No trades logged yet.</td></tr>';
                return;
            }

            data.trades.forEach(trade => {
                const tr = document.createElement('tr');
                const pnlClass = trade.pnl >= 0 ? 'positive' : 'negative';
                tr.innerHTML = `
                    <td>${trade.id}</td>
                    <td><strong>${trade.symbol}</strong></td>
                    <td>${trade.strategy}</td>
                    <td>${trade.quantity}</td>
                    <td class="${pnlClass}">₹${trade.pnl}</td>
                    <td><button class="delete-btn" onclick="deleteTrade(${trade.id})">Delete</button></td>
                `;
                tbody.appendChild(tr);
            });
        } catch (error) {
            console.error('Error fetching dashboard data:', error);
        }
    }

    async function submitTrade(event) {
        event.preventDefault();
        
        const payload = {
            symbol: document.getElementById('symbol').value.toUpperCase(),
            entry_price: parseFloat(document.getElementById('entry_price').value),
            exit_price: parseFloat(document.getElementById('exit_price').value),
            quantity: parseInt(document.getElementById('quantity').value),
            strategy: document.getElementById('strategy').value
        };

        try {
            const response = await fetch('http://127.0.0.1:8000/trades/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                document.getElementById('trade-form').reset();
                showAlert('Trade logged successfully!', 'success');
                fetchDashboardData();
            } else {
                showAlert('Failed to log trade. Please check your inputs.', 'error');
            }
        } catch (error) {
            console.error('Error logging trade:', error);
            showAlert('Network error occurred while logging trade.', 'error');
        }
    }

    async function deleteTrade(tradeId) {
        if (!confirm(`Are you sure you want to delete trade #${tradeId}?`)) return;

        try {
            const response = await fetch(`http://127.0.0.1:8000/trades/${tradeId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                showAlert(`Trade #${tradeId} deleted successfully.`, 'success');
                fetchDashboardData();
            } else {
                showAlert('Failed to delete trade.', 'error');
            }
        } catch (error) {
            console.error('Error deleting trade:', error);
            showAlert('Network error occurred while deleting trade.', 'error');
        }
    }

    fetchDashboardData();
</script>

</body>
</html>'''

@router.get("/", response_class=Response)
async def get_trade_dashboard():
    return Response(content=trade_dashboard_html, media_type="text/html")
from fastapi import APIRouter

router = APIRouter(prefix="/trades", tags=["trades"])

# (Keep your existing database models and other route endpoints here)

@router.get("/summary")
def get_trades_summary():
    # Example logic - replace with your actual database query logic
    # trades = db.query(Trade).all()
    
    # Placeholder logic matching your dashboard expectations:
    return {
        "total_trades": 5,
        "total_pnl": 1950,
        "win_rate": 40,
        "winning_trades": 2,
        "losing_trades": 3
    }
@router.get("/")
def get_trades():
    # Example logic querying your database:
    # trades = db.query(Trade).all()
    # return {"trades": trades}
    
    # Or if your frontend expects an array directly or wrapped in an object, match your schema:
    return {"trades": [...] }
from fastapi import APIRouter

router = APIRouter(prefix="/trades", tags=["trades"])

@router.get("/")
def get_trades():
    # Replace this with your actual database query, e.g.:
    # trades = db.query(Trade).all()
    # return {"trades": trades}
    
    # Or example data matching your dashboard:
    return {
        "trades": [
            {"id": 1, "symbol": "RELIANCE", "strategy": "Breakout", "quantity": 50, "pnl": 1200},
            {"id": 2, "symbol": "TCS", "strategy": "Swing", "quantity": 30, "pnl": 750}
        ]
    }
@router.get("/summary")
def get_trades_summary():
    # Replace with your actual calculations or database queries
    return {
        "total_trades": 2,
        "total_pnl": 1950,
        "win_rate": 100,
        "winning_trades": 2,
        "losing_trades": 0
    }
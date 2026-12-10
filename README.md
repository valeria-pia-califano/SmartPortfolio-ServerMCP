# SmartPortfolio – MCP servers for financial analysis with Claude

SmartPortfolio connects Claude to real market data through three **MCP (Model Context Protocol) servers**. Instead of relying on the model's general knowledge, Claude can fetch up-to-date prices and news, compute technical indicators with a fixed and reproducible pipeline, draw candlestick charts and manage a simulated stock portfolio, all through natural-language requests.

> Example requests: *"What's the volatility of NVDA over the last 20 days?"*, *"Show me a candlestick chart of TSLA"*, *"Any news on MSFT from the last 3 days?"*, *"Add 5 AAPL shares bought at 190 with a 4% stop-loss"*, *"Has any of my stocks hit its stop-loss?"*

## Architecture

```
            ┌──────────────────────────┐
            │   Claude (MCP host)      │
            └────────────┬─────────────┘
                         │ JSON-RPC over stdio
        ┌────────────────┼──────────────────┐
        ▼                ▼                  ▼
 Finance_server   MarketNews_server   StockPortfolio_server
        │                │                  │
        │                │                  ├── data/my_portfolio.json
        └──── get_daily_data ◄──────────────┘
                 │                │
                 ▼                ▼
        Alpha Vantage API (TIME_SERIES_DAILY, NEWS_SENTIMENT)
```

`get_daily_data.py` is a shared module: both the finance and the portfolio servers use it to download daily OHLCV data, so the data-access logic lives in one place. Requests are asynchronous (`httpx`) and cached with `async_lru`, which avoids repeated calls to the API for the same symbol.

## Servers and tools

### Finance_server (`finance_server.py`)

| Tool | What it does |
|---|---|
| `calculate_finance_stats(symbol, window=20)` | Computes technical indicators over the last `window` days: simple moving average (SMA), exponential moving average (EMA), daily return, volatility (standard deviation of daily returns), average volume and the high–low range of the last session |
| `candlestick_chart(symbol)` | Draws a candlestick chart with a volume panel using `mplfinance`, saves it as a PNG in the `charts/` folder and returns it to Claude as an image |

### MarketNews_server (`market_news_server.py`)

| Tool | What it does |
|---|---|
| `get_latest_news(symbol, days=1)` | Returns up to 10 recent news items (summary and source URL) for a ticker from the last `days` days, using Alpha Vantage's `NEWS_SENTIMENT` endpoint |

### StockPortfolio_server (`stock_portfolio_server.py`)

The portfolio is stored in `data/my_portfolio.json`.

| Tool | What it does |
|---|---|
| `show_portfolio()` | Returns the whole portfolio |
| `add_stock(symbol, quantity, buy_price, stop_loss_pct=0.03)` | Adds a stock, or increases an existing position and updates the average buy price (weighted average) |
| `remove_stock(symbol, quantity)` | Reduces a position, or removes the stock completely if the quantity covers the whole position |
| `modify_stop_loss_pct(symbol, new_value)` | Changes the stop-loss percentage of a stock |
| `check_stop_loss(symbol)` | Compares the latest closing price with the stop-loss level (`BuyPrice × (1 − StopLoss_pct)`) and warns the user if it has been reached, without selling automatically |

## Project structure

```
smartportfolio-mcp/
├── finance_server.py
├── market_news_server.py
├── stock_portfolio_server.py
├── get_daily_data.py          # shared data-access module
├── data/
│   └── my_portfolio.json      # simulated portfolio
├── charts/                    # generated charts (created automatically, not committed)
├── docs/
│   └── Documento_tecnico_ServerMCP.docx   # technical report (Italian)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

**1. Install the dependencies** (Python 3.10 or later):

```bash
pip install -r requirements.txt
```

**2. Add your API keys.** Get a free key from [Alpha Vantage](https://www.alphavantage.co/support/#api-key), copy `.env.example` to `.env` and fill it in:

```
AV_daily_data=your_api_key_here
AV_market_news=your_api_key_here
```

`.env` is listed in `.gitignore` and must never be committed.

**3. Register the servers in Claude Desktop.** Open *Settings → Developer → Edit Config* and add the three servers to `claude_desktop_config.json`, replacing the paths with the ones on your computer:

```json
{
  "mcpServers": {
    "finance": {
      "command": "python",
      "args": ["C:\\path\\to\\smartportfolio-mcp\\finance_server.py"]
    },
    "market-news": {
      "command": "python",
      "args": ["C:\\path\\to\\smartportfolio-mcp\\market_news_server.py"]
    },
    "stock-portfolio": {
      "command": "python",
      "args": ["C:\\path\\to\\smartportfolio-mcp\\stock_portfolio_server.py"]
    }
  }
}
```

Restart Claude Desktop: the tools appear in the chat's tools menu.

## Evaluation (summary)

- **Portfolio tools:** adding, removing, re-averaging the buy price and updating stop-loss levels all behaved correctly in testing, including edge cases such as removing more shares than are held.
- **External APIs:** all `TIME_SERIES_DAILY` requests succeeded; `NEWS_SENTIMENT` occasionally returned an empty feed.
- **Latency:** indicator calculations took about 20–30 ms; generating and saving a candlestick chart about 5 s.
- **Compared with Claude alone:** without the servers, answers relied on outdated information (news from 2024 in our tests) and charts were regenerated from scratch each time; with the servers, data come from a defined pipeline and results are reproducible.

The full analysis is in the technical report in `docs/`.

## Limitations and next steps

- The portfolio is a JSON file: fine for personal or experimental use, but a database would be needed for multiple users or larger volumes.
- The Alpha Vantage free tier has a low daily request limit, so many requests in a short time can fail.
- Possible extensions: more indicators (RSI, MACD), alerts on stop-loss, a database backend, a remote (HTTP) transport.

## Disclaimer

This is a university project for educational purposes. The portfolio is simulated and nothing produced by these tools is financial advice.

## Author

Valeria Pia Califano · [GitHub](https://github.com/valeria-pia-califano)

Built with Python, FastMCP, pandas, mplfinance, httpx and the Alpha Vantage API.

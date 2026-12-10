"""
======================================================
     FINANCE_SERVER
======================================================
"""

import pandas as pd
from typing import Dict
import mplfinance as mpf
from fastmcp import FastMCP
from fastmcp.utilities.types import Image
from functools import reduce
from datetime import datetime
from pathlib import Path
from get_daily_data import get_daily_data

mcp = FastMCP(name= "Finance_server")

# Cartella in cui salvare i grafici, accanto a questo file (funziona su qualsiasi computer)
CHARTS_DIR = Path(__file__).parent / "charts"
CHARTS_DIR.mkdir(exist_ok=True)

@mcp.tool()
async def calculate_finance_stats(symbol: str, window: int = 20) -> Dict:
    """
    Calcola statistiche finanziarie per un simbolo specifico.
    
    Argomenti:
        symbol (str): simbolo del titolo (es. "AAPL").
        window (int): numero di giorni per calcolare le medie e la volatilità.
    
    Returns:
        dict: dizionario con SMA, EMA, rendimento giornaliero, volatilità,
              media dei volumi e range High-Low.
    """
    
    df = await get_daily_data(symbol)
    if df is None:
        return {"error" : "Data not available"}
    last_window = df.iloc[-window:] #ottengo 
    closes = last_window["Close"]
    
    # Simple Moving Average (SMA)
    sma = round(closes.mean(),3)
    
    # Rendimento giornaliero
    daily_return = round(((closes.iloc[-1] - closes.iloc[-2])/ closes.iloc[-2]),3)
    
    # Exponential Moving Average (EMA)
    alpha = 2/(window+1)
    ema = reduce(lambda prev_ema, close_value: alpha*close_value + (1-alpha)*prev_ema , closes.iloc[1:], closes.iloc[0])
    
    # Volatilità basata sui rendimenti giornalieri
    daily_returns = closes.pct_change().dropna()
    volatility = round(daily_returns.std(),4)
    
    # Media dei volumi
    volumes = last_window["Volume"]
    sma_volume = round(volumes.mean(),3)
    
    # High - Low range percentuale
    high = last_window["High"].iloc[-1]
    low = last_window["Low"].iloc[-1]
    hlr = float(round((high - low) / closes.iloc[-1] *100,2))
    
    return {"simple moving average" : sma, "daily return" : daily_return, "exponential moving average": float(round(ema,3)), "volatility" : volatility, "volume sma": sma_volume, "high-low range": hlr }

@mcp.tool()
async def candlestick_chart(symbol : str) -> Image:
    """
    Genera un grafico candlestick per il simbolo specificato e lo salva come immagine.

    Argomenti:
        symbol (str): simbolo del titolo.

    Returns:
        Image: oggetto con il percorso del file dell'immagine salvata.
    """
    df = await get_daily_data(symbol)
    if df is None:
        return {"error" : "Data not available"}  
    
     
    # Crea la figura e gli assi del grafico con mplfinance.
    # type='candle': Specifica il tipo di visualizzazione a candele.
    # volume=True: Aggiunge il pannello separato per l'istogramma del volume.
    # returnfig=True: Forza la restituzione degli oggetti Matplotlib 'fig' e 'axes'.
    
    now = datetime.now().strftime("%Y-%m-%d") 
    fig, axes = mpf.plot(df, type='candle', style='yahoo', figsize=(14, 7),title=f"{symbol} - Candlestick Chart - {now}",volume=True,returnfig=True)  
    filepath = str(CHARTS_DIR / f"{symbol}_Candlestick_{now}.png")
    fig.savefig(filepath, dpi = 100, format = "png")       
    
    # Restituisce l'oggetto Image del framework, includendo il percorso del file salvato.
    
    return Image(path= filepath) 


if __name__ == "__main__":
    mcp.run(transport="stdio")  # avvia il server e rimane in ascolto

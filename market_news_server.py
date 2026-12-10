"""
======================================================
       MARKET_NEWS_SERVER
======================================================
"""

from mcp.server.fastmcp import FastMCP
from datetime import datetime, timedelta
import httpx
from dotenv import load_dotenv
import os
from typing import Dict, Tuple


mcp =  FastMCP(name= "MarketNews_server")

load_dotenv()
api = os.getenv("AV_market_news")

@mcp.tool()
async def get_latest_news(symbol:str, days:int = 1) -> Dict[str,Tuple[str,str]]:
    """
    Recupera le notizie più recenti per un simbolo azionario in un intervallo di giorni.
    
    Argomenti:
        symbol (str): Il ticker del titolo (es. 'AAPL', 'TSLA').
        days (int): Numero di giorni indietro da cui iniziare la ricerca (default 1 giorno).
        
    Returns:
        Dict: Un dizionario con un messaggio di successo o errore, o una lista di notizie.
    """
    
    #1. Calcolo dell'Intervallo Temporale
    time_to = datetime.now()
    time_from = time_to - timedelta(days = days)
    time_from_str = time_from.strftime("%Y%m%dT%H%M")
    
    #2. Costruzione dell'URL dell'API
    url = f"https://www.alphavantage.co/query?function=NEWS_SENTIMENT&tickers={symbol}&time_from={time_from_str}&limit=10&apikey={api}"
    
    #3. Esecuzione della Richiesta Asincrona
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        
        json_response = response.json()
    
    # 4. Estrazione del Feed di Notizie (List[Dict])
    feed = json_response.get("feed") or json_response.get("items")
    
    # 5. Gestione Nessuna Notizia Trovata
    if not feed :
        return {"messaggio": "Nessuna notizia trovata nel periodo richiesto"}
    
    # 6. Formattazione dei risultati
    news_dict = {f"Notizia_{i}" : (article["summary"], article["url"]) for i, article in enumerate(feed,1)}
    
    # 7. Risultato
    return news_dict




if __name__ == "__main__":
    mcp.run(transport="stdio")
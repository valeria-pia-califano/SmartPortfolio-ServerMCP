"""
======================================================
     GET_DAILY_DATA
======================================================
"""

import pandas as pd
from async_lru import alru_cache
from typing import Optional
import httpx
from dotenv import load_dotenv
import os


# Carica le variabili d'ambiente dal file .env
load_dotenv()
# Recupera la chiave API
API_KEY = os.getenv("AV_daily_data")

@alru_cache() 
async def get_daily_data(symbol:str) -> Optional[pd.DataFrame]:
    """
    Recupera i dati storici giornalieri (Open, High, Low, Close, Volume) 
    per un dato simbolo azionario utilizzando l'API Alpha Vantage.
    
    Argomenti:
        symbol (str): Il ticker del titolo (es. 'AAPL', 'MSFT', 'BTCUSD').

    Returns:
        pd.DataFrame: Un DataFrame Pandas ordinato con i dati finanziari storici, 
                      con le colonne tipizzate come float e l'indice come datetime.
        None: in caso di fallimento della richiesta (simbolo non valido, limite API raggiunto, ecc.).
    """
    
    # 1. Costruzione dell'URL dell'API
    url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={symbol}&apikey={API_KEY}"
    
    # 2. Esecuzione della richiesta asincrona
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
    
    #3. Conversione della Risposta
    response_json = response.json()
    
    #4. Controllo degli Errori
    if "Time Series (Daily)" not in response_json: #controlla se la richiesta è andata a buon fine
        return None
        
    #5. Estrazione dei Dati
    data = response_json["Time Series (Daily)"]
    
    #6. Trasformazione in DataFrame Pandas
    df = pd.DataFrame(data).T
    
    #7. Pulizia e Preparazione del DataFrame
    #Converte l'indice (le date) in oggetti datetime standard di Pandas.
    df.index = pd.to_datetime(df.index)
    
    # Ordina il DataFrame in base all'indice (data), dal meno recente al più recente (necessario per l'analisi).
    df = df.sort_index()
    
    # Rinomina le colonne per standardizzarle (Alpha Vantage usa nomi numerici come "1. open").
    df.columns = ["Open", "High", "Low", "Close", "Volume"]
    
    # Esegue il casting: converte esplicitamente le colonne dei prezzi e del volume 
    # da stringhe al tipo numerico float, necessario per i calcoli.
    df[["Open", "High", "Low", "Close", "Volume"]] = df[["Open", "High", "Low", "Close", "Volume"]].astype(float)
    
    #8. Risultato
    return df
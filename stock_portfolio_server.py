
"""
======================================================
     STOCK_PORTFOLIO_SERVER
======================================================
"""

from fastmcp import FastMCP
import json
from get_daily_data import get_daily_data
from typing import Dict, Union
from pathlib import Path



mcp = FastMCP(name= "StockPortfolio_server")

# Ottieni la directory dove si trova questo file Python
SERVER_DIR = Path(__file__).parent

# Percorso assoluto al file JSON
PORTFOLIO_PATH = SERVER_DIR / "data" / "my_portfolio.json"


PortfolioType = Dict[str, Dict[str, Union[float, int]]]

def load_stock_portfolio() ->  PortfolioType:
    """
    Carica il portafoglio titoli dal file JSON.
    """
    if not PORTFOLIO_PATH.exists():
        return {}
    
    with PORTFOLIO_PATH.open("r", encoding= "utf-8") as f:
        portfolio = json.load(f)["portfolio"]
        return portfolio
    

def save_stock_portfolio(portfolio : PortfolioType) -> None:
    """
    Salva lo stato corrente del portafoglio nel file JSON.
    """
    PORTFOLIO_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    with PORTFOLIO_PATH.open("w", encoding="utf-8") as f:
        json.dump({"portfolio": portfolio},f,indent=2)
        

def calculate_stop_loss(symbol : str) -> float:
    """
    Calcola il prezzo di Stop Loss per un titolo specifico basato sul prezzo di acquisto
    e sulla percentuale di Stop Loss definita nel portafoglio.
    
    Argomenti:
        symbol (str): Il ticker del titolo.
        
    Returns:
        float: Il prezzo calcolato dello Stop Loss.
        
    """
    portfolio = load_stock_portfolio()
    
    if symbol not in portfolio:
        raise KeyError(f"Stock '{symbol}' not found in portfolio")
    
    stock = portfolio[symbol]
    
    stop_loss = round(stock["BuyPrice"] - (stock["BuyPrice"] * stock["StopLoss_pct"]), 2)
    
    return stop_loss

    
@mcp.tool()
def show_portfolio():
    """
    Restituisce l'intero portafoglio titoli caricato dal file.
    """
    portfolio = load_stock_portfolio()
    return {"status": "ok", "data": portfolio}


@mcp.tool()  
def add_stock(symbol: str,quantity: int, buy_price: float, stop_loss_pct:float = 0.03) -> Dict:
    """
    Aggiunge un nuovo titolo al portafoglio o incrementa la quantità di un titolo esistente.
    
    Argomenti:
        symbol (str): Il ticker del titolo.
        quantity (int): Numero di azioni da aggiungere.
        buy_price (float): Prezzo di acquisto.
        stop_loss_pct (float): Percentuale massima di perdita accettabile (default 3%).
        
    Returns:
        dict: Stato dell'operazione.
    """
    if quantity <= 0 or buy_price <= 0:
        raise ValueError("Quantity and BuyPrice must be positive numbers")
    
    if not (0 < stop_loss_pct < 1):
            raise ValueError ("StopLoss_pct must be between 0 and 1")
        
    portfolio = load_stock_portfolio()
    
    if symbol in portfolio:
        old_quantity = portfolio[symbol]["Quantity"]
        old_price = portfolio[symbol]["BuyPrice"]
        
        new_q = old_quantity + quantity
        new_p = (old_quantity * old_price + quantity * buy_price) / new_q
        
        portfolio[symbol]["Quantity"] = new_q
        portfolio[symbol]["BuyPrice"] = new_p
        portfolio[symbol]["StopLoss_pct"]  = portfolio[symbol].get("StopLoss_pct", stop_loss_pct)
        
    else:
        portfolio[symbol] = {"Quantity": quantity,"BuyPrice": buy_price,"StopLoss_pct": stop_loss_pct}
 
    save_stock_portfolio(portfolio) 
    return{"status": "success", "symbol": symbol, "quantity_added": quantity}


@mcp.tool() 
def remove_stock(symbol : str, quantity : int) -> Dict[str, str]:
    """
    Rimuove una specifica quantità di azioni dal portafoglio o rimuove 
    completamente il titolo se la quantità supera il totale posseduto.
    
    Argomenti:
        symbol (str): Il ticker del titolo.
        quantity (int): Numero di azioni da rimuovere.
        
    Returns:
        dict: Stato dell'operazione.
    """
    portfolio = load_stock_portfolio()
    if symbol not in portfolio:
        raise KeyError(f"Stock '{symbol}' not found in portfolio")
    
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    
    if quantity >= portfolio[symbol]["Quantity"]:
        del portfolio[symbol]
    else:
        portfolio[symbol]["Quantity"] -= quantity
        
    save_stock_portfolio(portfolio)
   
    return{"status": "success", "symbol": symbol}


@mcp.tool()
async def check_stop_loss(symbol : str) -> Dict:
    """
    Verifica se il prezzo corrente di un titolo è sceso al di sotto del suo Stop Loss 
    precedentemente calcolato, segnalando una potenziale uscita dalla posizione.

    Argomenti:
        symbol (str): Il ticker del titolo da controllare.

    Returns:
        Dict: Un dizionario con lo stato (success/error/warning) e, in caso di successo, 
              il prezzo corrente, il prezzo di Stop Loss e un messaggio di avviso.
    """
    stop_loss_value = float(calculate_stop_loss(symbol))
    try:
        df = await get_daily_data(symbol)
        if df is None:
            return {"status": "error", "message": "Data not available"}
        last_value = float(df["Close"].iloc[-1])
    except Exception as e:
        return {"status": "error", "message": str(e)}
    
    if last_value <= stop_loss_value:
        return{"Warning" : "The stop-loss has been reached. Do you want to remove the stock from the portfolio?", "Last_price": last_value, "Stop_loss_value": stop_loss_value }  
    
    return{"Status": "OK", "LastPrice": last_value, "StopLoss": stop_loss_value}


@mcp.tool()
def modify_stop_loss_pct(symbol, new_value:float):
    """
    Modifica la percentuale di Stop Loss (StopLoss_pct) per un titolo esistente nel portafoglio.

    Argomenti:
        symbol (str): Il ticker del titolo da modificare.
        new_value (float): La nuova percentuale di Stop Loss (es. 0.05 per 5%).

    Returns:
        dict: Stato dell'operazione e il nuovo valore impostato.
    """
    if not (0 < float(new_value) < 1):
        raise ValueError("StopLoss_pct must be between 0 and 1")
    
    portfolio = load_stock_portfolio()
    if symbol not in portfolio:
        raise KeyError(f"Stock '{symbol}' not found in portfolio")

    portfolio[symbol]["StopLoss_pct"] = float(new_value)
    
    save_stock_portfolio(portfolio)
    return{"status": "success", "symbol": symbol, "stop_loss_pct": new_value}
    

if __name__ == "__main__":
    mcp.run(transport="stdio") 


    
        
        
        
        
        
    

    






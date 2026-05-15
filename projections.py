import numpy as np
import pandas as pd
from macro_ingestor import run_macro_pipeline
from config import DB_SETTINGS

def generate_18_month_projections(target_instruments, simulations=2000):
    T = 1.5  
    dt = 1/12  
    steps = int(T / dt)  
    projection_results = []
    
    macro_mods = run_macro_pipeline(DB_SETTINGS)
    
    macro_profiles = {
        "JEPQ": {"drift": 0.08 + macro_mods.get("US_Tech", 0), "vol": 0.11, "is_overlay": True, "yield_ann": 0.095},
        "JPM":  {"drift": 0.10 + macro_mods.get("Global_Fin", 0), "vol": 0.18, "is_overlay": False},
        "AMZN": {"drift": 0.15 + macro_mods.get("Global_Tech", 0), "vol": 0.24, "is_overlay": False},
        "ORCL": {"drift": 0.14 + macro_mods.get("US_Tech", 0), "vol": 0.22, "is_overlay": False},
        "HSBC": {"drift": 0.07 + macro_mods.get("Global_Fin", 0), "vol": 0.16, "is_overlay": False},
        "CVX":  {"drift": 0.06, "vol": 0.19, "is_overlay": False},
        "IBM":  {"drift": 0.09 + macro_mods.get("Global_Tech", 0), "vol": 0.15, "is_overlay": False},
        "MSFT": {"drift": 0.13 + macro_mods.get("Global_Tech", 0), "vol": 0.20, "is_overlay": False}
    }
    
    print(f"\n[ANALYTICS] Initializing Macro-Calibrated 18-Month Forward Model ({simulations} paths)...")
    
    for ticker, fields in target_instruments.items():
        S0 = fields["last_price"]
        profile = macro_profiles.get(ticker, {"drift": 0.10, "vol": 0.20, "is_overlay": False})
        mu, sigma = profile["drift"], profile["vol"]
        
        paths = np.zeros((steps + 1, simulations))
        paths[0] = S0
        for t in range(1, steps + 1):
            Z = np.random.standard_normal(simulations)
            paths[t] = paths[t-1] * np.exp((mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z)
            
        terminal_prices = paths[-1]
        p25, p50, p75 = np.percentile(terminal_prices, [25, 50, 75])
        accumulated_dividends = S0 * profile.get("yield_ann", 0.0) * T if profile.get("is_overlay", False) else 0.0
            
        projection_results.append({
            "Ticker": ticker,
            "BaselinePrice": S0,
            "Proj_P25": round(p25, 4),
            "Proj_Median": round(p50, 4),
            "Proj_P75": round(p75, 4),
            "Est_Total_Yield_Cash": round(accumulated_dividends, 4),
            "Median_Return_Pct": round(((p50 + accumulated_dividends - S0) / S0) * 100, 2)
        })
        
    return pd.DataFrame(projection_results)

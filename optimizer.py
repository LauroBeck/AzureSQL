import numpy as np
import pandas as pd

def optimize_portfolio_weights(df_projections, risk_free_rate=0.045, num_portfolios=5000):
    tickers = df_projections['Ticker'].tolist()
    expected_returns = []
    for _, row in df_projections.iterrows():
        total_terminal = row['Proj_Median'] + row['Est_Total_Yield_Cash']
        ann_return = (total_terminal / row['BaselinePrice']) ** (1 / 1.5) - 1
        expected_returns.append(ann_return)
        
    expected_returns = np.array(expected_returns)
    num_assets = len(tickers)
    
    raw_corr = np.eye(num_assets)
    tech_indices = [tickers.index(t) for t in ["AMZN", "MSFT", "ORCL", "IBM"] if t in tickers]
    fin_indices = [tickers.index(t) for t in ["JPM", "HSBC"] if t in tickers]
    
    for i in tech_indices:
        for j in tech_indices:
            if i != j: raw_corr[i, j] = 0.55
    for i in fin_indices:
        for j in fin_indices:
            if i != j: raw_corr[i, j] = 0.60
            
    vol_map = {"JEPQ": 0.11, "JPM": 0.18, "AMZN": 0.24, "ORCL": 0.22, "HSBC": 0.16, "CVX": 0.19, "IBM": 0.15, "MSFT": 0.20}
    vols = np.array([vol_map.get(t, 0.20) for t in tickers])
    
    D = np.diag(vols)
    cov_matrix = D @ raw_corr @ D
    
    results = np.zeros((3, num_portfolios))
    weights_record = []
    
    print(f"[OPTIMIZER] Running MPT efficient frontier analysis ({num_portfolios} paths)...")
    for i in range(num_portfolios):
        w = np.random.random(num_assets)
        w /= np.sum(w)
        weights_record.append(w)
        
        p_return = np.sum(w * expected_returns)
        p_volatility = np.sqrt(w.T @ cov_matrix @ w)
        
        results[0, i] = p_return
        results[1, i] = p_volatility
        results[2, i] = (p_return - risk_free_rate) / p_volatility
        
    max_sharpe_idx = np.argmax(results[2])
    best_return = results[0, max_sharpe_idx]
    best_volatility = results[1, max_sharpe_idx]
    best_sharpe = results[2, max_sharpe_idx]
    best_weights = weights_record[max_sharpe_idx]
    
    allocation_map = {tickers[k]: round(best_weights[k] * 100, 2) for k in range(num_assets)}
    return allocation_map, best_return, best_volatility, best_sharpe

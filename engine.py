import pyodbc
import pandas as pd
import numpy as np
import time
import sys
from config import DB_SETTINGS, TARGET_INSTRUMENTS
from projections import generate_18_month_projections
from optimizer import optimize_portfolio_weights

def compile_connection_string():
    return (
        f"DRIVER={DB_SETTINGS['driver']};SERVER={DB_SETTINGS['server']};"
        f"DATABASE={DB_SETTINGS['database']};UID={DB_SETTINGS['username']};PWD={DB_SETTINGS['password']};"
        "Encrypt=no;TrustServerCertificate=yes;Connection Timeout=15;"
    )

def run_simulation_tick(base_data):
    updated_records = []
    for ticker, fields in base_data.items():
        volatility = 0.0015 if ticker == "JEPQ" else 0.0035
        price_shift_pct = np.random.normal(0, volatility)
        new_price = round(fields["last_price"] * (1 + price_shift_pct), 4)
        new_net_change = round(fields["net_change"] + (new_price - fields["last_price"]), 4)
        
        sign = "+" if new_net_change >= 0 else ""
        calculated_pct = (new_price - (fields["last_price"] - fields["net_change"])) / (fields["last_price"] - fields["net_change"])
        new_pct_string = f"{sign}{calculated_pct * 100:.2f}%"
        new_volume = fields["volume"] + np.random.randint(500, 7500)
        
        updated_records.append({
            "Ticker": ticker, "SecurityName": fields["name"], "LastPrice": new_price,
            "NetChange": new_net_change, "PctChange": new_pct_string, "Volume": new_volume, "MarketCap": fields["market_cap"]
        })
    return pd.DataFrame(updated_records)

def stream_pipeline_to_local_node(iterations=5, delay=1):
    conn_str = compile_connection_string()
    try:
        print(f"[CONNECT] Pointing data stream to interface: {DB_SETTINGS['server']}...")
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            working_set = {k: v.copy() for k, v in TARGET_INSTRUMENTS.items()}
            
            for loop in range(1, iterations + 1):
                print(f"[STREAM] Processing telemetry cycle execution frame ({loop}/{iterations})...")
                df_tick = run_simulation_tick(working_set)
                
                for _, row in df_tick.iterrows():
                    cursor.execute("""
                        MERGE INTO Market_Telemetry_Nodes AS target
                        USING (SELECT ? AS Ticker) AS source ON (target.Ticker = source.Ticker)
                        WHEN MATCHED THEN
                            UPDATE SET LastPrice = ?, NetChange = ?, PctChange = ?, Volume = ?, LastUpdated = GETDATE()
                        WHEN NOT MATCHED THEN
                            INSERT (Ticker, SecurityName, LastPrice, NetChange, PctChange, Volume, MarketCap_Billion)
                            VALUES (?, ?, ?, ?, ?, ?, ?);
                    """, row.Ticker, row.LastPrice, row.NetChange, row.PctChange, row.Volume,
                    row.Ticker, row.SecurityName, row.LastPrice, row.NetChange, row.PctChange, row.Volume, row.MarketCap)
                    
                    working_set[row.Ticker]["last_price"] = row.LastPrice
                    working_set[row.Ticker]["net_change"] = row.NetChange
                    working_set[row.Ticker]["volume"] = row.Volume
                conn.commit()
                time.sleep(delay)
            
            print("\n[SUCCESS] Direct data ingestion feed complete. Handing off to Analytics Engine...")
            df_projections = generate_18_month_projections(working_set)
            
            print("[WRITE] Saving analytical trajectories to local cluster storage node...")
            for _, row in df_projections.iterrows():
                cursor.execute("""
                    MERGE INTO Asset_Gain_Projections AS target
                    USING (SELECT ? AS Ticker) AS source ON (target.Ticker = source.Ticker)
                    WHEN MATCHED THEN
                        UPDATE SET BaselinePrice = ?, Projected_P25 = ?, Projected_Median = ?, Projected_P75 = ?, Est_Total_Yield_Cash = ?, Expected_Return_Pct = ?, CalculatedAt = GETDATE()
                    WHEN NOT MATCHED THEN
                        INSERT (Ticker, BaselinePrice, Projected_P25, Projected_Median, Projected_P75, Est_Total_Yield_Cash, Expected_Return_Pct)
                        VALUES (?, ?, ?, ?, ?, ?, ?);
                """, row.Ticker, row.BaselinePrice, row.Proj_P25, row.Proj_Median, row.Proj_P75, row.Est_Total_Yield_Cash, row.Median_Return_Pct,
                row.Ticker, row.BaselinePrice, row.Proj_P25, row.Proj_Median, row.Proj_P75, row.Est_Total_Yield_Cash, row.Median_Return_Pct)
            conn.commit()
            
            allocations, exp_ret, exp_vol, max_sharpe = optimize_portfolio_weights(df_projections)
            print("[WRITE] Persisting derived optimal weights matrix...")
            for ticker, weight in allocations.items():
                cursor.execute("""
                    MERGE INTO Asset_Optimal_Allocations AS target
                    USING (SELECT ? AS Ticker) AS source ON (target.Ticker = source.Ticker)
                    WHEN MATCHED THEN
                        UPDATE SET AllocationWeight_Pct = ?, Portfolio_Expected_Return = ?, Portfolio_Expected_Vol = ?, Max_Sharpe_Ratio = ?, CalculatedAt = GETDATE()
                    WHEN NOT MATCHED THEN
                        INSERT (Ticker, AllocationWeight_Pct, Portfolio_Expected_Return, Portfolio_Expected_Vol, Max_Sharpe_Ratio)
                        VALUES (?, ?, ?, ?, ?);
                """, ticker, weight, exp_ret, exp_vol, max_sharpe, ticker, weight, exp_ret, exp_vol, max_sharpe)
            conn.commit()
            
            print("\n" + "="*85)
            print("                 STARGATE OPTIMIZER: EFFICIENT FRONTIER ALLOCATION")
            print("="*85)
            print(f" Portfolio Annualized Return: {exp_ret*100:.2f}% | Expected Volatility: {exp_vol*100:.2f}%")
            print(f" Maximum Portfolio Sharpe Ratio: {max_sharpe:.4f} (Risk-Free Base: 4.50%)")
            print("-" * 85)
            print(f" {'Ticker':<12} | {'Target Allocation Weight (%)':<35} | {'Status':<15}")
            print("-" * 85)
            
            cursor.execute("SELECT Ticker, AllocationWeight_Pct FROM Asset_Optimal_Allocations WHERE AllocationWeight_Pct > 0 ORDER BY AllocationWeight_Pct DESC")
            for rec in cursor.fetchall():
                status = "CORE HOLDING" if rec[1] >= 15.0 else "TACTICAL ACC"
                print(f" {rec[0]:<12} | {rec[1]:<35}% | {status:<15}")
            print("="*85)
            cursor.close()
    except Exception as err:
        print(f"\n[FATAL] Pipeline halted: {str(err)}")
        sys.exit(1)

if __name__ == "__main__":
    stream_pipeline_to_local_node(iterations=5, delay=1)

import pyodbc
import pandas as pd

def initialize_macro_schema(cursor):
    cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Global_Macro_Telemetry')
        BEGIN
            CREATE TABLE Global_Macro_Telemetry (
                Region VARCHAR(24) PRIMARY KEY,
                IndicatorName VARCHAR(64) NOT NULL,
                April2026_Value DECIMAL(6, 3) NOT NULL,
                MovingAverage_3M DECIMAL(6, 3) NOT NULL,
                MomentumStatus VARCHAR(24) NOT NULL,
                LastUpdated DATETIME DEFAULT GETDATE()
            );
        END
    """)

def run_macro_pipeline(db_settings):
    macro_data = [
        {"Region": "US", "Indicator": "Manufacturing PMI", "Value": 50.600, "MA3M": 50.200, "Status": "EXPANSION"},
        {"Region": "Eurozone", "Indicator": "Manufacturing PMI", "Value": 51.100, "MA3M": 49.800, "Status": "EXPANSION_ACC"},
        {"Region": "Japan", "Indicator": "Manufacturing PMI", "Value": 51.650, "MA3M": 48.900, "Status": "SHARP_REBOUND"}
    ]
    df_macro = pd.DataFrame(macro_data)
    
    conn_str = (
        f"DRIVER={db_settings['driver']};SERVER={db_settings['server']};"
        f"DATABASE={db_settings['database']};UID={db_settings['username']};PWD={db_settings['password']};"
        "Encrypt=no;TrustServerCertificate=yes;"
    )
    
    drift_modifiers = {}
    try:
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            initialize_macro_schema(cursor)
            conn.commit()
            
            for _, row in df_macro.iterrows():
                cursor.execute("""
                    MERGE INTO Global_Macro_Telemetry AS target
                    USING (SELECT ? AS Region) AS source
                    ON (target.Region = source.Region)
                    WHEN MATCHED THEN
                        UPDATE SET April2026_Value = ?, MovingAverage_3M = ?, MomentumStatus = ?, LastUpdated = GETDATE()
                    WHEN NOT MATCHED THEN
                        INSERT (Region, IndicatorName, April2026_Value, MovingAverage_3M, MomentumStatus)
                        VALUES (?, ?, ?, ?, ?);
                """, row.Region, row.Value, row.MA3M, row.Status, row.Region, row.Indicator, row.Value, row.MA3M, row.Status)
            conn.commit()
            
            us_pmi = df_macro[df_macro['Region'] == 'US']['Value'].values[0]
            eu_pmi = df_macro[df_macro['Region'] == 'Eurozone']['Value'].values[0]
            jp_pmi = df_macro[df_macro['Region'] == 'Japan']['Value'].values[0]
            
            drift_modifiers["US_Tech"] = float((us_pmi - 50.0) * 0.015)
            drift_modifiers["Global_Fin"] = float((eu_pmi - 50.0) * 0.012 + (jp_pmi - 50.0) * 0.010)
            drift_modifiers["Global_Tech"] = float((us_pmi - 50.0) * 0.010 + (jp_pmi - 50.0) * 0.018)
            cursor.close()
            print("[SUCCESS] Global Macro Telemetry state tracks committed.")
    except Exception as err:
        print(f"[WARNING] Macro pipeline fell back to structural parameters: {str(err)}")
        drift_modifiers = {"US_Tech": 0.009, "Global_Fin": 0.029, "Global_Tech": 0.035}
        
    return drift_modifiers

import os

DB_SETTINGS = {
    "driver": "ODBC Driver 17 for SQL Server",
    "server": os.getenv("DB_SERVER", "stargate-db") + ",1433",
    "database": "StargateTelemetry",
    "username": "sa",
    "password": os.getenv("DB_PASSWORD", "Stargate_Telemetry_2026!")
}

TARGET_INSTRUMENTS = {
    "JEPQ": {"name": "JPMorgan Nasdaq Equity Premium Income ETF", "last_price": 59.9250, "net_change": 0.2650, "volume": 4502882, "market_cap": 15.40},
    "MSFT": {"name": "Microsoft Corporation Common Stock", "last_price": 405.2100, "net_change": -2.5600, "volume": 29667070, "market_cap": 3010.50},
    "ORCL": {"name": "Oracle Corporation Common Stock", "last_price": 189.7600, "net_change": 2.9300, "volume": 15789304, "market_cap": 524.30},
    "AMZN": {"name": "Amazon.com, Inc. Common Stock", "last_price": 269.7000, "net_change": 3.8800, "volume": 25982616, "market_cap": 2810.20},
    "JPM":  {"name": "JP Morgan Chase & Co. Common Stock", "last_price": 301.2811, "net_change": -3.5989, "volume": 3906762, "market_cap": 860.80},
    "HSBC": {"name": "HSBC Holdings, plc. Common Stock", "last_price": 90.5850, "net_change": 0.6150, "volume": 793385, "market_cap": 178.40},
    "CVX":  {"name": "Chevron Corporation Common Stock", "last_price": 186.5000, "net_change": -0.1100, "volume": 6222359, "market_cap": 345.10},
    "IBM":  {"name": "International Business Machines Corp.", "last_price": 214.5000, "net_change": -4.7200, "volume": 5734794, "market_cap": 198.60}
}

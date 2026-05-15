USE master;
GO

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'StargateTelemetry')
BEGIN
    CREATE DATABASE StargateTelemetry;
END
GO

USE StargateTelemetry;
GO

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Market_Telemetry_Nodes')
BEGIN
    CREATE TABLE Market_Telemetry_Nodes (
        Ticker VARCHAR(12) PRIMARY KEY,
        SecurityName VARCHAR(128) NOT NULL,
        LastPrice DECIMAL(18, 4) NOT NULL,
        NetChange DECIMAL(18, 4) NOT NULL,
        PctChange VARCHAR(24) NOT NULL,
        Volume BIGINT NOT NULL,
        MarketCap_Billion DECIMAL(12, 2) NOT NULL,
        LastUpdated DATETIME DEFAULT GETDATE()
    );
END

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Asset_Gain_Projections')
BEGIN
    CREATE TABLE Asset_Gain_Projections (
        Ticker VARCHAR(12) PRIMARY KEY,
        BaselinePrice DECIMAL(18, 4) NOT NULL,
        Projected_P25 DECIMAL(18, 4) NOT NULL,
        Projected_Median DECIMAL(18, 4) NOT NULL,
        Projected_P75 DECIMAL(18, 4) NOT NULL,
        Est_Total_Yield_Cash DECIMAL(18, 4) NOT NULL,
        Expected_Return_Pct DECIMAL(8, 2) NOT NULL,
        CalculatedAt DATETIME DEFAULT GETDATE()
    );
END

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Asset_Optimal_Allocations')
BEGIN
    CREATE TABLE Asset_Optimal_Allocations (
        Ticker VARCHAR(12) PRIMARY KEY,
        AllocationWeight_Pct DECIMAL(6, 2) NOT NULL,
        Portfolio_Expected_Return DECIMAL(8, 4) NOT NULL,
        Portfolio_Expected_Vol DECIMAL(8, 4) NOT NULL,
        Max_Sharpe_Ratio DECIMAL(8, 4) NOT NULL,
        CalculatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

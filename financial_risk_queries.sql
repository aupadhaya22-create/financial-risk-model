-- ============================================================
-- Financial Risk Modeling: SQL Schema & Analysis
-- Author: Alokya Upadhaya
-- Description: Asset performance tracking, risk classification,
--              and portfolio KPI reporting
-- ============================================================

-- ── SCHEMA ───────────────────────────────────────────────────────────────────

CREATE TABLE assets (
    asset_id          SERIAL PRIMARY KEY,
    ticker            VARCHAR(10) NOT NULL UNIQUE,
    sector            VARCHAR(50),
    initial_price     DECIMAL(10,2),
    final_price       DECIMAL(10,2),
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE asset_metrics (
    metric_id             SERIAL PRIMARY KEY,
    ticker                VARCHAR(10) REFERENCES assets(ticker),
    total_return_pct      DECIMAL(8,2),
    annualized_return_pct DECIMAL(8,2),
    volatility_pct        DECIMAL(8,2),
    sharpe_ratio          DECIMAL(8,3),
    max_drawdown_pct      DECIMAL(8,2),
    var_95_pct            DECIMAL(8,3),
    classification        VARCHAR(30),
    evaluated_at          DATE DEFAULT CURRENT_DATE
);

CREATE TABLE portfolio_kpis (
    kpi_id                SERIAL PRIMARY KEY,
    snapshot_date         DATE,
    annualized_return_pct DECIMAL(8,2),
    volatility_pct        DECIMAL(8,2),
    sharpe_ratio          DECIMAL(8,3),
    var_95_pct            DECIMAL(8,3),
    max_drawdown_pct      DECIMAL(8,2)
);

-- ── SAMPLE DATA ───────────────────────────────────────────────────────────────

INSERT INTO assets (ticker, sector, initial_price, final_price) VALUES
('TECH-A', 'Technology', 120.00, 191.45),
('TECH-B', 'Technology',  85.00, 135.22),
('FIN-A',  'Finance',    200.00, 442.10),
('FIN-B',  'Finance',    150.00, 176.44),
('HLTH-A', 'Healthcare',  95.00, 134.87),
('HLTH-B', 'Healthcare', 110.00, 135.72),
('ENRG-A', 'Energy',      75.00,  57.81),
('ENRG-B', 'Energy',      60.00,  31.24),
('CONS-A', 'Consumer',   130.00,  99.68),
('CONS-B', 'Consumer',    90.00, 103.44);

INSERT INTO asset_metrics (ticker, total_return_pct, annualized_return_pct, volatility_pct, sharpe_ratio, max_drawdown_pct, var_95_pct, classification) VALUES
('TECH-A',  59.54,  42.65, 32.98,  1.203, -28.41, -2.124, 'Strong Performer'),
('TECH-B',  59.08,  41.01, 39.98,  0.957, -39.22, -2.624, 'Strong Performer'),
('FIN-A',  121.05,  95.16, 26.53,  2.469, -14.88, -1.663, 'Strong Performer'),
('FIN-B',   17.63,   8.95, 24.41,  0.415, -26.35, -1.645, 'Stable'),
('HLTH-A',  41.97,  29.67, 27.03,  1.001, -24.02, -1.805, 'Strong Performer'),
('HLTH-B',  23.38,  15.93, 27.10,  0.635, -28.41, -1.793, 'Stable'),
('ENRG-A', -22.92, -14.81, 46.95,  0.002, -57.22, -3.126, 'At Risk'),
('ENRG-B', -47.93, -41.54, 54.89, -0.507, -73.52, -3.666, 'At Risk'),
('CONS-A',  -23.32,-13.51, 22.79, -0.457, -40.11, -1.574, 'At Risk'),
('CONS-B',   14.93,  6.43, 29.50,  0.354, -32.01, -1.991, 'Stable');

INSERT INTO portfolio_kpis (snapshot_date, annualized_return_pct, volatility_pct, sharpe_ratio, var_95_pct, max_drawdown_pct)
VALUES ('2026-01-01', 19.28, 12.43, 1.551, -1.083, -11.67);

-- ── ANALYSIS QUERIES ──────────────────────────────────────────────────────────

-- 1. Asset performance ranking with classification
SELECT
    a.ticker,
    a.sector,
    m.annualized_return_pct,
    m.volatility_pct,
    m.sharpe_ratio,
    m.max_drawdown_pct,
    m.classification,
    RANK() OVER (ORDER BY m.annualized_return_pct DESC) AS performance_rank
FROM assets a
JOIN asset_metrics m ON a.ticker = m.ticker
ORDER BY performance_rank;

-- 2. Flagged underperforming assets with risk scores
SELECT
    a.ticker,
    a.sector,
    m.annualized_return_pct,
    m.sharpe_ratio,
    m.max_drawdown_pct,
    m.var_95_pct,
    ROUND(
        (ABS(m.max_drawdown_pct) * 0.4) +
        (ABS(m.var_95_pct) * 10 * 0.3) +
        (ABS(LEAST(m.annualized_return_pct, 0)) * 0.3), 2
    ) AS composite_risk_score
FROM assets a
JOIN asset_metrics m ON a.ticker = m.ticker
WHERE m.classification IN ('At Risk', 'Underperforming')
ORDER BY composite_risk_score DESC;

-- 3. Sector-level performance summary
SELECT
    a.sector,
    COUNT(*) AS num_assets,
    ROUND(AVG(m.annualized_return_pct), 2) AS avg_return_pct,
    ROUND(AVG(m.sharpe_ratio), 3) AS avg_sharpe,
    ROUND(AVG(m.volatility_pct), 2) AS avg_volatility_pct,
    SUM(CASE WHEN m.classification IN ('At Risk','Underperforming') THEN 1 ELSE 0 END) AS flagged_assets
FROM assets a
JOIN asset_metrics m ON a.ticker = m.ticker
GROUP BY a.sector
ORDER BY avg_return_pct DESC;

-- 4. Portfolio KPI vs benchmark
SELECT
    'Portfolio' AS entity,
    annualized_return_pct,
    volatility_pct,
    sharpe_ratio,
    var_95_pct,
    max_drawdown_pct
FROM portfolio_kpis
UNION ALL
SELECT
    'Benchmark (S&P 500)',
    10.00, 15.00, 0.670, -1.500, -20.00;

-- 5. Risk-adjusted return ranking (Sharpe ratio)
SELECT
    ticker,
    sector,
    annualized_return_pct,
    volatility_pct,
    sharpe_ratio,
    CASE
        WHEN sharpe_ratio >= 1.0 THEN 'Excellent risk-adjusted return'
        WHEN sharpe_ratio >= 0.5 THEN 'Good risk-adjusted return'
        WHEN sharpe_ratio >= 0.0 THEN 'Marginal — monitor closely'
        ELSE 'Poor — consider rebalancing'
    END AS recommendation
FROM asset_metrics
ORDER BY sharpe_ratio DESC;

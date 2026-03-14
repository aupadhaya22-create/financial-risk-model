# ============================================================
# Financial Risk Modeling & KPI Optimization
# Author: Alokya Upadhaya
# Description: Portfolio risk model to evaluate performance,
#              identify underperforming assets, and guide
#              strategic investment decisions
# Stack: Python (NumPy, Pandas), SQL, Excel, Power BI
# ============================================================

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

np.random.seed(42)

# ── 1. GENERATE PORTFOLIO DATA ───────────────────────────────────────────────

def generate_portfolio_data():
    """Generate simulated portfolio of 10 assets over 2 years."""
    assets = {
        'TECH-A':  {'sector': 'Technology',  'initial_price': 120.0, 'drift': 0.0012, 'volatility': 0.022},
        'TECH-B':  {'sector': 'Technology',  'initial_price': 85.0,  'drift': 0.0003, 'volatility': 0.031},
        'FIN-A':   {'sector': 'Finance',     'initial_price': 200.0, 'drift': 0.0008, 'volatility': 0.018},
        'FIN-B':   {'sector': 'Finance',     'initial_price': 150.0, 'drift': -0.0002,'volatility': 0.025},
        'HLTH-A':  {'sector': 'Healthcare',  'initial_price': 95.0,  'drift': 0.0010, 'volatility': 0.020},
        'HLTH-B':  {'sector': 'Healthcare',  'initial_price': 110.0, 'drift': 0.0005, 'volatility': 0.019},
        'ENRG-A':  {'sector': 'Energy',      'initial_price': 75.0,  'drift': -0.0005,'volatility': 0.035},
        'ENRG-B':  {'sector': 'Energy',      'initial_price': 60.0,  'drift': -0.0008,'volatility': 0.040},
        'CONS-A':  {'sector': 'Consumer',    'initial_price': 130.0, 'drift': 0.0007, 'volatility': 0.016},
        'CONS-B':  {'sector': 'Consumer',    'initial_price': 90.0,  'drift': 0.0004, 'volatility': 0.021},
    }

    trading_days = 504  # ~2 years
    dates = pd.date_range(start='2024-01-01', periods=trading_days, freq='B')

    prices = {}
    for ticker, params in assets.items():
        price = params['initial_price']
        daily_prices = [price]
        for _ in range(trading_days - 1):
            shock = np.random.normal(params['drift'], params['volatility'])
            price = price * np.exp(shock)
            daily_prices.append(price)
        prices[ticker] = daily_prices

    df = pd.DataFrame(prices, index=dates)
    df.index.name = 'date'
    return df, assets

# ── 2. CALCULATE RETURNS & RISK METRICS ─────────────────────────────────────

def calculate_metrics(df, assets):
    """Calculate returns, volatility, Sharpe ratio, max drawdown, VaR."""
    returns = df.pct_change().dropna()

    metrics = []
    for ticker in df.columns:
        r = returns[ticker]
        prices = df[ticker]

        total_return = (prices.iloc[-1] / prices.iloc[0] - 1) * 100
        annualized_return = ((1 + total_return / 100) ** (252 / len(prices)) - 1) * 100
        volatility = r.std() * np.sqrt(252) * 100
        sharpe = (r.mean() * 252) / (r.std() * np.sqrt(252)) if r.std() > 0 else 0

        # Max drawdown
        rolling_max = prices.cummax()
        drawdown = (prices - rolling_max) / rolling_max
        max_drawdown = drawdown.min() * 100

        # Value at Risk (95% confidence)
        var_95 = np.percentile(r, 5) * 100

        # Performance classification
        if annualized_return >= 15 and sharpe >= 0.8:
            classification = 'Strong Performer'
        elif annualized_return >= 5 and sharpe >= 0.3:
            classification = 'Stable'
        elif annualized_return >= 0:
            classification = 'Underperforming'
        else:
            classification = 'At Risk'

        metrics.append({
            'ticker': ticker,
            'sector': assets[ticker]['sector'],
            'initial_price': df[ticker].iloc[0],
            'final_price': df[ticker].iloc[-1],
            'total_return_pct': round(total_return, 2),
            'annualized_return_pct': round(annualized_return, 2),
            'volatility_pct': round(volatility, 2),
            'sharpe_ratio': round(sharpe, 3),
            'max_drawdown_pct': round(max_drawdown, 2),
            'var_95_pct': round(var_95, 3),
            'classification': classification
        })

    return pd.DataFrame(metrics), returns

# ── 3. PORTFOLIO-LEVEL ANALYSIS ──────────────────────────────────────────────

def portfolio_analysis(returns, weights=None):
    """Equal-weighted portfolio performance."""
    if weights is None:
        weights = np.array([1/len(returns.columns)] * len(returns.columns))

    port_returns = returns.dot(weights)
    port_annualized = port_returns.mean() * 252 * 100
    port_volatility = port_returns.std() * np.sqrt(252) * 100
    port_sharpe = (port_returns.mean() * 252) / (port_returns.std() * np.sqrt(252))
    port_var = np.percentile(port_returns, 5) * 100
    cumulative = (1 + port_returns).cumprod()
    rolling_max = cumulative.cummax()
    port_drawdown = ((cumulative - rolling_max) / rolling_max).min() * 100

    return {
        'annualized_return_pct': round(port_annualized, 2),
        'volatility_pct': round(port_volatility, 2),
        'sharpe_ratio': round(port_sharpe, 3),
        'var_95_pct': round(port_var, 3),
        'max_drawdown_pct': round(port_drawdown, 2),
        'cumulative_returns': cumulative
    }

# ── 4. MONTE CARLO SIMULATION ────────────────────────────────────────────────

def monte_carlo_simulation(returns, n_simulations=500, n_days=252):
    """Monte Carlo simulation for portfolio value over 1 year."""
    weights = np.array([1/len(returns.columns)] * len(returns.columns))
    port_returns = returns.dot(weights)
    mu = port_returns.mean()
    sigma = port_returns.std()

    simulations = np.zeros((n_days, n_simulations))
    for i in range(n_simulations):
        daily = np.random.normal(mu, sigma, n_days)
        simulations[:, i] = (1 + daily).cumprod()

    return simulations

# ── 5. GENERATE CHARTS ───────────────────────────────────────────────────────

def generate_charts(df, metrics_df, returns, port_stats, simulations):
    """Generate 4-panel dashboard chart."""
    fig = plt.figure(figsize=(16, 12))
    fig.patch.set_facecolor('#0F1923')
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.4, wspace=0.35)

    COLORS = {
        'Strong Performer': '#2ECC71',
        'Stable':           '#3498DB',
        'Underperforming':  '#F39C12',
        'At Risk':          '#E74C3C',
    }
    TEXT = '#ECF0F1'
    GRID = '#1E2D3D'
    BG   = '#0F1923'
    PANEL= '#162230'

    # ── Chart 1: Asset Performance Ranking ──────────────────────────────────
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.set_facecolor(PANEL)
    sorted_m = metrics_df.sort_values('annualized_return_pct', ascending=True)
    bar_colors = [COLORS[c] for c in sorted_m['classification']]
    bars = ax1.barh(sorted_m['ticker'], sorted_m['annualized_return_pct'],
                    color=bar_colors, edgecolor='none', height=0.6)
    ax1.axvline(0, color=TEXT, linewidth=0.5, alpha=0.4)
    for bar, val in zip(bars, sorted_m['annualized_return_pct']):
        x = val + 0.3 if val >= 0 else val - 0.3
        ha = 'left' if val >= 0 else 'right'
        ax1.text(x, bar.get_y() + bar.get_height()/2,
                 f'{val:.1f}%', va='center', ha=ha, fontsize=8, color=TEXT)
    ax1.set_title('Asset Performance Ranking', color=TEXT, fontsize=11, pad=10)
    ax1.set_xlabel('Annualized Return (%)', color=TEXT, fontsize=9)
    ax1.tick_params(colors=TEXT, labelsize=8)
    ax1.spines[:].set_color(GRID)
    ax1.set_facecolor(PANEL)

    # ── Chart 2: Risk vs Return (Scatter) ───────────────────────────────────
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_facecolor(PANEL)
    for _, row in metrics_df.iterrows():
        color = COLORS[row['classification']]
        ax2.scatter(row['volatility_pct'], row['annualized_return_pct'],
                    color=color, s=120, zorder=5, edgecolors='white', linewidths=0.5)
        ax2.annotate(row['ticker'],
                     (row['volatility_pct'], row['annualized_return_pct']),
                     textcoords='offset points', xytext=(6, 4),
                     fontsize=7, color=TEXT)
    ax2.axhline(0, color=TEXT, linewidth=0.5, alpha=0.4)
    ax2.set_title('Risk vs Return', color=TEXT, fontsize=11, pad=10)
    ax2.set_xlabel('Volatility (%)', color=TEXT, fontsize=9)
    ax2.set_ylabel('Annualized Return (%)', color=TEXT, fontsize=9)
    ax2.tick_params(colors=TEXT, labelsize=8)
    ax2.spines[:].set_color(GRID)

    # Legend
    for label, color in COLORS.items():
        ax2.scatter([], [], color=color, label=label, s=60)
    ax2.legend(fontsize=7, labelcolor=TEXT, facecolor=PANEL,
               edgecolor=GRID, loc='lower right')

    # ── Chart 3: Monte Carlo Simulation ─────────────────────────────────────
    ax3 = fig.add_subplot(gs[1, 0])
    ax3.set_facecolor(PANEL)
    for i in range(min(100, simulations.shape[1])):
        ax3.plot(simulations[:, i], color='#3498DB', alpha=0.05, linewidth=0.5)
    p10 = np.percentile(simulations, 10, axis=1)
    p50 = np.percentile(simulations, 50, axis=1)
    p90 = np.percentile(simulations, 90, axis=1)
    ax3.plot(p50, color='#F39C12', linewidth=2, label='Median (P50)')
    ax3.plot(p90, color='#2ECC71', linewidth=1.5, linestyle='--', label='Best case (P90)')
    ax3.plot(p10, color='#E74C3C', linewidth=1.5, linestyle='--', label='Worst case (P10)')
    ax3.fill_between(range(len(p10)), p10, p90, color='#3498DB', alpha=0.08)
    ax3.axhline(1.0, color=TEXT, linewidth=0.5, alpha=0.4)
    ax3.set_title('Monte Carlo Simulation (500 runs, 1 year)', color=TEXT, fontsize=11, pad=10)
    ax3.set_xlabel('Trading Days', color=TEXT, fontsize=9)
    ax3.set_ylabel('Portfolio Value (normalized)', color=TEXT, fontsize=9)
    ax3.tick_params(colors=TEXT, labelsize=8)
    ax3.spines[:].set_color(GRID)
    ax3.legend(fontsize=7, labelcolor=TEXT, facecolor=PANEL, edgecolor=GRID)

    # ── Chart 4: KPI Summary Table ───────────────────────────────────────────
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.set_facecolor(PANEL)
    ax4.axis('off')
    kpi_data = [
        ['Metric', 'Portfolio', 'Benchmark'],
        ['Annualized Return', f"{port_stats['annualized_return_pct']}%", '10.0%'],
        ['Volatility',        f"{port_stats['volatility_pct']}%",        '15.0%'],
        ['Sharpe Ratio',      f"{port_stats['sharpe_ratio']}",           '0.67'],
        ['Max Drawdown',      f"{port_stats['max_drawdown_pct']}%",      '-20.0%'],
        ['VaR (95%)',         f"{port_stats['var_95_pct']}%",            '-1.5%'],
    ]
    table = ax4.table(cellText=kpi_data[1:], colLabels=kpi_data[0],
                      cellLoc='center', loc='center',
                      bbox=[0.0, 0.1, 1.0, 0.85])
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    for (row, col), cell in table.get_celld().items():
        cell.set_facecolor('#1E2D3D' if row == 0 else PANEL)
        cell.set_text_props(color=TEXT)
        cell.set_edgecolor(GRID)
        if row > 0 and col == 1:
            val_text = kpi_data[row][col]
            num = float(val_text.replace('%',''))
            if col == 1 and row in [1, 3]:
                cell.set_text_props(color='#2ECC71' if num > 0 else '#E74C3C')
    ax4.set_title('Portfolio KPI Summary', color=TEXT, fontsize=11, pad=10)

    fig.suptitle('Financial Risk Model & KPI Dashboard\nAuthor: Alokya Upadhaya',
                 color=TEXT, fontsize=13, y=0.98)

    plt.savefig('/home/claude/financial_risk_project/python/dashboard.png',
                dpi=150, bbox_inches='tight', facecolor=BG)
    plt.close()
    print("Chart saved: dashboard.png")

# ── 6. EXPORT TO EXCEL ───────────────────────────────────────────────────────

def export_to_excel(df, metrics_df, port_stats, returns):
    """Export full analysis to Excel with multiple sheets."""
    path = '/home/claude/financial_risk_project/excel/financial_risk_model.xlsx'
    with pd.ExcelWriter(path, engine='openpyxl') as writer:

        # Sheet 1: Asset Metrics
        metrics_df.to_excel(writer, sheet_name='Asset Metrics', index=False)

        # Sheet 2: Daily Prices
        df.reset_index().to_excel(writer, sheet_name='Daily Prices', index=False)

        # Sheet 3: Daily Returns
        returns.reset_index().to_excel(writer, sheet_name='Daily Returns', index=False)

        # Sheet 4: Portfolio Summary
        summary = pd.DataFrame([{
            'metric': k,
            'value': v
        } for k, v in port_stats.items() if k != 'cumulative_returns'])
        summary.to_excel(writer, sheet_name='Portfolio Summary', index=False)

        # Sheet 5: Underperforming Assets
        underperform = metrics_df[metrics_df['classification'].isin(['Underperforming', 'At Risk'])]
        underperform.to_excel(writer, sheet_name='Flagged Assets', index=False)

    print(f"Excel saved: financial_risk_model.xlsx")

# ── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("Running Financial Risk Model...")
    print("=" * 50)

    df, assets = generate_portfolio_data()
    print(f"Generated {len(df.columns)} assets over {len(df)} trading days")

    metrics_df, returns = calculate_metrics(df, assets)
    print("\nAsset Classification Summary:")
    print(metrics_df[['ticker', 'annualized_return_pct', 'sharpe_ratio', 'classification']].to_string(index=False))

    port_stats = portfolio_analysis(returns)
    print(f"\nPortfolio KPIs:")
    for k, v in port_stats.items():
        if k != 'cumulative_returns':
            print(f"  {k}: {v}")

    underperforming = metrics_df[metrics_df['classification'].isin(['Underperforming', 'At Risk'])]
    print(f"\nFlagged Assets ({len(underperforming)} underperforming):")
    print(underperforming[['ticker', 'sector', 'annualized_return_pct', 'sharpe_ratio']].to_string(index=False))

    print("\nGenerating charts...")
    simulations = monte_carlo_simulation(returns)
    generate_charts(df, metrics_df, returns, port_stats, simulations)

    print("Exporting to Excel...")
    export_to_excel(df, metrics_df, port_stats, returns)

    print("\nDone! Files saved to /python/ and /excel/")

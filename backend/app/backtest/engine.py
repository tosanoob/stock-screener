"""
Backtesting.py wrapper — runs strategy backtests on historical price data.
"""
import pandas as pd
from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from backtesting.test import SMA
from sqlalchemy import create_engine, text

from app.core.config import get_settings

settings = get_settings()


def _load_prices(ticker: str, start: str, end: str) -> pd.DataFrame:
    engine = create_engine(settings.database_url_sync)
    with engine.connect() as conn:
        df = pd.read_sql(
            text("""
                SELECT date, open, high, low, close, volume
                FROM prices
                WHERE ticker = :t AND date BETWEEN :s AND :e
                ORDER BY date
            """),
            conn,
            params={"t": ticker, "s": start, "e": end},
        )
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date")
    df.columns = [c.capitalize() for c in df.columns]
    return df


# ─── Built-in strategies ───────────────────────────────────────────────────

class MACrossoverStrategy(Strategy):
    fast = 20
    slow = 50

    def init(self):
        self.ma_fast = self.I(SMA, self.data.Close, self.fast)
        self.ma_slow = self.I(SMA, self.data.Close, self.slow)

    def next(self):
        if crossover(self.ma_fast, self.ma_slow):
            self.buy()
        elif crossover(self.ma_slow, self.ma_fast):
            self.sell()


class RSIMeanReversionStrategy(Strategy):
    rsi_period = 14
    rsi_lower = 30
    rsi_upper = 70

    def init(self):
        import pandas_ta as ta
        close = pd.Series(self.data.Close)
        rsi = ta.rsi(close, length=self.rsi_period)
        self.rsi = self.I(lambda: rsi.values)

    def next(self):
        if self.rsi[-1] < self.rsi_lower and not self.position:
            self.buy()
        elif self.rsi[-1] > self.rsi_upper and self.position:
            self.sell()


class MomentumStrategy(Strategy):
    lookback = 20
    vol_threshold = 1.5

    def init(self):
        self.ma = self.I(SMA, self.data.Close, self.lookback)
        self.vol_ma = self.I(SMA, self.data.Volume, self.lookback)

    def next(self):
        # Buy on momentum: price above MA + volume spike
        if (self.data.Close[-1] > self.ma[-1]
                and self.data.Volume[-1] > self.vol_ma[-1] * self.vol_threshold
                and not self.position):
            self.buy()
        elif self.data.Close[-1] < self.ma[-1] and self.position:
            self.sell()


STRATEGY_MAP = {
    "ma_crossover": MACrossoverStrategy,
    "rsi_reversion": RSIMeanReversionStrategy,
    "momentum": MomentumStrategy,
}


def run_backtest(
    tickers: list[str],
    strategy: str,
    params: dict,
    start_date: str,
    end_date: str,
    initial_capital: float = 100_000_000,
    commission: float = 0.0015,
) -> dict:
    """
    Run backtest for each ticker and return aggregated results.
    """
    if strategy not in STRATEGY_MAP:
        raise ValueError(f"Unknown strategy: {strategy}. Options: {list(STRATEGY_MAP)}")

    strategy_cls = STRATEGY_MAP[strategy]
    all_results = []

    for ticker in tickers:
        df = _load_prices(ticker, start_date, end_date)
        if len(df) < 60:
            continue

        bt = Backtest(
            df,
            strategy_cls,
            cash=initial_capital,
            commission=commission,
            exclusive_orders=True,
        )
        stats = bt.run(**params)

        trades_df = stats._trades  # type: ignore
        trades = []
        if trades_df is not None and not trades_df.empty:
            for _, t in trades_df.iterrows():
                trades.append({
                    "entry_time": str(t.get("EntryTime", "")),
                    "exit_time": str(t.get("ExitTime", "")),
                    "entry_price": round(float(t.get("EntryPrice", 0)), 2),
                    "exit_price": round(float(t.get("ExitPrice", 0)), 2),
                    "pnl": round(float(t.get("PnL", 0)), 2),
                    "return_pct": round(float(t.get("ReturnPct", 0)) * 100, 2),
                })

        equity_curve = []
        if hasattr(stats, "_equity_curve") and stats._equity_curve is not None:
            ec = stats._equity_curve
            equity_curve = [
                {"date": str(d)[:10], "equity": round(float(v), 2)}
                for d, v in zip(ec.index[::5], ec["Equity"].values[::5])  # sample every 5 bars
            ]

        all_results.append({
            "ticker": ticker,
            "sharpe": round(float(stats.get("Sharpe Ratio", 0) or 0), 3),
            "max_drawdown": round(float(stats.get("Max. Drawdown [%]", 0) or 0), 2),
            "cagr": round(float(stats.get("Return (Ann.) [%]", 0) or 0), 2),
            "win_rate": round(float(stats.get("Win Rate [%]", 0) or 0), 1),
            "total_return": round(float(stats.get("Return [%]", 0) or 0), 2),
            "num_trades": int(stats.get("# Trades", 0) or 0),
            "equity_curve": equity_curve,
            "trades": trades[:100],  # cap at 100 trades
        })

    return {
        "strategy": strategy,
        "params": params,
        "start_date": start_date,
        "end_date": end_date,
        "initial_capital": initial_capital,
        "results": all_results,
    }

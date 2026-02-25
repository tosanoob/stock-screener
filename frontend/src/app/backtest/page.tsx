"use client";
import { useState, useEffect } from "react";
import { submitBacktest, getBacktestResult } from "@/lib/api";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";

const STRATEGIES = [
    { id: "ma_crossover", name: "MA Crossover", params: [{ key: "fast", label: "Fast MA", default: 20 }, { key: "slow", label: "Slow MA", default: 50 }] },
    { id: "rsi_reversion", name: "RSI Mean Reversion", params: [{ key: "rsi_lower", label: "RSI Buy Below", default: 30 }, { key: "rsi_upper", label: "RSI Sell Above", default: 70 }] },
    { id: "momentum", name: "Momentum", params: [{ key: "lookback", label: "Lookback Period", default: 20 }, { key: "vol_threshold", label: "Volume Threshold", default: 1.5 }] },
];

function MetricCard({ label, value, color }: { label: string; value: string; color?: string }) {
    return (
        <div className="surface-2" style={{ padding: "14px 18px", textAlign: "center" }}>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6 }}>{label}</div>
            <div style={{ fontSize: 22, fontWeight: 800, fontFamily: "JetBrains Mono, monospace", color: color || "var(--text-primary)" }}>
                {value}
            </div>
        </div>
    );
}

interface TradeRow { entry_time: string; exit_time: string; entry_price: number; exit_price: number; pnl: number; return_pct: number; }
interface TickerResult { ticker: string; sharpe: number; max_drawdown: number; cagr: number; win_rate: number; total_return: number; num_trades: number; equity_curve: { date: string; equity: number }[]; trades: TradeRow[]; }
interface BacktestResult { strategy: string; results: TickerResult[]; }

export default function BacktestPage() {
    const [strategy, setStrategy] = useState("ma_crossover");
    const [tickers, setTickers] = useState("VNM,HPG,FPT");
    const [startDate, setStartDate] = useState("2020-01-01");
    const [endDate, setEndDate] = useState("2024-12-31");
    const [capital, setCapital] = useState(100_000_000);
    const [commission, setCommission] = useState(0.0015);
    const [params, setParams] = useState<Record<string, number>>({});
    const [jobId, setJobId] = useState<string | null>(null);
    const [jobStatus, setJobStatus] = useState<string>("");
    const [result, setResult] = useState<BacktestResult | null>(null);
    const [activeTickerIdx, setActiveTickerIdx] = useState(0);
    const [loading, setLoading] = useState(false);

    const strat = STRATEGIES.find(s => s.id === strategy)!;

    // Init params when strategy changes
    useEffect(() => {
        const strat = STRATEGIES.find(s => s.id === strategy)!;
        const defaults: Record<string, number> = {};
        strat.params.forEach(p => { defaults[p.key] = p.default; });
        setParams(defaults);
    }, [strategy]);

    // Load recent jobs on mount
    useEffect(() => {
        // Recent jobs available for future use via listBacktestJobs()
        void 0;
    }, []);

    // Poll job status
    useEffect(() => {
        if (!jobId || jobStatus === "done" || jobStatus === "failed") return;
        const interval = setInterval(async () => {
            const r = await getBacktestResult(jobId);
            setJobStatus(r.data.status);
            if (r.data.status === "done") {
                setResult(r.data.result);
                setLoading(false);
                clearInterval(interval);
            } else if (r.data.status === "failed") {
                setLoading(false);
                clearInterval(interval);
            }
        }, 2000);
        return () => clearInterval(interval);
    }, [jobId, jobStatus]);

    const handleSubmit = async () => {
        setLoading(true);
        setResult(null);
        setJobStatus("pending");
        const t = tickers.split(",").map(s => s.trim().toUpperCase()).filter(Boolean);
        const res = await submitBacktest({
            tickers: t, strategy, params,
            start_date: startDate, end_date: endDate,
            initial_capital: capital, commission,
        });
        setJobId(res.data.job_id);
    };

    const activeResult = result?.results[activeTickerIdx];

    return (
        <div style={{ maxWidth: 1400, margin: "0 auto", padding: 24, display: "flex", flexDirection: "column", gap: 24 }}>
            <h1 style={{ fontSize: 24, fontWeight: 800 }}>Backtesting</h1>

            <div style={{ display: "grid", gridTemplateColumns: "320px 1fr", gap: 20, alignItems: "start" }}>
                {/* Config panel */}
                <div className="surface" style={{ padding: 20, display: "flex", flexDirection: "column", gap: 16 }}>
                    <h3 style={{ fontSize: 13, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em" }}>Cấu hình</h3>

                    <div>
                        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Chiến lược</div>
                        <select style={{ width: "100%" }} value={strategy} onChange={e => setStrategy(e.target.value)}>
                            {STRATEGIES.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                        </select>
                    </div>

                    <div>
                        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Cổ phiếu (cách nhau bởi dấu phẩy)</div>
                        <input style={{ width: "100%" }} value={tickers} onChange={e => setTickers(e.target.value)} placeholder="VNM,HPG,FPT" />
                    </div>

                    <div style={{ display: "flex", gap: 8 }}>
                        <div style={{ flex: 1 }}>
                            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Từ ngày</div>
                            <input type="date" style={{ width: "100%" }} value={startDate} onChange={e => setStartDate(e.target.value)} />
                        </div>
                        <div style={{ flex: 1 }}>
                            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Đến ngày</div>
                            <input type="date" style={{ width: "100%" }} value={endDate} onChange={e => setEndDate(e.target.value)} />
                        </div>
                    </div>

                    <div>
                        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Vốn ban đầu (VND)</div>
                        <input type="number" style={{ width: "100%" }} value={capital} onChange={e => setCapital(Number(e.target.value))} />
                    </div>

                    <div>
                        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Phí giao dịch</div>
                        <input type="number" style={{ width: "100%" }} step="0.0001" value={commission} onChange={e => setCommission(Number(e.target.value))} />
                    </div>

                    {/* Strategy params */}
                    <div style={{ borderTop: "1px solid var(--bg-border)", paddingTop: 12 }}>
                        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 8, textTransform: "uppercase" }}>Tham số chiến lược</div>
                        {strat.params.map(p => (
                            <div key={p.key} style={{ marginBottom: 8 }}>
                                <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>{p.label}</div>
                                <input type="number" style={{ width: "100%" }} value={params[p.key] ?? p.default}
                                    onChange={e => setParams(prev => ({ ...prev, [p.key]: Number(e.target.value) }))} />
                            </div>
                        ))}
                    </div>

                    <button className="btn btn-primary" style={{ justifyContent: "center" }}
                        onClick={handleSubmit} disabled={loading}>
                        {loading ? `⏳ ${jobStatus}...` : "▶ Chạy Backtest"}
                    </button>
                </div>

                {/* Results */}
                <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                    {!result && !loading && (
                        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: 400, color: "var(--text-muted)", gap: 12 }}>
                            <span style={{ fontSize: 48 }}>📊</span>
                            <p>Cấu hình chiến lược và nhấn Chạy Backtest</p>
                        </div>
                    )}

                    {loading && (
                        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: 300, color: "var(--text-muted)", gap: 12 }}>
                            <div style={{ fontSize: 32 }}>⚙️</div>
                            <p>Đang chạy backtest... ({jobStatus})</p>
                            <p style={{ fontSize: 12 }}>Job ID: {jobId}</p>
                        </div>
                    )}

                    {result && result.results.length > 0 && (
                        <>
                            {/* Ticker tabs */}
                            {result.results.length > 1 && (
                                <div style={{ display: "flex", gap: 8 }}>
                                    {result.results.map((r, i) => (
                                        <button key={r.ticker} className={`btn ${activeTickerIdx === i ? "btn-primary" : "btn-secondary"}`}
                                            style={{ fontSize: 13 }} onClick={() => setActiveTickerIdx(i)}>
                                            {r.ticker}
                                        </button>
                                    ))}
                                </div>
                            )}

                            {activeResult && (
                                <>
                                    {/* Metrics */}
                                    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 10 }}>
                                        <MetricCard label="Total Return" value={`${activeResult.total_return >= 0 ? "+" : ""}${activeResult.total_return.toFixed(1)}%`} color={activeResult.total_return >= 0 ? "var(--accent-green)" : "var(--accent-red)"} />
                                        <MetricCard label="CAGR" value={`${activeResult.cagr.toFixed(1)}%`} color="var(--accent-blue)" />
                                        <MetricCard label="Sharpe Ratio" value={activeResult.sharpe.toFixed(2)} />
                                        <MetricCard label="Max Drawdown" value={`${activeResult.max_drawdown.toFixed(1)}%`} color="var(--accent-red)" />
                                        <MetricCard label="Win Rate" value={`${activeResult.win_rate.toFixed(1)}%`} color={activeResult.win_rate >= 50 ? "var(--accent-green)" : "var(--accent-yellow)"} />
                                        <MetricCard label="# Trades" value={String(activeResult.num_trades)} />
                                    </div>

                                    {/* Equity curve */}
                                    {activeResult.equity_curve.length > 0 && (
                                        <div className="surface" style={{ padding: 20 }}>
                                            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 12 }}>Equity Curve</div>
                                            <ResponsiveContainer width="100%" height={240}>
                                                <LineChart data={activeResult.equity_curve}>
                                                    <CartesianGrid strokeDasharray="3 3" stroke="#21262d" />
                                                    <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 11 }} tickFormatter={d => d.slice(0, 7)} />
                                                    <YAxis stroke="#8b949e" tick={{ fontSize: 11 }} tickFormatter={v => (v / 1e6).toFixed(0) + "M"} />
                                                    <Tooltip contentStyle={{ background: "#161b22", border: "1px solid #30363d", borderRadius: 6 }}
                                                        formatter={(v: number) => [v.toLocaleString("vi-VN") + " VND", "Equity"]} />
                                                    <ReferenceLine y={capital} stroke="#30363d" strokeDasharray="4 4" />
                                                    <Line type="monotone" dataKey="equity" stroke="#3fb950" dot={false} strokeWidth={2} />
                                                </LineChart>
                                            </ResponsiveContainer>
                                        </div>
                                    )}

                                    {/* Trade log */}
                                    {activeResult.trades.length > 0 && (
                                        <div className="surface">
                                            <div style={{ padding: "12px 16px", borderBottom: "1px solid var(--bg-border)", fontSize: 13, fontWeight: 600 }}>
                                                Trade Log ({activeResult.trades.length} giao dịch)
                                            </div>
                                            <div style={{ overflowX: "auto", maxHeight: 300, overflowY: "auto" }}>
                                                <table className="data-table">
                                                    <thead>
                                                        <tr>
                                                            {["Entry", "Exit", "Entry Price", "Exit Price", "P&L", "Return"].map(h => <th key={h}>{h}</th>)}
                                                        </tr>
                                                    </thead>
                                                    <tbody>
                                                        {activeResult.trades.map((t, i) => (
                                                            <tr key={i}>
                                                                <td style={{ fontSize: 11 }}>{t.entry_time?.slice(0, 10)}</td>
                                                                <td style={{ fontSize: 11 }}>{t.exit_time?.slice(0, 10)}</td>
                                                                <td style={{ fontFamily: "JetBrains Mono, monospace" }}>{t.entry_price?.toLocaleString("vi-VN")}</td>
                                                                <td style={{ fontFamily: "JetBrains Mono, monospace" }}>{t.exit_price?.toLocaleString("vi-VN")}</td>
                                                                <td style={{ color: t.pnl >= 0 ? "var(--accent-green)" : "var(--accent-red)", fontFamily: "JetBrains Mono, monospace" }}>
                                                                    {t.pnl >= 0 ? "+" : ""}{t.pnl?.toLocaleString("vi-VN")}
                                                                </td>
                                                                <td style={{ color: t.return_pct >= 0 ? "var(--accent-green)" : "var(--accent-red)", fontFamily: "JetBrains Mono, monospace" }}>
                                                                    {t.return_pct >= 0 ? "+" : ""}{t.return_pct?.toFixed(2)}%
                                                                </td>
                                                            </tr>
                                                        ))}
                                                    </tbody>
                                                </table>
                                            </div>
                                        </div>
                                    )}
                                </>
                            )}
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}

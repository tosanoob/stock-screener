"use client";
import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { getPriceHistory, getAnalysis, getFinancials, type AnalysisResult } from "@/lib/api";

const SIGNAL_BADGE: Record<string, string> = {
    golden_cross: "badge-green", death_cross: "badge-red",
    above_both: "badge-blue", below_both: "badge-gray",
    bullish: "badge-green", bearish: "badge-red", neutral: "badge-gray",
};

function fmt(v: unknown, dp = 2) {
    if (v == null) return "—";
    return Number(v).toFixed(dp);
}
function fmtPct(v: unknown) {
    if (v == null) return "—";
    const val = Number(v) * 100;
    return (val >= 0 ? "+" : "") + val.toFixed(1) + "%";
}

function StatCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
    return (
        <div className="surface-2" style={{ padding: "12px 16px" }}>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>{label}</div>
            <div style={{ fontSize: 20, fontWeight: 700, fontFamily: "JetBrains Mono, monospace" }}>{value}</div>
            {sub && <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>{sub}</div>}
        </div>
    );
}

function ScoreRing({ score }: { score: number }) {
    const r = 45;
    const circ = 2 * Math.PI * r;
    const offset = circ - (score / 100) * circ;
    const color = score >= 70 ? "#3fb950" : score >= 45 ? "#d29922" : "#f85149";
    return (
        <svg width={120} height={120} style={{ transform: "rotate(-90deg)" }}>
            <circle cx={60} cy={60} r={r} fill="none" stroke="var(--bg-border)" strokeWidth={10} />
            <circle cx={60} cy={60} r={r} fill="none" stroke={color} strokeWidth={10}
                strokeDasharray={circ} strokeDashoffset={offset} strokeLinecap="round"
                style={{ transition: "stroke-dashoffset 1s ease" }} />
            <text x={60} y={60} fill={color} textAnchor="middle" dominantBaseline="middle"
                style={{ transform: "rotate(90deg) translate(0,-120px)", fontSize: 22, fontWeight: 700, fontFamily: "JetBrains Mono" }}>
                {score.toFixed(0)}
            </text>
        </svg>
    );
}

export default function StockDetailPage() {
    const { ticker } = useParams<{ ticker: string }>();
    const chartRef = useRef<HTMLDivElement>(null);
    const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
    const [tab, setTab] = useState<"IS" | "BS" | "CF">("IS");
    const [financials, setFinancials] = useState<Record<string, unknown>[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (!ticker) return;
        Promise.all([
            getAnalysis(ticker).then((r: { data: AnalysisResult }) => setAnalysis(r.data)),
        ]).finally(() => setLoading(false));
    }, [ticker]);

    useEffect(() => {
        if (!ticker || !tab) return;
        getFinancials(ticker, tab).then((r: { data: { data: Record<string, unknown>[] } }) =>
            setFinancials(r.data.data || [])
        );
    }, [ticker, tab]);

    // TradingView Lightweight Charts
    useEffect(() => {
        if (!ticker || !chartRef.current) return;
        let chartInstance: { remove: () => void } | null = null;

        (async () => {
            const { createChart, ColorType } = await import("lightweight-charts");
            const el = chartRef.current!;
            el.innerHTML = "";

            const chart = createChart(el, {
                width: el.clientWidth,
                height: 340,
                layout: { background: { type: ColorType.Solid, color: "#161b22" }, textColor: "#8b949e" },
                grid: { vertLines: { color: "#21262d" }, horzLines: { color: "#21262d" } },
                crosshair: { mode: 1 },
                rightPriceScale: { borderColor: "#30363d" },
                timeScale: { borderColor: "#30363d" },
            });

            // Keep reference for cleanup
            chartInstance = chart;

            // lightweight-charts v4: use addCandlestickSeries() directly
            const series = chart.addCandlestickSeries({
                upColor: "#3fb950", downColor: "#f85149",
                borderUpColor: "#3fb950", borderDownColor: "#f85149",
                wickUpColor: "#3fb950", wickDownColor: "#f85149",
            });

            try {
                const res = await getPriceHistory(ticker, "1y");
                const data = res.data.data
                    .map((d: { date: string; open: number; high: number; low: number; close: number }) => ({
                        time: d.date as string,
                        open: d.open, high: d.high, low: d.low, close: d.close,
                    }))
                    .sort((a: { time: string }, b: { time: string }) => a.time.localeCompare(b.time));
                series.setData(data);
                chart.timeScale().fitContent();
            } catch { }
        })();

        return () => {
            chartInstance?.remove();
        };
    }, [ticker]);

    if (loading) {
        return (
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "60vh", color: "var(--text-muted)" }}>
                Đang tải dữ liệu...
            </div>
        );
    }

    const f = analysis?.fundamentals || {};
    const t = analysis?.technical || {};
    const dcf = analysis?.dcf;
    const peers = analysis?.peers;

    return (
        <div style={{ maxWidth: 1400, margin: "0 auto", padding: 24, display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800, fontFamily: "JetBrains Mono, monospace" }}>{ticker?.toUpperCase()}</h1>
                    <div style={{ color: "var(--text-muted)", fontSize: 14 }}>
                        {analysis?.last_price?.toLocaleString("vi-VN")} VND
                    </div>
                </div>
                {t.ma_cross_signal && (
                    <span className={`badge ${SIGNAL_BADGE[String(t.ma_cross_signal)] || "badge-gray"}`} style={{ fontSize: 13 }}>
                        {String(t.ma_cross_signal).replace("_", " ")}
                    </span>
                )}
            </div>

            {/* Key Metrics Row */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))", gap: 10 }}>
                <StatCard label="P/E Ratio" value={fmt(f.pe_ratio)} />
                <StatCard label="P/B Ratio" value={fmt(f.pb_ratio)} />
                <StatCard label="ROE" value={f.roe ? (Number(f.roe) * 100).toFixed(1) + "%" : "—"} />
                <StatCard label="ROA" value={f.roa ? (Number(f.roa) * 100).toFixed(1) + "%" : "—"} />
                <StatCard label="Debt/Equity" value={fmt(f.debt_equity)} />
                <StatCard label="RSI (14)" value={fmt(t.rsi_14, 1)} />
                <StatCard label="Vol Ratio" value={t.vol_ratio ? fmt(t.vol_ratio, 1) + "x" : "—"} />
                <StatCard label="Rev Growth" value={fmtPct(f.revenue_growth)} />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 300px", gap: 20 }}>
                {/* Left column */}
                <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
                    {/* Chart */}
                    <div className="surface" style={{ padding: 0, overflow: "hidden" }}>
                        <div style={{ padding: "12px 16px", borderBottom: "1px solid var(--bg-border)", fontSize: 13, fontWeight: 600 }}>
                            Biểu đồ giá (1 năm)
                        </div>
                        <div ref={chartRef} />
                    </div>

                    {/* Financial statements */}
                    <div className="surface">
                        <div style={{ padding: "12px 16px", borderBottom: "1px solid var(--bg-border)", display: "flex", gap: 8 }}>
                            {(["IS", "BS", "CF"] as const).map(s => (
                                <button key={s} className={`btn ${tab === s ? "btn-primary" : "btn-secondary"}`}
                                    style={{ fontSize: 12, padding: "4px 12px" }} onClick={() => setTab(s)}>
                                    {s === "IS" ? "Kết quả KD" : s === "BS" ? "Bảng cân đối" : "Dòng tiền"}
                                </button>
                            ))}
                        </div>
                        {financials.length > 0 ? (
                            <div style={{ overflowX: "auto" }}>
                                <table className="data-table" style={{ minWidth: 600 }}>
                                    <thead>
                                        <tr>
                                            {Object.keys(financials[0]).map(k => (
                                                <th key={k}>{k}</th>
                                            ))}
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {financials.slice(0, 8).map((row, i) => (
                                            <tr key={i}>
                                                {Object.values(row).map((v, j) => (
                                                    <td key={j} style={{ fontFamily: "JetBrains Mono, monospace", fontSize: 12 }}>
                                                        {typeof v === "number" ? v.toLocaleString("vi-VN") : String(v ?? "—")}
                                                    </td>
                                                ))}
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        ) : (
                            <div style={{ padding: 20, color: "var(--text-muted)", textAlign: "center", fontSize: 13 }}>
                                Chưa có dữ liệu tài chính
                            </div>
                        )}
                    </div>

                    {/* Peer comparison */}
                    {peers && peers.peers.length > 0 && (
                        <div className="surface">
                            <div style={{ padding: "12px 16px", borderBottom: "1px solid var(--bg-border)", fontSize: 13, fontWeight: 600 }}>
                                So sánh ngành — {peers.sector}
                            </div>
                            <div style={{ overflowX: "auto" }}>
                                <table className="data-table">
                                    <thead>
                                        <tr>
                                            {["Ticker", "P/E", "P/B", "ROE%", "Rev Growth", "Score"].map(h => <th key={h}>{h}</th>)}
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {peers.peers.slice(0, 15).map(p => (
                                            <tr key={p.ticker} style={{ background: p.ticker === ticker?.toUpperCase() ? "rgba(63,185,80,0.06)" : undefined }}>
                                                <td style={{ fontWeight: p.ticker === ticker?.toUpperCase() ? 700 : 400, color: "var(--accent-blue)", fontFamily: "JetBrains Mono, monospace" }}>
                                                    {p.ticker}
                                                </td>
                                                <td>{fmt(p.pe_ratio)}</td>
                                                <td>{fmt(p.pb_ratio)}</td>
                                                <td style={{ color: p.roe && p.roe > 0 ? "var(--accent-green)" : "var(--accent-red)" }}>
                                                    {p.roe ? (Number(p.roe) * 100).toFixed(1) + "%" : "—"}
                                                </td>
                                                <td style={{ color: p.revenue_growth && p.revenue_growth > 0 ? "var(--accent-green)" : "var(--accent-red)" }}>
                                                    {fmtPct(p.revenue_growth)}
                                                </td>
                                                <td style={{ fontWeight: 600 }}>{fmt(p.potential_score, 1)}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}
                </div>

                {/* Right column — Score + DCF */}
                <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                    {/* Score */}
                    <div className="surface" style={{ padding: 20, textAlign: "center" }}>
                        <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 16 }}>Potential Score</div>
                        {analysis?.potential_score != null && (
                            <>
                                <div style={{ display: "flex", justifyContent: "center" }}>
                                    <ScoreRing score={analysis.potential_score} />
                                </div>
                                <div style={{ marginTop: 12, fontSize: 12, color: "var(--text-muted)" }}>
                                    {analysis.potential_score >= 70 ? "🟢 Tiềm năng cao"
                                        : analysis.potential_score >= 45 ? "🟡 Trung bình"
                                            : "🔴 Tiềm năng thấp"}
                                </div>
                            </>
                        )}
                    </div>

                    {/* DCF */}
                    {dcf && (
                        <div className="surface" style={{ padding: 20 }}>
                            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 16 }}>DCF Valuation</div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                                    <span style={{ color: "var(--text-muted)" }}>Giá thị trường</span>
                                    <span style={{ fontFamily: "JetBrains Mono" }}>
                                        {dcf.market_price?.toLocaleString("vi-VN")}
                                    </span>
                                </div>
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                                    <span style={{ color: "var(--text-muted)" }}>Giá nội tại</span>
                                    <span style={{ fontFamily: "JetBrains Mono", fontWeight: 700 }}>
                                        {dcf.intrinsic_value_per_share?.toLocaleString("vi-VN")}
                                    </span>
                                </div>
                                {dcf.upside_pct != null && (
                                    <div style={{
                                        display: "flex", justifyContent: "space-between", fontSize: 15,
                                        padding: "10px 0", borderTop: "1px solid var(--bg-border)",
                                    }}>
                                        <span>Upside/Downside</span>
                                        <span style={{
                                            fontWeight: 700, fontFamily: "JetBrains Mono",
                                            color: dcf.upside_pct >= 0 ? "var(--accent-green)" : "var(--accent-red)",
                                        }}>
                                            {dcf.upside_pct >= 0 ? "+" : ""}{dcf.upside_pct.toFixed(1)}%
                                        </span>
                                    </div>
                                )}
                                <div style={{ marginTop: 4, borderTop: "1px solid var(--bg-border)", paddingTop: 10, fontSize: 11, color: "var(--text-muted)", display: "flex", flexDirection: "column", gap: 4 }}>
                                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                                        <span>Growth rate</span><span>{dcf.growth_rate_used}%</span>
                                    </div>
                                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                                        <span>Discount rate</span><span>{dcf.discount_rate}%</span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Technical snapshot */}
                    <div className="surface" style={{ padding: 20 }}>
                        <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 12 }}>Technical Signals</div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 13 }}>
                            {[
                                ["RSI (14)", fmt(t.rsi_14, 1)],
                                ["MACD Trend", t.macd_trend],
                                ["MA Signal", String(t.ma_cross_signal || "").replace("_", " ")],
                                ["BB Position", t.bb_position],
                                ["Vol Ratio", t.vol_ratio ? fmt(t.vol_ratio, 1) + "x" : "—"],
                                ["ATR (14)", fmt(t.atr_14)],
                            ].map(([label, value]) => (
                                <div key={String(label)} style={{ display: "flex", justifyContent: "space-between" }}>
                                    <span style={{ color: "var(--text-muted)" }}>{label}</span>
                                    <span style={{ fontFamily: "JetBrains Mono" }}>{String(value ?? "—")}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

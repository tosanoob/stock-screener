"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { screenStocks, type StockRow, type ScreenerFilters } from "@/lib/api";

const PRESETS = ["value", "growth", "momentum", "turnaround", "high_quality"];

const SIGNAL_BADGE: Record<string, string> = {
    golden_cross: "badge-green",
    death_cross: "badge-red",
    above_both: "badge-blue",
    below_both: "badge-gray",
    bullish: "badge-green",
    bearish: "badge-red",
    neutral: "badge-gray",
};

function fmt(v: number | null | undefined, decimals = 2) {
    if (v == null) return "—";
    return Number(v).toFixed(decimals);
}
function fmtPct(v: number | null | undefined) {
    if (v == null) return "—";
    const val = Number(v) * 100;
    return (val >= 0 ? "+" : "") + val.toFixed(1) + "%";
}
function fmtCap(v: number | null | undefined) {
    if (!v) return "—";
    return (v / 1e12).toFixed(2) + " T";
}

function ScoreBar({ score }: { score: number | null }) {
    if (score == null) return <span className="text-muted">—</span>;
    const color = score >= 70 ? "var(--accent-green)" : score >= 45 ? "var(--accent-yellow)" : "var(--accent-red)";
    return (
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{
                width: 60, height: 6, background: "var(--bg-border)", borderRadius: 3, overflow: "hidden"
            }}>
                <div style={{ width: `${score}%`, height: "100%", background: color, borderRadius: 3 }} />
            </div>
            <span style={{ color, fontWeight: 600, fontFamily: "JetBrains Mono, monospace" }}>
                {score.toFixed(0)}
            </span>
        </div>
    );
}

export default function ScreenerPage() {
    const router = useRouter();
    const [filters, setFilters] = useState<ScreenerFilters>({ sort_by: "score", limit: 100 });
    const [results, setResults] = useState<StockRow[]>([]);
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const set = (key: keyof ScreenerFilters, value: unknown) =>
        setFilters(f => ({ ...f, [key]: value || undefined }));

    const handleScreen = async () => {
        setLoading(true);
        setError("");
        try {
            const clean: Record<string, unknown> = {};
            for (const [k, v] of Object.entries(filters)) {
                if (v !== undefined && v !== "" && v !== null) clean[k] = v;
            }
            const res = await screenStocks(clean as ScreenerFilters);
            setResults(res.data.results);
            setTotal(res.data.total);
        } catch {
            setError("Lỗi kết nối tới backend. Đảm bảo backend đang chạy.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div style={{ display: "flex", height: "calc(100vh - 52px)" }}>
            {/* ── Filter Panel ─────────────────────────────── */}
            <aside style={{
                width: 280, flexShrink: 0, background: "var(--bg-surface)",
                borderRight: "1px solid var(--bg-border)",
                padding: 20, overflowY: "auto", display: "flex", flexDirection: "column", gap: 20,
            }}>
                <div>
                    <h2 style={{ fontSize: 13, fontWeight: 600, color: "var(--text-muted)", marginBottom: 12, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                        Quick Presets
                    </h2>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                        {PRESETS.map(p => (
                            <button key={p} onClick={() => set("preset", filters.preset === p ? "" : p)}
                                className="btn btn-secondary"
                                style={{
                                    fontSize: 12, padding: "4px 10px",
                                    background: filters.preset === p ? "var(--accent-green)" : undefined,
                                    color: filters.preset === p ? "#000" : undefined,
                                    borderColor: filters.preset === p ? "transparent" : undefined,
                                }}>
                                {p.replace("_", " ")}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Fundamental */}
                <div>
                    <h3 style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                        Fundamental
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                        {[
                            ["P/E tối đa", "pe_max"],
                            ["P/B tối đa", "pb_max"],
                            ["ROE tối thiểu (%)", "roe_min"],
                            ["ROA tối thiểu (%)", "roa_min"],
                            ["Debt/Equity tối đa", "debt_equity_max"],
                            ["Tăng trưởng DT (%)", "revenue_growth_min"],
                        ].map(([label, key]) => (
                            <div key={key}>
                                <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>{label}</div>
                                <input type="number" placeholder="—" style={{ width: "100%" }}
                                    onChange={e => set(key as keyof ScreenerFilters, e.target.value ? parseFloat(e.target.value) : undefined)}
                                />
                            </div>
                        ))}
                    </div>
                </div>

                {/* Technical */}
                <div>
                    <h3 style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                        Technical
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                        <div style={{ display: "flex", gap: 6 }}>
                            <div style={{ flex: 1 }}>
                                <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>RSI min</div>
                                <input type="number" placeholder="30" style={{ width: "100%" }}
                                    onChange={e => set("rsi_min", e.target.value ? parseFloat(e.target.value) : undefined)}
                                />
                            </div>
                            <div style={{ flex: 1 }}>
                                <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>RSI max</div>
                                <input type="number" placeholder="70" style={{ width: "100%" }}
                                    onChange={e => set("rsi_max", e.target.value ? parseFloat(e.target.value) : undefined)}
                                />
                            </div>
                        </div>

                        <div>
                            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>MA Signal</div>
                            <select style={{ width: "100%" }} onChange={e => set("ma_cross", e.target.value)}>
                                <option value="">Tất cả</option>
                                <option value="golden_cross">Golden Cross</option>
                                <option value="above_both">Trên cả 2 MA</option>
                                <option value="below_both">Dưới cả 2 MA</option>
                                <option value="death_cross">Death Cross</option>
                            </select>
                        </div>

                        <div>
                            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>MACD Trend</div>
                            <select style={{ width: "100%" }} onChange={e => set("macd_trend", e.target.value)}>
                                <option value="">Tất cả</option>
                                <option value="bullish">Bullish</option>
                                <option value="neutral">Neutral</option>
                                <option value="bearish">Bearish</option>
                            </select>
                        </div>

                        <label style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer", fontSize: 13 }}>
                            <input type="checkbox" onChange={e => set("vol_spike", e.target.checked || undefined)} />
                            Volume Spike (&gt;1.5x MA20)
                        </label>
                    </div>
                </div>

                {/* Sort */}
                <div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 3 }}>Sắp xếp theo</div>
                    <select style={{ width: "100%" }} onChange={e => set("sort_by", e.target.value)} defaultValue="score">
                        <option value="score">Potential Score</option>
                        <option value="pe">P/E (thấp nhất)</option>
                        <option value="roe">ROE (cao nhất)</option>
                        <option value="market_cap">Vốn hoá</option>
                    </select>
                </div>

                <button className="btn btn-primary" style={{ width: "100%", justifyContent: "center", fontSize: 14 }}
                    onClick={handleScreen} disabled={loading}>
                    {loading ? "Đang lọc..." : "🔍 Screen"}
                </button>
            </aside>

            {/* ── Results Table ─────────────────────────────── */}
            <div style={{ flex: 1, overflow: "auto", padding: 20 }}>
                {error && (
                    <div style={{ padding: 12, background: "rgba(248,81,73,0.1)", border: "1px solid rgba(248,81,73,0.3)", borderRadius: 6, color: "var(--accent-red)", marginBottom: 16, fontSize: 13 }}>
                        {error}
                    </div>
                )}

                {results.length > 0 && (
                    <div style={{ marginBottom: 12, fontSize: 13, color: "var(--text-muted)" }}>
                        Tìm được <span style={{ color: "var(--text-primary)", fontWeight: 600 }}>{total}</span> cổ phiếu
                    </div>
                )}

                {results.length === 0 && !loading && (
                    <div style={{
                        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
                        height: "60vh", gap: 12, color: "var(--text-muted)",
                    }}>
                        <span style={{ fontSize: 48 }}>🔍</span>
                        <p style={{ fontSize: 16 }}>Chọn bộ lọc và nhấn Screen để bắt đầu</p>
                        <p style={{ fontSize: 13 }}>Hoặc chọn một Preset để dùng tiêu chí có sẵn</p>
                    </div>
                )}

                {results.length > 0 && (
                    <div className="surface" style={{ overflow: "auto" }}>
                        <table className="data-table">
                            <thead>
                                <tr>
                                    {["Ticker", "Tên", "Sàn", "Ngành", "Giá", "Vốn hoá", "P/E", "P/B", "ROE%", "Rev Growth", "RSI", "MA Signal", "MACD", "Vol Ratio", "Score"].map(h => (
                                        <th key={h}>{h}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {results.map(r => (
                                    <tr key={r.ticker} style={{ cursor: "pointer" }}
                                        onClick={() => router.push(`/stocks/${r.ticker}`)}>
                                        <td style={{ fontWeight: 700, color: "var(--accent-blue)", fontFamily: "JetBrains Mono, monospace" }}>
                                            {r.ticker}
                                        </td>
                                        <td style={{ maxWidth: 140, overflow: "hidden", textOverflow: "ellipsis", color: "var(--text-muted)", fontSize: 12 }}>
                                            {r.company_name}
                                        </td>
                                        <td><span className="badge badge-blue">{r.exchange}</span></td>
                                        <td style={{ color: "var(--text-muted)", fontSize: 12 }}>{r.industry || r.sector}</td>
                                        <td style={{ fontFamily: "JetBrains Mono, monospace" }}>
                                            {r.last_price ? r.last_price.toLocaleString("vi-VN") : "—"}
                                        </td>
                                        <td style={{ color: "var(--text-muted)" }}>{fmtCap(r.market_cap)}</td>
                                        <td>{fmt(r.pe_ratio)}</td>
                                        <td>{fmt(r.pb_ratio)}</td>
                                        <td style={{ color: r.roe && r.roe > 0 ? "var(--accent-green)" : "var(--accent-red)" }}>
                                            {r.roe ? (r.roe * 100).toFixed(1) + "%" : "—"}
                                        </td>
                                        <td style={{ color: r.revenue_growth && r.revenue_growth > 0 ? "var(--accent-green)" : "var(--accent-red)" }}>
                                            {fmtPct(r.revenue_growth)}
                                        </td>
                                        <td style={{ fontFamily: "JetBrains Mono, monospace" }}>{fmt(r.rsi_14, 1)}</td>
                                        <td>
                                            {r.ma_cross_signal && (
                                                <span className={`badge ${SIGNAL_BADGE[r.ma_cross_signal] || "badge-gray"}`}>
                                                    {r.ma_cross_signal.replace("_", " ")}
                                                </span>
                                            )}
                                        </td>
                                        <td>
                                            {r.macd_trend && (
                                                <span className={`badge ${SIGNAL_BADGE[r.macd_trend] || "badge-gray"}`}>
                                                    {r.macd_trend}
                                                </span>
                                            )}
                                        </td>
                                        <td>{fmt(r.vol_ratio, 1)}x</td>
                                        <td><ScoreBar score={r.potential_score} /></td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}

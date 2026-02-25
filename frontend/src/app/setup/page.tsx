"use client";
import { useState, useEffect, useCallback } from "react";
import {
    getDbStatus, syncStocks, syncPrices, syncFundamentals,
    getAdminStockList, type DbStatus,
} from "@/lib/api";

const PERIODS = [
    { value: "1y", label: "1 năm" },
    { value: "2y", label: "2 năm" },
    { value: "5y", label: "5 năm (khuyến nghị)" },
    { value: "max", label: "Toàn bộ (lâu nhất)" },
];

interface StockItem { ticker: string; company_name: string; exchange: string; sector: string; }

function StatusCard({ label, count, color }: { label: string; count: number; color: string }) {
    return (
        <div className="surface-2" style={{ padding: "14px 18px", textAlign: "center", flex: 1 }}>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>{label}</div>
            <div style={{ fontSize: 28, fontWeight: 800, fontFamily: "JetBrains Mono, monospace", color }}>
                {count.toLocaleString("vi-VN")}
            </div>
        </div>
    );
}

function StepHeader({ num, title, done }: { num: number; title: string; done: boolean }) {
    return (
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
            <div style={{
                width: 32, height: 32, borderRadius: "50%", display: "flex", alignItems: "center", justifyContent: "center",
                background: done ? "var(--accent-green)" : "var(--bg-surface-2)",
                border: done ? "none" : "2px solid var(--bg-border)",
                fontSize: done ? 16 : 14, fontWeight: 700, flexShrink: 0,
            }}>
                {done ? "✓" : num}
            </div>
            <h3 style={{ fontSize: 15, fontWeight: 600, color: done ? "var(--text-muted)" : "var(--text-primary)" }}>
                {title}
            </h3>
        </div>
    );
}

export default function SetupPage() {
    const [dbStatus, setDbStatus] = useState<DbStatus | null>(null);
    const [stocks, setStocks] = useState<StockItem[]>([]);
    const [selectedTickers, setSelectedTickers] = useState<string[]>([]);
    const [period, setPeriod] = useState("5y");
    const [exchangeFilter, setExchangeFilter] = useState("ALL");
    const [tickerFilter, setTickerFilter] = useState("");

    const [stepMsg, setStepMsg] = useState<Record<number, string>>({});
    const [stepLoading, setStepLoading] = useState<Record<number, boolean>>({});
    const [stepDone, setStepDone] = useState<Record<number, boolean>>({});

    const loadDbStatus = useCallback(async () => {
        try {
            const r = await getDbStatus();
            setDbStatus(r.data);
        } catch { /* backend chưa up */ }
    }, []);

    const loadStockList = useCallback(async () => {
        try {
            const r = await getAdminStockList();
            setStocks(r.data);
        } catch { }
    }, []);

    useEffect(() => {
        loadDbStatus();
        const t = setInterval(loadDbStatus, 5000);
        return () => clearInterval(t);
    }, [loadDbStatus]);

    const runStep = async (step: number, fn: () => Promise<unknown>, successMsg: string) => {
        setStepLoading(p => ({ ...p, [step]: true }));
        setStepMsg(p => ({ ...p, [step]: "Đang xử lý..." }));
        try {
            await fn();
            setStepMsg(p => ({ ...p, [step]: `✅ ${successMsg}` }));
            setStepDone(p => ({ ...p, [step]: true }));

            // Reload data sau mỗi bước
            await loadDbStatus();
            if (step === 1) await loadStockList();
        } catch (e: unknown) {
            const msg = e instanceof Error ? e.message : "Lỗi không xác định";
            setStepMsg(p => ({ ...p, [step]: `❌ ${msg}` }));
        } finally {
            setStepLoading(p => ({ ...p, [step]: false }));
        }
    };

    const filteredStocks = stocks.filter(s =>
        (exchangeFilter === "ALL" || s.exchange === exchangeFilter) &&
        (tickerFilter === "" || s.ticker.includes(tickerFilter.toUpperCase()) || s.company_name.toLowerCase().includes(tickerFilter.toLowerCase()))
    );

    const exchanges = ["ALL", ...Array.from(new Set(stocks.map(s => s.exchange))).sort()];

    const toggleTicker = (ticker: string) =>
        setSelectedTickers(prev =>
            prev.includes(ticker) ? prev.filter(t => t !== ticker) : [...prev, ticker]
        );

    const selectAll = () => setSelectedTickers(filteredStocks.map(s => s.ticker));
    const clearAll = () => setSelectedTickers([]);

    return (
        <div style={{ maxWidth: 960, margin: "0 auto", padding: 32, display: "flex", flexDirection: "column", gap: 28 }}>
            {/* Header */}
            <div>
                <h1 style={{ fontSize: 26, fontWeight: 800, marginBottom: 6 }}>
                    🛠️ Setup & Data Crawl
                </h1>
                <p style={{ fontSize: 14, color: "var(--text-muted)" }}>
                    Database đang trống? Làm theo 3 bước dưới đây để khởi tạo dữ liệu.
                </p>
            </div>

            {/* DB Status Bar */}
            <div className="surface" style={{ padding: 20 }}>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 12, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                    Trạng thái Database (tự cập nhật mỗi 5s)
                </div>
                {dbStatus ? (
                    <div style={{ display: "flex", gap: 12 }}>
                        <StatusCard label="Cổ phiếu" count={dbStatus.stocks}
                            color={dbStatus.stocks > 0 ? "var(--accent-green)" : "var(--accent-red)"} />
                        <StatusCard label="OHLCV records" count={dbStatus.prices}
                            color={dbStatus.prices > 0 ? "var(--accent-green)" : "var(--text-muted)"} />
                        <StatusCard label="Fundamentals" count={dbStatus.fundamentals}
                            color={dbStatus.fundamentals > 0 ? "var(--accent-green)" : "var(--text-muted)"} />
                        <StatusCard label="TA Snapshots" count={dbStatus.ta_snapshots}
                            color={dbStatus.ta_snapshots > 0 ? "var(--accent-green)" : "var(--text-muted)"} />
                    </div>
                ) : (
                    <div style={{ color: "var(--text-muted)", fontSize: 13 }}>
                        ⚠️ Không kết nối được backend. Đảm bảo <code>uvicorn</code> đang chạy trên port 8000.
                    </div>
                )}
            </div>

            {/* Step 1 */}
            <div className="surface" style={{ padding: 24 }}>
                <StepHeader num={1} title="Đồng bộ danh sách cổ phiếu (HOSE / HNX / UPCOM)" done={!!stepDone[1] || (dbStatus?.stocks ?? 0) > 0} />
                <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 16 }}>
                    Fetch toàn bộ danh sách cổ phiếu từ <strong>vnstock</strong> và lưu vào bảng <code>stocks</code>.
                    Mất khoảng <strong>10-30 giây</strong>.
                </p>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <button
                        className="btn btn-primary"
                        onClick={() => runStep(1, syncStocks, "Đã gửi lệnh sync danh sách cổ phiếu! Kiểm tra số lượng bên trên.")}
                        disabled={!!stepLoading[1]}
                    >
                        {stepLoading[1] ? "⏳ Đang gửi..." : "▶ Sync danh sách cổ phiếu"}
                    </button>
                    {dbStatus && dbStatus.stocks > 0 && (
                        <button className="btn btn-secondary" onClick={loadStockList} disabled={stocks.length > 0}>
                            {stocks.length > 0 ? `✓ Đã load ${stocks.length} cổ phiếu` : "Load danh sách để chọn ở bước 2"}
                        </button>
                    )}
                </div>
                {stepMsg[1] && (
                    <div style={{ marginTop: 10, fontSize: 13, padding: "8px 12px", background: "var(--bg-surface-2)", borderRadius: 6 }}>
                        {stepMsg[1]}
                    </div>
                )}
                <p style={{ marginTop: 10, fontSize: 12, color: "var(--text-muted)" }}>
                    💡 Lệnh chạy background — số lượng cổ phiếu sẽ tăng dần trên thanh trạng thái.
                </p>
            </div>

            {/* Step 2 */}
            <div className="surface" style={{ padding: 24 }}>
                <StepHeader num={2} title="Fetch lịch sử giá + tính TA Indicators + Potential Score" done={!!stepDone[2] || (dbStatus?.prices ?? 0) > 0} />
                <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 16 }}>
                    Mỗi cổ phiếu mất <strong>3-8 giây</strong>. Nên chọn trước 10-20 cổ phiếu để test,
                    sau đó chạy toàn bộ vào ban đêm.
                </p>

                {/* Period selector */}
                <div style={{ marginBottom: 14, display: "flex", gap: 8, alignItems: "center" }}>
                    <span style={{ fontSize: 13, color: "var(--text-muted)" }}>Khoảng thời gian:</span>
                    {PERIODS.map(p => (
                        <button key={p.value}
                            className={`btn ${period === p.value ? "btn-primary" : "btn-secondary"}`}
                            style={{ fontSize: 12, padding: "4px 12px" }}
                            onClick={() => setPeriod(p.value)}>
                            {p.label}
                        </button>
                    ))}
                </div>

                {/* Stock list chooser */}
                {stocks.length > 0 && (
                    <div style={{ marginBottom: 14 }}>
                        <div style={{ display: "flex", gap: 8, marginBottom: 10, flexWrap: "wrap", alignItems: "center" }}>
                            <input placeholder="🔍 Tìm ticker / tên công ty" style={{ width: 220 }}
                                value={tickerFilter} onChange={e => setTickerFilter(e.target.value)} />
                            {exchanges.map(ex => (
                                <button key={ex}
                                    className={`btn ${exchangeFilter === ex ? "btn-primary" : "btn-secondary"}`}
                                    style={{ fontSize: 12, padding: "4px 10px" }}
                                    onClick={() => setExchangeFilter(ex)}>
                                    {ex}
                                </button>
                            ))}
                            <button className="btn btn-secondary" style={{ fontSize: 12 }} onClick={selectAll}>Chọn tất cả ({filteredStocks.length})</button>
                            <button className="btn btn-secondary" style={{ fontSize: 12 }} onClick={clearAll}>Bỏ chọn</button>
                            {selectedTickers.length > 0 && (
                                <span style={{ fontSize: 12, color: "var(--accent-green)" }}>
                                    ✓ Đã chọn {selectedTickers.length} cổ phiếu
                                </span>
                            )}
                        </div>

                        <div style={{ maxHeight: 220, overflowY: "auto", border: "1px solid var(--bg-border)", borderRadius: 6 }}>
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th style={{ width: 36 }}></th>
                                        <th>Ticker</th>
                                        <th>Tên</th>
                                        <th>Sàn</th>
                                        <th>Ngành</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {filteredStocks.slice(0, 200).map(s => {
                                        const checked = selectedTickers.includes(s.ticker);
                                        return (
                                            <tr key={s.ticker} style={{ cursor: "pointer", background: checked ? "rgba(63,185,80,0.06)" : undefined }}
                                                onClick={() => toggleTicker(s.ticker)}>
                                                <td>
                                                    <input type="checkbox" checked={checked} readOnly style={{ cursor: "pointer" }} />
                                                </td>
                                                <td style={{ fontWeight: 700, fontFamily: "JetBrains Mono, monospace", color: "var(--accent-blue)" }}>{s.ticker}</td>
                                                <td style={{ color: "var(--text-muted)", fontSize: 12 }}>{s.company_name}</td>
                                                <td><span className="badge badge-blue">{s.exchange}</span></td>
                                                <td style={{ fontSize: 12, color: "var(--text-muted)" }}>{s.sector}</td>
                                            </tr>
                                        );
                                    })}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}

                <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                    <button
                        className="btn btn-primary"
                        disabled={!!stepLoading[2]}
                        onClick={() => runStep(2,
                            () => syncPrices(selectedTickers, period),
                            selectedTickers.length > 0
                                ? `Đang fetch ${selectedTickers.length} cổ phiếu (period=${period})...`
                                : `Đang fetch tất cả cổ phiếu (period=${period})...`
                        )}
                    >
                        {stepLoading[2] ? "⏳ Đang gửi..." : (
                            selectedTickers.length > 0
                                ? `▶ Fetch ${selectedTickers.length} cổ phiếu đã chọn`
                                : "▶ Fetch tất cả cổ phiếu"
                        )}
                    </button>
                </div>
                {stepMsg[2] && (
                    <div style={{ marginTop: 10, fontSize: 13, padding: "8px 12px", background: "var(--bg-surface-2)", borderRadius: 6 }}>
                        {stepMsg[2]}
                    </div>
                )}
                <p style={{ marginTop: 10, fontSize: 12, color: "var(--text-muted)" }}>
                    💡 Sau khi gửi xong, theo dõi log Celery Worker để xem tiến độ từng ticker.
                    Screener sẽ hoạt động ngay khi có ít nhất 1 ticker được xử lý xong.
                </p>
            </div>

            {/* Step 3 */}
            <div className="surface" style={{ padding: 24 }}>
                <StepHeader num={3} title="(Tùy chọn) Fetch BCTC — Fundamentals" done={!!stepDone[3] || (dbStatus?.fundamentals ?? 0) > 0} />
                <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 16 }}>
                    Fetch Bảng cân đối / Kết quả KD / Dòng tiền từ vnstock. Bước này không bắt buộc —
                    Screener và chart giá vẫn hoạt động khi bỏ qua. Tuy nhiên <strong>DCF valuation</strong> và <strong>Fundamental filters</strong>
                    {" "}cần dữ liệu này.
                </p>
                <div style={{ display: "flex", gap: 10 }}>
                    <button
                        className="btn btn-secondary"
                        disabled={!!stepLoading[3]}
                        onClick={() => runStep(3,
                            () => syncFundamentals(selectedTickers),
                            "Đang fetch fundamentals..."
                        )}
                    >
                        {stepLoading[3] ? "⏳ Đang gửi..." : (
                            selectedTickers.length > 0
                                ? `▶ Fetch BCTC cho ${selectedTickers.length} cổ phiếu đã chọn`
                                : "▶ Fetch BCTC cho tất cả"
                        )}
                    </button>
                </div>
                {stepMsg[3] && (
                    <div style={{ marginTop: 10, fontSize: 13, padding: "8px 12px", background: "var(--bg-surface-2)", borderRadius: 6 }}>
                        {stepMsg[3]}
                    </div>
                )}
            </div>

            {/* Done banner */}
            {(dbStatus?.prices ?? 0) > 0 && (
                <div style={{
                    padding: "20px 24px", borderRadius: 8,
                    background: "rgba(63,185,80,0.1)", border: "1px solid rgba(63,185,80,0.3)",
                    display: "flex", alignItems: "center", gap: 16,
                }}>
                    <span style={{ fontSize: 32 }}>🎉</span>
                    <div>
                        <div style={{ fontWeight: 700, fontSize: 16, color: "var(--accent-green)" }}>Database đã có dữ liệu!</div>
                        <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 4 }}>
                            Vào <a href="/" style={{ color: "var(--accent-blue)" }}>Screener</a> để bắt đầu lọc cổ phiếu.
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

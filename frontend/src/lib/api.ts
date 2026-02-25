import axios from "axios";

const api = axios.create({
    baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
    timeout: 30000,
});

// ─── Types ─────────────────────────────────────────────────────────────────

export interface StockRow {
    ticker: string;
    company_name: string;
    exchange: string;
    sector: string;
    industry: string;
    market_cap: number | null;
    pe_ratio: number | null;
    pb_ratio: number | null;
    roe: number | null;
    roa: number | null;
    revenue_growth: number | null;
    earnings_growth: number | null;
    debt_equity: number | null;
    eps: number | null;
    rsi_14: number | null;
    ma_cross_signal: string | null;
    macd_trend: string | null;
    vol_ratio: number | null;
    potential_score: number | null;
    last_price: number | null;
}

export interface ScreenerFilters {
    exchange?: string[];
    sector?: string[];
    preset?: string;
    pe_min?: number;
    pe_max?: number;
    pb_max?: number;
    roe_min?: number;
    roa_min?: number;
    debt_equity_max?: number;
    revenue_growth_min?: number;
    rsi_min?: number;
    rsi_max?: number;
    ma_cross?: string;
    macd_trend?: string;
    vol_spike?: boolean;
    sort_by?: string;
    page?: number;
    limit?: number;
}

export interface PriceBar {
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
}

export interface AnalysisResult {
    ticker: string;
    potential_score: number;
    fundamentals: Record<string, number | null>;
    technical: Record<string, number | string | null>;
    last_price: number | null;
    dcf: {
        intrinsic_value_per_share: number;
        upside_pct: number | null;
        growth_rate_used: number;
        discount_rate: number;
        market_price?: number;
    } | null;
    peers: {
        sector: string;
        peers: StockRow[];
        sector_averages: Record<string, number | null>;
        target_percentiles: Record<string, number | null>;
    };
}

// ─── API calls ─────────────────────────────────────────────────────────────

export const screenStocks = (filters: ScreenerFilters) =>
    api.post<{ total: number; results: StockRow[] }>("/api/screener", filters);

export const getPresets = () =>
    api.get<{ presets: string[] }>("/api/screener/presets");

export const listStocks = (params?: { exchange?: string; sector?: string }) =>
    api.get<StockRow[]>("/api/stocks", { params });

export const getPriceHistory = (ticker: string, period = "1y") =>
    api.get<{ ticker: string; data: PriceBar[] }>(`/api/stocks/${ticker}/price`, {
        params: { period },
    });

export const getIndicators = (ticker: string) =>
    api.get(`/api/stocks/${ticker}/indicators`);

export const getFinancials = (ticker: string, statement: "IS" | "BS" | "CF", periods = 8) =>
    api.get(`/api/stocks/${ticker}/financials`, { params: { statement, periods } });

export const getOverview = (ticker: string) =>
    api.get(`/api/stocks/${ticker}/overview`);

export const getAnalysis = (ticker: string) =>
    api.get<AnalysisResult>(`/api/analysis/${ticker}`);

export const submitBacktest = (payload: {
    tickers: string[];
    strategy: string;
    params: Record<string, number>;
    start_date: string;
    end_date: string;
    initial_capital: number;
    commission: number;
}) => api.post<{ job_id: string }>("/api/backtest", payload);

export const getBacktestResult = (jobId: string) =>
    api.get(`/api/backtest/${jobId}`);

export const listBacktestJobs = () =>
    api.get("/api/backtest");

// ─── Admin / Setup ──────────────────────────────────────────────────────────

export interface DbStatus {
    stocks: number;
    prices: number;
    fundamentals: number;
    ta_snapshots: number;
    is_empty: boolean;
}

export const getDbStatus = () =>
    api.get<DbStatus>("/api/admin/db-status");

export const syncStocks = () =>
    api.post("/api/admin/sync-stocks");

export const syncPrices = (tickers: string[] = [], period = "5y") =>
    api.post("/api/admin/sync-prices", { tickers, period });

export const syncFundamentals = (tickers: string[] = []) =>
    api.post("/api/admin/sync-fundamentals", tickers);

export const getAdminStockList = () =>
    api.get<{ ticker: string; company_name: string; exchange: string; sector: string }[]>(
        "/api/admin/stock-list"
    );

export default api;

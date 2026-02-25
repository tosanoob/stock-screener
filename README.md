# VN Stock Screener

Web app screening và phân tích tiềm năng cổ phiếu thị trường Việt Nam (HOSE/HNX/UPCOM).

## Tính năng

- **Screener** — Lọc cổ phiếu theo tiêu chí cơ bản (P/E, P/B, ROE, ROA...) và kỹ thuật (RSI, MACD, MA crossover, Volume)
- **Preset** — Value / Growth / Momentum / Turnaround / High Quality
- **Potential Score** — Điểm tiềm năng tổng hợp 0-100 (Tăng trưởng × Chất lượng × Định giá × Kỹ thuật)
- **Stock Detail** — Candlestick chart, BCTC, DCF valuation, so sánh ngành
- **Backtesting** — 3 chiến lược built-in (MA Crossover, RSI, Momentum), equity curve, trade log

## Stack

| Layer      | Tech                           |
| ---------- | ------------------------------ |
| Data       | vnstock (TCBS)                 |
| Backend    | FastAPI + Python 3.11          |
| Task Queue | Celery + Redis                 |
| Database   | PostgreSQL 15 + TimescaleDB    |
| Frontend   | Next.js 14 + TypeScript        |
| Charts     | TradingView Lightweight Charts |

## Khởi động nhanh

### 1. Clone và cấu hình

```bash
git clone <repo>
cd stock-screener
cp .env.example .env
```

*(Lưu ý: Chỉnh sửa `.env` khai báo đúng cấu hình database `localhost` hoặc `host.docker.internal` tùy cách chạy)*

### 2. Các cách khởi động dự án

#### Cách A: Chạy Native bằng Terminal (CMD/PowerShell trên Windows)

Yêu cầu: PostgreSQL và Redis đang được bật sẵn (có thể mount tự do như `postgres_db` `redis_db`). Chạy tuần tự các lệnh sau ở 4 tab terminal riêng biệt:

**Tab 1 — FastAPI Backend:**

```cmd
cd backend && .venv\Scripts\activate
uv pip install -r requirements.txt
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Tab 2 — Celery Worker:**
*(Nếu trên Windows, buộc phải có `--pool=solo`)*

```cmd
cd backend && .venv\Scripts\activate
uv run celery -A celery_worker worker --loglevel=info --pool=solo -Q default,backtest
```

**Tab 3 — Celery Beat (Scheduler tự động):**

```cmd
cd backend && .venv\Scripts\activate
uv run celery -A celery_worker beat --loglevel=info
```

**Tab 4 — Next.js Frontend:**

```cmd
cd frontend
npm install
npm run dev
```

*(Hoặc chạy qua shell script gộp trong môi trường Bash/WSL: `bash run_all.sh`)*

#### Cách B: Chạy qua Docker Compose

Tự động build toàn bộ môi trường và khởi kết nối mạng:

```bash
docker-compose up -d --build
```

### 3. Khởi tạo dữ liệu ban đầu

Truy cập giao diện cấu hình tại: **http://localhost:3000/setup**

Làm theo 3 bước có sẵn trên trình duyệt:

1. Đồng bộ cấu hình các mã Chứng khoán.
2. Fetch dữ liệu Lịch sử Giá và Technical Indicators.
3. Fetch Báo cáo Tài chính (Fundamentals).

*(Ngoài ra bạn có thể truy xuất Backend trực tiếp từ `python -c ...` qua CLI).*

### 4. Truy cập Web

| Khối                    | URL                         |
| ------------------------ | --------------------------- |
| Giao diện người dùng | http://localhost:3000       |
| Cài đặt Dữ liệu     | http://localhost:3000/setup |
| Backend API              | http://localhost:8000       |
| API Docs                 | http://localhost:8000/docs  |

## Cấu trúc project

```
stock-screener/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── main.py                     # FastAPI entrypoint
│   ├── celery_worker.py            # Celery tasks + scheduler
│   ├── requirements.txt
│   └── app/
│       ├── core/                   # Config, DB, Redis
│       ├── models/                 # SQLAlchemy ORM models
│       ├── data/                   # vnstock client + pipeline
│       ├── screener/               # Filter engine + presets
│       ├── analysis/               # Scorer, DCF, peer comparison
│       ├── backtest/               # Backtesting.py wrapper
│       └── api/                    # FastAPI routers
└── frontend/
    └── src/
        ├── app/
        │   ├── page.tsx            # Screener homepage
        │   ├── stocks/[ticker]/    # Stock detail page
        │   └── backtest/           # Backtest page
        └── lib/api.ts              # Typed API client
```

## Data Pipeline

Dữ liệu được cập nhật tự động qua Celery Beat:

- **16:30 ICT mỗi ngày** — EOD price + TA indicators + Potential Score
- **Thứ 2 hàng tuần** — Sync danh sách cổ phiếu

## API Chính

- `POST /api/screener` — Screen cổ phiếu với bộ lọc
- `GET /api/stocks/{ticker}/price` — OHLCV price history
- `GET /api/analysis/{ticker}` — Potential Score + DCF + Peer comparison
- `POST /api/backtest` — Submit backtest job (async)
- `GET /api/backtest/{job_id}` — Poll kết quả backtest

@echo off
setlocal

:: ============================================================
::  VN Stock Screener — Windows Launcher
::  Mỗi service sẽ mở trong một cửa sổ CMD riêng biệt
:: ============================================================

set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"

echo.
echo  ============================================
echo   VN Stock Screener — Khoi dong...
echo  ============================================
echo.

:: ── Tab 1: FastAPI Backend ──────────────────────────────────
echo  [1/4] Khoi dong FastAPI Backend (port 8000)...
start "Backend - FastAPI" cmd /k "cd /d %BACKEND% && .venv\Scripts\activate && uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 3 /nobreak >nul

:: ── Tab 2: Celery Worker ────────────────────────────────────
echo  [2/4] Khoi dong Celery Worker...
start "Celery Worker" cmd /k "cd /d %BACKEND% && .venv\Scripts\activate && uv run celery -A celery_worker worker --loglevel=info --pool=solo -Q default,backtest"

timeout /t 2 /nobreak >nul

:: ── Tab 3: Celery Beat ──────────────────────────────────────
echo  [3/4] Khoi dong Celery Beat (scheduler)...
start "Celery Beat" cmd /k "cd /d %BACKEND% && .venv\Scripts\activate && uv run celery -A celery_worker beat --loglevel=info"

timeout /t 2 /nobreak >nul

:: ── Tab 4: Next.js Frontend ─────────────────────────────────
echo  [4/4] Khoi dong Next.js Frontend (port 3000)...
start "Frontend - Next.js" cmd /k "cd /d %FRONTEND% && npm run dev"

echo.
echo  ============================================
echo   Tat ca service da duoc khoi dong!
echo.
echo   Frontend  : http://localhost:3000
echo   Setup UI  : http://localhost:3000/setup
echo   API       : http://localhost:8000
echo   API Docs  : http://localhost:8000/docs
echo  ============================================
echo.
echo  * De dung tat ca, dong 4 cua so CMD da mo.
echo.
pause

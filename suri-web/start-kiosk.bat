@echo off
chcp 65001 >nul
echo ==========================================
echo   SURI Web - Che do KHOA MAN HINH (Kiosk)
echo ==========================================
echo  Trinh duyet se mo toan man hinh (--kiosk),
echo  tu bat lai neu bi dong / minimize / mat focus.
echo  De thoat kiosk: dong cua so Backend nay.
echo ==========================================

echo.
echo [1/2] Cai dependencies backend...
cd /d "%~dp0backend"
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt --quiet

echo.
echo [2/2] Cai dependencies frontend...
cd /d "%~dp0frontend"
if not exist node_modules (
    npm install
)

echo.
echo ==========================================
echo  Khoi dong Frontend (port 3000) truoc...
echo ==========================================
cd /d "%~dp0frontend"
start "Suri Frontend" cmd /k "npm run dev"

rem Cho Vite san sang truoc khi backend mo trinh duyet kiosk
timeout /t 6 /nobreak >nul

echo.
echo ==========================================
echo  Khoi dong Backend (port 8000) + Kiosk...
echo ==========================================
cd /d "%~dp0backend"
call venv\Scripts\activate.bat
rem SURI_KIOSK=1 bao backend mo trinh duyet o che do kiosk + watchdog
rem (Tuy chon) SURI_KIOSK_URL de chi dinh trang mo san, vi du trang cua mot be:
rem   set SURI_KIOSK_URL=http://localhost:3000/khoi
start "Suri Backend" cmd /k "set SURI_KIOSK=1 && set PYTHONUNBUFFERED=1 && venv\Scripts\activate && uvicorn app.main:app --port 8000"

echo.
echo ==========================================
echo  Suri (kiosk) dang khoi dong...
echo ==========================================
pause

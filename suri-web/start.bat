@echo off
chcp 65001 >nul
echo ==========================================
echo   SURI Web MVP - Khoi dong
echo ==========================================

echo.
echo [1/2] Kiem tra Python va cai dependencies backend...
cd /d "%~dp0backend"
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt --quiet

echo.
echo [2/2] Kiem tra Node.js va cai dependencies frontend...
cd /d "%~dp0frontend"
if not exist node_modules (
    npm install
)

echo.
echo ==========================================
echo  Khoi dong Backend (port 8000)...
echo ==========================================
cd /d "%~dp0backend"
call venv\Scripts\activate.bat
start "Suri Backend" cmd /k "set PYTHONUNBUFFERED=1 && venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

timeout /t 3 /nobreak >nul

echo.
echo ==========================================
echo  Khoi dong Frontend (port 3000)...
echo ==========================================
cd /d "%~dp0frontend"
start "Suri Frontend" cmd /k "npm run dev"

timeout /t 3 /nobreak >nul

echo.
echo ==========================================
echo  Suri dang chay!
echo  Mo trinh duyet: http://localhost:3000
echo ==========================================
start http://localhost:3000

pause

@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
echo ==========================================
echo   SURI Web MVP - Khoi dong (che do LAN/IP)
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
echo  Tim dia chi IP LAN cua may nay...
echo ==========================================
rem Lay dia chi IPv4 dau tien (bo qua 127.0.0.1). Neu co nhieu card mang
rem (Wi-Fi, LAN, VirtualBox, WSL...) hay chon dung IP cung mang voi dien thoai.
set "LAN_IP="
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    set "ip=%%a"
    set "ip=!ip: =!"
    if "!LAN_IP!"=="" if not "!ip!"=="127.0.0.1" set "LAN_IP=!ip!"
)
if "%LAN_IP%"=="" set "LAN_IP=localhost"
echo   Cac dia chi IPv4 tren may:
ipconfig | findstr /c:"IPv4"
echo   -^> Se dung: %LAN_IP%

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
echo  Khoi dong Frontend (port 3000, mo ra LAN)...
echo ==========================================
rem --host de Vite lang nghe tren 0.0.0.0 (moi thiet bi trong mang deu vao duoc).
rem Vite tu proxy /api -^> backend localhost:8000 nen khong can mo backend ra LAN.
cd /d "%~dp0frontend"
start "Suri Frontend" cmd /k "npm run dev -- --host"

timeout /t 3 /nobreak >nul

echo.
echo ==========================================
echo  Suri dang chay!
echo.
echo  Tren may nay:      http://localhost:3000
echo  Tren dien thoai:   http://%LAN_IP%:3000
echo    (dien thoai phai cung mang Wi-Fi voi may tinh)
echo ==========================================
echo.
echo  LUU Y:
echo  - Neu dien thoai khong vao duoc: Windows Firewall dang chan cong 3000.
echo    Mo PowerShell (Admin) va chay lenh sau MOT LAN:
echo      netsh advfirewall firewall add rule name="Suri 3000" dir=in action=allow protocol=TCP localport=3000
echo  - Tinh nang giong noi (doc/nghe) chi chay on tren localhost hoac HTTPS;
echo    tren dien thoai qua http://IP co the bi trinh duyet chan micro.
echo ==========================================
start http://localhost:3000

pause
endlocal

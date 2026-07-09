@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo   SURI - che do go loi (hien nhat ky)
echo   Mo trinh duyet: http://localhost:8000
echo   Dong cua so nay de tat server.
echo ==========================================
echo.
"%~dp0python\python.exe" "%~dp0run_server.py"
echo.
echo Server da dung. Nhan phim bat ky de dong.
pause >nul

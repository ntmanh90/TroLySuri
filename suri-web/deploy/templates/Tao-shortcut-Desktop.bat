@echo off
chcp 65001 >nul
rem Tao shortcut "Suri" tren Desktop, tro toi launcher nen + dung icon suri.ico.
set "BASE=%~dp0"
if "%BASE:~-1%"=="\" set "BASE=%BASE:~0,-1%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$desktop = $ws.SpecialFolders('Desktop');" ^
  "$lnk = $ws.CreateShortcut((Join-Path $desktop 'Suri.lnk'));" ^
  "$lnk.TargetPath = 'wscript.exe';" ^
  "$lnk.Arguments = '\"%BASE%\Khoi-dong-Suri.vbs\"';" ^
  "$lnk.WorkingDirectory = '%BASE%';" ^
  "$lnk.IconLocation = '%BASE%\assets\suri.ico';" ^
  "$lnk.Description = 'Tro ly hoc tap Suri';" ^
  "$lnk.Save()"
echo.
echo Da tao shortcut "Suri" tren Desktop (icon suri.ico).
echo Tu gio chi can bam vao icon Suri tren Desktop de chay.
echo.
pause

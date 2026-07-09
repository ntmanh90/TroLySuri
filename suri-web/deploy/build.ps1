<#
  build.ps1 - Dung goi deploy TU CHUA cho Suri.

  Ket qua: deploy\build\SuriApp\  (chep nguyen thu muc nay sang may khac la chay).
  Bao gom: Python nhung + thu vien da cai + frontend da build + backend + data + icon + launcher.

  Yeu cau MAY BUILD (khong phai may dich): Windows 64-bit, co Node/npm, co Internet.
  Chay:  powershell -ExecutionPolicy Bypass -File deploy\build.ps1
  Tuy chon: -Zip de nen thanh SuriApp.zip ; -PyVer "3.11.9" doi phien ban Python nhung.
#>
[CmdletBinding()]
param(
    [string]$PyVer = "3.11.9",
    [switch]$Zip
)

$ErrorActionPreference = "Stop"
function Step($m) { Write-Host "`n=== $m ===" -ForegroundColor Cyan }

$Deploy   = $PSScriptRoot
$Root     = Split-Path $Deploy -Parent          # suri-web
$Backend  = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Assets   = Join-Path $Root "assets"
$Cache    = Join-Path $Deploy "cache"
$Out      = Join-Path $Deploy "build\SuriApp"

$PyZipUrl  = "https://www.python.org/ftp/python/$PyVer/python-$PyVer-embed-amd64.zip"
$GetPipUrl = "https://bootstrap.pypa.io/get-pip.py"

New-Item -ItemType Directory -Force -Path $Cache | Out-Null

# 1) Build frontend ----------------------------------------------------------
Step "Build frontend (vite)"
Push-Location $Frontend
try {
    if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
        Write-Host "Cai dependencies frontend (npm install)..."
        & npm install
        if ($LASTEXITCODE -ne 0) { throw "npm install that bai" }
    }
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build that bai" }
} finally { Pop-Location }
$Dist = Join-Path $Frontend "dist"
if (-not (Test-Path $Dist)) { throw "Khong tim thay $Dist sau khi build" }

# 2) Dung lai thu muc dau ra -------------------------------------------------
Step "Chuan bi thu muc dau ra"
if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
New-Item -ItemType Directory -Force -Path $Out | Out-Null

# 3) Python nhung ------------------------------------------------------------
Step "Lay Python nhung $PyVer"
$PyZip = Join-Path $Cache "python-$PyVer-embed-amd64.zip"
if (-not (Test-Path $PyZip)) {
    Write-Host "Tai $PyZipUrl ..."
    Invoke-WebRequest -Uri $PyZipUrl -OutFile $PyZip
}
$PyDir = Join-Path $Out "python"
Expand-Archive -Path $PyZip -DestinationPath $PyDir -Force
$PyExe = Join-Path $PyDir "python.exe"

# Bat site-packages trong file ._pth de pip/import hoat dong
$pth = Get-ChildItem $PyDir -Filter "*._pth" | Select-Object -First 1
if (-not $pth) { throw "Khong tim thay file ._pth trong Python nhung" }
$base = [IO.Path]::GetFileNameWithoutExtension($pth.Name)   # vd: python311
Set-Content -Path $pth.FullName -Encoding ascii -Value @(
    "$base.zip", ".", "Lib\site-packages", "import site"
)

# 4) pip + thu vien ----------------------------------------------------------
Step "Cai pip vao Python nhung"
$GetPip = Join-Path $Cache "get-pip.py"
if (-not (Test-Path $GetPip)) {
    Invoke-WebRequest -Uri $GetPipUrl -OutFile $GetPip
}
& $PyExe $GetPip --no-warn-script-location
if ($LASTEXITCODE -ne 0) { throw "Cai pip that bai" }

Step "Cai thu vien (requirements-deploy.txt)"
& $PyExe -m pip install --no-warn-script-location --no-cache-dir -r (Join-Path $Deploy "requirements-deploy.txt")
if ($LASTEXITCODE -ne 0) { throw "pip install that bai" }

# Don rac de goi gon hon
Get-ChildItem $PyDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 5) Chep ma nguon + du lieu + giao dien ------------------------------------
Step "Chep backend / data / web / assets / launcher"
Copy-Item (Join-Path $Backend "app")  (Join-Path $Out "app")  -Recurse
Copy-Item (Join-Path $Backend "data") (Join-Path $Out "data") -Recurse
Copy-Item $Dist (Join-Path $Out "web") -Recurse

# Don __pycache__ trong app vua chep
Get-ChildItem (Join-Path $Out "app") -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

New-Item -ItemType Directory -Force -Path (Join-Path $Out "assets") | Out-Null
Copy-Item (Join-Path $Assets "suri.ico") (Join-Path $Out "assets\suri.ico")
if (Test-Path (Join-Path $Assets "suri-100.png")) {
    Copy-Item (Join-Path $Assets "suri-100.png") (Join-Path $Out "assets\suri-100.png")
}

Copy-Item (Join-Path $Deploy "run_server.py") (Join-Path $Out "run_server.py")
Copy-Item (Join-Path $Deploy "templates\*") $Out -Recurse -Force

# 6) (Tuy chon) nen lai -------------------------------------------------------
if ($Zip) {
    Step "Nen SuriApp.zip"
    $ZipPath = Join-Path (Join-Path $Deploy "build") "SuriApp.zip"
    if (Test-Path $ZipPath) { Remove-Item -Force $ZipPath }
    Compress-Archive -Path $Out -DestinationPath $ZipPath
    Write-Host "Da tao: $ZipPath"
}

Step "XONG"
Write-Host "Goi deploy o: $Out" -ForegroundColor Green
Write-Host "Chep nguyen thu muc 'SuriApp' sang may dich, chay 'Tao-shortcut-Desktop.bat' roi bam icon Suri."

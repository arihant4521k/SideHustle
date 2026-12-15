@echo off
setlocal
cd /d "%~dp0"
title Upload Server Launcher

rem ---- Set your upload password here (no spaces around the = sign) ----
set UPLOAD_PASSWORD=change-this-password

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install it from python.org and tick "Add to PATH".
    pause
    exit /b 1
)

where cloudflared >nul 2>nul
if errorlevel 1 (
    echo cloudflared was not found. Run: winget install Cloudflare.cloudflared
    echo Then close this window and run this file again.
    pause
    exit /b 1
)

python -c "import flask" >nul 2>nul
if errorlevel 1 (
    echo Installing Flask...
    pip install flask
)

echo Starting upload server...
start "Upload Server" cmd /k python upload_server.py

timeout /t 3 /nobreak >nul

echo.
echo Starting tunnel. Look for the https://....trycloudflare.com link below.
echo Share that link and the password. Press Ctrl+C here to stop the tunnel.
echo.
cloudflared tunnel --url http://localhost:5000

echo.
echo Tunnel stopped. Close the "Upload Server" window to stop the server.
pause

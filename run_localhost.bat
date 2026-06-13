@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

set "PORT="
for /L %%P in (8501,1,8599) do (
  powershell -NoProfile -Command "if ((Get-NetTCPConnection -LocalPort %%P -ErrorAction SilentlyContinue) -eq $null) { exit 0 } else { exit 1 }" >nul 2>nul
  if !errorlevel! EQU 0 (
    set "PORT=%%P"
    goto :found_port
  )
)

echo No free port found in range 8501-8599.
exit /b 1

:found_port
echo.
echo Photomaker starting on:
echo http://localhost:%PORT%
echo.

py -m streamlit run app.py --server.address localhost --server.port %PORT%

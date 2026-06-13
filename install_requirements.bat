@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo Installing Photomaker requirements...
py -m pip install -r requirements.txt

echo.
echo Installing Photomaker in editable mode...
py -m pip install -e .

echo.
echo Done.

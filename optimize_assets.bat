@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo Optimizing PNG/JPG assets...
py scripts\optimize_assets.py --apply

echo.
echo Original files were backed up to .asset_backups

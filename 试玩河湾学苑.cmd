@echo off
cd /d "%~dp0"
node integration/tools/preview-garden.mjs
if errorlevel 1 pause

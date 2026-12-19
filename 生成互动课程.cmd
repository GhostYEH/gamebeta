@echo off
cd /d "%~dp0"
node integration/tools/preview-course.mjs
if errorlevel 1 pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Запуск агента расписывания входящих...
python esed_router.py %*
pause

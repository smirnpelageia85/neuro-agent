@echo off
chcp 65001 >nul 2>&1
title Агент Минспорт — Тестовый режим
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo  [ОШИБКА] Агент не установлен.
    echo  Сначала запустите install.bat
    pause
    exit /b 1
)

echo.
echo  ====================================================
echo   Агент Минспорт — ТЕСТОВЫЙ РЕЖИМ
echo   (без подключения к реальным системам)
echo  ====================================================
echo.
echo  Запуск...
echo.

.venv\Scripts\python main_agent.py --test-mode

echo.
echo  ----------------------------------------------------
echo  Готово! PDF-отчёт сохранён в папке:
echo  %CD%\output\
echo  ----------------------------------------------------
echo.
pause

@echo off
chcp 65001 >nul 2>&1
title Агент Минспорт — Тест

set "BASE=%~dp0"
set "PYTHON=%BASE%python\python.exe"
set "PLAYWRIGHT_BROWSERS_PATH=%BASE%browsers"
set "PYTHONUTF8=1"

if not exist "%PYTHON%" (
    echo.
    echo  [ОШИБКА] Портативный Python не найден.
    echo.
    echo  Флешка не собрана. Обратитесь к ответственному за IT —
    echo  нужно запустить СОБРАТЬ_ФЛЕШКУ.bat на компьютере с интернетом.
    echo.
    pause
    exit /b 1
)

:: Копируем config.yaml в папку агента перед запуском
copy "%BASE%config.yaml" "%BASE%agent\config.yaml" /Y >nul 2>&1

echo.
echo  ====================================================
echo   Агент Минспорт — ТЕСТОВЫЙ РЕЖИМ
echo   (без подключения к реальным системам)
echo  ====================================================
echo.

cd /d "%BASE%agent"
"%PYTHON%" main_agent.py --test-mode

echo.
echo  ----------------------------------------------------
echo  Готово! PDF-отчёт сохранён в папке:
echo  %BASE%output\
echo  ----------------------------------------------------
echo.
pause

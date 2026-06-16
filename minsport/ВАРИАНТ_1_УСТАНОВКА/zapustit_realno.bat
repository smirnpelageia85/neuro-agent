@echo off
chcp 65001 >nul 2>&1
title Агент Минспорт — Реальный режим
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo  [ОШИБКА] Агент не установлен.
    echo  Сначала запустите install.bat
    pause
    exit /b 1
)

echo.
echo  ====================================================
echo   Агент Минспорт — РЕАЛЬНЫЙ РЕЖИМ
echo   (подключение к ЕСЭД Дело и Госпочте)
echo  ====================================================
echo.
echo  Убедитесь, что:
echo   - Ollama запущена (ollama serve)
echo   - config.yaml заполнен (логин/пароль)
echo.
echo  Запуск...
echo.

.venv\Scripts\python main_agent.py

echo.
echo  ----------------------------------------------------
echo  PDF-отчёт сохранён в папке: %CD%\output\
echo  ----------------------------------------------------
echo.
pause

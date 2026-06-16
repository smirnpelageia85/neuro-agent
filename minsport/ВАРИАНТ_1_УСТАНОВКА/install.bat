@echo off
chcp 65001 >nul 2>&1
title Установка агента Минспорт
cd /d "%~dp0.."

echo.
echo  ====================================================
echo   Агент ежедневного дайджеста — Минспорт
echo   Вариант 1: Установка на компьютер
echo  ====================================================
echo.

:: Проверяем Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ОШИБКА] Python не установлен!
    echo.
    echo  Установите Python 3.11+ с сайта python.org
    echo  При установке отметьте "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo  [OK] Python найден:
python --version
echo.

:: Создаём виртуальную среду
if not exist ".venv" (
    echo  [1/3] Создание виртуальной среды...
    python -m venv .venv
    if errorlevel 1 (
        echo  [ОШИБКА] Не удалось создать виртуальную среду
        pause
        exit /b 1
    )
    echo  [OK] Виртуальная среда создана
) else (
    echo  [1/3] Виртуальная среда уже существует — пропускаем
)
echo.

:: Устанавливаем пакеты
echo  [2/3] Установка пакетов (3–5 минут, ~100 МБ)...
.venv\Scripts\pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo.
    echo  [ОШИБКА] Ошибка установки пакетов
    echo  Проверьте подключение к интернету и попробуйте снова.
    pause
    exit /b 1
)
echo  [OK] Пакеты установлены
echo.

:: Устанавливаем браузер Chromium для Playwright
echo  [3/3] Скачивание браузера Chromium (~180 МБ)...
.venv\Scripts\python -m playwright install chromium
if errorlevel 1 (
    echo.
    echo  [ОШИБКА] Не удалось скачать браузер
    echo  Проверьте подключение к интернету и попробуйте снова.
    pause
    exit /b 1
)
echo  [OK] Браузер установлен
echo.

if not exist "output" mkdir output

echo  ====================================================
echo   Установка завершена!
echo.
echo   Для теста запустите:  ВАРИАНТ_1_УСТАНОВКА\zapustit.bat
echo  ====================================================
echo.
pause

@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
title Сборка флешки — Агент Минспорт

echo.
echo  ====================================================
echo   Сборка портативного пакета для флешки
echo   Запускать ОДИН РАЗ на компьютере с интернетом
echo  ====================================================
echo.
echo  Что будет скачано (~500 МБ):
echo   - Портативный Python 3.11 (~50 МБ)
echo   - Python-пакеты (~150 МБ)
echo   - Браузер Chromium для Playwright (~300 МБ)
echo.
echo  Время: 5–15 минут (зависит от скорости интернета)
echo.
pause

:: Пути
set "SCRIPT_DIR=%~dp0"
set "FLASHKA=%SCRIPT_DIR%ФЛЕШКА"
set "PYTHON_DIR=%FLASHKA%\python"
set "BROWSERS_DIR=%FLASHKA%\browsers"
set "AGENT_DIR=%FLASHKA%\agent"
set "SOURCE_DIR=%SCRIPT_DIR%.."

set "PY_VER=3.11.9"
set "PY_ZIP=%TEMP%\minsport_python_embed.zip"
set "PY_URL=https://www.python.org/ftp/python/%PY_VER%/python-%PY_VER%-embed-amd64.zip"
set "GET_PIP=%TEMP%\minsport_get-pip.py"

:: Проверяем системный Python (нужен только для сборки)
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ОШИБКА] На этом компьютере не установлен Python.
    echo  Установите Python 3.11+ с python.org и повторите.
    pause
    exit /b 1
)
echo  [OK] Системный Python найден (нужен только для сборки)
echo.

:: Создаём структуру папок
echo  Создаём структуру папок...
if not exist "%PYTHON_DIR%" mkdir "%PYTHON_DIR%"
if not exist "%BROWSERS_DIR%" mkdir "%BROWSERS_DIR%"
if not exist "%AGENT_DIR%" mkdir "%AGENT_DIR%"
if not exist "%FLASHKA%\output" mkdir "%FLASHKA%\output"
if not exist "%FLASHKA%\profiles" mkdir "%FLASHKA%\profiles"
echo  [OK] Папки созданы
echo.

:: --- Шаг 1: Скачиваем портативный Python ---
echo  [1/5] Скачиваем портативный Python %PY_VER%...
powershell -Command "Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_ZIP%' -UseBasicParsing" 2>nul
if not exist "%PY_ZIP%" (
    echo  [ОШИБКА] Не удалось скачать Python. Проверьте интернет.
    pause
    exit /b 1
)

echo  Распаковываем Python...
powershell -Command "Expand-Archive -Path '%PY_ZIP%' -DestinationPath '%PYTHON_DIR%' -Force" 2>nul
if not exist "%PYTHON_DIR%\python.exe" (
    echo  [ОШИБКА] Не удалось распаковать Python.
    pause
    exit /b 1
)
echo  [OK] Портативный Python готов
echo.

:: --- Шаг 2: Включаем поддержку pip в портативном Python ---
echo  [2/5] Настройка портативного Python...
:: Находим и патчим _pth файл (раскомментируем import site)
for %%F in ("%PYTHON_DIR%\python3*._pth") do (
    powershell -Command "(Get-Content '%%F') -replace '#import site', 'import site' | Set-Content '%%F' -Encoding UTF8"
)

:: Скачиваем и устанавливаем pip
powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%GET_PIP%' -UseBasicParsing" 2>nul
if not exist "%GET_PIP%" (
    echo  [ОШИБКА] Не удалось скачать pip.
    pause
    exit /b 1
)
"%PYTHON_DIR%\python.exe" "%GET_PIP%" --quiet
if errorlevel 1 (
    echo  [ОШИБКА] Не удалось установить pip.
    pause
    exit /b 1
)
echo  [OK] pip установлен в портативный Python
echo.

:: --- Шаг 3: Устанавливаем пакеты ---
echo  [3/5] Устанавливаем Python-пакеты (~150 МБ, 3–5 минут)...
"%PYTHON_DIR%\Scripts\pip.exe" install -r "%SOURCE_DIR%\requirements.txt" --quiet --no-warn-script-location
if errorlevel 1 (
    echo  [ОШИБКА] Ошибка установки пакетов.
    pause
    exit /b 1
)
echo  [OK] Пакеты установлены
echo.

:: --- Шаг 4: Скачиваем браузер Chromium ---
echo  [4/5] Скачиваем браузер Chromium (~300 МБ, 5–10 минут)...
set "PLAYWRIGHT_BROWSERS_PATH=%BROWSERS_DIR%"
"%PYTHON_DIR%\python.exe" -m playwright install chromium
if errorlevel 1 (
    echo  [ОШИБКА] Не удалось скачать браузер.
    pause
    exit /b 1
)
echo  [OK] Браузер Chromium скачан
echo.

:: --- Шаг 5: Копируем файлы агента ---
echo  [5/5] Копируем файлы агента...
for %%F in ("%SOURCE_DIR%\*.py") do copy "%%F" "%AGENT_DIR%\" /Y >nul
:: config.yaml берётся из ФЛЕШКА\ (пользователь редактирует его там)
:: ЗАПУСТИТЬ.bat копирует его в agent\ перед каждым запуском
echo  [OK] Файлы агента скопированы
echo.

:: Итог
echo  ====================================================
echo   ФЛЕШКА СОБРАНА УСПЕШНО!
echo.
echo   Скопируйте содержимое папки:
echo   %FLASHKA%\
echo.
echo   На USB-накопитель (все файлы и папки).
echo   Затем на флешке запустите: ТЕСТ.bat
echo.

:: Показываем размер
echo   Размер папки:
for /f "tokens=3" %%A in ('dir "%FLASHKA%" /s /-c ^| find "File(s)"') do echo   %%A байт
echo  ====================================================
echo.
pause

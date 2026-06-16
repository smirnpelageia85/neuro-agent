@echo off
chcp 65001 >nul
title Автопротоколирование — Установка и запуск
color 0B

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║   УСТАНОВКА СИСТЕМЫ АВТОПРОТОКОЛИРОВАНИЯ                ║
echo  ║   Администрация Губернатора Камчатского края             ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

:: Проверить наличие Python
echo  [1/5] Проверяю Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ОШИБКА: Python не установлен!
    echo.
    echo  Скачайте Python 3.11 с сайта:
    echo  https://www.python.org/downloads/
    echo.
    echo  При установке обязательно поставьте галочку:
    echo  "Add Python to PATH"
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version') do echo        %%v — OK

:: Установить зависимости
echo  [2/5] Устанавливаю пакеты (первый раз занимает 2-3 минуты)...
python -m pip install -q -r requirements_test.txt
if errorlevel 1 (
    echo  ОШИБКА при установке пакетов! Проверьте интернет-соединение.
    pause
    exit /b 1
)
python -m pip install -q "bcrypt==4.0.1" >nul 2>&1
echo        Пакеты установлены.

:: Создать базу данных и пользователей
echo  [3/5] Создаю базу данных...
if not exist govprotocol.db (
    python scripts\create_admin.py
    echo        База данных и пользователи созданы.
) else (
    echo        База данных уже существует — пропускаю.
)

:: Создать папку для аудио
echo  [4/5] Создаю рабочие папки...
if not exist audio_data mkdir audio_data
echo        Готово.

:: Открыть порт и запустить
echo  [5/5] Открываю порт 8000 в брандмауэре...
netsh advfirewall firewall add rule name="АвтоПротокол-8000" dir=in action=allow protocol=TCP localport=8000 >nul 2>&1

:: Определить IP
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr /v "127.0.0.1"') do (
    set IP=%%a
    goto :show
)
:show
set IP=%IP: =%

echo.
echo  ════════════════════════════════════════════════════════════
echo  УСТАНОВКА ЗАВЕРШЕНА. Открывайте в браузере:
echo.
echo    На этом компьютере:  http://localhost:8000
echo    Для коллег в сети:   http://%IP%:8000
echo.
echo  ВХОД В СИСТЕМУ:
echo    Сотрудник протокола: vasylkova@kamgov.ru / Staff1234!
echo    Читатель:            salkova@kamgov.ru   / Reader1234!
echo    Администратор:       admin@kamgov.ru     / Admin1234!
echo.
echo  Не закрывайте это окно!
echo  ════════════════════════════════════════════════════════════
echo.

:: Открыть браузер через 2 секунды
start /b cmd /c "timeout /t 2 >nul && start http://localhost:8000"

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

pause

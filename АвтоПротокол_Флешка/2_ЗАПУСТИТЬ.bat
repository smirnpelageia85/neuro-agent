@echo off
chcp 65001 >nul
title Автопротоколирование мероприятий — Камчатский край
color 0A

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║   АВТОПРОТОКОЛИРОВАНИЕ МЕРОПРИЯТИЙ                      ║
echo  ║   Администрация Губернатора Камчатского края             ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

:: Проверить что установка была выполнена
if not exist venv (
    echo  ОШИБКА: Сначала запустите файл "1_ПЕРВЫЙ_ЗАПУСК.bat"
    pause
    exit /b 1
)

if not exist gov-protocol\govprotocol.db (
    echo  База данных не найдена. Запускаю создание...
    cd gov-protocol
    ..\venv\Scripts\python scripts\create_admin.py
    cd ..
)

:: Открыть порт в брандмауэре
netsh advfirewall firewall add rule name="АвтоПротокол-8000" dir=in action=allow protocol=TCP localport=8000 >nul 2>&1

:: Определить IP компьютера в сети
set IP=localhost
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr /v "127.0.0.1"') do (
    set RAWIP=%%a
    goto :gotip
)
:gotip
if defined RAWIP set IP=%RAWIP: =%

echo  Сервер запускается...
echo.
echo  ════════════════════════════════════════════════════════════
echo.
echo   Открывайте в браузере:
echo.
echo     На этом компьютере:   http://localhost:8000
echo     Для коллег в сети:    http://%IP%:8000
echo.
echo   Данные для входа:
echo     Сотрудник:  vasylkova@kamgov.ru  /  Staff1234!
echo     Читатель:   salkova@kamgov.ru    /  Reader1234!
echo     Админ:      admin@kamgov.ru      /  Admin1234!
echo.
echo   ! Не закрывайте это окно !
echo.
echo  ════════════════════════════════════════════════════════════
echo.

:: Открыть браузер через 2 секунды
start /b cmd /c "timeout /t 2 >nul && start http://localhost:8000"

:: Запустить сервер через venv на флешке
cd gov-protocol
..\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

pause

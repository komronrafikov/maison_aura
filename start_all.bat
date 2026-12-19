@echo off
chcp 65001 >nul
echo Запуск сайта MAISON AURA и Telegram-бота...
start "MAISON AURA - Website (Django)" cmd /k "cd /d %~dp0 && python manage.py runserver"
start "MAISON AURA - Telegram Bot" cmd /k "cd /d %~dp0 && python -m bot.run_bot"
echo.
echo Сайт: http://127.0.0.1:8000/
echo Админка: http://127.0.0.1:8000/admin/
echo Чтобы выключить все, закройте оба окна или запустите stop_all.bat

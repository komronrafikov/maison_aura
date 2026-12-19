@echo off
chcp 65001 >nul
echo Останавливаем сайт (manage.py runserver) и Telegram-бота (bot.run_bot)...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and ($_.CommandLine -match 'manage\.py\s+runserver' -or $_.CommandLine -match 'bot\.run_bot') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Write-Host ('Остановлен процесс PID ' + $_.ProcessId + ': ' + $_.CommandLine) }"
echo Готово. Сайт и бот выключены.
pause

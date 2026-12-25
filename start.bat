@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo .env fayli ochildi. BOT_TOKEN va OWNER_ID ni yozing, saqlang va oynani yoping.
  notepad ".env"
)
python -m pip install -r requirements.txt --quiet
python bot.py
pause

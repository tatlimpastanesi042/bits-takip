@echo off
cd /d C:\Users\Hp\claude-deneme
start /min pythonw adg_panel.py
timeout /t 2 >nul
start http://127.0.0.1:5000
exit

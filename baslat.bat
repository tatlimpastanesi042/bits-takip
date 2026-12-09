@echo off
cd /d C:\Users\Hp\claude-deneme
start /b pythonw adg_panel.py
ping 127.0.0.1 -n 2 >nul
start http://127.0.0.1:5000

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "c:\Users\Hp\claude-deneme"
WshShell.Run "pythonw adg_panel.py", 0, False
WScript.Sleep 1500
WshShell.Run "http://127.0.0.1:5000"

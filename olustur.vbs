Set ws = CreateObject("WScript.Shell")
desktop = ws.SpecialFolders("Desktop")
set sc = ws.CreateShortcut(desktop & "\ADG Muhasebe.lnk")
sc.TargetPath = "cmd.exe"
sc.Arguments = "/c cd /d c:\Users\Hp\claude-deneme && start /b pythonw adg_panel.py && timeout /t 2 /nobreak >nul && start http://127.0.0.1:5000"
sc.IconLocation = "shell32.dll, 22"
sc.Save

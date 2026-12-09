Set ws = CreateObject("WScript.Shell")
desktop = ws.SpecialFolders("Desktop")
set sc = ws.CreateShortcut(desktop & "\ADG Muhasebe.lnk")
sc.TargetPath = "wscript.exe"
sc.Arguments = Chr(34) & "c:\Users\Hp\claude-deneme\baslat.vbs" & Chr(34)
sc.IconLocation = "shell32.dll, 22"
sc.Save

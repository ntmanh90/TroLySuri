' Khoi dong Suri o che do nen (khong hien cua so dong lenh).
' Dung pythonw.exe nhung trong goi. Server se tu mo trinh duyet.
Option Explicit
Dim sh, fso, base, pyw, script
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = base & "\python\pythonw.exe"
script = base & "\run_server.py"
sh.CurrentDirectory = base
' 0 = an cua so, False = khong cho chay xong
sh.Run """" & pyw & """ """ & script & """", 0, False

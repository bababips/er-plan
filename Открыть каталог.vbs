' Opens the catalogue over a local server: YouTube embeds refuse to play from file://.
' The ?v= stamp is the launch time: without it the browser may serve yesterday's page from cache.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
stamp = Year(Now) & Month(Now) & Day(Now) & Hour(Now) & Minute(Now) & Second(Now)
sh.CurrentDirectory = base
sh.Run "cmd /c start """" http://localhost:8731/index.html?v=" & stamp, 0, False
sh.Run "python -m http.server 8731", 0, False

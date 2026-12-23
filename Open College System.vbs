' Double-click: starts the server with no black window and opens the site.
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.Run "cmd /c venv\Scripts\python.exe manage.py runserver 127.0.0.1:8020 --noreload > server.log 2>&1", 0, False
url = "http://127.0.0.1:8020/login/"
For i = 1 To 40
  WScript.Sleep 1000
  On Error Resume Next
  Set h = CreateObject("MSXML2.ServerXMLHTTP")
  h.Open "GET", url, False
  h.Send
  ok = (Err.Number = 0)
  If ok Then ok = (h.Status = 200)
  Err.Clear
  On Error GoTo 0
  If ok Then Exit For
Next
If ok Then
  sh.Run url
Else
  MsgBox "Server did not start. Send server.log to your helper.", 48, "Open College System"
End If

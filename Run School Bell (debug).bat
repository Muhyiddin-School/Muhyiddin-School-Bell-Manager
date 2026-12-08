@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0Program_Files\Python313\python.exe" (
  "%~dp0Program_Files\Python313\python.exe" "%~dp0SchoolBell.py"
  goto end
)
if exist "C:\ZKBioTime\Python37\python.exe" (
  "C:\ZKBioTime\Python37\python.exe" "%~dp0SchoolBell.py"
  goto end
)
py -3 "%~dp0SchoolBell.py"
:end
pause
endlocal

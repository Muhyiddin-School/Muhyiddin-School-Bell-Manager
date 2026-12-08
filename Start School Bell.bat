@echo off
setlocal
cd /d "%~dp0"
set "APP=%~dp0SchoolBell.py"
set "PY=%~dp0Program_Files\Python313\pythonw.exe"
if exist "%PY%" goto run
if exist "C:\ZKBioTime\Python37\pythonw.exe" (
  set "PY=C:\ZKBioTime\Python37\pythonw.exe"
  goto run
)
set "INSTALLER=%~dp0Program_Files\python-3.13.17-amd64.exe"
if exist "%INSTALLER%" (
  echo Setting up the included private Python runtime. This may take a minute.
  start /wait "Python setup" "%INSTALLER%" /passive /norestart "TargetDir=%~dp0Program_Files\Python313" InstallAllUsers=0 Include_pip=0 Include_tcltk=1 Include_launcher=0 Include_test=0 PrependPath=0 Shortcuts=0
)
if exist "%PY%" goto run
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import tkinter" >nul 2>nul
  if not errorlevel 1 (
    start "" pyw -3 "%APP%"
    goto end
  )
)
echo Could not install or find a Python runtime with Tkinter.
echo Run the included installer from Program_Files and then start this app again.
pause
goto end
:run
start "" "%PY%" "%APP%"
:end
endlocal

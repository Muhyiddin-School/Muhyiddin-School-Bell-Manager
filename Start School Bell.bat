@echo off
setlocal
set "PORTABLE=%~dp0Portable\SchoolBell\SchoolBell.exe"
if exist "%PORTABLE%" (
  start "" "%PORTABLE%"
  goto end
)
set "APP=%~dp0SchoolBell.py"
set "PY=%~dp0Program_Files\Python313\pythonw.exe"
if exist "%PY%" goto run
where pyw >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import tkinter" >nul 2>nul
  if not errorlevel 1 (
    start "" pyw -3 "%APP%"
    goto end
  )
)
echo Python with Tkinter was not found.
echo Download and run the portable release, or install Python with Tkinter.
pause
goto end
:run
start "" "%PY%" "%APP%"
:end
endlocal

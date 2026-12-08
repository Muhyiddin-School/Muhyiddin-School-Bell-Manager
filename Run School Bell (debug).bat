@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0Program_Files\Python313\python.exe" (
  "%~dp0Program_Files\Python313\python.exe" "%~dp0SchoolBell.py"
  goto end
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0SchoolBell.py"
  goto end
)
echo Python with Tkinter was not found. Use the portable release or install Python.
:end
pause
endlocal

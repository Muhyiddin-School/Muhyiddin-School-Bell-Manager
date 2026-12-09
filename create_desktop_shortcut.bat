@echo off
setlocal

set "SCHOOL_BELL_TARGET=%~dp0Start School Bell.bat"
set "SCHOOL_BELL_WORKDIR=%~dp0"
set "SCHOOL_BELL_ICON=%~dp0Program_Files\imgs\Muhyiddin_Bell_Icon.ico"

if not exist "%SCHOOL_BELL_TARGET%" (
  echo Could not find Start School Bell.bat.
  pause
  exit /b 1
)
if not exist "%SCHOOL_BELL_ICON%" (
  echo Could not find the application icon:
  echo %SCHOOL_BELL_ICON%
  pause
  exit /b 1
)

powershell.exe -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $shell=New-Object -ComObject WScript.Shell; $desktop=$shell.SpecialFolders('Desktop'); $shortcut=$shell.CreateShortcut((Join-Path $desktop 'Bell Manager.lnk')); $shortcut.TargetPath=$env:SCHOOL_BELL_TARGET; $shortcut.WorkingDirectory=$env:SCHOOL_BELL_WORKDIR; $shortcut.IconLocation=([string]$env:SCHOOL_BELL_ICON + ',0'); $shortcut.Description='Muhyiddin School Bell Manager'; $shortcut.Save()"
if errorlevel 1 (
  echo Failed to create the desktop shortcut.
  pause
  exit /b 1
)
echo Desktop shortcut created: Bell Manager
endlocal

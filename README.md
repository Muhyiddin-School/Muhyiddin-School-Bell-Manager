# Muhyiddin School Bell Manager

Portable Windows desktop app. Run `Start School Bell.bat` or `SchoolBell.exe`; no separate Python or FFmpeg installation is needed.

Keep all runtime files (`.dll`, `.pyd`, `.zip`, `tcl`, `tcl8`, and `tk`) beside `SchoolBell.exe`. Keep `Bell_Settings`, `Bells_Audios`, `Music_And_Songs`, and `Program_Files` beside it too. The app updates settings in `Bell_Settings` and reads the school logo, icon, and Windows media helper from `Program_Files`.

Run `create_desktop_shortcut.bat` to add a **Bell Manager** shortcut to the Windows desktop.

Audio uses Windows media support without FFmpeg. WAV, MP3, WMA, AAC/M4A, and supported MP4 audio use built-in Windows codecs. OGG may need the Windows Web Media extension; Windows N/KN editions may need the Media Feature Pack. Songs stream from disk rather than being fully decoded into RAM.

To distribute the app, zip the contents of this project folder without the `.git` directory and attach the ZIP to a GitHub Release.

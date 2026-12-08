# Muhyiddin School Bell Manager

A resizable Windows desktop school bell app. The portable release runs without a separate Python installation; the source launcher requires Python with Tkinter.

## Features

- White interface using the school color `#952929`, school logo and app icon, plus a large clock and date.
- Loads and saves the existing bell schedule and disabled weekdays.
- Scheduled bell times can be added and removed. Default manual bell audio files and the two Gaumee Salaam songs are protected from deletion.
- Dynamic, scrollable song and manual bell lists. Added audio files are copied into their respective folders.
- Plays songs and bells through Windows media support; songs have pause/resume, remaining-time, and progress controls.
- On disabled weekdays, scheduled bells stay silent while manual bell controls remain available.

## Portable release

Run `Portable/SchoolBell/SchoolBell.exe` or its `Start School Bell.bat`. Keep the included `Bell_Settings`, `Bells_Audios`, `Music_And_Songs`, and `Program_Files` folders beside the executable. The `Portable/` directory is ignored by Git; publish it as a GitHub Release asset if you want users to download the ready-to-run app.

Playback uses Windows codecs without FFmpeg. WAV, MP3, WMA, AAC/M4A, and supported MP4 audio are handled by Windows media components. OGG needs the Windows Web Media extension. Windows N/KN editions may need the Media Feature Pack. Songs stream from their files rather than being fully decoded into RAM.

## Source launch

`Start School Bell.bat` first looks for the portable executable, then tries a local Python runtime or the Windows Python launcher. The debug launcher keeps a console visible for diagnostics.

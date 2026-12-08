# Muhyiddin School Bell Manager — Python desktop app

A resizable Windows desktop app built with Python and Tkinter. `Start School Bell.bat` launches it and can install the included Python runtime with Tkinter if no compatible local Python is found.

## Features
- Uses the supplied logo and icon, white UI, school color `#952929`, large clock and adjacent date.
- Reads and saves the existing bell schedule and disabled weekdays.
- Every scheduled bell time can be added or removed. The two built-in manual bell audio files are protected from deletion.
- The two original Gaumee Salaam songs are protected from deletion or replacement.
- Song and bell audio lists are taller, scrollable, and built from their folders. Added files are copied into the corresponding folders.
- Every song is preloaded into memory when the app starts. One shared progress bar tracks the active song.
- Rounded controls, later filename wrapping, and smaller delete buttons.

Keep the app open and the computer awake for scheduled bells. FFmpeg is bundled for media decoding; license and build details are in `Program_Files/FFmpeg`.

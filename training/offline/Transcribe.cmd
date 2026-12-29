@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" goto usage
:next
echo Transcribing "%~nx1"
"%~dp0python\python.exe" -I -u "%~dp0offline.py" "%~f1" --threads 2 --beam 1
if errorlevel 1 goto fail
shift
if not "%~1"=="" goto next
echo Done. Output is beside each recording.
pause
exit /b 0
:usage
echo Drag your audio files onto Transcribe.cmd.
pause
exit /b 1
:fail
echo Check the file format and write permissions. For other codecs add ffmpeg.exe next to offline.py.
pause
exit /b 1

@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" goto usage

if exist "%~dp0.venv\Scripts\python.exe" goto venv
py -3 -V >nul 2>&1
if not errorlevel 1 goto launcher
python -V >nul 2>&1
if not errorlevel 1 goto python
echo Python 3 was not found. Install Python for Windows and follow the README setup steps.
goto fail

:usage
echo Drag one or more sheet images onto rhythm_to_mp3.bat in File Explorer.
goto fail

:venv
"%~dp0.venv\Scripts\python.exe" "%~dp0rhythm_to_mp3.py" --click --sticking --drop %*
goto done

:launcher
py -3 "%~dp0rhythm_to_mp3.py" --click --sticking --drop %*
goto done

:python
python "%~dp0rhythm_to_mp3.py" --click --sticking --drop %*

:done
if errorlevel 1 goto fail
pause
exit /b 0

:fail
pause
exit /b 1

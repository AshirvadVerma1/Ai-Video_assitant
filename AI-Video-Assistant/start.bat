@echo off
setlocal EnableExtensions EnableDelayedExpansion
title AI Video Assistant
cd /d "%~dp0"

echo.
echo   AI Video Assistant  -  powered by Gemini
echo   ----------------------------------------
echo.

rem ---- 1. Python 3.10 or newer ------------------------------------------
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo   ERROR: Python 3.10 or newer was not found.
    echo   Install it from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH" in the installer.
    echo.
    pause
    exit /b 1
)

rem ---- 2. Virtual environment --------------------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo   [1/4] Creating virtual environment ...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo   ERROR: could not create the virtual environment.
        pause
        exit /b 1
    )
)
set "VPY=%~dp0.venv\Scripts\python.exe"

rem ---- 3. Packages (only reinstalled when requirements.txt changes) ------
fc /b "requirements.txt" ".venv\requirements.installed" >nul 2>nul
if errorlevel 1 (
    echo   [2/4] Installing packages - the first run takes a few minutes ...
    "%VPY%" -m pip install --upgrade pip -q
    "%VPY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo   ERROR: package installation failed. Check your internet connection.
        pause
        exit /b 1
    )
    copy /y "requirements.txt" ".venv\requirements.installed" >nul
) else (
    echo   [2/4] Packages already installed.
)

echo   [3/4] Checking for yt-dlp updates ...
"%VPY%" -m pip install -U "yt-dlp[default]" -q >nul 2>nul

rem ---- 4. Gemini API key --------------------------------------------------
set "HAVEKEY="
if defined GEMINI_API_KEY set "HAVEKEY=1"
if defined GOOGLE_API_KEY set "HAVEKEY=1"
if exist ".env" (
    findstr /b /r /c:"GEMINI_API_KEY=[^ ]" ".env" >nul 2>nul && set "HAVEKEY=1"
)
if not defined HAVEKEY (
    echo.
    echo   No Gemini API key found. Get a free one here:
    echo     https://aistudio.google.com/apikey
    echo.
    set "GKEY="
    set /p "GKEY=  Paste your key and press Enter (or press Enter to skip and add it in the app): "
    if defined GKEY (
        echo.>>".env"
        echo GEMINI_API_KEY=!GKEY!>>".env"
        echo   Key saved to .env
    )
)

rem ---- Skip Streamlit's first-run e-mail prompt ---------------------------
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
    if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
    > "%USERPROFILE%\.streamlit\credentials.toml" (
        echo [general]
        echo email = ""
    )
)

rem ---- 5. Launch -----------------------------------------------------------
echo.
echo   [4/4] Starting the app. Your browser will open in a moment.
echo   Close this window to stop it.
echo.
"%VPY%" -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo   The app stopped with an error - see the message above.
    pause
)
endlocal

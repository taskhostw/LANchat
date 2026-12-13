@echo off
title LAN Chat
color 0a
cls

:: Find a Python interpreter (the "py" launcher first, then "python")
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [HATA] Python bulunamadi!
    echo Python'u https://www.python.org adresinden indirin ve kurarken "Add to PATH" secin.
    pause
    exit /b 1
)

%PY% -m lanchat
if %errorlevel% neq 0 (
    echo.
    echo [HATA] Program bir hata ile kapandi.
    pause
)

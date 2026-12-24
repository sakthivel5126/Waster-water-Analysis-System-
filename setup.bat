@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo =================================================================
echo  Wastewater Quality Analysis System - Windows Setup
echo =================================================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH. Install Python 3.10+ first.
    exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not on PATH. Install Node.js 18+ first.
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/5] Creating Python virtual environment...
    python -m venv ".venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        exit /b 1
    )
) else (
    echo [1/5] Existing virtual environment found.
)

set "PY_EXE=%~dp0.venv\Scripts\python.exe"

echo [2/5] Installing pinned Python dependencies...
"%PY_EXE%" -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip.
    exit /b 1
)
"%PY_EXE%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
    echo [ERROR] Failed to install Python dependencies.
    exit /b 1
)

echo [3/5] Running Exploratory Data Analysis...
"%PY_EXE%" -m ml.eda
if errorlevel 1 (
    echo [ERROR] EDA script failed.
    exit /b 1
)

echo [4/5] Training Random Forest model and generating artifacts...
"%PY_EXE%" -m ml.train
if errorlevel 1 (
    echo [ERROR] Model training failed.
    exit /b 1
)

echo [5/5] Installing frontend npm dependencies...
pushd "%~dp0frontend"
if exist "package-lock.json" (
    call npm ci
) else (
    call npm install
)
if errorlevel 1 (
    echo [ERROR] Failed to install frontend dependencies.
    popd
    exit /b 1
)
popd

echo.
echo Setup completed successfully! Run start.bat to launch the application.
exit /b 0

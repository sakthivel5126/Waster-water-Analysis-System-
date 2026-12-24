@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo =================================================================
echo  Wastewater Quality Analysis System - Starting Services
echo =================================================================

if exist "%~dp0.venv\Scripts\python.exe" (
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [ERROR] Python not found. Run setup.bat first.
        exit /b 1
    )
    set "PY_EXE=python"
)

if not exist "%~dp0frontend\node_modules" (
    echo [ERROR] frontend\node_modules not found. Run setup.bat first.
    exit /b 1
)

if not exist "%~dp0ml\artifacts\model_pipeline.joblib" (
    echo [INFO] Model artifacts missing. Running EDA and training...
    "%PY_EXE%" -m ml.eda
    if errorlevel 1 (
        echo [ERROR] EDA generation failed.
        exit /b 1
    )
    "%PY_EXE%" -m ml.train
    if errorlevel 1 (
        echo [ERROR] Model training failed.
        exit /b 1
    )
)

echo Starting FastAPI backend on http://127.0.0.1:8000 ...
start "AquaSense Backend (FastAPI)" /D "%~dp0" cmd /k ""%PY_EXE%" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Starting React frontend on http://localhost:5173 ...
start "AquaSense Frontend (Vite)" /D "%~dp0frontend" cmd /k "npm run dev"

echo.
echo Both services are launching:
echo   Frontend : http://localhost:5173
echo   Backend  : http://127.0.0.1:8000
echo   API Docs : http://127.0.0.1:8000/docs
echo.
exit /b 0

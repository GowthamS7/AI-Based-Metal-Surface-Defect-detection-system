@echo off
setlocal
title MetalGuard AI — QC Inspection Server

set "ROOT=%~dp0"
set "PYTHON_EXE=%ROOT%backend\.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python virtual environment not found at:
    echo         "%PYTHON_EXE%"
    pause
    exit /b 1
)

if not exist "%ROOT%frontend\dist\index.html" (
    echo [WARN] Built React UI not found at frontend\dist. Checking Node.js to build...
    if exist "D:\Program Files\nodejs\npm.cmd" (
        set "PATH=D:\Program Files\nodejs;%PATH%"
        pushd "%ROOT%frontend"
        call npm run build
        popd
    )
)

echo ============================================================================
echo   MetalGuard AI — Metal, Rust, PCB & Crack Inspection System
echo   React UI + FastAPI Microservices: http://127.0.0.1:8000
echo   API Docs (Swagger):               http://127.0.0.1:8000/docs
echo ============================================================================
echo.
echo Starting server (loading pretrained Hugging Face models on first boot)...
echo Press Ctrl+C to stop the server.
echo.

:: Open browser automatically in background once server is ready
start "" /b cmd /c "ping -n 7 127.0.0.1 >nul & start http://127.0.0.1:8000"

"%PYTHON_EXE%" -m uvicorn app.main:app --app-dir "%ROOT%backend" --host 127.0.0.1 --port 8000

if errorlevel 1 (
    echo.
    echo [ERROR] Server exited with an error.
    pause
)
endlocal

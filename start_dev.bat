@echo off
setlocal
title MetalGuard AI — Dev Mode Launcher

set "ROOT=%~dp0"
set "PYTHON_EXE=%ROOT%backend\.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python virtual environment not found at "%PYTHON_EXE%"
    pause
    exit /b 1
)

echo Launching FastAPI backend (reload) on http://127.0.0.1:8000 ...
start "MetalGuard FastAPI" cmd /k "cd /d "%ROOT%" && "%PYTHON_EXE%" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload"

echo Launching React Vite dev server on http://localhost:5173 ...
start "MetalGuard React UI" cmd /k "set PATH=D:\Program Files\nodejs;%PATH% && cd /d "%ROOT%frontend" && npm run dev"

timeout /t 5 /nobreak >nul
start http://localhost:5173

echo Both servers launched in separate windows.
endlocal

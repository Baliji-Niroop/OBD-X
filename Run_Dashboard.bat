@echo off
setlocal
cd /d "%~dp0"
title OBD-X

if exist "%~dp0.venv\Scripts\python.exe" (
    set "API_PYTHON=%~dp0.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python was not found on PATH and the project virtual environment is missing.
        echo Follow the Python setup steps in README.md, then try again.
        pause
        exit /b 1
    )
    set "API_PYTHON=python"
)

"%API_PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('uvicorn', 'fastapi', 'obd_predictive')) else 1)" >nul 2>nul
if errorlevel 1 (
    echo The OBD-X backend cannot be imported with "%API_PYTHON%".
    echo Run: .venv\Scripts\python.exe -m pip install -e ".[dev]"
    pause
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 goto :no_node

rem Keep this outside a ( ) block: cmd expands %NPM_STATUS% when it reads the
rem whole block, so the result of npm would be checked before npm has run.
if exist "%~dp0frontend\node_modules\vite" goto :deps_ready
echo Installing dashboard dependencies...
pushd "%~dp0frontend"
call npm.cmd ci
set "NPM_STATUS=%errorlevel%"
popd
if not "%NPM_STATUS%"=="0" (
    echo Installing the dashboard dependencies failed.
    pause
    exit /b 1
)
:deps_ready

set "NEEDS_BUILD=0"
if not exist "%~dp0frontend\dist\index.html" set "NEEDS_BUILD=1"
if "%NEEDS_BUILD%"=="0" (
    powershell -NoProfile -Command "$built = (Get-Item '%~dp0frontend\dist\index.html').LastWriteTime; $newer = Get-ChildItem '%~dp0frontend\src', '%~dp0frontend\index.html', '%~dp0frontend\package.json' -Recurse -File | Where-Object { $_.LastWriteTime -gt $built } | Select-Object -First 1; if ($newer) { exit 1 } else { exit 0 }" >nul 2>nul
    if errorlevel 1 set "NEEDS_BUILD=1"
)
if "%NEEDS_BUILD%"=="0" (
    echo Dashboard build is up to date.
    goto :serve
)

echo Building the dashboard...
pushd "%~dp0frontend"
call npm.cmd run build >nul
set "BUILD_STATUS=%errorlevel%"
popd
if not "%BUILD_STATUS%"=="0" (
    if not exist "%~dp0frontend\dist\index.html" (
        echo Building the dashboard failed and no earlier build exists.
        pause
        exit /b 1
    )
    echo Building the dashboard failed. Using the previous build.
)
goto :serve

:no_node
if not exist "%~dp0frontend\dist\index.html" (
    echo The dashboard has not been built and Node.js was not found on PATH.
    echo Install Node.js, then run this file again.
    pause
    exit /b 1
)
echo Node.js was not found. Using the existing dashboard build.

:serve
netstat -ano | findstr /r /c:"127.0.0.1:8000 .*LISTENING" >nul
if not errorlevel 1 (
    echo Port 8000 is already in use. Close the other OBD-X window and try again.
    pause
    exit /b 1
)

start "OBD-X" /D "%~dp0" "%API_PYTHON%" -m uvicorn obd_predictive.server.api:app --host 127.0.0.1 --port 8000

powershell -NoProfile -Command "for ($i = 0; $i -lt 80; $i++) { try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/health' -TimeoutSec 1 | Out-Null; exit 0 } catch { Start-Sleep -Milliseconds 250 } }; exit 1" >nul 2>nul
start "" "http://127.0.0.1:8000"
endlocal

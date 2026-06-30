@echo off
echo ============================================
echo  FSC Scanner v1.0.6 - Build (Windows)
echo ============================================

set IMAGE_NAME=fsc-scanner
set IMAGE_TAG=1.0.6

echo [1/3] Checking Node.js...
where node >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Node.js not found. Skipping frontend build.
    echo           Make sure backend\static\ contains pre-built frontend files.
    goto :docker_build
)

echo [2/3] Building Vue3 frontend...
cd /d %~dp0..\..\frontend
call npm install --registry https://registry.npmmirror.com
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] npm install failed & exit /b 1 )
call npm run build
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] npm build failed & exit /b 1 )
cd /d %~dp0..\..
echo     Frontend built to backend\static\

:docker_build
echo [3/3] Building Docker image: %IMAGE_NAME%:%IMAGE_TAG%
docker build -t %IMAGE_NAME%:%IMAGE_TAG% -t %IMAGE_NAME%:latest .
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Docker build failed!
    exit /b 1
)

echo.
echo ============================================
echo  Build complete!
echo  Image: %IMAGE_NAME%:%IMAGE_TAG%
echo  Run:   scripts\win\run.bat
echo ============================================

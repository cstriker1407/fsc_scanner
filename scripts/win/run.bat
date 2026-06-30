@echo off
echo ============================================
echo  FSC Scanner - Start Container (Windows)
echo ============================================

set IMAGE_NAME=fsc-scanner
set IMAGE_TAG=1.0.6
set CONTAINER_NAME=fsc-scanner
set PORT=8080
set DATA_DIR=%CD%\data

if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"

docker stop %CONTAINER_NAME% 2>nul
docker rm %CONTAINER_NAME% 2>nul

echo Starting FSC Scanner...
docker run -d ^
  --name %CONTAINER_NAME% ^
  -p %PORT%:%PORT% ^
  -v "%DATA_DIR%:/data" ^
  --restart unless-stopped ^
  %IMAGE_NAME%:%IMAGE_TAG%

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to start container!
    exit /b 1
)

echo.
echo ============================================
echo  FSC Scanner is running!
echo  Open: http://localhost:%PORT%
echo ============================================
echo.
echo Useful commands:
echo   View logs:  docker logs -f %CONTAINER_NAME%
echo   Stop:       docker stop %CONTAINER_NAME%
echo   Restart:    docker restart %CONTAINER_NAME%

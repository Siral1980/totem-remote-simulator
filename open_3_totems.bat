@echo off
setlocal
cd /d "%~dp0"

set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%LocalAppData%\Google\Chrome\Application\chrome.exe"

if not exist "%CHROME%" (
    echo ERRORE: Google Chrome non trovato!
    pause
    exit /b 1
)

echo ===============================================
echo   Avvio 3 finestre Totem con profili isolati
echo ===============================================
echo.
echo Seleziona cosa aprire nelle 3 finestre:
echo   [1] SD  Tenant (https://sd-smartsafety.eni.com/^<tenant^>/)
echo   [2] ST  Tenant (https://st-smartsafety.eni.com/^<tenant^>/)
echo   [3] PR  Tenant (https://smartsafety.eni.com/^<tenant^>/)
echo   [4] PR  Keycloak Admin per impersonation (https://smartsafety.eni.com/admin)
echo   [5] SD  Keycloak Admin per impersonation (https://sd-smartsafety.eni.com/admin)
echo.
set /p ENV_CHOICE="Scelta [1-5, default 4]: "
if "%ENV_CHOICE%"=="" set "ENV_CHOICE=4"

if "%ENV_CHOICE%"=="4" (
    set "TARGET_URL=https://smartsafety.eni.com/admin"
    goto :LAUNCH
)
if "%ENV_CHOICE%"=="5" (
    set "TARGET_URL=https://sd-smartsafety.eni.com/admin"
    goto :LAUNCH
)

if "%ENV_CHOICE%"=="1" set "BASE_URL=https://sd-smartsafety.eni.com"
if "%ENV_CHOICE%"=="2" set "BASE_URL=https://st-smartsafety.eni.com"
if "%ENV_CHOICE%"=="3" set "BASE_URL=https://smartsafety.eni.com"

set /p TENANT="Tenant (es. cova.eni.com, brind.eni.com, ferrera.eni.com) [default cova.eni.com]: "
if "%TENANT%"=="" set "TENANT=cova.eni.com"
set "TARGET_URL=%BASE_URL%/%TENANT%/"

:LAUNCH
set "PROFILES_ROOT=%LocalAppData%\TotemSimProfiles"

echo.
echo Apro 3 finestre Chrome isolate su: %TARGET_URL%
echo (Impersona un Totem alla volta: appena ciascuno apre la dashboard Totem
echo  comparira come #1, #2, #3 su http://localhost:8090/)
echo.

start "" "%CHROME%" --user-data-dir="%PROFILES_ROOT%\totem1" --no-first-run --window-position=0,0 --window-size=630,900 "%TARGET_URL%"
timeout /t 2 /nobreak >nul
start "" "%CHROME%" --user-data-dir="%PROFILES_ROOT%\totem2" --no-first-run --window-position=635,0 --window-size=630,900 "%TARGET_URL%"
timeout /t 2 /nobreak >nul
start "" "%CHROME%" --user-data-dir="%PROFILES_ROOT%\totem3" --no-first-run --window-position=1270,0 --window-size=630,900 "%TARGET_URL%"

echo Finestre aperte! Console simulatore: http://localhost:8090/
endlocal

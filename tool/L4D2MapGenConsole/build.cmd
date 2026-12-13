@echo off
rem ============================================================
rem build.cmd - build L4D2MapGenConsole (requires .NET 8 SDK)
rem ASCII-only launcher; Chinese text lives in README.md.
rem ============================================================
cd /d "%~dp0"
dotnet build -c Release
if errorlevel 1 (
  echo.
  echo BUILD FAILED. See README.md for SDK install steps.
  pause
  exit /b 1
)
echo.
echo BUILD OK. Binary: bin\Release\net8.0-windows\L4D2MapGenConsole.exe
pause

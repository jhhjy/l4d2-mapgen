@echo off
rem ============================================================
rem build_net48.cmd - build L4D2MapGenConsole.exe with the in-box
rem csc.exe (.NET Framework 4.8, C# 5). No dotnet SDK required.
rem
rem Prereq: C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe
rem         (.NET Framework 4.8 ships this compiler, no extra install)
rem Sources: Program.cs MainForm.cs BuildLauncher.cs Catalog.cs
rem          (same directory as this script, listed explicitly)
rem Output:  bin\net48\L4D2MapGenConsole.exe
rem Log:     D:\L4D2_Work\_r517\csc_build.log (header + full csc output)
rem ASCII-only launcher; Chinese docs live in README.md.
rem ============================================================
cd /d "%~dp0"
if not exist bin\net48 mkdir bin\net48
if not exist D:\L4D2_Work\_r517 mkdir D:\L4D2_Work\_r517

set "CSC=C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" (
  echo CSC NOT FOUND: %CSC%
  exit /b 1
)

set "LOG=D:\L4D2_Work\_r517\csc_build.log"
rem Write log header (compiler path / time / full command) first,
rem then append the full csc output.
echo === L4D2MapGenConsole net48 (in-box csc) build log === > "%LOG%"
echo. >> "%LOG%"
echo [compiler] %CSC% >> "%LOG%"
echo [time] %DATE% %TIME% >> "%LOG%"
echo [command] "%CSC%" /target:winexe /platform:x64 /optimize /langversion:5 /out:bin\net48\L4D2MapGenConsole.exe /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Program.cs MainForm.cs BuildLauncher.cs Catalog.cs >> "%LOG%"
echo. >> "%LOG%"

rem /target:winexe = no console window; /platform:x64; /optimize;
rem /langversion:5 = lock to C# 5 (this route uses nothing newer);
rem references are net48 built-in assemblies only, no SDK packages.
rem No /nologo so the compiler version banner lands in the log.
"%CSC%" /target:winexe /platform:x64 /optimize /langversion:5 /out:bin\net48\L4D2MapGenConsole.exe /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Program.cs MainForm.cs BuildLauncher.cs Catalog.cs >> "%LOG%" 2>&1

if errorlevel 1 (
  echo BUILD FAILED. See %LOG%
  exit /b 1
)
echo BUILD OK. Binary: bin\net48\L4D2MapGenConsole.exe
echo Full log: %LOG%

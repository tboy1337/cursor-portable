@echo off
rem Purpose: open cmd, pwsh, or bash with the stick on this process PATH only.
setlocal EnableExtensions
cd /d "%~dp0"
set "PATH=%~dp0python;%~dp0python\Scripts;%~dp0git\cmd;%~dp0pwsh;%PATH%"
set "POWERSHELL_TELEMETRY_OPTOUT=1"
set "POWERSHELL_UPDATECHECK=Off"
if /I "%~1"=="pwsh" goto :pwsh
if /I "%~1"=="bash" goto :bash
if /I "%~1"=="cmd" goto :prompt
if "%~1"=="" goto :prompt
echo Usage: CursorPortable-Shell.cmd cmd, pwsh, or bash
exit /b 2

:pwsh
if not exist "%~dp0pwsh\pwsh.exe" goto :missingpwsh
"%~dp0pwsh\pwsh.exe" -NoLogo
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%

:missingpwsh
echo Portable PowerShell was not found.
exit /b 1

:bash
if exist "%~dp0git\bin\bash.exe" goto :bashbin
if exist "%~dp0git\usr\bin\bash.exe" goto :bashusr
echo Portable bash was not found.
exit /b 1

:bashbin
"%~dp0git\bin\bash.exe" --login -i
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%

:bashusr
"%~dp0git\usr\bin\bash.exe" --login -i
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%

:prompt
cmd.exe /k
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%

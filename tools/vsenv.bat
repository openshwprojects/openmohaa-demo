@echo off
rem Shared setup for build_engine.bat / build_tools.bat (call, do not run).
rem   call vsenv.bat x64|x86
rem Sets KIT (kit root), OMSRC (OpenMoHAA source tree) and the MSVC
rem environment of the newest Visual Studio with the C++ workload, which also
rem puts its bundled CMake and Ninja on PATH (a VS developer prompt, i.e. a
rem preset VSINSTALLDIR, is used as it is).

for %%i in ("%~dp0..") do set "KIT=%%~fi"

if defined OPENMOHAA_SRC (
  set "OMSRC=%OPENMOHAA_SRC%"
) else if exist "%KIT%\openmohaa\code\" (
  set "OMSRC=%KIT%\openmohaa"
) else (
  for %%i in ("%KIT%\..") do set "OMSRC=%%~fi"
)
if not exist "%OMSRC%\code\qcommon\" (
  echo OpenMoHAA sources not found in "%OMSRC%" - run: git submodule update --init
  exit /b 1
)

if defined VSINSTALLDIR goto :have_vs
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" (
  echo vswhere.exe not found - install Visual Studio 2022 or newer with the C++ workload
  exit /b 1
)
rem prefer the newest install that also has the bundled CMake + Ninja
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 Microsoft.VisualStudio.Component.VC.CMake.Project -property installationPath`) do set "VSINSTALLDIR=%%i\"
if not defined VSINSTALLDIR for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSINSTALLDIR=%%i\"
if not defined VSINSTALLDIR (
  echo no Visual Studio with the C++ workload found
  exit /b 1
)
:have_vs
if /i "%~1"=="x86" (set "VCVARS=vcvars32.bat") else (set "VCVARS=vcvars64.bat")
call "%VSINSTALLDIR%VC\Auxiliary\Build\%VCVARS%" >nul || exit /b 1

where cmake >nul 2>nul || (echo cmake not found on PATH & exit /b 1)
where ninja >nul 2>nul || (echo ninja not found on PATH & exit /b 1)
echo using %VSINSTALLDIR% [%~1], engine source %OMSRC%
exit /b 0

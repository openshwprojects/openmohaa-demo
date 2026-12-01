@echo off
rem Builds the unmodified OpenMoHAA engine (x64, MSVC + Ninja).
rem Source: the openmohaa\ submodule (see vsenv.bat for overrides).
rem Output: build\engine\install
setlocal
call "%~dp0vsenv.bat" x64 || exit /b 1

set "BUILD=%KIT%\build\engine"
set "WFB=%KIT%\deps\winflexbison"
if not exist "%WFB%\win_bison.exe" (
  echo win_bison.exe not found - run: python tools\fetch_deps.py
  exit /b 1
)

cmake -S "%OMSRC%" -B "%BUILD%" -G Ninja ^
  -DCMAKE_BUILD_TYPE=RelWithDebInfo ^
  -DCMAKE_INSTALL_PREFIX="%BUILD%\install" ^
  -DFLEX_EXECUTABLE="%WFB%\win_flex.exe" ^
  -DBISON_EXECUTABLE="%WFB%\win_bison.exe" ^
  -DUSE_HTTP=OFF || exit /b 1

cmake --build "%BUILD%" || exit /b 1
cmake --install "%BUILD%" || exit /b 1
echo ENGINE BUILD OK

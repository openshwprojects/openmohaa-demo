@echo off
rem One-shot local build: downloads the free inputs, builds the engine and the
rem map tools from the openmohaa submodule, generates the data set and
rem assembles build\game (plus build\FreeBase-dev-win64.zip).
setlocal
cd /d "%~dp0"
if not exist "openmohaa\code\" git submodule update --init || exit /b 1
python -m pip install --disable-pip-version-check -q -r requirements.txt || exit /b 1
python tools\fetch_deps.py || exit /b 1
call tools\build_engine.bat || exit /b 1
call tools\build_tools.bat || exit /b 1
python build.py --zip FreeBase-dev-win64.zip %* || exit /b 1
echo.
echo Done: build\game\play_freebase.bat

@echo off
rem Builds ommap.exe and md5_2_skX.exe from the engine sources into tools\bin.
rem 32-bit on purpose: the q3map-era ommap code stores pointers in ints.
setlocal
call "%~dp0vsenv.bat" x86 || exit /b 1
cmake -S "%~dp0." -B "%~dp0build" -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo ^
  -DOPENMOHAA_SRC="%OMSRC%" ^
  -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="%~dp0bin" || exit /b 1
cmake --build "%~dp0build" || exit /b 1
echo TOOLS BUILD OK

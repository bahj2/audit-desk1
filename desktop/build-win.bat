@echo off
echo ================================================
echo   VoxiDub.AI Desktop - Build Script (Windows)
echo ================================================
echo.

:: Step 1: Check requirements
echo [1/6] Checking requirements...
where node >nul 2>&1 || (echo ERROR: Node.js not found! Install from https://nodejs.org && exit /b 1)
where python >nul 2>&1 || (echo ERROR: Python not found! Install from https://python.org && exit /b 1)
where yarn >nul 2>&1 || (echo ERROR: Yarn not found! Run: npm install -g yarn && exit /b 1)
echo OK

:: Step 2: Install desktop dependencies
echo [2/6] Installing desktop dependencies...
cd /d "%~dp0"
call yarn install
if errorlevel 1 (echo ERROR: Failed to install desktop dependencies && exit /b 1)

:: Step 3: Build React frontend
echo [3/6] Building React frontend...
cd /d "%~dp0\..\frontend"
set REACT_APP_BACKEND_URL=http://localhost:8001
call yarn install
call yarn build
if errorlevel 1 (echo ERROR: Failed to build frontend && exit /b 1)

:: Step 4: Copy build to desktop
echo [4/6] Copying frontend build...
xcopy /E /I /Y "%~dp0\..\frontend\build" "%~dp0\build"

:: Step 5: Copy backend (exclude list must exist BEFORE xcopy uses it)
echo [5/7] Copying backend...
echo venv> "%~dp0\exclude.txt"
echo __pycache__>> "%~dp0\exclude.txt"
echo tests>> "%~dp0\exclude.txt"
echo .env>> "%~dp0\exclude.txt"
xcopy /E /I /Y "%~dp0\..\backend" "%~dp0\backend" /EXCLUDE:%~dp0\exclude.txt

:: Step 6: PROTECT CODE - compile backend .py to .pyc bytecode and remove sources
:: Clients installing the .exe will only find compiled .pyc files, not readable
:: Python source. (Note: bytecode is tied to the Python minor version - bundle
:: the SAME Python version you build with.)
echo [6/7] Compiling backend to bytecode (hides source code)...
python -OO -m compileall -b -q "%~dp0\backend"
if errorlevel 1 (echo ERROR: Bytecode compile failed && exit /b 1)
for /r "%~dp0\backend" %%f in (*.py) do del "%%f"
echo Backend source removed - only .pyc bytecode ships to clients.

:: Step 7: Build .exe
echo [7/7] Building Windows .exe...
cd /d "%~dp0"
call yarn dist-win
if errorlevel 1 (echo ERROR: Failed to build .exe && exit /b 1)

echo.
echo ================================================
echo   BUILD COMPLETE!
echo   .exe file is in: desktop\dist\
echo ================================================
pause

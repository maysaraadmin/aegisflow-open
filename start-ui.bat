@echo off
REM AegisFlow UI Setup Script for Windows

echo 🚀 Setting up AegisFlow UI...
echo.

REM Check if Node.js is installed
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js is not installed. Please install Node.js 16+ first.
    echo Visit: https://nodejs.org/
    pause
    exit /b 1
)

REM Show Node.js version
for /f "tokens=2 delims=" %%v in ('node --version') do set NODE_VERSION=%%v
echo ✅ Node.js version: %NODE_VERSION%

REM Navigate to UI directory
cd ui

REM Install dependencies
echo 📦 Installing UI dependencies...
npm install

if %errorlevel% equ 0 (
    echo ✅ UI dependencies installed successfully!
) else (
    echo ❌ Failed to install UI dependencies
    pause
    exit /b 1
)

echo.
echo 🎨 AegisFlow UI is ready to start!
echo.
echo To start the development server:
echo   cd ui && npm run dev
echo.
echo The UI will be available at: http://localhost:3000
echo.
echo Make sure the backend is running first:
echo   python src/simple_main.py
echo.
echo Then access:
echo   🌐 Web UI: http://localhost:3000
echo   🔌 API: http://localhost:8000
echo   📚 API Docs: http://localhost:8000/docs
echo.
pause

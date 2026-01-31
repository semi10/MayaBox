@echo off
echo ======================================================================
echo   Zephyr RAG Virtual Environment Setup
echo ======================================================================
echo.

REM Check if virtual environment already exists
if exist venv (
    echo Virtual environment already exists.
    choice /C YN /M "Do you want to recreate it"
    if errorlevel 2 goto :install_deps
    echo Removing existing virtual environment...
    rmdir /s /q venv
)

echo Creating virtual environment...
py -m venv venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment.
    echo Make sure Python 3.8+ is installed.
    pause
    exit /b 1
)

:install_deps
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo Error: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo   Setup Complete!
echo ======================================================================
echo.
echo Virtual environment created at: %cd%\venv
echo.
echo To use the RAG system:
echo   1. Run: index_zephyr_docs.bat (to index the PDF)
echo   2. Run: npm install (to install MCP server dependencies)
echo   3. Configure Claude Code (see SETUP.md)
echo.
echo The batch files will automatically activate the virtual environment.
echo.
pause

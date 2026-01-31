@echo off
setlocal

REM Check if virtual environment exists
if not exist "%~dp0venv\Scripts\activate.bat" (
    echo Error: Virtual environment not found.
    echo Please run setup_venv.bat first to create the virtual environment.
    pause
    exit /b 1
)

REM Activate virtual environment
call "%~dp0venv\Scripts\activate.bat"

REM Run the script
python "%~dp0index_zephyr_docs.py" %*

endlocal

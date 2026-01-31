@echo off
REM Zephyr MCP Server Launcher for Windows
REM Activates virtual environment and runs the Python MCP server

set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the MCP server
python zephyr_mcp_server.py

@echo off
REM Start ChromaDB server for Zephyr documentation RAG

cd /d "%~dp0"

echo Starting ChromaDB server...
echo Database path: ./zephyr_vectordb
echo Server will be available at: http://localhost:8000
echo.
echo Press Ctrl+C to stop the server.
echo.

call venv\Scripts\activate.bat
chroma run --path ./zephyr_vectordb --port 8000

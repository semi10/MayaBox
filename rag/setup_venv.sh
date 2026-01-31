#!/bin/bash

echo "======================================================================"
echo "  Zephyr RAG Virtual Environment Setup"
echo "======================================================================"
echo

# Check if virtual environment already exists
if [ -d "venv" ]; then
    echo "Virtual environment already exists."
    read -p "Do you want to recreate it? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Skipping virtual environment creation."
    else
        echo "Removing existing virtual environment..."
        rm -rf venv
    fi
fi

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv

    if [ $? -ne 0 ]; then
        echo "Error: Failed to create virtual environment."
        echo "Make sure Python 3.8+ is installed."
        exit 1
    fi
fi

echo
echo "Activating virtual environment..."
source venv/bin/activate

echo
echo "Installing dependencies..."
python -m pip install --upgrade pip
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo
    echo "Error: Failed to install dependencies."
    exit 1
fi

echo
echo "======================================================================"
echo "  Setup Complete!"
echo "======================================================================"
echo
echo "Virtual environment created at: $(pwd)/venv"
echo
echo "To use the RAG system:"
echo "  1. Activate venv: source venv/bin/activate"
echo "  2. Run: python index_zephyr_docs.py (to index the PDF)"
echo "  3. Run: npm install (to install MCP server dependencies)"
echo "  4. Configure Claude Code (see SETUP.md)"
echo
echo "To activate the virtual environment in the future:"
echo "  source venv/bin/activate"
echo

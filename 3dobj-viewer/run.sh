#!/bin/bash
# Quick start script for 3D Object Viewer

set -e

echo "==================================="
echo "3D Object Viewer - Quick Start"
echo "==================================="
echo ""

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv is not installed!"
    echo "Install it with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "✓ uv found"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    uv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source .venv/bin/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo ""
echo "Installing dependencies..."
uv pip install -e .
echo "✓ Dependencies installed"

# Start the server
echo ""
echo "==================================="
echo "Starting server..."
echo "==================================="
echo ""
echo "🚀 Open your browser to: http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python -m viewer.main

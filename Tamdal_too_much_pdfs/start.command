#!/bin/bash

# Get the directory where this script is located
cd "$(dirname "$0")"

echo "=== Starting Tamdal Workbook Extractor ==="

# 1. Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ ERROR: Python 3 is not installed."
    echo "👉 Please download it from: https://www.python.org/downloads/"
    echo "Press any key to close..."
    read -n 1
    exit 1
fi

# 2. Check for Poppler (Required for reading PDFs)
if ! command -v pdftoppm &> /dev/null; then
    echo "❌ ERROR: Poppler is not installed."
    echo "This is required to read PDF files."
    echo ""
    echo "👉 To install on Mac:"
    echo "1. Install Homebrew (if not installed): https://brew.sh"
    echo "2. Open Terminal and type: brew install poppler"
    echo ""
    echo "Press any key to close..."
    read -n 1
    exit 1
fi

# 3. Setup Virtual Environment (Auto-fix logic)
if [ ! -d ".venv" ]; then
    echo "⚙️  First time setup: Creating environment..."
    python3 -m venv .venv
fi

# 4. Activate Environment
source .venv/bin/activate

# 5. Install/Update Libraries
if [ -f "requirements.txt" ]; then
    echo "📦 Checking libraries..."
    pip install -q -r requirements.txt
fi

# 6. Run App
echo "🚀 Launching App..."
python3 main.py

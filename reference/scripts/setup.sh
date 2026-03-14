#!/bin/bash
# Setup script for scrapling-web-research skill
# Creates an isolated venv with all dependencies

set -e

VENV_DIR="/tmp/scrapling-research-env"

if [ -d "$VENV_DIR" ] && [ -f "$VENV_DIR/bin/activate" ]; then
    # Check if scrapling is already installed
    if "$VENV_DIR/bin/python3" -c "import scrapling" 2>/dev/null; then
        echo "Scrapling research environment already set up at $VENV_DIR"
        exit 0
    fi
fi

echo "Creating virtual environment at $VENV_DIR..."
python3 -m venv "$VENV_DIR"

echo "Installing scrapling with all dependencies..."
source "$VENV_DIR/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet "scrapling[all]"

echo "Installing browser dependencies for StealthyFetcher..."
scrapling install 2>/dev/null || echo "Note: Browser install may need manual 'playwright install chromium'"

echo ""
echo "Setup complete. Activate with:"
echo "  source $VENV_DIR/bin/activate"

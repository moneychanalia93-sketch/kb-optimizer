#!/bin/bash
# Setup script for KB Optimizer

echo "Setting up KB Optimizer..."
echo ""

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements-dev.txt

echo ""
echo "Setup complete!"
echo ""
echo "To run the demo:"
echo "  source venv/bin/activate"
echo "  python demo.py"
echo ""
echo "To run the full pipeline (requires API data):"
echo "  python src/main.py --tag python --limit 50"
echo ""
echo "To run tests:"
echo "  python -m pytest tests/ -v"

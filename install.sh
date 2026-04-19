#!/bin/bash
# Aider Wizard — Linux/Mac Installer

echo "=== Aider Wizard Installer ==="

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python3 not found. Install it first."
    exit 1
fi
echo "Python: $(python3 --version)"

# Install deps
echo "Installing dependencies..."
pip3 install aider-chat flask python-dotenv requests --quiet

# Verify aider
if command -v aider &>/dev/null; then
    echo "Aider: $(aider --version)"
else
    echo "WARNING: aider not in PATH"
fi

# .gitignore
cat > .gitignore << 'EOF'
.env
*.json
!requirements.txt
__pycache__/
EOF

echo ""
echo "=== Done ==="
echo "Run: python3 app.py"
echo "Open: http://localhost:5001"

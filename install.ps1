# Aider Wizard — Windows Installer
# Run: powershell -ExecutionPolicy Bypass -File install.ps1

Write-Host "`n=== Aider Wizard Installer ===" -ForegroundColor Cyan

# Check Python
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "ERROR: Python not found. Install from https://python.org" -ForegroundColor Red
    exit 1
}
Write-Host "Python: $($python.Source)" -ForegroundColor Green

# Check pip
$pip = Get-Command pip -ErrorAction SilentlyContinue
if (-not $pip) {
    Write-Host "ERROR: pip not found. Run: python -m ensurepip" -ForegroundColor Red
    exit 1
}

# Install dependencies
Write-Host "`nInstalling dependencies..." -ForegroundColor Yellow
pip install aider-chat flask python-dotenv requests --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: pip install failed" -ForegroundColor Red
    exit 1
}

# Verify aider
$aider = Get-Command aider -ErrorAction SilentlyContinue
if ($aider) {
    $ver = & aider --version 2>&1
    Write-Host "Aider installed: $ver" -ForegroundColor Green
} else {
    Write-Host "WARNING: aider not in PATH. Try: pip install aider-chat" -ForegroundColor Yellow
}

# Create .gitignore
$gitignore = @"
.env
*.json
!requirements.txt
__pycache__/
"@
Set-Content -Path ".gitignore" -Value $gitignore

Write-Host "`n=== Installation Complete ===" -ForegroundColor Green
Write-Host "Run: python app.py" -ForegroundColor Cyan
Write-Host "Open: http://localhost:5001`n" -ForegroundColor Cyan

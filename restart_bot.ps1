# DeadNet Bot Restarter
Write-Host "🔄 Restarting DeadNet Bot..." -ForegroundColor Cyan

# Kill any existing python processes running run.py
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*run.py*" } | Stop-Process -Force

# Clear the lock file if it exists
if (Test-Path "bot.lock") {
    Remove-Item "bot.lock" -Force
    Write-Host "✅ Cleared bot.lock" -ForegroundColor Gray
}

# Start the bot
Write-Host "🚀 Starting bot (Press Ctrl+C to stop)..." -ForegroundColor Green
python run.py

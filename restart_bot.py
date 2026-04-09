"""
DeadNet Bot Restarter — kills old bot process and starts fresh.
Run with: python restart_bot.py
"""

import os
import subprocess
import time
import sys

print("🔄 Restarting DeadNet Bot...")

# Get our own PID so we don't kill ourselves
my_pid = os.getpid()

# Kill other python processes (Windows)
if os.name == "nt":
    # Find and kill other python processes, skip our own PID
    result = subprocess.run(
        ["wmic", "process", "where", "name='python.exe'", "get", "processid"],
        capture_output=True, text=True, shell=True
    )
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if line.isdigit() and int(line) != my_pid:
            try:
                os.kill(int(line), 9)
                print(f"   ✅ Killed process {line}")
            except Exception:
                pass
else:
    os.system(f"pkill -f 'python run.py'")

time.sleep(2)

# Clear lock file
if os.path.exists("bot.lock"):
    os.remove("bot.lock")
    print("   ✅ Cleared bot.lock")

# Start the bot
print("🚀 Starting bot (Press Ctrl+C to stop)...")
print("=" * 50)

try:
    subprocess.run([sys.executable, "run.py"])
except KeyboardInterrupt:
    print("\n🛑 Bot stopped.")

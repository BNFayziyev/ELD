@echo off
echo Starting ELD Backend API...
start cmd /k "python api.py"

echo Starting ELD Frontend Dashboard...
cd dashboard
start cmd /k "npm run dev"

echo Both services started!

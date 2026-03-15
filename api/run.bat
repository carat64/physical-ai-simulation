@echo off
REM Start the Physical AI Simulation Inventory API server
REM API docs available at: http://localhost:8420/docs

echo Starting Inventory API server...
echo API docs: http://localhost:8420/docs
echo Press Ctrl+C to stop

python "%~dp0server.py" %*

@echo off
REM Run the Physical AI Simulation USD generators
REM Usage: run.bat [part_number]  (no arg = generate all)

set USDROOT=%~dp0..
call "%USDROOT%\scripts\set_usd_env.bat"

if "%1"=="" (
    python "%~dp0scripts\generate_all.py"
) else (
    python "%~dp0scripts\generate_all.py" --part %1
)

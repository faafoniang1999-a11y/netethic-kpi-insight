@echo off
set PYTHONPATH=C:\Users\T14\OneDrive - Axone Data\netethic-kpi-insight
cd /d "C:\Users\T14\OneDrive - Axone Data\netethic-kpi-insight"
python scripts\main.py >> logs\task_scheduler.log 2>&1
start "" python scripts\api_export.py

# Setup and Installation Guide

## Prerequisites
- Windows 11
- Conda installed (Anaconda or Miniconda)
- OpenWeatherMap API key

## Environment Setup
```powershell
conda create -n atmosetl_env python=3.11 -y
conda activate atmosetl_env
pip install -r requirements.txt
copy .env.example .env
```

## Configure Environment Variables
Edit `.env` and set:
- `OPENWEATHER_API_KEY`
- `CITY_TARGETS` (format: `City,Country;City,Country`)
- optional thresholds and path settings

## Run Commands
```powershell
python -m pytest -q
python scripts/run_etl.py
python scripts/run_reports.py
python scripts/run_monitor.py
python scripts/run_scheduler.py
```

## Expected Artifacts
- Database file: `database/atmosetl.db`
- Logs: `logs/app.log`, `logs/error.log`
- Reports: `reports/*.csv`, `reports/summary_*.txt`

# Deployment and Operations Guide

## Local Production-like Run
```powershell
conda activate atmosetl_env
python scripts/run_scheduler.py
```

## Process Management Recommendation
- Run scheduler in a dedicated terminal or as a Windows Task Scheduler job.
- Redirect stdout/stderr to log files if running as background process.

## Backup Strategy
- Backup `database/atmosetl.db` daily.
- Keep `logs/` and `reports/` artifacts for audit windows.

## Maintenance Tasks
- Rotate and archive old reports monthly.
- Review failed runs from `pipeline_runs`.
- Monitor `error.log` for recurring API issues.

## Security Notes
- Never commit `.env`.
- Keep API keys only in environment variables.
- Use least-privilege file permissions for local secrets.

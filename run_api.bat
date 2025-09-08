@echo off
echo Starting Tender Scraper API...
python -m uvicorn main:app --reload
pause

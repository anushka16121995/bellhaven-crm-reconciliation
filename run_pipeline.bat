@echo off

echo Starting Bellhaven reconciliation pipeline...

call .venv\Scripts\activate

python -m src.scraper

if errorlevel 1 (
    echo Scraper failed.
    exit /b 1
)

python -m src.pipeline

if errorlevel 1 (
    echo Pipeline failed.
    exit /b 1
)

echo Bellhaven reconciliation completed successfully.
pause
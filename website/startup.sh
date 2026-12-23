#!/bin/bash
# HourGlass startup script - installs deps and launches
pip install -r requirements.txt
playwright install chromium
python -X utf8 app.py

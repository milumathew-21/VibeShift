@echo off
title VibeShift Backend (FastAPI :8000)
cd /d C:\Users\HP\Desktop\VibeShift
echo ========================================================
echo  VibeShift Backend Server (FastAPI + Uvicorn)
echo  Running on: http://127.0.0.1:8000
echo ========================================================
backend\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
pause

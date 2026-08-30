# HospitalCare AI — Patient Priority System

A rule-based hospital patient triage and priority queue system built with Flask.

## What it does
Register patients with vitals (age, heart rate, temperature, blood pressure, SpO2)
and symptoms. The app calculates a priority score and sorts patients into a live
queue (Critical / High / Moderate / Low), so the most urgent cases surface first.

## Run locally
```
pip install -r requirements.txt
python run.py
```
Then open http://127.0.0.1:5000

## Deploy (Render, free tier)
1. Push this folder to a GitHub repo.
2. On Render: New > Web Service > connect the repo.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn wsgi:app`
5. Plan: Free

## Tech stack
Flask, SQLite, vanilla JS/CSS — no external API keys required.

#!/bin/bash
# Reads article text from Wayback copies. Resumable (body_state IS NULL).
cd /opt/services/hk-news/app
export DATABASE_URL="host=127.0.0.1 dbname=hknews user=mattb"
exec ./venv/bin/python fetch.py run --workers 16

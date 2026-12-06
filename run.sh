#!/bin/bash
# launched by launchd (KeepAlive). Listens on 127.0.0.1:$PORT.
cd /opt/services/hk-news/app
export DATABASE_URL="host=127.0.0.1 dbname=hknews user=mattb"
exec ./venv/bin/python app.py

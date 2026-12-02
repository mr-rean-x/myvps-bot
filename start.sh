#!/bin/bash
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
nohup python3 main.py > bot.log 2>&1 &
echo "Bot start hoise. Log dekhte: tail -f bot.log"

#!/bin/bash
# Myvps Bot — one-command installer
# Usage (Termux / VPS terminal, ekta command):
#   bash <(curl -sSL https://raw.githubusercontent.com/mr-rean-x/myvps-bot/main/install.sh)
# Bot token ar User ID caibe, tarpor requirements install kore bot auto run korbe.

set -e
REPO="mr-rean-x/myvps-bot"
BOT_DIR="$HOME/myvps-bot"

echo "=== Myvps Bot Installer ==="

# --- tools ---
for cmd in python3 pip3 curl; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "$cmd nai, install kortesi..."
    apt update && apt install -y python3 python3-pip curl
    break
  fi
done

# --- download bot files ---
mkdir -p "$BOT_DIR"
cd "$BOT_DIR"
for f in main.py requirements.txt start.sh; do
  echo "Downloading $f..."
  curl -fsSL -o "$f" "https://raw.githubusercontent.com/$REPO/main/$f"
done
chmod +x start.sh

# --- prompts (terminal theke porbe, stdin theke na) ---
read -p "Bot token dao: " BOT_TOKEN < /dev/tty
read -p "User ID dao: " OWNER_ID < /dev/tty
read -p "Root password dao (Password button er jonno, skip korte Enter dao): " ROOT_PASSWORD < /dev/tty
read -p "SSH host dao (skip korte Enter dao): " SSH_HOST < /dev/tty
read -p "SSH port dao (skip korte Enter dao): " SSH_PORT < /dev/tty

# SSH host clean koro (pura "ssh root@IP" dhalale sudhu IP nibo)
SSH_HOST="${SSH_HOST#ssh }"
SSH_HOST="${SSH_HOST#root@}"
SSH_HOST="${SSH_HOST%% *}"

if [ -z "$BOT_TOKEN" ]; then echo "Bot token dao nai — bondho."; exit 1; fi
if [ -z "$OWNER_ID" ]; then echo "User ID dao nai — bondho."; exit 1; fi

# --- .env ---
cat > .env <<EOF
BOT_TOKEN=$BOT_TOKEN
OWNER_IDS=$OWNER_ID
ROOT_PASSWORD=$ROOT_PASSWORD
SSH_HOST=$SSH_HOST
SSH_PORT=$SSH_PORT
EOF
chmod 600 .env

# --- requirements (purano pip e --break-system-packages thake na; Debian package conflict hole --ignore-installed) ---
echo "Requirements install kortesi..."
if pip3 install --help 2>/dev/null | grep -q "break-system-packages"; then
  PIP_FLAGS="--break-system-packages"
else
  PIP_FLAGS=""
fi
pip3 install $PIP_FLAGS -r requirements.txt || pip3 install $PIP_FLAGS --ignore-installed -r requirements.txt

# --- start bot (purano instance thakle age bondho kore) ---
pkill -f "python3 -u main.py" 2>/dev/null || true
sleep 1
nohup python3 -u main.py > bot.log 2>&1 &
sleep 3

# --- verify ---
if pgrep -f "python3 -u main.py" >/dev/null; then
  echo ""
  echo "Bot running! Telegram e /start dao."
  echo "Log: tail -f $BOT_DIR/bot.log"
else
  echo ""
  echo "Bot start hoi nai. Log:"
  tail -20 bot.log
  exit 1
fi

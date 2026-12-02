# Myvps Bot

Telegram diye VPS control korar bot — Start, Stop, Restart, Stats, Password, SSH, SSHX, Tunnel, AI Health, Reinstall, Delete, Refresh.

## Ek command e install (Termux / VPS terminal)

```bash
bash <(curl -sSL https://raw.githubusercontent.com/mr-rean-x/myvps-bot/main/install.sh)
```

Command dhalar por:
1. Bot token caibe — token dhalo.
2. User ID caibe — nijer Telegram ID dhalo (sudhu oi ID bot use korte parbe).
3. Root password, SSH host, SSH port caibe — skip korte chaile Enter dao.
4. Done — requirements nije install kore bot auto run hoye jabe. Telegram e `/start` dao.

## Haate install

```bash
pip3 install --break-system-packages -r requirements.txt
cp .env.example .env   # token + ID bosao
nohup python3 -u main.py > bot.log 2>&1 &
```

## .env

| Key | Ki |
|---|---|
| `BOT_TOKEN` | BotFather theke bot token |
| `OWNER_IDS` | Telegram user ID (comma diye ekadhik) |
| `ROOT_PASSWORD` | VPS root password (Password button er jonno, optional) |
| `SSH_HOST` / `SSH_PORT` | SSH button er jonno (optional) |
| `GEMINI_API_KEY` | AI Health er jonno (optional) |

**Token / password kokhono chat e ba public repo te dio na — shudhu .env e rakho.**

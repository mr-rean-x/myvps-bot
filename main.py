import json
import urllib.request
import urllib.error
"""
Myvps Local Telegram Bot - VPS er vitorei chole, 24/7 control
Discord bot er moto: /start dile menu asbe

Buttons: Start, Stop, Restart, Stats, Password, SSH, SSHX,
import json
import urllib.request
import urllib.error
Tunnel, AI Health, Reinstall, Delete, Refresh

Token chat e kokhono likho na - .env file e BOT_TOKEN hisabe dao.
OWNER_IDS comma diye dao - sudhu oi 2 jon e use korte parbe.
"""

import os
import re
import time
import shutil
import subprocess
from dotenv import load_dotenv
import psutil
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
_raw_ids = os.getenv("OWNER_IDS", "") or os.getenv("OWNER_ID", "")
ALLOWED_IDS = set()
for _part in str(_raw_ids).replace(";", ",").split(","):
    _part = _part.strip()
    if _part.isdigit():
        ALLOWED_IDS.add(int(_part))

VPS_NAME = "Myvps"
VPS_OS = "Ubuntu 24.04"
VPS_LOCATION = "Stockholm, Sweden"
SSH_HOST = os.getenv("SSH_HOST", "")
SSH_PORT = os.getenv("SSH_PORT", "")
SSH_USER = "root"
ROOT_PASSWORD = os.getenv("ROOT_PASSWORD", "")

LINK_FILE = "/tmp/sshx_link.txt"


def is_owner(update: Update) -> bool:
    if not ALLOWED_IDS:
        return True
    return update.effective_user and update.effective_user.id in ALLOWED_IDS


def run_local(cmd: str, timeout: int = 20) -> str:
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        return out if out else (err if err else "(koi output nahi)")
    except Exception as e:
        return f"❌ Error: {e}"


def main_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("▶️ Start", callback_data="start"),
            InlineKeyboardButton("⏸️ Stop", callback_data="stop"),
            InlineKeyboardButton("🔁 Restart", callback_data="restart"),
            InlineKeyboardButton("📊 Stats", callback_data="stats"),
        ],
        [
            InlineKeyboardButton("🔑 Password", callback_data="password"),
            InlineKeyboardButton("💻 SSH", callback_data="ssh"),
            InlineKeyboardButton("🌐 SSHX", callback_data="sshx"),
            InlineKeyboardButton("🔗 Tunnel", callback_data="tunnel"),
        ],
        [
            InlineKeyboardButton("🟢 AI Health", callback_data="aihealth"),
            InlineKeyboardButton("🔄 Reinstall", callback_data="reinstall"),
            InlineKeyboardButton("🗑️ Delete", callback_data="delete"),
            InlineKeyboardButton("🔄 Refresh", callback_data="refresh"),
        ],
    ])


def vps_card() -> str:
    return (
        "🖥️ <b>Myvps - 24/7 Control</b>\n\n"
        f"<b>OS:</b> {VPS_OS}\n"
        f"<b>Location:</b> {VPS_LOCATION}\n"
        f"<b>Status:</b> 🟢 Running\n\n"
        f"<code>ssh {SSH_USER}@{SSH_HOST} -p {SSH_PORT}</code>\n\n"
        "Bot VPS er vitorei cholche, tai VPS on thakle bot 24/7 cholbe.\n"
        "VPS bondho hole bot o bondho hobe - tokhon Altare panel theke Start korte hobe."
    )


def stats_text() -> str:
    cpu = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    uptime_sec = int(time.time() - psutil.boot_time())
    h, rem = divmod(uptime_sec, 3600)
    m, s = divmod(rem, 60)

    def fmt_gb(n):
        return f"{n / (1024**3):.1f} GB"

    return (
        "📊 <b>VPS Stats - Myvps</b>\n\n"
        f"<b>CPU:</b> {cpu}% ({cpu_count} vCPU)\n"
        f"<b>RAM:</b> {fmt_gb(mem.used)} / {fmt_gb(mem.total)} ({mem.percent}%)\n"
        f"<b>Disk / :</b> {fmt_gb(disk.used)} / {fmt_gb(disk.total)} ({disk.percent}%)\n"
        f"<b>Uptime:</b> {h}h {m}m {s}s\n"
    )


def get_sshx_link() -> str:
    try:
        if os.path.exists(LINK_FILE):
            with open(LINK_FILE) as f:
                old = f.read().strip()
            if old.startswith("https://sshx.io/s/"):
                return old
    except Exception:
        pass
    if not shutil.which("sshx"):
        return (
            "❌ <b>sshx install kora nai</b>\n\n"
            "VPS e ei command dao:\n"
            "<code>curl -sSf https://sshx.io/get | sh</code>\n\n"
            "Tarpor abar SSHX button dabao."
        )
    try:
        subprocess.Popen(
            ["bash", "-c", "nohup sshx > /tmp/sshx.log 2>&1 &"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        time.sleep(9)
        log = ""
        try:
            with open("/tmp/sshx.log") as f:
                log = f.read()
        except Exception:
            pass
        m = re.search(r"https://sshx\.io/s/[A-Za-z0-9#_\-\.]+", log)
        if m:
            link = m.group(0)
            try:
                with open(LINK_FILE, "w") as f:
                    f.write(link)
            except Exception:
                pass
            return link
        return "❌ SSHX link mileni.\n\n<pre>" + log[:1500] + "</pre>\n\nVPS e nije <code>sshx</code> likhe dekho."
    except Exception as e:
        return f"❌ SSHX error: {e}"


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update):
        await update.message.reply_text("❌ Ye bot sirf owner ke liye hai.")
        return
    await update.message.reply_text(vps_card(), parse_mode="HTML", reply_markup=main_keyboard())


import re
def format_health_metrics(out):
    uptime = "n/a"
    load = "n/a"
    ram = "n/a"
    swap = "n/a"
    disk = "n/a"
    top = "n/a"
    m = re.search(r"up\s+(.+?),\s*\d+\s+user,\s*load average:\s*([0-9.]+)", out)
    if m:
        uptime = m.group(1).strip()
        load = m.group(2)
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0] == "Mem:":
            ram = f"{int(parts[2]) / 1024:.1f} GB / {int(parts[1]) / 1024:.1f} GB"
        if len(parts) >= 3 and parts[0] == "Swap:":
            swap = f"{int(parts[2]) / 1024:.1f} GB used"
        if len(parts) >= 5 and parts[-1] == "/":
            disk = parts[2] + " / " + parts[1] + " (" + parts[4] + ")"
    rows = out.splitlines()
    for i, line in enumerate(rows):
        if line.startswith("USER"):
            if i + 1 < len(rows):
                row = rows[i + 1].split(None, 10)
                if len(row) >= 11:
                    top = row[10][:28]
            break
    lines = [
        "\u23f1\ufe0f Uptime : " + uptime,
        "\U0001f4c8 Load   : " + load,
        "\U0001f9e0 RAM    : " + ram,
        "\U0001f504 Swap   : " + swap,
        "\U0001f4be Disk   : " + disk,
        "\U0001f51d Top    : " + top,
    ]
    return chr(10).join(lines)


def gemini_health(health):
    key = os.getenv("GEMINI_API_KEY", "")
    if not key: return None, "GEMINI_API_KEY .env e nai"
    try:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent?key=" + key
        body = json.dumps({"contents": [{"parts": [{"text": "Reply ONLY in Hinglish written in Roman Latin script using only A to Z letters for Hindi words. Never use Devanagari script. Never use Hindi letters. Never use Bengali script. Write Hindi words with English letters only, for example: Server load bahut zyada hai, disk lagbhag full hai, RAM thik hai. Use emojis. Keep a neat aligned layout with short lines, one metric per line, clear labels and values. Analyse this VPS health data briefly, flag problems, and suggest 2 to 3 actions. Do not use the hash character, asterisk character or apostrophe character anywhere in the reply, and do not use Markdown formatting. Do not repeat the raw health data. Data: " + health}]}]}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            t = json.loads(r.read().decode())["candidates"][0]["content"]["parts"][0]["text"]
        t = "".join(c for c in t if not (0x0900 <= ord(c) <= 0x097F))
        return t.replace("#", "").replace("*", "").replace(chr(39), ""), None
    except urllib.error.HTTPError as e:
        return None, "HTTP " + str(e.code) + ": " + e.read().decode()[:500]
    except Exception as e:
        return None, str(e)[:500]

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_owner(update):
        await query.edit_message_text("❌ Ye bot sirf owner ke liye hai.")
        return
    data = query.data

    if data == "refresh":
        await query.edit_message_text(vps_card(), parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "stats":
        await query.edit_message_text("⏳ Stats nichhi...", parse_mode="HTML")
        await query.edit_message_text(stats_text(), parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "ssh":
        text = (
            "💻 <b>SSH Info - Myvps</b>\n\n"
            f"<code>ssh {SSH_USER}@{SSH_HOST} -p {SSH_PORT}</code>\n\n"
            f"<b>Host:</b> <code>{SSH_HOST}</code>\n"
            f"<b>Port:</b> <code>{SSH_PORT}</code>\n"
            f"<b>User:</b> <code>{SSH_USER}</code>\n"
            "<b>Password:</b> VPS er root password\n\n"
            "Termius e Host, Port, User dao."
        )
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "sshx":
        await query.edit_message_text("⏳ SSHX link banachhi... 10 sec lagbe", parse_mode="HTML")
        link = get_sshx_link()
        if link.startswith("https://"):
            text = f"🌐 <b>SSHX Link</b>\n\n<code>{link}</code>\n\nBrowser e kholo, VPS er terminal pabe."
        else:
            text = link
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "tunnel":
        await query.edit_message_text("⏳ Tunnel check korchi...", parse_mode="HTML")
        out = run_local("ps aux | grep -i -E 'tailscale|cloudflared|pinggy|sshx' | grep -v grep | head -10; echo '---'; tailscale status 2>&1 | head -10; echo '---'; tailscale ip -4 2>&1", 20)
        text = "🔗 <b>Tunnel</b>\n\n<pre>" + out[:3000] + "</pre>\n\nTailscale IP na ashle age <code>tailscaled</code> start kore <code>tailscale up</code> dao."
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "aihealth":
        try:
            await query.edit_message_text("Health check korchi...")
            out = run_local("uptime; echo ---; free -m | head -3; echo ---; df -h / | tail -1; echo ---; ps aux --sort=-%mem | head -6", 20)
            ai, err = gemini_health(out)
            body = ai if ai else "AI analysis pelam na: " + (err or "unknown error")
            metrics = format_health_metrics(out)
            text = ("AI Health - Myvps" + chr(10) + chr(10) + metrics + chr(10) + chr(10) + body).replace("#", "").replace("*", "").replace(chr(39), "")
            await query.edit_message_text(text, reply_markup=main_keyboard())
            return
        except Exception as e:
            try:
                await query.edit_message_text("AI Health failed: " + str(e)[:500], reply_markup=main_keyboard())
            except Exception:
                pass
            return


    if data == "start":
        out = run_local("uptime", 10)
        text = f"✅ VPS pehle se ON hai.\n\n<pre>{out[:1000]}</pre>\n\nVPS bondho thakle bot nije Start korte parbe na - tokhon Altare panel theke Start korte hobe, karon bot VPS er vitorei chole."
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "stop":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Haan, Stop karo", callback_data="confirm_stop"),
             InlineKeyboardButton("❌ Cancel", callback_data="refresh")]
        ])
        await query.edit_message_text("⏸️ <b>VPS Stop kar dun?</b>\n\nStop ke baad bot o bondho hoye jabe. Start korte Altare panel theke Start korte hobe.", parse_mode="HTML", reply_markup=kb)
        return

    if data == "confirm_stop":
        await query.edit_message_text("⏸️ VPS stop hochhe...", parse_mode="HTML")
        subprocess.Popen(["bash", "-c", "sleep 2; shutdown -h now"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        await query.edit_message_text("⏸️ Stop command dilam. Start korte Altare panel theke Start koro.", parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "restart":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Haan, Restart karo", callback_data="confirm_restart"),
             InlineKeyboardButton("❌ Cancel", callback_data="refresh")]
        ])
        await query.edit_message_text("🔁 <b>VPS Restart kar dun?</b>\n\n1 min lagbe, tarpor bot abar online asbe.", parse_mode="HTML", reply_markup=kb)
        return

    if data == "confirm_restart":
        await query.edit_message_text("🔁 VPS restart hochhe... 1 min por Refresh dabao.", parse_mode="HTML")
        subprocess.Popen(["bash", "-c", "sleep 2; reboot"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return

    if data == "password":
        if not ROOT_PASSWORD:
            await query.edit_message_text("Root password .env e set kora nai. Installer e ROOT_PASSWORD dao.", reply_markup=main_keyboard())
            return
        try:
            subprocess.run(["chpasswd"], input=("root:" + ROOT_PASSWORD + "\n").encode(), check=True)
            await query.edit_message_text("VPS root password set kora hoyeche.", reply_markup=main_keyboard())
        except Exception as e:
            await query.edit_message_text("Password set korte parini: " + str(e), reply_markup=main_keyboard())
        return

    if data == "reinstall":
        text = (
            "🔄 <b>Reinstall</b>\n\n"
            "Bot nije reinstall korte parbe na - reinstall mane VPS pura wipe hoye naya Ubuntu asbe.\n\n"
            "Altare panel e jao:\n"
            "1. Myvps kholo\n"
            "2. Reinstall dabao\n"
            "3. Naya password note koro\n"
            "4. Bot abar install koro"
        )
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return

    if data == "delete":
        text = (
            "🗑️ <b>Delete</b>\n\n"
            "Safety er jonno bot nije VPS delete korbe na - ek bhul tap e sob sesh hoye jeto.\n\n"
            "Delete korte Altare panel e jao, Myvps khule Delete dabao."
        )
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_keyboard())
        return


async def password_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update):
        return
    if not context.user_data.get("awaiting_password"):
        return
    new_pass = update.message.text.strip()
    context.user_data["awaiting_password"] = False
    try:
        await update.message.delete()
    except Exception:
        pass
    if len(new_pass) < 6:
        await update.message.reply_text("❌ Password chhoto, kom se kom 6 character dao. Abar Password dabao.")
        return
    safe = new_pass.replace("'", "'\"'\"'")
    out = run_local(f"echo 'root:{safe}' | chpasswd && echo OK", 15)
    if "OK" in out:
        await update.message.reply_text("✅ Password bodle gese. Naya password mone rakho.", reply_markup=main_keyboard())
    else:
        await update.message.reply_text(f"❌ Password bodlay nai:\n<pre>{out[:1500]}</pre>", parse_mode="HTML", reply_markup=main_keyboard())


def main():
    if not BOT_TOKEN:
        print("BOT_TOKEN set nai. .env e BOT_TOKEN dao.")
        return
    if not ALLOWED_IDS:
        print("WARNING: OWNER_IDS set nai - je keu bot use korte parbe.")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, password_message))
    print("Myvps Local Bot cholche... /start dao Telegram e.")
    app.run_polling()


if __name__ == "__main__":
    main()

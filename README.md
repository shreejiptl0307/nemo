# Nemo — Telegram <-> Antigravity Bridge

Control your open Antigravity desktop session from Telegram when you are away from your MacBook, and receive Antigravity's final replies back in Telegram automatically.

## How It Works

1. **Telegram -> Antigravity (`bot.py` + `gui_injector.py`)**:
   - Runs a lightweight Telegram long-polling bot (zero external Python dependencies).
   - When you send a prompt from Telegram, it activates `Antigravity`, pastes your prompt into the active chat box (preserving your clipboard), and presses `Return`.
2. **Antigravity -> Telegram (`hook_notify.py`)**:
   - Registered as an Antigravity `Stop` hook in `~/.gemini/config/hooks.json`.
   - Whenever Antigravity finishes a turn, it reads the latest assistant reply from `transcriptPath` and forwards it to your Telegram chat.

## Setup

### 1. Create a Telegram Bot
1. Open Telegram and message `@BotFather` with `/newbot`.
2. Copy the bot token.
3. Create `.env` from `.env.example`:
   ```bash
   cp .env.example .env
   ```
4. Paste your token into `TELEGRAM_BOT_TOKEN=` in `.env`.

### 2. Get Your `TELEGRAM_CHAT_ID`
1. Start the bot:
   ```bash
   python3 bot.py
   ```
2. Send `/id` to your bot in Telegram.
3. Put the returned number into `TELEGRAM_CHAT_ID=` in `.env` (this locks the bot so only your account can control your Mac), then restart `python3 bot.py`.

### 3. Grant macOS Accessibility Permission
Because `gui_injector.py` uses AppleScript (`osascript`) to paste (`Cmd+V`) and press `Return` in Antigravity:
- Open **System Settings -> Privacy & Security -> Accessibility**
- Enable your terminal app (e.g., **Terminal**, **iTerm**, or **Antigravity** if running from the integrated terminal).

### 4. Quick Setup (Per-Project / Per-Chat)

If you want to connect **another ongoing Antigravity chat/project** to its own dedicated Telegram bot:

```bash
python3 setup.py --workspace /path/to/your/project
```

`setup.py` will ask for that chat's Telegram Bot Token, auto-detect your `chat_id`, save an isolated `.nemo/.env`, and install a workspace-specific `Stop` hook in `<project>/.agents/hooks.json`.

Or for global setup in this repo:
```bash
python3 install_hook.py
```
This safely adds the `nemo-telegram` `Stop` hook to `~/.gemini/config/hooks.json` without overwriting any existing hooks. To remove it later, run `python3 install_hook.py --uninstall`.

## Usage

- Keep Antigravity open on your Mac with the conversation's chat input focused (and keep your Mac awake, e.g. `caffeinate -d` in another terminal tab).
- Send any prompt in Telegram — it will be typed into Antigravity and submitted.
- When Antigravity finishes, the reply is automatically sent to your Telegram chat.

### Telegram Commands
- `/status` — Check if the target app is currently running
- `/app <Name>` — Switch target app (e.g. `/app Antigravity IDE`, `/app Claude`, `/app Codex`)
- `/id` — Show your Telegram `chat_id`
- `/ping` — Health check

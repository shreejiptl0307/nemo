# Agent Setup Instructions for Nemo

Nemo works on **macOS**, **Windows**, and **Linux** (X11 and Wayland).

If the user pastes this repository URL into an existing Antigravity (or Claude/Codex) chat and asks you to install it for that chat/project:

1. **Check Python & Clone**:
   - Verify Python 3.9+ (`python3 --version` on macOS/Linux, or `python --version` / `py -3 --version` on Windows). If Python is missing, ask the user and install it via their OS package manager (`brew install python`, `winget install Python.Python.3.12`, `sudo apt-get install -y python3`, etc.).
   - Clone this repository into `<workspace>/.nemo/repo` (or a shared folder like `~/Nemo` if not already cloned).
2. **Run Preflight Check & Install Missing Tools**:
   - Run `python3 <repo_path>/preflight.py --check-only` (or `python` on Windows).
   - If any OS dependency is missing (for example `xdotool` / `xclip` on Linux X11, or `wtype` / `wl-clipboard` on Linux Wayland), **ask the user** for permission to install it, and then run `python3 <repo_path>/preflight.py --yes` to download and install it automatically.
   - On macOS, remind the user to enable **Accessibility** for their terminal app in **System Settings -> Privacy & Security -> Accessibility**.
3. **Ask for the Chat's Telegram Bot Token**:
   - Ask the user for their Telegram Bot Token (created via `@BotFather`) for this specific chat/project, and optionally their `TELEGRAM_CHAT_ID` (if they don't know it, `setup.py` auto-detects it when they send `/start` to the bot).
4. **Run Per-Workspace Setup** (auto-renames the Telegram bot's display name to the chat/project name and locks replies to this exact `conversationId` + window):
   ```bash
   python3 <repo_path>/setup.py --workspace "<workspace>" --name "<chat_or_project_name>" --token "<BOT_TOKEN>" --chat-id "<CHAT_ID>" --conversation-id "$ANTIGRAVITY_CONVERSATION_ID" --app "Antigravity"
   ```
   (Use `python` instead of `python3` on Windows, and omit `--chat-id` if running interactively to auto-detect it.)
5. **Start the Bot**:
   ```bash
   python3 <repo_path>/bot.py --env "<workspace>/.nemo/.env"
   ```
   Keep it running in the background or a terminal tab so any message sent in Telegram is pasted into the active chat and any completed reply is forwarded back to Telegram via the `Stop` hook.

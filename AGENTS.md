# Agent Setup Instructions for Nemo

Nemo works on **macOS**, **Windows**, and **Linux** (X11 and Wayland) with **zero external Python packages**.

If the user pastes this repository URL into an existing Antigravity (or Claude/Codex) chat and asks you to install it:

1. **Detect OS & Python**:
   - On macOS/Linux use `python3` (on Windows use `python` or `py -3`). Verify Python 3.9+.
   - If Python or `git` is missing, **ask the user** and install it (`brew install python git`, `winget install Python.Python.3.12 Git.Git`, or `sudo apt-get install -y python3 git`).
2. **Clone & Run Preflight**:
   - Clone into `<workspace>/.nemo/repo` (or pull if it already exists).
   - Run `python3 <repo_path>/preflight.py --check-only` (use `python` on Windows).
   - Only if any OS tool is reported missing (e.g., `xdotool`/`xclip` on Linux), **ask the user** and run `python3 <repo_path>/preflight.py --yes`.
3. **Ask ONLY for the Telegram Bot Token**:
   - Ask the user for their `@BotFather` token for this chat (do **not** ask for `chat_id` or app name unless they want a custom app — `setup.py` auto-detects `chat_id` when they send `/start` to the bot and defaults `--app` to `Antigravity`).
4. **Run Per-Workspace Setup** (auto-renames the bot to the chat/project name and locks replies to this exact `conversationId` + window):
   - macOS/Linux:
     ```bash
     python3 <repo_path>/setup.py --workspace "<workspace>" --name "<chat_or_project_name>" --token "<BOT_TOKEN>" --conversation-id "$ANTIGRAVITY_CONVERSATION_ID"
     ```
   - Windows (PowerShell):
     ```powershell
     python <repo_path>\setup.py --workspace "<workspace>" --name "<chat_or_project_name>" --token "<BOT_TOKEN>" --conversation-id "$env:ANTIGRAVITY_CONVERSATION_ID"
     ```
5. **Start the Bot in the Background**:
   - Run `python3 <repo_path>/bot.py --env "<workspace>/.nemo/.env"` (or `python` on Windows).
   - On macOS, remind the user to enable **Accessibility** for their terminal app in **System Settings -> Privacy & Security -> Accessibility** if prompted on first paste.

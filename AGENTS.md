# Agent Setup Instructions for Nemo

If the user pastes this repository URL into an existing Antigravity (or Claude/Codex) chat and asks you to install it for that chat/project:

1. **Clone this repository** into `<workspace>/.nemo/repo` (or a shared folder like `~/Nemo` if not already cloned).
2. **Ask the user for their Telegram Bot Token** (created via `@BotFather`) for this specific chat/project, and optionally their `TELEGRAM_CHAT_ID` (if they don't know it, `setup.py` can auto-detect it when they send `/start` to the bot).
3. **Run the per-workspace setup** so this chat gets its own isolated `.env` and `.agents/hooks.json`:
   ```bash
   python3 <repo_path>/setup.py --workspace "<workspace>" --token "<BOT_TOKEN>" --chat-id "<CHAT_ID>" --app "Antigravity"
   ```
   (Omit `--chat-id` if running interactively to auto-detect it.)
4. **Start the bot** for this workspace:
   ```bash
   python3 <repo_path>/bot.py --env "<workspace>/.nemo/.env"
   ```
   Keep it running in the background or a terminal tab so any message sent in Telegram is pasted into the active chat and any completed reply is forwarded back to Telegram via the `Stop` hook.

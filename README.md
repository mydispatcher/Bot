# LSPDFR Log Analyzer Discord Bot

This Discord bot is designed to help troubleshoot GTA V LSPDFR setups by analyzing common logs:

- `RagePluginHook.log`
- `LSPDFR.log`
- `ScriptHookV.log`
- `Game.log`

It acts like an experienced LSPDFR support tech: it scans logs for known error patterns, explains them in plain English, and gives step‑by‑step fixes.

---

## Features

- **Slash commands**:
  - `/analyze` – main command for log analysis.
  - `/lspdfr` – simple alias that explains how to use `/analyze`.
- **Input options**:
  - Upload a log file (attachment).
  - Or paste raw log text directly.
- **Supported checks**:
  - Failed to initialize plugins / exceptions while loading plugins.
  - `FileNotFoundException`, `System.IO` path errors.
  - Missing or outdated ScriptHookV.
  - `RAGE Native Call failed`.
  - `InvalidOperationException` and other common plugin exceptions.
  - LSPDFR core plugin failing to load.
  - Potential conflicts between popular plugins (e.g. StopThePed, UltimateBackup, Compulite).
- **Output format**:
  - Groups issues by **Critical / Warning / Info**.
  - For each issue:
    - 🚨 / ⚠️ / ℹ️ severity icon.
    - 📄 What it means (plain English).
    - 🔍 Where it appears in the log.
    - 🛠 Step‑by‑step fix.
    - ✅ Recommended check after the fix.
- **Safety**:
  - Logs are treated as plain text (read‑only).
  - No code or files are ever executed.
  - Input is sanitized before processing.

---

## Setup

1. **Create and configure a Discord application**
   - Go to the Discord Developer Portal.
   - Create an application and add a **Bot** user.
   - Enable the **Message Content Intent** only if needed (this bot does not require it by default).
   - Copy the **Bot Token**.

2. **Clone or extract this project** into a folder (for example `c:\\bot\\lspdfr-analyzer`).

3. **Install Python dependencies**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Create a `.env` file next to `bot.py`:

   ```env
   DISCORD_BOT_TOKEN=your_bot_token_here
   ```

   Never commit or share your real bot token publicly.

5. **Run the bot**

   ```bash
   python bot.py
   ```

   The first time the bot runs, Discord may take a short moment to register the slash commands.

---

## Using the bot

In any server where the bot is invited:

1. Type `/analyze`.
2. Either:
   - Attach one of your log files (`RagePluginHook.log`, `LSPDFR.log`, `ScriptHookV.log`, `Game.log`), **or**
   - Paste the relevant part of the log into the `log_text` field.
3. Optionally, pick the log type if you know it (otherwise leave Auto‑detect).
4. Submit the command.

The bot will reply (ephemerally, visible only to you) with:

- Grouped issues by severity.
- Clear explanation of each problem.
- Concrete, beginner‑friendly steps to fix it.
- Suggestions for what to check after applying each fix.

If the log looks incomplete or missing, the bot will gently ask for additional logs that may help (for example both `RagePluginHook.log` and `LSPDFR.log` from the same session).

---

## Extending the knowledge base

- Add new error patterns and fixes in `knowledge_base.py` by creating additional `IssueTemplate` entries.
- Keep messages friendly, specific, and focused on real‑world LSPDFR troubleshooting steps.


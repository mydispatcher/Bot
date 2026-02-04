from __future__ import annotations

import os
from typing import Optional, Literal

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from log_analyzer import analyze_log, LogType, Severity


MAX_LOG_BYTES = 2 * 1024 * 1024


LogTypeChoice = Literal["auto", "RagePluginHook", "LSPDFR", "ScriptHookV", "Game"]


LOG_TYPE_CHOICES = [
    app_commands.Choice(name="Auto‑detect", value="auto"),
    app_commands.Choice(name="RagePluginHook.log", value="RagePluginHook"),
    app_commands.Choice(name="LSPDFR.log", value="LSPDFR"),
    app_commands.Choice(name="ScriptHookV.log", value="ScriptHookV"),
    app_commands.Choice(name="Game.log", value="Game"),
]


def _format_issue_block(issue, index: int) -> str:
    location = (
        f"Line {issue.line_number}: `{issue.line_snippet}`"
        if issue.line_number is not None
        else f"`{issue.line_snippet}`"
    )
    steps = "\n".join(f"{i+1}. {s}" for i, s in enumerate(issue.fix_steps))
    severity_icon = "🚨" if issue.severity == Severity.CRITICAL else "⚠️" if issue.severity == Severity.WARNING else "ℹ️"

    block = (
        f"{severity_icon} **Issue {index} – {issue.title}**\n"
        f"📄 **What it means:** {issue.meaning}\n"
        f"🔍 **Where in the log:** {location}\n"
        f"🛠 **Step‑by‑step fix:**\n{steps}\n"
        f"✅ **After this, check:** {issue.recommended_check}\n"
    )

    if issue.related_plugins:
        block += f"🔗 **Related plugins:** {', '.join(issue.related_plugins)}\n"

    return block


def _format_conflict_block(conflict, index: int) -> str:
    steps = "\n".join(f"{i+1}. {s}" for i, s in enumerate(conflict.fix_steps))
    severity_icon = "🚨" if conflict.severity == Severity.CRITICAL else "⚠️"
    return (
        f"{severity_icon} **Conflict {index} – {conflict.title}**\n"
        f"📄 **What it means:** {conflict.meaning}\n"
        f"🔍 **Plugins involved:** {', '.join(conflict.plugins)}\n"
        f"🛠 **Step‑by‑step fix:**\n{steps}\n"
        f"✅ **After this, check:** {conflict.recommended_check}\n"
    )


def _format_summary(result) -> str:
    parts = []

    if result.version_info.gta_version or result.version_info.gta_build:
        v = result.version_info
        text = "I found these version details:\n"
        if v.gta_version or v.gta_build:
            text += f"- GTA V: {v.gta_version or 'unknown'} (build {v.gta_build or 'unknown'})\n"
        if v.rph_version:
            text += f"- RagePluginHook: {v.rph_version}\n"
        if v.scripthookv_version:
            text += f"- ScriptHookV: {v.scripthookv_version}\n"
        if v.lspdfr_version:
            text += f"- LSPDFR: {v.lspdfr_version}\n"
        parts.append(text)

    if result.likely_outdated_components:
        text = "**Version compatibility tips:**\n" + "\n".join(
            f"- {msg}" for msg in result.likely_outdated_components
        )
        parts.append(text)

    if result.loaded_plugins:
        parts.append(
            "I detected these plugins in the log (helpful for spotting conflicts):\n"
            + ", ".join(sorted(result.loaded_plugins))
        )

    if result.notes:
        parts.append("\n".join(f"ℹ️ {n}" for n in result.notes))

    return "\n\n".join(parts) if parts else ""


class LSPDFRSupportBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        intents.messages = True
        intents.message_content = False
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        await self.tree.sync()


bot = LSPDFRSupportBot()


@bot.tree.command(name="analyze", description="Analyze LSPDFR / RagePluginHook logs for common issues.")
@app_commands.describe(
    log_file="Optional log file upload (RagePluginHook.log, LSPDFR.log, ScriptHookV.log, Game.log).",
    log_text="Or paste raw log text here (use this if the file is small).",
    log_type="If you know the log type, select it. Otherwise leave Auto‑detect.",
)
@app_commands.choices(log_type=LOG_TYPE_CHOICES)
async def analyze(
    interaction: discord.Interaction,
    log_file: Optional[discord.Attachment] = None,
    log_text: Optional[str] = None,
    log_type: Optional[app_commands.Choice[str]] = None,
) -> None:
    await interaction.response.defer(thinking=True, ephemeral=True)

    if not log_file and not log_text:
        await interaction.followup.send(
            "Please upload a log file **or** paste log text so I can analyze it.\n"
            "Supported logs: `RagePluginHook.log`, `LSPDFR.log`, `ScriptHookV.log`, `Game.log`.",
            ephemeral=True,
        )
        return

    if log_file and log_file.size > MAX_LOG_BYTES:
        await interaction.followup.send(
            f"That log file is quite large ({log_file.size // 1024} KB). "
            "Please trim it to the most recent crash or issue, or paste the relevant section as text.",
            ephemeral=True,
        )
        return

    content = ""
    if log_file is not None:
        try:
            data = await log_file.read()
        except Exception:
            await interaction.followup.send(
                "I couldn't read that attachment safely. Please try again or paste the log text instead.",
                ephemeral=True,
            )
            return
        content = data.decode("utf-8", errors="ignore")
    elif log_text is not None:
        content = log_text

    content = content.replace("\r\n", "\n").replace("\r", "\n")

    explicit_type: Optional[LogType] = None
    if log_type is not None and log_type.value != "auto":
        explicit_type = log_type.value  # type: ignore[assignment]

    result = analyze_log(content, explicit_type)

    if not result.issues and not result.conflicts:
        msg = (
            "I didn't find any of the most common LSPDFR / RagePluginHook error patterns in this log.\n\n"
            "That doesn't mean there isn't a problem, just that it may be more subtle. "
            "You can try uploading another log (for example both `RagePluginHook.log` **and** `LSPDFR.log`) "
            "right after a crash or issue happens."
        )
        summary = _format_summary(result)
        if summary:
            msg += "\n\n" + summary
        await interaction.followup.send(msg, ephemeral=True)
        return

    critical_issues = [i for i in result.issues if i.severity == Severity.CRITICAL]
    warning_issues = [i for i in result.issues if i.severity == Severity.WARNING]
    info_issues = [i for i in result.issues if i.severity == Severity.INFO]

    lines: list[str] = []

    if critical_issues:
        lines.append("🚨 **Critical issues found** – these are the most likely to cause crashes or stop LSPDFR from loading:\n")
        for idx, issue in enumerate(critical_issues, start=1):
            lines.append(_format_issue_block(issue, idx))

    if warning_issues:
        lines.append("⚠️ **Warnings** – these can cause instability or bugs but may not always crash the game:\n")
        for idx, issue in enumerate(warning_issues, start=1):
            lines.append(_format_issue_block(issue, idx))

    if info_issues:
        lines.append("ℹ️ **Info** – helpful details that probably aren't breaking your game but are worth knowing:\n")
        for idx, issue in enumerate(info_issues, start=1):
            lines.append(_format_issue_block(issue, idx))

    if result.conflicts:
        lines.append("⚔️ **Potential plugin conflicts detected**:\n")
        for idx, conflict in enumerate(result.conflicts, start=1):
            lines.append(_format_conflict_block(conflict, idx))

    summary = _format_summary(result)
    if summary:
        lines.append(summary)

    full_message = "\n\n".join(lines)

    if len(full_message) > 1900:
        full_message = full_message[:1800] + "\n\n(Reply with more logs or a smaller section if you need deeper analysis.)"

    await interaction.followup.send(full_message, ephemeral=True)


@bot.tree.command(name="lspdfr", description="Alias for /analyze to check your LSPDFR setup.")
async def lspdfr_alias(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(
        "Use `/analyze` and upload your `RagePluginHook.log`, `LSPDFR.log`, `ScriptHookV.log`, or `Game.log`.\n"
        "I'll scan for common LSPDFR issues, plugin crashes, and conflicts, and walk you through fixes step‑by‑step.",
        ephemeral=True,
    )


def main() -> None:
    load_dotenv()
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise RuntimeError("Please set the DISCORD_BOT_TOKEN environment variable.")

    bot.run(token)


if __name__ == "__main__":
    main()


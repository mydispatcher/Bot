from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Pattern, Dict, Any
import re


class Severity(str, Enum):
    CRITICAL = "Critical"
    WARNING = "Warning"
    INFO = "Info"


@dataclass
class IssueTemplate:
    id: str
    pattern: Pattern[str]
    title: str
    meaning: str
    severity: Severity
    fix_steps: List[str]
    recommended_check: str
    related_plugins: List[str] = field(default_factory=list)
    log_types: List[str] = field(default_factory=list)  # e.g. ["RagePluginHook", "LSPDFR"]


@dataclass
class IssueInstance:
    template_id: str
    title: str
    meaning: str
    severity: Severity
    fix_steps: List[str]
    recommended_check: str
    related_plugins: List[str]
    log_type: Optional[str]
    line_number: Optional[int]
    line_snippet: str


def _compile(pattern: str) -> Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


ISSUE_TEMPLATES: List[IssueTemplate] = [
    IssueTemplate(
        id="filenotfound_ragenativeui",
        pattern=_compile(r"FileNotFoundException.*RageNativeUI"),
        title="RageNativeUI is missing",
        meaning="A plugin tried to use RageNativeUI but the RageNativeUI.dll file was not found in your plugins.",
        severity=Severity.CRITICAL,
        fix_steps=[
            "Download the latest RageNativeUI release from a trusted source (e.g. LSPDFR or GitHub).",
            "Place `RageNativeUI.dll` directly inside your `plugins` folder (not in subfolders unless the mod author specifically says so).",
            "Restart GTA V using RagePluginHook and let it load all plugins again.",
        ],
        recommended_check="Start the game and confirm that plugins depending on RageNativeUI (e.g. StopThePed, UltimateBackup) load without errors.",
        related_plugins=["RageNativeUI", "StopThePed", "UltimateBackup"],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
    IssueTemplate(
        id="failed_to_initialize_plugin",
        pattern=_compile(r"Failed to initialize plugin\s+([^\r\n]+)"),
        title="Plugin failed to initialize",
        meaning="RagePluginHook loaded the plugin file, but it crashed or threw an exception during startup.",
        severity=Severity.CRITICAL,
        fix_steps=[
            "Check that all requirements for this plugin are installed (for example RageNativeUI, dependencies listed on the mod page).",
            "Make sure the plugin `.dll` and any required folders are inside the `plugins` directory.",
            "Verify that your versions of GTA V, RagePluginHook, and ScriptHookV match what the plugin author requires.",
            "Temporarily remove recently installed plugins to see if one of them is conflicting.",
        ],
        recommended_check="Run RagePluginHook, load only this plugin first, and confirm that the game reaches the main menu without this error.",
        related_plugins=[],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
    IssueTemplate(
        id="exception_loading_plugin",
        pattern=_compile(r"An exception occurred while loading plugin\s+([^\r\n]+)"),
        title="Exception while loading plugin",
        meaning="A plugin crashed while RagePluginHook was trying to load it, usually due to missing files or version mismatches.",
        severity=Severity.CRITICAL,
        fix_steps=[
            "Open the log around this error and look for a more detailed exception message (e.g. `FileNotFoundException`, `NullReferenceException`).",
            "Reinstall the affected plugin, making sure to copy all included files and folders.",
            "Check the mod page for required versions of GTA V, ScriptHookV, and RagePluginHook.",
        ],
        recommended_check="Launch the game again and confirm that the specific plugin now loads without throwing an exception.",
        related_plugins=[],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
    IssueTemplate(
        id="missing_or_outdated_scripthookv",
        pattern=_compile(r"(ScriptHookV|Script Hook V).*(critical|outdated|not compatible|update required)"),
        title="ScriptHookV missing or outdated",
        meaning="The log indicates that ScriptHookV is either missing or not compatible with your current GTA V version.",
        severity=Severity.CRITICAL,
        fix_steps=[
            "Download the latest ScriptHookV that matches your GTA V build from the official Alexander Blade website.",
            "Extract `ScriptHookV.dll` (and other required files) into your GTA V root folder (where `GTA5.exe` is located).",
            "If you downgraded GTA V, make sure you use the matching ScriptHookV version for that build.",
        ],
        recommended_check="Start GTA V normally and confirm there are no ScriptHookV error popups before the game finishes loading.",
        related_plugins=["ScriptHookV"],
        log_types=["Game", "ScriptHookV"],
    ),
    IssueTemplate(
        id="rage_native_call_failed",
        pattern=_compile(r"RAGE Native Call failed"),
        title="RAGE Native call failure",
        meaning="A plugin tried to call a game function (native) that failed, often due to game version mismatches or broken scripts.",
        severity=Severity.WARNING,
        fix_steps=[
            "Check which plugin is mentioned in the lines just before this error.",
            "Update that plugin to the latest version that matches your GTA V and RagePluginHook versions.",
            "If you are using many plugins, try disabling them one by one to see which one triggers the error most often.",
        ],
        recommended_check="Play for a few minutes and watch the logs to confirm the RAGE Native errors no longer appear.",
        related_plugins=[],
        log_types=["RagePluginHook"],
    ),
    IssueTemplate(
        id="invalid_operation_exception",
        pattern=_compile(r"InvalidOperationException"),
        title="InvalidOperationException detected",
        meaning="A plugin executed code in an unexpected state (for example, trying to modify something that isn't ready yet).",
        severity=Severity.WARNING,
        fix_steps=[
            "Look at which plugin name appears near this exception in the log.",
            "Update that plugin to the newest version, as authors often fix these exceptions in updates.",
            "If the error happens when a specific callout or feature starts, temporarily disable that feature in the plugin settings.",
        ],
        recommended_check="Trigger the same in‑game situation again and confirm the exception no longer appears in the log.",
        related_plugins=[],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
    IssueTemplate(
        id="system_io_error",
        pattern=_compile(r"System\.IO\.(FileNotFoundException|IOException|DirectoryNotFoundException)"),
        title="File or folder access problem (System.IO)",
        meaning="A plugin tried to read or write a file, but the file or folder was missing, locked, or inaccessible.",
        severity=Severity.WARNING,
        fix_steps=[
            "Check the exact path mentioned in the log and make sure the folder and file actually exist.",
            "If your game is installed in `Program Files`, consider moving it to a folder with fewer Windows permissions issues (e.g. `C:\\Games\\GTA V`).",
            "Run the game and RagePluginHook as administrator to avoid permission-related errors.",
        ],
        recommended_check="Restart the game and confirm that the System.IO errors no longer appear when the plugin runs.",
        related_plugins=[],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
    IssueTemplate(
        id="lspdfr_failed_to_load",
        pattern=_compile(r"Failed to load plugin LSPD First Response"),
        title="LSPDFR failed to load",
        meaning="The core LSPDFR plugin did not start correctly, so police features will not be available.",
        severity=Severity.CRITICAL,
        fix_steps=[
            "Verify that the `LSPD First Response` files were installed exactly as described in the installation instructions.",
            "Check that ScriptHookV and RagePluginHook versions are compatible with your GTA V build.",
            "Temporarily remove all third‑party LSPDFR plugins and try to run only base LSPDFR first.",
        ],
        recommended_check="Launch GTA V via RagePluginHook and check whether LSPDFR now loads and shows its intro/character setup screens.",
        related_plugins=["LSPDFR"],
        log_types=["RagePluginHook", "LSPDFR"],
    ),
]


CONFLICT_SETS: List[List[str]] = [
    ["StopThePed", "UltimateBackup", "Compulite"],
]


def detect_conflicts(loaded_plugins: List[str]) -> List[Dict[str, Any]]:
    """Detect potential plugin conflicts based on known combinations."""
    conflicts: List[Dict[str, Any]] = []
    lower_loaded = {p.lower(): p for p in loaded_plugins}

    for group in CONFLICT_SETS:
        present = [lower_loaded[p.lower()] for p in group if p.lower() in lower_loaded]
        if len(present) >= 2:
            conflicts.append(
                {
                    "plugins": present,
                    "title": "Potential plugin conflict detected",
                    "meaning": "These plugins all modify similar police or AI behaviors and can conflict if configured incorrectly.",
                    "severity": Severity.WARNING,
                    "fix_steps": [
                        "Check each plugin's installation instructions for required load order and recommended companion mods.",
                        "Disable one plugin at a time (for example, disable Compulite first) and test whether crashes or issues stop.",
                        "Avoid running multiple mods that change the same core behavior unless the authors explicitly say they are compatible.",
                    ],
                    "recommended_check": "Play a few callouts with each plugin combination to confirm stability and that crashes no longer occur.",
                }
            )

    return conflicts


def iter_issue_matches(
    log_text: str, log_type: Optional[str] = None
) -> List[IssueInstance]:
    issues: List[IssueInstance] = []
    lines = log_text.splitlines()

    for template in ISSUE_TEMPLATES:
        if template.log_types and log_type is not None and log_type not in template.log_types:
            continue

        for idx, line in enumerate(lines):
            m = template.pattern.search(line)
            if not m:
                continue

            snippet = line.strip()
            issues.append(
                IssueInstance(
                    template_id=template.id,
                    title=template.title,
                    meaning=template.meaning,
                    severity=template.severity,
                    fix_steps=list(template.fix_steps),
                    recommended_check=template.recommended_check,
                    related_plugins=list(template.related_plugins),
                    log_type=log_type,
                    line_number=idx + 1,
                    line_snippet=snippet[:250],
                )
            )

    return issues


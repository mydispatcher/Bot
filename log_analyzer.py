from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Literal, Dict, Any
import re

from knowledge_base import (
    iter_issue_matches,
    detect_conflicts,
    IssueInstance,
    Severity,
)


LogType = Literal["RagePluginHook", "LSPDFR", "ScriptHookV", "Game", "Unknown"]


@dataclass
class VersionInfo:
    gta_version: Optional[str] = None
    gta_build: Optional[int] = None
    rph_version: Optional[str] = None
    scripthookv_version: Optional[str] = None
    lspdfr_version: Optional[str] = None


@dataclass
class ConflictInfo:
    plugins: List[str]
    title: str
    meaning: str
    severity: Severity
    fix_steps: List[str]
    recommended_check: str


@dataclass
class AnalysisResult:
    log_type: LogType
    issues: List[IssueInstance] = field(default_factory=list)
    conflicts: List[ConflictInfo] = field(default_factory=list)
    version_info: VersionInfo = field(default_factory=VersionInfo)
    likely_outdated_components: List[str] = field(default_factory=list)
    loaded_plugins: List[str] = field(default_factory=list)
    incomplete_log: bool = False
    notes: List[str] = field(default_factory=list)


def detect_log_type(text: str) -> LogType:
    head = text[:5000]

    if "RAGE Plugin Hook" in head or "RagePluginHook" in head:
        return "RagePluginHook"
    if "LSPD First Response" in head or "LSPDFR" in head:
        return "LSPDFR"
    if "SCRIPT HOOK V" in head.upper():
        return "ScriptHookV"
    if "Grand Theft Auto V" in head or "Game exited with" in head:
        return "Game"
    return "Unknown"


def parse_versions(text: str) -> VersionInfo:
    info = VersionInfo()

    m = re.search(r"Game version:\s*([\d\.]+)\s*\(build\s*(\d+)\)", text, re.IGNORECASE)
    if m:
        info.gta_version = m.group(1).strip()
        try:
            info.gta_build = int(m.group(2))
        except ValueError:
            info.gta_build = None

    m = re.search(r"RAGE Plugin Hook v?([\d\.]+)", text, re.IGNORECASE)
    if m:
        info.rph_version = m.group(1).strip()

    m = re.search(r"(ScriptHookV|SCRIPT HOOK V)[^\d]*v?([\d\.]+)", text, re.IGNORECASE)
    if m:
        info.scripthookv_version = m.group(2).strip()

    m = re.search(r"LSPDFR Version:\s*([\d\.]+)", text, re.IGNORECASE)
    if m:
        info.lspdfr_version = m.group(1).strip()

    return info


def detect_outdated_components(version_info: VersionInfo) -> List[str]:
    outdated: List[str] = []

    if version_info.gta_build is not None and version_info.gta_build < 2699:
        outdated.append(
            "Your GTA V build looks older than most current LSPDFR / ScriptHookV releases. "
            "Make sure your ScriptHookV and RagePluginHook versions are explicitly compatible with this build."
        )

    if version_info.rph_version is not None:
        outdated.append(
            "Check that your RagePluginHook version "
            f"({version_info.rph_version}) is the latest release that supports your GTA V build."
        )

    if version_info.scripthookv_version is not None:
        outdated.append(
            "Verify on the official ScriptHookV site that version "
            f"{version_info.scripthookv_version} matches your GTA V build."
        )

    return outdated


def parse_loaded_plugins(text: str) -> List[str]:
    plugins: List[str] = []

    for line in text.splitlines():
        m = re.search(r"Loading plugin\s+([^\r\n]+?)(?:\s+from|\.\.\.)", line, re.IGNORECASE)
        if m:
            name = m.group(1).strip().strip('"')
            if name and name not in plugins:
                plugins.append(name)
            continue

        m = re.search(r"Plugin:\s+([^\r\n]+)", line, re.IGNORECASE)
        if m:
            name = m.group(1).strip().strip('"')
            if name and name not in plugins:
                plugins.append(name)

    return plugins


def check_incomplete_log(text: str) -> bool:
    lines = text.strip().splitlines()
    if not lines:
        return False

    last = lines[-1]
    if "End of log" in last or "Shutting down" in last:
        return False

    if len(lines) < 50:
        return True

    if not text.endswith(("\n", "\r", "\r\n")):
        return True

    return False


def analyze_log(raw_text: str, explicit_log_type: Optional[LogType] = None) -> AnalysisResult:
    safe_text = raw_text.replace("\x00", "")

    log_type = explicit_log_type or detect_log_type(safe_text)
    version_info = parse_versions(safe_text)
    loaded_plugins = parse_loaded_plugins(safe_text)
    issues = iter_issue_matches(safe_text, log_type=None if log_type == "Unknown" else log_type)

    conflicts_raw: List[Dict[str, Any]] = detect_conflicts(loaded_plugins)
    conflicts: List[ConflictInfo] = [
        ConflictInfo(
            plugins=c["plugins"],
            title=c["title"],
            meaning=c["meaning"],
            severity=c["severity"],
            fix_steps=c["fix_steps"],
            recommended_check=c["recommended_check"],
        )
        for c in conflicts_raw
    ]

    likely_outdated = detect_outdated_components(version_info)
    incomplete = check_incomplete_log(safe_text)

    notes: List[str] = []
    if log_type == "Unknown":
        notes.append(
            "I could not confidently identify the log type. If you have separate RagePluginHook.log, LSPDFR.log, "
            "ScriptHookV.log, or Game.log files, uploading them individually can improve the analysis."
        )
    if incomplete:
        notes.append(
            "This log looks incomplete or cut off at the end. If you have other related logs (for example LSPDFR.log "
            "or RagePluginHook.log from the same session), please upload them as well."
        )

    return AnalysisResult(
        log_type=log_type,
        issues=issues,
        conflicts=conflicts,
        version_info=version_info,
        likely_outdated_components=likely_outdated,
        loaded_plugins=loaded_plugins,
        incomplete_log=incomplete,
        notes=notes,
    )


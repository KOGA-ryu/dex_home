from __future__ import annotations

import subprocess
from typing import Iterable

from .hierarchy import TerminalLaunchResult, TerminalLaunchSpec, render_terminal_startup_brief


def _escape_applescript_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _escape_shell_single_quoted(value: str) -> str:
    return value.replace("'", "'\"'\"'")


class TerminalAutomationError(RuntimeError):
    """Raised when Terminal.app automation fails."""


class TerminalAppAdapter:
    def list_settings_sets(self) -> list[str]:
        completed = subprocess.run(
            [
                "osascript",
                "-e",
                'tell application "Terminal" to get name of every settings set',
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise TerminalAutomationError((completed.stderr or completed.stdout).strip() or "Terminal query failed")
        raw = completed.stdout.strip()
        if not raw:
            return ["Basic"]
        return [entry.strip() for entry in raw.split(",") if entry.strip()]

    def launch_roster(self, specs: Iterable[TerminalLaunchSpec]) -> list[TerminalLaunchResult]:
        results: list[TerminalLaunchResult] = []
        for spec in specs:
            script = self.build_launch_applescript(spec)
            completed = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode == 0:
                results.append(
                    TerminalLaunchResult(
                        index=spec.index,
                        title=spec.title,
                        profile_name=spec.profile_name,
                        success=True,
                        message="launched",
                    )
                )
            else:
                results.append(
                    TerminalLaunchResult(
                        index=spec.index,
                        title=spec.title,
                        profile_name=spec.profile_name,
                        success=False,
                        message=(completed.stderr or completed.stdout).strip() or "launch failed",
                    )
                )
        return results

    @staticmethod
    def build_launch_applescript(spec: TerminalLaunchSpec) -> str:
        brief = render_terminal_startup_brief(spec)
        shell_command = "\n".join(
            [
                f"cd '{_escape_shell_single_quoted(spec.repo_root)}'",
                "clear",
                "cat <<'__DEX_BRIEF__'",
                brief,
                "__DEX_BRIEF__",
            ]
        )
        escaped_command = _escape_applescript_text(shell_command)
        escaped_profile = _escape_applescript_text(spec.profile_name)
        escaped_title = _escape_applescript_text(spec.title)
        return "\n".join(
            [
                'tell application "Terminal"',
                "activate",
                'set targetTab to do script ""',
                "delay 0.1",
                f'set current settings of targetTab to settings set "{escaped_profile}"',
                "set title displays custom title of targetTab to true",
                f'set custom title of targetTab to "{escaped_title}"',
                f'do script "{escaped_command}" in targetTab',
                "end tell",
            ]
        )

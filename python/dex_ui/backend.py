from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .hierarchy import RepoSearchHit, RepoSearchResultSet, TerminalLaunchSpec
from .terminal_adapter import TerminalAppAdapter, TerminalAutomationError


class DexBackendError(RuntimeError):
    """Raised when the Dex CLI backend cannot satisfy a request."""


@dataclass(frozen=True)
class FilePreviewResult:
    relative_path: str
    title: str
    content: str
    size_bytes: int | None
    exists_on_disk: bool
    is_binary: bool
    is_truncated: bool
    modified_time_ns: int | None
    can_edit: bool
    edit_reason: str
    is_new_target: bool
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FileWriteResult:
    relative_path: str
    created: bool
    size_bytes: int
    modified_time_ns: int | None
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DexCliBackend:
    def __init__(
        self,
        repo_root: str | Path,
        node_bin: str | None = None,
        dex_entry: str | Path | None = None,
        editor_core_bin: str | Path | None = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.node_bin = node_bin or os.environ.get("DEX_UI_NODE_BIN") or "node"
        self.dex_entry = Path(
            dex_entry or os.environ.get("DEX_UI_DEX_ENTRY") or self.repo_root / "dist" / "cli" / "main.js"
        ).resolve()
        self.editor_core_bin = Path(
            editor_core_bin
            or os.environ.get("DEX_UI_EDITOR_CORE_BIN")
            or self.repo_root / "rust" / "target" / "debug" / "dex-editor-core"
        ).resolve()
        self.terminal_adapter = TerminalAppAdapter()

    def validate_runtime(self) -> None:
        if shutil.which(self.node_bin) is None:
            raise DexBackendError(f"Node runtime not found: {self.node_bin}")
        if not self.dex_entry.exists():
            raise DexBackendError(f"Dex CLI entry not found: {self.dex_entry}")
        self._validate_editor_core()

    def state_show(self) -> dict[str, Any]:
        return self._run_json(["state", "show"])

    def project_status(self, project_id: str | None = None) -> dict[str, Any]:
        args = ["project", "status"]
        if project_id:
            args.extend(["--project-id", project_id])
        return self._run_json(args)

    def session_list(self) -> list[dict[str, Any]]:
        return self._run_json(["session", "list"])

    def session_show(self, session_id: str | None = None) -> dict[str, Any]:
        args = ["session", "show"]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def session_new(self, mode: str, objective: str, worktree: str | None = None) -> dict[str, Any]:
        args = ["session", "new", "--mode", mode, "--objective", objective]
        if worktree:
            args.extend(["--worktree", worktree])
        return self._run_json(args)

    def session_use(self, session_id: str) -> dict[str, Any]:
        return self._run_json(["session", "use", session_id])

    def session_compact(self, session_id: str | None = None) -> dict[str, Any]:
        args = ["session", "compact"]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def session_promote(self, pack_id: str, objective: str | None = None) -> dict[str, Any]:
        args = ["session", "promote", pack_id]
        if objective:
            args.extend(["--objective", objective])
        return self._run_json(args)

    def scope_add(self, *paths: str) -> dict[str, Any]:
        return self._run_json(["scope", "add", *paths])

    def scope_remove(self, *paths: str) -> dict[str, Any]:
        return self._run_json(["scope", "rm", *paths])

    def scope_freeze(self) -> dict[str, Any]:
        return self._run_json(["scope", "freeze"])

    def ingest_add(self, file_path: str, mode: str) -> dict[str, Any]:
        return self._run_json(["ingest", "add", file_path, "--mode", mode])

    def pack_create(self, name: str) -> dict[str, Any]:
        return self._run_json(["pack", "create", name])

    def packet_create_from_seed(
        self,
        seed_ref: str,
        project_id: str | None = None,
    ) -> dict[str, Any]:
        args = ["packet", "create", "--from-seed", seed_ref]
        if project_id:
            args.extend(["--project-id", project_id])
        return self._run_json(args)

    def packet_start(self, packet_id: str) -> dict[str, Any]:
        return self._run_json(["packet", "start", packet_id])

    def packet_decide(
        self,
        packet_id: str,
        report_id: str,
        decider_role: str,
        decision: str,
        summary: str,
    ) -> dict[str, Any]:
        return self._run_json(
            [
                "packet",
                "decide",
                packet_id,
                "--report",
                report_id,
                "--decider-role",
                decider_role,
                "--decision",
                decision,
                "--summary",
                summary,
            ]
        )

    def packet_report(
        self,
        packet_id: str,
        outcome: str,
        summary: str,
        files_changed: list[str] | None = None,
        proof_refs: list[str] | None = None,
        risks: list[str] | None = None,
        escalation: str | None = None,
        from_session: bool = False,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        args = [
            "packet",
            "report",
            packet_id,
            "--outcome",
            outcome,
            "--summary",
            summary,
        ]
        if from_session:
            args.append("--from-session")
        if session_id:
            args.extend(["--session-id", session_id])
        for entry in files_changed or []:
            args.extend(["--file", entry])
        for entry in proof_refs or []:
            args.extend(["--proof", entry])
        for entry in risks or []:
            args.extend(["--risk", entry])
        if escalation:
            args.extend(["--escalation", escalation])
        return self._run_json(args)

    def pack_list(self, session_id: str | None = None) -> list[dict[str, Any]]:
        args = ["pack", "list"]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def agent_run(self, role: str) -> dict[str, Any]:
        return self._run_json(["agent", "run", role])

    def approval_list(
        self,
        session_id: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        args = ["approval", "list"]
        if session_id:
            args.extend(["--session-id", session_id])
        if status:
            args.extend(["--status", status])
        return self._run_json(args)

    def approval_approve(self, request_id: str, mode: str) -> dict[str, Any]:
        return self._run_json(["approval", "approve", request_id, "--mode", mode])

    def approval_decline(self, request_id: str) -> dict[str, Any]:
        return self._run_json(["approval", "decline", request_id])

    def snapshot_list(self, session_id: str | None = None) -> list[dict[str, Any]]:
        args = ["snapshot", "list"]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def snapshot_save(self, name: str) -> dict[str, Any]:
        return self._run_json(["snapshot", "save", name])

    def checkpoint_save(self, name: str) -> dict[str, Any]:
        return self._run_json(["checkpoint", "save", name])

    def rollback(self, snapshot_id_or_name: str) -> dict[str, Any]:
        return self._run_json(["rollback", snapshot_id_or_name])

    def budget_show(self, session_id: str | None = None) -> dict[str, Any]:
        args = ["budget", "show"]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def events_tail(self, session_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        args = ["events", "tail", "--limit", str(limit)]
        if session_id:
            args.extend(["--session-id", session_id])
        return self._run_json(args)

    def terminal_settings_sets(self) -> list[str]:
        try:
            return self.terminal_adapter.list_settings_sets()
        except TerminalAutomationError as exc:
            raise DexBackendError(str(exc)) from exc

    def launch_terminal_roster(self, specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        try:
            parsed_specs = [TerminalLaunchSpec(**entry) for entry in specs]
            return [result.to_dict() for result in self.terminal_adapter.launch_roster(parsed_specs)]
        except (TerminalAutomationError, TypeError) as exc:
            raise DexBackendError(str(exc)) from exc

    def read_repo_text(
        self,
        relative_path: str,
        workspace_kind: str = "packet",
        write_targets: list[str] | None = None,
        max_preview_bytes: int = 256 * 1024,
    ) -> FilePreviewResult:
        payload = self._run_editor_core_json(
            [
                "inspect",
                "--repo-root",
                str(self.repo_root),
                "--path",
                relative_path,
                "--workspace-kind",
                workspace_kind,
                "--max-preview-bytes",
                str(max_preview_bytes),
                *self._repeat_write_targets(write_targets or []),
            ]
        )
        return FilePreviewResult(
            relative_path=str(payload["relativePath"]),
            title=str(payload["title"]),
            content=str(payload["content"]),
            size_bytes=self._optional_int(payload.get("sizeBytes")),
            exists_on_disk=bool(payload.get("existsOnDisk", False)),
            is_binary=bool(payload.get("isBinary", False)),
            is_truncated=bool(payload.get("isTruncated", False)),
            modified_time_ns=self._optional_int(payload.get("modifiedTimeNs")),
            can_edit=bool(payload.get("canEdit", False)),
            edit_reason=str(payload.get("editReason", "")),
            is_new_target=bool(payload.get("isNewTarget", False)),
            message=str(payload.get("message", "")),
        )

    def write_repo_text(
        self,
        relative_path: str,
        content: str,
        write_targets: list[str] | None = None,
        expected_modified_time_ns: int | None = None,
        allow_create: bool = False,
    ) -> FileWriteResult:
        args = [
            "save",
            "--repo-root",
            str(self.repo_root),
            "--path",
            relative_path,
            *self._repeat_write_targets(write_targets or []),
        ]
        if expected_modified_time_ns is not None:
            args.extend(["--expected-modified-time-ns", str(expected_modified_time_ns)])
        if allow_create:
            args.append("--allow-create")
        payload = self._run_editor_core_json(args, input_text=content)
        return FileWriteResult(
            relative_path=str(payload["relativePath"]),
            created=bool(payload.get("created", False)),
            size_bytes=int(payload["sizeBytes"]),
            modified_time_ns=self._optional_int(payload.get("modifiedTimeNs")),
            message=str(payload.get("message", "")),
        )

    def search_repo(
        self,
        query: str,
        limit: int = 100,
        include_content: bool = True,
    ) -> RepoSearchResultSet:
        rg_bin = shutil.which("rg")
        if rg_bin is None:
            return RepoSearchResultSet(
                query=query,
                available=False,
                disabled_reason="ripgrep (rg) is not installed.",
                file_hits=[],
                content_hits=[],
            )

        file_hits = self._search_repo_files(rg_bin, query, limit)
        content_hits = self._search_repo_content(rg_bin, query, limit) if include_content else []
        return RepoSearchResultSet(
            query=query,
            available=True,
            disabled_reason="",
            file_hits=file_hits,
            content_hits=content_hits,
        )

    def _run_json(self, args: list[str]) -> Any:
        self.validate_runtime()
        command = [
            self.node_bin,
            str(self.dex_entry),
            *args,
            "--repo-root",
            str(self.repo_root),
            "--json",
        ]
        completed = subprocess.run(
            command,
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            env=os.environ.copy(),
            check=False,
        )

        if completed.returncode != 0:
            raise DexBackendError(self._extract_error(completed.stderr, completed.stdout))

        payload = completed.stdout.strip()
        if not payload:
            raise DexBackendError("Dex CLI returned no JSON payload.")

        try:
            return json.loads(payload)
        except json.JSONDecodeError as exc:
            raise DexBackendError(f"Invalid JSON from Dex CLI: {exc}") from exc

    @staticmethod
    def _extract_error(stderr: str, stdout: str) -> str:
        raw = stderr.strip() or stdout.strip() or "Dex CLI failed."
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return raw

        if isinstance(parsed, dict) and isinstance(parsed.get("error"), str):
            return parsed["error"]
        return raw

    def _resolve_repo_file(self, relative_path: str) -> tuple[Path, str]:
        raw_path = Path(relative_path)
        candidate = raw_path.resolve(strict=False) if raw_path.is_absolute() else (self.repo_root / raw_path).resolve(strict=False)
        try:
            repo_relative = candidate.relative_to(self.repo_root).as_posix()
        except ValueError as exc:
            raise DexBackendError(f"Repo artifact path escapes repo root: {relative_path}") from exc
        return candidate, repo_relative

    def _validate_editor_core(self) -> None:
        if not self.editor_core_bin.exists():
            raise DexBackendError(
                f"Rust editor core not found: {self.editor_core_bin}. Run 'make ui-setup' first."
            )

    def _run_editor_core_json(self, args: list[str], input_text: str | None = None) -> dict[str, Any]:
        self._validate_editor_core()
        completed = subprocess.run(
            [str(self.editor_core_bin), *args],
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            input=input_text,
            env=os.environ.copy(),
            check=False,
        )
        if completed.returncode != 0:
            raise DexBackendError(self._extract_error(completed.stderr, completed.stdout))

        payload = completed.stdout.strip()
        if not payload:
            raise DexBackendError("Rust editor core returned no JSON payload.")
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise DexBackendError(f"Invalid JSON from Rust editor core: {exc}") from exc
        if not isinstance(parsed, dict):
            raise DexBackendError("Rust editor core returned a non-object JSON payload.")
        return parsed

    @staticmethod
    def _optional_int(value: Any) -> int | None:
        return int(value) if value is not None else None

    @staticmethod
    def _repeat_write_targets(write_targets: list[str]) -> list[str]:
        args: list[str] = []
        for target in write_targets:
            args.extend(["--write-target", target])
        return args

    def _search_repo_files(self, rg_bin: str, query: str, limit: int) -> list[RepoSearchHit]:
        completed = subprocess.run(
            [
                rg_bin,
                "--files",
                "--hidden",
                *self._rg_excludes(),
            ],
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            env=os.environ.copy(),
            check=False,
        )
        if completed.returncode != 0:
            raise DexBackendError(self._extract_error(completed.stderr, completed.stdout))

        file_hits: list[RepoSearchHit] = []
        terms = [term for term in query.lower().split() if term]
        for raw_line in completed.stdout.splitlines():
            relative_path = raw_line.strip()
            if not relative_path:
                continue
            _, repo_relative = self._resolve_repo_file(relative_path)
            haystack = repo_relative.lower()
            if terms and not all(term in haystack for term in terms):
                continue
            file_hits.append(
                RepoSearchHit(
                    hit_id=f"file:{repo_relative}",
                    result_kind="file",
                    relative_path=repo_relative,
                    line_number=None,
                    column=None,
                    line_text="",
                    snippet=repo_relative,
                )
            )
            if len(file_hits) >= limit:
                break
        return file_hits

    def _search_repo_content(self, rg_bin: str, query: str, limit: int) -> list[RepoSearchHit]:
        completed = subprocess.run(
            [
                rg_bin,
                "--json",
                "--line-number",
                "--column",
                "--smart-case",
                "--fixed-strings",
                "--hidden",
                query,
                *self._rg_excludes(),
            ],
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            env=os.environ.copy(),
            check=False,
        )
        if completed.returncode not in {0, 1}:
            raise DexBackendError(self._extract_error(completed.stderr, completed.stdout))

        content_hits: list[RepoSearchHit] = []
        for raw_line in completed.stdout.splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                event = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict) or event.get("type") != "match":
                continue
            data = event.get("data")
            if not isinstance(data, dict):
                continue
            path_info = data.get("path")
            if not isinstance(path_info, dict):
                continue
            raw_path = path_info.get("text")
            if not isinstance(raw_path, str) or not raw_path.strip():
                continue
            _, relative_path = self._resolve_repo_file(raw_path)

            lines_payload = data.get("lines")
            line_text = ""
            if isinstance(lines_payload, dict) and isinstance(lines_payload.get("text"), str):
                line_text = lines_payload["text"].rstrip("\n")
            submatches = data.get("submatches")
            column = None
            if isinstance(submatches, list) and submatches:
                first_match = submatches[0]
                if isinstance(first_match, dict) and isinstance(first_match.get("start"), int):
                    column = int(first_match["start"]) + 1
            line_number = self._optional_int(data.get("line_number"))
            content_hits.append(
                RepoSearchHit(
                    hit_id=f"content:{relative_path}:{line_number or 0}:{column or 0}",
                    result_kind="content",
                    relative_path=relative_path,
                    line_number=line_number,
                    column=column,
                    line_text=line_text,
                    snippet=self._build_search_snippet(line_text, column),
                )
            )
            if len(content_hits) >= limit:
                break
        return content_hits

    @staticmethod
    def _build_search_snippet(line_text: str, column: int | None, width: int = 160) -> str:
        if len(line_text) <= width:
            return line_text
        center = max((column or 1) - 1, 0)
        start = max(center - width // 2, 0)
        end = min(start + width, len(line_text))
        if end - start < width:
            start = max(end - width, 0)
        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(line_text) else ""
        return f"{prefix}{line_text[start:end]}{suffix}"

    @staticmethod
    def _rg_excludes() -> list[str]:
        return [
            "-g",
            "!.git/**",
            "-g",
            "!node_modules/**",
            "-g",
            "!dist/**",
            "-g",
            "!.venv/**",
            "-g",
            "!__pycache__/**",
            "-g",
            "!rust/target/**",
        ]

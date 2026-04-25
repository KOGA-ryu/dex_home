from __future__ import annotations

import os
import shutil
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from dex_ui.backend import DexBackendError, DexCliBackend


def _write_editor_core_stub(root: Path) -> Path:
    script = root / "dex-editor-core"
    script.write_text(
        textwrap.dedent(
            """\
            #!/usr/bin/env python3
            import json
            import sys

            def arg_value(name):
                if name not in sys.argv:
                    return None
                index = sys.argv.index(name)
                return sys.argv[index + 1]

            def repeated(name):
                values = []
                index = 0
                while index < len(sys.argv):
                    if sys.argv[index] == name and index + 1 < len(sys.argv):
                        values.append(sys.argv[index + 1])
                        index += 2
                        continue
                    index += 1
                return values

            command = sys.argv[1]
            path = arg_value("--path") or ""
            workspace_kind = arg_value("--workspace-kind") or "packet"
            write_targets = repeated("--write-target")
            if ".." in path:
                print("Repo artifact path escapes repo root", file=sys.stderr)
                raise SystemExit(1)

            if command == "inspect":
                is_binary = path.endswith(".bin")
                is_new = path.endswith("project-brief.md")
                is_truncated = path.endswith("big.txt")
                can_edit = workspace_kind != "decision" and path in write_targets and not is_binary and not is_truncated
                payload = {
                    "relativePath": path,
                    "title": path.rsplit("/", 1)[-1] or path,
                    "content": "" if is_binary or is_new else ("truncated preview" if is_truncated else f"content for {path}"),
                    "sizeBytes": 0 if is_new else (1024 if is_truncated else 24),
                    "existsOnDisk": not is_new,
                    "isBinary": is_binary,
                    "isTruncated": is_truncated,
                    "modifiedTimeNs": None if is_new else 101,
                    "canEdit": can_edit,
                    "editReason": (
                        "Editable write-scope target."
                        if can_edit
                        else (
                            "Truncated previews are read-only in-app."
                            if is_truncated
                            else "Preview only."
                        )
                    ),
                    "isNewTarget": is_new,
                    "message": (
                        "New write-scope target."
                        if is_new
                        else ("Preview truncated." if is_truncated else "Preview ready.")
                    ),
                }
                print(json.dumps(payload))
                raise SystemExit(0)

            if command == "save":
                expected = arg_value("--expected-modified-time-ns")
                allow_create = "--allow-create" in sys.argv
                if path not in write_targets:
                    print("Path is outside the write scope", file=sys.stderr)
                    raise SystemExit(1)
                if expected == "999":
                    print("File save conflict: stale modified time", file=sys.stderr)
                    raise SystemExit(1)
                content = sys.stdin.read()
                payload = {
                    "relativePath": path,
                    "created": allow_create,
                    "sizeBytes": len(content.encode("utf-8")),
                    "modifiedTimeNs": 202,
                    "message": "Saved from stub.",
                }
                print(json.dumps(payload))
                raise SystemExit(0)

            print("Unknown command", file=sys.stderr)
            raise SystemExit(1)
            """
        ),
        encoding="utf-8",
    )
    script.chmod(0o755)
    return script


class BackendArtifactPreviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo_root = Path(self._tmp.name)
        self.dex_entry = self.repo_root / "dist" / "cli" / "main.js"
        self.dex_entry.parent.mkdir(parents=True, exist_ok=True)
        self.dex_entry.write_text("// test entry\n", encoding="utf-8")
        self.editor_core_bin = _write_editor_core_stub(self.repo_root)
        (self.repo_root / ".project_os" / "root").mkdir(parents=True, exist_ok=True)
        (self.repo_root / ".project_os" / "root" / "project_manifest.yaml").write_text(
            "project: dex_home\nsearch token: repo content\n",
            encoding="utf-8",
        )
        (self.repo_root / "notes").mkdir(parents=True, exist_ok=True)
        (self.repo_root / "notes" / "searchable.txt").write_text(
            "repo content lives here\n",
            encoding="utf-8",
        )
        (self.repo_root / ".git").mkdir(parents=True, exist_ok=True)
        (self.repo_root / ".git" / "ignored.txt").write_text("repo content\n", encoding="utf-8")
        (self.repo_root / "node_modules" / "pkg").mkdir(parents=True, exist_ok=True)
        (self.repo_root / "node_modules" / "pkg" / "ignored.js").write_text(
            "repo content\n",
            encoding="utf-8",
        )
        (self.repo_root / "rust" / "target").mkdir(parents=True, exist_ok=True)
        (self.repo_root / "rust" / "target" / "ignored.txt").write_text(
            "repo content\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _backend(self, editor_core_bin: Path | None = None) -> DexCliBackend:
        return DexCliBackend(
            repo_root=self.repo_root,
            node_bin="python3",
            dex_entry=self.dex_entry,
            editor_core_bin=editor_core_bin or self.editor_core_bin,
        )

    def test_read_repo_text_uses_editor_core_payload(self) -> None:
        preview = self._backend().read_repo_text(
            ".project_os/root/project-brief.md",
            workspace_kind="seed",
            write_targets=[".project_os/root/project-brief.md"],
        )

        self.assertEqual(preview.relative_path, ".project_os/root/project-brief.md")
        self.assertFalse(preview.exists_on_disk)
        self.assertTrue(preview.can_edit)
        self.assertTrue(preview.is_new_target)

    def test_read_repo_text_rejects_outside_repo_paths(self) -> None:
        with self.assertRaises(DexBackendError):
            self._backend().read_repo_text("../secret.txt")

    def test_write_repo_text_returns_structured_result(self) -> None:
        result = self._backend().write_repo_text(
            ".project_os/root/project-brief.md",
            "hello",
            write_targets=[".project_os/root/project-brief.md"],
            allow_create=True,
        )

        self.assertEqual(result.relative_path, ".project_os/root/project-brief.md")
        self.assertTrue(result.created)
        self.assertEqual(result.size_bytes, 5)

    def test_read_repo_text_marks_truncated_preview_as_read_only(self) -> None:
        preview = self._backend().read_repo_text(
            "logs/big.txt",
            workspace_kind="packet",
            write_targets=["logs/big.txt"],
        )

        self.assertTrue(preview.is_truncated)
        self.assertFalse(preview.can_edit)
        self.assertEqual(preview.edit_reason, "Truncated previews are read-only in-app.")

    def test_write_repo_text_surfaces_conflicts(self) -> None:
        with self.assertRaises(DexBackendError):
            self._backend().write_repo_text(
                ".project_os/root/project-brief.md",
                "hello",
                write_targets=[".project_os/root/project-brief.md"],
                expected_modified_time_ns=999,
                allow_create=True,
            )

    def test_validate_runtime_requires_editor_core_binary(self) -> None:
        missing = self.repo_root / "missing-editor-core"
        with self.assertRaises(DexBackendError) as exc:
            self._backend(editor_core_bin=missing).validate_runtime()
        self.assertIn("make ui-setup", str(exc.exception))

    def test_backend_prefers_editor_core_env_override(self) -> None:
        env_path = self.repo_root / "env-editor-core"
        env_path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        env_path.chmod(0o755)
        previous = os.environ.get("DEX_UI_EDITOR_CORE_BIN")
        os.environ["DEX_UI_EDITOR_CORE_BIN"] = str(env_path)
        try:
            backend = DexCliBackend(
                repo_root=self.repo_root,
                node_bin="python3",
                dex_entry=self.dex_entry,
            )
            self.assertEqual(backend.editor_core_bin, env_path.resolve())
        finally:
            if previous is None:
                os.environ.pop("DEX_UI_EDITOR_CORE_BIN", None)
            else:
                os.environ["DEX_UI_EDITOR_CORE_BIN"] = previous

    def test_packet_report_builds_expected_cli_args(self) -> None:
        class RecordingBackend(DexCliBackend):
            def __init__(self, repo_root: Path, dex_entry: Path, editor_core_bin: Path) -> None:
                super().__init__(
                    repo_root=repo_root,
                    node_bin="python3",
                    dex_entry=dex_entry,
                    editor_core_bin=editor_core_bin,
                )
                self.recorded_args: list[str] | None = None

            def _run_json(self, args: list[str]):
                self.recorded_args = list(args)
                return {"ok": True}

        backend = RecordingBackend(self.repo_root, self.dex_entry, self.editor_core_bin)
        backend.packet_report(
            "packet-builder-backend",
            "completed",
            "Summary",
            files_changed=[".project_os/managers/backend.md"],
            proof_refs=["python/tests/test_state_controller.py"],
            risks=["Replay risk"],
            escalation="Escalate here",
            from_session=True,
            session_id="session-builder-backend",
        )

        self.assertEqual(
            backend.recorded_args,
            [
                "packet",
                "report",
                "packet-builder-backend",
                "--outcome",
                "completed",
                "--summary",
                "Summary",
                "--from-session",
                "--session-id",
                "session-builder-backend",
                "--file",
                ".project_os/managers/backend.md",
                "--proof",
                "python/tests/test_state_controller.py",
                "--risk",
                "Replay risk",
                "--escalation",
                "Escalate here",
            ],
        )

    @unittest.skipUnless(shutil.which("rg"), "ripgrep is required for repo search tests")
    def test_search_repo_finds_hidden_project_files_and_content_matches(self) -> None:
        file_results = self._backend().search_repo("project_manifest", limit=10)
        content_results = self._backend().search_repo("repo content", limit=10)

        file_paths = [hit.relative_path for hit in file_results.file_hits]
        content_paths = [hit.relative_path for hit in content_results.content_hits]
        self.assertTrue(file_results.available)
        self.assertTrue(content_results.available)
        self.assertIn(".project_os/root/project_manifest.yaml", file_paths)
        self.assertIn(".project_os/root/project_manifest.yaml", content_paths)
        content_hit = next(
            hit for hit in content_results.content_hits if hit.relative_path == ".project_os/root/project_manifest.yaml"
        )
        self.assertEqual(content_hit.line_number, 2)
        self.assertGreaterEqual(content_hit.column or 0, 1)
        self.assertIn("repo content", content_hit.snippet.lower())

    @unittest.skipUnless(shutil.which("rg"), "ripgrep is required for repo search tests")
    def test_search_repo_excludes_generated_directories(self) -> None:
        results = self._backend().search_repo("ignored", limit=20)
        all_paths = [hit.relative_path for hit in results.file_hits + results.content_hits]

        self.assertNotIn(".git/ignored.txt", all_paths)
        self.assertNotIn("node_modules/pkg/ignored.js", all_paths)
        self.assertNotIn("rust/target/ignored.txt", all_paths)

    def test_search_repo_degrades_cleanly_when_rg_is_missing(self) -> None:
        with mock.patch("dex_ui.backend.shutil.which", return_value=None):
            results = self._backend().search_repo("repo content", limit=10)

        self.assertFalse(results.available)
        self.assertIn("ripgrep", results.disabled_reason)
        self.assertEqual(results.file_hits, [])
        self.assertEqual(results.content_hits, [])


if __name__ == "__main__":
    unittest.main()

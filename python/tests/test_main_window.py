from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtTest, QtWidgets

from dex_ui.backend import FilePreviewResult
from dex_ui.hierarchy import RepoSearchHit, RepoSearchResultSet
from dex_ui.main_window import DexMainWindow

from support import sample_control_room_state


class FakeController(QtCore.QObject):
    state_changed = QtCore.Signal(object)
    busy_changed = QtCore.Signal(bool)
    error_occurred = QtCore.Signal(str)
    command_finished = QtCore.Signal(str, object)

    def __init__(self) -> None:
        super().__init__()
        self.actions: list[tuple[str, bool]] = []
        self.active_label = ""

    def refresh(self) -> None:
        return

    def run_action(self, label, operation, refresh_after: bool = True) -> None:
        self.active_label = label
        self.actions.append((label, refresh_after))
        result = operation()
        self.command_finished.emit(label, result)
        self.active_label = ""


class FakeBackend:
    def __init__(self, repo_root: str) -> None:
        self.repo_root = repo_root
        self.calls: list[tuple] = []
        self.active_session_id: str | None = None
        self.bound_session = {
            "id": "session-builder-backend",
            "mode": "execute",
            "status": "running",
            "objective": "Implement session persistence.",
            "repoRoot": repo_root,
            "packetId": "packet-builder-backend",
            "assignmentId": "assignment-builder-backend",
            "hierarchyRole": "builder:session-state",
            "scope": {
                "scopeFrozen": False,
                "selectedFiles": [".project_os/managers/backend.md"],
                "selectedDocs": [".project_os/managers/backend.md"],
            },
        }

    def __getattr__(self, name):
        def _stub(*args, **kwargs):
            self.calls.append((name, *args))
            return {"ok": True}

        return _stub

    def packet_create_from_seed(self, seed_ref: str):
        self.calls.append(("packet_create_from_seed", seed_ref))
        return {"seedRef": seed_ref}

    def packet_start(self, packet_id: str):
        self.calls.append(("packet_start", packet_id))
        return {"packetId": packet_id}

    def session_show(self, session_id: str | None = None):
        self.calls.append(("session_show", session_id))
        return dict(self.bound_session)

    def session_list(self):
        self.calls.append(("session_list",))
        return [dict(self.bound_session)]

    def session_use(self, session_id: str):
        self.calls.append(("session_use", session_id))
        self.active_session_id = session_id
        return {"sessionId": session_id}

    def scope_add(self, *paths: str):
        self.calls.append(("scope_add", *paths))
        files = self.bound_session["scope"]["selectedFiles"]
        for path in paths:
            if path not in files:
                files.append(path)
        return {"paths": list(paths)}

    def scope_remove(self, *paths: str):
        self.calls.append(("scope_remove", *paths))
        files = self.bound_session["scope"]["selectedFiles"]
        for path in paths:
            if path in files:
                files.remove(path)
        return {"paths": list(paths)}

    def scope_freeze(self):
        self.calls.append(("scope_freeze",))
        self.bound_session["scope"]["scopeFrozen"] = True
        return {"scopeFrozen": True}

    def ingest_add(self, file_path: str, mode: str):
        self.calls.append(("ingest_add", file_path, mode))
        docs = self.bound_session["scope"]["selectedDocs"]
        if file_path not in docs:
            docs.append(file_path)
        return {"filePath": file_path, "mode": mode}

    def packet_decide(self, packet_id: str, report_id: str, decider_role: str, decision: str, summary: str):
        self.calls.append(("packet_decide", packet_id, report_id, decider_role, decision, summary))
        return {"packetId": packet_id, "reportId": report_id, "decision": decision}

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
    ):
        self.calls.append(
            (
                "packet_report",
                packet_id,
                outcome,
                summary,
                tuple(files_changed or []),
                tuple(proof_refs or []),
                tuple(risks or []),
                escalation,
                from_session,
                session_id,
            )
        )
        return {
            "packet": {"id": packet_id},
            "assignment": {"id": "assignment-builder-backend"},
            "report": {"id": "report-builder-backend"},
        }

    def launch_terminal_roster(self, specs):
        self.calls.append(("launch_terminal_roster", len(specs)))
        return [{"index": 1, "title": "Root Dex", "profile_name": "Homebrew", "success": True, "message": "ok"}]

    def read_repo_text(
        self,
        relative_path: str,
        workspace_kind: str = "packet",
        write_targets: list[str] | None = None,
        max_preview_bytes: int = 256 * 1024,
    ):
        path = Path(self.repo_root) / relative_path
        write_targets = write_targets or []
        content = ""
        exists_on_disk = path.exists()
        modified_time_ns = None
        if exists_on_disk:
            content = path.read_text(encoding="utf-8", errors="replace")
            modified_time_ns = path.stat().st_mtime_ns
        is_new_target = not exists_on_disk and relative_path in write_targets
        truncated = len(content.encode("utf-8")) > max_preview_bytes
        if truncated:
            content = content[: max_preview_bytes // 2]
        can_edit = workspace_kind != "decision" and relative_path in write_targets and not truncated
        edit_reason = "Editable write-scope target." if can_edit else "Preview only."
        if truncated:
            edit_reason = "Truncated previews are read-only in-app."
        elif workspace_kind == "decision" and relative_path in write_targets:
            edit_reason = "Decision workspaces are read-only."
        return FilePreviewResult(
            relative_path=relative_path,
            title=path.name,
            content=content,
            size_bytes=path.stat().st_size if path.exists() else 0,
            exists_on_disk=exists_on_disk,
            is_binary=False,
            is_truncated=truncated,
            modified_time_ns=modified_time_ns,
            can_edit=can_edit,
            edit_reason=edit_reason,
            is_new_target=is_new_target,
            message="New write-scope target." if is_new_target else ("Preview ready." if not truncated else "Preview truncated."),
        )

    def write_repo_text(
        self,
        relative_path: str,
        content: str,
        write_targets: list[str] | None = None,
        expected_modified_time_ns: int | None = None,
        allow_create: bool = False,
    ):
        self.calls.append(("write_repo_text", relative_path, allow_create))
        path = Path(self.repo_root) / relative_path
        if write_targets is not None and relative_path not in write_targets:
            raise RuntimeError("Path is outside the write scope")
        if path.exists() and expected_modified_time_ns is not None and path.stat().st_mtime_ns != expected_modified_time_ns:
            raise RuntimeError("File save conflict: stale modified time")
        if not path.exists() and not allow_create:
            raise RuntimeError("Cannot create file without allow_create")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return type(
            "FileWriteResult",
            (),
            {
                "relative_path": relative_path,
                "created": allow_create and path.exists(),
                "size_bytes": len(content.encode("utf-8")),
                "modified_time_ns": path.stat().st_mtime_ns,
                "message": "Saved from fake backend.",
                "to_dict": lambda self: {
                    "relative_path": relative_path,
                    "created": allow_create,
                    "size_bytes": len(content.encode("utf-8")),
                    "modified_time_ns": path.stat().st_mtime_ns,
                    "message": "Saved from fake backend.",
                },
            },
        )()

    def search_repo(self, query: str, limit: int = 100, include_content: bool = True):
        self.calls.append(("search_repo", query, limit, include_content))
        terms = [term for term in query.lower().split() if term]
        if len(query.strip()) < 2:
            return RepoSearchResultSet(
                query=query,
                available=True,
                disabled_reason="Type at least 2 characters to search the repo.",
                file_hits=[],
                content_hits=[],
            )

        file_hits: list[RepoSearchHit] = []
        content_hits: list[RepoSearchHit] = []
        root = Path(self.repo_root)
        excluded_parts = {".git", "node_modules", "dist", ".venv", "__pycache__"}

        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            relative_path = path.relative_to(root).as_posix()
            parts = set(path.relative_to(root).parts)
            if parts & excluded_parts:
                continue
            if relative_path.startswith("rust/target/"):
                continue
            if terms and not all(term in relative_path.lower() for term in terms):
                pass
            else:
                file_hits.append(
                    RepoSearchHit(
                        hit_id=f"file:{relative_path}",
                        result_kind="file",
                        relative_path=relative_path,
                        line_number=None,
                        column=None,
                        line_text="",
                        snippet=relative_path,
                    )
                )
            if include_content:
                for line_number, raw_line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                    haystack = raw_line.lower()
                    if query.lower() not in haystack:
                        continue
                    column = haystack.index(query.lower()) + 1
                    content_hits.append(
                        RepoSearchHit(
                            hit_id=f"content:{relative_path}:{line_number}:{column}",
                            result_kind="content",
                            relative_path=relative_path,
                            line_number=line_number,
                            column=column,
                            line_text=raw_line,
                            snippet=raw_line.strip(),
                        )
                    )
                    if len(content_hits) >= limit:
                        break
            if len(file_hits) >= limit and len(content_hits) >= limit:
                break

        return RepoSearchResultSet(
            query=query,
            available=True,
            disabled_reason="",
            file_hits=file_hits[:limit],
            content_hits=content_hits[:limit],
        )


def _seed_repo(root: Path) -> None:
    files = {
        ".project_os/root/project_manifest.yaml": "project: dex_home\n",
        ".project_os/root/roadmap.md": "# roadmap\n",
        ".project_os/managers/ui.md": "# ui manager\n",
        ".project_os/managers/backend.md": "# backend manager\nSearch token: session cockpit evidence\n",
        "notes/search-only.txt": "session cockpit evidence lives here too\n",
        "python/tests/test_hierarchy.py": "print('hierarchy')\n",
        "python/tests/test_main_window.py": "print('window')\n",
        "python/tests/test_state_controller.py": "print('state')\n",
    }
    for relative_path, content in files.items():
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _app() -> QtWidgets.QApplication:
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication([])
    return app


class MainWindowHierarchyTest(unittest.TestCase):
    def setUp(self) -> None:
        _app()
        self._tmp = tempfile.TemporaryDirectory()
        self.repo_root = Path(self._tmp.name)
        _seed_repo(self.repo_root)
        self.backend = FakeBackend(str(self.repo_root))
        self.controller = FakeController()
        self.window = DexMainWindow(self.backend, controller=self.controller)

    def tearDown(self) -> None:
        self.window.close()
        self._tmp.cleanup()

    def _wait_for_search(self) -> None:
        QtTest.QTest.qWait(250)
        QtWidgets.QApplication.processEvents()

    def test_materialize_and_start_buttons_call_backend(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("desktop_reader_session:builder.backend.session_persistence")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertTrue(workspace.materialize_button.isEnabled())
        workspace.materialize_button.click()
        self.assertIn(("packet_create_from_seed", "desktop_reader_session:builder.backend.session_persistence"), self.backend.calls)

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertTrue(workspace.start_button.isEnabled())
        workspace.start_button.click()
        self.assertIn(("packet_start", "packet-ui-manager"), self.backend.calls)

    def test_window_applies_terminal_theme(self) -> None:
        app = QtWidgets.QApplication.instance()
        self.assertIsNotNone(app)
        self.assertEqual(self.window.objectName(), "DexControlRoom")
        self.assertIn("QMainWindow#DexControlRoom", app.styleSheet())
        self.assertEqual(self.window.bottom_tabs.tabText(0), "Events")
        self.assertEqual(self.window.bottom_tabs.tabText(1), "Output / Receipts")
        self.assertEqual(self.window.bottom_tabs.tabText(2), "Terminal")
        self.assertEqual(self.window.bottom_tabs.tabText(3), "Session Controls")
        self.assertEqual(self.window.bottom_tabs.tabText(4), "Launch Results")

    def test_unified_workbench_shell_is_present(self) -> None:
        self.assertIs(self.window.centralWidget().layout().itemAt(0).widget(), self.window.command_strip)
        self.assertEqual(self.window.bottom_dock.windowTitle(), "Tool Dock")
        self.assertEqual(self.window.right_dock.windowTitle(), "Right Dock")
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.tabText(0), "Summary")
        self.assertEqual(self.window.hierarchy_panel.right_tabs.tabText(0), "Inspector")
        self.assertEqual(self.window.hierarchy_panel.right_tabs.tabText(1), "Refs")
        self.assertEqual(self.window.hierarchy_panel.right_tabs.tabText(2), "Mission Control")
        self.assertEqual(self.window.terminal_panel.tabs.count(), 0)

    def test_sidebar_skills_and_automations_open_singleton_workspace_tabs(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.shell_sidebar.skills_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 2)
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.skills_workspace)
        self.assertNotEqual(self.window.hierarchy_panel.right_tabs.currentWidget(), self.window.hierarchy_panel.mission_panel)

        self.window.shell_sidebar.skills_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 2)

        self.window.shell_sidebar.automations_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 3)
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.automations_workspace)
        self.assertNotIn("not wired yet", self.window.statusBar().currentMessage().lower())

        self.window.shell_sidebar.automations_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 3)

    def test_skills_hub_focuses_authoritative_surfaces_and_dispatches_existing_actions(self) -> None:
        state = sample_control_room_state(
            include_reportable=True,
            repo_root=str(self.repo_root),
            active_session_id="session-builder-backend",
        )
        assert state.active_session is not None
        state.active_session["activeAgent"] = "builder"
        state.active_session["outputsByRole"] = {"builder": "builder output"}
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_skills()
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.skills_workspace

        workspace.mission_open_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.right_tabs.currentWidget(), self.window.hierarchy_panel.mission_panel)

        workspace.sessions_open_controls_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.session_controls_widget)

        workspace.sessions_focus_terminal_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.terminal_panel)

        workspace.builders_run_builder_button.click()
        workspace.builders_run_reviewer_button.click()
        workspace.builders_run_stager_button.click()
        workspace.review_compact_button.click()
        QtWidgets.QApplication.processEvents()

        self.assertIn(("agent_run", "builder"), self.backend.calls)
        self.assertIn(("agent_run", "reviewer"), self.backend.calls)
        self.assertIn(("agent_run", "stager"), self.backend.calls)
        self.assertIn(("session_compact",), self.backend.calls)
        self.assertIn("$ agent run builder", self.window.receipts_output.toPlainText())
        self.assertIn("$ session compact", self.window.receipts_output.toPlainText())

    def test_automations_runbooks_dispatch_and_open_related_surfaces(self) -> None:
        state = sample_control_room_state(
            include_reportable=True,
            repo_root=str(self.repo_root),
            active_session_id="session-builder-backend",
        )
        assert state.active_session is not None
        state.active_session["outputsByRole"] = {"builder": "builder output"}
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_automations()
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.automations_workspace

        workspace.runbook_run_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("launch_terminal_roster", 5), self.backend.calls)
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.launch_results_output)

        workspace.runbook_open_related_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.right_tabs.currentWidget(), self.window.hierarchy_panel.mission_panel)

        for index in range(workspace.runbook_list.count()):
            item = workspace.runbook_list.item(index)
            if item.data(QtCore.Qt.UserRole) == "run_builder":
                workspace.runbook_list.setCurrentItem(item)
                break
        QtWidgets.QApplication.processEvents()
        workspace.runbook_open_related_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.session_controls_widget)

        workspace.runbook_run_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("agent_run", "builder"), self.backend.calls)
        self.assertIn("$ agent run builder", self.window.receipts_output.toPlainText())

    def test_special_workspace_palette_commands_open_singleton_tabs(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("open skills")
        QtWidgets.QApplication.processEvents()
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.skills_workspace)

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("open automations")
        QtWidgets.QApplication.processEvents()
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.automations_workspace)

    def test_special_workspace_focus_survives_passive_refresh(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_skills()
        QtWidgets.QApplication.processEvents()
        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.skills_workspace)

        self.window.hierarchy_panel.open_automations()
        QtWidgets.QApplication.processEvents()
        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.automations_workspace)

    def test_sidebar_search_still_focuses_command_strip(self) -> None:
        self.window.show()
        QtWidgets.QApplication.processEvents()

        self.window.shell_sidebar.search_button.click()
        QtWidgets.QApplication.processEvents()

        self.assertTrue(self.window.command_strip.search.hasFocus())
        self.assertTrue(self.window.command_strip.palette_is_open())

    def test_palette_repo_hit_opens_singleton_search_tab_without_changing_preview(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.select_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("project_manifest")
        self.window._apply_repo_search_results(self.backend.search_repo("project_manifest"))
        self.window._refresh_palette_state("project_manifest")
        QtWidgets.QApplication.processEvents()

        repo_item = next(item for item in self.window.command_strip._palette_state.items if item.kind == "repo_file")
        current_entry = self.window.hierarchy_panel.current_context_entry()
        self.assertIsNotNone(current_entry)
        original_key = current_entry.selection.key

        self.window._highlight_palette_item(repo_item)
        QtWidgets.QApplication.processEvents()
        current_entry = self.window.hierarchy_panel.current_context_entry()
        self.assertIsNotNone(current_entry)
        self.assertEqual(current_entry.selection.key, original_key)

        self.window._activate_palette_item(repo_item)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.search_workspace)
        self.assertIn(".project_os/root/project_manifest.yaml", self.window.hierarchy_panel.search_workspace.result_path.text())

    def test_open_search_results_palette_command_opens_search_tab(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("project_manifest")
        self.window._apply_repo_search_results(self.backend.search_repo("project_manifest"))
        self.window._refresh_palette_state("project_manifest")
        QtWidgets.QApplication.processEvents()

        item = next(
            candidate
            for candidate in self.window.command_strip._palette_state.items
            if candidate.command_id == "open_search_results"
        )
        self.window._activate_palette_item(item)
        QtWidgets.QApplication.processEvents()

        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.search_workspace)

    def test_search_workspace_updates_preview_and_open_owner_focuses_files_tab(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("backend.md")
        self.window._apply_repo_search_results(self.backend.search_repo("backend.md"))
        self.window._refresh_palette_state("backend.md")
        QtWidgets.QApplication.processEvents()
        self.window._open_search_tab()
        QtWidgets.QApplication.processEvents()

        search_workspace = self.window.hierarchy_panel.search_workspace
        self.assertIn(".project_os/managers/backend.md", search_workspace.result_path.text())
        self.assertIn("# backend manager", search_workspace.preview.toPlainText())
        self.assertTrue(search_workspace.open_owner_button.isEnabled())

        search_workspace.open_owner_button.click()
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Files")

    def test_unowned_repo_hit_stays_preview_only_in_search_workspace(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("search-only")
        self._wait_for_search()
        self.window._open_search_tab()
        QtWidgets.QApplication.processEvents()

        search_workspace = self.window.hierarchy_panel.search_workspace
        self.assertIn("notes/search-only.txt", search_workspace.result_path.text())
        self.assertFalse(search_workspace.open_owner_button.isEnabled())
        self.assertIn("not owned", search_workspace.open_owner_button.toolTip().lower())

    def test_search_tab_and_selection_survive_passive_refresh(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("project_manifest")
        self._wait_for_search()
        self.window._open_search_tab()
        QtWidgets.QApplication.processEvents()

        selected_before = self.window.hierarchy_panel.current_search_selected_result_id()
        self.assertIsNotNone(selected_before)

        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        self._wait_for_search()
        QtWidgets.QApplication.processEvents()

        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget(), self.window.hierarchy_panel.search_workspace)
        self.assertEqual(self.window.hierarchy_panel.current_search_selected_result_id(), selected_before)
        self.assertEqual(self.window.command_strip.search.text(), "project_manifest")

    def test_reported_and_decision_workspaces_default_to_review(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        packet_workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(packet_workspace.content_tabs.tabText(packet_workspace.content_tabs.currentIndex()), "Review")

        self.window.hierarchy_panel.open_entry("packet-builder-backend:report-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Review")

    def test_packet_report_tab_is_enabled_and_seed_decision_tabs_are_not(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        packet_workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        report_index = packet_workspace.content_tabs.indexOf(packet_workspace.report_tab)
        self.assertTrue(packet_workspace.content_tabs.isTabEnabled(report_index))

        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        self.window.hierarchy_panel.open_entry("desktop_reader_session:builder.ui.desktop_reader_window")
        QtWidgets.QApplication.processEvents()
        seed_workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        seed_report_index = seed_workspace.content_tabs.indexOf(seed_workspace.report_tab)
        self.assertFalse(seed_workspace.content_tabs.isTabEnabled(seed_report_index))

        self.window._apply_state(sample_control_room_state(include_decision=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        self.window.hierarchy_panel.open_entry("packet-builder-backend:report-builder-backend")
        QtWidgets.QApplication.processEvents()
        decision_workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        decision_report_index = decision_workspace.content_tabs.indexOf(decision_workspace.report_tab)
        self.assertFalse(decision_workspace.content_tabs.isTabEnabled(decision_report_index))

    def test_report_workspace_requires_non_empty_summary(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_report("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.report_summary_input.setPlainText("   ")
        QtWidgets.QApplication.processEvents()

        before = list(self.backend.calls)
        self.assertFalse(workspace.report_submit_button.isEnabled())
        workspace.report_submit_button.click()
        self.assertEqual(before, self.backend.calls)
        self.assertIn("non-empty report summary", workspace.report_reason.text())

    def test_report_workspace_defaults_bound_session_checkbox_on(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_report("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        self.assertFalse(workspace.report_session_checkbox.isHidden())
        self.assertTrue(workspace.report_session_checkbox.isChecked())
        self.assertIn("session-builder-backend", workspace.report_header.text())

    def test_report_submission_calls_backend_and_lands_on_review_after_refresh(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_report("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.report_outcome.setCurrentText("escalated")
        workspace.report_summary_input.setPlainText("Builder report summary")
        workspace.report_proof_input.setPlainText("python/tests/test_state_controller.py")
        workspace.report_risks_input.setPlainText("Replay drift")
        workspace.report_escalation_input.setPlainText("Escalate to manager-backend")
        QtWidgets.QApplication.processEvents()

        self.assertTrue(workspace.report_submit_button.isEnabled())
        workspace.report_submit_button.click()
        QtWidgets.QApplication.processEvents()

        self.assertIn(
            (
                "packet_report",
                "packet-builder-backend",
                "escalated",
                "Builder report summary",
                (".project_os/managers/backend.md",),
                ("python/tests/test_state_controller.py",),
                ("Replay drift",),
                "Escalate to manager-backend",
                True,
                "session-builder-backend",
            ),
            self.backend.calls,
        )
        self.assertIn("$ packet report", self.window.receipts_output.toPlainText())

        self.window._apply_state(sample_control_room_state(include_decision=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Review")

    def test_report_draft_survives_passive_refresh(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_report("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.report_outcome.setCurrentText("blocked")
        workspace.report_summary_input.setPlainText("Keep this report draft")
        workspace.report_proof_input.setPlainText("python/tests/test_state_controller.py")
        workspace.report_risks_input.setPlainText("Replay risk")
        workspace.report_escalation_input.setPlainText("Escalate if blocked")
        workspace.report_session_checkbox.setChecked(False)
        QtWidgets.QApplication.processEvents()

        self.window._apply_state(sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.report_outcome.currentText(), "blocked")
        self.assertEqual(workspace.report_summary_input.toPlainText(), "Keep this report draft")
        self.assertEqual(workspace.report_proof_input.toPlainText(), "python/tests/test_state_controller.py")
        self.assertEqual(workspace.report_risks_input.toPlainText(), "Replay risk")
        self.assertEqual(workspace.report_escalation_input.toPlainText(), "Escalate if blocked")
        self.assertFalse(workspace.report_session_checkbox.isChecked())

    def test_packet_workspace_session_tab_shows_bound_session_and_inactive_state(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_session("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Session")
        self.assertIn("session-builder-backend", workspace.session_header.text())
        self.assertEqual(workspace.session_mode_value.text(), "execute")
        self.assertEqual(workspace.session_runtime_status_value.text(), "running")
        self.assertTrue(workspace.session_use_button.isEnabled())
        self.assertFalse(workspace.session_scope_add_button.isEnabled())
        self.assertFalse(workspace.session_scope_freeze_button.isEnabled())
        self.assertIn("Use the bound session before mutating scope", workspace.session_status.text())

    def test_packet_start_lands_on_session_after_refresh(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window._start_packet("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        self.assertIn(("packet_start", "packet-builder-backend"), self.backend.calls)

        self.window._apply_state(
            sample_control_room_state(
                include_reportable=True,
                repo_root=str(self.repo_root),
                active_session_id="session-builder-backend",
            )
        )
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Session")

    def test_use_bound_session_dispatches_session_use_and_focus_terminal_selects_dock(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_session("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        workspace.session_use_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("session_use", "session-builder-backend"), self.backend.calls)

        workspace.session_focus_terminal_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.terminal_panel)

    def test_active_bound_session_enables_scope_mutation_and_routes_receipts(self) -> None:
        state = sample_control_room_state(
            include_reportable=True,
            repo_root=str(self.repo_root),
            active_session_id="session-builder-backend",
        )
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_session("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.session_files_list.setCurrentRow(0)
        QtWidgets.QApplication.processEvents()

        self.assertTrue(workspace.session_scope_add_button.isEnabled())
        self.assertTrue(workspace.session_scope_remove_button.isEnabled())
        self.assertTrue(workspace.session_scope_freeze_button.isEnabled())
        self.assertTrue(workspace.session_ingest_button.isEnabled())

        with mock.patch.object(
            QtWidgets.QFileDialog,
            "getOpenFileName",
            return_value=(str(self.repo_root / ".project_os/root/project_manifest.yaml"), ""),
        ):
            workspace.session_scope_add_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("scope_add", ".project_os/root/project_manifest.yaml"), self.backend.calls)
        self.assertIn("$ scope add", self.window.receipts_output.toPlainText())

        workspace.session_scope_remove_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("scope_remove", ".project_os/managers/backend.md"), self.backend.calls)
        self.assertIn("$ scope rm", self.window.receipts_output.toPlainText())

        workspace.session_scope_freeze_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(("scope_freeze",), self.backend.calls)

        with mock.patch.object(
            self.window,
            "_prompt_ingest_request",
            return_value={"file_path": str(self.repo_root / ".project_os/managers/backend.md"), "mode": "retrieve"},
        ):
            workspace.session_ingest_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertIn(
            ("ingest_add", str(self.repo_root / ".project_os/managers/backend.md"), "retrieve"),
            self.backend.calls,
        )
        self.assertIn("$ ingest add", self.window.receipts_output.toPlainText())

    def test_open_session_palette_command_opens_session_tab_without_mutation(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.select_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("open session")
        QtWidgets.QApplication.processEvents()
        item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(item)
        self.assertEqual(item.command_id, "open_session")

        self.window._activate_palette_item(item)
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Session")
        self.assertNotIn(("session_use", "session-builder-backend"), self.backend.calls)

    def test_packet_session_tab_focus_survives_passive_refresh(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_session("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        self.window._apply_state(sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()

        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Session")

    def test_inline_review_accept_calls_backend(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend:report-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.review_summary_input.setText("Looks good")
        QtWidgets.QApplication.processEvents()
        self.assertTrue(workspace.review_accept_button.isEnabled())
        workspace.review_accept_button.click()

        self.assertIn(
            (
                "packet_decide",
                "packet-builder-backend",
                "report-builder-backend",
                "manager-backend",
                "accept",
                "Looks good",
            ),
            self.backend.calls,
        )

    def test_inline_review_requires_non_empty_summary(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend:report-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.review_summary_input.setText("   ")
        QtWidgets.QApplication.processEvents()
        before = list(self.backend.calls)
        self.assertFalse(workspace.review_accept_button.isEnabled())
        workspace.review_accept_button.click()
        self.assertEqual(before, self.backend.calls)
        self.assertIn("non-empty decision summary", workspace.review_reason.text())

    def test_preview_and_open_workspace_are_distinct(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.select_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 1)
        self.assertIn("packet-ui-manager", self.window.hierarchy_panel.inspector_panel.details.toPlainText())

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 2)
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget().entity_key, "packet-ui-manager")

    def test_command_receipts_route_to_bottom_dock_outputs(self) -> None:
        self.window._handle_command_finished("packet start", {"packetId": "packet-ui-manager"})
        self.assertIn("$ packet start", self.window.receipts_output.toPlainText())
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.receipts_output)

        self.window._handle_command_finished(
            "launch terminals",
            [{"index": 1, "title": "Root Dex", "profile_name": "Homebrew", "success": True, "message": "ok"}],
        )
        self.assertIn("Root Dex", self.window.launch_results_output.toPlainText())
        self.assertEqual(self.window.bottom_tabs.currentWidget(), self.window.launch_results_output)

    def test_entity_workspace_previews_and_pins_artifacts(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project_manifest.yaml")
        self.assertIsNotNone(artifact_item)
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertEqual(workspace.file_tabs.count(), 1)
        self.assertEqual(workspace.file_path_label.text(), ".project_os/root/project_manifest.yaml")
        self.assertIn("project: dex_home", workspace.preview_output.toPlainText())

        workspace._pin_tree_artifact(artifact_item)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(workspace.file_tabs.count(), 2)
        self.assertEqual(workspace.file_tabs.currentWidget().property("artifact_id"), ".project_os/root/project_manifest.yaml")

    def test_workspace_refresh_preserves_pinned_inner_file_tabs(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project_manifest.yaml")
        workspace._pin_tree_artifact(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.file_tabs.count(), 2)
        self.assertIn(".project_os/root/project_manifest.yaml", workspace._pinned_artifact_ids)

    def test_write_scope_file_is_editable_and_save_routes_receipt(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/managers/backend.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertFalse(workspace.preview_output.isReadOnly())
        workspace.preview_output.setPlainText("# backend manager\nupdated\n")
        QtWidgets.QApplication.processEvents()
        self.assertTrue(workspace.file_save_button.isEnabled())

        workspace.file_save_button.click()
        QtWidgets.QApplication.processEvents()

        self.assertIn(("write_repo_text", ".project_os/managers/backend.md", False), self.backend.calls)
        self.assertIn("$ file save", self.window.receipts_output.toPlainText())
        self.assertIn("updated", (self.repo_root / ".project_os/managers/backend.md").read_text(encoding="utf-8"))

    def test_missing_write_target_opens_as_new_file_and_saves(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-root")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project-brief.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertIn("[new]", workspace.file_path_label.text())
        self.assertFalse(workspace.preview_output.isReadOnly())
        workspace.preview_output.setPlainText("brief\n")
        QtWidgets.QApplication.processEvents()
        workspace.file_save_button.click()
        QtWidgets.QApplication.processEvents()

        self.assertTrue((self.repo_root / ".project_os/root/project-brief.md").exists())
        self.assertNotIn("[new]", workspace.file_path_label.text())

    def test_proof_only_file_stays_preview_only(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project_manifest.yaml")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertTrue(workspace.preview_output.isReadOnly())
        self.assertFalse(workspace.file_save_button.isEnabled())

    def test_decision_workspace_files_are_read_only(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend:report-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/managers/backend.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertTrue(workspace.preview_output.isReadOnly())
        self.assertFalse(workspace.file_save_button.isEnabled())
        self.assertIn("Decision workspaces are read-only", workspace.file_status.text())

    def test_dirty_editor_survives_passive_refresh_and_detects_disk_conflict(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/managers/backend.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        workspace.preview_output.setPlainText("# backend manager\ndirty edit\n")
        QtWidgets.QApplication.processEvents()
        self.window._apply_state(sample_control_room_state(include_decision=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertIn("dirty edit", workspace.preview_output.toPlainText())

        (self.repo_root / ".project_os/managers/backend.md").write_text("# backend manager\nexternal\n", encoding="utf-8")
        self.window._apply_state(sample_control_room_state(include_decision=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertIn("Disk conflict", workspace.file_status.text())
        self.assertFalse(workspace.file_save_button.isEnabled())

    def test_file_linked_receipts_populate_changed_files_bucket(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        self.window._handle_command_finished(
            "packet report",
            {
                "packetId": "packet-ui-manager",
                "filesChanged": [str(self.repo_root / ".project_os/managers/ui.md")],
            },
        )
        QtWidgets.QApplication.processEvents()

        changed_items = [
            workspace.changed_list.item(index).data(QtCore.Qt.UserRole)
            for index in range(workspace.changed_list.count())
        ]
        self.assertIn(".project_os/managers/ui.md", changed_items)

    def test_saved_edit_populates_review_diff_before_and_after(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/managers/backend.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        workspace.preview_output.setPlainText("# backend manager updated\nreview diff\n")
        QtWidgets.QApplication.processEvents()
        workspace.file_save_button.click()
        QtWidgets.QApplication.processEvents()

        workspace.focus_review()
        QtWidgets.QApplication.processEvents()

        self.assertIn(".project_os/managers/backend.md", workspace.review_meta.text())
        self.assertEqual(workspace.review_tabs.tabText(workspace.review_tabs.currentIndex()), "Diff")
        self.assertIn("--- a/.project_os/managers/backend.md", workspace.review_diff_output.toPlainText())
        self.assertIn("-# backend manager", workspace.review_diff_output.toPlainText())
        self.assertIn("+# backend manager updated", workspace.review_diff_output.toPlainText())
        self.assertIn("# backend manager\n", workspace.review_before_output.toPlainText())
        self.assertIn("review diff", workspace.review_after_output.toPlainText())

    def test_created_write_target_shows_creation_diff_in_review(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-root")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project-brief.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        workspace.preview_output.setPlainText("brief\ncreated here\n")
        QtWidgets.QApplication.processEvents()
        workspace.file_save_button.click()
        QtWidgets.QApplication.processEvents()

        workspace.focus_review()
        QtWidgets.QApplication.processEvents()

        self.assertIn("Captured change: created in-app", workspace.review_meta.text())
        self.assertIn("+++ b/.project_os/root/project-brief.md", workspace.review_diff_output.toPlainText())
        self.assertIn("+brief", workspace.review_diff_output.toPlainText())
        self.assertEqual(workspace.review_before_output.toPlainText(), "")
        self.assertIn("created here", workspace.review_after_output.toPlainText())

    def test_receipt_only_change_falls_back_without_local_diff(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()

        self.window._handle_command_finished(
            "packet report",
            {
                "packetId": "packet-ui-manager",
                "filesChanged": [str(self.repo_root / ".project_os/managers/ui.md")],
            },
        )
        QtWidgets.QApplication.processEvents()

        for index in range(workspace.changed_list.count()):
            item = workspace.changed_list.item(index)
            if item.data(QtCore.Qt.UserRole) == ".project_os/managers/ui.md":
                workspace.changed_list.setCurrentItem(item)
                break
        QtWidgets.QApplication.processEvents()

        self.assertIn("No in-app diff available", workspace.review_diff_output.toPlainText())
        self.assertIn("# ui manager", workspace.review_after_output.toPlainText())

    def test_truncated_existing_file_is_preview_only(self) -> None:
        oversized = self.repo_root / ".project_os/root/project-brief.md"
        oversized.parent.mkdir(parents=True, exist_ok=True)
        oversized.write_text("A" * (300 * 1024), encoding="utf-8")

        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-root")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        artifact_item = self._find_artifact_item(workspace, ".project_os/root/project-brief.md")
        workspace.artifact_tree.setCurrentItem(artifact_item)
        QtWidgets.QApplication.processEvents()

        self.assertTrue(workspace.preview_output.isReadOnly())
        self.assertFalse(workspace.file_save_button.isEnabled())
        self.assertIn("Truncated previews are read-only in-app.", workspace.file_status.text())

    def test_command_palette_shortcut_and_sidebar_search_focus_the_strip(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()

        QtTest.QTest.keyClick(self.window, QtCore.Qt.Key_K, QtCore.Qt.MetaModifier)
        QtWidgets.QApplication.processEvents()
        self.assertTrue(self.window.command_strip.search.hasFocus())
        self.assertTrue(self.window.command_strip.palette_is_open())

        self.window.shell_sidebar.search_button.click()
        QtWidgets.QApplication.processEvents()
        self.assertTrue(self.window.command_strip.search.hasFocus())
        self.assertTrue(self.window.command_strip.palette_is_open())

    def test_palette_highlight_previews_without_opening_and_enter_opens_workspace(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("packet-ui-manager")
        QtWidgets.QApplication.processEvents()

        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 1)
        current_item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(current_item)
        self.assertEqual(current_item.kind, "work_item")
        self.assertIn("packet-ui-manager", self.window.hierarchy_panel.inspector_panel.details.toPlainText())

        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.count(), 2)
        self.assertEqual(self.window.hierarchy_panel.workspace_tabs.currentWidget().entity_key, "packet-ui-manager")

    def test_palette_artifact_activation_opens_workspace_and_previews_file(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("project_manifest.yaml")
        QtWidgets.QApplication.processEvents()

        item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(item)
        self.assertEqual(item.kind, "artifact")

        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, item.entity_key)
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Files")
        self.assertEqual(workspace.file_path_label.text(), ".project_os/root/project_manifest.yaml")
        self.assertIn("project: dex_home", workspace.preview_output.toPlainText())

    def test_palette_command_dispatch_and_disabled_reason(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window.hierarchy_panel.open_entry("packet-ui-manager")
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("start packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        start_item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(start_item)
        self.assertEqual(start_item.command_id, "start")
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        self.assertIn(("packet_start", "packet-ui-manager"), self.backend.calls)

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("accept packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        disabled_item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(disabled_item)
        self.assertEqual(disabled_item.command_id, "accept")
        before = list(self.backend.calls)
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()
        self.assertEqual(before, self.backend.calls)
        self.assertIn("Only reported packets", self.window.command_strip.palette_footer.text())

    def test_palette_accept_opens_review_workspace_without_dispatching(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("accept packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(item)
        self.assertEqual(item.command_id, "accept")

        before = list(self.backend.calls)
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()

        self.assertEqual(before, self.backend.calls)
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Review")
        self.assertEqual(workspace.review_intent.text(), "Selected action: accept")

    def test_palette_report_opens_report_workspace_without_dispatching(self) -> None:
        state = sample_control_room_state(include_reportable=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()

        self.window._focus_command_palette()
        self.window.command_strip.search.setText("report packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        item = self.window.command_strip.current_palette_item()
        self.assertIsNotNone(item)
        self.assertEqual(item.command_id, "report")

        before = list(self.backend.calls)
        QtTest.QTest.keyClick(self.window.command_strip.search, QtCore.Qt.Key_Return)
        QtWidgets.QApplication.processEvents()

        self.assertEqual(before, self.backend.calls)
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.content_tabs.tabText(workspace.content_tabs.currentIndex()), "Report")

    def test_review_draft_survives_passive_refresh(self) -> None:
        state = sample_control_room_state(include_decision=True, repo_root=str(self.repo_root))
        self.window._apply_state(state)
        QtWidgets.QApplication.processEvents()

        self.window.hierarchy_panel.open_entry("packet-builder-backend")
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        workspace.review_summary_input.setText("Keep this draft")
        QtWidgets.QApplication.processEvents()

        self.window._apply_state(sample_control_room_state(include_decision=True, repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()
        workspace = self.window.hierarchy_panel.workspace_tabs.currentWidget()
        self.assertEqual(workspace.review_summary_input.text(), "Keep this draft")

    def test_palette_refresh_preserves_query_and_highlight(self) -> None:
        state = sample_control_room_state(repo_root=str(self.repo_root))
        self.window._apply_state(state)
        self.window.show()
        QtWidgets.QApplication.processEvents()
        self.window._focus_command_palette()
        self.window.command_strip.search.setText("packet-ui-manager")
        QtWidgets.QApplication.processEvents()
        first_item = self.window.command_strip.current_palette_item()

        self.window._apply_state(sample_control_room_state(repo_root=str(self.repo_root)))
        QtWidgets.QApplication.processEvents()

        self.assertEqual(self.window.command_strip.search.text(), "packet-ui-manager")
        self.assertTrue(self.window.command_strip.palette_is_open())
        self.assertEqual(self.window.command_strip.current_palette_item().item_id, first_item.item_id)

    def _find_artifact_item(self, workspace, artifact_id: str):
        iterator = QtWidgets.QTreeWidgetItemIterator(workspace.artifact_tree)
        while iterator.value():
            item = iterator.value()
            if item.data(0, QtCore.Qt.UserRole) == artifact_id:
                return item
            iterator += 1
        return None


if __name__ == "__main__":
    unittest.main()

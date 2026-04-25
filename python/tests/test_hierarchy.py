from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6 import QtWidgets

from dex_ui.hierarchy import (
    build_automation_workspace_state,
    ArtifactChangeRecord,
    RepoSearchHit,
    RepoSearchResultSet,
    ReportDraftState,
    ThreadReceipt,
    build_skills_workspace_state,
    build_search_workspace_state,
    build_inspector_state,
    build_default_terminal_roster,
    build_hierarchy_control_room_state,
    build_packet_session_state,
    build_report_workspace_state,
    build_review_workspace_state,
    build_workspace_tab_state,
    describe_hierarchy_actions,
    derive_workspace_artifacts,
    render_terminal_startup_brief,
)
from dex_ui.panels.hierarchy_panel import MissionControlPanel
from dex_ui.state import ControlRoomState

from support import sample_control_room_state, sample_project_status


class HierarchyStateTest(unittest.TestCase):
    def test_builds_expected_lanes_and_entries(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )

        lane_labels = [lane.label for lane in state.lanes[:4]]
        self.assertEqual(lane_labels, ["Root", "UI Manager", "Backend Manager", "Builders"])

        builders = next(lane for lane in state.lanes if lane.lane_id == "builders")
        builder_keys = [entry.selection.key for entry in builders.entries]
        self.assertIn("desktop_reader_session:builder.ui.desktop_reader_window", builder_keys)
        self.assertIn("desktop_reader_session:builder.backend.session_persistence", builder_keys)

        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-ui-manager")
        self.assertEqual(packet_entry.kind, "packet")
        self.assertEqual(packet_entry.state, "ready")

    def test_workspace_and_inspector_mapping_are_deterministic(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        workspace = build_workspace_tab_state(
            state,
            packet_entry,
            [
                ThreadReceipt(
                    receipt_id="packet report:0",
                    entity_key="packet-builder-backend",
                    kind="command",
                    title="packet report",
                    body="packet=packet-builder-backend | files=1",
                    files_changed=["/Users/kogaryu/dev/dex_home/.project_os/managers/backend.md"],
                )
            ],
        )
        self.assertEqual(workspace.entity_key, "packet-builder-backend")
        self.assertEqual(workspace.workspace_kind, "packet")
        self.assertIn("Recent receipts", workspace.diff_text)
        self.assertIn(".project_os/managers/backend.md", workspace.changed_artifact_ids)
        self.assertGreater(len(workspace.artifact_tree), 0)

        inspector = build_inspector_state(state, packet_entry, "workspace")
        self.assertEqual(inspector.entity_key, "packet-builder-backend")
        self.assertEqual(inspector.source_mode, "workspace")
        self.assertIn("Packet: packet-builder-backend", inspector.detail_payload)

    def test_artifact_derivation_filters_to_repo_files_and_prefers_receipt_changes(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        receipts = [
            ThreadReceipt(
                receipt_id="packet report:1",
                entity_key="packet-builder-backend",
                kind="command",
                title="packet report",
                body="packet=packet-builder-backend | files=1",
                files_changed=[
                    "/Users/kogaryu/dev/dex_home/.project_os/managers/backend.md",
                    "/tmp/not-in-repo.txt",
                ],
            )
        ]
        artifacts, tree, changed_ids = derive_workspace_artifacts(state, packet_entry, receipts)

        relative_paths = [artifact.relative_path for artifact in artifacts]
        self.assertIn(".project_os/managers/backend.md", relative_paths)
        self.assertIn("python/tests/test_state_controller.py", relative_paths)
        self.assertNotIn("session/state_machine", relative_paths)
        self.assertEqual(changed_ids, [".project_os/managers/backend.md"])
        self.assertIn("Changed Files", [node.label for node in tree])

    def test_search_workspace_ownership_prefers_active_open_packet_owner_and_leaves_unowned_paths_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp)
            (repo_root / ".project_os" / "root").mkdir(parents=True, exist_ok=True)
            (repo_root / ".project_os" / "root" / "project_manifest.yaml").write_text("project: dex_home\n", encoding="utf-8")
            (repo_root / ".project_os" / "managers").mkdir(parents=True, exist_ok=True)
            (repo_root / ".project_os" / "managers" / "backend.md").write_text("# backend manager\n", encoding="utf-8")
            (repo_root / "python" / "tests").mkdir(parents=True, exist_ok=True)
            (repo_root / "python" / "tests" / "test_state_controller.py").write_text("print('state')\n", encoding="utf-8")
            (repo_root / "notes").mkdir(parents=True, exist_ok=True)
            (repo_root / "notes" / "search-only.txt").write_text("orphan\n", encoding="utf-8")
            state = build_hierarchy_control_room_state(
                sample_project_status(include_reportable=True, repo_root=str(repo_root)),
                ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
            )
            results = RepoSearchResultSet(
                query="backend",
                available=True,
                disabled_reason="",
                file_hits=[
                    RepoSearchHit(
                        hit_id="file:.project_os/managers/backend.md",
                        result_kind="file",
                        relative_path=".project_os/managers/backend.md",
                        line_number=None,
                        column=None,
                        line_text="",
                        snippet=".project_os/managers/backend.md",
                    ),
                    RepoSearchHit(
                        hit_id="file:notes/search-only.txt",
                        result_kind="file",
                        relative_path="notes/search-only.txt",
                        line_number=None,
                        column=None,
                        line_text="",
                        snippet="notes/search-only.txt",
                    ),
                ],
                content_hits=[],
            )

            search_state = build_search_workspace_state(
                state,
                results,
                open_entity_keys=["packet-builder-backend"],
                active_entity_key="packet-builder-backend",
            )

            owned_hit = next(hit for hit in search_state.file_hits if hit.relative_path == ".project_os/managers/backend.md")
            unowned_hit = next(hit for hit in search_state.file_hits if hit.relative_path == "notes/search-only.txt")
            self.assertIn("packet-builder-backend", owned_hit.owner_entity_keys)
            self.assertEqual(owned_hit.preferred_owner_entity_key, "packet-builder-backend")
            self.assertEqual(unowned_hit.owner_entity_keys, [])
            self.assertIsNone(unowned_hit.preferred_owner_entity_key)

    def test_missing_write_target_is_kept_editable_for_packet_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp)
            (repo_root / ".project_os/root").mkdir(parents=True, exist_ok=True)
            (repo_root / ".project_os/root/project_manifest.yaml").write_text("manifest: test\n", encoding="utf-8")
            state = build_hierarchy_control_room_state(
                sample_project_status(repo_root=str(repo_root)),
                ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
            )
            packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-root")
            artifacts, _, _ = derive_workspace_artifacts(state, packet_entry)
            target = next(artifact for artifact in artifacts if artifact.relative_path == ".project_os/root/project-brief.md")
            self.assertFalse(target.exists_on_disk)
            self.assertTrue(target.is_new_target)
            self.assertTrue(target.is_editable)

    def test_decision_workspace_artifacts_stay_read_only(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        decision_entry = next(entry for entry in state.lane_entries if entry.kind == "decision")
        artifacts, _, _ = derive_workspace_artifacts(state, decision_entry)
        self.assertTrue(artifacts)
        self.assertTrue(all(not artifact.is_editable for artifact in artifacts))

    def test_action_availability_matches_seed_packet_and_decision_states(self) -> None:
        ready_state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        ready_seed = next(
            entry
            for entry in ready_state.lane_entries
            if entry.selection.key == "desktop_reader_session:builder.backend.session_persistence"
        )
        seed_actions = describe_hierarchy_actions(ready_state, ready_seed)
        self.assertTrue(seed_actions.materialize_enabled)
        self.assertFalse(seed_actions.start_enabled)

        ready_packet = next(entry for entry in ready_state.lane_entries if entry.packet_id == "packet-ui-manager")
        packet_actions = describe_hierarchy_actions(ready_state, ready_packet)
        self.assertTrue(packet_actions.start_enabled)
        self.assertFalse(packet_actions.decide_enabled)

        decision_state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        decision_entry = next(entry for entry in decision_state.lane_entries if entry.kind == "decision")
        decision_actions = describe_hierarchy_actions(decision_state, decision_entry)
        self.assertTrue(decision_actions.decide_enabled)
        self.assertEqual(decision_actions.decision_decider_role, "manager-backend")

    def test_review_workspace_state_uses_report_assignment_and_proof_context(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        review_state = build_review_workspace_state(
            state,
            packet_entry,
            changed_artifact_ids=[".project_os/managers/backend.md"],
        )
        self.assertEqual(review_state.packet_id, "packet-builder-backend")
        self.assertEqual(review_state.report_id, "report-builder-backend")
        self.assertEqual(review_state.assignment_id, "assignment-builder-backend")
        self.assertEqual(review_state.attempt, 1)
        self.assertEqual(review_state.expected_decider_role, "manager-backend")
        self.assertIn("python/tests/test_state_controller.py", review_state.proof_refs)
        self.assertIn("Persistence replay edge cases need confirmation.", review_state.risks)
        self.assertEqual(review_state.changed_artifact_ids, [".project_os/managers/backend.md"])
        self.assertTrue(review_state.can_accept)
        self.assertTrue(review_state.can_reject)
        self.assertFalse(review_state.is_read_only)

    def test_report_workspace_state_uses_active_assignment_session_and_changes(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_reportable=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        report_state = build_report_workspace_state(
            state,
            packet_entry,
            changed_artifact_ids=[".project_os/managers/backend.md"],
        )

        self.assertEqual(report_state.packet_id, "packet-builder-backend")
        self.assertEqual(report_state.assignment_id, "assignment-builder-backend")
        self.assertEqual(report_state.session_id, "session-builder-backend")
        self.assertTrue(report_state.is_reportable)
        self.assertEqual(report_state.status_text, "Ready to submit packet report.")
        self.assertEqual(report_state.outcome, "completed")
        self.assertIn("python/tests/test_state_controller.py", report_state.proof_refs)
        self.assertEqual(report_state.changed_artifact_ids, [".project_os/managers/backend.md"])
        self.assertTrue(report_state.include_bound_session_available)
        self.assertTrue(report_state.include_bound_session_checked)

    def test_packet_session_state_uses_bound_session_details_and_active_dex_session(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_reportable=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        session_state = build_packet_session_state(
            state,
            packet_entry,
            bound_session_details={
                "session-builder-backend": {
                    "id": "session-builder-backend",
                    "mode": "execute",
                    "status": "running",
                    "hierarchyRole": "builder:session-state",
                    "scope": {
                        "scopeFrozen": False,
                        "selectedFiles": [".project_os/managers/backend.md"],
                        "selectedDocs": [".project_os/managers/backend.md"],
                    },
                }
            },
            active_session_id="session-builder-backend",
        )

        self.assertEqual(session_state.packet_id, "packet-builder-backend")
        self.assertEqual(session_state.assignment_id, "assignment-builder-backend")
        self.assertEqual(session_state.session_id, "session-builder-backend")
        self.assertEqual(session_state.session_mode, "execute")
        self.assertEqual(session_state.session_status, "running")
        self.assertEqual(session_state.hierarchy_role, "builder:session-state")
        self.assertTrue(session_state.is_bound_session_present)
        self.assertTrue(session_state.is_active_dex_session)
        self.assertTrue(session_state.can_focus_terminal)
        self.assertTrue(session_state.can_mutate_scope)
        self.assertFalse(session_state.can_use_session)
        self.assertEqual(session_state.selected_files, [".project_os/managers/backend.md"])
        self.assertEqual(session_state.selected_docs, [".project_os/managers/backend.md"])

    def test_packet_session_state_without_active_dex_session_stays_read_only_for_scope_mutation(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_reportable=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        session_state = build_packet_session_state(
            state,
            packet_entry,
            bound_session_details={
                "session-builder-backend": {
                    "id": "session-builder-backend",
                    "mode": "execute",
                    "status": "running",
                    "scope": {"scopeFrozen": False, "selectedFiles": [], "selectedDocs": []},
                }
            },
            active_session_id=None,
        )

        self.assertTrue(session_state.is_bound_session_present)
        self.assertFalse(session_state.is_active_dex_session)
        self.assertTrue(session_state.can_use_session)
        self.assertFalse(session_state.can_mutate_scope)
        self.assertIn("Use the bound session", session_state.disabled_reason)

    def test_packet_session_state_without_bound_session_requires_packet_start(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-ui-manager")
        session_state = build_packet_session_state(state, packet_entry, bound_session_details={}, active_session_id=None)
        self.assertFalse(session_state.is_bound_session_present)
        self.assertFalse(session_state.can_use_session)
        self.assertFalse(session_state.can_mutate_scope)
        self.assertIn("Start this packet", session_state.disabled_reason)

    def test_seed_and_decision_do_not_expose_live_packet_session_state(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        seed_entry = next(entry for entry in state.lane_entries if entry.kind == "seed")
        decision_entry = next(entry for entry in state.lane_entries if entry.kind == "decision")
        seed_session = build_packet_session_state(state, seed_entry)
        decision_session = build_packet_session_state(state, decision_entry)

        self.assertFalse(seed_session.is_bound_session_present)
        self.assertFalse(decision_session.is_bound_session_present)
        self.assertIn("Only packet workspaces", seed_session.disabled_reason)
        self.assertIn("Only packet workspaces", decision_session.disabled_reason)

    def test_skills_workspace_state_derives_sections_and_builder_enablement(self) -> None:
        state = sample_control_room_state(
            include_reportable=True,
            repo_root="/Users/kogaryu/dev/dex_home",
            active_session_id="session-builder-backend",
        )
        assert state.active_session is not None
        state.active_session["activeAgent"] = "builder"
        state.active_session["outputsByRole"] = {"builder": "builder output"}
        state.approvals = [
            {
                "resolutionStatus": "pending",
                "request": {"id": "approval-1", "summary": "Approve session persistence"},
            }
        ]
        state.snapshots = [{"id": "snapshot-1", "kind": "snapshot", "name": "after-builder"}]
        state.budget = {"total": {"estimatedCostUsd": "1.23"}}

        skills_state = build_skills_workspace_state(state)
        builder_actions = {action.action_id: action for action in skills_state.builders.quick_actions}
        review_actions = {action.action_id: action for action in skills_state.review_stage.quick_actions}

        self.assertIn("dex_home", "\n".join(skills_state.mission_control.summary_lines))
        self.assertIn("Implement session persistence.", "\n".join(skills_state.sessions.summary_lines))
        self.assertTrue(builder_actions["run_builder"].enabled)
        self.assertTrue(builder_actions["run_reviewer"].enabled)
        self.assertTrue(builder_actions["run_stager"].enabled)
        self.assertTrue(review_actions["compact_active_session"].enabled)

    def test_automation_workspace_state_matches_hierarchy_and_builder_output_law(self) -> None:
        empty_state = ControlRoomState(
            hierarchy=None,
            hierarchy_error=None,
            dex_state={},
            sessions=[],
            active_session=None,
            bound_session_details={},
            packs=[],
            approvals=[],
            snapshots=[],
            budget=None,
            events=[],
        )
        empty_workspace = build_automation_workspace_state(empty_state)
        empty_runbooks = {runbook.action_id: runbook for runbook in empty_workspace.runbooks}
        self.assertFalse(empty_runbooks["launch_default_dex_roster"].enabled)

        execute_state = sample_control_room_state(
            include_reportable=True,
            repo_root="/Users/kogaryu/dev/dex_home",
            active_session_id="session-builder-backend",
        )
        assert execute_state.active_session is not None
        execute_state.active_session["outputsByRole"] = {"builder": "builder output"}
        workspace = build_automation_workspace_state(execute_state)
        runbooks = {runbook.action_id: runbook for runbook in workspace.runbooks}

        self.assertTrue(runbooks["launch_default_dex_roster"].enabled)
        self.assertTrue(runbooks["run_builder"].enabled)
        self.assertTrue(runbooks["run_reviewer"].enabled)
        self.assertTrue(runbooks["run_stager"].enabled)
        self.assertTrue(runbooks["compact_active_session"].enabled)

    def test_non_packet_report_workspace_state_is_read_only(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        seed_entry = next(entry for entry in state.lane_entries if entry.kind == "seed")
        report_state = build_report_workspace_state(state, seed_entry)
        self.assertFalse(report_state.is_reportable)
        self.assertIn("Only packet workspaces", report_state.disabled_reason)

    def test_report_draft_overrides_defaults_in_workspace_state(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_reportable=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        workspace = build_workspace_tab_state(
            state,
            packet_entry,
            report_draft=ReportDraftState(
                outcome="blocked",
                summary="Keep this builder draft",
                proof_refs=["proof:a"],
                risks=["risk:a"],
                escalation="Escalate here",
                include_bound_session_checked=False,
            ),
        )

        self.assertEqual(workspace.report_state.outcome, "blocked")
        self.assertEqual(workspace.report_state.summary, "Keep this builder draft")
        self.assertEqual(workspace.report_state.proof_refs, ["proof:a"])
        self.assertEqual(workspace.report_state.risks, ["risk:a"])
        self.assertEqual(workspace.report_state.escalation, "Escalate here")
        self.assertFalse(workspace.report_state.include_bound_session_checked)

    def test_local_artifact_changes_are_prioritized_in_workspace_and_review_state(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(include_decision=True),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-builder-backend")
        workspace = build_workspace_tab_state(
            state,
            packet_entry,
            [
                ThreadReceipt(
                    receipt_id="file save:0",
                    entity_key="packet-builder-backend",
                    kind="command",
                    title="file save",
                    body="packet=packet-builder-backend | files=1",
                    files_changed=["/Users/kogaryu/dev/dex_home/.project_os/managers/backend.md"],
                )
            ],
            artifact_changes={
                ".project_os/managers/backend.md": ArtifactChangeRecord(
                    artifact_id=".project_os/managers/backend.md",
                    relative_path=".project_os/managers/backend.md",
                    before_text="# backend manager\n",
                    after_text="# backend manager\nupdated\n",
                    before_exists_on_disk=True,
                    after_exists_on_disk=True,
                    before_modified_time_ns=100,
                    after_modified_time_ns=200,
                    created=False,
                    diff_unavailable_reason=None,
                )
            },
        )

        self.assertEqual(workspace.changed_artifact_ids[0], ".project_os/managers/backend.md")
        self.assertIn(".project_os/managers/backend.md", workspace.artifact_changes)
        self.assertIn(".project_os/managers/backend.md", workspace.review_state.artifact_changes)
        self.assertEqual(
            workspace.review_state.artifact_changes[".project_os/managers/backend.md"].after_text,
            "# backend manager\nupdated\n",
        )

    def test_non_reported_packet_review_state_is_read_only(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        packet_entry = next(entry for entry in state.lane_entries if entry.packet_id == "packet-ui-manager")
        review_state = build_review_workspace_state(state, packet_entry)
        self.assertTrue(review_state.is_read_only)
        self.assertFalse(review_state.can_accept)
        self.assertIn("No completion report", review_state.disabled_reason)

    def test_terminal_roster_and_brief_are_deterministic(self) -> None:
        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        roster = build_default_terminal_roster(state, 5)
        self.assertEqual(
            [entry.profile_name for entry in roster],
            ["Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        brief = render_terminal_startup_brief(roster[0])
        self.assertIn("Dex Hat: Root Dex", brief)
        self.assertIn("Repo: /Users/kogaryu/dev/dex_home", brief)
        self.assertIn("Read first:", brief)
        self.assertIn("Non-goals:", brief)

    def test_mission_control_default_roster_uses_distinct_hat_defaults(self) -> None:
        app = QtWidgets.QApplication.instance()
        if app is None:
            app = QtWidgets.QApplication([])

        state = build_hierarchy_control_room_state(
            sample_project_status(),
            ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
        )
        panel = MissionControlPanel()
        try:
            panel.update_state(state)
            QtWidgets.QApplication.processEvents()

            hats = []
            for row in range(panel.table.rowCount()):
                combo = panel.table.cellWidget(row, 1)
                self.assertIsInstance(combo, QtWidgets.QComboBox)
                hats.append(combo.currentData())
            self.assertEqual(
                hats,
                ["root", "manager-ui", "manager-backend", "builder-ui", "verifier"],
            )
        finally:
            panel.close()


if __name__ == "__main__":
    unittest.main()

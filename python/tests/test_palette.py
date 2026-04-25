from __future__ import annotations

import unittest

from dex_ui.hierarchy import RepoSearchHit, RepoSearchResultSet, ThreadReceipt
from dex_ui.palette import OpenWorkspaceDescriptor, build_command_palette_state

from support import sample_control_room_state


class CommandPaletteStateTest(unittest.TestCase):
    def test_palette_items_are_deterministic_and_include_context_commands(self) -> None:
        state = sample_control_room_state()
        packet_entry = next(entry for entry in state.hierarchy.lane_entries if entry.packet_id == "packet-ui-manager")
        palette = build_command_palette_state(
            state,
            "start",
            packet_entry,
            [OpenWorkspaceDescriptor(tab_id="summary", title="Summary", entity_key=None)],
            [],
        )

        start_item = next(item for item in palette.items if item.command_id == "start")
        self.assertTrue(start_item.enabled)
        self.assertEqual(start_item.entity_key, "packet-ui-manager")

        accept_item = next(item for item in build_command_palette_state(
            state,
            "accept",
            packet_entry,
            [OpenWorkspaceDescriptor(tab_id="summary", title="Summary", entity_key=None)],
            [],
        ).items if item.command_id == "accept")
        self.assertFalse(accept_item.enabled)
        self.assertIn("Only reported packets", accept_item.disabled_reason)

    def test_palette_artifacts_and_open_tabs_are_context_scoped(self) -> None:
        state = sample_control_room_state()
        packet_entry = next(entry for entry in state.hierarchy.lane_entries if entry.packet_id == "packet-ui-manager")
        palette = build_command_palette_state(
            state,
            "project_manifest",
            packet_entry,
            [
                OpenWorkspaceDescriptor(tab_id="summary", title="Summary", entity_key=None),
                OpenWorkspaceDescriptor(tab_id="packet-ui-manager", title="packet-ui-manager | manager.ui.desktop_reader_session", entity_key="packet-ui-manager"),
            ],
            [
                ThreadReceipt(
                    receipt_id="packet report:0",
                    entity_key="packet-ui-manager",
                    kind="command",
                    title="packet report",
                    body="packet=packet-ui-manager | files=1",
                    files_changed=["/Users/kogaryu/dev/dex_home/.project_os/root/project_manifest.yaml"],
                )
            ],
        )

        artifact_item = next(item for item in palette.items if item.kind == "artifact")
        self.assertEqual(artifact_item.artifact_path, ".project_os/root/project_manifest.yaml")
        open_tab_item = next(item for item in build_command_palette_state(
            state,
            "summary",
            packet_entry,
            [
                OpenWorkspaceDescriptor(tab_id="summary", title="Summary", entity_key=None),
                OpenWorkspaceDescriptor(tab_id="packet-ui-manager", title="packet-ui-manager | manager.ui.desktop_reader_session", entity_key="packet-ui-manager"),
            ],
            [],
        ).items if item.kind == "open_tab" and item.command_payload.get("tab_id") == "summary")
        self.assertEqual(open_tab_item.primary_text, "Summary")

    def test_palette_includes_repo_search_groups_and_open_search_results_command(self) -> None:
        state = sample_control_room_state()
        packet_entry = next(entry for entry in state.hierarchy.lane_entries if entry.packet_id == "packet-ui-manager")
        repo_results = RepoSearchResultSet(
            query="project_manifest",
            available=True,
            disabled_reason="",
            file_hits=[
                RepoSearchHit(
                    hit_id="file:.project_os/root/project_manifest.yaml",
                    result_kind="file",
                    relative_path=".project_os/root/project_manifest.yaml",
                    line_number=None,
                    column=None,
                    line_text="",
                    snippet=".project_os/root/project_manifest.yaml",
                )
            ],
            content_hits=[
                RepoSearchHit(
                    hit_id="content:.project_os/root/project_manifest.yaml:2:1",
                    result_kind="content",
                    relative_path=".project_os/root/project_manifest.yaml",
                    line_number=2,
                    column=1,
                    line_text="project: dex_home",
                    snippet="project: dex_home",
                )
            ],
        )

        palette = build_command_palette_state(
            state,
            "project_manifest",
            packet_entry,
            [OpenWorkspaceDescriptor(tab_id="summary", title="Summary", entity_key=None)],
            [],
            repo_search_results=repo_results,
        )

        open_search_item = next(item for item in palette.items if item.command_id == "open_search_results")
        self.assertEqual(open_search_item.primary_text, "Open Search Results")
        repo_file_item = next(item for item in palette.items if item.kind == "repo_file")
        self.assertEqual(repo_file_item.group_label, "Repo Files")
        content_item = next(item for item in palette.items if item.kind == "content_match")
        self.assertEqual(content_item.group_label, "Content Matches")


if __name__ == "__main__":
    unittest.main()

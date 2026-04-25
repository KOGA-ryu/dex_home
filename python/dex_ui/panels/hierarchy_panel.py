from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from PySide6 import QtCore, QtGui, QtWidgets

from ..backend import FilePreviewResult
from ..hierarchy import (
    AutomationWorkspaceState,
    AutomationRunbookSpec,
    ArtifactChangeRecord,
    ArtifactDocumentState,
    HierarchyActionState,
    HierarchyControlRoomState,
    HierarchyLaneEntry,
    InspectorState,
    PacketSessionState,
    RepoSearchHit,
    ReportDraftState,
    ReportWorkspaceState,
    SearchWorkspaceState,
    SkillsWorkspaceState,
    ThreadReceipt,
    WorkspaceTabState,
    build_automation_workspace_state,
    build_packet_session_state,
    build_default_terminal_roster,
    build_inspector_state,
    build_report_workspace_state,
    build_review_workspace_state,
    build_skills_workspace_state,
    build_terminal_launch_spec,
    build_workspace_tab_state,
    default_hat_presets,
    describe_hierarchy_actions,
    render_terminal_startup_brief,
)
from ..state import ControlRoomState


def _brush(hex_color: str) -> QtGui.QBrush:
    return QtGui.QBrush(QtGui.QColor(hex_color))


def _state_brush(state: str) -> QtGui.QBrush:
    palette = {
        "ready": "#f0c06a",
        "materialized": "#5eb4ff",
        "active": "#5eb4ff",
        "reported": "#5eb4ff",
        "accepted": "#57c47a",
        "blocked": "#ef7f7f",
        "rejected": "#ef7f7f",
        "stale": "#ef7f7f",
        "current": "#57c47a",
    }
    return _brush(palette.get(state, "#8e98a7"))


def _render_unified_diff(relative_path: str, before_text: str, after_text: str) -> str:
    diff = "".join(
        difflib.unified_diff(
            before_text.splitlines(keepends=True),
            after_text.splitlines(keepends=True),
            fromfile=f"a/{relative_path}",
            tofile=f"b/{relative_path}",
            n=3,
        )
    )
    return diff or f"No textual changes were captured for {relative_path}."


def _parse_multiline_list(text: str) -> list[str]:
    values: list[str] = []
    for line in text.splitlines():
        item = line.strip()
        if item and item not in values:
            values.append(item)
    return values


@dataclass
class EditorBufferState:
    artifact_id: str
    relative_path: str
    buffer_text: str
    saved_text: str
    modified_time_ns: int | None
    is_dirty: bool
    is_new_file: bool
    is_editable: bool
    edit_reason: str
    has_disk_conflict: bool
    exists_on_disk: bool
    is_binary: bool
    is_truncated: bool
    size_bytes: int | None
    message: str


class InspectorPanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("inspectorPanel")
        layout = QtWidgets.QVBoxLayout(self)

        self.header = QtWidgets.QLabel("No selection")
        self.header.setObjectName("workspaceHeader")
        self.header.setWordWrap(True)
        self.source = QtWidgets.QLabel("Preview context")
        self.source.setObjectName("inspectorSource")
        self.source.setWordWrap(True)

        self.details = QtWidgets.QPlainTextEdit()
        self.details.setObjectName("detailsConsole")
        self.details.setReadOnly(True)

        self.reason = QtWidgets.QLabel("Select or open an item to inspect it.")
        self.reason.setObjectName("actionReason")
        self.reason.setWordWrap(True)

        layout.addWidget(self.header)
        layout.addWidget(self.source)
        layout.addWidget(self._wrap_group("Details", self.details), 1)
        layout.addWidget(self.reason)

    def update_context(self, inspector_state: InspectorState | None) -> None:
        if inspector_state is None or inspector_state.entity_key is None:
            self.header.setText("No selection")
            self.source.setText("Preview context")
            self.details.setPlainText("Select or open a seed, packet, or decision item to inspect it.")
            self.reason.setText("Select an item to preview it, or open it into the workspace.")
            return

        first_line = inspector_state.detail_payload.splitlines()[0] if inspector_state.detail_payload else inspector_state.entity_key
        self.header.setText(first_line)
        self.source.setText("Workspace context" if inspector_state.source_mode == "workspace" else "Preview context")
        self.details.setPlainText(inspector_state.detail_payload)
        reasons = [
            inspector_state.action_state.materialize_reason,
            inspector_state.action_state.start_reason,
            inspector_state.action_state.decide_reason,
        ]
        visible = [reason for reason in reasons if reason]
        self.reason.setText("\n".join(visible) if visible else "Selected action is ready.")

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        group_layout = QtWidgets.QVBoxLayout(group)
        group_layout.addWidget(widget)
        return group


class RefsPanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("refsPanel")
        layout = QtWidgets.QVBoxLayout(self)

        self.header = QtWidgets.QLabel("No refs")
        self.header.setObjectName("workspaceHeader")
        self.refs = QtWidgets.QListWidget()
        self.refs.setObjectName("refsList")

        layout.addWidget(self.header)
        layout.addWidget(self.refs, 1)

    def update_context(self, inspector_state: InspectorState | None) -> None:
        self.refs.clear()
        if inspector_state is None or inspector_state.entity_key is None:
            self.header.setText("No refs")
            return

        self.header.setText("Context Refs")
        for doc in inspector_state.docs_to_read:
            item = QtWidgets.QListWidgetItem(f"doc | {doc}")
            item.setForeground(_brush("#f0c06a"))
            self.refs.addItem(item)
        for ref in inspector_state.linked_refs:
            item = QtWidgets.QListWidgetItem(f"ref | {ref}")
            item.setForeground(_brush("#d8d6cf"))
            self.refs.addItem(item)


class SummaryWorkspacePanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("summaryWorkspace")
        layout = QtWidgets.QVBoxLayout(self)

        self.header = QtWidgets.QLabel("Project Summary")
        self.header.setObjectName("workspaceHeader")
        self.details = QtWidgets.QPlainTextEdit()
        self.details.setReadOnly(True)

        layout.addWidget(self.header)
        layout.addWidget(self.details, 1)

    def update_state(
        self,
        hierarchy: HierarchyControlRoomState | None,
        receipts: list[ThreadReceipt],
        error: str | None = None,
    ) -> None:
        if hierarchy is None:
            self.details.setPlainText(error or "No hierarchy project loaded.")
            return

        overview = hierarchy.overview
        lines = [
            f"Project: {overview.project_id}",
            f"Phase: {overview.phase}",
            f"Milestone: {overview.milestone}",
            f"Root owner: {overview.root_owner}",
            "",
            f"Seeds: {overview.materialized_seed_count} materialized | {overview.ready_seed_count} ready | {overview.blocked_seed_count} blocked",
            f"Flow: {overview.decision_backlog_count} decisions waiting | {overview.active_session_count} active sessions",
        ]
        if receipts:
            lines.extend(["", "Recent receipts:"] + [f"- {receipt.title}: {receipt.body}" for receipt in receipts[-6:]])
        self.details.setPlainText("\n".join(lines))


class SkillsWorkspacePanel(QtWidgets.QWidget):
    action_requested = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("skillsWorkspace")

        layout = QtWidgets.QVBoxLayout(self)
        self.header = QtWidgets.QLabel("Skills")
        self.header.setObjectName("workspaceHeader")
        self.header.setWordWrap(True)
        self.status = QtWidgets.QLabel("Capability hub for Mission Control, sessions, builders, and review stage.")
        self.status.setObjectName("actionReason")
        self.status.setWordWrap(True)
        layout.addWidget(self.header)
        layout.addWidget(self.status)

        self.mission_summary, (self.mission_open_button,) = self._build_section(
            layout,
            "Mission Control",
            [("open_mission_control", "Open Mission Control")],
        )
        self.sessions_summary, (
            self.sessions_new_explore_button,
            self.sessions_new_execute_button,
            self.sessions_open_controls_button,
            self.sessions_focus_terminal_button,
        ) = self._build_section(
            layout,
            "Sessions",
            [
                ("new_explore", "New Explore Session"),
                ("new_execute", "New Execute Session"),
                ("open_session_controls", "Open Session Controls"),
                ("focus_terminal", "Focus Terminal"),
            ],
        )
        self.builders_summary, (
            self.builders_run_builder_button,
            self.builders_run_reviewer_button,
            self.builders_run_stager_button,
            self.builders_open_controls_button,
        ) = self._build_section(
            layout,
            "Builders",
            [
                ("run_builder", "Run Builder"),
                ("run_reviewer", "Run Reviewer"),
                ("run_stager", "Run Stager"),
                ("open_session_controls", "Open Session Controls"),
            ],
        )
        self.review_summary, (
            self.review_compact_button,
            self.review_open_controls_button,
        ) = self._build_section(
            layout,
            "Review Stage",
            [
                ("compact_active_session", "Compact Active Session"),
                ("open_session_controls", "Open Session Controls"),
            ],
        )
        layout.addStretch(1)

    def update_state(self, control_state: ControlRoomState | None) -> None:
        state = build_skills_workspace_state(control_state)
        self._apply_section(
            state.mission_control,
            self.mission_summary,
            {
                "open_mission_control": self.mission_open_button,
            },
        )
        self._apply_section(
            state.sessions,
            self.sessions_summary,
            {
                "new_explore": self.sessions_new_explore_button,
                "new_execute": self.sessions_new_execute_button,
                "open_session_controls": self.sessions_open_controls_button,
                "focus_terminal": self.sessions_focus_terminal_button,
            },
        )
        self._apply_section(
            state.builders,
            self.builders_summary,
            {
                "run_builder": self.builders_run_builder_button,
                "run_reviewer": self.builders_run_reviewer_button,
                "run_stager": self.builders_run_stager_button,
                "open_session_controls": self.builders_open_controls_button,
            },
        )
        self._apply_section(
            state.review_stage,
            self.review_summary,
            {
                "compact_active_session": self.review_compact_button,
                "open_session_controls": self.review_open_controls_button,
            },
        )

    def _build_section(
        self,
        parent_layout: QtWidgets.QVBoxLayout,
        title: str,
        actions: list[tuple[str, str]],
    ) -> tuple[QtWidgets.QLabel, tuple[QtWidgets.QPushButton, ...]]:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        summary = QtWidgets.QLabel()
        summary.setWordWrap(True)
        layout.addWidget(summary)
        button_row = QtWidgets.QHBoxLayout()
        created_buttons: list[QtWidgets.QPushButton] = []
        for action_id, label in actions:
            button = QtWidgets.QPushButton(label)
            button.clicked.connect(lambda _checked=False, action_id=action_id: self.action_requested.emit(action_id))
            button_row.addWidget(button)
            created_buttons.append(button)
        button_row.addStretch(1)
        layout.addLayout(button_row)
        parent_layout.addWidget(group)
        return summary, tuple(created_buttons)

    def _apply_section(
        self,
        section_state: Any,
        summary_label: QtWidgets.QLabel,
        buttons: dict[str, QtWidgets.QPushButton],
    ) -> None:
        summary_label.setText("\n".join(section_state.summary_lines))
        action_map = {action.action_id: action for action in section_state.quick_actions}
        for action_id, button in buttons.items():
            action = action_map.get(action_id)
            if action is None:
                button.setEnabled(False)
                button.setToolTip("")
                continue
            button.setEnabled(action.enabled)
            button.setToolTip(action.disabled_reason or action.label)


class AutomationsWorkspacePanel(QtWidgets.QWidget):
    action_requested = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("automationsWorkspace")
        self._runbooks: dict[str, AutomationRunbookSpec] = {}
        self._selected_runbook_id: str | None = None

        layout = QtWidgets.QVBoxLayout(self)
        self.header = QtWidgets.QLabel("Automations")
        self.header.setObjectName("workspaceHeader")
        self.header.setWordWrap(True)
        layout.addWidget(self.header)

        split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        split.setChildrenCollapsible(False)
        layout.addWidget(split, 1)

        self.runbook_list = QtWidgets.QListWidget()
        self.runbook_list.currentItemChanged.connect(self._sync_detail)
        split.addWidget(self.runbook_list)

        detail = QtWidgets.QWidget()
        detail_layout = QtWidgets.QVBoxLayout(detail)
        self.runbook_title = QtWidgets.QLabel("Select a runbook")
        self.runbook_title.setObjectName("workspaceHeader")
        self.runbook_title.setWordWrap(True)
        self.runbook_summary = QtWidgets.QLabel("Inspect a curated runbook, then run it through the existing controller.")
        self.runbook_summary.setWordWrap(True)
        self.runbook_prereqs = QtWidgets.QPlainTextEdit()
        self.runbook_prereqs.setReadOnly(True)
        self.runbook_steps = QtWidgets.QPlainTextEdit()
        self.runbook_steps.setReadOnly(True)
        self.runbook_result_surface = QtWidgets.QLabel("Result surface: n/a")
        self.runbook_result_surface.setWordWrap(True)
        self.runbook_status = QtWidgets.QLabel("No runbook selected.")
        self.runbook_status.setObjectName("actionReason")
        self.runbook_status.setWordWrap(True)
        button_row = QtWidgets.QHBoxLayout()
        self.runbook_run_button = QtWidgets.QPushButton("Run")
        self.runbook_open_related_button = QtWidgets.QPushButton("Open Related Surface")
        button_row.addWidget(self.runbook_run_button)
        button_row.addWidget(self.runbook_open_related_button)
        button_row.addStretch(1)
        self.runbook_run_button.clicked.connect(self._emit_run_current)
        self.runbook_open_related_button.clicked.connect(self._emit_open_related)

        detail_layout.addWidget(self.runbook_title)
        detail_layout.addWidget(self.runbook_summary)
        detail_layout.addWidget(self._wrap_group("Prerequisites", self.runbook_prereqs))
        detail_layout.addWidget(self._wrap_group("Steps", self.runbook_steps), 1)
        detail_layout.addWidget(self.runbook_result_surface)
        detail_layout.addWidget(self.runbook_status)
        detail_layout.addLayout(button_row)
        split.addWidget(detail)
        split.setSizes([320, 760])

    def update_state(self, control_state: ControlRoomState | None) -> None:
        state = build_automation_workspace_state(control_state)
        current_id = self._selected_runbook_id
        self._runbooks = {spec.runbook_id: spec for spec in state.runbooks}
        self.runbook_list.clear()
        for spec in state.runbooks:
            item = QtWidgets.QListWidgetItem(spec.title)
            item.setData(QtCore.Qt.UserRole, spec.runbook_id)
            self.runbook_list.addItem(item)

        target_id = current_id if current_id in self._runbooks else (state.runbooks[0].runbook_id if state.runbooks else None)
        if target_id is None:
            self._selected_runbook_id = None
            self._render_runbook(None)
            return
        for index in range(self.runbook_list.count()):
            item = self.runbook_list.item(index)
            if item.data(QtCore.Qt.UserRole) == target_id:
                self.runbook_list.setCurrentRow(index)
                break
        self._sync_detail()

    def _sync_detail(self, *_args: Any) -> None:
        item = self.runbook_list.currentItem()
        runbook_id = item.data(QtCore.Qt.UserRole) if item is not None else None
        self._selected_runbook_id = runbook_id if isinstance(runbook_id, str) else None
        self._render_runbook(self._runbooks.get(self._selected_runbook_id or ""))

    def _render_runbook(self, spec: AutomationRunbookSpec | None) -> None:
        if spec is None:
            self.runbook_title.setText("Select a runbook")
            self.runbook_summary.setText("Inspect a curated runbook, then run it through the existing controller.")
            self.runbook_prereqs.setPlainText("")
            self.runbook_steps.setPlainText("")
            self.runbook_result_surface.setText("Result surface: n/a")
            self.runbook_status.setText("No runbook selected.")
            self.runbook_run_button.setEnabled(False)
            self.runbook_open_related_button.setEnabled(False)
            self.runbook_open_related_button.setVisible(False)
            return

        self.runbook_title.setText(spec.title)
        self.runbook_summary.setText(spec.summary)
        self.runbook_prereqs.setPlainText("\n".join(f"- {entry}" for entry in spec.prerequisites))
        self.runbook_steps.setPlainText("\n".join(f"{index + 1}. {entry}" for index, entry in enumerate(spec.steps)))
        self.runbook_result_surface.setText(f"Expected result surface: {spec.result_surface}")
        self.runbook_status.setText(spec.disabled_reason or "Ready to run through the existing controller action path.")
        self.runbook_run_button.setEnabled(spec.enabled)
        self.runbook_run_button.setToolTip(spec.disabled_reason or spec.summary)
        has_related = spec.related_surface_action_id is not None and spec.related_surface_label is not None
        self.runbook_open_related_button.setVisible(has_related)
        self.runbook_open_related_button.setEnabled(has_related)
        if has_related:
            self.runbook_open_related_button.setText(str(spec.related_surface_label))
            self.runbook_open_related_button.setToolTip(str(spec.related_surface_label))

    def _emit_run_current(self) -> None:
        spec = self._runbooks.get(self._selected_runbook_id or "")
        if spec is not None:
            self.action_requested.emit(spec.action_id)

    def _emit_open_related(self) -> None:
        spec = self._runbooks.get(self._selected_runbook_id or "")
        if spec is not None and spec.related_surface_action_id is not None:
            self.action_requested.emit(spec.related_surface_action_id)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        layout.addWidget(widget)
        return group


class SearchWorkspacePanel(QtWidgets.QWidget):
    open_owner_requested = QtCore.Signal(str, str)

    def __init__(
        self,
        artifact_reader: Callable[..., FilePreviewResult] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("searchWorkspace")
        self._artifact_reader = artifact_reader
        self._state: SearchWorkspaceState | None = None
        self._current_hit: RepoSearchHit | None = None

        layout = QtWidgets.QVBoxLayout(self)
        self.header = QtWidgets.QLabel("Search")
        self.header.setObjectName("workspaceHeader")
        self.header.setWordWrap(True)
        self.summary = QtWidgets.QLabel("Search the repo by file path or content.")
        self.summary.setObjectName("actionReason")
        self.summary.setWordWrap(True)
        layout.addWidget(self.header)
        layout.addWidget(self.summary)

        split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        split.setChildrenCollapsible(False)
        layout.addWidget(split, 1)

        self.results_list = QtWidgets.QListWidget()
        self.results_list.currentItemChanged.connect(self._sync_detail)
        split.addWidget(self.results_list)

        detail = QtWidgets.QWidget()
        detail_layout = QtWidgets.QVBoxLayout(detail)
        self.result_path = QtWidgets.QLabel("Select a repo search hit.")
        self.result_path.setObjectName("workspaceHeader")
        self.result_path.setWordWrap(True)
        self.result_meta = QtWidgets.QLabel("Read-only search preview")
        self.result_meta.setWordWrap(True)
        self.result_status = QtWidgets.QLabel("Type at least 2 characters to search the repo.")
        self.result_status.setObjectName("actionReason")
        self.result_status.setWordWrap(True)
        self.preview = QtWidgets.QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setObjectName("detailsConsole")

        button_row = QtWidgets.QHBoxLayout()
        self.open_owner_button = QtWidgets.QPushButton("Open Owning Workspace")
        self.copy_path_button = QtWidgets.QPushButton("Copy Path")
        self.reveal_match_button = QtWidgets.QPushButton("Reveal Current Match")
        button_row.addWidget(self.open_owner_button)
        button_row.addWidget(self.copy_path_button)
        button_row.addWidget(self.reveal_match_button)
        button_row.addStretch(1)

        self.open_owner_button.clicked.connect(self._emit_open_owner)
        self.copy_path_button.clicked.connect(self._copy_current_path)
        self.reveal_match_button.clicked.connect(self._reveal_current_match)

        detail_layout.addWidget(self.result_path)
        detail_layout.addWidget(self.result_meta)
        detail_layout.addWidget(self.result_status)
        detail_layout.addWidget(self.preview, 1)
        detail_layout.addLayout(button_row)
        split.addWidget(detail)
        split.setSizes([420, 820])

    def update_state(self, state: SearchWorkspaceState) -> None:
        self._state = state
        current_id = state.selected_result_id
        self.results_list.clear()
        current_group: str | None = None
        selected_item: QtWidgets.QListWidgetItem | None = None

        grouped_hits = [
            ("Repo Files", state.file_hits),
            ("Content Matches", state.content_hits),
        ]
        for group_label, hits in grouped_hits:
            if not hits:
                continue
            if group_label != current_group:
                current_group = group_label
                header = QtWidgets.QListWidgetItem(group_label)
                header.setFlags(QtCore.Qt.NoItemFlags)
                header.setForeground(_brush("#f0c06a"))
                self.results_list.addItem(header)
            for hit in hits:
                secondary = (
                    f"line {hit.line_number} | {hit.snippet}"
                    if hit.result_kind == "content"
                    else "Repo file path match"
                )
                item = QtWidgets.QListWidgetItem(f"{hit.relative_path}\n{secondary}")
                item.setData(QtCore.Qt.UserRole, hit)
                item.setSizeHint(QtCore.QSize(0, 44))
                self.results_list.addItem(item)
                if hit.hit_id == current_id:
                    selected_item = item

        if selected_item is None:
            selected_item = self._first_selectable_item()
        if selected_item is not None:
            self.results_list.setCurrentItem(selected_item)
        else:
            self._render_current_hit(None)

        if state.is_busy and not (state.file_hits or state.content_hits):
            self.summary.setText("Searching the repo...")
        elif not state.available:
            self.summary.setText(state.disabled_reason or "Repo search is unavailable.")
        elif len(state.query.strip()) < 2:
            self.summary.setText(state.disabled_reason or "Type at least 2 characters to search the repo.")
        else:
            total = len(state.file_hits) + len(state.content_hits)
            self.summary.setText(
                f"{total} repo hits for '{state.query}'"
                if total
                else f"No repo hits for '{state.query}'."
            )

    def selected_result_id(self) -> str | None:
        return self._current_hit.hit_id if self._current_hit is not None else None

    def _first_selectable_item(self) -> QtWidgets.QListWidgetItem | None:
        for index in range(self.results_list.count()):
            item = self.results_list.item(index)
            if isinstance(item.data(QtCore.Qt.UserRole), RepoSearchHit):
                return item
        return None

    def _sync_detail(self, *_args: Any) -> None:
        item = self.results_list.currentItem()
        payload = item.data(QtCore.Qt.UserRole) if item is not None else None
        self._render_current_hit(payload if isinstance(payload, RepoSearchHit) else None)

    def _render_current_hit(self, hit: RepoSearchHit | None) -> None:
        self._current_hit = hit
        if hit is None:
            self.result_path.setText("Select a repo search hit.")
            self.result_meta.setText("Read-only search preview")
            state = self._state
            if state is None:
                self.result_status.setText("Type at least 2 characters to search the repo.")
            elif state.is_busy:
                self.result_status.setText("Searching the repo...")
            else:
                self.result_status.setText(state.disabled_reason or "No repo search hit is selected.")
            self.preview.setPlainText("")
            self.open_owner_button.setEnabled(False)
            self.copy_path_button.setEnabled(False)
            self.reveal_match_button.setEnabled(False)
            return

        owner_label = (
            f"owner={hit.preferred_owner_entity_key}"
            if hit.preferred_owner_entity_key
            else "No owning workspace"
        )
        if hit.result_kind == "content":
            self.result_path.setText(hit.relative_path)
            self.result_meta.setText(
                f"Content match | line {hit.line_number or '?'} | column {hit.column or '?'} | {owner_label}"
            )
        else:
            self.result_path.setText(hit.relative_path)
            self.result_meta.setText(f"Repo file | {owner_label}")

        self.open_owner_button.setEnabled(hit.preferred_owner_entity_key is not None)
        self.open_owner_button.setToolTip(
            "Open the entity-owned Files workspace."
            if hit.preferred_owner_entity_key
            else "This repo hit is not owned by any current entity workspace."
        )
        self.copy_path_button.setEnabled(True)
        self.reveal_match_button.setEnabled(hit.line_number is not None)

        preview_text = ""
        status_text = "Read-only repo preview."
        if self._artifact_reader is None:
            preview_text = "Repo preview is unavailable."
            status_text = preview_text
        else:
            try:
                preview = self._artifact_reader(
                    hit.relative_path,
                    workspace_kind="decision",
                    write_targets=[],
                )
            except Exception as exc:
                preview_text = str(exc)
                status_text = "Repo preview failed."
            else:
                preview_text = preview.content
                if preview.is_binary:
                    status_text = preview.message or "Binary files are preview-only."
                elif preview.is_truncated:
                    status_text = preview.message or "Preview truncated."
                else:
                    status_text = preview.message or "Read-only repo preview."

        self.preview.setPlainText(preview_text)
        self.result_status.setText(status_text)
        self._highlight_match_line(hit.line_number)

    def _highlight_match_line(self, line_number: int | None) -> None:
        selections: list[QtWidgets.QTextEdit.ExtraSelection] = []
        if line_number is not None and line_number > 0:
            document = self.preview.document()
            block = document.findBlockByLineNumber(line_number - 1)
            if block.isValid():
                cursor = QtGui.QTextCursor(block)
                selection = QtWidgets.QTextEdit.ExtraSelection()
                selection.cursor = cursor
                selection.format.setBackground(QtGui.QColor("#2f4662"))
                selections.append(selection)
                self.preview.setTextCursor(cursor)
                self.preview.centerCursor()
        self.preview.setExtraSelections(selections)

    def _emit_open_owner(self) -> None:
        if self._current_hit is None or self._current_hit.preferred_owner_entity_key is None:
            return
        self.open_owner_requested.emit(
            self._current_hit.preferred_owner_entity_key,
            self._current_hit.relative_path,
        )

    def _copy_current_path(self) -> None:
        if self._current_hit is None:
            return
        app = QtWidgets.QApplication.instance()
        if app is None:
            return
        app.clipboard().setText(self._current_hit.relative_path)

    def _reveal_current_match(self) -> None:
        if self._current_hit is None:
            return
        self._highlight_match_line(self._current_hit.line_number)


class EntityWorkspacePanel(QtWidgets.QWidget):
    materialize_requested = QtCore.Signal(str)
    start_requested = QtCore.Signal(str)
    report_requested = QtCore.Signal(object)
    decision_requested = QtCore.Signal(str, str, str, str, str)
    file_save_requested = QtCore.Signal(object)
    session_use_requested = QtCore.Signal(object)
    session_scope_add_requested = QtCore.Signal(object)
    session_scope_remove_requested = QtCore.Signal(object)
    session_scope_freeze_requested = QtCore.Signal(object)
    session_ingest_requested = QtCore.Signal(object)
    session_focus_terminal_requested = QtCore.Signal(object)
    review_draft_changed = QtCore.Signal(str, str)
    report_draft_changed = QtCore.Signal(str, object)

    def __init__(
        self,
        artifact_reader: Callable[..., FilePreviewResult] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("entityWorkspacePanel")
        self._state: HierarchyControlRoomState | None = None
        self._entry: HierarchyLaneEntry | None = None
        self._artifact_reader = artifact_reader
        self._artifacts_by_id: dict[str, Any] = {}
        self._document_cache: dict[str, ArtifactDocumentState] = {}
        self._editor_buffers: dict[str, EditorBufferState] = {}
        self._selected_artifact_id: str | None = None
        self._pinned_artifact_ids: list[str] = []
        self._active_file_tab_artifact_id: str | None = None
        self._review_preferred_decision: Literal["accept", "reject"] | None = None
        self._review_busy = False
        self._report_busy = False
        self._file_busy = False
        self._session_busy = False
        self._report_status_override = ""
        self._file_status_override = ""
        self._session_status_override = ""
        self._syncing_editor_widgets = False
        self._action_state = describe_hierarchy_actions(None, None)
        self._tab_state = WorkspaceTabState(
            tab_id="summary",
            entity_key=None,
            title="Summary",
            workspace_kind="summary",
            summary_text="No workspace item is open.",
            file_refs=[],
            diff_text="Open a workspace item to inspect it.",
            linked_refs=[],
            docs_to_read=[],
            artifacts=[],
            artifact_tree=[],
            changed_artifact_ids=[],
            artifact_changes={},
            receipts=[],
            action_state=self._action_state,
            session_state=build_packet_session_state(None, None),
            report_state=build_report_workspace_state(None, None),  # type: ignore[arg-type]
            review_state=build_review_workspace_state(None, None),  # type: ignore[arg-type]
        )

        layout = QtWidgets.QVBoxLayout(self)

        self.header = QtWidgets.QLabel("No workspace item")
        self.header.setObjectName("workspaceHeader")
        self.meta = QtWidgets.QLabel("Open a seed, packet, or decision item from the thread.")
        self.meta.setObjectName("workspaceMeta")
        self.meta.setWordWrap(True)

        action_row = QtWidgets.QHBoxLayout()
        self.materialize_button = QtWidgets.QPushButton("Materialize Seed")
        self.materialize_button.setProperty("accent", True)
        self.start_button = QtWidgets.QPushButton("Start Packet")
        self.start_button.setProperty("accent", True)
        action_row.addWidget(self.materialize_button)
        action_row.addWidget(self.start_button)
        action_row.addStretch(1)

        self.reason = QtWidgets.QLabel("No action available.")
        self.reason.setObjectName("actionReason")
        self.reason.setWordWrap(True)

        self.summary_output = QtWidgets.QPlainTextEdit()
        self.summary_output.setReadOnly(True)
        self.artifact_tree = QtWidgets.QTreeWidget()
        self.artifact_tree.setObjectName("artifactTree")
        self.artifact_tree.setHeaderHidden(True)
        self.artifact_tree.itemSelectionChanged.connect(self._preview_selected_artifact)
        self.artifact_tree.itemActivated.connect(self._pin_tree_artifact)
        self.artifact_tree.itemDoubleClicked.connect(self._pin_tree_artifact)

        self.content_tabs = QtWidgets.QTabWidget()

        self.files_tab = QtWidgets.QWidget()
        files_layout = QtWidgets.QVBoxLayout(self.files_tab)
        files_layout.setContentsMargins(0, 0, 0, 0)

        file_header_row = QtWidgets.QHBoxLayout()
        self.file_path_label = QtWidgets.QLabel("No file selected")
        self.file_path_label.setObjectName("workspaceMeta")
        self.file_path_label.setWordWrap(True)
        self.file_save_button = QtWidgets.QPushButton("Save")
        self.file_revert_button = QtWidgets.QPushButton("Revert")
        self.file_reload_button = QtWidgets.QPushButton("Reload")
        file_header_row.addWidget(self.file_path_label, 1)
        file_header_row.addWidget(self.file_save_button)
        file_header_row.addWidget(self.file_revert_button)
        file_header_row.addWidget(self.file_reload_button)

        self.file_status = QtWidgets.QLabel("Select an artifact to inspect it.")
        self.file_status.setObjectName("actionReason")
        self.file_status.setWordWrap(True)

        self.file_tabs = QtWidgets.QTabWidget()
        self.file_tabs.setTabsClosable(True)
        self.file_tabs.tabCloseRequested.connect(self._close_pinned_file_tab)
        self.file_tabs.currentChanged.connect(self._sync_active_file_tab)
        self.preview_output = QtWidgets.QPlainTextEdit()
        self.preview_output.textChanged.connect(self._handle_preview_text_changed)
        self.file_tabs.addTab(self.preview_output, "Preview")
        self.file_tabs.tabBar().setTabButton(0, QtWidgets.QTabBar.RightSide, None)
        files_layout.addLayout(file_header_row)
        files_layout.addWidget(self.file_status)
        files_layout.addWidget(self.file_tabs)

        self.session_tab = QtWidgets.QWidget()
        session_layout = QtWidgets.QVBoxLayout(self.session_tab)
        session_layout.setContentsMargins(0, 0, 0, 0)

        self.session_header = QtWidgets.QLabel("No bound session is open.")
        self.session_header.setObjectName("workspaceMeta")
        self.session_header.setWordWrap(True)
        self.session_status = QtWidgets.QLabel("Start a packet to create its bound session.")
        self.session_status.setObjectName("actionReason")
        self.session_status.setWordWrap(True)

        session_summary_grid = QtWidgets.QGridLayout()
        session_summary_grid.setContentsMargins(0, 0, 0, 0)
        session_summary_grid.setHorizontalSpacing(12)
        session_summary_grid.setVerticalSpacing(4)
        self.session_assignment_value = QtWidgets.QLabel("none")
        self.session_id_value = QtWidgets.QLabel("none")
        self.session_mode_value = QtWidgets.QLabel("none")
        self.session_runtime_status_value = QtWidgets.QLabel("none")
        self.session_role_value = QtWidgets.QLabel("none")
        self.session_scope_value = QtWidgets.QLabel("mutable")
        summary_pairs = [
            ("Assignment", self.session_assignment_value),
            ("Session", self.session_id_value),
            ("Mode", self.session_mode_value),
            ("Status", self.session_runtime_status_value),
            ("Role", self.session_role_value),
            ("Scope", self.session_scope_value),
        ]
        for index, (label, value) in enumerate(summary_pairs):
            row = index // 2
            column = (index % 2) * 2
            session_summary_grid.addWidget(QtWidgets.QLabel(label), row, column)
            session_summary_grid.addWidget(value, row, column + 1)

        session_button_row = QtWidgets.QHBoxLayout()
        self.session_use_button = QtWidgets.QPushButton("Use Bound Session")
        self.session_focus_terminal_button = QtWidgets.QPushButton("Focus Terminal")
        self.session_scope_add_button = QtWidgets.QPushButton("Add Scope File")
        self.session_scope_remove_button = QtWidgets.QPushButton("Remove Selected File")
        self.session_scope_freeze_button = QtWidgets.QPushButton("Freeze Scope")
        self.session_ingest_button = QtWidgets.QPushButton("Ingest Document")
        session_button_row.addWidget(self.session_use_button)
        session_button_row.addWidget(self.session_focus_terminal_button)
        session_button_row.addWidget(self.session_scope_add_button)
        session_button_row.addWidget(self.session_scope_remove_button)
        session_button_row.addWidget(self.session_scope_freeze_button)
        session_button_row.addWidget(self.session_ingest_button)
        session_button_row.addStretch(1)

        self.session_files_list = QtWidgets.QListWidget()
        self.session_files_list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.session_files_list.itemSelectionChanged.connect(self._refresh_session_controls)
        self.session_docs_list = QtWidgets.QListWidget()
        self.session_docs_list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)

        session_lists = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        session_lists.setChildrenCollapsible(False)
        session_lists.addWidget(self._wrap_group("Selected Files", self.session_files_list))
        session_lists.addWidget(self._wrap_group("Selected Docs", self.session_docs_list))
        session_lists.setSizes([420, 420])

        session_layout.addWidget(self.session_header)
        session_layout.addWidget(self.session_status)
        session_layout.addLayout(session_summary_grid)
        session_layout.addLayout(session_button_row)
        session_layout.addWidget(session_lists, 1)

        self.report_tab = QtWidgets.QWidget()
        report_layout = QtWidgets.QVBoxLayout(self.report_tab)
        report_layout.setContentsMargins(0, 0, 0, 0)
        self.report_header = QtWidgets.QLabel("No packet report context is open.")
        self.report_header.setObjectName("workspaceMeta")
        self.report_header.setWordWrap(True)

        self.report_outcome_label = QtWidgets.QLabel("Outcome")
        self.report_outcome_label.setObjectName("workspaceMeta")
        self.report_outcome = QtWidgets.QComboBox()
        for outcome in ("completed", "blocked", "escalated", "needs_followup"):
            self.report_outcome.addItem(outcome, outcome)
        self.report_outcome.currentIndexChanged.connect(self._emit_report_draft_changed)

        self.report_summary_label = QtWidgets.QLabel("Report Summary")
        self.report_summary_label.setObjectName("workspaceMeta")
        self.report_summary_input = QtWidgets.QPlainTextEdit()
        self.report_summary_input.textChanged.connect(self._emit_report_draft_changed)

        self.report_proof_label = QtWidgets.QLabel("Proof Refs")
        self.report_proof_label.setObjectName("workspaceMeta")
        self.report_proof_input = QtWidgets.QPlainTextEdit()
        self.report_proof_input.textChanged.connect(self._emit_report_draft_changed)

        self.report_risks_label = QtWidgets.QLabel("Risks")
        self.report_risks_label.setObjectName("workspaceMeta")
        self.report_risks_input = QtWidgets.QPlainTextEdit()
        self.report_risks_input.textChanged.connect(self._emit_report_draft_changed)

        self.report_escalation_label = QtWidgets.QLabel("Escalation")
        self.report_escalation_label.setObjectName("workspaceMeta")
        self.report_escalation_input = QtWidgets.QPlainTextEdit()
        self.report_escalation_input.setFixedHeight(72)
        self.report_escalation_input.textChanged.connect(self._emit_report_draft_changed)

        self.report_session_checkbox = QtWidgets.QCheckBox("Include bound session")
        self.report_session_checkbox.toggled.connect(self._emit_report_draft_changed)

        self.report_changed_label = QtWidgets.QLabel("Changed Artifacts")
        self.report_changed_label.setObjectName("workspaceMeta")
        self.report_changed_output = QtWidgets.QPlainTextEdit()
        self.report_changed_output.setReadOnly(True)
        self.report_changed_output.setObjectName("detailsConsole")

        report_button_row = QtWidgets.QHBoxLayout()
        self.report_submit_button = QtWidgets.QPushButton("Submit Report")
        self.report_submit_button.setProperty("accent", True)
        report_button_row.addWidget(self.report_submit_button)
        report_button_row.addStretch(1)

        self.report_reason = QtWidgets.QLabel("No report action available.")
        self.report_reason.setObjectName("actionReason")
        self.report_reason.setWordWrap(True)

        report_layout.addWidget(self.report_header)
        report_layout.addWidget(self.report_outcome_label)
        report_layout.addWidget(self.report_outcome)
        report_layout.addWidget(self.report_summary_label)
        report_layout.addWidget(self.report_summary_input, 1)
        report_layout.addWidget(self.report_proof_label)
        report_layout.addWidget(self.report_proof_input, 1)
        report_layout.addWidget(self.report_risks_label)
        report_layout.addWidget(self.report_risks_input, 1)
        report_layout.addWidget(self.report_escalation_label)
        report_layout.addWidget(self.report_escalation_input)
        report_layout.addWidget(self.report_session_checkbox)
        report_layout.addWidget(self.report_changed_label)
        report_layout.addWidget(self.report_changed_output, 1)
        report_layout.addLayout(report_button_row)
        report_layout.addWidget(self.report_reason)

        self.review_tab = QtWidgets.QWidget()
        review_layout = QtWidgets.QVBoxLayout(self.review_tab)
        review_layout.setContentsMargins(0, 0, 0, 0)
        self.review_header = QtWidgets.QLabel("No review context is open.")
        self.review_header.setObjectName("workspaceMeta")
        self.review_header.setWordWrap(True)
        review_layout.addWidget(self.review_header)

        review_split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        review_split.setChildrenCollapsible(False)
        self.changed_list = QtWidgets.QListWidget()
        self.changed_list.itemSelectionChanged.connect(self._preview_selected_changed_artifact)
        self.changed_list.itemActivated.connect(self._activate_changed_artifact)
        review_split.addWidget(self.changed_list)

        review_view = QtWidgets.QWidget()
        review_view_layout = QtWidgets.QVBoxLayout(review_view)
        review_view_layout.setContentsMargins(0, 0, 0, 0)
        self.review_meta = QtWidgets.QLabel("No changed artifact selected.")
        self.review_meta.setObjectName("workspaceMeta")
        self.review_meta.setWordWrap(True)
        self.review_tabs = QtWidgets.QTabWidget()
        self.review_diff_output = QtWidgets.QPlainTextEdit()
        self.review_diff_output.setReadOnly(True)
        self.review_before_output = QtWidgets.QPlainTextEdit()
        self.review_before_output.setReadOnly(True)
        self.review_after_output = QtWidgets.QPlainTextEdit()
        self.review_after_output.setReadOnly(True)
        self.review_tabs.addTab(self.review_diff_output, "Diff")
        self.review_tabs.addTab(self.review_before_output, "Before")
        self.review_tabs.addTab(self.review_after_output, "After")
        self.review_context = QtWidgets.QPlainTextEdit()
        self.review_context.setReadOnly(True)
        self.review_context.setObjectName("detailsConsole")
        self.review_summary_label = QtWidgets.QLabel("Decision Summary")
        self.review_summary_label.setObjectName("workspaceMeta")
        self.review_summary_input = QtWidgets.QLineEdit()
        self.review_summary_input.setPlaceholderText("Enter the accept or reject summary")
        self.review_summary_input.textChanged.connect(self._emit_review_draft_changed)
        review_button_row = QtWidgets.QHBoxLayout()
        self.review_accept_button = QtWidgets.QPushButton("Accept")
        self.review_accept_button.setProperty("accept", True)
        self.review_reject_button = QtWidgets.QPushButton("Reject")
        self.review_reject_button.setProperty("reject", True)
        self.review_intent = QtWidgets.QLabel("Review action is not selected.")
        self.review_intent.setObjectName("workspaceMeta")
        review_button_row.addWidget(self.review_accept_button)
        review_button_row.addWidget(self.review_reject_button)
        review_button_row.addStretch(1)
        review_button_row.addWidget(self.review_intent)
        self.review_reason = QtWidgets.QLabel("No review action available.")
        self.review_reason.setObjectName("actionReason")
        self.review_reason.setWordWrap(True)

        review_view_layout.addWidget(self.review_meta)
        review_view_layout.addWidget(self.review_tabs, 1)
        review_view_layout.addWidget(self._wrap_group("Review Context", self.review_context), 1)
        review_view_layout.addWidget(self.review_summary_label)
        review_view_layout.addWidget(self.review_summary_input)
        review_view_layout.addLayout(review_button_row)
        review_view_layout.addWidget(self.review_reason)
        review_split.addWidget(review_view)
        review_split.setSizes([260, 760])
        review_layout.addWidget(review_split)

        self.content_tabs.addTab(self.summary_output, "Overview")
        self.content_tabs.addTab(self.files_tab, "Files")
        self.content_tabs.addTab(self.session_tab, "Session")
        self.content_tabs.addTab(self.report_tab, "Report")
        self.content_tabs.addTab(self.review_tab, "Review")

        lower_split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        lower_split.setChildrenCollapsible(False)
        lower_split.addWidget(self.artifact_tree)
        lower_split.addWidget(self.content_tabs)
        lower_split.setSizes([280, 820])

        layout.addWidget(self.header)
        layout.addWidget(self.meta)
        layout.addLayout(action_row)
        layout.addWidget(self.reason)
        layout.addWidget(lower_split, 1)

        self.materialize_button.clicked.connect(self._emit_materialize)
        self.start_button.clicked.connect(self._emit_start)
        self.report_submit_button.clicked.connect(self._emit_report)
        self.review_accept_button.clicked.connect(lambda: self._emit_decision("accept"))
        self.review_reject_button.clicked.connect(lambda: self._emit_decision("reject"))
        self.file_save_button.clicked.connect(self._emit_file_save)
        self.file_revert_button.clicked.connect(self._revert_current_file)
        self.file_reload_button.clicked.connect(self._reload_current_file)
        self.session_use_button.clicked.connect(self._emit_session_use)
        self.session_focus_terminal_button.clicked.connect(self._emit_session_focus_terminal)
        self.session_scope_add_button.clicked.connect(self._emit_session_scope_add)
        self.session_scope_remove_button.clicked.connect(self._emit_session_scope_remove)
        self.session_scope_freeze_button.clicked.connect(self._emit_session_scope_freeze)
        self.session_ingest_button.clicked.connect(self._emit_session_ingest)

    @property
    def entity_key(self) -> str | None:
        return self._entry.selection.key if self._entry else None

    def update_entry(
        self,
        hierarchy: HierarchyControlRoomState | None,
        entry: HierarchyLaneEntry | None,
        receipts: list[ThreadReceipt] | None = None,
        artifact_changes: dict[str, ArtifactChangeRecord] | None = None,
        bound_session_details: dict[str, dict[str, Any]] | None = None,
        active_session_id: str | None = None,
        report_draft: ReportDraftState | None = None,
        review_draft: str = "",
        preferred_review_decision: Literal["accept", "reject"] | None = None,
    ) -> None:
        self._state = hierarchy
        self._entry = entry
        self._file_status_override = ""
        self._session_status_override = ""
        previous_tab = self.content_tabs.currentWidget()
        previous_session_file = (
            self.session_files_list.currentItem().text().strip()
            if self.session_files_list.currentItem() is not None
            else None
        )
        previous_session_doc = (
            self.session_docs_list.currentItem().text().strip()
            if self.session_docs_list.currentItem() is not None
            else None
        )
        if preferred_review_decision is not None:
            self._review_preferred_decision = preferred_review_decision
        if hierarchy is None or entry is None:
            self.header.setText("No workspace item")
            self.meta.setText("This workspace item is no longer present.")
            self.summary_output.setPlainText("The backing seed, packet, or decision item is missing.")
            self._clear_artifact_views("The backing seed, packet, or decision item is missing.")
            self._apply_action_state(describe_hierarchy_actions(hierarchy, None))
            self._apply_session_state(build_packet_session_state(None, None))
            self._apply_report_state(build_report_workspace_state(None, None))  # type: ignore[arg-type]
            self._apply_review_state(build_review_workspace_state(None, None))  # type: ignore[arg-type]
            return

        self._tab_state = build_workspace_tab_state(
            hierarchy,
            entry,
            receipts or [],
            artifact_changes=artifact_changes or {},
            bound_session_details=bound_session_details,
            active_session_id=active_session_id,
            report_draft=report_draft,
            review_draft=review_draft,
            preferred_review_decision=self._review_preferred_decision,
        )
        self._artifacts_by_id = {artifact.artifact_id: artifact for artifact in self._tab_state.artifacts}
        self._document_cache = {
            artifact_id: document
            for artifact_id, document in self._document_cache.items()
            if artifact_id in self._artifacts_by_id
        }
        self._editor_buffers = {
            artifact_id: buffer
            for artifact_id, buffer in self._editor_buffers.items()
            if artifact_id in self._artifacts_by_id
        }
        self._pinned_artifact_ids = [
            artifact_id for artifact_id in self._pinned_artifact_ids if artifact_id in self._artifacts_by_id
        ]
        if self._selected_artifact_id not in self._artifacts_by_id:
            self._selected_artifact_id = self._tab_state.file_refs[0] if self._tab_state.file_refs else None
        if self._active_file_tab_artifact_id not in self._pinned_artifact_ids:
            self._active_file_tab_artifact_id = None
        self._refresh_editor_buffers_from_disk()

        self.header.setText(self._tab_state.title)
        self.meta.setText(f"{entry.kind} | {entry.subtitle} | {entry.state}")
        self.content_tabs.setTabEnabled(self.content_tabs.indexOf(self.session_tab), entry.kind == "packet")
        self.content_tabs.setTabEnabled(self.content_tabs.indexOf(self.report_tab), entry.kind == "packet")
        self.summary_output.setPlainText(self._tab_state.summary_text)
        self._populate_artifact_tree()
        self._sync_file_tabs()
        self._sync_changed_list()
        if self._selected_artifact_id:
            self._render_preview_document(self._selected_artifact_id, activate_files_tab=False)
            if self._selected_artifact_id in self._tab_state.changed_artifact_ids:
                self._render_review_document(self._selected_artifact_id)
            else:
                self._render_document(
                    self.review_diff_output,
                    self._placeholder_document("Select a changed artifact to review it."),
                )
                self._render_document(
                    self.review_before_output,
                    self._placeholder_document("Select a changed artifact to review it."),
                )
                self._render_document(
                    self.review_after_output,
                    self._placeholder_document("Select a changed artifact to review it."),
                )
                self.review_meta.setText("No changed artifact selected.")
        else:
            self._render_document(
                self.preview_output,
                self._placeholder_document("Select an artifact from the tree to preview it."),
            )
            self._render_document(
                self.review_diff_output,
                self._placeholder_document("Select a changed artifact to review it."),
            )
            self._render_document(
                self.review_before_output,
                self._placeholder_document("Select a changed artifact to review it."),
            )
            self._render_document(
                self.review_after_output,
                self._placeholder_document("Select a changed artifact to review it."),
            )
            self.review_meta.setText("No changed artifact selected.")
        self._apply_action_state(self._tab_state.action_state)
        self._apply_session_state(self._tab_state.session_state)
        if previous_session_file:
            self._select_session_list_item(self.session_files_list, previous_session_file)
        if previous_session_doc:
            self._select_session_list_item(self.session_docs_list, previous_session_doc)
        self._refresh_session_controls()
        self._apply_report_state(self._tab_state.report_state)
        self._apply_review_state(self._tab_state.review_state)
        if previous_tab is not None:
            index = self.content_tabs.indexOf(previous_tab)
            if index >= 0 and self.content_tabs.isTabEnabled(index):
                self.content_tabs.setCurrentIndex(index)

    def set_stale(self, entity_key: str) -> None:
        self._state = None
        self._entry = None
        self.header.setText(f"{entity_key} [stale]")
        self.meta.setText("This workspace item no longer exists in the current hierarchy state.")
        self.summary_output.setPlainText("The underlying item disappeared after refresh.")
        self._clear_artifact_views("No artifact preview is available for a stale workspace item.")
        self._apply_action_state(describe_hierarchy_actions(None, None))
        self._apply_session_state(build_packet_session_state(None, None))
        self._apply_report_state(build_report_workspace_state(None, None))  # type: ignore[arg-type]
        self._apply_review_state(build_review_workspace_state(None, None))  # type: ignore[arg-type]

    def set_actions_busy(self, busy: bool) -> None:
        if busy:
            self.materialize_button.setEnabled(False)
            self.start_button.setEnabled(False)
            return
        self._apply_action_state(self._action_state)

    def set_review_busy(self, busy: bool) -> None:
        self._review_busy = busy
        self._refresh_review_controls()

    def set_report_busy(self, busy: bool) -> None:
        self._report_busy = busy
        self._refresh_report_controls()

    def set_file_busy(self, busy: bool) -> None:
        self._file_busy = busy
        self._refresh_file_controls()

    def set_session_busy(self, busy: bool) -> None:
        self._session_busy = busy
        self._refresh_session_controls()

    def focus_artifact(self, artifact_id: str, pin: bool = False) -> None:
        if artifact_id not in self._artifacts_by_id:
            return
        self._file_status_override = ""
        self._selected_artifact_id = artifact_id
        self._select_artifact_tree_item(artifact_id)
        if pin:
            self._pin_artifact(artifact_id)
            return
        self._render_preview_document(artifact_id)
        if artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(artifact_id)
        self.content_tabs.setCurrentWidget(self.files_tab)

    def focus_review(self, preferred_decision: Literal["accept", "reject"] | None = None) -> None:
        if preferred_decision is not None:
            self._review_preferred_decision = preferred_decision
        if self._tab_state.changed_artifact_ids and self._selected_artifact_id not in self._tab_state.changed_artifact_ids:
            self._selected_artifact_id = self._tab_state.changed_artifact_ids[0]
            self._select_artifact_tree_item(self._selected_artifact_id)
            for index in range(self.changed_list.count()):
                item = self.changed_list.item(index)
                if item.data(QtCore.Qt.UserRole) == self._selected_artifact_id:
                    self.changed_list.setCurrentItem(item)
                    break
            self._render_review_document(self._selected_artifact_id)
            self._render_preview_document(self._selected_artifact_id, activate_files_tab=False)
        self.content_tabs.setCurrentWidget(self.review_tab)
        self._apply_review_state(self._tab_state.review_state)
        self.review_summary_input.setFocus()

    def focus_report(self) -> None:
        self.content_tabs.setCurrentWidget(self.report_tab)
        self._apply_report_state(self._tab_state.report_state)
        self.report_summary_input.setFocus()

    def focus_session(self) -> None:
        self.content_tabs.setCurrentWidget(self.session_tab)
        self._apply_session_state(self._tab_state.session_state)
        if self.session_use_button.isEnabled():
            self.session_use_button.setFocus()

    def _apply_action_state(self, action_state: HierarchyActionState) -> None:
        self._action_state = action_state
        self.materialize_button.setEnabled(action_state.materialize_enabled)
        self.start_button.setEnabled(action_state.start_enabled)
        reasons = [
            action_state.materialize_reason,
            action_state.start_reason,
        ]
        visible = [reason for reason in reasons if reason]
        self.reason.setText("\n".join(visible) if visible else "Selected action is ready.")

    def _apply_session_state(self, session_state: PacketSessionState) -> None:
        self.session_header.setText(
            " | ".join(
                [
                    f"Packet: {session_state.packet_id or 'none'}",
                    f"Assignment: {session_state.assignment_id or 'none'}",
                    f"Session: {session_state.session_id or 'none'}",
                ]
            )
        )
        self.session_assignment_value.setText(session_state.assignment_id or "none")
        self.session_id_value.setText(session_state.session_id or "none")
        self.session_mode_value.setText(session_state.session_mode or "none")
        self.session_runtime_status_value.setText(session_state.session_status or "none")
        self.session_role_value.setText(session_state.hierarchy_role or "none")
        self.session_scope_value.setText("frozen" if session_state.scope_frozen else "mutable")

        self.session_files_list.clear()
        for value in session_state.selected_files:
            self.session_files_list.addItem(value)
        self.session_docs_list.clear()
        for value in session_state.selected_docs:
            self.session_docs_list.addItem(value)

        self._refresh_session_controls()

    def _apply_report_state(self, report_state: ReportWorkspaceState) -> None:
        header_lines = [
            f"Packet: {report_state.packet_id or 'none'}",
            f"Assignment: {report_state.assignment_id or 'none'}",
            f"Session: {report_state.session_id or 'none'}",
            f"Status: {self._entry.state if self._entry else 'none'}",
        ]
        self.report_header.setText(" | ".join(header_lines))
        self.report_changed_output.setPlainText(
            "\n".join(report_state.changed_artifact_ids) if report_state.changed_artifact_ids else "none"
        )
        with QtCore.QSignalBlocker(self.report_outcome):
            index = self.report_outcome.findData(report_state.outcome)
            self.report_outcome.setCurrentIndex(index if index >= 0 else 0)
        with QtCore.QSignalBlocker(self.report_summary_input):
            self.report_summary_input.setPlainText(report_state.summary)
        with QtCore.QSignalBlocker(self.report_proof_input):
            self.report_proof_input.setPlainText("\n".join(report_state.proof_refs))
        with QtCore.QSignalBlocker(self.report_risks_input):
            self.report_risks_input.setPlainText("\n".join(report_state.risks))
        with QtCore.QSignalBlocker(self.report_escalation_input):
            self.report_escalation_input.setPlainText(report_state.escalation)
        with QtCore.QSignalBlocker(self.report_session_checkbox):
            self.report_session_checkbox.setChecked(report_state.include_bound_session_checked)
        self.report_session_checkbox.setVisible(report_state.include_bound_session_available)
        self._refresh_report_controls()

    def _apply_review_state(self, review_state) -> None:
        header_lines = [
            f"Packet: {review_state.packet_id or 'none'}",
            f"Report: {review_state.report_id or 'none'}",
            f"Attempt: {review_state.attempt if review_state.attempt is not None else 'none'}",
            f"Outcome: {review_state.report_outcome or 'none'}",
            f"Expected decider: {review_state.expected_decider_role or 'none'}",
            f"Status: {self._entry.state if self._entry else 'none'}",
        ]
        self.review_header.setText(" | ".join(header_lines))
        context_lines = [
            f"Report summary: {review_state.context.report_summary}",
            f"Proof refs: {', '.join(review_state.proof_refs) if review_state.proof_refs else 'none'}",
            f"Risks: {', '.join(review_state.risks) if review_state.risks else 'none'}",
            f"Escalation: {review_state.escalation or 'none'}",
            f"Latest decision summary: {review_state.latest_decision_summary or 'none'}",
        ]
        if review_state.context.latest_receipt_title:
            context_lines.append(
                f"Latest receipt: {review_state.context.latest_receipt_title} | {review_state.context.latest_receipt_body}"
            )
        self.review_context.setPlainText("\n".join(context_lines))
        with QtCore.QSignalBlocker(self.review_summary_input):
            if self.review_summary_input.text() != review_state.decision.draft_summary:
                self.review_summary_input.setText(review_state.decision.draft_summary)
        if self._review_preferred_decision == "accept":
            self.review_intent.setText("Selected action: accept")
        elif self._review_preferred_decision == "reject":
            self.review_intent.setText("Selected action: reject")
        else:
            self.review_intent.setText("Selected action: none")
        self._refresh_review_controls()

    def _refresh_session_controls(self) -> None:
        session_state = self._tab_state.session_state
        has_selected_file = self.session_files_list.currentItem() is not None
        self.session_use_button.setEnabled(
            session_state.can_use_session and not self._session_busy
        )
        self.session_focus_terminal_button.setEnabled(
            session_state.can_focus_terminal and not self._session_busy
        )
        self.session_scope_add_button.setEnabled(
            session_state.can_mutate_scope and not self._session_busy
        )
        self.session_scope_remove_button.setEnabled(
            session_state.can_mutate_scope and has_selected_file and not self._session_busy
        )
        self.session_scope_freeze_button.setEnabled(
            session_state.can_mutate_scope and not self._session_busy
        )
        self.session_ingest_button.setEnabled(
            session_state.can_mutate_scope and not self._session_busy
        )
        if self._session_status_override:
            self.session_status.setText(self._session_status_override)
        elif self._session_busy:
            self.session_status.setText("Running packet session action...")
        else:
            self.session_status.setText(session_state.status_text or session_state.disabled_reason)

    def _populate_artifact_tree(self) -> None:
        with QtCore.QSignalBlocker(self.artifact_tree):
            self.artifact_tree.clear()
            selected_item: QtWidgets.QTreeWidgetItem | None = None
            buckets = [
                ("docs", "Docs"),
                ("write_scope", "Write Scope"),
                ("proof", "Proof / Linked Files"),
                ("changed", "Changed Files"),
            ]
            for bucket_id, label in buckets:
                members = [
                    artifact
                    for artifact in self._tab_state.artifacts
                    if bucket_id in artifact.bucket_memberships
                ]
                if not members:
                    continue
                bucket_item = QtWidgets.QTreeWidgetItem([label])
                bucket_item.setFlags(QtCore.Qt.ItemIsEnabled)
                bucket_item.setForeground(0, _brush("#f0c06a"))
                self.artifact_tree.addTopLevelItem(bucket_item)
                for artifact in members:
                    artifact_item = QtWidgets.QTreeWidgetItem([artifact.label])
                    artifact_item.setData(0, QtCore.Qt.UserRole, artifact.artifact_id)
                    bucket_item.addChild(artifact_item)
                    if artifact.artifact_id == self._selected_artifact_id:
                        selected_item = artifact_item
                bucket_item.setExpanded(True)
            if selected_item is not None:
                self.artifact_tree.setCurrentItem(selected_item)

    def _sync_file_tabs(self) -> None:
        current_artifact_id = self._current_file_artifact_id()
        while self.file_tabs.count() > 1:
            widget = self.file_tabs.widget(1)
            self.file_tabs.removeTab(1)
            widget.deleteLater()
        for artifact_id in self._pinned_artifact_ids:
            widget = self._create_editor_widget(artifact_id)
            self.file_tabs.addTab(widget, Path(artifact_id).name)
        self._refresh_file_tab_labels()
        if self._active_file_tab_artifact_id:
            for index in range(1, self.file_tabs.count()):
                widget = self.file_tabs.widget(index)
                if widget.property("artifact_id") == self._active_file_tab_artifact_id:
                    self.file_tabs.setCurrentIndex(index)
                    self._refresh_file_controls()
                    return
        if current_artifact_id and current_artifact_id == self._selected_artifact_id:
            self.file_tabs.setCurrentIndex(0)
            self._refresh_file_controls()
            return
        self.file_tabs.setCurrentIndex(0)
        self._refresh_file_controls()

    def _sync_changed_list(self) -> None:
        with QtCore.QSignalBlocker(self.changed_list):
            self.changed_list.clear()
            selected_item: QtWidgets.QListWidgetItem | None = None
            for artifact_id in self._tab_state.changed_artifact_ids:
                item = QtWidgets.QListWidgetItem(artifact_id)
                item.setData(QtCore.Qt.UserRole, artifact_id)
                self.changed_list.addItem(item)
                if artifact_id == self._selected_artifact_id:
                    selected_item = item
            if selected_item is not None:
                self.changed_list.setCurrentItem(selected_item)

    def _preview_selected_artifact(self) -> None:
        item = self.artifact_tree.currentItem()
        if item is None:
            return
        artifact_id = item.data(0, QtCore.Qt.UserRole)
        if not isinstance(artifact_id, str):
            return
        self._file_status_override = ""
        self._selected_artifact_id = artifact_id
        self._render_preview_document(artifact_id)
        if artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(artifact_id)

    def _pin_tree_artifact(self, item: QtWidgets.QTreeWidgetItem, *_args: Any) -> None:
        artifact_id = item.data(0, QtCore.Qt.UserRole)
        if isinstance(artifact_id, str):
            self._pin_artifact(artifact_id)

    def _preview_selected_changed_artifact(self) -> None:
        item = self.changed_list.currentItem()
        if item is None:
            return
        artifact_id = item.data(QtCore.Qt.UserRole)
        if not isinstance(artifact_id, str):
            return
        self._file_status_override = ""
        self._selected_artifact_id = artifact_id
        self._render_review_document(artifact_id)
        self._select_artifact_tree_item(artifact_id)
        self._render_preview_document(artifact_id, activate_files_tab=False)

    def _activate_changed_artifact(self, item: QtWidgets.QListWidgetItem) -> None:
        artifact_id = item.data(QtCore.Qt.UserRole)
        if isinstance(artifact_id, str):
            self._pin_artifact(artifact_id)

    def _pin_artifact(self, artifact_id: str) -> None:
        if artifact_id not in self._artifacts_by_id:
            return
        self._file_status_override = ""
        self._ensure_editor_buffer(artifact_id)
        if artifact_id not in self._pinned_artifact_ids:
            self._pinned_artifact_ids.append(artifact_id)
        self._active_file_tab_artifact_id = artifact_id
        self._sync_file_tabs()
        self.content_tabs.setCurrentWidget(self.files_tab)

    def _close_pinned_file_tab(self, index: int) -> None:
        if index <= 0:
            return
        widget = self.file_tabs.widget(index)
        artifact_id = widget.property("artifact_id")
        if isinstance(artifact_id, str) and artifact_id in self._pinned_artifact_ids:
            self._pinned_artifact_ids.remove(artifact_id)
            if self._active_file_tab_artifact_id == artifact_id:
                self._active_file_tab_artifact_id = None
        self.file_tabs.removeTab(index)
        widget.deleteLater()
        self._refresh_file_tab_labels()
        self._refresh_file_controls()

    def _sync_active_file_tab(self, index: int) -> None:
        if index <= 0:
            self._active_file_tab_artifact_id = None
            self._refresh_file_controls()
            return
        widget = self.file_tabs.widget(index)
        artifact_id = widget.property("artifact_id")
        if isinstance(artifact_id, str):
            self._active_file_tab_artifact_id = artifact_id
            self._selected_artifact_id = artifact_id
            self._select_artifact_tree_item(artifact_id)
            if artifact_id in self._tab_state.changed_artifact_ids:
                self._render_review_document(artifact_id)
        self._refresh_file_controls()

    def _select_artifact_tree_item(self, artifact_id: str) -> None:
        with QtCore.QSignalBlocker(self.artifact_tree):
            iterator = QtWidgets.QTreeWidgetItemIterator(self.artifact_tree)
            while iterator.value():
                item = iterator.value()
                if item.data(0, QtCore.Qt.UserRole) == artifact_id:
                    self.artifact_tree.setCurrentItem(item)
                    return
                iterator += 1

    def _select_session_list_item(self, widget: QtWidgets.QListWidget, text: str) -> None:
        with QtCore.QSignalBlocker(widget):
            for index in range(widget.count()):
                item = widget.item(index)
                if item.text().strip() == text:
                    widget.setCurrentItem(item)
                    return

    def _workspace_kind(self) -> str:
        if self._tab_state.workspace_kind in {"seed", "packet", "decision"}:
            return self._tab_state.workspace_kind
        return "packet"

    def _write_targets(self) -> list[str]:
        return sorted(
            {
                artifact.relative_path
                for artifact in self._tab_state.artifacts
                if "write_scope" in artifact.bucket_memberships
            }
        )

    def _load_document(self, artifact_id: str, refresh: bool = False) -> ArtifactDocumentState:
        if not refresh and artifact_id in self._document_cache:
            return self._document_cache[artifact_id]
        artifact = self._artifacts_by_id.get(artifact_id)
        if artifact is None:
            return self._placeholder_document("Artifact is no longer available.")
        if self._artifact_reader is None:
            return self._placeholder_document(f"Preview is not wired for {artifact.relative_path}.")
        try:
            preview = self._artifact_reader(
                artifact.relative_path,
                workspace_kind=self._workspace_kind(),
                write_targets=self._write_targets(),
            )
        except Exception as exc:
            document = self._placeholder_document(str(exc), artifact_id=artifact_id, relative_path=artifact.relative_path)
        else:
            if isinstance(preview, FilePreviewResult):
                document = ArtifactDocumentState(
                    artifact_id=artifact_id,
                    relative_path=preview.relative_path,
                    title=preview.title,
                    content=preview.content,
                    is_placeholder=False,
                    exists_on_disk=preview.exists_on_disk,
                    is_binary=preview.is_binary,
                    is_truncated=preview.is_truncated,
                    size_bytes=preview.size_bytes,
                    modified_time_ns=preview.modified_time_ns,
                    can_edit=preview.can_edit,
                    edit_reason=preview.edit_reason,
                    is_new_target=preview.is_new_target,
                    message=preview.message,
                )
            else:
                document = self._placeholder_document(
                    f"Unexpected preview result for {artifact.relative_path}.",
                    artifact_id=artifact_id,
                    relative_path=artifact.relative_path,
                )
        self._document_cache[artifact_id] = document
        return document

    def _make_editor_buffer(self, document: ArtifactDocumentState) -> EditorBufferState:
        return EditorBufferState(
            artifact_id=document.artifact_id or "",
            relative_path=document.relative_path or document.title,
            buffer_text=document.content,
            saved_text=document.content,
            modified_time_ns=document.modified_time_ns,
            is_dirty=False,
            is_new_file=document.is_new_target,
            is_editable=document.can_edit,
            edit_reason=document.edit_reason,
            has_disk_conflict=False,
            exists_on_disk=document.exists_on_disk,
            is_binary=document.is_binary,
            is_truncated=document.is_truncated,
            size_bytes=document.size_bytes,
            message=document.message,
        )

    def _ensure_editor_buffer(self, artifact_id: str, refresh_from_disk: bool = False) -> EditorBufferState | None:
        artifact = self._artifacts_by_id.get(artifact_id)
        if artifact is None:
            return None
        existing = self._editor_buffers.get(artifact_id)
        if existing is None:
            document = self._load_document(artifact_id, refresh=refresh_from_disk)
            buffer = self._make_editor_buffer(document)
            self._editor_buffers[artifact_id] = buffer
            return buffer
        if not refresh_from_disk:
            return existing

        document = self._load_document(artifact_id, refresh=True)
        disk_changed = (
            existing.modified_time_ns != document.modified_time_ns
            or existing.exists_on_disk != document.exists_on_disk
            or existing.is_new_file != document.is_new_target
        )
        existing.is_editable = document.can_edit
        existing.edit_reason = document.edit_reason
        existing.is_binary = document.is_binary
        existing.is_truncated = document.is_truncated
        existing.size_bytes = document.size_bytes
        if existing.is_dirty:
            if disk_changed:
                existing.has_disk_conflict = True
                existing.exists_on_disk = document.exists_on_disk
                existing.is_new_file = document.is_new_target
                existing.message = "Disk changed since this buffer was loaded. Reload to discard local edits."
        else:
            existing.buffer_text = document.content
            existing.saved_text = document.content
            existing.modified_time_ns = document.modified_time_ns
            existing.is_dirty = False
            existing.has_disk_conflict = False
            existing.exists_on_disk = document.exists_on_disk
            existing.is_new_file = document.is_new_target
            existing.message = document.message
        return existing

    def _refresh_editor_buffers_from_disk(self) -> None:
        for artifact_id in list(self._editor_buffers):
            self._ensure_editor_buffer(artifact_id, refresh_from_disk=True)

    def _create_editor_widget(self, artifact_id: str) -> QtWidgets.QPlainTextEdit:
        widget = QtWidgets.QPlainTextEdit()
        widget.setProperty("artifact_id", artifact_id)
        widget.textChanged.connect(
            lambda artifact_id=artifact_id, widget=widget: self._handle_document_text_changed(artifact_id, widget)
        )
        buffer = self._ensure_editor_buffer(artifact_id)
        if buffer is not None:
            self._apply_buffer_to_widget(widget, buffer)
        return widget

    def _artifact_widgets(self, artifact_id: str) -> list[QtWidgets.QPlainTextEdit]:
        widgets: list[QtWidgets.QPlainTextEdit] = []
        if self.preview_output.property("artifact_id") == artifact_id:
            widgets.append(self.preview_output)
        for index in range(1, self.file_tabs.count()):
            widget = self.file_tabs.widget(index)
            if isinstance(widget, QtWidgets.QPlainTextEdit) and widget.property("artifact_id") == artifact_id:
                widgets.append(widget)
        return widgets

    def _apply_buffer_to_widget(self, widget: QtWidgets.QPlainTextEdit, buffer: EditorBufferState) -> None:
        with QtCore.QSignalBlocker(widget):
            widget.setReadOnly(not buffer.is_editable or buffer.has_disk_conflict or self._file_busy)
            widget.setPlainText(buffer.buffer_text)

    def _sync_buffer_widgets(self, artifact_id: str) -> None:
        buffer = self._editor_buffers.get(artifact_id)
        if buffer is None:
            return
        self._syncing_editor_widgets = True
        try:
            for widget in self._artifact_widgets(artifact_id):
                self._apply_buffer_to_widget(widget, buffer)
        finally:
            self._syncing_editor_widgets = False
        self._refresh_file_tab_labels()
        self._refresh_file_controls()

    def _current_file_artifact_id(self) -> str | None:
        index = self.file_tabs.currentIndex()
        if index > 0:
            widget = self.file_tabs.widget(index)
            artifact_id = widget.property("artifact_id")
            return artifact_id if isinstance(artifact_id, str) else None
        artifact_id = self.preview_output.property("artifact_id")
        if isinstance(artifact_id, str):
            return artifact_id
        return self._selected_artifact_id

    def _current_editor_buffer(self) -> EditorBufferState | None:
        artifact_id = self._current_file_artifact_id()
        if artifact_id is None:
            return None
        return self._ensure_editor_buffer(artifact_id)

    def _refresh_file_tab_labels(self) -> None:
        preview_artifact_id = self.preview_output.property("artifact_id")
        if isinstance(preview_artifact_id, str) and preview_artifact_id in self._editor_buffers:
            preview_buffer = self._editor_buffers[preview_artifact_id]
            label = f"Preview | {Path(preview_buffer.relative_path).name}"
            if preview_buffer.is_dirty:
                label += " *"
            self.file_tabs.setTabText(0, label)
        else:
            self.file_tabs.setTabText(0, "Preview")
        for index in range(1, self.file_tabs.count()):
            widget = self.file_tabs.widget(index)
            artifact_id = widget.property("artifact_id")
            if not isinstance(artifact_id, str):
                continue
            buffer = self._editor_buffers.get(artifact_id)
            label = Path(artifact_id).name if buffer is None else Path(buffer.relative_path).name
            if buffer is not None and buffer.is_dirty:
                label += " *"
            self.file_tabs.setTabText(index, label)

    def _refresh_file_controls(self) -> None:
        buffer = self._current_editor_buffer()
        if buffer is None:
            self.file_path_label.setText("No file selected")
            self.file_status.setText(self._file_status_override or "Select an artifact to inspect it.")
            self.file_save_button.setEnabled(False)
            self.file_revert_button.setEnabled(False)
            self.file_reload_button.setEnabled(False)
            return

        label = buffer.relative_path
        if buffer.is_new_file:
            label += " [new]"
        self.file_path_label.setText(label)

        if self._file_status_override:
            status = self._file_status_override
        elif self._file_busy:
            status = "Saving file..."
        elif buffer.has_disk_conflict:
            status = "Disk conflict detected. Reload to discard local edits."
        elif buffer.is_editable:
            status = buffer.message or buffer.edit_reason or "Editable write-scope target."
        else:
            status = buffer.edit_reason or buffer.message or "Preview only."
        self.file_status.setText(status)
        self.file_save_button.setEnabled(
            buffer.is_editable and buffer.is_dirty and not buffer.has_disk_conflict and not self._file_busy
        )
        self.file_revert_button.setEnabled(buffer.is_dirty and not self._file_busy)
        self.file_reload_button.setEnabled((buffer.exists_on_disk or buffer.has_disk_conflict) and not self._file_busy)

    def _render_preview_document(self, artifact_id: str, activate_files_tab: bool = True) -> None:
        buffer = self._ensure_editor_buffer(artifact_id)
        if buffer is None:
            return
        self.preview_output.setProperty("artifact_id", artifact_id)
        self._sync_buffer_widgets(artifact_id)
        self.file_tabs.setCurrentIndex(0)
        if activate_files_tab:
            self.content_tabs.setCurrentWidget(self.files_tab)

    def _render_review_document(self, artifact_id: str) -> None:
        buffer = self._ensure_editor_buffer(artifact_id)
        if buffer is None:
            return
        change = self._tab_state.artifact_changes.get(artifact_id)
        if change is not None and not change.diff_unavailable_reason:
            diff_text = _render_unified_diff(change.relative_path, change.before_text, change.after_text)
            before_text = change.before_text
            after_text = change.after_text
            self.review_tabs.setCurrentWidget(self.review_diff_output)
        else:
            reason = (
                change.diff_unavailable_reason
                if change is not None and change.diff_unavailable_reason
                else "No in-app diff available for this artifact yet. Showing the current artifact preview."
            )
            diff_text = reason
            before_text = ""
            after_text = buffer.buffer_text
            if self.review_tabs.currentWidget() is self.review_diff_output:
                self.review_tabs.setCurrentWidget(self.review_after_output)
        with QtCore.QSignalBlocker(self.review_diff_output):
            self.review_diff_output.setPlainText(diff_text)
        with QtCore.QSignalBlocker(self.review_before_output):
            self.review_before_output.setPlainText(before_text)
        with QtCore.QSignalBlocker(self.review_after_output):
            self.review_after_output.setPlainText(after_text)
        latest_receipt = self._latest_receipt_for_artifact(artifact_id)
        proof_refs = ", ".join(self._tab_state.review_state.proof_refs[:4]) or "none"
        lines = [
            f"Changed file: {artifact_id}",
            f"Last receipt: {latest_receipt.title if latest_receipt else 'none'}",
            f"Entity: {self._tab_state.entity_key or 'none'}",
            f"Proof refs: {proof_refs}",
        ]
        if change is not None:
            if change.created:
                lines.append("Captured change: created in-app")
            elif change.diff_unavailable_reason:
                lines.append(f"Diff availability: {change.diff_unavailable_reason}")
            else:
                lines.append("Captured change: in-app save diff ready")
        if latest_receipt:
            lines.append(f"Receipt summary: {latest_receipt.body}")
        self.review_meta.setText("\n".join(lines))

    def _latest_receipt_for_artifact(self, artifact_id: str) -> ThreadReceipt | None:
        for receipt in reversed(self._tab_state.receipts):
            if artifact_id in receipt.files_changed:
                return receipt
        return self._tab_state.receipts[-1] if self._tab_state.receipts else None

    def _render_document(self, widget: QtWidgets.QPlainTextEdit, document: ArtifactDocumentState) -> None:
        with QtCore.QSignalBlocker(widget):
            widget.setPlainText(document.content)

    def _placeholder_document(
        self,
        message: str,
        artifact_id: str | None = None,
        relative_path: str | None = None,
    ) -> ArtifactDocumentState:
        return ArtifactDocumentState(
            artifact_id=artifact_id,
            relative_path=relative_path,
            title=relative_path or "Preview",
            content="",
            is_placeholder=True,
            exists_on_disk=False,
            is_binary=False,
            is_truncated=False,
            size_bytes=None,
            modified_time_ns=None,
            can_edit=False,
            edit_reason=message,
            is_new_target=False,
            message=message,
        )

    def _handle_preview_text_changed(self) -> None:
        artifact_id = self.preview_output.property("artifact_id")
        if isinstance(artifact_id, str):
            self._handle_document_text_changed(artifact_id, self.preview_output)

    def _handle_document_text_changed(self, artifact_id: str, widget: QtWidgets.QPlainTextEdit) -> None:
        if self._syncing_editor_widgets:
            return
        buffer = self._ensure_editor_buffer(artifact_id)
        if buffer is None:
            return
        buffer.buffer_text = widget.toPlainText()
        buffer.is_dirty = buffer.buffer_text != buffer.saved_text
        self._file_status_override = ""
        self._sync_buffer_widgets(artifact_id)
        if artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(artifact_id)

    def _emit_file_save(self) -> None:
        buffer = self._current_editor_buffer()
        if buffer is None:
            return
        if not buffer.is_editable or not buffer.is_dirty or buffer.has_disk_conflict:
            self._refresh_file_controls()
            return
        self._file_status_override = ""
        diff_unavailable_reason: str | None = None
        if buffer.is_binary:
            diff_unavailable_reason = "Binary artifacts do not have an in-app text diff."
        elif buffer.is_truncated:
            diff_unavailable_reason = "Truncated previews are read-only in-app."
        self.file_save_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": self._entry.packet_id if self._entry and self._entry.kind in {"packet", "decision"} else None,
                "seedRef": self._entry.selection.key if self._entry and self._entry.kind == "seed" else None,
                "relativePath": buffer.relative_path,
                "content": buffer.buffer_text,
                "writeTargets": self._write_targets(),
                "expectedModifiedTimeNs": buffer.modified_time_ns,
                "allowCreate": buffer.is_new_file and not buffer.exists_on_disk,
                "artifactChange": {
                    "artifactId": buffer.artifact_id,
                    "relativePath": buffer.relative_path,
                    "beforeText": "" if diff_unavailable_reason else buffer.saved_text,
                    "afterText": "" if diff_unavailable_reason else buffer.buffer_text,
                    "beforeExistsOnDisk": buffer.exists_on_disk,
                    "beforeModifiedTimeNs": buffer.modified_time_ns,
                    "created": buffer.is_new_file and not buffer.exists_on_disk,
                    "diffUnavailableReason": diff_unavailable_reason,
                },
            }
        )

    def _revert_current_file(self) -> None:
        buffer = self._current_editor_buffer()
        if buffer is None:
            return
        buffer.buffer_text = buffer.saved_text
        buffer.is_dirty = False
        buffer.has_disk_conflict = False
        self._file_status_override = ""
        self._sync_buffer_widgets(buffer.artifact_id)
        if buffer.artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(buffer.artifact_id)

    def _reload_current_file(self) -> None:
        artifact_id = self._current_file_artifact_id()
        if artifact_id is None:
            return
        self._file_status_override = ""
        self._editor_buffers.pop(artifact_id, None)
        self._document_cache.pop(artifact_id, None)
        self._ensure_editor_buffer(artifact_id, refresh_from_disk=True)
        self._sync_buffer_widgets(artifact_id)
        if artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(artifact_id)

    def _update_artifact_after_save(self, artifact_id: str) -> None:
        artifact = self._artifacts_by_id.get(artifact_id)
        if artifact is None:
            return
        updated = type(artifact)(
            artifact_id=artifact.artifact_id,
            relative_path=artifact.relative_path,
            label=artifact.relative_path,
            bucket_memberships=artifact.bucket_memberships,
            exists_on_disk=True,
            is_editable=artifact.is_editable,
            edit_reason=artifact.edit_reason,
            is_new_target=False,
        )
        self._artifacts_by_id[artifact_id] = updated
        for index, existing in enumerate(self._tab_state.artifacts):
            if existing.artifact_id == artifact_id:
                self._tab_state.artifacts[index] = updated
                break
        self._populate_artifact_tree()

    def apply_file_save_result(self, result: dict[str, Any]) -> None:
        artifact_id = result.get("savedPath")
        if not isinstance(artifact_id, str):
            return
        buffer = self._ensure_editor_buffer(artifact_id)
        if buffer is None:
            return
        modified_time_ns = result.get("modifiedTimeNs")
        buffer.saved_text = buffer.buffer_text
        buffer.modified_time_ns = modified_time_ns if isinstance(modified_time_ns, int) else None
        buffer.is_dirty = False
        buffer.has_disk_conflict = False
        buffer.exists_on_disk = True
        buffer.is_new_file = False
        buffer.message = str(result.get("message") or "File saved.")
        self._file_status_override = buffer.message
        self._update_artifact_after_save(artifact_id)
        self._sync_buffer_widgets(artifact_id)
        if artifact_id in self._tab_state.changed_artifact_ids:
            self._render_review_document(artifact_id)

    def show_file_save_error(self, message: str) -> None:
        self._file_status_override = message
        buffer = self._current_editor_buffer()
        if buffer is not None and "conflict" in message.lower():
            buffer.has_disk_conflict = True
            self._sync_buffer_widgets(buffer.artifact_id)
        self._refresh_file_controls()

    def show_report_error(self, message: str) -> None:
        self._report_status_override = message
        self._refresh_report_controls()

    def show_session_error(self, message: str) -> None:
        self._session_status_override = message
        self._refresh_session_controls()

    def _clear_artifact_views(self, message: str) -> None:
        self._artifacts_by_id = {}
        self._document_cache = {}
        self._editor_buffers = {}
        self._selected_artifact_id = None
        self._pinned_artifact_ids = []
        self._active_file_tab_artifact_id = None
        self._file_status_override = ""
        self.artifact_tree.clear()
        self.changed_list.clear()
        self.preview_output.setProperty("artifact_id", None)
        self._sync_file_tabs()
        placeholder = self._placeholder_document(message)
        self._render_document(self.preview_output, placeholder)
        self._render_document(self.review_diff_output, placeholder)
        self._render_document(self.review_before_output, placeholder)
        self._render_document(self.review_after_output, placeholder)
        self.report_header.setText(message)
        self.report_changed_output.setPlainText(message)
        self.session_header.setText(message)
        self.session_status.setText(message)
        self.session_assignment_value.setText("none")
        self.session_id_value.setText("none")
        self.session_mode_value.setText("none")
        self.session_runtime_status_value.setText("none")
        self.session_role_value.setText("none")
        self.session_scope_value.setText("mutable")
        self.session_files_list.clear()
        self.session_docs_list.clear()
        with QtCore.QSignalBlocker(self.report_summary_input):
            self.report_summary_input.clear()
        with QtCore.QSignalBlocker(self.report_proof_input):
            self.report_proof_input.clear()
        with QtCore.QSignalBlocker(self.report_risks_input):
            self.report_risks_input.clear()
        with QtCore.QSignalBlocker(self.report_escalation_input):
            self.report_escalation_input.clear()
        with QtCore.QSignalBlocker(self.report_session_checkbox):
            self.report_session_checkbox.setChecked(False)
        self.report_reason.setText(message)
        self.review_meta.setText(message)
        self.review_context.setPlainText(message)
        with QtCore.QSignalBlocker(self.review_summary_input):
            self.review_summary_input.clear()
        self.review_reason.setText(message)
        self._session_status_override = ""
        self._refresh_session_controls()
        self._refresh_file_controls()

    def _emit_materialize(self) -> None:
        if self._action_state.materialize_enabled and self._action_state.materialize_seed_ref:
            self.materialize_requested.emit(self._action_state.materialize_seed_ref)

    def _emit_start(self) -> None:
        if self._action_state.start_enabled and self._action_state.start_packet_id:
            self.start_requested.emit(self._action_state.start_packet_id)

    def _emit_report(self) -> None:
        report_state = self._tab_state.report_state
        summary = self.report_summary_input.toPlainText().strip()
        if not report_state.is_reportable or not report_state.packet_id or not summary:
            self._refresh_report_controls()
            return
        self._report_status_override = ""
        outcome = self.report_outcome.currentData()
        self.report_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": report_state.packet_id,
                "outcome": outcome if isinstance(outcome, str) else "completed",
                "summary": summary,
                "filesChanged": list(report_state.changed_artifact_ids),
                "proofRefs": _parse_multiline_list(self.report_proof_input.toPlainText()),
                "risks": _parse_multiline_list(self.report_risks_input.toPlainText()),
                "escalation": self.report_escalation_input.toPlainText().strip() or None,
                "fromSession": report_state.include_bound_session_available and self.report_session_checkbox.isChecked(),
                "sessionId": report_state.session_id,
            }
        )

    def _emit_session_use(self) -> None:
        session_state = self._tab_state.session_state
        if not session_state.can_use_session or not session_state.session_id:
            self._refresh_session_controls()
            return
        self._session_status_override = ""
        self.session_use_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "assignmentId": session_state.assignment_id,
                "sessionId": session_state.session_id,
            }
        )

    def _emit_session_focus_terminal(self) -> None:
        session_state = self._tab_state.session_state
        if not session_state.can_focus_terminal:
            self._refresh_session_controls()
            return
        self.session_focus_terminal_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "sessionId": session_state.session_id,
            }
        )

    def _emit_session_scope_add(self) -> None:
        session_state = self._tab_state.session_state
        if not session_state.can_mutate_scope or not session_state.session_id:
            self._refresh_session_controls()
            return
        self._session_status_override = ""
        self.session_scope_add_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "assignmentId": session_state.assignment_id,
                "sessionId": session_state.session_id,
            }
        )

    def _emit_session_scope_remove(self) -> None:
        session_state = self._tab_state.session_state
        item = self.session_files_list.currentItem()
        selected_file = item.text().strip() if item is not None else ""
        if not session_state.can_mutate_scope or not session_state.session_id or not selected_file:
            self._refresh_session_controls()
            return
        self._session_status_override = ""
        self.session_scope_remove_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "assignmentId": session_state.assignment_id,
                "sessionId": session_state.session_id,
                "selectedFile": selected_file,
            }
        )

    def _emit_session_scope_freeze(self) -> None:
        session_state = self._tab_state.session_state
        if not session_state.can_mutate_scope or not session_state.session_id:
            self._refresh_session_controls()
            return
        self._session_status_override = ""
        self.session_scope_freeze_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "assignmentId": session_state.assignment_id,
                "sessionId": session_state.session_id,
            }
        )

    def _emit_session_ingest(self) -> None:
        session_state = self._tab_state.session_state
        if not session_state.can_mutate_scope or not session_state.session_id:
            self._refresh_session_controls()
            return
        self._session_status_override = ""
        self.session_ingest_requested.emit(
            {
                "entityKey": self.entity_key,
                "packetId": session_state.packet_id,
                "assignmentId": session_state.assignment_id,
                "sessionId": session_state.session_id,
            }
        )

    def _emit_decision(self, decision: str) -> None:
        summary = self.review_summary_input.text().strip()
        if (
            self._action_state.decide_enabled
            and self._action_state.decision_packet_id
            and self._action_state.decision_report_id
            and self._action_state.decision_decider_role
            and summary
        ):
            self.decision_requested.emit(
                self._action_state.decision_packet_id,
                self._action_state.decision_report_id,
                self._action_state.decision_decider_role,
                decision,
                summary,
            )
            self._review_preferred_decision = decision

    def _refresh_review_controls(self) -> None:
        has_summary = bool(self.review_summary_input.text().strip())
        review_state = self._tab_state.review_state
        self.review_summary_input.setEnabled(not self._review_busy and not review_state.is_read_only)
        self.review_accept_button.setEnabled(
            review_state.can_accept and not self._review_busy and has_summary
        )
        self.review_reject_button.setEnabled(
            review_state.can_reject and not self._review_busy and has_summary
        )
        if self._review_busy:
            self.review_reason.setText("Submitting review decision...")
        elif not has_summary and not review_state.is_read_only:
            self.review_reason.setText("Enter a non-empty decision summary to accept or reject.")
        else:
            self.review_reason.setText(review_state.review_status_text)

    def _refresh_report_controls(self) -> None:
        report_state = self._tab_state.report_state
        has_summary = bool(self.report_summary_input.toPlainText().strip())
        widgets = [
            self.report_outcome,
            self.report_summary_input,
            self.report_proof_input,
            self.report_risks_input,
            self.report_escalation_input,
            self.report_session_checkbox,
        ]
        for widget in widgets:
            widget.setEnabled(report_state.is_reportable and not self._report_busy)
        self.report_session_checkbox.setVisible(report_state.include_bound_session_available)
        self.report_submit_button.setEnabled(report_state.is_reportable and has_summary and not self._report_busy)
        if self._report_status_override:
            self.report_reason.setText(self._report_status_override)
        elif self._report_busy:
            self.report_reason.setText("Submitting packet report...")
        elif not has_summary and report_state.is_reportable:
            self.report_reason.setText("Enter a non-empty report summary before submitting.")
        else:
            self.report_reason.setText(report_state.status_text)

    def _emit_review_draft_changed(self, text: str) -> None:
        self._refresh_review_controls()
        if self.entity_key is not None:
            self.review_draft_changed.emit(self.entity_key, text)

    def _emit_report_draft_changed(self) -> None:
        self._refresh_report_controls()
        if self.entity_key is None:
            return
        outcome = self.report_outcome.currentData()
        draft = ReportDraftState(
            outcome=outcome if isinstance(outcome, str) else "completed",
            summary=self.report_summary_input.toPlainText(),
            proof_refs=_parse_multiline_list(self.report_proof_input.toPlainText()),
            risks=_parse_multiline_list(self.report_risks_input.toPlainText()),
            escalation=self.report_escalation_input.toPlainText(),
            include_bound_session_checked=self.report_session_checkbox.isChecked(),
        )
        self.report_draft_changed.emit(self.entity_key, draft)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        group_layout = QtWidgets.QVBoxLayout(group)
        group_layout.addWidget(widget)
        return group


class MissionControlPanel(QtWidgets.QWidget):
    launch_requested = QtCore.Signal(object)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("missionControlPanel")
        self._state: HierarchyControlRoomState | None = None
        self._seeded = False
        self._hat_presets = default_hat_presets()

        layout = QtWidgets.QVBoxLayout(self)
        controls = QtWidgets.QHBoxLayout()
        self.count = QtWidgets.QSpinBox()
        self.count.setMinimum(1)
        self.count.setMaximum(12)
        self.count.setValue(5)
        self.reset_button = QtWidgets.QPushButton("Reset Roster")
        self.launch_button = QtWidgets.QPushButton("Launch Roster")
        self.launch_button.setProperty("accent", True)
        controls.addWidget(QtWidgets.QLabel("Terminal count"))
        controls.addWidget(self.count)
        controls.addStretch(1)
        controls.addWidget(self.reset_button)
        controls.addWidget(self.launch_button)

        self.table = QtWidgets.QTableWidget(0, 5)
        self.table.setObjectName("rosterTable")
        self.table.setHorizontalHeaderLabels(["Window", "Hat", "Profile", "Title", "Assignment"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(4, QtWidgets.QHeaderView.Stretch)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setVisible(False)

        self.preview = QtWidgets.QPlainTextEdit()
        self.preview.setObjectName("launchPreview")
        self.preview.setReadOnly(True)

        layout.addLayout(controls)
        layout.addWidget(self._wrap_group("Roster", self.table), 3)
        layout.addWidget(self._wrap_group("Launch Preview", self.preview), 2)

        self.count.valueChanged.connect(self._reseed_roster)
        self.reset_button.clicked.connect(self._reseed_roster)
        self.launch_button.clicked.connect(self._emit_launch)

    def update_state(self, hierarchy: HierarchyControlRoomState | None) -> None:
        self._state = hierarchy
        if hierarchy is None:
            self.table.setRowCount(0)
            self.preview.setPlainText("No hierarchy state loaded.")
            return
        if not self._seeded:
            self._apply_default_roster()
            self._seeded = True
        else:
            self._refresh_rows()

    def _apply_default_roster(self) -> None:
        if self._state is None:
            return
        defaults = build_default_terminal_roster(self._state, self.count.value())
        self.table.setRowCount(len(defaults))
        for row, spec in enumerate(defaults):
            self._ensure_row_widgets(row)
            hat_combo = self.table.cellWidget(row, 1)
            profile_combo = self.table.cellWidget(row, 2)
            if isinstance(hat_combo, QtWidgets.QComboBox):
                with QtCore.QSignalBlocker(hat_combo):
                    index = hat_combo.findData(spec.hat_id)
                    hat_combo.setCurrentIndex(index if index >= 0 else 0)
            if isinstance(profile_combo, QtWidgets.QComboBox):
                self._set_profile_options(profile_combo, self._state.available_terminal_profiles, spec.profile_name)
            self.table.setItem(row, 0, QtWidgets.QTableWidgetItem(str(spec.index)))
        self._refresh_rows()

    def _reseed_roster(self, *_args: Any) -> None:
        if self._state is None:
            return
        self._seeded = True
        self._apply_default_roster()

    def _ensure_row_widgets(self, row: int) -> None:
        if self.table.cellWidget(row, 1) is None:
            hat_combo = QtWidgets.QComboBox()
            for preset in self._hat_presets:
                hat_combo.addItem(f"{preset.label} ({preset.hat_id})", preset.hat_id)
            hat_combo.currentIndexChanged.connect(self._refresh_rows)
            self.table.setCellWidget(row, 1, hat_combo)
        if self.table.cellWidget(row, 2) is None:
            profile_combo = QtWidgets.QComboBox()
            profile_combo.currentIndexChanged.connect(self._refresh_rows)
            self.table.setCellWidget(row, 2, profile_combo)

    def _set_profile_options(self, combo: QtWidgets.QComboBox, profiles: list[str], selected: str) -> None:
        with QtCore.QSignalBlocker(combo):
            combo.clear()
            for profile in profiles or ["Basic"]:
                combo.addItem(profile)
            index = combo.findText(selected)
            combo.setCurrentIndex(index if index >= 0 else 0)

    def _refresh_rows(self, *_args: Any) -> None:
        if self._state is None:
            return
        specs: list[dict[str, Any]] = []
        for row in range(self.table.rowCount()):
            self._ensure_row_widgets(row)
            hat_combo = self.table.cellWidget(row, 1)
            profile_combo = self.table.cellWidget(row, 2)
            if not isinstance(hat_combo, QtWidgets.QComboBox) or not isinstance(profile_combo, QtWidgets.QComboBox):
                continue
            hat_id = str(hat_combo.currentData() or hat_combo.currentText())
            current_profile = profile_combo.currentText() or "Basic"
            spec = build_terminal_launch_spec(
                self._state,
                hat_id,
                row + 1,
                available_profiles=self._state.available_terminal_profiles,
                override_profile=current_profile,
            )
            self._set_profile_options(profile_combo, self._state.available_terminal_profiles, spec.profile_name)
            self.table.setItem(row, 0, QtWidgets.QTableWidgetItem(str(spec.index)))
            self.table.setItem(row, 3, QtWidgets.QTableWidgetItem(spec.title))
            self.table.setItem(row, 4, QtWidgets.QTableWidgetItem(spec.assignment))
            specs.append(spec.to_dict())
        self.table.resizeColumnsToContents()
        blocks = []
        for spec in specs:
            blocks.append(
                f"[{spec['index']}] {spec['hat_label']} | {spec['profile_name']} | {spec['title']}\n"
                f"{render_terminal_startup_brief(build_terminal_launch_spec(self._state, spec['hat_id'], spec['index'], self._state.available_terminal_profiles, spec['profile_name']))}"
            )
        self.preview.setPlainText("\n\n".join(blocks).strip())

    def _emit_launch(self) -> None:
        if self._state is None:
            return
        specs: list[dict[str, Any]] = []
        for row in range(self.table.rowCount()):
            hat_combo = self.table.cellWidget(row, 1)
            profile_combo = self.table.cellWidget(row, 2)
            if not isinstance(hat_combo, QtWidgets.QComboBox) or not isinstance(profile_combo, QtWidgets.QComboBox):
                continue
            hat_id = str(hat_combo.currentData() or hat_combo.currentText())
            spec = build_terminal_launch_spec(
                self._state,
                hat_id,
                row + 1,
                available_profiles=self._state.available_terminal_profiles,
                override_profile=profile_combo.currentText() or "Basic",
            )
            specs.append(spec.to_dict())
        self.launch_requested.emit(specs)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        group_layout = QtWidgets.QVBoxLayout(group)
        group_layout.addWidget(widget)
        return group


class ExecutionThreadPanel(QtWidgets.QWidget):
    entry_selected = QtCore.Signal(object)
    entry_activated = QtCore.Signal(object)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("executionThreadPanel")
        self._entries_by_key: dict[str, HierarchyLaneEntry] = {}
        layout = QtWidgets.QVBoxLayout(self)

        self.summary = QtWidgets.QLabel("No hierarchy project loaded.")
        self.summary.setObjectName("threadSummary")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        self.feed = QtWidgets.QListWidget()
        self.feed.setObjectName("threadFeed")
        self.feed.setUniformItemSizes(False)
        self.feed.itemSelectionChanged.connect(self._emit_selected)
        self.feed.itemActivated.connect(self._emit_activated)
        layout.addWidget(self.feed, 1)

    def update_state(
        self,
        hierarchy: HierarchyControlRoomState | None,
        receipts: list[ThreadReceipt],
        error: str | None = None,
    ) -> None:
        self.feed.clear()
        self._entries_by_key = {}
        if hierarchy is None:
            self.summary.setText(error or "No hierarchy project loaded.")
            return

        overview = hierarchy.overview
        self.summary.setText(
            " | ".join(
                [
                    overview.project_id,
                    f"{overview.phase}/{overview.milestone}",
                    f"{overview.materialized_seed_count} materialized",
                    f"{overview.ready_seed_count} ready",
                    f"{overview.decision_backlog_count} decisions",
                ]
            )
        )

        for lane in hierarchy.lanes:
            header = QtWidgets.QListWidgetItem(lane.label)
            header.setFlags(QtCore.Qt.NoItemFlags)
            header.setForeground(_brush("#f0c06a"))
            self.feed.addItem(header)
            for entry in lane.entries:
                self._entries_by_key[entry.selection.key] = entry
                item = QtWidgets.QListWidgetItem(
                    "\n".join(
                        [
                            entry.title,
                            f"{entry.subtitle} | {entry.state}",
                            entry.objective or "No objective recorded.",
                        ]
                    )
                )
                item.setData(QtCore.Qt.UserRole, entry)
                item.setSizeHint(QtCore.QSize(0, 78))
                item.setForeground(_brush("#d8d6cf"))
                self.feed.addItem(item)

        if receipts:
            header = QtWidgets.QListWidgetItem("Receipts")
            header.setFlags(QtCore.Qt.NoItemFlags)
            header.setForeground(_brush("#5eb4ff"))
            self.feed.addItem(header)
            for receipt in reversed(receipts[-12:]):
                item = QtWidgets.QListWidgetItem(f"{receipt.title}\n{receipt.body}")
                item.setData(QtCore.Qt.UserRole, receipt)
                item.setSizeHint(QtCore.QSize(0, 64))
                item.setForeground(_brush("#8e98a7"))
                self.feed.addItem(item)

    def select_entry(self, selection_key: str) -> None:
        for index in range(self.feed.count()):
            item = self.feed.item(index)
            payload = item.data(QtCore.Qt.UserRole)
            if isinstance(payload, HierarchyLaneEntry) and payload.selection.key == selection_key:
                self.feed.setCurrentItem(item)
                return

    def _emit_selected(self) -> None:
        item = self.feed.currentItem()
        if not item:
            return
        payload = item.data(QtCore.Qt.UserRole)
        if isinstance(payload, HierarchyLaneEntry):
            self.entry_selected.emit(payload)
            return
        if isinstance(payload, ThreadReceipt) and payload.entity_key and payload.entity_key in self._entries_by_key:
            self.entry_selected.emit(self._entries_by_key[payload.entity_key])

    def _emit_activated(self, item: QtWidgets.QListWidgetItem) -> None:
        payload = item.data(QtCore.Qt.UserRole)
        if isinstance(payload, HierarchyLaneEntry):
            self.entry_activated.emit(payload)
            return
        if isinstance(payload, ThreadReceipt) and payload.entity_key and payload.entity_key in self._entries_by_key:
            self.entry_activated.emit(self._entries_by_key[payload.entity_key])


class HierarchyControlPanel(QtWidgets.QWidget):
    materialize_requested = QtCore.Signal(str)
    start_requested = QtCore.Signal(str)
    report_requested = QtCore.Signal(object)
    decision_requested = QtCore.Signal(str, str, str, str, str)
    file_save_requested = QtCore.Signal(object)
    session_use_requested = QtCore.Signal(object)
    session_scope_add_requested = QtCore.Signal(object)
    session_scope_remove_requested = QtCore.Signal(object)
    session_scope_freeze_requested = QtCore.Signal(object)
    session_ingest_requested = QtCore.Signal(object)
    focus_terminal_requested = QtCore.Signal(object)
    search_owner_requested = QtCore.Signal(str, str)
    launch_requested = QtCore.Signal(object)
    hub_action_requested = QtCore.Signal(str)
    context_changed = QtCore.Signal(str)

    def __init__(
        self,
        artifact_reader: Callable[..., FilePreviewResult] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("DexControlRoomRoot")
        self._control_state: ControlRoomState | None = None
        self._hierarchy: HierarchyControlRoomState | None = None
        self._preview_entry: HierarchyLaneEntry | None = None
        self._open_tabs: dict[str, EntityWorkspacePanel] = {}
        self._thread_receipts: list[ThreadReceipt] = []
        self._review_draft_cache: dict[str, str] = {}
        self._report_draft_cache: dict[str, ReportDraftState] = {}
        self._artifact_changes_by_entity: dict[str, dict[str, ArtifactChangeRecord]] = {}
        self._artifact_reader = artifact_reader

        self.thread_panel = ExecutionThreadPanel()
        self.summary_workspace = SummaryWorkspacePanel()
        self.skills_workspace = SkillsWorkspacePanel()
        self.automations_workspace = AutomationsWorkspacePanel()
        self.search_workspace = SearchWorkspacePanel(artifact_reader=artifact_reader)
        self._search_state: SearchWorkspaceState | None = None
        self._special_tabs: dict[str, tuple[str, QtWidgets.QWidget]] = {
            "search": ("Search", self.search_workspace),
            "skills": ("Skills", self.skills_workspace),
            "automations": ("Automations", self.automations_workspace),
        }
        self.workspace_tabs = QtWidgets.QTabWidget()
        self.workspace_tabs.setTabsClosable(True)
        self.workspace_tabs.addTab(self.summary_workspace, "Summary")
        self.workspace_tabs.tabBar().setTabButton(0, QtWidgets.QTabBar.RightSide, None)
        self.workspace_tabs.tabCloseRequested.connect(self._close_workspace_tab)
        self.workspace_tabs.currentChanged.connect(self._sync_support_panels)

        self.inspector_panel = InspectorPanel()
        self.refs_panel = RefsPanel()
        self.mission_panel = MissionControlPanel()
        self.right_tabs = QtWidgets.QTabWidget()
        self.right_tabs.addTab(self.inspector_panel, "Inspector")
        self.right_tabs.addTab(self.refs_panel, "Refs")
        self.right_tabs.addTab(self.mission_panel, "Mission Control")

        root_split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        root_split.setChildrenCollapsible(False)
        root_split.addWidget(self.thread_panel)
        root_split.addWidget(self.workspace_tabs)
        root_split.setSizes([760, 880])

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(root_split)

        self.thread_panel.entry_selected.connect(self._select_preview_entry)
        self.thread_panel.entry_activated.connect(self._open_entry_workspace)
        self.mission_panel.launch_requested.connect(self.launch_requested)
        self.search_workspace.open_owner_requested.connect(self.search_owner_requested)
        self.skills_workspace.action_requested.connect(self.hub_action_requested)
        self.automations_workspace.action_requested.connect(self.hub_action_requested)

    def update_state(self, state: ControlRoomState) -> None:
        self._control_state = state
        self._hierarchy = state.hierarchy
        self.thread_panel.update_state(state.hierarchy, self._thread_receipts, state.hierarchy_error)
        self.summary_workspace.update_state(state.hierarchy, self._thread_receipts, state.hierarchy_error)
        self.skills_workspace.update_state(state)
        self.automations_workspace.update_state(state)
        self.mission_panel.update_state(state.hierarchy)

        if state.hierarchy is None:
            self._preview_entry = None
            self._refresh_open_tabs(None)
            self._sync_support_panels()
            return

        if self._preview_entry is not None:
            self._preview_entry = self._resolve_entry(self._preview_entry.selection.key)
        self._refresh_open_tabs(state.hierarchy)
        self._sync_support_panels()

    def append_command_receipt(self, label: str, result: Any) -> None:
        receipt = self._build_receipt(label, result)
        if receipt is None:
            return
        self._thread_receipts.append(receipt)
        self._thread_receipts = self._thread_receipts[-24:]
        if self._hierarchy is not None:
            self.thread_panel.update_state(self._hierarchy, self._thread_receipts)
            self.summary_workspace.update_state(self._hierarchy, self._thread_receipts)
            if receipt.entity_key and receipt.entity_key in self._open_tabs:
                entry = self._resolve_entry(receipt.entity_key)
                panel = self._open_tabs[receipt.entity_key]
                if entry is not None:
                    panel.update_entry(
                        self._hierarchy,
                        entry,
                        self._receipts_for_entry(receipt.entity_key),
                        artifact_changes=self._artifact_changes_for_entity(receipt.entity_key),
                        bound_session_details=self._bound_session_details(),
                        active_session_id=self._active_session_id(),
                        report_draft=self._report_draft_cache.get(receipt.entity_key),
                        review_draft=self._review_draft_cache.get(receipt.entity_key, ""),
                    )

    def select_entry(self, key: str) -> None:
        self.thread_panel.select_entry(key)

    def focus_entity(self, key: str) -> None:
        if key in self._open_tabs:
            self.workspace_tabs.setCurrentWidget(self._open_tabs[key])
            self._sync_support_panels()
            return
        self.select_entry(key)

    def open_entry(self, key: str) -> None:
        entry = self._resolve_entry(key)
        if entry is None:
            self.select_entry(key)
            return
        self._select_preview_entry(entry)
        self._open_entry_workspace(entry)

    def open_review(
        self,
        key: str,
        preferred_decision: Literal["accept", "reject"] | None = None,
    ) -> None:
        entry = self._resolve_entry(key)
        if entry is None:
            self.select_entry(key)
            return
        self._select_preview_entry(entry)
        self._open_entry_workspace(entry, preferred_decision=preferred_decision)
        panel = self._open_tabs.get(key)
        if panel is not None:
            panel.focus_review(preferred_decision)
            self.workspace_tabs.setCurrentWidget(panel)
            self._sync_support_panels()

    def open_report(self, key: str) -> None:
        entry = self._resolve_entry(key)
        if entry is None:
            self.select_entry(key)
            return
        self._select_preview_entry(entry)
        self._open_entry_workspace(entry)
        panel = self._open_tabs.get(key)
        if panel is not None:
            panel.focus_report()
            self.workspace_tabs.setCurrentWidget(panel)
            self._sync_support_panels()

    def open_session(self, key: str) -> None:
        entry = self._resolve_entry(key)
        if entry is None:
            self.select_entry(key)
            return
        self._select_preview_entry(entry)
        self._open_entry_workspace(entry)
        panel = self._open_tabs.get(key)
        if panel is not None:
            panel.focus_session()
            self.workspace_tabs.setCurrentWidget(panel)
            self._sync_support_panels()

    def open_mission_control(self) -> None:
        self.right_tabs.setCurrentWidget(self.mission_panel)

    def open_search(self) -> None:
        self._open_special_tab("search")

    def open_skills(self) -> None:
        self._open_special_tab("skills")

    def open_automations(self) -> None:
        self._open_special_tab("automations")

    def update_search_state(self, state: SearchWorkspaceState) -> None:
        self._search_state = state
        self.search_workspace.update_state(state)
        if self.workspace_tabs.currentWidget() is self.search_workspace:
            self.context_changed.emit(self.current_context_label())

    def current_search_selected_result_id(self) -> str | None:
        return self.search_workspace.selected_result_id()

    def set_action_busy(self, busy: bool) -> None:
        for panel in self._open_tabs.values():
            panel.set_actions_busy(busy)

    def set_review_busy(self, busy: bool) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.set_review_busy(busy)

    def set_report_busy(self, busy: bool) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.set_report_busy(busy)

    def set_file_busy(self, busy: bool) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.set_file_busy(busy)

    def set_session_busy(self, busy: bool) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.set_session_busy(busy)

    def current_context_label(self) -> str:
        special_tab_id = self._current_special_tab_id()
        if special_tab_id == "search":
            return "workspace | Search"
        if special_tab_id == "skills":
            return "workspace | Skills"
        if special_tab_id == "automations":
            return "workspace | Automations"
        entry = self._current_context_entry()
        if entry is not None:
            return f"{entry.kind} | {entry.title}"
        if self.workspace_tabs.currentWidget() is self.summary_workspace:
            return "workspace | Summary"
        return "No context"

    def current_context_entry(self) -> HierarchyLaneEntry | None:
        return self._current_context_entry()

    def open_workspace_descriptors(self) -> list[dict[str, str | None]]:
        descriptors: list[dict[str, str | None]] = [
            {"tab_id": "summary", "title": "Summary", "entity_key": None}
        ]
        for tab_id, (title, widget) in self._special_tabs.items():
            if self.workspace_tabs.indexOf(widget) >= 0:
                descriptors.append({"tab_id": tab_id, "title": title, "entity_key": None})
        for key, panel in self._open_tabs.items():
            index = self.workspace_tabs.indexOf(panel)
            title = self.workspace_tabs.tabText(index) if index >= 0 else key
            descriptors.append({"tab_id": key, "title": title, "entity_key": key})
        return descriptors

    def thread_receipts(self) -> list[ThreadReceipt]:
        return list(self._thread_receipts)

    def focus_workspace_tab(self, tab_id: str) -> None:
        if tab_id == "summary":
            self.workspace_tabs.setCurrentWidget(self.summary_workspace)
            self._sync_support_panels()
            return
        if tab_id in self._special_tabs:
            _, widget = self._special_tabs[tab_id]
            if self.workspace_tabs.indexOf(widget) < 0:
                self._open_special_tab(tab_id)
            else:
                self.workspace_tabs.setCurrentWidget(widget)
                self._sync_support_panels()
            return
        if tab_id in self._open_tabs:
            self.workspace_tabs.setCurrentWidget(self._open_tabs[tab_id])
            self._sync_support_panels()

    def open_artifact(self, entity_key: str, artifact_id: str) -> None:
        self.open_entry(entity_key)
        panel = self._open_tabs.get(entity_key)
        if panel is not None:
            panel.focus_artifact(artifact_id, pin=False)
            self.workspace_tabs.setCurrentWidget(panel)
            self._sync_support_panels()

    def apply_file_save_result(self, result: dict[str, Any]) -> None:
        entity_key = result.get("entityKey")
        if isinstance(entity_key, str):
            self._record_artifact_change(entity_key, result)
        if isinstance(entity_key, str) and entity_key in self._open_tabs:
            panel = self._open_tabs[entity_key]
            panel.apply_file_save_result(result)
            if self._hierarchy is not None:
                entry = self._resolve_entry(entity_key)
                if entry is not None:
                    panel.update_entry(
                        self._hierarchy,
                        entry,
                        self._receipts_for_entry(entity_key),
                        artifact_changes=self._artifact_changes_for_entity(entity_key),
                        bound_session_details=self._bound_session_details(),
                        active_session_id=self._active_session_id(),
                        report_draft=self._report_draft_cache.get(entity_key),
                        review_draft=self._review_draft_cache.get(entity_key, ""),
                    )
            return
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.apply_file_save_result(result)

    def show_file_save_error(self, message: str) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.show_file_save_error(message)

    def show_report_error(self, message: str) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.show_report_error(message)

    def show_session_error(self, message: str) -> None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel):
            current.show_session_error(message)

    def _resolve_entry(self, key: str) -> HierarchyLaneEntry | None:
        if self._hierarchy is None:
            return None
        for entry in self._hierarchy.lane_entries:
            if entry.selection.key == key:
                return entry
        return None

    def _receipts_for_entry(self, entity_key: str | None) -> list[ThreadReceipt]:
        if entity_key is None:
            return []
        return [receipt for receipt in self._thread_receipts if receipt.entity_key == entity_key]

    def _bound_session_details(self) -> dict[str, dict[str, Any]]:
        if self._control_state is None:
            return {}
        return dict(self._control_state.bound_session_details)

    def _active_session_id(self) -> str | None:
        if self._control_state is None:
            return None
        value = self._control_state.dex_state.get("activeSessionId")
        return str(value) if isinstance(value, str) and value.strip() else None

    def _active_workspace_entry(self) -> HierarchyLaneEntry | None:
        current = self.workspace_tabs.currentWidget()
        if isinstance(current, EntityWorkspacePanel) and current.entity_key:
            return self._resolve_entry(current.entity_key)
        return None

    def _current_context_entry(self) -> HierarchyLaneEntry | None:
        return self._active_workspace_entry() or self._preview_entry

    def _current_special_tab_id(self) -> str | None:
        current = self.workspace_tabs.currentWidget()
        for tab_id, (_title, widget) in self._special_tabs.items():
            if current is widget:
                return tab_id
        return None

    def _open_special_tab(self, tab_id: str) -> None:
        spec = self._special_tabs.get(tab_id)
        if spec is None:
            return
        title, widget = spec
        index = self.workspace_tabs.indexOf(widget)
        if index < 0:
            index = self.workspace_tabs.addTab(widget, title)
        self.workspace_tabs.setCurrentIndex(index)
        self._sync_support_panels()

    def _select_preview_entry(self, entry: HierarchyLaneEntry) -> None:
        self._preview_entry = entry
        self._sync_support_panels()

    def _open_entry_workspace(
        self,
        entry: HierarchyLaneEntry,
        preferred_decision: Literal["accept", "reject"] | None = None,
    ) -> None:
        key = entry.selection.key
        if key in self._open_tabs:
            panel = self._open_tabs[key]
            panel.update_entry(
                self._hierarchy,
                entry,
                self._receipts_for_entry(key),
                artifact_changes=self._artifact_changes_for_entity(key),
                bound_session_details=self._bound_session_details(),
                active_session_id=self._active_session_id(),
                report_draft=self._report_draft_cache.get(key),
                review_draft=self._review_draft_cache.get(key, ""),
                preferred_review_decision=preferred_decision,
            )
            self.workspace_tabs.setCurrentWidget(panel)
            if self._should_focus_review(entry):
                panel.focus_review(preferred_decision)
            self._sync_support_panels()
            return

        panel = EntityWorkspacePanel(artifact_reader=self._artifact_reader)
        panel.update_entry(
            self._hierarchy,
            entry,
            self._receipts_for_entry(key),
            artifact_changes=self._artifact_changes_for_entity(key),
            bound_session_details=self._bound_session_details(),
            active_session_id=self._active_session_id(),
            report_draft=self._report_draft_cache.get(key),
            review_draft=self._review_draft_cache.get(key, ""),
            preferred_review_decision=preferred_decision,
        )
        panel.materialize_requested.connect(self.materialize_requested)
        panel.start_requested.connect(self.start_requested)
        panel.report_requested.connect(self.report_requested)
        panel.decision_requested.connect(self.decision_requested)
        panel.file_save_requested.connect(self.file_save_requested)
        panel.session_use_requested.connect(self.session_use_requested)
        panel.session_scope_add_requested.connect(self.session_scope_add_requested)
        panel.session_scope_remove_requested.connect(self.session_scope_remove_requested)
        panel.session_scope_freeze_requested.connect(self.session_scope_freeze_requested)
        panel.session_ingest_requested.connect(self.session_ingest_requested)
        panel.session_focus_terminal_requested.connect(self.focus_terminal_requested)
        panel.review_draft_changed.connect(self._cache_review_draft)
        panel.report_draft_changed.connect(self._cache_report_draft)

        index = self.workspace_tabs.addTab(panel, entry.title)
        self.workspace_tabs.setCurrentIndex(index)
        self._open_tabs[key] = panel
        if self._should_focus_review(entry):
            panel.focus_review(preferred_decision)
        self._sync_support_panels()

    def _close_workspace_tab(self, index: int) -> None:
        widget = self.workspace_tabs.widget(index)
        if widget is self.summary_workspace:
            return
        if any(widget is candidate for _, candidate in self._special_tabs.values()):
            self.workspace_tabs.removeTab(index)
            self._sync_support_panels()
            return
        if isinstance(widget, EntityWorkspacePanel):
            for key, panel in list(self._open_tabs.items()):
                if panel is widget:
                    del self._open_tabs[key]
                    self._review_draft_cache.pop(key, None)
                    self._report_draft_cache.pop(key, None)
                    break
        self.workspace_tabs.removeTab(index)
        widget.deleteLater()
        self._sync_support_panels()

    def _refresh_open_tabs(self, hierarchy: HierarchyControlRoomState | None) -> None:
        if hierarchy is None:
            for key, panel in list(self._open_tabs.items()):
                panel.set_stale(key)
            return

        for key, panel in list(self._open_tabs.items()):
            entry = self._resolve_entry(key)
            index = self.workspace_tabs.indexOf(panel)
            if entry is None:
                panel.set_stale(key)
                self._review_draft_cache.pop(key, None)
                self._report_draft_cache.pop(key, None)
                self._artifact_changes_by_entity.pop(key, None)
                if index >= 0:
                    self.workspace_tabs.setTabText(index, f"{key} [stale]")
                continue
            panel.update_entry(
                hierarchy,
                entry,
                self._receipts_for_entry(key),
                artifact_changes=self._artifact_changes_for_entity(key),
                bound_session_details=self._bound_session_details(),
                active_session_id=self._active_session_id(),
                report_draft=self._report_draft_cache.get(key),
                review_draft=self._review_draft_cache.get(key, ""),
            )
            if index >= 0:
                self.workspace_tabs.setTabText(index, entry.title)

    def _sync_support_panels(self, *_args: Any) -> None:
        entry = self._current_context_entry()
        if self._hierarchy is None:
            inspector_state = None
        else:
            source_mode = "workspace" if self._active_workspace_entry() is not None else "preview"
            inspector_state = build_inspector_state(self._hierarchy, entry, source_mode)
        self.inspector_panel.update_context(inspector_state)
        self.refs_panel.update_context(inspector_state)
        self.context_changed.emit(self.current_context_label())

    def _build_receipt(self, label: str, result: Any) -> ThreadReceipt | None:
        if label == "refresh":
            return None
        if label == "launch terminals" and isinstance(result, list):
            return ThreadReceipt(
                receipt_id=f"{label}:{len(self._thread_receipts)}",
                entity_key=None,
                kind="launch",
                title="Launch terminals",
                body=f"Launched {len(result)} terminal window(s).",
                files_changed=[],
            )

        entity_key: str | None = None
        body_parts: list[str] = []
        files_changed: list[str] = []
        if isinstance(result, dict):
            entity_key = (
                result.get("entityKey")
                or result.get("packetId")
                or result.get("seedRef")
                or (f"{result['packetId']}:{result['reportId']}" if result.get("packetId") and result.get("reportId") else None)
            )
            for entry in result.get("filesChanged", []):
                if not isinstance(entry, str):
                    continue
                value = entry.strip()
                if value and value not in files_changed:
                    files_changed.append(value)
                if len(files_changed) >= 32:
                    break
            if result.get("packetId"):
                body_parts.append(f"packet={result['packetId']}")
            if result.get("seedRef"):
                body_parts.append(f"seed={result['seedRef']}")
            if result.get("reportId"):
                body_parts.append(f"report={result['reportId']}")
            if result.get("decision"):
                body_parts.append(f"decision={result['decision']}")
            if files_changed:
                body_parts.append(f"files={len(files_changed)}")
            if result.get("message"):
                body_parts.append(str(result["message"]))
        if not body_parts:
            body_parts.append("command completed")
        return ThreadReceipt(
            receipt_id=f"{label}:{len(self._thread_receipts)}",
            entity_key=entity_key,
            kind="command",
            title=label,
            body=" | ".join(body_parts),
            files_changed=files_changed,
        )

    def _cache_review_draft(self, entity_key: str, text: str) -> None:
        self._review_draft_cache[entity_key] = text

    def _cache_report_draft(self, entity_key: str, draft: ReportDraftState) -> None:
        self._report_draft_cache[entity_key] = draft

    def _artifact_changes_for_entity(self, entity_key: str | None) -> dict[str, ArtifactChangeRecord]:
        if entity_key is None:
            return {}
        return dict(self._artifact_changes_by_entity.get(entity_key, {}))

    def _record_artifact_change(self, entity_key: str, result: dict[str, Any]) -> None:
        payload = result.get("artifactChange")
        if not isinstance(payload, dict):
            return
        artifact_id = payload.get("artifactId")
        relative_path = payload.get("relativePath")
        if not isinstance(artifact_id, str) or not isinstance(relative_path, str):
            return
        change = ArtifactChangeRecord(
            artifact_id=artifact_id,
            relative_path=relative_path,
            before_text=str(payload.get("beforeText") or ""),
            after_text=str(payload.get("afterText") or ""),
            before_exists_on_disk=bool(payload.get("beforeExistsOnDisk", False)),
            after_exists_on_disk=bool(payload.get("afterExistsOnDisk", True)),
            before_modified_time_ns=(
                int(payload["beforeModifiedTimeNs"])
                if payload.get("beforeModifiedTimeNs") is not None
                else None
            ),
            after_modified_time_ns=(
                int(payload["afterModifiedTimeNs"])
                if payload.get("afterModifiedTimeNs") is not None
                else None
            ),
            created=bool(payload.get("created", False)),
            diff_unavailable_reason=(
                str(payload["diffUnavailableReason"])
                if isinstance(payload.get("diffUnavailableReason"), str) and payload["diffUnavailableReason"].strip()
                else None
            ),
        )
        self._artifact_changes_by_entity.setdefault(entity_key, {})[artifact_id] = change

    def _should_focus_review(self, entry: HierarchyLaneEntry) -> bool:
        if entry.kind == "decision":
            return True
        if entry.kind != "packet":
            return False
        if entry.state == "reported":
            return True
        backlog = entry.payload.get("decisionBacklog") if isinstance(entry.payload, dict) else None
        return isinstance(backlog, dict) and bool(backlog)

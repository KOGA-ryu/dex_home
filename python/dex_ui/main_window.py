from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets

from .backend import DexCliBackend
from .dialogs.ingest_document import IngestDocumentDialog
from .dialogs.named_value import NamedValueDialog
from .dialogs.new_session import NewSessionDialog
from .dialogs.promote_pack import PromotePackDialog
from .dialogs.rollback_snapshot import RollbackSnapshotDialog
from .hierarchy import RepoSearchResultSet, build_default_terminal_roster, build_search_workspace_state
from .panels.builder_panel import BuilderPanel
from .panels.events_panel import EventsPanel
from .panels.hierarchy_panel import HierarchyControlPanel
from .panels.review_stage_panel import ReviewStagePanel
from .panels.session_panel import SessionPanel
from .panels.terminal_panel import EmbeddedTerminalPanel
from .palette import (
    CommandPaletteItem,
    CommandPaletteState,
    OpenWorkspaceDescriptor,
    build_command_palette_state,
)
from .state import ControlRoomState, DexStateController
from .theme import apply_control_room_theme


class CommandStrip(QtWidgets.QWidget):
    refresh_requested = QtCore.Signal()
    new_explore_requested = QtCore.Signal()
    new_execute_requested = QtCore.Signal()
    mission_requested = QtCore.Signal()
    palette_query_changed = QtCore.Signal(str)
    palette_item_highlighted = QtCore.Signal(object)
    palette_item_activated = QtCore.Signal(object)
    palette_closed = QtCore.Signal()

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("commandStrip")
        self._palette_state = CommandPaletteState("", [], None)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)

        self.project_label = QtWidgets.QLabel("No project")
        self.project_label.setObjectName("commandProject")
        self.flow_label = QtWidgets.QLabel("No flow")
        self.flow_label.setObjectName("commandFlow")
        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.new_explore_button = QtWidgets.QPushButton("New Explore")
        self.new_execute_button = QtWidgets.QPushButton("New Execute")
        self.mission_button = QtWidgets.QPushButton("Mission Control")
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search commands, work items, or repo files")

        row.addWidget(self.project_label)
        row.addWidget(self.flow_label)
        row.addSpacing(12)
        row.addWidget(self.refresh_button)
        row.addWidget(self.new_explore_button)
        row.addWidget(self.new_execute_button)
        row.addWidget(self.mission_button)
        row.addStretch(1)
        row.addWidget(self.search, 1)

        self.palette_frame = QtWidgets.QFrame()
        self.palette_frame.setObjectName("commandPaletteFrame")
        palette_layout = QtWidgets.QVBoxLayout(self.palette_frame)
        palette_layout.setContentsMargins(0, 0, 0, 0)
        palette_layout.setSpacing(0)
        self.palette_list = QtWidgets.QListWidget()
        self.palette_list.setObjectName("commandPaletteList")
        self.palette_list.setFocusPolicy(QtCore.Qt.NoFocus)
        self.palette_list.setUniformItemSizes(False)
        self.palette_footer = QtWidgets.QLabel("Type to search commands, work items, or repo files.")
        self.palette_footer.setObjectName("commandPaletteFooter")
        self.palette_footer.setWordWrap(True)
        palette_layout.addWidget(self.palette_list)
        palette_layout.addWidget(self.palette_footer)
        self.palette_frame.hide()

        layout.addLayout(row)
        layout.addWidget(self.palette_frame)

        self.refresh_button.clicked.connect(self.refresh_requested)
        self.new_explore_button.clicked.connect(self.new_explore_requested)
        self.new_execute_button.clicked.connect(self.new_execute_requested)
        self.mission_button.clicked.connect(self.mission_requested)
        self.search.textChanged.connect(self._handle_query_changed)
        self.search.returnPressed.connect(self._activate_current_item)
        self.search.installEventFilter(self)
        self.palette_list.itemSelectionChanged.connect(self._emit_palette_highlighted)
        self.palette_list.itemDoubleClicked.connect(self._emit_palette_activated_from_item)
        self.palette_list.itemClicked.connect(self._emit_palette_highlighted_from_item)

    def update_state(self, state: ControlRoomState) -> None:
        if state.hierarchy is None:
            self.project_label.setText("No project")
            self.flow_label.setText(state.hierarchy_error or "No hierarchy loaded")
            return
        overview = state.hierarchy.overview
        self.project_label.setText(f"{overview.project_id}")
        self.flow_label.setText(
            f"{overview.phase}/{overview.milestone} | {overview.ready_seed_count} ready | "
            f"{overview.decision_backlog_count} decisions"
        )

    def set_busy(self, busy: bool) -> None:
        self.refresh_button.setEnabled(not busy)
        self.new_explore_button.setEnabled(not busy)
        self.new_execute_button.setEnabled(not busy)
        self.mission_button.setEnabled(not busy)
        self.search.setEnabled(not busy)

    def set_palette_state(self, state: CommandPaletteState) -> None:
        self._palette_state = state
        self._render_palette_items()

    def focus_palette(self) -> None:
        self.search.setFocus()
        self.search.selectAll()
        self._show_palette()
        self.palette_query_changed.emit(self.search.text())

    def close_palette(self) -> None:
        self.palette_frame.hide()
        self.palette_list.clearSelection()
        self.palette_footer.setText("Type to search commands, work items, or repo files.")
        self.palette_closed.emit()

    def palette_is_open(self) -> bool:
        return self.palette_frame.isVisible()

    def current_palette_item(self) -> CommandPaletteItem | None:
        item = self.palette_list.currentItem()
        if item is None:
            return None
        payload = item.data(QtCore.Qt.UserRole)
        return payload if isinstance(payload, CommandPaletteItem) else None

    def has_palette_focus(self) -> bool:
        return self.search.hasFocus()

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        if watched is self.search:
            if event.type() == QtCore.QEvent.FocusIn:
                self._show_palette()
                self.palette_query_changed.emit(self.search.text())
            elif event.type() == QtCore.QEvent.FocusOut:
                QtCore.QTimer.singleShot(0, self._close_if_unfocused)
            elif event.type() == QtCore.QEvent.KeyPress:
                key_event = event
                if key_event.key() == QtCore.Qt.Key_Down and self.palette_is_open():
                    self._move_selection(1)
                    return True
                if key_event.key() == QtCore.Qt.Key_Up and self.palette_is_open():
                    self._move_selection(-1)
                    return True
                if key_event.key() in {QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter} and self.palette_is_open():
                    self._activate_current_item()
                    return True
                if key_event.key() == QtCore.Qt.Key_Escape and self.palette_is_open():
                    self.close_palette()
                    self.window().setFocus()
                    return True
        return super().eventFilter(watched, event)

    def _handle_query_changed(self, text: str) -> None:
        if self.search.hasFocus():
            self._show_palette()
        self.palette_query_changed.emit(text)

    def _render_palette_items(self) -> None:
        highlighted_id = self._palette_state.highlighted_item_id
        self.palette_list.clear()
        current_group = None
        selected_item: QtWidgets.QListWidgetItem | None = None
        for palette_item in self._palette_state.items:
            if palette_item.group_label != current_group:
                current_group = palette_item.group_label
                header = QtWidgets.QListWidgetItem(current_group)
                header.setFlags(QtCore.Qt.NoItemFlags)
                header.setForeground(QtGui.QColor("#f0c06a"))
                self.palette_list.addItem(header)
            item = QtWidgets.QListWidgetItem(f"{palette_item.primary_text}\n{palette_item.secondary_text}")
            item.setData(QtCore.Qt.UserRole, palette_item)
            item.setSizeHint(QtCore.QSize(0, 44))
            item.setForeground(QtGui.QColor("#d8d6cf" if palette_item.enabled else "#8e98a7"))
            self.palette_list.addItem(item)
            if palette_item.item_id == highlighted_id:
                selected_item = item
        if selected_item is None:
            selected_item = self._first_selectable_item()
        if selected_item is not None:
            self.palette_list.setCurrentItem(selected_item)
        else:
            self.palette_footer.setText("No results match the current query.")

    def _first_selectable_item(self) -> QtWidgets.QListWidgetItem | None:
        for index in range(self.palette_list.count()):
            item = self.palette_list.item(index)
            payload = item.data(QtCore.Qt.UserRole)
            if isinstance(payload, CommandPaletteItem):
                return item
        return None

    def _move_selection(self, delta: int) -> None:
        if self.palette_list.count() == 0:
            return
        index = self.palette_list.currentRow()
        if index < 0:
            first = self._first_selectable_item()
            if first is not None:
                self.palette_list.setCurrentItem(first)
            return
        candidate = index + delta
        while 0 <= candidate < self.palette_list.count():
            item = self.palette_list.item(candidate)
            if isinstance(item.data(QtCore.Qt.UserRole), CommandPaletteItem):
                self.palette_list.setCurrentRow(candidate)
                return
            candidate += delta

    def _activate_current_item(self) -> None:
        item = self.current_palette_item()
        if item is not None:
            self.palette_item_activated.emit(item)

    def _emit_palette_highlighted(self) -> None:
        item = self.current_palette_item()
        if item is None:
            self.palette_footer.setText("No results match the current query.")
            return
        self.palette_footer.setText(item.disabled_reason or item.secondary_text)
        self.palette_item_highlighted.emit(item)

    def _emit_palette_highlighted_from_item(self, list_item: QtWidgets.QListWidgetItem) -> None:
        self.palette_list.setCurrentItem(list_item)
        self._emit_palette_highlighted()

    def _emit_palette_activated_from_item(self, list_item: QtWidgets.QListWidgetItem) -> None:
        payload = list_item.data(QtCore.Qt.UserRole)
        if isinstance(payload, CommandPaletteItem):
            self.palette_item_activated.emit(payload)

    def _show_palette(self) -> None:
        self.palette_frame.setVisible(True)

    def _close_if_unfocused(self) -> None:
        if self.search.hasFocus() or self.palette_frame.underMouse():
            return
        self.close_palette()


class ShellSidebar(QtWidgets.QWidget):
    new_task_requested = QtCore.Signal()
    search_requested = QtCore.Signal()
    skills_requested = QtCore.Signal()
    automation_requested = QtCore.Signal()
    thread_selected = QtCore.Signal(str)
    thread_open_requested = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("shellSidebar")
        layout = QtWidgets.QVBoxLayout(self)

        self.new_task_button = QtWidgets.QPushButton("New Task")
        self.search_button = QtWidgets.QPushButton("Search")
        self.skills_button = QtWidgets.QPushButton("Skills")
        self.automations_button = QtWidgets.QPushButton("Automations")
        for button in (
            self.new_task_button,
            self.search_button,
            self.skills_button,
            self.automations_button,
        ):
            layout.addWidget(button)

        self.projects = QtWidgets.QListWidget()
        self.tasks = QtWidgets.QListWidget()
        layout.addWidget(self._wrap_group("Projects", self.projects), 1)
        layout.addWidget(self._wrap_group("Tasks", self.tasks), 2)

        self.settings_button = QtWidgets.QPushButton("Settings")
        layout.addStretch(1)
        layout.addWidget(self.settings_button)

        self.new_task_button.clicked.connect(self.new_task_requested)
        self.search_button.clicked.connect(self.search_requested)
        self.skills_button.clicked.connect(self.skills_requested)
        self.automations_button.clicked.connect(self.automation_requested)
        self.tasks.itemSelectionChanged.connect(self._emit_task_selected)
        self.tasks.itemActivated.connect(self._emit_task_open_requested)

    def update_state(self, state: ControlRoomState) -> None:
        self.projects.clear()
        self.tasks.clear()
        if state.hierarchy is None:
            return
        overview = state.hierarchy.overview
        self.projects.addItem(f"{overview.project_id} | {overview.phase}")
        for entry in state.hierarchy.lane_entries:
            item = QtWidgets.QListWidgetItem(f"{entry.title} | {entry.state}")
            item.setData(QtCore.Qt.UserRole, entry.selection.key)
            self.tasks.addItem(item)

    def _emit_task_selected(self) -> None:
        item = self.tasks.currentItem()
        if item:
            key = item.data(QtCore.Qt.UserRole)
            if isinstance(key, str):
                self.thread_selected.emit(key)

    def _emit_task_open_requested(self, item: QtWidgets.QListWidgetItem) -> None:
        key = item.data(QtCore.Qt.UserRole)
        if isinstance(key, str):
            self.thread_open_requested.emit(key)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        layout.addWidget(widget)
        return group


class ComposerBar(QtWidgets.QWidget):
    submit_requested = QtCore.Signal(str, str)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("composerBar")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.context_label = QtWidgets.QLabel("Attach context and steer the active thread.")
        self.context_label.setObjectName("composerContext")
        layout.addWidget(self.context_label)

        row = QtWidgets.QHBoxLayout()
        self.attach_button = QtWidgets.QPushButton("+")
        self.access = QtWidgets.QComboBox()
        self.access.addItems(["Work locally", "Read only", "Full access"])
        self.model = QtWidgets.QComboBox()
        self.model.addItems(["5.4 Extra High", "5.4 Medium"])
        self.mode = QtWidgets.QComboBox()
        self.mode.addItems(["execute", "explore"])
        self.prompt = QtWidgets.QLineEdit()
        self.prompt.setPlaceholderText("Ask for follow-up changes")
        self.send_button = QtWidgets.QPushButton("Send")
        self.send_button.setProperty("accent", True)

        row.addWidget(self.attach_button)
        row.addWidget(self.access)
        row.addWidget(self.model)
        row.addWidget(self.mode)
        row.addWidget(self.prompt, 1)
        row.addWidget(self.send_button)
        layout.addLayout(row)

        self.send_button.clicked.connect(self._emit_submit)
        self.prompt.returnPressed.connect(self._emit_submit)

    def update_state(self, state: ControlRoomState) -> None:
        active = state.active_session
        if active:
            self.context_label.setText(
                f"Thread: {active['objective']} | mode={active['mode']} | status={active['status']}"
            )
        else:
            self.context_label.setText("Attach context and start a new task.")

    def set_busy(self, busy: bool) -> None:
        self.prompt.setEnabled(not busy)
        self.send_button.setEnabled(not busy)
        self.mode.setEnabled(not busy)

    def focus_prompt(self) -> None:
        self.prompt.setFocus()

    def _emit_submit(self) -> None:
        text = self.prompt.text().strip()
        if not text:
            return
        self.submit_requested.emit(self.mode.currentText(), text)
        self.prompt.clear()


class _RepoSearchWorker(QtCore.QObject):
    finished = QtCore.Signal(int, object)

    def __init__(self, backend: DexCliBackend) -> None:
        super().__init__()
        self._backend = backend

    @QtCore.Slot(int, str, int, bool)
    def execute(self, token: int, query: str, limit: int, include_content: bool) -> None:
        try:
            result = self._backend.search_repo(query, limit=limit, include_content=include_content)
        except Exception as exc:  # pragma: no cover - worker thread path
            result = RepoSearchResultSet(
                query=query,
                available=False,
                disabled_reason=str(exc),
                file_hits=[],
                content_hits=[],
            )
        self.finished.emit(token, result)


class RepoSearchController(QtCore.QObject):
    results_changed = QtCore.Signal(object)
    busy_changed = QtCore.Signal(bool)
    _dispatch_search = QtCore.Signal(int, str, int, bool)

    def __init__(self, backend: DexCliBackend, debounce_ms: int = 150, limit: int = 60) -> None:
        super().__init__()
        self._limit = limit
        self._pending_query = ""
        self._latest_token = 0
        self._busy = False

        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(debounce_ms)
        self._timer.timeout.connect(self._dispatch_pending_query)

        self._worker_thread = QtCore.QThread()
        self._worker_thread.setObjectName("RepoSearchControllerWorker")
        self._worker = _RepoSearchWorker(backend)
        self._worker.moveToThread(self._worker_thread)
        self._dispatch_search.connect(self._worker.execute, QtCore.Qt.QueuedConnection)
        self._worker.finished.connect(self._handle_results)
        self._worker_thread.finished.connect(self._worker.deleteLater)
        self._worker_thread.start()

        app = QtCore.QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.shutdown)

    @QtCore.Slot(str)
    def set_query(self, query: str) -> None:
        self._pending_query = query
        self._latest_token += 1
        if len(query.strip()) < 2:
            self._timer.stop()
            self._set_busy(False)
            self.results_changed.emit(
                RepoSearchResultSet(
                    query=query,
                    available=True,
                    disabled_reason="Type at least 2 characters to search the repo.",
                    file_hits=[],
                    content_hits=[],
                )
            )
            return
        self._set_busy(True)
        self._timer.start()

    @QtCore.Slot()
    def shutdown(self) -> None:
        self._timer.stop()
        if not self._worker_thread.isRunning():
            return
        self._worker_thread.requestInterruption()
        self._worker_thread.quit()
        if self._worker_thread.wait(1500):
            return
        self._worker_thread.terminate()
        self._worker_thread.wait(1000)

    def _dispatch_pending_query(self) -> None:
        self._dispatch_search.emit(self._latest_token, self._pending_query, self._limit, True)

    @QtCore.Slot(int, object)
    def _handle_results(self, token: int, result: object) -> None:
        if token != self._latest_token:
            return
        self._set_busy(False)
        self.results_changed.emit(result)

    def _set_busy(self, busy: bool) -> None:
        if self._busy == busy:
            return
        self._busy = busy
        self.busy_changed.emit(busy)


class DexMainWindow(QtWidgets.QMainWindow):
    def __init__(
        self,
        backend: DexCliBackend,
        refresh_ms: int = 5000,
        controller: DexStateController | None = None,
        terminal_auto_start: bool = False,
    ) -> None:
        super().__init__()
        self.backend = backend
        self.controller = controller or DexStateController(backend, refresh_ms=refresh_ms)
        self.search_controller = RepoSearchController(backend)
        self._current_state: ControlRoomState | None = None
        self._pending_focus_key: str | None = None
        self._pending_review_focus_key: str | None = None
        self._pending_session_focus_key: str | None = None
        self._palette_highlighted_item_id: str | None = None
        self._busy_label: str = ""
        self._search_busy = False
        self._repo_search_results = RepoSearchResultSet(
            query="",
            available=True,
            disabled_reason="Type at least 2 characters to search the repo.",
            file_hits=[],
            content_hits=[],
        )

        self.setWindowTitle("Dex Control Room")
        self.resize(1600, 980)
        apply_control_room_theme(self)

        self.hierarchy_panel = HierarchyControlPanel(artifact_reader=self.backend.read_repo_text)
        self.session_panel = SessionPanel()
        self.builder_panel = BuilderPanel()
        self.review_panel = ReviewStagePanel()
        self.events_panel = EventsPanel()
        self.terminal_panel = EmbeddedTerminalPanel(
            backend.repo_root,
            auto_start=terminal_auto_start,
        )
        self.command_strip = CommandStrip()
        self.shell_sidebar = ShellSidebar()
        self.composer_bar = ComposerBar()
        self.receipts_output = QtWidgets.QPlainTextEdit()
        self.receipts_output.setObjectName("receiptsDock")
        self.receipts_output.setReadOnly(True)
        self.launch_results_output = QtWidgets.QPlainTextEdit()
        self.launch_results_output.setObjectName("launchResultsDock")
        self.launch_results_output.setReadOnly(True)
        self.global_status_label = QtWidgets.QLabel("No hierarchy")
        self.global_status_label.setObjectName("statusGlobal")
        self.context_status_label = QtWidgets.QLabel("No context")
        self.context_status_label.setObjectName("statusContext")
        self._command_palette_shortcut = QtGui.QShortcut(QtGui.QKeySequence("Meta+K"), self)
        self._command_palette_shortcut.activated.connect(self._focus_command_palette)

        central = QtWidgets.QWidget()
        central_layout = QtWidgets.QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.addWidget(self.command_strip)

        shell_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        shell_splitter.setChildrenCollapsible(False)
        shell_splitter.addWidget(self.shell_sidebar)

        workspace_column = QtWidgets.QWidget()
        workspace_layout = QtWidgets.QVBoxLayout(workspace_column)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.addWidget(self.hierarchy_panel, 1)
        workspace_layout.addWidget(self.composer_bar)
        shell_splitter.addWidget(workspace_column)
        shell_splitter.setSizes([250, 1350])

        central_layout.addWidget(shell_splitter, 1)
        self.setCentralWidget(central)

        self.right_dock = QtWidgets.QDockWidget("Right Dock", self)
        self.right_dock.setObjectName("rightDock")
        self.right_dock.setAllowedAreas(QtCore.Qt.RightDockWidgetArea)
        self.right_dock.setWidget(self.hierarchy_panel.right_tabs)
        self.addDockWidget(QtCore.Qt.RightDockWidgetArea, self.right_dock)

        self.session_controls_widget = self._build_session_shell()

        self.bottom_tabs = QtWidgets.QTabWidget()
        self.bottom_tabs.addTab(self.events_panel, "Events")
        self.bottom_tabs.addTab(self.receipts_output, "Output / Receipts")
        self.bottom_tabs.addTab(self.terminal_panel, "Terminal")
        self.bottom_tabs.addTab(self.session_controls_widget, "Session Controls")
        self.bottom_tabs.addTab(self.launch_results_output, "Launch Results")

        self.bottom_dock = QtWidgets.QDockWidget("Tool Dock", self)
        self.bottom_dock.setObjectName("bottomDock")
        self.bottom_dock.setAllowedAreas(QtCore.Qt.BottomDockWidgetArea)
        self.bottom_dock.setWidget(self.bottom_tabs)
        self.addDockWidget(QtCore.Qt.BottomDockWidgetArea, self.bottom_dock)

        self.statusBar().addWidget(self.global_status_label, 1)
        self.statusBar().addPermanentWidget(self.context_status_label)

        self._connect_signals()
        QtCore.QTimer.singleShot(0, self.controller.refresh)

    def _build_session_shell(self) -> QtWidgets.QWidget:
        top_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        top_splitter.setChildrenCollapsible(False)
        top_splitter.addWidget(self._wrap_scroll(self.session_panel))
        top_splitter.addWidget(self.builder_panel)
        top_splitter.addWidget(self._wrap_scroll(self.review_panel))
        top_splitter.setSizes([320, 700, 360])

        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(top_splitter)
        return container

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        shutdown = getattr(self.controller, "shutdown", None)
        if callable(shutdown):
            shutdown()
        self.search_controller.shutdown()
        self.terminal_panel.shutdown()
        super().closeEvent(event)

    def _wrap_scroll(self, widget: QtWidgets.QWidget) -> QtWidgets.QScrollArea:
        scroll = QtWidgets.QScrollArea()
        scroll.setWidget(widget)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        return scroll

    def _connect_signals(self) -> None:
        self.controller.state_changed.connect(self._apply_state)
        self.controller.busy_changed.connect(self._set_busy)
        self.controller.error_occurred.connect(self._show_error)
        self.controller.command_finished.connect(self._handle_command_finished)
        self.search_controller.results_changed.connect(self._apply_repo_search_results)
        self.search_controller.busy_changed.connect(self._set_search_busy)

        self.hierarchy_panel.materialize_requested.connect(self._materialize_seed)
        self.hierarchy_panel.start_requested.connect(self._start_packet)
        self.hierarchy_panel.report_requested.connect(self._report_packet)
        self.hierarchy_panel.decision_requested.connect(self._decide_packet)
        self.hierarchy_panel.file_save_requested.connect(self._save_editor_file)
        self.hierarchy_panel.session_use_requested.connect(self._use_packet_session)
        self.hierarchy_panel.session_scope_add_requested.connect(self._packet_session_add_scope)
        self.hierarchy_panel.session_scope_remove_requested.connect(self._packet_session_remove_scope)
        self.hierarchy_panel.session_scope_freeze_requested.connect(self._packet_session_freeze_scope)
        self.hierarchy_panel.session_ingest_requested.connect(self._packet_session_ingest)
        self.hierarchy_panel.focus_terminal_requested.connect(self._focus_packet_terminal)
        self.hierarchy_panel.search_owner_requested.connect(self._open_search_owner_workspace)
        self.hierarchy_panel.launch_requested.connect(self._launch_terminal_roster)
        self.hierarchy_panel.hub_action_requested.connect(self._dispatch_hub_action)
        self.hierarchy_panel.context_changed.connect(self._update_status_labels)
        self.command_strip.refresh_requested.connect(self.controller.refresh)
        self.command_strip.new_explore_requested.connect(lambda: self._open_new_session_dialog("explore"))
        self.command_strip.new_execute_requested.connect(lambda: self._open_new_session_dialog("execute"))
        self.command_strip.mission_requested.connect(self.hierarchy_panel.open_mission_control)
        self.command_strip.palette_query_changed.connect(self._refresh_palette_state)
        self.command_strip.palette_query_changed.connect(self.search_controller.set_query)
        self.command_strip.palette_item_highlighted.connect(self._highlight_palette_item)
        self.command_strip.palette_item_activated.connect(self._activate_palette_item)
        self.shell_sidebar.new_task_requested.connect(lambda: self._open_new_session_dialog("execute"))
        self.shell_sidebar.search_requested.connect(self._focus_command_palette)
        self.shell_sidebar.skills_requested.connect(self.hierarchy_panel.open_skills)
        self.shell_sidebar.automation_requested.connect(self.hierarchy_panel.open_automations)
        self.shell_sidebar.thread_selected.connect(self.hierarchy_panel.select_entry)
        self.shell_sidebar.thread_open_requested.connect(self.hierarchy_panel.open_entry)
        self.composer_bar.submit_requested.connect(self._submit_prompt_task)

        self.session_panel.new_explore_button.clicked.connect(
            lambda: self._open_new_session_dialog("explore")
        )
        self.session_panel.new_execute_button.clicked.connect(
            lambda: self._open_new_session_dialog("execute")
        )
        self.session_panel.use_session_button.clicked.connect(self._use_selected_session)
        self.session_panel.scope_add_button.clicked.connect(self._add_scope_file)
        self.session_panel.scope_remove_button.clicked.connect(self._remove_selected_scope_file)
        self.session_panel.scope_freeze_button.clicked.connect(
            lambda: self.controller.run_action("scope freeze", self.backend.scope_freeze)
        )
        self.session_panel.ingest_button.clicked.connect(self._open_ingest_dialog)
        self.session_panel.pack_create_button.clicked.connect(self._open_pack_create_dialog)
        self.session_panel.pack_promote_button.clicked.connect(self._open_promote_pack_dialog)

        self.builder_panel.run_builder_button.clicked.connect(
            lambda: self.controller.run_action("agent run builder", lambda: self.backend.agent_run("builder"))
        )
        self.builder_panel.run_reviewer_button.clicked.connect(
            lambda: self.controller.run_action("agent run reviewer", lambda: self.backend.agent_run("reviewer"))
        )
        self.builder_panel.run_stager_button.clicked.connect(
            lambda: self.controller.run_action("agent run stager", lambda: self.backend.agent_run("stager"))
        )

        self.review_panel.approve_once_button.clicked.connect(
            lambda: self._resolve_selected_approval("once")
        )
        self.review_panel.approve_session_button.clicked.connect(
            lambda: self._resolve_selected_approval("session")
        )
        self.review_panel.decline_button.clicked.connect(self._decline_selected_approval)
        self.review_panel.compact_button.clicked.connect(
            lambda: self.controller.run_action("session compact", self.backend.session_compact)
        )
        self.review_panel.snapshot_button.clicked.connect(
            lambda: self._open_named_action_dialog("Save Snapshot", "Name", self.backend.snapshot_save)
        )
        self.review_panel.checkpoint_button.clicked.connect(
            lambda: self._open_named_action_dialog("Save Checkpoint", "Name", self.backend.checkpoint_save)
        )
        self.review_panel.rollback_button.clicked.connect(self._open_rollback_dialog)

    @QtCore.Slot(object)
    def _apply_state(self, state: ControlRoomState) -> None:
        self._current_state = state
        self.command_strip.update_state(state)
        self.shell_sidebar.update_state(state)
        self.hierarchy_panel.update_state(state)
        if self._pending_focus_key:
            self.hierarchy_panel.focus_entity(self._pending_focus_key)
            self._pending_focus_key = None
        if self._pending_session_focus_key:
            self.hierarchy_panel.open_session(self._pending_session_focus_key)
            self._pending_session_focus_key = None
        if self._pending_review_focus_key:
            self.hierarchy_panel.open_review(self._pending_review_focus_key)
            self._pending_review_focus_key = None
        self.composer_bar.update_state(state)
        self.session_panel.update_state(state)
        self.builder_panel.update_state(state)
        self.review_panel.update_state(state)
        self.events_panel.update_state(state)
        self._refresh_search_workspace()
        self._refresh_palette_state(self.command_strip.search.text())
        if not self.command_strip.has_palette_focus():
            self.command_strip.close_palette()
        self._update_status_labels()

    @QtCore.Slot(bool)
    def _set_busy(self, busy: bool) -> None:
        if busy:
            self._busy_label = self.controller.active_label
        active_label = self._busy_label or self.controller.active_label
        review_only = active_label.startswith("packet decide")
        report_only = active_label.startswith("packet report")
        file_only = active_label.startswith("file save")
        session_only = active_label in {"session use", "scope add", "scope rm", "scope freeze", "ingest add"}

        self.command_strip.set_busy(busy and not review_only and not report_only and not file_only and not session_only)
        self.composer_bar.set_busy(busy and not review_only and not report_only and not file_only and not session_only)
        self.hierarchy_panel.set_action_busy(busy and not review_only and not report_only and not file_only and not session_only)
        self.hierarchy_panel.set_review_busy(busy and review_only)
        self.hierarchy_panel.set_report_busy(busy and report_only)
        self.hierarchy_panel.set_file_busy(busy and file_only)
        self.hierarchy_panel.set_session_busy(busy and session_only)
        self.session_panel.set_busy(busy and not review_only and not report_only and not file_only and not session_only)
        self.builder_panel.set_busy(busy and not review_only and not report_only and not file_only and not session_only)
        self.review_panel.set_busy(busy and not review_only and not report_only and not file_only and not session_only)
        if busy:
            self.statusBar().showMessage(f"Running Dex command: {active_label or 'busy'}")
        elif self._current_state is not None:
            self._busy_label = ""
            self.command_strip.update_state(self._current_state)
            self.shell_sidebar.update_state(self._current_state)
            self.hierarchy_panel.update_state(self._current_state)
            self.composer_bar.update_state(self._current_state)
            self.session_panel.update_state(self._current_state)
            self.builder_panel.update_state(self._current_state)
            self.review_panel.update_state(self._current_state)
            self._update_status_labels()
        else:
            self._busy_label = ""

    @QtCore.Slot(str, object)
    def _handle_command_finished(self, label: str, result: Any) -> None:
        self._append_receipt_output(label, result)
        self.hierarchy_panel.append_command_receipt(label, result)
        if label == "file save" and isinstance(result, dict):
            self.hierarchy_panel.apply_file_save_result(result)
        focus_key = self._focus_key_for_result(result)
        if focus_key:
            self._pending_focus_key = focus_key
            self.hierarchy_panel.focus_entity(focus_key)
            if label == "packet report":
                self._pending_review_focus_key = focus_key
            if label == "packet start":
                self._pending_session_focus_key = focus_key
        if label == "launch terminals" and isinstance(result, list):
            current = self.launch_results_output.toPlainText().strip()
            lines = [
                f"[{entry['index']}] {entry['title']} | {entry['profile_name']} | "
                f"{'ok' if entry['success'] else 'failed'} | {entry['message']}"
                for entry in result
            ]
            self.launch_results_output.setPlainText(f"{current}\n" + "\n".join(lines) if current else "\n".join(lines))
            self.bottom_tabs.setCurrentWidget(self.launch_results_output)
        else:
            self.bottom_tabs.setCurrentWidget(self.receipts_output)
        self.statusBar().showMessage(f"Completed: {label}", 5000)
        self._refresh_palette_state(self.command_strip.search.text())
        self._update_status_labels()

    @QtCore.Slot(str)
    def _show_error(self, message: str) -> None:
        current = self.receipts_output.toPlainText().strip()
        self.receipts_output.setPlainText(f"{current}\n\n! {message}".strip())
        self.hierarchy_panel.append_command_receipt("error", {"message": message})
        active_label = self._busy_label or self.controller.active_label
        if active_label.startswith("file save"):
            self.hierarchy_panel.show_file_save_error(message)
        elif active_label.startswith("packet report"):
            self.hierarchy_panel.show_report_error(message)
        elif active_label in {"session use", "scope add", "scope rm", "scope freeze", "ingest add"}:
            self.hierarchy_panel.show_session_error(message)
        else:
            QtWidgets.QMessageBox.critical(self, "Dex Error", message)
        self.statusBar().showMessage(message, 8000)
        self.bottom_tabs.setCurrentWidget(self.receipts_output)
        self._refresh_palette_state(self.command_strip.search.text())
        self._update_status_labels()

    def _use_selected_session(self) -> None:
        session_id = self.session_panel.selected_session_id()
        if session_id:
            self.controller.run_action("session use", lambda: self.backend.session_use(session_id))

    def _add_scope_file(self) -> None:
        relative = self._choose_scope_file()
        if relative is None:
            return
        self.controller.run_action("scope add", lambda: self.backend.scope_add(relative))

    def _remove_selected_scope_file(self) -> None:
        selected = self.session_panel.selected_scope_file()
        if selected:
            self.controller.run_action("scope rm", lambda: self.backend.scope_remove(selected))

    def _open_new_session_dialog(self, mode: str) -> None:
        dialog = NewSessionDialog(mode, self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return
        objective = dialog.objective.text().strip()
        if not objective:
            return
        worktree = dialog.worktree.text().strip() or None
        self.controller.run_action(
            "session new",
            lambda: self.backend.session_new(dialog.mode.currentText(), objective, worktree),
        )

    def _open_ingest_dialog(self) -> None:
        ingest_request = self._prompt_ingest_request()
        if ingest_request is None:
            return
        self.controller.run_action(
            "ingest add",
            lambda: self.backend.ingest_add(ingest_request["file_path"], ingest_request["mode"]),
        )

    def _choose_scope_file(self) -> str | None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Choose scope file",
            str(self.backend.repo_root),
        )
        if not path:
            return None
        repo_root = Path(self.backend.repo_root).resolve()
        try:
            return str(Path(path).resolve().relative_to(repo_root))
        except ValueError:
            return path

    def _prompt_ingest_request(self) -> dict[str, str] | None:
        dialog = IngestDocumentDialog(self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return None
        file_path = dialog.path.text().strip()
        if not file_path:
            return None
        return {"file_path": file_path, "mode": dialog.mode.currentText()}

    def _open_pack_create_dialog(self) -> None:
        dialog = NamedValueDialog("Create Pack", "Pack name", parent=self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return
        name = dialog.value.text().strip()
        if name:
            self.controller.run_action("pack create", lambda: self.backend.pack_create(name))

    def _open_promote_pack_dialog(self) -> None:
        if not self._current_state:
            return
        pack_id = self.session_panel.selected_pack_id()
        pack = next((entry for entry in self._current_state.packs if entry["id"] == pack_id), None)
        if not pack:
            return
        dialog = PromotePackDialog(pack["name"], self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return
        objective = dialog.objective.text().strip() or None
        self.controller.run_action(
            "session promote",
            lambda: self.backend.session_promote(pack_id, objective),
        )

    def _resolve_selected_approval(self, mode: str) -> None:
        approval_id = self.review_panel.selected_approval_id()
        if approval_id:
            self.controller.run_action(
                f"approval approve {mode}",
                lambda: self.backend.approval_approve(approval_id, mode),
            )

    def _decline_selected_approval(self) -> None:
        approval_id = self.review_panel.selected_approval_id()
        if approval_id:
            self.controller.run_action(
                "approval decline",
                lambda: self.backend.approval_decline(approval_id),
            )

    def _open_named_action_dialog(
        self,
        title: str,
        label: str,
        backend_action: Any,
    ) -> None:
        dialog = NamedValueDialog(title, label, parent=self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return
        value = dialog.value.text().strip()
        if value:
            self.controller.run_action(title.lower(), lambda: backend_action(value))

    def _open_rollback_dialog(self) -> None:
        if not self._current_state or not self._current_state.snapshots:
            return
        dialog = RollbackSnapshotDialog(self._current_state.snapshots, self)
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return
        snapshot_id = dialog.selected_snapshot_id()
        if snapshot_id:
            self.controller.run_action("rollback", lambda: self.backend.rollback(snapshot_id))

    def _materialize_seed(self, seed_ref: str) -> None:
        self.controller.run_action(
            "packet create --from-seed",
            lambda: self.backend.packet_create_from_seed(seed_ref),
        )

    def _start_packet(self, packet_id: str) -> None:
        self.controller.run_action(
            "packet start",
            lambda: self.backend.packet_start(packet_id),
        )

    def _use_packet_session(self, payload: dict[str, Any]) -> None:
        session_id = payload.get("sessionId")
        if not isinstance(session_id, str):
            return

        def _operation() -> dict[str, Any]:
            result = self.backend.session_use(session_id)
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["assignmentId"] = payload.get("assignmentId")
            enriched["sessionId"] = session_id
            enriched["message"] = f"using bound session {session_id}"
            return enriched

        self.controller.run_action("session use", _operation)

    def _packet_session_add_scope(self, payload: dict[str, Any]) -> None:
        relative = self._choose_scope_file()
        if relative is None:
            return

        def _operation() -> dict[str, Any]:
            result = self.backend.scope_add(relative)
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["assignmentId"] = payload.get("assignmentId")
            enriched["sessionId"] = payload.get("sessionId")
            enriched["filesChanged"] = [relative]
            enriched["message"] = f"scope add {relative}"
            return enriched

        self.controller.run_action("scope add", _operation)

    def _packet_session_remove_scope(self, payload: dict[str, Any]) -> None:
        selected_file = payload.get("selectedFile")
        if not isinstance(selected_file, str) or not selected_file.strip():
            return

        def _operation() -> dict[str, Any]:
            result = self.backend.scope_remove(selected_file)
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["assignmentId"] = payload.get("assignmentId")
            enriched["sessionId"] = payload.get("sessionId")
            enriched["filesChanged"] = [selected_file]
            enriched["message"] = f"scope rm {selected_file}"
            return enriched

        self.controller.run_action("scope rm", _operation)

    def _packet_session_freeze_scope(self, payload: dict[str, Any]) -> None:
        def _operation() -> dict[str, Any]:
            result = self.backend.scope_freeze()
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["assignmentId"] = payload.get("assignmentId")
            enriched["sessionId"] = payload.get("sessionId")
            enriched["message"] = "scope frozen"
            return enriched

        self.controller.run_action("scope freeze", _operation)

    def _packet_session_ingest(self, payload: dict[str, Any]) -> None:
        ingest_request = self._prompt_ingest_request()
        if ingest_request is None:
            return

        def _operation() -> dict[str, Any]:
            result = self.backend.ingest_add(ingest_request["file_path"], ingest_request["mode"])
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["assignmentId"] = payload.get("assignmentId")
            enriched["sessionId"] = payload.get("sessionId")
            enriched["message"] = f"ingest add {Path(ingest_request['file_path']).name}"
            return enriched

        self.controller.run_action("ingest add", _operation)

    def _focus_packet_terminal(self, _payload: dict[str, Any]) -> None:
        self.bottom_tabs.setCurrentWidget(self.terminal_panel)

    def _open_session_controls(self) -> None:
        self.bottom_tabs.setCurrentWidget(self.session_controls_widget)

    @QtCore.Slot(str)
    def _dispatch_hub_action(self, action_id: str) -> None:
        if action_id == "open_mission_control":
            self.hierarchy_panel.open_mission_control()
            return
        if action_id == "open_session_controls":
            self._open_session_controls()
            return
        if action_id == "focus_terminal":
            self.bottom_tabs.setCurrentWidget(self.terminal_panel)
            return
        if action_id == "new_explore":
            self._open_new_session_dialog("explore")
            return
        if action_id == "new_execute":
            self._open_new_session_dialog("execute")
            return
        if action_id == "run_builder":
            self.controller.run_action("agent run builder", lambda: self.backend.agent_run("builder"))
            return
        if action_id == "run_reviewer":
            self.controller.run_action("agent run reviewer", lambda: self.backend.agent_run("reviewer"))
            return
        if action_id == "run_stager":
            self.controller.run_action("agent run stager", lambda: self.backend.agent_run("stager"))
            return
        if action_id == "compact_active_session":
            self.controller.run_action("session compact", self.backend.session_compact)
            return
        if action_id == "launch_default_dex_roster":
            hierarchy = self._current_state.hierarchy if self._current_state is not None else None
            if hierarchy is None:
                return
            self._launch_terminal_roster(
                [spec.to_dict() for spec in build_default_terminal_roster(hierarchy, 5)]
            )
            return
        if action_id == "open_skills":
            self.hierarchy_panel.open_skills()
            return
        if action_id == "open_automations":
            self.hierarchy_panel.open_automations()

    def _decide_packet(
        self,
        packet_id: str,
        report_id: str,
        decider_role: str,
        decision: str,
        summary: str,
    ) -> None:
        self.controller.run_action(
            f"packet decide {decision}",
            lambda: self.backend.packet_decide(
                packet_id,
                report_id,
                decider_role,
                decision,
                summary,
            ),
        )

    def _report_packet(self, payload: dict[str, Any]) -> None:
        def _operation() -> dict[str, Any]:
            result = self.backend.packet_report(
                str(payload["packetId"]),
                str(payload["outcome"]),
                str(payload["summary"]),
                files_changed=[
                    str(path)
                    for path in payload.get("filesChanged", [])
                    if isinstance(path, str)
                ],
                proof_refs=[
                    str(ref)
                    for ref in payload.get("proofRefs", [])
                    if isinstance(ref, str)
                ],
                risks=[
                    str(risk)
                    for risk in payload.get("risks", [])
                    if isinstance(risk, str)
                ],
                escalation=str(payload.get("escalation", "")).strip() or None,
                from_session=bool(payload.get("fromSession", False)),
                session_id=(
                    str(payload["sessionId"])
                    if payload.get("sessionId") is not None
                    else None
                ),
            )
            packet = result.get("packet") if isinstance(result, dict) else None
            assignment = result.get("assignment") if isinstance(result, dict) else None
            report = result.get("report") if isinstance(result, dict) else None
            enriched = dict(result) if isinstance(result, dict) else {"result": result}
            packet_id = (
                str(packet.get("id"))
                if isinstance(packet, dict) and packet.get("id") is not None
                else str(payload["packetId"])
            )
            report_id = (
                str(report.get("id"))
                if isinstance(report, dict) and report.get("id") is not None
                else None
            )
            assignment_id = (
                str(assignment.get("id"))
                if isinstance(assignment, dict) and assignment.get("id") is not None
                else None
            )
            enriched["entityKey"] = payload.get("entityKey") or packet_id
            enriched["packetId"] = packet_id
            if report_id is not None:
                enriched["reportId"] = report_id
            if assignment_id is not None:
                enriched["assignmentId"] = assignment_id
            enriched["filesChanged"] = [
                str(path)
                for path in payload.get("filesChanged", [])
                if isinstance(path, str)
            ]
            enriched["message"] = (
                f"packet={packet_id} | outcome={payload.get('outcome')} | "
                f"files={len(enriched['filesChanged'])}"
            )
            return enriched

        self.controller.run_action("packet report", _operation)

    def _save_editor_file(self, payload: dict[str, Any]) -> None:
        def _operation() -> dict[str, Any]:
            result = self.backend.write_repo_text(
                str(payload["relativePath"]),
                str(payload["content"]),
                write_targets=[str(path) for path in payload.get("writeTargets", []) if isinstance(path, str)],
                expected_modified_time_ns=(
                    int(payload["expectedModifiedTimeNs"])
                    if payload.get("expectedModifiedTimeNs") is not None
                    else None
                ),
                allow_create=bool(payload.get("allowCreate", False)),
            )
            enriched = result.to_dict()
            artifact_change = payload.get("artifactChange")
            if isinstance(artifact_change, dict):
                enriched["artifactChange"] = {
                    "artifactId": artifact_change.get("artifactId"),
                    "relativePath": result.relative_path,
                    "beforeText": artifact_change.get("beforeText", ""),
                    "afterText": artifact_change.get("afterText", payload.get("content", "")),
                    "beforeExistsOnDisk": bool(artifact_change.get("beforeExistsOnDisk", False)),
                    "afterExistsOnDisk": True,
                    "beforeModifiedTimeNs": artifact_change.get("beforeModifiedTimeNs"),
                    "afterModifiedTimeNs": result.modified_time_ns,
                    "created": bool(result.created or artifact_change.get("created", False)),
                    "diffUnavailableReason": artifact_change.get("diffUnavailableReason"),
                }
            enriched["relativePath"] = result.relative_path
            enriched["sizeBytes"] = result.size_bytes
            enriched["modifiedTimeNs"] = result.modified_time_ns
            enriched["entityKey"] = payload.get("entityKey")
            enriched["packetId"] = payload.get("packetId")
            enriched["seedRef"] = payload.get("seedRef")
            enriched["filesChanged"] = [result.relative_path]
            enriched["savedPath"] = result.relative_path
            return enriched

        self.controller.run_action("file save", _operation, refresh_after=False)

    def _launch_terminal_roster(self, specs: list[dict[str, Any]]) -> None:
        self.controller.run_action(
            "launch terminals",
            lambda: self.backend.launch_terminal_roster(specs),
            refresh_after=False,
        )

    def _submit_prompt_task(self, mode: str, objective: str) -> None:
        self.controller.run_action(
            "session new",
            lambda: self.backend.session_new(mode, objective),
        )

    def _focus_command_palette(self) -> None:
        self._refresh_palette_state(self.command_strip.search.text())
        self.command_strip.focus_palette()

    @QtCore.Slot(str)
    def _refresh_palette_state(self, query: str) -> None:
        repo_results = self._repo_search_results if self._repo_search_results.query == query else None
        palette_state = build_command_palette_state(
            self._current_state,
            query,
            self.hierarchy_panel.current_context_entry(),
            [
                OpenWorkspaceDescriptor(
                    tab_id=str(entry["tab_id"]),
                    title=str(entry["title"]),
                    entity_key=str(entry["entity_key"]) if entry["entity_key"] is not None else None,
                )
                for entry in self.hierarchy_panel.open_workspace_descriptors()
            ],
            self.hierarchy_panel.thread_receipts(),
            repo_search_results=repo_results,
            highlighted_item_id=self._palette_highlighted_item_id,
        )
        self._palette_highlighted_item_id = palette_state.highlighted_item_id
        self.command_strip.set_palette_state(palette_state)

    @QtCore.Slot(object)
    def _apply_repo_search_results(self, results: RepoSearchResultSet) -> None:
        self._repo_search_results = results
        self._refresh_search_workspace()
        self._refresh_palette_state(self.command_strip.search.text())

    @QtCore.Slot(bool)
    def _set_search_busy(self, busy: bool) -> None:
        self._search_busy = busy
        self._refresh_search_workspace()

    @QtCore.Slot(object)
    def _highlight_palette_item(self, item: CommandPaletteItem) -> None:
        self._palette_highlighted_item_id = item.item_id
        if item.kind == "work_item" and item.entity_key:
            self.hierarchy_panel.select_entry(item.entity_key)
        elif item.kind == "artifact" and item.entity_key:
            self.hierarchy_panel.select_entry(item.entity_key)

    @QtCore.Slot(object)
    def _activate_palette_item(self, item: CommandPaletteItem) -> None:
        if item.kind == "command":
            if not item.enabled:
                self.command_strip.palette_footer.setText(item.disabled_reason or item.secondary_text)
                return
            self.command_strip.close_palette()
            self._dispatch_palette_command(item)
            return

        self.command_strip.close_palette()
        if item.kind == "work_item" and item.entity_key:
            self.hierarchy_panel.open_entry(item.entity_key)
        elif item.kind == "artifact" and item.entity_key and item.artifact_path:
            self.hierarchy_panel.open_artifact(item.entity_key, item.artifact_path)
        elif item.kind in {"repo_file", "content_match"}:
            result_id = item.command_payload.get("result_id")
            self._open_search_tab(result_id if isinstance(result_id, str) else None)
        elif item.kind == "open_tab":
            tab_id = item.command_payload.get("tab_id")
            if isinstance(tab_id, str):
                self.hierarchy_panel.focus_workspace_tab(tab_id)
        elif item.kind == "receipt":
            if item.entity_key:
                self.hierarchy_panel.focus_entity(item.entity_key)
            else:
                self.bottom_tabs.setCurrentWidget(self.receipts_output)

    def _dispatch_palette_command(self, item: CommandPaletteItem) -> None:
        if item.command_id == "refresh":
            self.controller.refresh()
        elif item.command_id == "new_explore":
            self._open_new_session_dialog("explore")
        elif item.command_id == "new_execute":
            self._open_new_session_dialog("execute")
        elif item.command_id == "open_mission_control":
            self.hierarchy_panel.open_mission_control()
        elif item.command_id == "open_skills":
            self.hierarchy_panel.open_skills()
        elif item.command_id == "open_automations":
            self.hierarchy_panel.open_automations()
        elif item.command_id == "open_search_results":
            result_id = item.command_payload.get("result_id")
            self._open_search_tab(result_id if isinstance(result_id, str) else None)
        elif item.command_id == "open_session":
            if item.entity_key:
                self.hierarchy_panel.open_session(item.entity_key)
        elif item.command_id == "report":
            if item.entity_key:
                self.hierarchy_panel.open_report(item.entity_key)
        elif item.command_id == "materialize":
            seed_ref = item.command_payload.get("seed_ref")
            if isinstance(seed_ref, str):
                self._materialize_seed(seed_ref)
        elif item.command_id == "start":
            packet_id = item.command_payload.get("packet_id")
            if isinstance(packet_id, str):
                self._start_packet(packet_id)
        elif item.command_id in {"accept", "reject"}:
            if item.entity_key:
                self.hierarchy_panel.open_review(item.entity_key, item.command_id)

    def _append_receipt_output(self, label: str, result: Any) -> None:
        payload = json.dumps(result, indent=2, sort_keys=True) if not isinstance(result, str) else result
        current = self.receipts_output.toPlainText().strip()
        next_block = f"$ {label}\n{payload}"
        self.receipts_output.setPlainText(f"{current}\n\n{next_block}".strip())

    def _focus_key_for_result(self, result: Any) -> str | None:
        if not isinstance(result, dict):
            return None
        if isinstance(result.get("entityKey"), str):
            return str(result["entityKey"])
        if isinstance(result.get("packetId"), str):
            return str(result["packetId"])
        if isinstance(result.get("seedRef"), str):
            return str(result["seedRef"])
        return None

    def _refresh_search_workspace(self, selected_result_id: str | None = None) -> None:
        query_text = self.command_strip.search.text()
        search_results = self._repo_search_results
        if self._search_busy and query_text.strip() and query_text != self._repo_search_results.query:
            search_results = RepoSearchResultSet(
                query=query_text,
                available=True,
                disabled_reason="Searching the repo...",
                file_hits=[],
                content_hits=[],
            )
        active_entry = self.hierarchy_panel.current_context_entry()
        open_entity_keys = [
            str(entry["entity_key"])
            for entry in self.hierarchy_panel.open_workspace_descriptors()
            if entry["entity_key"] is not None
        ]
        receipts_by_entity: dict[str, list[Any]] = {}
        for receipt in self.hierarchy_panel.thread_receipts():
            if not receipt.entity_key:
                continue
            receipts_by_entity.setdefault(receipt.entity_key, []).append(receipt)
        search_state = build_search_workspace_state(
            self._current_state.hierarchy if self._current_state is not None else None,
            search_results,
            selected_result_id=selected_result_id or self.hierarchy_panel.current_search_selected_result_id(),
            open_entity_keys=open_entity_keys,
            active_entity_key=active_entry.selection.key if active_entry is not None else None,
            is_busy=self._search_busy,
            receipts_by_entity=receipts_by_entity,
        )
        self.hierarchy_panel.update_search_state(search_state)

    def _open_search_tab(self, selected_result_id: str | None = None) -> None:
        self._refresh_search_workspace(selected_result_id=selected_result_id)
        self.hierarchy_panel.open_search()

    @QtCore.Slot(str, str)
    def _open_search_owner_workspace(self, entity_key: str, relative_path: str) -> None:
        self.hierarchy_panel.open_artifact(entity_key, relative_path)

    @QtCore.Slot()
    @QtCore.Slot(str)
    def _update_status_labels(self, _context: str | None = None) -> None:
        if self._current_state is None or self._current_state.hierarchy is None:
            self.global_status_label.setText("No hierarchy")
        else:
            overview = self._current_state.hierarchy.overview
            self.global_status_label.setText(
                f"{overview.project_id} | {overview.phase}/{overview.milestone} | "
                f"{overview.ready_seed_count} ready | {overview.decision_backlog_count} decisions"
            )

        active = self._current_state.active_session if self._current_state is not None else None
        context = self.hierarchy_panel.current_context_label()
        if active:
            self.context_status_label.setText(f"{context} | session={active['objective']}")
        else:
            self.context_status_label.setText(context)

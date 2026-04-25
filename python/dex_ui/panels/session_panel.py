from __future__ import annotations

from typing import Any

from PySide6 import QtCore, QtWidgets


class SessionPanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QtWidgets.QVBoxLayout(self)

        self.active_summary = QtWidgets.QLabel("No active session")
        self.active_summary.setWordWrap(True)
        layout.addWidget(self.active_summary)

        self.new_explore_button = QtWidgets.QPushButton("New Explore")
        self.new_execute_button = QtWidgets.QPushButton("New Execute")
        self.use_session_button = QtWidgets.QPushButton("Use Selected Session")
        top_buttons = QtWidgets.QHBoxLayout()
        top_buttons.addWidget(self.new_explore_button)
        top_buttons.addWidget(self.new_execute_button)
        layout.addLayout(top_buttons)
        layout.addWidget(self.use_session_button)

        self.sessions_list = QtWidgets.QListWidget()
        self.sessions_list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        layout.addWidget(self._wrap_group("Sessions", self.sessions_list), 1)

        self.scope_files_list = QtWidgets.QListWidget()
        self.scope_files_list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.scope_add_button = QtWidgets.QPushButton("Add Scope File")
        self.scope_remove_button = QtWidgets.QPushButton("Remove Selected File")
        self.scope_freeze_button = QtWidgets.QPushButton("Freeze Scope")
        layout.addWidget(self._wrap_group("Scope Files", self.scope_files_list), 1)
        layout.addWidget(self.scope_add_button)
        layout.addWidget(self.scope_remove_button)
        layout.addWidget(self.scope_freeze_button)

        self.docs_list = QtWidgets.QListWidget()
        self.ingest_button = QtWidgets.QPushButton("Ingest Document")
        layout.addWidget(self._wrap_group("Docs", self.docs_list), 1)
        layout.addWidget(self.ingest_button)

        self.packs_list = QtWidgets.QListWidget()
        self.pack_create_button = QtWidgets.QPushButton("Create Pack")
        self.pack_promote_button = QtWidgets.QPushButton("Promote Selected Pack")
        layout.addWidget(self._wrap_group("Packs", self.packs_list), 1)
        layout.addWidget(self.pack_create_button)
        layout.addWidget(self.pack_promote_button)

    def update_state(self, state: Any) -> None:
        active = state.active_session
        if active:
            self.active_summary.setText(
                "\n".join(
                    [
                        f"Mode: {active['mode']}",
                        f"Status: {active['status']}",
                        f"Objective: {active['objective']}",
                        f"Repo: {active['repoRoot']}",
                    ]
                )
            )
        else:
            self.active_summary.setText("No active session")

        self._fill_sessions(state.sessions, state.dex_state.get("activeSessionId"))
        self._fill_list(self.scope_files_list, active["scope"]["selectedFiles"] if active else [])
        self._fill_list(self.docs_list, active["scope"]["selectedDocs"] if active else [])
        self._fill_packs(state.packs)

        has_active = active is not None
        scope_frozen = bool(active and active["scope"]["scopeFrozen"])
        self.use_session_button.setEnabled(bool(state.sessions))
        self.scope_add_button.setEnabled(has_active and not scope_frozen)
        self.scope_remove_button.setEnabled(has_active and not scope_frozen)
        self.scope_freeze_button.setEnabled(has_active and not scope_frozen)
        self.ingest_button.setEnabled(has_active)
        self.pack_create_button.setEnabled(bool(active and active["mode"] == "explore"))
        self.pack_promote_button.setEnabled(bool(state.packs))

    def selected_session_id(self) -> str | None:
        item = self.sessions_list.currentItem()
        return item.data(QtCore.Qt.UserRole) if item else None

    def selected_scope_file(self) -> str | None:
        item = self.scope_files_list.currentItem()
        return item.text() if item else None

    def selected_pack_id(self) -> str | None:
        item = self.packs_list.currentItem()
        return item.data(QtCore.Qt.UserRole) if item else None

    def set_busy(self, busy: bool) -> None:
        self.setDisabled(busy)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        layout.addWidget(widget)
        return group

    def _fill_sessions(self, sessions: list[dict[str, Any]], active_session_id: str | None) -> None:
        self.sessions_list.clear()
        for session in sessions:
            label = f"{session['mode']} | {session['status']} | {session['objective']}"
            item = QtWidgets.QListWidgetItem(label)
            item.setData(QtCore.Qt.UserRole, session["id"])
            if session["id"] == active_session_id:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.sessions_list.addItem(item)

    def _fill_list(self, widget: QtWidgets.QListWidget, values: list[str]) -> None:
        widget.clear()
        for value in values:
            widget.addItem(value)

    def _fill_packs(self, packs: list[dict[str, Any]]) -> None:
        self.packs_list.clear()
        for pack in packs:
            item = QtWidgets.QListWidgetItem(f"{pack['name']} | {pack['objective']}")
            item.setData(QtCore.Qt.UserRole, pack["id"])
            self.packs_list.addItem(item)

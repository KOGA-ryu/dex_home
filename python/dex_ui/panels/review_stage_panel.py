from __future__ import annotations

from typing import Any

from PySide6 import QtCore, QtWidgets


class ReviewStagePanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QtWidgets.QVBoxLayout(self)

        self.budget_summary = QtWidgets.QLabel("No budget loaded")
        self.budget_summary.setWordWrap(True)
        layout.addWidget(self.budget_summary)

        self.approvals_list = QtWidgets.QListWidget()
        layout.addWidget(self._wrap_group("Approvals", self.approvals_list), 1)

        approval_buttons = QtWidgets.QHBoxLayout()
        self.approve_once_button = QtWidgets.QPushButton("Approve Once")
        self.approve_session_button = QtWidgets.QPushButton("Approve Session")
        self.decline_button = QtWidgets.QPushButton("Decline")
        approval_buttons.addWidget(self.approve_once_button)
        approval_buttons.addWidget(self.approve_session_button)
        approval_buttons.addWidget(self.decline_button)
        layout.addLayout(approval_buttons)

        self.snapshots_list = QtWidgets.QListWidget()
        layout.addWidget(self._wrap_group("Snapshots / Checkpoints", self.snapshots_list), 1)

        action_buttons = QtWidgets.QHBoxLayout()
        self.compact_button = QtWidgets.QPushButton("Compact")
        self.snapshot_button = QtWidgets.QPushButton("Save Snapshot")
        self.checkpoint_button = QtWidgets.QPushButton("Save Checkpoint")
        self.rollback_button = QtWidgets.QPushButton("Rollback")
        action_buttons.addWidget(self.compact_button)
        action_buttons.addWidget(self.snapshot_button)
        action_buttons.addWidget(self.checkpoint_button)
        action_buttons.addWidget(self.rollback_button)
        layout.addLayout(action_buttons)

    def update_state(self, state: Any) -> None:
        active = state.active_session
        budget = state.budget
        if active and budget:
            self.budget_summary.setText(
                "\n".join(
                    [
                        f"Soft: {budget['softLimit']} | Hard: {budget['hardLimit']}",
                        f"Input: {budget['total']['inputTokens']} | Output: {budget['total']['outputTokens']}",
                        f"Cost: ${budget['total']['estimatedCostUsd']}",
                        f"Compactions: {budget['compactionCount']}",
                    ]
                )
            )
        else:
            self.budget_summary.setText("No budget loaded")

        self.approvals_list.clear()
        for approval in state.approvals:
            label = f"{approval['resolutionStatus']} | {approval['request']['summary']}"
            item = QtWidgets.QListWidgetItem(label)
            item.setData(QtCore.Qt.UserRole, approval["request"]["id"])
            self.approvals_list.addItem(item)

        self.snapshots_list.clear()
        for snapshot in state.snapshots:
            item = QtWidgets.QListWidgetItem(f"{snapshot['kind']} | {snapshot['name']}")
            item.setData(QtCore.Qt.UserRole, snapshot["id"])
            self.snapshots_list.addItem(item)

        has_active = active is not None
        has_pending = any(approval["resolutionStatus"] == "pending" for approval in state.approvals)
        has_snapshots = bool(state.snapshots)
        self.approve_once_button.setEnabled(has_pending)
        self.approve_session_button.setEnabled(has_pending)
        self.decline_button.setEnabled(has_pending)
        self.compact_button.setEnabled(has_active)
        self.snapshot_button.setEnabled(has_active)
        self.checkpoint_button.setEnabled(has_active)
        self.rollback_button.setEnabled(has_snapshots)

    def selected_approval_id(self) -> str | None:
        item = self.approvals_list.currentItem()
        return item.data(QtCore.Qt.UserRole) if item else None

    def selected_snapshot_id(self) -> str | None:
        item = self.snapshots_list.currentItem()
        return item.data(QtCore.Qt.UserRole) if item else None

    def set_busy(self, busy: bool) -> None:
        self.setDisabled(busy)

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        layout.addWidget(widget)
        return group

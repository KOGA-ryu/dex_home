from __future__ import annotations

from typing import Any

from PySide6 import QtCore, QtWidgets


class RollbackSnapshotDialog(QtWidgets.QDialog):
    def __init__(self, snapshots: list[dict[str, Any]], parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Rollback")

        layout = QtWidgets.QFormLayout(self)
        self.choice = QtWidgets.QComboBox()
        for snapshot in snapshots:
            label = f"{snapshot['kind']} | {snapshot['name']}"
            self.choice.addItem(label, snapshot["id"])
        layout.addRow("Snapshot", self.choice)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def selected_snapshot_id(self) -> str | None:
        return self.choice.currentData(QtCore.Qt.UserRole)


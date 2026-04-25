from __future__ import annotations

from PySide6 import QtWidgets


class NewSessionDialog(QtWidgets.QDialog):
    def __init__(self, mode: str, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"New {mode.title()} Session")

        layout = QtWidgets.QFormLayout(self)
        self.mode = QtWidgets.QComboBox()
        self.mode.addItems(["explore", "execute"])
        self.mode.setCurrentText(mode)
        self.objective = QtWidgets.QLineEdit()
        self.worktree = QtWidgets.QLineEdit()
        layout.addRow("Mode", self.mode)
        layout.addRow("Objective", self.objective)
        layout.addRow("Worktree", self.worktree)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


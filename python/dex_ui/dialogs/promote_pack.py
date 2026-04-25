from __future__ import annotations

from PySide6 import QtWidgets


class PromotePackDialog(QtWidgets.QDialog):
    def __init__(self, pack_name: str, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Promote Pack")

        layout = QtWidgets.QFormLayout(self)
        self.pack_name = QtWidgets.QLabel(pack_name)
        self.objective = QtWidgets.QLineEdit()
        self.objective.setPlaceholderText("Leave blank to reuse the pack objective")
        layout.addRow("Pack", self.pack_name)
        layout.addRow("Execute objective", self.objective)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


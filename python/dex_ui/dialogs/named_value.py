from __future__ import annotations

from PySide6 import QtWidgets


class NamedValueDialog(QtWidgets.QDialog):
    def __init__(
        self,
        title: str,
        label: str,
        placeholder: str = "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)

        layout = QtWidgets.QFormLayout(self)
        self.value = QtWidgets.QLineEdit()
        self.value.setPlaceholderText(placeholder)
        layout.addRow(label, self.value)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


from __future__ import annotations

from PySide6 import QtWidgets


class IngestDocumentDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ingest Document")

        layout = QtWidgets.QFormLayout(self)
        path_row = QtWidgets.QHBoxLayout()
        self.path = QtWidgets.QLineEdit()
        browse = QtWidgets.QPushButton("Browse")
        browse.clicked.connect(self._browse)
        path_row.addWidget(self.path)
        path_row.addWidget(browse)

        self.mode = QtWidgets.QComboBox()
        self.mode.addItems(["retrieve", "raw"])
        layout.addRow("File", path_row)
        layout.addRow("Mode", self.mode)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _browse(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Choose document")
        if path:
            self.path.setText(path)


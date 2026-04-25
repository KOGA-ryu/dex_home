from __future__ import annotations

from typing import Any

from PySide6 import QtWidgets


class BuilderPanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QtWidgets.QVBoxLayout(self)
        self.summary = QtWidgets.QLabel("No active session")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        controls = QtWidgets.QHBoxLayout()
        self.run_builder_button = QtWidgets.QPushButton("Run Builder")
        self.run_reviewer_button = QtWidgets.QPushButton("Run Reviewer")
        self.run_stager_button = QtWidgets.QPushButton("Run Stager")
        controls.addWidget(self.run_builder_button)
        controls.addWidget(self.run_reviewer_button)
        controls.addWidget(self.run_stager_button)
        layout.addLayout(controls)

        self.outputs = QtWidgets.QTabWidget()
        self.builder_output = self._make_output()
        self.reviewer_output = self._make_output()
        self.stager_output = self._make_output()
        self.organizer_output = self._make_output()
        self.outputs.addTab(self.builder_output, "Builder")
        self.outputs.addTab(self.reviewer_output, "Reviewer")
        self.outputs.addTab(self.stager_output, "Stager")
        self.outputs.addTab(self.organizer_output, "Organizer")
        layout.addWidget(self.outputs, 1)

    def update_state(self, state: Any) -> None:
        active = state.active_session
        if active:
            self.summary.setText(
                "\n".join(
                    [
                        f"Objective: {active['objective']}",
                        f"Status: {active['status']}",
                        f"Active agent: {active.get('activeAgent') or 'none'}",
                        f"Focused files: {len(active['scope']['selectedFiles'])}",
                    ]
                )
            )
            outputs = active.get("outputsByRole", {})
            self.builder_output.setPlainText(outputs.get("builder", ""))
            self.reviewer_output.setPlainText(outputs.get("reviewer", ""))
            self.stager_output.setPlainText(outputs.get("stager", ""))
            self.organizer_output.setPlainText(outputs.get("organizer", ""))
        else:
            self.summary.setText("No active session")
            for widget in (
                self.builder_output,
                self.reviewer_output,
                self.stager_output,
                self.organizer_output,
            ):
                widget.clear()

        is_execute = bool(active and active["mode"] == "execute")
        self.run_builder_button.setEnabled(is_execute)
        self.run_reviewer_button.setEnabled(bool(is_execute and active.get("outputsByRole", {}).get("builder")))
        self.run_stager_button.setEnabled(is_execute)

    def set_busy(self, busy: bool) -> None:
        self.setDisabled(busy)

    def _make_output(self) -> QtWidgets.QPlainTextEdit:
        widget = QtWidgets.QPlainTextEdit()
        widget.setReadOnly(True)
        return widget

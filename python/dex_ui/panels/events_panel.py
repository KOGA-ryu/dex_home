from __future__ import annotations

from typing import Any

from PySide6 import QtWidgets


class EventsPanel(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QtWidgets.QVBoxLayout(self)
        self.events_output = QtWidgets.QPlainTextEdit()
        self.events_output.setReadOnly(True)
        layout.addWidget(self._wrap_group("Recent Events", self.events_output), 1)

    def update_state(self, state: Any) -> None:
        lines: list[str] = []
        for event in state.events:
            role = f" [{event.get('agentRole')}]" if event.get("agentRole") else ""
            lines.append(f"{event['timestamp']} {event['type']}{role}")
        self.events_output.setPlainText("\n".join(lines))

    def _wrap_group(self, title: str, widget: QtWidgets.QWidget) -> QtWidgets.QGroupBox:
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QVBoxLayout(group)
        layout.addWidget(widget)
        return group

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtTest, QtWidgets

from dex_ui.panels.terminal_panel import EmbeddedTerminalPanel


def _app() -> QtWidgets.QApplication:
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication([])
    return app


def _wait_for(predicate, timeout_ms: int = 3000) -> None:
    deadline = QtCore.QDeadlineTimer(timeout_ms)
    while not predicate():
        if deadline.hasExpired():
            raise AssertionError("Timed out waiting for Qt condition")
        QtWidgets.QApplication.processEvents(QtCore.QEventLoop.AllEvents, 50)


class EmbeddedTerminalPanelTest(unittest.TestCase):
    def setUp(self) -> None:
        _app()
        self.panel = EmbeddedTerminalPanel(
            "/Users/kogaryu/dev/dex_home",
            auto_start=True,
            terminal_argv=["/bin/sh", "-lc", "printf 'ready\\n'; exec /bin/cat"],
        )
        self.panel.show()
        QtWidgets.QApplication.processEvents()

    def tearDown(self) -> None:
        self.panel.shutdown()
        self.panel.close()
        QtWidgets.QApplication.processEvents()

    def test_auto_started_terminal_receives_output_and_echoes_input(self) -> None:
        _wait_for(lambda: self.panel.tabs.count() == 1)
        terminal = self.panel.current_terminal()
        self.assertIsNotNone(terminal)
        _wait_for(lambda: "ready" in terminal.view.toPlainText())

        terminal.view.setFocus()
        QtTest.QTest.keyClicks(terminal.view, "hello world")
        QtTest.QTest.keyClick(terminal.view, QtCore.Qt.Key_Return)
        _wait_for(lambda: "hello world" in terminal.view.toPlainText())

        self.assertTrue(terminal.session.is_running())
        self.assertIn("ready", terminal.view.toPlainText())

    def test_new_terminal_adds_tab_and_close_keeps_one_terminal_alive(self) -> None:
        _wait_for(lambda: self.panel.tabs.count() == 1)
        self.panel.new_button.click()
        _wait_for(lambda: self.panel.tabs.count() == 2)

        self.panel.tabs.setCurrentIndex(1)
        self.panel.close_button.click()
        _wait_for(lambda: self.panel.tabs.count() == 1)

        terminal = self.panel.current_terminal()
        self.assertIsNotNone(terminal)
        self.assertTrue(terminal.session.is_running())


if __name__ == "__main__":
    unittest.main()

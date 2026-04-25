from __future__ import annotations

import errno
import fcntl
import os
import pty
import re
import signal
import struct
import subprocess
import termios
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets


_ANSI_CSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_ANSI_OSC_RE = re.compile(r"\x1b\][^\x07]*(?:\x07|\x1b\\)")


def _default_shell_argv() -> list[str]:
    shell = Path(os.environ.get("SHELL") or "/bin/zsh")
    if not shell.exists():
        shell = Path("/bin/sh")
    if shell.name == "bash":
        return [str(shell), "--noprofile", "--norc", "-i"]
    if shell.name == "zsh":
        return [str(shell), "-f", "-i"]
    if shell.name == "fish":
        return [str(shell), "--private"]
    return [str(shell)]


def _strip_terminal_sequences(text: str) -> str:
    without_osc = _ANSI_OSC_RE.sub("", text)
    without_csi = _ANSI_CSI_RE.sub("", without_osc)
    return without_csi.replace("\r\n", "\n").replace("\r", "\n")


class PtyTerminalSession(QtCore.QObject):
    output_received = QtCore.Signal(str)
    status_changed = QtCore.Signal(str)
    exited = QtCore.Signal(int)

    def __init__(
        self,
        cwd: str | Path,
        argv: list[str] | None = None,
        parent: QtCore.QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.cwd = Path(cwd).resolve()
        self.argv = list(argv) if argv else _default_shell_argv()
        self._process: subprocess.Popen[bytes] | None = None
        self._master_fd: int | None = None
        self._read_notifier: QtCore.QSocketNotifier | None = None
        self._poll_timer = QtCore.QTimer(self)
        self._poll_timer.setInterval(150)
        self._poll_timer.timeout.connect(self._poll_process)
        self._rows = 24
        self._cols = 120

    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self) -> None:
        if self.is_running():
            return

        master_fd, slave_fd = pty.openpty()
        env = os.environ.copy()
        env.setdefault("TERM", "xterm-256color")
        env.setdefault("COLORTERM", "truecolor")
        env.setdefault("TERM_PROGRAM", "dex_home")

        try:
            process = subprocess.Popen(
                self.argv,
                cwd=str(self.cwd),
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                env=env,
                preexec_fn=os.setsid,
                close_fds=True,
            )
        except Exception:
            os.close(master_fd)
            os.close(slave_fd)
            raise

        os.close(slave_fd)
        os.set_blocking(master_fd, False)

        self._process = process
        self._master_fd = master_fd
        self._read_notifier = QtCore.QSocketNotifier(master_fd, QtCore.QSocketNotifier.Read, self)
        self._read_notifier.activated.connect(self._drain_output)
        self.resize(self._rows, self._cols)
        self._poll_timer.start()
        self.status_changed.emit(
            f"Running | {Path(self.argv[0]).name} | {self.cwd}"
        )

    def restart(self) -> None:
        self.stop()
        self.start()

    def stop(self) -> None:
        if self._process is not None and self.is_running():
            self._terminate_process()
        self._cleanup_io()
        self._process = None

    def write_text(self, text: str) -> None:
        if self._master_fd is None or not text:
            return
        try:
            os.write(self._master_fd, text.encode("utf-8", errors="ignore"))
        except OSError:
            return

    def send_signal(self, sig: int) -> None:
        if self._process is None or not self.is_running():
            return
        try:
            os.killpg(os.getpgid(self._process.pid), sig)
        except OSError:
            return

    def resize(self, rows: int, cols: int) -> None:
        self._rows = max(4, rows)
        self._cols = max(24, cols)
        if self._master_fd is None:
            return
        winsz = struct.pack("HHHH", self._rows, self._cols, 0, 0)
        try:
            fcntl.ioctl(self._master_fd, termios.TIOCSWINSZ, winsz)
        except OSError:
            return

    def _terminate_process(self) -> None:
        assert self._process is not None
        try:
            os.killpg(os.getpgid(self._process.pid), signal.SIGTERM)
        except OSError:
            return
        try:
            self._process.wait(timeout=0.4)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(self._process.pid), signal.SIGKILL)
            except OSError:
                pass
            try:
                self._process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                pass

    @QtCore.Slot()
    def _drain_output(self, *_args: object) -> None:
        if self._master_fd is None:
            return
        chunks: list[str] = []
        while True:
            try:
                raw = os.read(self._master_fd, 4096)
            except BlockingIOError:
                break
            except OSError as exc:
                if exc.errno in {errno.EIO, errno.EBADF}:
                    break
                raise
            if not raw:
                break
            text = _strip_terminal_sequences(raw.decode("utf-8", errors="replace"))
            if text:
                chunks.append(text)
        if chunks:
            self.output_received.emit("".join(chunks))

    @QtCore.Slot()
    def _poll_process(self) -> None:
        if self._process is None:
            return
        if self._process.poll() is None:
            return
        self._drain_output()
        exit_code = self._process.returncode or 0
        self.status_changed.emit(f"Exited ({exit_code}) | {self.cwd}")
        self.exited.emit(exit_code)
        self._cleanup_io()
        self._process = None

    def _cleanup_io(self) -> None:
        self._poll_timer.stop()
        if self._read_notifier is not None:
            self._read_notifier.setEnabled(False)
            self._read_notifier.deleteLater()
            self._read_notifier = None
        if self._master_fd is not None:
            try:
                os.close(self._master_fd)
            except OSError:
                pass
            self._master_fd = None


class TerminalView(QtWidgets.QPlainTextEdit):
    def __init__(self, session: PtyTerminalSession, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._session = session
        self.setObjectName("terminalView")
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.setLineWrapMode(QtWidgets.QPlainTextEdit.NoWrap)
        self.document().setMaximumBlockCount(4000)
        self.setTabChangesFocus(False)
        font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        font.setPointSize(max(font.pointSize(), 11))
        self.setFont(font)
        session.output_received.connect(self.append_output)

    def append_output(self, text: str) -> None:
        if not text:
            return
        cursor = self.textCursor()
        cursor.movePosition(QtGui.QTextCursor.End)
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:
        if event.matches(QtGui.QKeySequence.Copy) or event.matches(QtGui.QKeySequence.SelectAll):
            super().keyPressEvent(event)
            return
        if event.matches(QtGui.QKeySequence.Paste):
            text = QtWidgets.QApplication.clipboard().text()
            if text:
                self._session.write_text(text)
            return

        if not self._session.is_running():
            super().keyPressEvent(event)
            return

        if event.modifiers() & QtCore.Qt.ControlModifier and not event.modifiers() & QtCore.Qt.MetaModifier:
            if QtCore.Qt.Key_A <= event.key() <= QtCore.Qt.Key_Z:
                control = chr(event.key() - QtCore.Qt.Key_A + 1)
                self._session.write_text(control)
                return

        key_map = {
            QtCore.Qt.Key_Return: "\r",
            QtCore.Qt.Key_Enter: "\r",
            QtCore.Qt.Key_Backspace: "\x7f",
            QtCore.Qt.Key_Tab: "\t",
            QtCore.Qt.Key_Left: "\x1b[D",
            QtCore.Qt.Key_Right: "\x1b[C",
            QtCore.Qt.Key_Up: "\x1b[A",
            QtCore.Qt.Key_Down: "\x1b[B",
            QtCore.Qt.Key_Home: "\x1b[H",
            QtCore.Qt.Key_End: "\x1b[F",
            QtCore.Qt.Key_Delete: "\x1b[3~",
            QtCore.Qt.Key_PageUp: "\x1b[5~",
            QtCore.Qt.Key_PageDown: "\x1b[6~",
        }
        if event.key() in key_map:
            self._session.write_text(key_map[event.key()])
            return

        text = event.text()
        if text:
            self._session.write_text(text)
            return

        super().keyPressEvent(event)

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        metrics = QtGui.QFontMetrics(self.font())
        cols = max(24, self.viewport().width() // max(1, metrics.horizontalAdvance("M")))
        rows = max(4, self.viewport().height() // max(1, metrics.height()))
        self._session.resize(rows, cols)


class TerminalTab(QtWidgets.QWidget):
    def __init__(
        self,
        title: str,
        cwd: str | Path,
        argv: list[str] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.base_title = title
        self.cwd = Path(cwd).resolve()
        self.session = PtyTerminalSession(self.cwd, argv=argv, parent=self)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.status = QtWidgets.QLabel(f"Starting | {self.cwd}")
        self.status.setObjectName("workspaceMeta")
        self.status.setWordWrap(True)
        self.view = TerminalView(self.session)

        layout.addWidget(self.status)
        layout.addWidget(self.view, 1)

        self.session.status_changed.connect(self.status.setText)
        self.session.start()

    def title(self) -> str:
        if self.session.is_running():
            return self.base_title
        return f"{self.base_title} [exited]"

    def restart(self) -> None:
        self.view.clear()
        self.session.restart()

    def clear_output(self) -> None:
        self.view.clear()

    def interrupt(self) -> None:
        self.session.send_signal(signal.SIGINT)

    def shutdown(self) -> None:
        self.session.stop()


class EmbeddedTerminalPanel(QtWidgets.QWidget):
    def __init__(
        self,
        repo_root: str | Path,
        *,
        auto_start: bool = False,
        terminal_argv: list[str] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("embeddedTerminalPanel")
        self.repo_root = Path(repo_root).resolve()
        self.terminal_argv = list(terminal_argv) if terminal_argv else None
        self._next_terminal_index = 1

        layout = QtWidgets.QVBoxLayout(self)

        toolbar = QtWidgets.QHBoxLayout()
        self.new_button = QtWidgets.QPushButton("New Terminal")
        self.restart_button = QtWidgets.QPushButton("Restart")
        self.interrupt_button = QtWidgets.QPushButton("Interrupt")
        self.clear_button = QtWidgets.QPushButton("Clear")
        self.close_button = QtWidgets.QPushButton("Close Tab")
        self.context = QtWidgets.QLabel(str(self.repo_root))
        self.context.setObjectName("workspaceMeta")
        toolbar.addWidget(self.new_button)
        toolbar.addWidget(self.restart_button)
        toolbar.addWidget(self.interrupt_button)
        toolbar.addWidget(self.clear_button)
        toolbar.addWidget(self.close_button)
        toolbar.addStretch(1)
        toolbar.addWidget(self.context)

        self.tabs = QtWidgets.QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._sync_controls)

        layout.addLayout(toolbar)
        layout.addWidget(self.tabs, 1)

        self.new_button.clicked.connect(self.new_terminal)
        self.restart_button.clicked.connect(self._restart_current)
        self.interrupt_button.clicked.connect(self._interrupt_current)
        self.clear_button.clicked.connect(self._clear_current)
        self.close_button.clicked.connect(self._close_current)
        self._sync_controls()

        if auto_start:
            QtCore.QTimer.singleShot(0, self.new_terminal)

    def focus_terminal(self) -> None:
        terminal = self.current_terminal()
        if terminal is not None:
            self.tabs.setCurrentWidget(terminal)
            terminal.view.setFocus()

    def current_terminal(self) -> TerminalTab | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, TerminalTab) else None

    @QtCore.Slot()
    def new_terminal(self) -> None:
        title = f"Terminal {self._next_terminal_index}"
        self._next_terminal_index += 1
        terminal = TerminalTab(title, self.repo_root, argv=self.terminal_argv)
        terminal.session.exited.connect(lambda _code, tab=terminal: self._refresh_tab_title(tab))
        index = self.tabs.addTab(terminal, terminal.title())
        self.tabs.setCurrentIndex(index)
        self._sync_controls()
        terminal.view.setFocus()

    def shutdown(self) -> None:
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, TerminalTab):
                widget.shutdown()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        self.shutdown()
        super().closeEvent(event)

    def _refresh_tab_title(self, terminal: TerminalTab) -> None:
        index = self.tabs.indexOf(terminal)
        if index >= 0:
            self.tabs.setTabText(index, terminal.title())
        self._sync_controls()

    def _sync_controls(self, *_args: object) -> None:
        terminal = self.current_terminal()
        has_terminal = terminal is not None
        running = bool(terminal and terminal.session.is_running())
        self.restart_button.setEnabled(has_terminal)
        self.interrupt_button.setEnabled(running)
        self.clear_button.setEnabled(has_terminal)
        self.close_button.setEnabled(has_terminal)
        self.context.setText(str(terminal.cwd if terminal else self.repo_root))

    def _restart_current(self) -> None:
        terminal = self.current_terminal()
        if terminal is None:
            return
        terminal.restart()
        self._refresh_tab_title(terminal)
        terminal.view.setFocus()

    def _interrupt_current(self) -> None:
        terminal = self.current_terminal()
        if terminal is None:
            return
        terminal.interrupt()
        terminal.view.setFocus()

    def _clear_current(self) -> None:
        terminal = self.current_terminal()
        if terminal is None:
            return
        terminal.clear_output()
        terminal.view.setFocus()

    def _close_current(self) -> None:
        index = self.tabs.currentIndex()
        if index >= 0:
            self._close_tab(index)

    def _close_tab(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if not isinstance(widget, TerminalTab):
            return
        widget.shutdown()
        self.tabs.removeTab(index)
        widget.deleteLater()
        if self.tabs.count() == 0:
            self.new_terminal()
            return
        self._sync_controls()

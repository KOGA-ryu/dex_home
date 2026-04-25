from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtWidgets

from dex_ui.state import ControlRoomState, DexStateController
from support import sample_project_status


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


class _BackendStub:
    def terminal_settings_sets(self):
        return ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"]

    def project_status(self):
        return sample_project_status()

    def state_show(self):
        return {"activeSessionId": None}

    def session_list(self):
        return []

    def session_show(self, session_id: str | None = None):
        return {
            "id": session_id or "session-builder-backend",
            "mode": "execute",
            "status": "running",
            "objective": "Implement session persistence.",
            "repoRoot": "/Users/kogaryu/dev/dex_home",
            "scope": {
                "scopeFrozen": False,
                "selectedFiles": [".project_os/managers/backend.md"],
                "selectedDocs": [".project_os/managers/backend.md"],
            },
        }


class DexStateControllerTest(unittest.TestCase):
    def setUp(self) -> None:
        _app()
        self.controller = DexStateController(_BackendStub(), refresh_ms=60000)
        self.busy_events: list[bool] = []
        self.states: list[ControlRoomState] = []
        self.finished: list[tuple[str, object]] = []
        self.errors: list[str] = []
        self.controller.busy_changed.connect(self.busy_events.append)
        self.controller.state_changed.connect(self.states.append)
        self.controller.command_finished.connect(lambda label, result: self.finished.append((label, result)))
        self.controller.error_occurred.connect(self.errors.append)

    def tearDown(self) -> None:
        self.controller.shutdown()
        self.controller.deleteLater()
        QtWidgets.QApplication.processEvents()

    def test_refresh_does_not_emit_global_busy_lock(self) -> None:
        self.controller.refresh()
        _wait_for(lambda: len(self.states) == 1)

        self.assertEqual(self.busy_events, [])
        self.assertEqual(self.errors, [])
        self.assertIsNotNone(self.controller.current_state)

    def test_mutating_action_still_emits_busy_transitions(self) -> None:
        self.controller.run_action("packet start", lambda: {"packetId": "packet-ui-manager"}, refresh_after=False)
        _wait_for(lambda: len(self.finished) == 1 and self.busy_events == [True, False])

        self.assertEqual(self.busy_events, [True, False])
        self.assertEqual(self.finished[0][0], "packet start")
        self.assertEqual(self.errors, [])

    def test_controller_reuses_persistent_worker_thread_and_shuts_down_cleanly(self) -> None:
        worker_thread = self.controller._worker_thread
        self.assertTrue(worker_thread.isRunning())
        self.assertIsNone(worker_thread.parent())
        self.assertTrue(self.controller._atexit_registered)

        self.controller.run_action("packet start", lambda: {"packetId": "packet-ui-manager"}, refresh_after=False)
        _wait_for(lambda: len(self.finished) == 1)
        self.assertIs(self.controller._worker_thread, worker_thread)
        self.assertTrue(worker_thread.isRunning())

        self.controller.shutdown()
        self.assertFalse(worker_thread.isRunning())
        self.assertFalse(self.controller._atexit_registered)
        self.assertIsNone(self.controller._atexit_callback)

    def test_about_to_quit_shutdown_uses_forceful_stop_path(self) -> None:
        force_values: list[bool] = []
        original = self.controller._stop_worker_thread

        def _recording_stop(force: bool = False) -> None:
            force_values.append(force)
            original(force=force)

        self.controller._stop_worker_thread = _recording_stop  # type: ignore[method-assign]
        self.controller._shutdown_on_about_to_quit()
        self.assertEqual(force_values, [True])
        self.assertFalse(self.controller._worker_thread.isRunning())

    def test_refresh_loads_bound_packet_session_details(self) -> None:
        class _ReportableBackend(_BackendStub):
            def project_status(self):
                return sample_project_status(include_reportable=True)

            def session_list(self):
                return [{"id": "session-builder-backend", "mode": "execute", "status": "running"}]

        controller = DexStateController(_ReportableBackend(), refresh_ms=60000)
        try:
            loaded: list[ControlRoomState] = []
            controller.state_changed.connect(loaded.append)
            controller.refresh()
            _wait_for(lambda: len(loaded) == 1)

            self.assertIn("session-builder-backend", loaded[0].bound_session_details)
            self.assertEqual(
                loaded[0].bound_session_details["session-builder-backend"]["scope"]["selectedFiles"],
                [".project_os/managers/backend.md"],
            )
        finally:
            controller.shutdown()
            controller.deleteLater()
            QtWidgets.QApplication.processEvents()


if __name__ == "__main__":
    unittest.main()

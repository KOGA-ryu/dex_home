from __future__ import annotations

import atexit
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable
import weakref

from PySide6 import QtCore

from .backend import DexCliBackend
from .hierarchy import HierarchyControlRoomState, build_hierarchy_control_room_state


@dataclass
class ControlRoomState:
    hierarchy: HierarchyControlRoomState | None
    hierarchy_error: str | None
    dex_state: dict[str, Any]
    sessions: list[dict[str, Any]]
    active_session: dict[str, Any] | None
    bound_session_details: dict[str, dict[str, Any]]
    packs: list[dict[str, Any]]
    approvals: list[dict[str, Any]]
    snapshots: list[dict[str, Any]]
    budget: dict[str, Any] | None
    events: list[dict[str, Any]]


class _CommandWorker(QtCore.QObject):
    finished = QtCore.Signal(str, object, bool)
    failed = QtCore.Signal(str, str)

    @QtCore.Slot(str, object, bool)
    def execute(self, label: str, operation: object, refresh_after: bool) -> None:
        try:
            result = operation()
        except Exception as exc:  # pragma: no cover - UI worker path
            self.failed.emit(label, str(exc))
            return
        self.finished.emit(label, result, refresh_after)


class DexStateController(QtCore.QObject):
    state_changed = QtCore.Signal(object)
    busy_changed = QtCore.Signal(bool)
    error_occurred = QtCore.Signal(str)
    command_finished = QtCore.Signal(str, object)
    _dispatch_command = QtCore.Signal(str, object, bool)

    def __init__(self, backend: DexCliBackend, refresh_ms: int = 5000) -> None:
        super().__init__()
        self.backend = backend
        self.current_state: ControlRoomState | None = None
        self._queue: deque[tuple[str, Callable[[], Any], bool]] = deque()
        self._active_label = ""
        self._busy = False
        self._visible_busy = False
        self._shutting_down = False
        self._atexit_registered = False
        self._atexit_callback: Callable[[], None] | None = None

        self._worker_thread = QtCore.QThread()
        self._worker_thread.setObjectName("DexStateControllerWorker")
        self._worker = _CommandWorker()
        self._worker.moveToThread(self._worker_thread)
        self._dispatch_command.connect(self._worker.execute, QtCore.Qt.QueuedConnection)
        self._worker.finished.connect(self._handle_success)
        self._worker.failed.connect(self._handle_failure)
        self._worker_thread.finished.connect(self._worker.deleteLater)
        self._worker_thread.start()
        self._register_atexit_shutdown()

        self._refresh_timer = QtCore.QTimer(self)
        self._refresh_timer.setInterval(refresh_ms)
        self._refresh_timer.timeout.connect(self.refresh)
        self._refresh_timer.start()
        app = QtCore.QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._shutdown_on_about_to_quit)

    @property
    def busy(self) -> bool:
        return self._busy

    @property
    def active_label(self) -> str:
        return self._active_label

    @QtCore.Slot()
    def refresh(self) -> None:
        if self._shutting_down or self._busy or self._queued_label_exists("refresh"):
            return
        self._enqueue("refresh", self._load_state, False)

    def run_action(self, label: str, operation: Callable[[], Any], refresh_after: bool = True) -> None:
        if self._shutting_down:
            return
        self._enqueue(label, operation, refresh_after)

    @QtCore.Slot()
    def shutdown(self) -> None:
        self._shutdown(force=False)

    @QtCore.Slot()
    def _shutdown_on_about_to_quit(self) -> None:
        self._shutdown(force=True)

    def _enqueue(self, label: str, operation: Callable[[], Any], refresh_after: bool) -> None:
        self._queue.append((label, operation, refresh_after))
        self._start_next()

    def _start_next(self) -> None:
        if self._busy or not self._queue:
            return

        label, operation, refresh_after = self._queue.popleft()
        self._busy = True
        self._active_label = label
        self._set_visible_busy(label != "refresh")
        self._dispatch_command.emit(label, operation, refresh_after)

    @QtCore.Slot(str, object, bool)
    def _handle_success(self, label: str, result: Any, refresh_after: bool) -> None:
        if label == "refresh":
            self.current_state = result
            self.state_changed.emit(result)
        else:
            self.command_finished.emit(label, result)
            if refresh_after and not self._shutting_down:
                self._queue.appendleft(("refresh", self._load_state, False))
        self._clear_active_task()

    @QtCore.Slot(str, str)
    def _handle_failure(self, _label: str, message: str) -> None:
        self.error_occurred.emit(message)
        self._clear_active_task()

    def _clear_active_task(self) -> None:
        self._active_label = ""
        self._busy = False
        self._set_visible_busy(False)
        if self._shutting_down:
            self._stop_worker_thread(force=True)
            return
        self._start_next()

    def _set_visible_busy(self, busy: bool) -> None:
        if self._visible_busy == busy:
            return
        self._visible_busy = busy
        self.busy_changed.emit(busy)

    def _queued_label_exists(self, label: str) -> bool:
        return any(candidate_label == label for candidate_label, _, _ in self._queue)

    def _shutdown(self, force: bool) -> None:
        if self._shutting_down:
            if force:
                self._stop_worker_thread(force=True)
            return
        self._shutting_down = True
        self._unregister_atexit_shutdown()
        self._refresh_timer.stop()
        self._queue.clear()
        self._stop_worker_thread(force=force)

    def _stop_worker_thread(self, force: bool = False) -> None:
        if not self._worker_thread.isRunning():
            return
        self._worker_thread.requestInterruption()
        self._worker_thread.quit()
        if self._worker_thread.wait(3000):
            return
        if not force:
            return
        self._worker_thread.terminate()
        self._worker_thread.wait(1000)

    def _register_atexit_shutdown(self) -> None:
        if self._atexit_registered:
            return
        controller_ref = weakref.ref(self)
        self._atexit_callback = lambda: _shutdown_controller_at_exit(controller_ref)
        atexit.register(self._atexit_callback)
        self._atexit_registered = True

    def _unregister_atexit_shutdown(self) -> None:
        if not self._atexit_registered or self._atexit_callback is None:
            return
        try:
            atexit.unregister(self._atexit_callback)
        except Exception:
            pass
        self._atexit_callback = None
        self._atexit_registered = False

    def _load_state(self) -> ControlRoomState:
        hierarchy_state: HierarchyControlRoomState | None = None
        hierarchy_error: str | None = None
        terminal_profiles: list[str] = ["Basic"]
        try:
            terminal_profiles = self.backend.terminal_settings_sets()
        except Exception as exc:
            hierarchy_error = str(exc)

        try:
            project_status = self.backend.project_status()
            hierarchy_state = build_hierarchy_control_room_state(project_status, terminal_profiles)
        except Exception as exc:
            hierarchy_error = str(exc)

        dex_state = self.backend.state_show()
        sessions = self.backend.session_list()
        active_session = None
        bound_session_details: dict[str, dict[str, Any]] = {}
        packs: list[dict[str, Any]] = []
        approvals: list[dict[str, Any]] = []
        snapshots: list[dict[str, Any]] = []
        budget = None
        events: list[dict[str, Any]] = []

        active_session_id = dex_state.get("activeSessionId")
        if active_session_id:
            active_session = self.backend.session_show(active_session_id)
            if isinstance(active_session, dict):
                bound_session_details[str(active_session_id)] = active_session
            packs = self.backend.pack_list(active_session_id)
            approvals = self.backend.approval_list(active_session_id)
            snapshots = self.backend.snapshot_list(active_session_id)
            budget = self.backend.budget_show(active_session_id)
            events = self.backend.events_tail(active_session_id, limit=200)

        if hierarchy_state is not None:
            bound_session_ids = {
                str(candidate["id"])
                for candidate in hierarchy_state.project_status.get("activeSessions", [])
                if isinstance(candidate, dict) and isinstance(candidate.get("id"), str)
            }
            for session_id in sorted(bound_session_ids):
                if session_id in bound_session_details:
                    continue
                try:
                    detail = self.backend.session_show(session_id)
                except Exception:
                    continue
                if isinstance(detail, dict):
                    bound_session_details[session_id] = detail

        return ControlRoomState(
            hierarchy=hierarchy_state,
            hierarchy_error=hierarchy_error,
            dex_state=dex_state,
            sessions=sessions,
            active_session=active_session,
            bound_session_details=bound_session_details,
            packs=packs,
            approvals=approvals,
            snapshots=snapshots,
            budget=budget,
            events=events,
        )


def _shutdown_controller_at_exit(controller_ref: weakref.ReferenceType[DexStateController]) -> None:
    controller = controller_ref()
    if controller is None:
        return
    try:
        controller._shutdown(force=True)
    except RuntimeError:
        return

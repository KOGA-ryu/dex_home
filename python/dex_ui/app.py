from __future__ import annotations

import argparse
import importlib.util
import sys
import weakref
from pathlib import Path

from .backend import DexBackendError, DexCliBackend


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dex Qt control room")
    parser.add_argument("--repo-root", default=str(Path.cwd()), help="Dex repo root")
    parser.add_argument("--node-bin", default=None, help="Node binary to use for the Dex CLI")
    parser.add_argument("--dex-entry", default=None, help="Path to dist/cli/main.js")
    parser.add_argument("--refresh-ms", type=int, default=5000, help="UI refresh interval in milliseconds")
    return parser


def main(argv: list[str] | None = None) -> int:
    if importlib.util.find_spec("PySide6") is None:
        print(
            "PySide6 is not installed. Run 'make ui-setup' or './.venv/bin/pip install -e \".[ui]\"'.",
            file=sys.stderr,
        )
        return 1

    from PySide6 import QtWidgets

    from .main_window import DexMainWindow

    args = build_parser().parse_args(argv)
    app = QtWidgets.QApplication(argv or sys.argv)

    backend = DexCliBackend(
        repo_root=args.repo_root,
        node_bin=args.node_bin,
        dex_entry=args.dex_entry,
    )

    try:
        backend.validate_runtime()
    except DexBackendError as exc:
        QtWidgets.QMessageBox.critical(None, "Dex UI Startup Error", str(exc))
        return 1

    window = DexMainWindow(backend, refresh_ms=args.refresh_ms, terminal_auto_start=True)
    window.show()
    previous_excepthook = sys.excepthook
    window_ref = weakref.ref(window)

    def _qt_ui_excepthook(exc_type, exc, tb) -> None:
        current_window = window_ref()
        if current_window is not None:
            try:
                current_window.close()
                QtWidgets.QApplication.processEvents()
            except Exception:
                pass
        previous_excepthook(exc_type, exc, tb)

    sys.excepthook = _qt_ui_excepthook
    try:
        return app.exec()
    finally:
        sys.excepthook = previous_excepthook
        current_window = window_ref()
        if current_window is not None:
            current_window.close()
            QtWidgets.QApplication.processEvents()


if __name__ == "__main__":
    raise SystemExit(main())

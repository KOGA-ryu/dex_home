from __future__ import annotations

from PySide6 import QtGui, QtWidgets


CONTROL_ROOM_STYLESHEET = """
QMainWindow#DexControlRoom,
QWidget#DexControlRoomRoot,
QWidget {
    background: #15181d;
    color: #d8d6cf;
    selection-background-color: #4a3616;
    selection-color: #f4eee3;
}

QMainWindow#DexControlRoom {
    background: #111318;
}

QTabWidget::pane {
    border: 1px solid #343a45;
    top: -1px;
    background: #171a20;
}

QTabBar::tab {
    background: #20242b;
    color: #8e98a7;
    border: 1px solid #343a45;
    padding: 6px 14px;
    margin-right: 2px;
    min-width: 120px;
}

QTabBar::tab:selected {
    background: #191d24;
    color: #f0c06a;
    border-bottom-color: #191d24;
}

QGroupBox {
    border: 1px solid #343a45;
    margin-top: 12px;
    padding-top: 12px;
    background: #1a1d23;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #f0c06a;
    background: #1a1d23;
}

QLabel#overviewSummary {
    color: #f4eee3;
    font-weight: 600;
    line-height: 1.3em;
}

QLabel#actionReason {
    color: #8e98a7;
}

QPlainTextEdit,
QListWidget,
QTreeWidget,
QTableWidget {
    background: #12151a;
    alternate-background-color: #171b21;
    border: 1px solid #343a45;
    gridline-color: #343a45;
    color: #d8d6cf;
}

QHeaderView::section {
    background: #20242b;
    color: #8e98a7;
    border: 0;
    border-right: 1px solid #343a45;
    border-bottom: 1px solid #343a45;
    padding: 4px 6px;
}

QTreeView::item,
QListView::item,
QTableView::item {
    min-height: 22px;
    padding: 2px 4px;
}

QAbstractItemView {
    outline: 0;
    show-decoration-selected: 1;
}

QPushButton {
    background: #21252d;
    color: #d8d6cf;
    border: 1px solid #343a45;
    border-radius: 0;
    min-height: 28px;
    padding: 4px 10px;
}

QPushButton:hover:!disabled {
    border-color: #f0c06a;
    color: #f4eee3;
}

QPushButton:pressed:!disabled {
    background: #2a3039;
}

QPushButton:disabled {
    background: #191c21;
    color: #606873;
    border-color: #2a2f38;
}

QPushButton[accent="true"] {
    border-color: #f0c06a;
    color: #f0c06a;
    font-weight: 600;
}

QPushButton[accept="true"] {
    border-color: #57c47a;
    color: #57c47a;
    font-weight: 600;
}

QPushButton[reject="true"] {
    border-color: #ef7f7f;
    color: #ef7f7f;
    font-weight: 600;
}

QComboBox,
QSpinBox,
QLineEdit {
    background: #12151a;
    color: #d8d6cf;
    border: 1px solid #343a45;
    min-height: 24px;
    padding: 2px 6px;
    selection-background-color: #4a3616;
}

QComboBox::drop-down {
    border-left: 1px solid #343a45;
    width: 18px;
}

QScrollArea {
    border: 0;
    background: transparent;
}

QSplitter::handle {
    background: #2d333d;
}

QScrollBar:vertical {
    background: #15181d;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #404754;
    min-height: 24px;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: none;
    border: none;
}

QStatusBar {
    background: #171a20;
    border-top: 1px solid #343a45;
    color: #8e98a7;
}

QWidget#commandStrip,
QWidget#composerBar,
QWidget#shellSidebar,
QWidget#executionThreadPanel,
QWidget#embeddedTerminalPanel {
    background: #171a20;
    border: 1px solid #343a45;
}

QWidget#commandStrip,
QWidget#composerBar {
    padding: 6px;
}

QFrame#commandPaletteFrame {
    background: #11151b;
    border: 1px solid #4a515d;
}

QListWidget#commandPaletteList {
    background: #11151b;
    border: 0;
}

QLabel#commandPaletteFooter {
    background: #171a20;
    color: #8e98a7;
    border-top: 1px solid #343a45;
    padding: 6px 8px;
}

QLabel#commandProject,
QLabel#workspaceHeader {
    color: #f4eee3;
    font-weight: 600;
}

QLabel#commandFlow,
QLabel#composerContext,
QLabel#threadSummary,
QLabel#workspaceMeta,
QLabel#inspectorSource,
QLabel#statusGlobal,
QLabel#statusContext {
    color: #8e98a7;
}

QPlainTextEdit#receiptsDock,
QPlainTextEdit#launchResultsDock,
QPlainTextEdit#terminalView {
    background: #101318;
}

QPlainTextEdit#terminalView {
    color: #d8d6cf;
    selection-background-color: #324769;
}

QDockWidget {
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
    color: #8e98a7;
}

QDockWidget::title {
    text-align: left;
    background: #171a20;
    padding: 6px 8px;
    border-bottom: 1px solid #343a45;
}
"""


def apply_control_room_theme(window: QtWidgets.QMainWindow) -> None:
    app = QtWidgets.QApplication.instance()
    if app is None:
        return

    app.setStyle("Fusion")
    font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
    if font.pointSize() <= 0:
        font.setPointSize(11)
    else:
        font.setPointSize(max(font.pointSize(), 11))
    app.setFont(font)
    app.setStyleSheet(CONTROL_ROOM_STYLESHEET)
    window.setObjectName("DexControlRoom")

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QToolBar,
    QStatusBar
)

from PySide6.QtGui import QAction
from PySide6.QtCore import Qt

from src.workspace import Workspace
from src.device_panel import DevicePanel


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("NetLab-Simulator")
        self.resize(1400, 850)
        self.setMinimumSize(1000, 650)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #17212f;
            }

            QMenuBar {
                background-color: #202d3d;
                color: white;
                padding: 5px;
            }

            QMenuBar::item:selected {
                background-color: #344b62;
            }

            QMenu {
                background-color: #263445;
                color: white;
                border: 1px solid #394b60;
            }

            QMenu::item:selected {
                background-color: #167c65;
            }

            QToolBar {
                background-color: #202d3d;
                border: none;
                spacing: 8px;
                padding: 5px;
            }

            QToolButton {
                color: white;
                background-color: #263445;
                padding: 7px 12px;
                border-radius: 4px;
            }

            QToolButton:hover {
                background-color: #344b62;
            }

            QToolButton:checked {
                background-color: #167c65;
            }

            QStatusBar {
                background-color: #202d3d;
                color: white;
            }
        """)

        self.create_workspace()
        self.create_menu()
        self.create_toolbar()
        self.create_status_bar()

    # ---------------------------------
    # Workspace
    # ---------------------------------

    def create_workspace(self):

        central_widget = QWidget()

        main_layout = QHBoxLayout(central_widget)

        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)

        self.device_panel = DevicePanel()
        self.workspace = Workspace()

        self.device_panel.add_device_requested.connect(
            self.workspace.add_device
        )

        main_layout.addWidget(self.device_panel)
        main_layout.addWidget(self.workspace, 1)

        self.setCentralWidget(central_widget)

    # ---------------------------------
    # Menu bar
    # ---------------------------------

    def create_menu(self):

        file_menu = self.menuBar().addMenu("File")
        edit_menu = self.menuBar().addMenu("Edit")

        clear_action = QAction("Clear Workspace", self)

        clear_action.triggered.connect(
            self.workspace.clear_workspace
        )

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)

        delete_action = QAction("Delete Selected", self)

        delete_action.triggered.connect(
            self.workspace.delete_selected
        )

        file_menu.addAction(clear_action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        edit_menu.addAction(delete_action)

    # ---------------------------------
    # Toolbar
    # ---------------------------------

    def create_toolbar(self):

        toolbar = QToolBar("Main Toolbar", self)

        toolbar.setMovable(False)

        self.addToolBar(toolbar)

        self.delete_action = QAction("Delete", self)

        self.delete_action.triggered.connect(
            self.workspace.delete_selected
        )

        self.clear_action = QAction("Clear All", self)

        self.clear_action.triggered.connect(
            self.workspace.clear_workspace
        )

        # Cable tool
        self.cable_action = QAction("Cable", self)

        self.cable_action.setCheckable(True)

        self.cable_action.toggled.connect(
            self.workspace.set_cable_mode
        )

        toolbar.addAction(self.delete_action)
        toolbar.addAction(self.clear_action)

        toolbar.addSeparator()

        toolbar.addAction(self.cable_action)

    # ---------------------------------
    # Status bar
    # ---------------------------------

    def create_status_bar(self):

        status_bar = QStatusBar(self)

        self.setStatusBar(status_bar)

        status_bar.showMessage(
            "NetLab-Simulator | Ready"
        )

        self.workspace.status_message.connect(
            status_bar.showMessage
        )
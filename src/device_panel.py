from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QFrame
)

from PySide6.QtCore import Signal


class DevicePanel(QWidget):

    add_device_requested = Signal(str)

    def __init__(self):
        super().__init__()

        self.setFixedWidth(190)

        layout = QVBoxLayout(self)

        title = QLabel("NETWORK DEVICES")
        title.setStyleSheet("""
            color: #55d6a5;
            font-size: 15px;
            font-weight: bold;
            padding: 10px;
        """)

        layout.addWidget(title)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(separator)

        devices = ["PC", "Switch", "Router"]

        for device in devices:
            button = QPushButton(f"+  {device}")

            button.setMinimumHeight(45)

            button.setStyleSheet("""
                QPushButton {
                    background-color: #263445;
                    color: white;
                    border: 1px solid #394b60;
                    border-radius: 6px;
                    text-align: left;
                    padding-left: 15px;
                    font-size: 14px;
                }

                QPushButton:hover {
                    background-color: #344b62;
                }

                QPushButton:pressed {
                    background-color: #167c65;
                }
            """)

            button.clicked.connect(
                lambda checked=False, name=device:
                self.add_device_requested.emit(name)
            )

            layout.addWidget(button)

        layout.addStretch()
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QTextEdit,
    QLineEdit,
)

from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtCore import Qt

from src.cli.cli_parser import CLIParser
from src.cli.device_config import DeviceConfig


class TerminalInput(QLineEdit):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.history = []
        self.history_index = 0

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Up:
            if self.history:
                self.history_index = max(
                    0, self.history_index - 1
                )
                self.setText(
                    self.history[self.history_index]
                )
            return

        if event.key() == Qt.Key.Key_Down:
            if self.history:
                self.history_index = min(
                    len(self.history),
                    self.history_index + 1
                )

                if self.history_index == len(self.history):
                    self.clear()
                else:
                    self.setText(
                        self.history[self.history_index]
                    )
            return

        super().keyPressEvent(event)


class TerminalWindow(QDialog):
    def __init__(self, device, parent=None):
        super().__init__(parent)

        self.device = device

        if not hasattr(device, "cli_config"):
            device.cli_config = DeviceConfig(
                device.device_type,
                device.name
            )

        self.config = device.cli_config
        self.parser = CLIParser(self.config)

        self.setWindowTitle(
            f"{self.config.hostname} - Console"
        )

        self.resize(750, 500)

        layout = QVBoxLayout(self)

        self.output = QTextEdit()
        self.output.setReadOnly(True)

        self.input = TerminalInput()

        font = QFont("Monospace", 11)
        font.setStyleHint(QFont.StyleHint.TypeWriter)

        self.output.setFont(font)
        self.input.setFont(font)

        self.output.setStyleSheet("""
            QTextEdit {
                background-color: #101820;
                color: #55d6a5;
                border: none;
                padding: 10px;
            }
        """)

        self.input.setStyleSheet("""
            QLineEdit {
                background-color: #202d3d;
                color: white;
                border: 1px solid #394b60;
                padding: 10px;
            }
        """)

        layout.addWidget(self.output)
        layout.addWidget(self.input)

        self.input.returnPressed.connect(
            self.execute_command
        )

        self.output.append(
            f"NetLab-Simulator Console - {self.config.hostname}"
        )

        self.output.append(
            "Type ? for available commands.\n"
        )

        self.show_prompt()
        self.input.setFocus()

    def show_prompt(self):
        self.output.append(
            self.config.get_prompt()
        )

    def execute_command(self):
        command = self.input.text().strip()

        if not command:
            return

        self.input.history.append(command)
        self.input.history_index = len(
            self.input.history
        )

        self.output.append(
            f"{self.config.get_prompt()}{command}"
        )

        result = self.parser.execute(command)

        if result:
            self.output.append(result)

        self.input.clear()

        self.setWindowTitle(
            f"{self.config.hostname} - Console"
        )

        self.show_prompt()
        self.input.setFocus()
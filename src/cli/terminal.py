from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QTextEdit,
    QLineEdit,
)

from PySide6.QtGui import QFont

from src.cli.cli_parser import CLIParser
from src.cli.device_config import DeviceConfig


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

        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter command...")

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

        self.output.append("Type ? for available commands.\n")

        self.show_prompt()

        self.input.setFocus()

    def show_prompt(self):
        self.output.append(self.config.get_prompt())

    def execute_command(self):
        command = self.input.text().strip()

        if not command:
            return

        self.output.append(
            f"{self.config.get_prompt()}{command}"
        )

        result = self.parser.execute(command)

        if result:
            self.output.append(result)

        self.input.clear()
        self.show_prompt()
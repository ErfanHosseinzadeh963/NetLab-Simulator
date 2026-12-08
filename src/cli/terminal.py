from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QTextEdit,
    QLineEdit,
)
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtCore import Qt

from src.cli.device_config import DeviceConfig
from src.cli.cli_parser import CLIParser
from src.network_engine import NetworkEngine


class TerminalInput(QLineEdit):
    def __init__(self, terminal):
        super().__init__()

        self.terminal = terminal
        self.history = []
        self.history_index = 0

        self.setStyleSheet("""
            QLineEdit {
                background-color: #101820;
                color: #55d6a5;
                border: none;
                padding: 8px;
                font-size: 14px;
            }
        """)

    def keyPressEvent(self, event):
        key = event.key()

        if key == Qt.Key.Key_Up:
            if self.history:
                self.history_index = max(
                    0, self.history_index - 1
                )
                self.setText(
                    self.history[self.history_index]
                )
            return

        if key == Qt.Key.Key_Down:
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

        if key == Qt.Key.Key_Tab:
            self.terminal.autocomplete(self)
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
        self.parser.device = device
        self.parser.network_engine = NetworkEngine()

        self.setWindowTitle(
            f"NetLab-Simulator Console - {device.name}"
        )

        self.resize(750, 500)

        self.setStyleSheet("""
            QDialog {
                background-color: #101820;
            }
        """)

        layout = QVBoxLayout(self)

        self.output = QTextEdit()
        self.output.setReadOnly(True)

        self.output.setStyleSheet("""
            QTextEdit {
                background-color: #101820;
                color: #55d6a5;
                border: none;
                padding: 10px;
            }
        """)

        self.output.setFont(
            QFont("Monospace", 11)
        )

        layout.addWidget(self.output)

        self.input = TerminalInput(self)
        self.input.setFont(
            QFont("Monospace", 11)
        )

        layout.addWidget(self.input)

        self.input.returnPressed.connect(
            self.execute_command
        )

        self.output.append(
            f"NetLab-Simulator Console - {self.config.device_type}"
        )

        self.output.append(
            "Type ? for available commands.\n"
        )

        self.show_prompt()
        self.input.setFocus()

    def show_prompt(self):
        self.output.moveCursor(
            QTextCursor.MoveOperation.End
        )

        self.output.insertPlainText(
            self.config.get_prompt() + " "
        )

        self.output.moveCursor(
            QTextCursor.MoveOperation.End
        )

    def execute_command(self):
        command = self.input.text().strip()

        if not command:
            return

        self.input.history.append(command)
        self.input.history_index = len(
            self.input.history
        )

        self.output.moveCursor(
            QTextCursor.MoveOperation.End
        )

        self.output.insertPlainText(command + "\n")

        result = self.parser.execute(command)

        if result:
            self.output.insertPlainText(result)

            # جدا کردن خروجی از Prompt بعدی
            if not result.endswith("\n"):
                self.output.insertPlainText("\n")

        self.setWindowTitle(
            f"NetLab-Simulator Console - {self.config.hostname}"
        )

        self.input.clear()
        self.show_prompt()

    def autocomplete(self, input_field):
        text = input_field.text()
        cursor_position = input_field.cursorPosition()

        before_cursor = text[:cursor_position]
        parts = before_cursor.split()

        if not parts:
            return

        commands = [
            "enable",
            "disable",
            "configure",
            "interface",
            "hostname",
            "show",
            "exit",
            "end",
            "write",
            "ip",
            "no",
            "shutdown",
            "description",
        ]

        if len(parts) == 1:
            matches = [
                command for command in commands
                if command.startswith(parts[0].lower())
            ]

            if len(matches) == 1:
                replacement = matches[0]
                input_field.setText(replacement + " ")
                input_field.setCursorPosition(
                    len(input_field.text())
                )
            return

        if parts[0].lower() in ("int", "interface"):
            if len(parts) == 2:
                interfaces = [
                    "GigabitEthernet",
                    "FastEthernet",
                    "Ethernet",
                    "Vlan",
                ]

                matches = [
                    interface for interface in interfaces
                    if interface.lower().startswith(
                        parts[1].lower()
                    )
                ]

                if len(matches) == 1:
                    prefix = parts[0] + " "
                    input_field.setText(
                        prefix + matches[0] + " "
                    )

                    input_field.setCursorPosition(
                        len(input_field.text())
                    )

                elif len(matches) > 1:
                    self.terminal.output.append(
                        "\n" + "    ".join(matches)
                    )

                return
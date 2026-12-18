import ipaddress

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QDialog,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
)

from src.cli.cli_parser import CLIParser
from src.cli.device_config import DeviceConfig
from src.network_engine import NetworkEngine
from src.security.passwords import verify_password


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

        self.network_engine = NetworkEngine()
        self.parser.network_engine = self.network_engine

        self.telnet_sessions = []
        self.telnet_auth = None
        self.ssh_auth = None
        self.console_auth = None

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

        console = getattr(self.config, "console", {})

        if console.get("login"):
            if console.get("login_local"):
                self.console_auth = {
                    "mode": "local",
                    "username": None,
                    "attempts": 0,
                }
                self.input.setEchoMode(QLineEdit.EchoMode.Normal)
                self.output.insertPlainText("Username: ")
            else:
                self.console_auth = {
                    "mode": "password",
                    "password": console.get("password"),
                    "attempts": 0,
                }
                self.input.setEchoMode(QLineEdit.EchoMode.Password)
                self.output.insertPlainText("Password: ")
        else:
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

        self.input.clear()
        self.output.moveCursor(QTextCursor.MoveOperation.End)

        # SSH USERNAME/PASSWORD AUTHENTICATION
        if self.ssh_auth is not None:
            self._handle_ssh_auth(command)
            return

        # LOCAL CONSOLE PASSWORD AUTHENTICATION
        if self.console_auth is not None:
            self._handle_console_auth(command)
            return

        # ENABLE PASSWORD AUTHENTICATION
        if self.config.mode == "password":
            result = self.parser.execute(command)
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)

            if result:
                self.output.insertPlainText(result + "\n")

            self.show_prompt()
            return

        self.input.history.append(command)
        self.input.history_index = len(self.input.history)

        # TELNET PASSWORD AUTHENTICATION
        if self.telnet_auth is not None:
            self._handle_telnet_auth(command)
            return

        # RETURN FROM REMOTE DEVICE
        if (
            self.telnet_sessions
            and self.config.mode == "user"
            and command.lower() == "exit"
        ):
            self.output.insertPlainText("exit\n")
            self._return_telnet()
            self.show_prompt()
            return

        self.output.insertPlainText(command + "\n")

        result = self.parser.execute(command)

        if self.config.mode == "password":
            self.input.setEchoMode(QLineEdit.EchoMode.Password)
        else:
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)

        if result:
            self.output.insertPlainText(result)
            if not result.endswith("\n"):
                self.output.insertPlainText("\n")

        # START SSH CONNECTION
        if self.parser.ssh_request:
            request = self.parser.ssh_request
            self.parser.ssh_request = None
            self._start_ssh(request["address"], request.get("username"))
            return

        # START TELNET CONNECTION
        if self.parser.telnet_request:
            destination = self.parser.telnet_request
            self.parser.telnet_request = None
            self._start_telnet(destination)
            return

        self.setWindowTitle(
            f"NetLab-Simulator Console - {self.config.hostname}"
        )

        if self.config.mode != "password":
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)

        self.show_prompt()

    def _handle_console_auth(self, value):
        auth = self.console_auth

        if auth["mode"] == "local":
            if auth["username"] is None:
                if value not in self.config.local_users:
                    auth["attempts"] += 1
                    self.output.insertPlainText("\\n% Invalid username.\\n")

                    if auth["attempts"] >= 3:
                        self.output.insertPlainText(
                            "Too many failed attempts. Console closed.\\n"
                        )
                        self.reject()
                        return

                    self.output.insertPlainText("Username: ")
                    return

                auth["username"] = value
                self.input.setEchoMode(QLineEdit.EchoMode.Password)
                self.output.insertPlainText("\\nPassword: ")
                return

            stored_hash = self.config.local_users.get(auth["username"])

            if stored_hash and verify_password(value, stored_hash):
                self.console_auth = None
                self.input.setEchoMode(QLineEdit.EchoMode.Normal)
                self.output.insertPlainText("\\n")
                self.show_prompt()
                return

        else:
            if auth["password"] and verify_password(value, auth["password"]):
                self.console_auth = None
                self.input.setEchoMode(QLineEdit.EchoMode.Normal)
                self.output.insertPlainText("\\n")
                self.show_prompt()
                return

        auth["attempts"] += 1
        self.output.insertPlainText("\\n% Access denied.\\n")

        if auth["attempts"] >= 3:
            self.output.insertPlainText(
                "Too many failed attempts. Console closed.\\n"
            )
            self.reject()
            return

        if auth["mode"] == "local":
            auth["username"] = None
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.output.insertPlainText("Username: ")
        else:
            self.output.insertPlainText("Password: ")

    def _start_ssh(self, destination_ip, username=None):
        try:
            destination = ipaddress.IPv4Address(destination_ip)
            # Reuse the simulator's existing topology reachability and device lookup.
            self.network_engine.ping(self.device, str(destination), count=1)
            target = self.network_engine._find_device(self.device, destination)
            if target is None:
                raise ValueError("Destination device was not found.")

            if not hasattr(target, "cli_config"):
                target.cli_config = DeviceConfig(target.device_type, target.name)

            target_config = target.cli_config
            vty = target_config.vty
            if vty.get("transport_input") not in ("ssh", "all"):
                raise ValueError("SSH is not allowed on destination VTY.")
            if not target_config.ssh_enabled or not target_config.ssh_rsa_bits:
                raise ValueError("SSH server is not enabled on destination.")
            if not vty.get("login_local") or not target_config.local_users:
                raise ValueError("Configure VTY login local and a local username.")

            self.output.insertPlainText(
                f"Opening simulated SSH connection to {destination} ...\n"
                "NOTICE: Educational simulation only; traffic is NOT encrypted.\n"
            )
            self.telnet_sessions.append((self.device, self.config, self.parser))
            self.device = target
            self.config = target_config
            self.config.mode = "user"
            self.parser = CLIParser(self.config)
            self.parser.device = target
            self.parser.network_engine = self.network_engine
            self.setWindowTitle(f"NetLab-Simulator SSH - {target.name}")

            self.ssh_auth = {
                "username": username,
                "attempts": 0,
                "awaiting_username": not bool(username),
            }
            self.input.setEchoMode(
                QLineEdit.EchoMode.Normal if not username
                else QLineEdit.EchoMode.Password
            )
            self.output.insertPlainText(
                "Username: " if not username else f"Password for {username}: "
            )
        except (ValueError, AttributeError) as error:
            self.output.insertPlainText(f"% SSH connection failed: {error}\n")
            self.show_prompt()

    def _handle_ssh_auth(self, value):
        auth = self.ssh_auth
        if auth["awaiting_username"]:
            if value not in self.config.local_users:
                auth["attempts"] += 1
                self.output.insertPlainText("\n% Authentication failed.\nUsername: ")
                if auth["attempts"] >= 3:
                    self.ssh_auth = None
                    self._return_telnet()
                    self.show_prompt()
                return
            auth["username"] = value
            auth["awaiting_username"] = False
            self.input.setEchoMode(QLineEdit.EchoMode.Password)
            self.output.insertPlainText("\nPassword: ")
            return

        stored_hash = self.config.local_users.get(auth["username"])
        if stored_hash and verify_password(value, stored_hash):
            self.ssh_auth = None
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.output.insertPlainText("\nAuthenticated.\n")
            self.show_prompt()
            return

        auth["attempts"] += 1
        self.output.insertPlainText("\n% Authentication failed.\n")
        if auth["attempts"] >= 3:
            self.output.insertPlainText("Connection closed by remote host.\n")
            self.ssh_auth = None
            self._return_telnet()
            self.show_prompt()
        else:
            self.output.insertPlainText("Password: ")

    def _start_telnet(self, destination_ip):
        try:
            destination = ipaddress.IPv4Address(destination_ip)

            # Check actual simulated network reachability.
            self.network_engine.ping(
                self.device,
                str(destination),
                count=1
            )

            target = self.network_engine._find_device(
                self.device,
                destination
            )

            if target is None:
                raise ValueError("Destination device was not found.")

            if not hasattr(target, "cli_config"):
                target.cli_config = DeviceConfig(
                    target.device_type,
                    target.name
                )

            target_config = target.cli_config
            vty = target_config.vty

            if vty.get("transport_input") != "telnet":
                raise ValueError("Telnet is not allowed on destination VTY.")

            if (
                vty.get("login")
                and not vty.get("secret_hash")
                and not vty.get("password")
            ):
                raise ValueError("VTY login is enabled but no password is configured.")

            self.output.insertPlainText(
                f"Trying {destination} ... Open\n"
            )

            self.telnet_sessions.append(
                (self.device, self.config, self.parser)
            )

            self.device = target
            self.config = target_config
            self.config.mode = "user"

            self.parser = CLIParser(self.config)
            self.parser.device = target
            self.parser.network_engine = self.network_engine

            self.setWindowTitle(
                f"NetLab-Simulator Telnet - {target.name}"
            )

            if vty.get("login"):
                self.telnet_auth = {
                    "secret_hash": vty.get("secret_hash"),
                    "password": vty.get("password"),
                    "attempts": 0,
                }

                self.input.setEchoMode(QLineEdit.EchoMode.Password)
                self.output.insertPlainText("Password: ")
            else:
                self.input.setEchoMode(QLineEdit.EchoMode.Normal)
                self.show_prompt()

        except (ValueError, AttributeError) as error:
            self.output.insertPlainText(
                f"% Telnet connection failed: {error}\n"
            )
            self.show_prompt()

    def _handle_telnet_auth(self, password):
        auth = self.telnet_auth

        if auth["secret_hash"]:
            accepted = verify_password(password, auth["secret_hash"])
        else:
            accepted = verify_password(password, auth["password"])

        if accepted:
            self.telnet_auth = None
            self.input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.output.insertPlainText("\n")
            self.output.insertPlainText(
                f"Connected to {self.device.name}.\n"
            )
            self.show_prompt()
            return

        auth["attempts"] += 1
        self.output.insertPlainText("\n% Access denied\n")

        if auth["attempts"] >= 3:
            self.output.insertPlainText(
                "Connection closed by remote host.\n"
            )
            self.telnet_auth = None
            self._return_telnet()
            self.show_prompt()
            return

        self.output.insertPlainText("Password: ")

    def _return_telnet(self):
        if not self.telnet_sessions:
            return

        self.device, self.config, self.parser = (
            self.telnet_sessions.pop()
        )

        self.input.setEchoMode(QLineEdit.EchoMode.Normal)

        self.setWindowTitle(
            f"NetLab-Simulator Console - {self.config.hostname}"
        )

        self.output.insertPlainText(
            f"Returned to {self.device.name}.\n"
        )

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

        if parts[0].lower() in ("int", "interface") and len(parts) == 2:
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
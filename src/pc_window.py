import ipaddress

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.network_engine import NetworkEngine


class PCWindow(QDialog):
    def __init__(self, device, parent=None):
        super().__init__(parent)

        self.device = device
        self.setWindowTitle(f"{device.name} - PC")
        self.setMinimumSize(700, 500)

        if not hasattr(device, "network_config"):
            device.network_config = {
                "mode": "Static",
                "ip_address": "",
                "subnet_mask": "",
                "gateway": "",
                "dns": "",
            }

        self.config = device.network_config
        self.network_engine = NetworkEngine()

        self.create_ui()

    # --------------------------------------------------
    # Main interface
    # --------------------------------------------------

    def create_ui(self):
        main_layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.create_desktop_tab()
        self.create_config_tab()
        self.create_physical_tab()

    # --------------------------------------------------
    # Desktop tab
    # --------------------------------------------------

    def create_desktop_tab(self):
        desktop = QWidget()
        layout = QVBoxLayout(desktop)

        title = QLabel(f"{self.device.name} - Desktop")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 22px; font-weight: bold; padding: 15px;"
        )

        layout.addWidget(title)

        buttons_layout = QHBoxLayout()

        self.ip_config_button = QPushButton("IP Configuration")
        self.command_prompt_button = QPushButton("Command Prompt")

        self.ip_config_button.clicked.connect(
            lambda: self.tabs.setCurrentWidget(self.config_tab)
        )

        self.command_prompt_button.clicked.connect(
            self.open_command_prompt
        )

        buttons_layout.addWidget(self.ip_config_button)
        buttons_layout.addWidget(self.command_prompt_button)

        layout.addLayout(buttons_layout)
        layout.addStretch()

        self.tabs.addTab(desktop, "Desktop")

    # --------------------------------------------------
    # IP Configuration tab
    # --------------------------------------------------

    def create_config_tab(self):
        self.config_tab = QWidget()
        layout = QVBoxLayout(self.config_tab)

        title = QLabel("IP Configuration")
        title.setStyleSheet(
            "font-size: 20px; font-weight: bold; padding: 10px;"
        )

        layout.addWidget(title)

        form = QFormLayout()

        self.mode_input = QComboBox()
        self.mode_input.addItems(["Static", "DHCP"])

        self.ip_input = QLineEdit()
        self.mask_input = QLineEdit()
        self.gateway_input = QLineEdit()
        self.dns_input = QLineEdit()

        self.ip_input.setPlaceholderText("192.168.1.10")
        self.mask_input.setPlaceholderText("255.255.255.0")
        self.gateway_input.setPlaceholderText("192.168.1.1")
        self.dns_input.setPlaceholderText("8.8.8.8")

        form.addRow("IP Configuration:", self.mode_input)
        form.addRow("IPv4 Address:", self.ip_input)
        form.addRow("Subnet Mask:", self.mask_input)
        form.addRow("Default Gateway:", self.gateway_input)
        form.addRow("DNS Server:", self.dns_input)

        layout.addLayout(form)

        self.apply_button = QPushButton("Apply")
        self.apply_button.clicked.connect(self.apply_configuration)

        layout.addWidget(self.apply_button)
        layout.addStretch()

        self.load_configuration()

        self.tabs.addTab(self.config_tab, "Config")

    def load_configuration(self):
        self.mode_input.setCurrentText(
            self.config.get("mode", "Static")
        )

        self.ip_input.setText(
            self.config.get("ip_address", "")
        )

        self.mask_input.setText(
            self.config.get("subnet_mask", "")
        )

        self.gateway_input.setText(
            self.config.get("gateway", "")
        )

        self.dns_input.setText(
            self.config.get("dns", "")
        )

    def apply_configuration(self):
        mode = self.mode_input.currentText()

        if mode == "DHCP":
            QMessageBox.information(
                self,
                "DHCP",
                "DHCP is not implemented yet. Please select Static."
            )
            return

        ip = self.ip_input.text().strip()
        mask = self.mask_input.text().strip()
        gateway = self.gateway_input.text().strip()
        dns = self.dns_input.text().strip()

        try:
            ipaddress.IPv4Address(ip)
            ipaddress.IPv4Network(f"0.0.0.0/{mask}")

            if gateway:
                ipaddress.IPv4Address(gateway)

            if dns:
                ipaddress.IPv4Address(dns)

        except ipaddress.AddressValueError:
            QMessageBox.warning(
                self,
                "Invalid Configuration",
                "Please enter valid IPv4 addresses."
            )
            return

        except ipaddress.NetmaskValueError:
            QMessageBox.warning(
                self,
                "Invalid Subnet Mask",
                "Please enter a valid subnet mask."
            )
            return

        self.config.update({
            "mode": mode,
            "ip_address": ip,
            "subnet_mask": mask,
            "gateway": gateway,
            "dns": dns,
        })

        self.device.ip_address = ip
        self.device.subnet_mask = mask
        self.device.default_gateway = gateway
        self.device.dns_server = dns

        self.device.update()

        QMessageBox.information(
            self,
            "Success",
            "Network configuration saved successfully."
        )

    # --------------------------------------------------
    # Command Prompt
    # --------------------------------------------------

    def open_command_prompt(self):
        self.command_window = QDialog(self)
        self.command_window.setWindowTitle(
            f"{self.device.name} - Command Prompt"
        )
        self.command_window.resize(650, 400)

        layout = QVBoxLayout(self.command_window)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet("""
            QTextEdit {
                background-color: #101820;
                color: #55d6a5;
                font-family: monospace;
                font-size: 13px;
                padding: 8px;
            }
        """)

        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText(
            "Enter command..."
        )

        self.command_input.returnPressed.connect(
            self.run_command
        )

        layout.addWidget(self.output)
        layout.addWidget(self.command_input)

        self.output.append(
            f"{self.device.name} Command Prompt"
        )
        self.output.append(
            "Type help to see available commands.\n"
        )

        self.command_window.show()
        self.command_input.setFocus()

    def run_command(self):
        command = self.command_input.text().strip()

        if not command:
            return

        self.output.append(
            f"C:\\> {command}"
        )

        self.command_input.clear()

        result = self.execute_command(command)

        if result:
            self.output.append(result)

    def execute_command(self, command):
        parts = command.strip().split()

        if not parts:
            return ""

        cmd = parts[0].lower()

        # IP Configuration
        if cmd == "ipconfig":
            return (
                f"\nEthernet Adapter:\n"
                f"   IPv4 Address: {self.config.get('ip_address') or 'Not configured'}\n"
                f"   Subnet Mask: {self.config.get('subnet_mask') or 'Not configured'}\n"
                f"   Default Gateway: {self.config.get('gateway') or 'Not configured'}\n"
                f"   DNS Server: {self.config.get('dns') or 'Not configured'}\n"
            )

        # Help
        if cmd == "help":
            return (
                "\nAvailable commands:\n"
                "  ipconfig          Show network configuration\n"
                "  ping <IP>         Test network connectivity\n"
                "  cls               Clear screen\n"
                "  clear             Clear screen\n"
                "  help              Show available commands\n"
            )

        # Clear
        if cmd in ("clear", "cls"):
            self.output.clear()
            return ""

        # Ping
        if cmd == "ping":
            if len(parts) != 2:
                return "Usage: ping <IP address>"

            destination_ip = parts[1]

            try:
                ipaddress.IPv4Address(destination_ip)
            except ipaddress.AddressValueError:
                return f"Invalid IP address: {destination_ip}"

            source_ip = self.config.get("ip_address", "")
            subnet_mask = self.config.get("subnet_mask", "")

            if not source_ip or not subnet_mask:
                return (
                    "Ping failed: Configure the PC IP address "
                    "and subnet mask first."
                )

            try:
                result = self.network_engine.ping(
                    self.device,
                    destination_ip,
                    count=4
                )
            except ValueError as error:
                return f"Ping error: {error}"

            return self.format_ping_result(result, destination_ip)

        return (
            f"'{command}' is not recognized as an internal "
            "or external command."
        )

    # --------------------------------------------------
    # Ping output
    # --------------------------------------------------

    def format_ping_result(self, result, destination_ip):
        if not isinstance(result, dict):
            return "Ping failed: Invalid network engine response."

        lines = [
            f"\nPinging {destination_ip} with 32 bytes of data:\n"
        ]

        results = result.get("results", [])

        if not results:
            return (
                f"Ping request to {destination_ip} failed. "
                "Destination unreachable."
            )

        successful = 0
        total_time = 0

        for item in results:
            sequence = item.get("sequence", 0)

            if item.get("success"):
                successful += 1
                elapsed = item.get("time_ms", 1)

                total_time += elapsed

                lines.append(
                    f"Reply from {destination_ip}: "
                    f"bytes=32 time={elapsed}ms "
                    f"TTL=64"
                )
            else:
                lines.append(
                    f"Request timed out. (sequence {sequence})"
                )

        lost = len(results) - successful
        loss_percent = int((lost / len(results)) * 100)

        lines.append("\nPing statistics:")
        lines.append(
            f"    Packets: Sent = {len(results)}, "
            f"Received = {successful}, "
            f"Lost = {lost} ({loss_percent}% loss)"
        )

        if successful:
            average = total_time / successful

            lines.append(
                f"    Approximate round trip time: "
                f"Average = {average:.2f}ms"
            )

        return "\n".join(lines)

    # --------------------------------------------------
    # Physical tab
    # --------------------------------------------------

    def create_physical_tab(self):
        physical = QWidget()
        layout = QVBoxLayout(physical)

        title = QLabel("Physical Device")
        title.setStyleSheet(
            "font-size: 20px; font-weight: bold; padding: 10px;"
        )

        description = QLabel(
            f"Device Name: {self.device.name}\n"
            f"Device Type: {self.device.device_type}\n\n"
            "Physical device management will be implemented "
            "in a future version."
        )

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addStretch()

        self.tabs.addTab(physical, "Physical")
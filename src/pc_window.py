import ipaddress

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QFormLayout,
    QTextEdit,
    QFrame,
    QMessageBox,
)
from PySide6.QtCore import Qt


class PCWindow(QDialog):

    def __init__(self, device, parent=None):
        super().__init__(parent)

        self.device = device

        if not hasattr(device, "network_config"):
            device.network_config = {
                "mode": "Static",
                "ip_address": "",
                "subnet_mask": "",
                "gateway": "",
                "dns": "",
            }

        self.config = device.network_config

        self.setWindowTitle(f"{device.name} - Desktop")
        self.resize(850, 550)
        self.setMinimumSize(700, 450)

        self.setStyleSheet("""
            QDialog {
                background-color: #17212f;
                color: white;
            }

            QTabWidget::pane {
                border: 1px solid #394b60;
            }

            QTabBar::tab {
                background: #263445;
                color: white;
                padding: 10px 20px;
            }

            QTabBar::tab:selected {
                background: #167c65;
            }

            QLabel {
                color: white;
            }

            QLineEdit, QComboBox {
                background-color: #263445;
                color: white;
                border: 1px solid #50647a;
                padding: 8px;
                border-radius: 4px;
            }

            QPushButton {
                background-color: #263445;
                color: white;
                padding: 10px;
                border: 1px solid #50647a;
                border-radius: 5px;
            }

            QPushButton:hover {
                background-color: #167c65;
            }

            QTextEdit {
                background-color: #101820;
                color: #55d6a5;
                border: 1px solid #394b60;
            }
        """)

        self.create_interface()

    def create_interface(self):

        layout = QVBoxLayout(self)

        title = QLabel(
            f"PC Desktop - {self.device.name}"
        )

        title.setStyleSheet("""
            font-size: 20px;
            font-weight: bold;
            padding: 12px;
        """)

        layout.addWidget(title)

        self.tabs = QTabWidget()

        self.create_desktop_tab()
        self.create_ip_tab()
        self.create_command_tab()

        layout.addWidget(self.tabs)

    def create_desktop_tab(self):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addWidget(
            QLabel("Desktop Applications")
        )

        ip_button = QPushButton(
            "🌐  IP Configuration"
        )

        ip_button.setMinimumSize(200, 80)

        ip_button.clicked.connect(
            lambda: self.tabs.setCurrentIndex(1)
        )

        command_button = QPushButton(
            "⌨  Command Prompt"
        )

        command_button.setMinimumSize(200, 80)

        command_button.clicked.connect(
            lambda: self.tabs.setCurrentIndex(2)
        )

        layout.addWidget(ip_button)
        layout.addWidget(command_button)

        layout.addStretch()

        self.tabs.addTab(page, "Desktop")

    def create_ip_tab(self):

        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel("IP Configuration")

        title.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
        """)

        layout.addWidget(title)

        form = QFormLayout()

        self.mode_combo = QComboBox()

        self.mode_combo.addItems([
            "Static",
            "DHCP",
        ])

        self.mode_combo.setCurrentText(
            self.config.get("mode", "Static")
        )

        self.ip_input = QLineEdit(
            self.config.get("ip_address", "")
        )

        self.mask_input = QLineEdit(
            self.config.get("subnet_mask", "")
        )

        self.gateway_input = QLineEdit(
            self.config.get("gateway", "")
        )

        self.dns_input = QLineEdit(
            self.config.get("dns", "")
        )

        form.addRow("IP Configuration:", self.mode_combo)
        form.addRow("IP Address:", self.ip_input)
        form.addRow("Subnet Mask:", self.mask_input)
        form.addRow("Default Gateway:", self.gateway_input)
        form.addRow("DNS Server:", self.dns_input)

        layout.addLayout(form)

        self.ip_status = QLabel("")

        layout.addWidget(self.ip_status)

        apply_button = QPushButton("Apply")

        apply_button.clicked.connect(
            self.apply_configuration
        )

        layout.addWidget(apply_button)

        back_button = QPushButton("Back to Desktop")

        back_button.clicked.connect(
            lambda: self.tabs.setCurrentIndex(0)
        )

        layout.addWidget(back_button)

        layout.addStretch()

        self.mode_combo.currentTextChanged.connect(
            self.update_mode
        )

        self.tabs.addTab(page, "IP Configuration")

        self.update_mode()

    def update_mode(self):

        is_static = (
            self.mode_combo.currentText() == "Static"
        )

        for field in [
            self.ip_input,
            self.mask_input,
            self.gateway_input,
            self.dns_input,
        ]:
            field.setEnabled(is_static)

        if not is_static:
            self.ip_status.setText(
                "DHCP service is not implemented yet."
            )
        else:
            self.ip_status.setText(
                "Enter the static network configuration."
            )

    def apply_configuration(self):

        mode = self.mode_combo.currentText()

        if mode == "DHCP":
            QMessageBox.information(
                self,
                "DHCP",
                "DHCP is not implemented yet. "
                "Please select Static."
            )
            return

        ip = self.ip_input.text().strip()
        mask = self.mask_input.text().strip()
        gateway = self.gateway_input.text().strip()
        dns = self.dns_input.text().strip()

        try:
            ipaddress.IPv4Address(ip)
            ipaddress.IPv4Network(
                f"0.0.0.0/{mask}"
            )

            if gateway:
                ipaddress.IPv4Address(gateway)

            if dns:
                ipaddress.IPv4Address(dns)

        except ValueError:
            QMessageBox.warning(
                self,
                "Invalid Configuration",
                "Please enter valid IPv4 addresses "
                "and subnet mask."
            )
            return

        self.config.update({
            "mode": "Static",
            "ip_address": ip,
            "subnet_mask": mask,
            "gateway": gateway,
            "dns": dns,
        })

        # Keep network settings accessible to the device.
        self.device.ip_address = ip
        self.device.subnet_mask = mask
        self.device.default_gateway = gateway
        self.device.dns_server = dns

        self.device.update()

        self.ip_status.setText(
            "Configuration applied successfully."
        )

        QMessageBox.information(
            self,
            "Success",
            f"IP configuration applied to {self.device.name}."
        )

    def create_command_tab(self):

        page = QWidget()
        layout = QVBoxLayout(page)

        self.output = QTextEdit()
        self.output.setReadOnly(True)

        self.output.append(
            f"NetLab-Simulator Command Prompt\n"
            f"{self.device.name}\n"
        )

        self.command_input = QLineEdit()

        self.command_input.setPlaceholderText(
            "Enter command..."
        )

        self.command_input.returnPressed.connect(
            self.execute_command
        )

        layout.addWidget(self.output)
        layout.addWidget(self.command_input)

        self.tabs.addTab(page, "Command Prompt")

    def execute_command(self):

        command = self.command_input.text().strip()
        self.command_input.clear()

        if not command:
            return

        self.output.append(f"> {command}")

        command = command.lower()

        if command == "ipconfig":

            self.output.append(
                f"IPv4 Address: "
                f"{self.config.get('ip_address', '')}\n"
                f"Subnet Mask: "
                f"{self.config.get('subnet_mask', '')}\n"
                f"Default Gateway: "
                f"{self.config.get('gateway', '')}\n"
                f"DNS Server: "
                f"{self.config.get('dns', '')}"
            )

        elif command in ("help", "?"):

            self.output.append(
                "Available commands:\n"
                "ipconfig\n"
                "help\n"
                "clear\n"
                "ping <IP>"
            )

        elif command in ("clear", "cls"):

            self.output.clear()

        elif command.startswith("ping "):

            self.output.append(
                "ICMP simulation is not connected yet."
            )

        else:

            self.output.append(
                "Unknown command."
            )

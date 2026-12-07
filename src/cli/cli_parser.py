import ipaddress


class CLIParser:
    def __init__(self, config):
        self.config = config

    def execute(self, command):
        command = command.strip()

        if not command:
            return ""

        parts = command.split()
        cmd = parts[0].lower()

        if self.config.mode == "user":
            return self.execute_user(command, parts)

        if self.config.mode == "privileged":
            return self.execute_privileged(command, parts)

        if self.config.mode == "config":
            return self.execute_config(command, parts)

        if self.config.mode == "interface":
            return self.execute_interface(command, parts)

        return "% Invalid command"

    def execute_user(self, command, parts):
        cmd = parts[0].lower()

        if cmd in ("enable", "en"):
            self.config.mode = "privileged"
            return ""

        if command in ("?", "help"):
            return self.show_help()

        if command == "show version":
            return self.show_version()

        if cmd == "exit":
            return "Goodbye"

        return "% Invalid input detected"

    def execute_privileged(self, command, parts):
        cmd = parts[0].lower()

        if cmd in ("disable", "dis"):
            self.config.mode = "user"
            return ""

        if cmd in ("configure", "conf", "con"):
            if len(parts) >= 2 and parts[1].lower() in (
                "terminal", "t"
            ):
                self.config.mode = "config"
                return (
                    "Enter configuration commands, "
                    "one per line. End with CNTL/Z."
                )

        if command in ("?", "help"):
            return self.show_help()

        if command == "show version":
            return self.show_version()

        if command in (
            "show ip interface brief",
            "sh ip int br"
        ):
            return self.show_ip_interface_brief()

        if command in (
            "show running-config",
            "show run",
            "sh run"
        ):
            return self.show_running_config()

        if cmd == "write":
            if len(parts) > 1 and parts[1].lower() in (
                "memory", "mem"
            ):
                return "Building configuration...\n[OK]"

        if cmd == "exit":
            self.config.mode = "user"
            return ""

        if cmd == "end":
            return ""

        return "% Invalid input detected"

    def execute_config(self, command, parts):
        cmd = parts[0].lower()

        if cmd == "hostname":
            if len(parts) < 2:
                return "% Incomplete command"

            self.config.hostname = parts[1]
            return ""

        if cmd == "enable":
            if len(parts) >= 3 and parts[1].lower() == "secret":
                self.config.enable_secret = " ".join(parts[2:])
                return ""

            return "% Incomplete command"

        if cmd in ("interface", "int"):
            if len(parts) < 2:
                return "% Incomplete command"

            interface_name = self.resolve_interface(parts[1:])

            if interface_name is None:
                return "% Invalid interface"

            self.config.current_interface = interface_name
            self.config.mode = "interface"
            return ""

        if cmd == "end":
            self.config.mode = "privileged"
            self.config.current_interface = None
            return ""

        if cmd == "exit":
            self.config.mode = "privileged"
            self.config.current_interface = None
            return ""

        if command in ("?", "help"):
            return self.show_config_help()

        return "% Invalid input detected"

    def execute_interface(self, command, parts):
        cmd = parts[0].lower()

        interface = self.config.interfaces.get(
            self.config.current_interface
        )

        if interface is None:
            return "% Interface not found"

        # IP ADDRESS
        if cmd == "ip":
            if len(parts) >= 2 and parts[1].lower() in (
                "address", "add"
            ):
                if len(parts) != 4:
                    return "% Incomplete command"

                ip = parts[2]
                mask = parts[3]

                try:
                    ipaddress.IPv4Address(ip)
                    network = ipaddress.IPv4Network(
                        f"0.0.0.0/{mask}"
                    )
                except ValueError:
                    return "% Invalid IP address or subnet mask"

                interface["ip_address"] = ip
                interface["subnet_mask"] = mask

                return ""

            return "% Invalid input detected"

        # NO COMMANDS
        if cmd == "no":
            if len(parts) >= 2:
                option = parts[1].lower()

                if option == "shutdown":
                    interface["enabled"] = True
                    return ""

                if option == "ip" and len(parts) >= 3:
                    if parts[2].lower() in ("address", "add"):
                        interface["ip_address"] = None
                        interface["subnet_mask"] = None
                        return ""

            return "% Invalid input detected"

        # SHUTDOWN
        if cmd == "shutdown":
            interface["enabled"] = False
            return ""

        # DESCRIPTION
        if cmd == "description":
            interface["description"] = " ".join(parts[1:])
            return ""

        # EXIT
        if cmd == "exit":
            self.config.mode = "config"
            self.config.current_interface = None
            return ""

        # END
        if cmd == "end":
            self.config.mode = "privileged"
            self.config.current_interface = None
            return ""

        if command in ("?", "help"):
            return self.show_interface_help()

        return "% Invalid input detected"

    def resolve_interface(self, parts):
        name = "".join(parts).lower()

        aliases = [
            ("gigabitethernet", "GigabitEthernet"),
            ("gig", "GigabitEthernet"),
            ("gi", "GigabitEthernet"),
            ("fastethernet", "FastEthernet"),
            ("fast", "FastEthernet"),
            ("fa", "FastEthernet"),
            ("ethernet", "Ethernet"),
            ("eth", "Ethernet"),
            ("vlan", "Vlan"),
        ]

        for alias, full_name in aliases:
            if name.startswith(alias):
                suffix = name[len(alias):]

                if suffix:
                    interface_name = full_name + suffix

                    if interface_name in self.config.interfaces:
                        return interface_name

        return None

    def show_ip_interface_brief(self):
        lines = [
            "Interface              IP-Address      OK? Method Status"
        ]

        for name, data in self.config.interfaces.items():
            ip = data["ip_address"] or "unassigned"

            status = (
                "up"
                if data["enabled"]
                else "administratively down"
            )

            lines.append(
                f"{name:<22} {ip:<15} YES manual {status}"
            )

        return "\n".join(lines)

    def show_running_config(self):
        lines = [
            "Building configuration...",
            "",
            "Current configuration:",
            "!",
            f"hostname {self.config.hostname}",
            "!",
        ]

        if self.config.enable_secret:
            lines.extend([
                "enable secret <configured>",
                "!",
            ])

        for name, data in self.config.interfaces.items():
            lines.append(f"interface {name}")

            if data["description"]:
                lines.append(
                    f" description {data['description']}"
                )

            if data["ip_address"]:
                lines.append(
                    f" ip address {data['ip_address']} "
                    f"{data['subnet_mask']}"
                )

            if data["enabled"]:
                lines.append(" no shutdown")
            else:
                lines.append(" shutdown")

            lines.append("!")

        lines.append("end")
        return "\n".join(lines)

    def show_version(self):
        return (
            "NetLab-Simulator Virtual Network Device\n"
            "Cisco IOS-like CLI Emulator\n"
            f"Device: {self.config.device_type}\n"
            f"Hostname: {self.config.hostname}\n"
            "Software: NetLab OS 1.0"
        )

    def show_help(self):
        return (
            "Available commands:\n"
            "  enable\n"
            "  configure terminal\n"
            "  show version\n"
            "  show running-config\n"
            "  show ip interface brief\n"
            "  exit"
        )

    def show_config_help(self):
        return (
            "Global configuration commands:\n"
            "  hostname NAME\n"
            "  enable secret PASSWORD\n"
            "  interface INTERFACE\n"
            "  end\n"
            "  exit"
        )

    def show_interface_help(self):
        return (
            "Interface configuration commands:\n"
            "  ip address IP MASK\n"
            "  ip add IP MASK\n"
            "  no shutdown\n"
            "  shutdown\n"
            "  description TEXT\n"
            "  no ip address\n"
            "  exit\n"
            "  end"
        )
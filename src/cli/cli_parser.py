import ipaddress


class CLIParser:
    def __init__(self, device_config):
        self.config = device_config

    def execute(self, command):
        command = command.strip()

        if not command:
            return ""

        # PASSWORD MODE
        if self.config.mode == "password":
            if command == self.config.enable_secret:
                self.config.mode = "privileged"
                return ""

            self.config.mode = "user"
            return "% Access denied"

        parts = command.split()
        cmd = parts[0].lower()
        mode = self.config.mode

        if mode in ("config", "interface") and cmd == "do":
            if len(parts) < 2:
                return "% Incomplete command"

            return self.execute_privileged(parts[1:])

        if mode == "user":
            return self.execute_user(parts)

        if mode == "privileged":
            return self.execute_privileged(parts)

        if mode == "config":
            return self.execute_config(parts)

        if mode == "interface":
            return self.execute_interface(parts)

        return "% Invalid input detected"

    # USER MODE
    def execute_user(self, parts):
        cmd = parts[0].lower()

        if cmd in ("enable", "en"):
            if self.config.enable_secret:
                self.config.mode = "password"
                return "Password:"

            self.config.mode = "privileged"
            return ""

        if cmd in ("show", "sh"):
            if len(parts) > 1 and parts[1].lower() in ("version", "ver"):
                return self.show_version()

        if cmd in ("help", "?"):
            return "Commands: enable, show version, exit"

        return "% Invalid input detected"

    # PRIVILEGED MODE
    def execute_privileged(self, parts):
        cmd = parts[0].lower()

        if cmd in ("disable", "dis"):
            self.config.mode = "user"
            return ""

        if cmd in ("configure", "conf", "con"):
            if len(parts) > 1 and parts[1].lower() in ("terminal", "t"):
                self.config.mode = "config"
                return (
                    "Enter configuration commands, one per line. "
                    "End with CNTL/Z."
                )

            return "% Incomplete command"

        if cmd == "exit":
            self.config.mode = "user"
            return ""

        if cmd == "end":
            self.config.mode = "privileged"
            return ""

        if cmd in ("show", "sh"):
            if len(parts) < 2:
                return "% Incomplete command"

            sub = parts[1].lower()

            if sub in ("running-config", "run"):
                return self.show_running_config()

            if sub in ("version", "ver"):
                return self.show_version()

            if (
                sub == "ip"
                and len(parts) >= 4
                and parts[2].lower() in ("interface", "int")
                and parts[3].lower() == "brief"
            ):
                return self.show_ip_interface_brief()

            return "% Invalid input detected"

        # WRITE MEMORY / WR
        if cmd in ("write", "wr"):
            if len(parts) == 1:
                return "Building configuration...\n[OK]"

            if parts[1].lower() in ("memory", "mem"):
                return "Building configuration...\n[OK]"

            return "% Invalid input detected"

        if cmd in ("help", "?"):
            return (
                "configure terminal\n"
                "show running-config\n"
                "show ip interface brief\n"
                "write memory / wr\n"
                "disable\n"
                "exit"
            )

        return "% Invalid input detected"

    # GLOBAL CONFIGURATION MODE
    def execute_config(self, parts):
        cmd = parts[0].lower()

        if cmd == "hostname":
            if len(parts) < 2:
                return "% Incomplete command"

            self.config.hostname = parts[1]
            return ""

        # ENABLE SECRET / EN SEC
        if cmd in ("enable", "en"):
            if len(parts) >= 3 and parts[1].lower() in (
                "secret",
                "sec",
            ):
                self.config.enable_secret = " ".join(parts[2:])
                return ""

            return "% Incomplete command"

        # SHORT SECRET COMMAND
        if cmd == "secret":
            if len(parts) < 2:
                return "% Incomplete command"

            self.config.enable_secret = " ".join(parts[1:])
            return ""

        if cmd in ("interface", "int"):
            if len(parts) < 2:
                return "% Incomplete command"

            interface_name = self.resolve_interface(parts[1:])

            if interface_name is None:
                return "% Invalid interface"

            self.config.current_interface = interface_name
            self.config.mode = "interface"
            return ""

        if cmd in ("exit", "end"):
            self.config.mode = "privileged"
            return ""

        if cmd in ("help", "?"):
            return (
                "hostname <name>\n"
                "enable secret <password>\n"
                "en sec <password>\n"
                "secret <password>\n"
                "interface <name>\n"
                "end\n"
                "exit"
            )

        return "% Invalid input detected"

    # INTERFACE CONFIGURATION MODE
    def execute_interface(self, parts):
        cmd = parts[0].lower()
        interface_name = self.config.current_interface

        if interface_name not in self.config.interfaces:
            return "% Invalid interface"

        interface = self.config.interfaces[interface_name]

        if cmd == "ip":
            if len(parts) < 2:
                return "% Incomplete command"

            if parts[1].lower() in ("address", "add"):
                if len(parts) != 4:
                    return "% Incomplete command"

                try:
                    ip = ipaddress.IPv4Address(parts[2])
                    mask = ipaddress.IPv4Address(parts[3])

                    ipaddress.IPv4Network(
                        f"0.0.0.0/{mask}",
                        strict=False
                    )

                    interface["ip_address"] = str(ip)
                    interface["subnet_mask"] = str(mask)

                    return ""

                except ValueError:
                    return "% Invalid IP address or subnet mask"

            return "% Invalid input detected"

        # NO SHUTDOWN / NO SH
        if cmd == "no":
            if len(parts) < 2:
                return "% Incomplete command"

            subcommand = parts[1].lower()

            if subcommand in ("shutdown", "sh"):
                interface["enabled"] = True
                return ""

            if (
                subcommand == "ip"
                and len(parts) >= 3
                and parts[2].lower() in ("address", "add")
            ):
                interface["ip_address"] = None
                interface["subnet_mask"] = None
                return ""

            return "% Invalid input detected"

        if cmd in ("shutdown", "sh"):
            interface["enabled"] = False
            return ""

        if cmd in ("description", "desc"):
            interface["description"] = " ".join(parts[1:])
            return ""

        if cmd == "exit":
            self.config.mode = "config"
            self.config.current_interface = None
            return ""

        if cmd == "end":
            self.config.mode = "privileged"
            self.config.current_interface = None
            return ""

        if cmd in ("help", "?"):
            return (
                "ip address <ip> <mask>\n"
                "no shutdown / no sh\n"
                "shutdown / sh\n"
                "description <text>\n"
                "do show running-config\n"
                "exit"
            )

        return "% Invalid input detected"

    # INTERFACE NAME RESOLUTION
    def resolve_interface(self, parts):
        name = "".join(parts).lower()

        aliases = {
            "gigabitethernet": "gigabitethernet",
            "gig": "gigabitethernet",
            "gi": "gigabitethernet",
            "fastethernet": "fastethernet",
            "fast": "fastethernet",
            "fa": "fastethernet",
            "ethernet": "ethernet",
            "eth": "ethernet",
            "vlan": "vlan",
        }

        for alias, full_name in aliases.items():
            if name.startswith(alias):
                name = full_name + name[len(alias):]
                break

        for interface_name in self.config.interfaces:
            if interface_name.lower() == name:
                return interface_name

        return None

    # SHOW RUNNING CONFIG
    def show_running_config(self):
        lines = [
            "Building configuration...",
            "",
            "Current configuration:",
            "!",
            f"hostname {self.config.hostname}",
            "!"
        ]

        if self.config.enable_secret:
            lines.append("enable secret ********")

        for name, interface in self.config.interfaces.items():
            lines.append(f"interface {name}")

            if interface["description"]:
                lines.append(
                    f" description {interface['description']}"
                )

            if interface["ip_address"]:
                lines.append(
                    f" ip address {interface['ip_address']} "
                    f"{interface['subnet_mask']}"
                )

            if interface["enabled"]:
                lines.append(" no shutdown")
            else:
                lines.append(" shutdown")

            lines.append("!")

        lines.append("end")
        return "\n".join(lines)

    # SHOW IP INTERFACE BRIEF
    def show_ip_interface_brief(self):
        lines = [
            "Interface              IP-Address      OK? Method Status"
        ]

        for name, interface in self.config.interfaces.items():
            ip = interface["ip_address"] or "unassigned"

            status = (
                "up" if interface["enabled"]
                else "administratively down"
            )

            lines.append(
                f"{name:<22} {ip:<15} YES manual {status}"
            )

        return "\n".join(lines)

    # SHOW VERSION
    def show_version(self):
        return (
            "NetLab-Simulator IOS-like CLI\n"
            "Virtual network device\n"
            "CLI emulator version 1.0"
        )
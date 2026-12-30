import ipaddress
import json

from src.cli.command_resolver import CommandResolver
from src.security.passwords import hash_password, verify_password


class CLIParser:
    def __init__(self, device_config):
        self.config = device_config
        self.telnet_request = None
        self.ssh_request = None
        if not hasattr(self.config, 'cdp_enabled'):
            self.config.cdp_enabled = True
        if not hasattr(self.config, 'lldp_enabled'):
            self.config.lldp_enabled = True

    # ==================================================
    # COMMAND EXECUTION
    # ==================================================

    def execute(self, command):
        command = command.strip()
        self.telnet_request = None
        self.ssh_request = None

        if not command:
            return ""

        # PASSWORD MODE
        if self.config.mode == "password":
            if verify_password(command, self.config.enable_secret):
                self.config.mode = "privileged"
                return ""

            self.config.mode = "user"
            return "% Access denied"

        parts = command.split()
        cmd = parts[0].lower()
        mode = self.config.mode

        resolve_mode = mode
        resolve_parts = parts

        if mode in ("config", "interface") and cmd == "do":
            resolve_mode = "privileged"
            resolve_parts = parts[1:]

        resolved, error = CommandResolver.resolve(
            resolve_parts, resolve_mode
        )

        if error:
            return error

        if mode in ("config", "interface") and cmd == "do":
            parts = ["do"] + resolved
        else:
            parts = resolved

        cmd = parts[0].lower()


        # DO COMMAND
        if mode in ("config", "interface") and cmd == "do":
            if len(parts) < 2:
                return "% Incomplete command"

            return self.execute_privileged(
                self.expand_command(parts[1:])
            )

        if mode == "user":
            return self.execute_user(
                self.expand_command(parts)
            )

        if mode == "privileged":
            return self.execute_privileged(
                self.expand_command(parts)
            )

        if mode == "router":
            return self.execute_router(parts)

        if mode == "config":
            expanded = self.expand_command(parts)

            if expanded[0].lower() in ("copy", "write", "wr"):
                return self.execute_privileged(expanded)

            return self.execute_config(expanded)

        if mode == "interface":
            return self.execute_interface(
                self.expand_interface_command(parts)
            )

        if mode == "vty":
            return self.execute_vty(
                self.expand_line_command(parts)
            )

        if mode == "console":
            return self.execute_console(
                self.expand_line_command(parts)
            )
        if mode == "vlan":
            return self.execute_vlan(parts)

        return "% Invalid input detected"

    # ==================================================
    # COMMAND ABBREVIATIONS
    # ==================================================

    def expand_command(self, parts):
        if not parts:
            return []

        parts = list(parts)

        aliases = {
            # General commands
            "sh": "show",
            "sho": "show",
            "conf": "configure",
            "con": "configure",
            "t": "terminal",
            "en": "enable",
            "dis": "disable",
            "tel": "telnet",
            "dom": "domain-name",
            "trans": "transport",
            "inp": "input",

            # Show commands
            "run": "running-config",
            "start": "startup-config",
            "br": "brief",
            "ver": "version",
            "ro": "route",
            "stat": "status",
            "span": "spanning-tree",

            # CDP commands
            "nei": "neighbors",
            "neigh": "neighbors",
            "det": "detail",

            # Interface
            "int": "interface",
            "gi": "gigabitethernet",
            "fa": "fastethernet",
            "eth": "ethernet",

            # IP commands
            "add": "address",
            "def": "default-gateway",

            # Configuration
            "sec": "secret",
            "desc": "description",
            "wr": "write",
            "mem": "memory",

            # Switching
            "sw": "switchport",
            "mo": "mode",
            "acc": "access",
            "tr": "trunk",
            "tru": "trunk",
            "vl": "vlan",
        }

        for index, part in enumerate(parts):
            key = part.lower()

            # Preserve run in CDP and LLDP configuration commands.
            is_protocol_run = (
                key == "run"
                and index >= 1
                and parts[index - 1].lower() in ("cdp", "lldp")
            )

            if key in aliases and not is_protocol_run:
                parts[index] = aliases[key]

        return parts

    def expand_interface_command(self, parts):
        parts = list(parts)

        if not parts:
            return parts

        first = parts[0].lower()

        # Expand switchport abbreviations in interface mode.
        switchport_aliases = {
            "mo": "mode",
            "acc": "access",
            "tr": "trunk",
            "tru": "trunk",
            "al": "allowed",
            "vl": "vlan",
        }

        if first == "switchport":
            parts = [
                parts[0],
                *[
                    switchport_aliases.get(item.lower(), item)
                    for item in parts[1:]
                ],
            ]

        # In interface mode, sh means shutdown.
        if first in ("sh", "shut", "shutd"):
            parts[0] = "shutdown"

        # no sh means no shutdown.
        elif (
            first == "no"
            and len(parts) > 1
            and parts[1].lower() in ("sh", "shut", "shutd")
        ):
            parts[1] = "shutdown"

        elif first == "desc":
            parts[0] = "description"

        elif (
            first == "ip"
            and len(parts) > 1
            and parts[1].lower() == "add"
        ):
            parts[1] = "address"

        elif first == "int":
            parts[0] = "interface"

        return parts

    # ==================================================
    # USER MODE
    # ==================================================

    def execute_user(self, parts):
        cmd = parts[0].lower()

        if cmd == "enable":
            if self.config.enable_secret:
                self.config.mode = "password"
                return "Password:"

            self.config.mode = "privileged"
            return ""

        if cmd == "show" and len(parts) > 1:
            if parts[1].lower() == "version":
                return self.show_version()

            return "% Invalid input detected"

        if cmd in ("help", "?"):
            return (
                "Available commands:\n"
                "configure terminal / conf t\n"
                "show running-config / sh run\n"
                "show startup-config / sh start\n"
                "show ip interface brief / sh ip int br\n"
                "show ip route / sh ip ro\n"
                "show vlan brief / sh vlan br\n"
                "copy running-config startup-config\n"
                "ping <IP-address>\n"
                "write memory / wr\n"
                "disable\n"
                "exit"
            )

        return "% Invalid input detected"

    # ==================================================
    # PRIVILEGED MODE
    # ==================================================

    def show_ip_protocols(self):
        rip = self.config.rip

        if not rip["enabled"]:
            return "Routing Protocol is not enabled."

        lines = [
            'Routing Protocol is "rip"',
            "  Sending updates every 30 seconds",
            "  Invalid after 180 seconds, hold down 180, flushed after 240",
            "  Default version control: send version 2, receive version 2",
            "  Automatic network summarization is "
            + ("enabled" if rip["auto_summary"] else "disabled"),
            "  Routing for Networks:",
        ]

        lines.extend(f"    {network}" for network in rip["networks"])
        return "\n".join(lines)

    def execute_privileged(self, parts):
        if not parts:
            return "% Incomplete command"

        cmd = parts[0].lower()

        if cmd == "disable":
            self.config.mode = "user"
            return ""

        if cmd == "configure":
            if len(parts) > 1 and parts[1].lower() == "terminal":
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

        # SHOW COMMANDS
        if cmd == "show":
            if len(parts) < 2:
                return "% Incomplete command"

            sub = parts[1].lower()

            if sub == "running-config":
                return self.show_running_config()

            if sub == "startup-config":
                return self.show_startup_config()

            if sub == "version":
                return self.show_version()

            if sub == "ip" and len(parts) >= 3 and parts[2].lower() == "ssh":
                return self.show_ip_ssh()

            if sub == "ssh":
                return self.show_ssh()

            if (
                sub == "ip"
                and len(parts) >= 4
                and parts[2].lower() == "interface"
                and parts[3].lower() == "brief"
            ):
                return self.show_ip_interface_brief()

            # Recognized commands not implemented yet
            if (
                sub == "ip"
                and len(parts) >= 3
                and parts[2].lower() == "protocols"
            ):
                return self.show_ip_protocols()

            if (
                sub == "ip"
                and len(parts) >= 3
                and parts[2].lower() == "route"
            ):
                return self.show_ip_route()

            if (
                sub == "ip"
                and len(parts) >= 3
                and parts[2].lower() == "arp"
            ):
                return self.show_ip_arp()

            if sub == "cdp":
                if len(parts) >= 3 and parts[2].lower() == "neighbors":
                    detail = (
                        len(parts) >= 4
                        and parts[3].lower() == "detail"
                    )
                    return self.show_cdp_neighbors(detail)

                if len(parts) >= 3 and parts[2].lower() == "interface":
                    return self.show_cdp_interface()

                return "% Invalid input detected"

            if sub == "lldp":
                if len(parts) >= 3 and parts[2].lower() == "neighbors":
                    detail = (
                        len(parts) >= 4
                        and parts[3].lower() == "detail"
                    )
                    return self.show_lldp_neighbors(detail)

                if len(parts) >= 3 and parts[2].lower() == "interface":
                    return self.show_lldp_interface()

                return "% Invalid input detected"

            if sub == "vlan":
                if len(parts) >= 3 and parts[2].lower() == "brief":
                    return self.show_vlan_brief()
                return "% Usage: show vlan brief"

            if sub == "interfaces":
                if len(parts) >= 3 and parts[2].lower() == "trunk":
                    return self.show_interfaces_trunk()
                return "% Usage: show interfaces trunk"

            if sub == "mac":
                return "% MAC address table is not implemented yet"

            if sub == "spanning-tree":
                return "% Spanning Tree display is not implemented yet"

            return "% Invalid input detected"

        # CLEAR ARP CACHE
        if cmd == "clear":
            if len(parts) == 2 and parts[1].lower() == "arp-cache":
                return self.clear_arp_cache()
            return "% Usage: clear arp-cache"

        # COPY RUNNING CONFIG STARTUP CONFIG
        if cmd == "copy":
            if len(parts) >= 3:
                source = parts[1].lower()
                destination = parts[2].lower()

                if (
                    source == "running-config"
                    and destination == "startup-config"
                ):
                    return self.copy_running_to_startup()

            return "% Invalid input detected"

        # WRITE MEMORY
        if cmd == "write":
            if len(parts) == 1:
                return self.copy_running_to_startup()

            if parts[1].lower() == "memory":
                return self.copy_running_to_startup()

            return "% Invalid input detected"

        # TELNET
        if cmd == "telnet":
            if len(parts) != 2:
                return "% Usage: telnet <IPv4-address>"

            try:
                self.telnet_request = str(
                    ipaddress.IPv4Address(parts[1])
                )
            except ipaddress.AddressValueError:
                return "% Invalid IPv4 address"

            return ""

        # SSH CLIENT (educational simulation)
        if cmd == "ssh":
            if len(parts) == 2:
                username, address = None, parts[1]
            elif len(parts) == 4 and parts[1].lower() == "-l":
                username, address = parts[2], parts[3]
            else:
                return "% Usage: ssh [-l username] <IPv4-address>"
            try:
                self.ssh_request = {
                    "address": str(ipaddress.IPv4Address(address)),
                    "username": username,
                }
            except ipaddress.AddressValueError:
                return "% Invalid IPv4 address"
            return ""

        # PING
        if cmd == "ping":
            if len(parts) != 2:
                return "% Usage: ping <IPv4-address>"

            return self.ping(parts[1])

        if cmd in ("help", "?"):
            return (
                "Available commands:\\n"
                "show running-config / sh run\\n"
                "show startup-config / sh start\\n"
                "show ip route / sh ip ro\\n"
                "show ip protocols / sh ip protocols\\n"
                "show ip arp / sh ip arp\\n"
                "show vlan brief / sh vlan br\\n"
                "copy running-config startup-config\\n"
                "ping <IP-address>\\n"
                "write memory / wr\\n"
                "disable\\n"
                "exit"
            )

        return "% Invalid input detected"

    # ==================================================
    # GLOBAL CONFIGURATION MODE
    # ==================================================

    def execute_router(self, parts):
        cmd = parts[0].lower()

        rip = self.config.rip

        if cmd == "exit":
            self.config.mode = "config"
            return ""

        if cmd == "end":
            self.config.mode = "privileged"
            return ""

        if cmd == "version":
            if len(parts) != 2 or parts[1] != "2":
                return "% RIP version 2 is supported."
            rip["version"] = 2
            return ""

        if cmd == "network":
            if len(parts) != 2:
                return "% Incomplete command"

            try:
                from ipaddress import IPv4Network
                network = IPv4Network(parts[1], strict=False)
            except ValueError:
                return "% Invalid IPv4 network."

            value = str(network)
            if value not in rip["networks"]:
                rip["networks"].append(value)

            rip["enabled"] = True
            return ""

        if cmd == "no" and len(parts) >= 2:
            if parts[1] == "network":
                if len(parts) != 3:
                    return "% Incomplete command"

                try:
                    from ipaddress import IPv4Network
                    value = str(IPv4Network(parts[2], strict=False))
                except ValueError:
                    return "% Invalid IPv4 network."

                rip["networks"] = [
                    item for item in rip["networks"]
                    if item != value
                ]
                return ""

            if parts[1] == "auto-summary":
                rip["auto_summary"] = False
                return ""

        if cmd == "auto-summary":
            rip["auto_summary"] = True
            return ""

        if cmd == "help" or cmd == "?":
            return (
                "version 2\\n"
                "network <IPv4-network>\\n"
                "no network <IPv4-network>\\n"
                "no auto-summary\\n"
                "auto-summary\\n"
                "exit\\nend"
            )

        return "% Invalid input detected"

    def execute_config(self, parts):
        if not parts:
            return "% Incomplete command"

        cmd = parts[0].lower()

        if cmd == "router":
            if (
                len(parts) == 2
                and parts[1].lower() == "rip"
                and self.config.device_type == "Router"
            ):
                self.config.rip["enabled"] = True
                self.config.mode = "router"
                return ""
            return "% Invalid input detected"

        if cmd == "no" and len(parts) == 3 and (
            parts[1].lower() == "router"
            and parts[2].lower() == "rip"
        ):
            self.config.rip = {
                "enabled": False,
                "version": 2,
                "networks": [],
                "auto_summary": True,
            }
            return ""


        # VLAN CONFIGURATION
        if cmd == "vlan":
            if self.config.device_type != "Switch":
                return "% VLAN configuration is supported only on Switches"
            if len(parts) != 2:
                return "% Usage: vlan <1-4094>"
            try:
                vlan_id = int(parts[1])
            except ValueError:
                return "% Invalid VLAN ID"
            if not 1 <= vlan_id <= 4094:
                return "% VLAN ID must be between 1 and 4094"
            self.config.vlans.setdefault(vlan_id, f"VLAN{vlan_id}")
            self.config.current_vlan = vlan_id
            self.config.mode = "vlan"
            return ""

        if cmd == "no" and len(parts) == 3 and parts[1].lower() == "vlan":
            if self.config.device_type != "Switch":
                return "% VLAN configuration is supported only on Switches"
            try:
                vlan_id = int(parts[2])
            except ValueError:
                return "% Invalid VLAN ID"
            if vlan_id == 1:
                return "% Default VLAN 1 cannot be deleted"
            if vlan_id not in self.config.vlans:
                return "% VLAN not found"
            del self.config.vlans[vlan_id]
            return ""

        # CDP CONFIGURATION
        if cmd == "cdp":
            if len(parts) == 2 and parts[1].lower() == "run":
                self.config.cdp_enabled = True
                return ""
            return "% Invalid input detected"

        if cmd == "no":
            if len(parts) == 3 and parts[1].lower() == "username":
                username = parts[2]

                if username not in self.config.local_users:
                    return "% Username not found"

                console = self.config.console
                vty = self.config.vty

                local_login_enabled = (
                    console.get("login") and console.get("login_local")
                ) or (
                    vty.get("login") and vty.get("login_local")
                )

                if len(self.config.local_users) == 1 and local_login_enabled:
                    return "% Cannot delete the last local user while login local is enabled"

                del self.config.local_users[username]
                return ""

            if len(parts) == 5 and parts[1].lower() == "ip" and parts[2].lower() == "route":
                if self.config.device_type != "Router":
                    return "% Static routes are supported only on Routers"

                try:
                    network = ipaddress.IPv4Network(
                        f"{parts[3]}/{parts[4]}",
                        strict=False
                    )

                    before = len(self.config.static_routes)

                    self.config.static_routes[:] = [
                        route for route in self.config.static_routes
                        if not (
                            route.get("network") == str(network.network_address)
                            and route.get("mask") == str(network.netmask)
                        )
                    ]

                    if len(self.config.static_routes) == before:
                        return "% Static route not found"

                    return ""

                except ValueError:
                    return "% Invalid network or subnet mask"

            if len(parts) == 3 and parts[1].lower() == "enable" and parts[2].lower() == "secret":
                self.config.enable_secret = None
                return ""

            if len(parts) == 3 and parts[2].lower() == "run":
                protocol = parts[1].lower()

                if protocol == "cdp":
                    self.config.cdp_enabled = False
                    return ""

                if protocol == "lldp":
                    self.config.lldp_enabled = False
                    return ""

            return "% Invalid input detected"

        # LLDP CONFIGURATION
        if cmd == "lldp":
            if len(parts) == 2 and parts[1].lower() == "run":
                self.config.lldp_enabled = True
                return ""
            return "% Invalid input detected"

        if cmd == "no":
            if (
                len(parts) == 3
                and parts[1].lower() == "lldp"
                and parts[2].lower() == "run"
            ):
                self.config.lldp_enabled = False
                return ""
            return "% Invalid input detected"

        # SSH SERVER CONFIGURATION
        if cmd == "ip" and len(parts) == 3 and parts[1].lower() == "domain-name":
            domain = parts[2].lower()
            if not domain or len(domain) > 253 or any(not label or len(label) > 63 for label in domain.split(".")):
                return "% Invalid domain name"
            self.config.domain_name = domain
            return ""

        if cmd == "username":
            if len(parts) < 4 or parts[2].lower() not in ("secret", "password"):
                return "% Usage: username <name> secret <password>"
            username = parts[1]
            password = " ".join(parts[3:])
            if not username or not password:
                return "% Username and password are required"
            self.config.local_users[username] = hash_password(password)
            return ""

        if cmd == "crypto":
            if len(parts) < 4 or [item.lower() for item in parts[1:4]] != ["key", "generate", "rsa"]:
                return "% Usage: crypto key generate rsa [modulus <bits>]"
            if not self.config.domain_name:
                return "% Configure ip domain-name first"
            bits = 1024
            if len(parts) == 6 and parts[4].lower() == "modulus":
                try:
                    bits = int(parts[5])
                except ValueError:
                    return "% Invalid RSA modulus"
            if bits < 512 or bits > 4096 or bits % 256:
                return "% RSA modulus must be 512-4096 bits in 256-bit increments"
            self.config.ssh_rsa_bits = bits
            self.config.ssh_enabled = True
            return f"% Simulated RSA key generated ({bits} bits). This is not real cryptography."

        # HOSTNAME
        if cmd == "hostname":
            if len(parts) < 2:
                return "% Incomplete command"

            self.config.hostname = parts[1]
            return ""

        # ENABLE SECRET
        if cmd == "enable":
            if len(parts) >= 3 and parts[1].lower() == "secret":
                self.config.enable_secret = hash_password(" ".join(parts[2:]))
                return ""

            return "% Incomplete command"

        if cmd == "secret":
            if len(parts) < 2:
                return "% Incomplete command"

            self.config.enable_secret = hash_password(" ".join(parts[1:]))
            return ""

        # IP CONFIGURATION
        if cmd == "ip":
            if len(parts) >= 2 and parts[1].lower() == "route":
                if self.config.device_type != "Router":
                    return "% Static routes are supported only on Routers"

                if len(parts) != 5:
                    return "% Usage: ip route <NETWORK> <MASK> <NEXT-HOP>"

                try:
                    network = ipaddress.IPv4Network(
                        f"{parts[2]}/{parts[3]}",
                        strict=False
                    )
                    next_hop = str(ipaddress.IPv4Address(parts[4]))

                    route = {
                        "network": str(network.network_address),
                        "mask": str(network.netmask),
                        "next_hop": next_hop,
                    }

                    routes = self.config.static_routes

                    routes[:] = [
                        item for item in routes
                        if not (
                            item.get("network") == route["network"]
                            and item.get("mask") == route["mask"]
                        )
                    ]

                    routes.append(route)
                    return ""

                except ValueError:
                    return "% Invalid network, subnet mask or next-hop"

            if (
                len(parts) >= 3
                and parts[1].lower() == "default-gateway"
            ):
                if self.config.device_type != "Switch":
                    return (
                        "% ip default-gateway is supported "
                        "only on Switch devices"
                    )

                try:
                    self.config.default_gateway = str(
                        ipaddress.IPv4Address(parts[2])
                    )
                    return ""

                except ipaddress.AddressValueError:
                    return "% Invalid IP address"

            return "% Invalid input detected"

        # LINE CONFIGURATION
        if cmd == "line":
            if (
                len(parts) == 4
                and parts[1].lower() == "vty"
                and parts[2] == "0"
                and parts[3] == "4"
            ):
                self.config.mode = "vty"
                return ""

            if (
                len(parts) == 3
                and parts[1].lower() == "console"
                and parts[2] == "0"
            ):
                self.config.mode = "console"
                return ""

            return "% Invalid input detected"

        # INTERFACE
        if cmd == "interface":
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
                "ip default-gateway <IPv4-address>\n"
                "interface <name> / int <name>\n"
                "end\n"
                "exit"
            )

        return "% Invalid input detected"

    def execute_vlan(self, parts):
        if not parts:
            return "% Incomplete command"
        cmd = parts[0].lower()
        vlan_id = self.config.current_vlan
        if vlan_id not in self.config.vlans:
            self.config.mode = "config"
            return "% VLAN not found"
        if cmd == "name":
            if len(parts) < 2:
                return "% Usage: name <VLAN-name>"
            name = " ".join(parts[1:])
            if len(name) > 32:
                return "% VLAN name cannot exceed 32 characters"
            self.config.vlans[vlan_id] = name
            return ""
        if cmd in ("exit", "end"):
            self.config.mode = "config" if cmd == "exit" else "privileged"
            self.config.current_vlan = None
            return ""
        if cmd in ("help", "?"):
            return "name <VLAN-name>\\nexit\\nend"
        return "% Invalid input detected"

    def show_interfaces_trunk(self):
        if self.config.device_type != "Switch":
            return "% Trunk display is supported only on Switches"

        lines = [
            "Port                 Mode       Encapsulation  Status",
            "-------------------- ---------- -------------- --------",
        ]

        found = False

        for name, data in self.config.interfaces.items():
            if data.get("switchport_mode") != "trunk":
                continue

            found = True
            allowed = data.get("trunk_allowed_vlans", [])
            vlan_text = (
                ",".join(str(v) for v in allowed)
                if allowed else "all"
            )

            lines.append(
                f"{name:<20} trunk      802.1Q         trunking"
            )
            lines.append(f"  Allowed VLANs: {vlan_text}")

        if not found:
            return "No operational trunk ports."

        return "\\n".join(lines)

    def show_vlan_brief(self):
        if self.config.device_type != "Switch":
            return "% VLAN display is supported only on Switches"
        lines = [
            "VLAN Name                             Status    Ports",
            "---- -------------------------------- --------- --------------------",
        ]

        for vlan_id, name in sorted(self.config.vlans.items()):
            ports = [
                port
                for port, data in self.config.interfaces.items()
                if data.get("access_vlan", 1) == vlan_id
                and port.lower().startswith(("fastethernet", "gigabitethernet"))
            ]

            port_text = ", ".join(ports) if ports else ""
            lines.append(
                f"{vlan_id:<4} {name:<32} active    {port_text}"
            )

        return "\\n".join(lines)

    def expand_line_command(self, parts):
        parts = list(parts)

        if not parts:
            return parts

        aliases = {
            "pass": "password",
            "log": "login",
            "ex": "exit",
            "en": "end",
        }

        first = parts[0].lower()

        if first == "no" and len(parts) > 1:
            second = parts[1].lower()
            if second in aliases:
                parts[1] = aliases[second]
        elif first in aliases:
            parts[0] = aliases[first]

        return parts

    # ==================================================
    # VTY LINE CONFIGURATION MODE
    # ==================================================

    def execute_vty(self, parts):
        if not parts:
            return "% Incomplete command"

        cmd = parts[0].lower()
        vty = self.config.vty

        if cmd == "password":
            if len(parts) < 2:
                return "% Incomplete command"
            vty["password"] = hash_password(" ".join(parts[1:]))
            return ""

        if cmd == "secret":
            if len(parts) < 2:
                return "% Incomplete command"
            vty["secret_hash"] = hash_password(" ".join(parts[1:]))
            return ""

        if cmd == "no" and len(parts) == 2 and parts[1].lower() == "secret":
            vty["secret_hash"] = None
            return ""

        if cmd == "login":
            if len(parts) == 2 and parts[1].lower() == "local":
                vty["login"] = True
                vty["login_local"] = True
                return ""
            if len(parts) == 1:
                vty["login"] = True
                vty["login_local"] = False
                return ""
            return "% Invalid input detected"

        if cmd == "no" and len(parts) == 2:
            option = parts[1].lower()

            if option == "login":
                vty["login"] = False
                vty["login_local"] = False
                return ""

            if option == "transport":
                vty["transport_input"] = "none"
                return ""

        if cmd == "transport":
            if len(parts) == 3 and parts[1].lower() == "input":
                protocol = parts[2].lower()

                if protocol in ("telnet", "ssh", "all"):
                    vty["transport_input"] = protocol
                    return ""

                if protocol == "none":
                    vty["transport_input"] = "none"
                    return ""

            return "% Invalid input detected"

        if cmd in ("exit", "end"):
            self.config.mode = (
                "config" if cmd == "exit" else "privileged"
            )
            return ""

        if cmd in ("help", "?"):
            return (
                "password <password>\\n"
                "secret <password>\\n"
                "no secret\\n"
                "login\\n"
                "no login\\n"
                "transport input telnet\\n"
                "no transport\\n"
                "exit"
            )

        return "% Invalid input detected"

    # ==================================================
    # CONSOLE LINE CONFIGURATION MODE
    # ==================================================

    def execute_console(self, parts):
        if not parts:
            return "% Incomplete command"

        cmd = parts[0].lower()
        console = self.config.console

        if cmd == "password":
            if len(parts) < 2:
                return "% Incomplete command"

            console["password"] = hash_password(" ".join(parts[1:]))
            return ""

        if cmd == "login":
            if len(parts) == 2 and parts[1].lower() == "local":
                console["login"] = True
                console["login_local"] = True
                return ""

            if len(parts) == 1:
                console["login"] = True
                console["login_local"] = False
                return ""

            return "% Invalid input detected"

        if cmd == "no":
            if len(parts) == 3 and parts[1].lower() == "login" and parts[2].lower() == "local":
                console["login"] = False
                console["login_local"] = False
                return ""

            if len(parts) == 2:
                option = parts[1].lower()

                if option == "login":
                    console["login"] = False
                    console["login_local"] = False
                    return ""

                if option == "password":
                    console["password"] = None
                    return ""

        if cmd in ("exit", "end"):
            self.config.mode = (
                "config" if cmd == "exit" else "privileged"
            )
            return ""

        if cmd in ("help", "?"):
            return (
                "password <password>\n"
                "login\n"
                "login local\n"
                "no login\n"
                "no login local\n"
                "no password\n"
                "exit"
            )

        return "% Invalid input detected"

    # ==================================================
    # INTERFACE CONFIGURATION MODE
    # ==================================================

    def execute_interface(self, parts):
        if not parts:
            return "% Incomplete command"

        cmd = parts[0].lower()

        interface_name = self.config.current_interface

        if interface_name not in self.config.interfaces:
            return "% Invalid interface"

        interface = self.config.interfaces[interface_name]

        # LLDP TRANSMIT / RECEIVE
        if cmd == "lldp":
            if len(parts) != 2:
                return "% Usage: lldp transmit | lldp receive"

            option = parts[1].lower()

            if option == "transmit":
                interface["lldp_transmit"] = True
                return ""

            if option == "receive":
                interface["lldp_receive"] = True
                return ""

            return "% Invalid LLDP option"

        # IP ADDRESS
        if cmd == "ip":
            if len(parts) < 2:
                return "% Incomplete command"

            if parts[1].lower() == "address":
                if len(parts) != 4:
                    return "% Usage: ip address <IP> <MASK>"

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

        # NO COMMANDS
        if cmd == "no":
            if len(parts) < 2:
                return "% Incomplete command"

            subcommand = parts[1].lower()

            if subcommand == "lldp":
                if len(parts) != 3:
                    return "% Usage: no lldp transmit | no lldp receive"

                option = parts[2].lower()

                if option == "transmit":
                    interface["lldp_transmit"] = False
                    return ""

                if option == "receive":
                    interface["lldp_receive"] = False
                    return ""

                return "% Invalid LLDP option"

            if subcommand == "shutdown":
                interface["enabled"] = True
                return ""

            if (
                len(parts) == 3
                and subcommand == "switchport"
                and parts[2].lower() == "mode"
            ):
                interface["switchport_mode"] = "access"
                interface["access_vlan"] = 1
                interface["trunk_allowed_vlans"] = []
                return ""

            if (
                len(parts) == 5
                and subcommand == "switchport"
                and parts[2].lower() == "trunk"
                and parts[3].lower() == "allowed"
                and parts[4].lower() == "vlan"
            ):
                if interface.get("switchport_mode") != "trunk":
                    return "% Interface is not in trunk mode"
                interface["trunk_allowed_vlans"] = []
                return ""

            if (
                subcommand == "ip"
                and len(parts) >= 3
                and parts[2].lower() == "address"
            ):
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
            if len(parts) < 2:
                interface["description"] = ""
            else:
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
                "ip add <ip> <mask>\n"
                "no shutdown / no sh\n"
                "shutdown / sh\n"
                "description <text> / desc <text>\n"
                "do show ip interface brief\n"
                "exit\n"
                "end"
            )

        # SWITCHPORT ACCESS VLAN CONFIGURATION
        if cmd == "switchport":
            if self.config.device_type != "Switch":
                return "% Switchport commands are supported only on Switches"

            if interface_name.lower().startswith("vlan"):
                return "% Switchport commands are not supported on VLAN interfaces"

            if len(parts) == 3 and parts[1].lower() == "mode":
                mode = parts[2].lower()

                if mode == "access":
                    interface["switchport_mode"] = "access"
                    interface["trunk_allowed_vlans"] = []
                    return ""

                if mode == "trunk":
                    interface["switchport_mode"] = "trunk"
                    interface["trunk_allowed_vlans"] = []
                    return ""

                return "% Supported modes: access, trunk"

            if (
                len(parts) == 5
                and parts[1].lower() == "trunk"
                and parts[2].lower() == "allowed"
                and parts[3].lower() == "vlan"
            ):
                if interface.get("switchport_mode") != "trunk":
                    return "% Interface is not in trunk mode"

                value = parts[4].lower()

                if value == "all":
                    interface["trunk_allowed_vlans"] = []
                    return ""

                try:
                    vlan_ids = sorted({
                        int(item) for item in value.split(",")
                    })
                except ValueError:
                    return "% Invalid VLAN list"

                if not vlan_ids or any(
                    vlan_id < 1 or vlan_id > 4094
                    for vlan_id in vlan_ids
                ):
                    return "% VLAN IDs must be between 1 and 4094"

                missing = [
                    vlan_id for vlan_id in vlan_ids
                    if vlan_id not in self.config.vlans
                ]

                if missing:
                    return "% VLAN does not exist: " + ", ".join(
                        str(item) for item in missing
                    )

                interface["trunk_allowed_vlans"] = vlan_ids
                return ""

            if (
                len(parts) == 4
                and parts[1].lower() == "access"
                and parts[2].lower() == "vlan"
            ):
                try:
                    vlan_id = int(parts[3])
                except ValueError:
                    return "% Invalid VLAN ID"

                if vlan_id not in self.config.vlans:
                    return f"% VLAN {vlan_id} does not exist"

                if not 1 <= vlan_id <= 4094:
                    return "% VLAN ID must be between 1 and 4094"

                interface["switchport_mode"] = "access"
                interface["access_vlan"] = vlan_id
                return ""

            return (
                "% Usage: switchport mode access | "
                "switchport access vlan <1-4094>"
            )

        # NO SWITCHPORT CONFIGURATION
        if cmd == "no" and len(parts) == 4 and (
            parts[1].lower() == "switchport"
            and parts[2].lower() == "access"
            and parts[3].lower() == "vlan"
        ):
            interface["access_vlan"] = 1
            return "% Usage: no switchport access vlan <VLAN-ID>"

        if (
            cmd == "no"
            and len(parts) == 5
            and parts[1].lower() == "switchport"
            and parts[2].lower() == "access"
            and parts[3].lower() == "vlan"
        ):
            try:
                vlan_id = int(parts[4])
            except ValueError:
                return "% Invalid VLAN ID"

            if interface.get("access_vlan", 1) != vlan_id:
                return "% VLAN assignment does not match"

            interface["access_vlan"] = 1
            return ""


        return "% Invalid input detected"

    # ==================================================
    # INTERFACE NAME RESOLUTION
    # ==================================================

    def resolve_interface(self, parts):
        name = "".join(str(part) for part in parts).lower()
        name = name.replace(" ", "")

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

        for existing in self.config.interfaces:
            if existing.lower() == name:
                return existing

        return None

    # ==================================================
    # SAVE CONFIGURATION
    # ==================================================

    def copy_running_to_startup(self):
        try:
            self.config.save_startup_config()

            return (
                "[OK] Building configuration...\n"
                "[OK] Configuration saved."
            )

        except (OSError, ValueError, TypeError) as error:
            return f"% Failed to save configuration: {error}"

    # ==================================================
    # SHOW RUNNING CONFIGURATION
    # ==================================================

    def show_ip_route(self):
        lines = [
            "Codes: C - Connected, S - Static, R - RIP",
            "",
            "Gateway of last resort is not set",
            "",
        ]

        connected = []

        for name, interface in self.config.interfaces.items():
            if not interface.get("enabled"):
                continue

            ip = interface.get("ip_address")
            mask = interface.get("subnet_mask")

            if not ip or not mask:
                continue

            try:
                network = ipaddress.IPv4Interface(
                    f"{ip}/{mask}"
                ).network
                connected.append((network, name, ip))
            except ValueError:
                continue

        for network, name, ip in connected:
            lines.append(
                f"C    {network} is directly connected, {name}"
            )
            lines.append(
                f"L    {ip}/32 is directly connected, {name}"
            )

        for route in self.config.static_routes:
            try:
                network = ipaddress.IPv4Network(
                    f"{route['network']}/{route['mask']}",
                    strict=False,
                )
                lines.append(
                    f"S    {network} [1/0] via {route['next_hop']}"
                )
            except (ValueError, KeyError, TypeError):
                continue

        rip_routes = []
        device = getattr(self, "device", None)
        engine = getattr(self, "network_engine", None)

        if device is not None and engine is not None:
            rip_routes = engine._rip_routes(device)

        for route in sorted(
            rip_routes,
            key=lambda item: (
                int(item["network"].network_address),
                item["network"].prefixlen,
            ),
        ):
            lines.append(
                f"R    {route['network']} "
                f"[{route['administrative_distance']}/{route['metric']}] "
                f"via {route['next_hop']}"
            )

        if not connected and not self.config.static_routes and not rip_routes:
            lines.append("% No routes in routing table")

        return "\n".join(lines)

    def show_running_config(self):
        lines = [
            f"hostname {self.config.hostname}",
            "!",
        ]

        if self.config.enable_secret:
            lines.append(
                "enable secret <configured>"
            )

        if self.config.default_gateway:
            lines.append(
                f"ip default-gateway {self.config.default_gateway}"
            )
        if self.config.domain_name:
            lines.append(f"ip domain-name {self.config.domain_name}")
        for username in self.config.local_users:
            lines.append(f"username {username} secret <configured>")
        if self.config.ssh_rsa_bits:
            lines.append(f"! Simulated RSA key: {self.config.ssh_rsa_bits} bits")

        for route in self.config.static_routes:
            lines.append(
                f"ip route {route['network']} "
                f"{route['mask']} {route['next_hop']}"
            )

        rip = getattr(self.config, "rip", {})
        if rip.get("enabled"):
            lines.extend(["!", "router rip", " version 2"])
            for network in rip.get("networks", []):
                lines.append(f" network {network}")
            if not rip.get("auto_summary", True):
                lines.append(" no auto-summary")

        for name, interface in self.config.interfaces.items():
            lines.extend([
                "!",
                f"interface {name}",
            ])

            if interface.get("description"):
                lines.append(
                    f" description {interface['description']}"
                )

            if interface.get("ip_address"):
                lines.append(
                    f" ip address {interface['ip_address']} "
                    f"{interface['subnet_mask']}"
                )

            if interface.get("switchport_mode") == "trunk":
                lines.append(" switchport mode trunk")
                allowed = interface.get("trunk_allowed_vlans", [])
                if allowed:
                    lines.append(
                        " switchport trunk allowed vlan "
                        + ",".join(str(v) for v in allowed)
                    )
            elif interface.get("switchport_mode") == "access":
                lines.append(" switchport mode access")
                access_vlan = interface.get("access_vlan", 1)
                if access_vlan != 1:
                    lines.append(f" switchport access vlan {access_vlan}")

            if interface.get("enabled"):
                lines.append(" no shutdown")
            else:
                lines.append(" shutdown")

        console = self.config.console

        lines.extend([
            "!",
            "line console 0",
        ])

        if console.get("password"):
            lines.append(" password <configured>")

        lines.append(
            " login" if console.get("login") else " no login"
        )

        vty = self.config.vty

        lines.extend([
            "!",
            "line vty 0 4",
        ])

        if vty.get("password"):
            lines.append(
                " password <configured>"
            )
        elif vty.get("secret_hash"):
            lines.append(" secret <encrypted>")

        if vty.get("login"):
            lines.append(" login local" if vty.get("login_local") else " login")
        else:
            lines.append(" no login")

        lines.append(
            f" transport input {vty.get('transport_input', 'telnet')}"
        )

        lines.append("!")

        return "\n".join(lines)

    def show_ip_ssh(self):
        if not self.config.ssh_enabled or not self.config.ssh_rsa_bits:
            return "% SSH is disabled (RSA keys are not generated)"
        return (
            "SSH Enabled - version 2.0 (simulated)\n"
            f"RSA key size: {self.config.ssh_rsa_bits} bits\n"
            "Authentication: local username/password"
        )

    def show_ssh(self):
        return "No active SSH sessions (educational simulation)"

    # ==================================================
    # SHOW STARTUP CONFIGURATION
    # ==================================================

    def show_startup_config(self):
        path = self.config.startup_path

        if not path.exists():
            return "% Startup configuration not found"

        try:
            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            lines = [
                f"hostname {data.get('hostname', self.config.hostname)}",
                "!",
            ]

            if data.get("enable_secret"):
                lines.append(
                    "enable secret <configured>"
                )

            gateway = data.get("default_gateway")

            if gateway:
                lines.append(
                    f"ip default-gateway {gateway}"
                )
            if data.get("domain_name"):
                lines.append(f"ip domain-name {data.get('domain_name')}")
            for username in data.get("local_users", {}):
                lines.append(f"username {username} secret <configured>")
            if data.get("ssh_rsa_bits"):
                lines.append(f"! Simulated RSA key: {data.get('ssh_rsa_bits')} bits")

            for route in data.get("static_routes", []):
                lines.append(
                    f"ip route {route['network']} "
                    f"{route['mask']} {route['next_hop']}"
                )

            for name, interface in data.get(
                "interfaces", {}
            ).items():

                lines.extend([
                    "!",
                    f"interface {name}",
                ])

                if interface.get("description"):
                    lines.append(
                        f" description {interface['description']}"
                    )

                if interface.get("ip_address"):
                    lines.append(
                        f" ip address {interface['ip_address']} "
                        f"{interface.get('subnet_mask')}"
                    )

                if interface.get("switchport_mode") == "trunk":
                    lines.append(" switchport mode trunk")
                    allowed = interface.get("trunk_allowed_vlans", [])
                    if allowed:
                        lines.append(
                            " switchport trunk allowed vlan "
                            + ",".join(str(v) for v in allowed)
                        )
                elif interface.get("switchport_mode") == "access":
                    lines.append(" switchport mode access")
                    access_vlan = interface.get("access_vlan", 1)
                    if access_vlan != 1:
                        lines.append(
                            f" switchport access vlan {access_vlan}"
                        )

                lines.append(
                    " no shutdown"
                    if interface.get("enabled")
                    else " shutdown"
                )

            console = data.get("console", {})

            lines.extend([
                "!",
                "line console 0",
            ])

            if console.get("password"):
                lines.append(
                    " password <configured>"
                )

            lines.append(
                " login" if console.get("login") else " no login"
            )

            vty = data.get("vty", {})

            lines.extend([
                "!",
                "line vty 0 4",
            ])

            if vty.get("password"):
                lines.append(" password <configured>")
            elif vty.get("secret_hash"):
                lines.append(" secret <encrypted>")

            if vty.get("login"):
                lines.append(" login local" if vty.get("login_local") else " login")
            else:
                lines.append(" no login")

            lines.append(
                f" transport input {vty.get('transport_input', 'telnet')}"
            )

            lines.append("!")

            return "\n".join(lines)

        except (OSError, ValueError, TypeError):
            return "% Could not read startup configuration"

    # ==================================================
    # SHOW IP INTERFACE BRIEF
    # ==================================================

    def show_ip_interface_brief(self):
        lines = [
            "Interface              IP-Address      Status"
        ]

        for name, interface in self.config.interfaces.items():
            ip = interface.get("ip_address") or "unassigned"

            status = (
                "up"
                if interface.get("enabled")
                else "administratively down"
            )

            lines.append(
                f"{name:<22} {ip:<15} {status}"
            )

        return "\n".join(lines)

    # ==================================================
    # VERSION
    # ==================================================

    def show_version(self):
        return (
            f"{self.config.hostname} NetLab-Simulator\n"
            f"Device type: {self.config.device_type}\n"
            "CLI Simulator"
        )

    # ==================================================
    # ARP TABLE
    # ==================================================

    def show_ip_arp(self):
        device = getattr(self, "device", None)
        if device is None:
            return "% Device is not available."

        cache = getattr(device, "arp_cache", {})
        if not isinstance(cache, dict) or not cache:
            return "No ARP entries found."

        lines = [
            "Protocol  Address          Hardware Addr      Type",
        ]

        for address, mac in sorted(
            cache.items(),
            key=lambda item: str(item[0]),
        ):
            lines.append(
                f"Internet  {address!s:<16} "
                f"{mac!s:<18} ARPA"
            )

        return "\\n".join(lines)

    def clear_arp_cache(self):
        device = getattr(self, "device", None)
        if device is None:
            return "% Device is not available."

        cache = getattr(device, "arp_cache", None)
        if not isinstance(cache, dict):
            return "% ARP cache is not available."

        count = len(cache)
        cache.clear()
        return f"ARP cache cleared. {count} entrie(s) deleted."

    # ==================================================
    # PING
    # ==================================================

    def ping(self, address):
        if not hasattr(self, "network_engine"):
            return "% Network engine is not available."

        try:
            result = self.network_engine.ping(
                self.device,
                address
            )

            results = result["results"]
            received = sum(1 for item in results if item["success"])
            lost = len(results) - received

            output = [
                f"Pinging {result['destination']} with 32 bytes:",
            ]

            for index, item in enumerate(results, 1):
                if item["success"]:
                    output.append(
                        f"Reply from {result['destination']}: "
                        f"bytes=32 time={item['time_ms']}ms "
                        f"TTL=128"
                    )
                else:
                    output.append("Request timed out.")

            output.extend([
                "",
                (
                    f"Packets: Sent = {len(results)}, "
                    f"Received = {received}, Lost = {lost}"
                ),
            ])

            return "\n".join(output)

        except ValueError as error:
            return f"% {error}"

    # ==================================================
    # CDP
    # ==================================================

    def show_cdp_neighbors(self, detail=False):
        if not getattr(self.config, "cdp_enabled", True):
            return "% CDP is disabled"

        if not hasattr(self, "device"):
            return "% Device is unavailable"

        connections = getattr(self.device, "connections", [])
        neighbors = []

        for connection in connections:
            if connection.source is self.device:
                neighbor = connection.target
            elif connection.target is self.device:
                neighbor = connection.source
            else:
                continue

            neighbor_config = getattr(neighbor, "cli_config", None)

            if neighbor_config is not None:
                if not getattr(neighbor_config, "cdp_enabled", True):
                    continue
                hostname = neighbor_config.hostname
            else:
                hostname = getattr(neighbor, "name", "Unknown")

            platform = getattr(neighbor, "device_type", "Unknown")
            neighbors.append((hostname, platform))

        if not neighbors:
            return "No CDP neighbors found."

        if detail:
            output = []
            for hostname, platform in neighbors:
                output.extend([
                    "----------------------------------------",
                    f"Device ID: {hostname}",
                    f"Platform: {platform}",
                    "Local Interface: Not available",
                    "Remote Port: Not available",
                ])
            return "\n".join(output)

        output = [
            "Device ID             Platform       Capability"
        ]

        for hostname, platform in neighbors:
            output.append(
                f"{hostname:<22}{platform:<15}Direct"
            )

        return "\n".join(output)

    def show_cdp_interface(self):
        if not getattr(self.config, "cdp_enabled", True):
            return "% CDP is disabled"

        lines = [
            "CDP is enabled.",
            f"Device: {self.config.hostname}",
            "",
            "Interfaces:",
        ]

        for name in self.config.interfaces:
            lines.append(f"  {name}: CDP enabled")

        return "\n".join(lines)

    # ==================================================
    # LLDP
    # ==================================================

    def show_lldp_neighbors(self, detail=False):
        if not getattr(self.config, "lldp_enabled", True):
            return "% LLDP is disabled"

        if not hasattr(self, "device"):
            return "% Device is unavailable"

        connections = getattr(self.device, "connections", [])
        neighbors = []

        for connection in connections:
            neighbor = connection.neighbor_for(self.device)

            if neighbor is None:
                continue

            local_port = connection.port_for(self.device)
            remote_port = connection.port_for(neighbor)

            if not local_port or not remote_port:
                continue

            # Local interface must receive LLDP.
            local_interface = self.config.interfaces.get(
                local_port, {}
            )

            if not local_interface.get("lldp_receive", True):
                continue

            # Remote device must transmit LLDP.
            neighbor_config = getattr(
                neighbor, "cli_config", None
            )

            if neighbor_config is not None:
                if not getattr(
                    neighbor_config, "lldp_enabled", True
                ):
                    continue

                remote_interface = neighbor_config.interfaces.get(
                    remote_port, {}
                )

                if not remote_interface.get(
                    "lldp_transmit", True
                ):
                    continue

                hostname = neighbor_config.hostname
            else:
                hostname = getattr(
                    neighbor, "name", "Unknown"
                )

            platform = getattr(
                neighbor, "device_type", "Unknown"
            )

            neighbors.append({
                "hostname": hostname,
                "platform": platform,
                "local_port": local_port,
                "remote_port": remote_port,
            })

        if not neighbors:
            return "No LLDP neighbors found."

        if detail:
            output = []

            for item in neighbors:
                output.extend([
                    "----------------------------------------",
                    f"Device ID: {item['hostname']}",
                    f"Platform: {item['platform']}",
                    f"Local Interface: {item['local_port']}",
                    f"Remote Port: {item['remote_port']}",
                ])

            return "\n".join(output)

        output = [
            "Device ID             Local Interface       Remote Port"
        ]

        for item in neighbors:
            output.append(
                f"{item['hostname']:<22}"
                f"{item['local_port']:<22}"
                f"{item['remote_port']}"
            )

        return "\n".join(output)

    def show_lldp_interface(self):
        if not getattr(self.config, "lldp_enabled", True):
            return "% LLDP is disabled"

        lines = [
            "LLDP is enabled.",
            f"Device: {self.config.hostname}",
            "",
            "Interface                 Transmit       Receive",
        ]

        for name, interface in self.config.interfaces.items():
            transmit = (
                "Enabled"
                if interface.get("lldp_transmit", True)
                else "Disabled"
            )
            receive = (
                "Enabled"
                if interface.get("lldp_receive", True)
                else "Disabled"
            )

            lines.append(f"{name:<26}{transmit:<15}{receive}")

        return "\n".join(lines)


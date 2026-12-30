import json
import re
from pathlib import Path

from src.security.passwords import hash_password, is_hashed


class DeviceConfig:
    def __init__(self, device_type, hostname):
        self.device_type = device_type
        self.hostname = hostname

        self.enable_secret = None
        self.mode = "user"
        self.current_interface = None
        self.current_vlan = None
        self.auth_return_mode = "privileged"
        self.default_gateway = None
        self.domain_name = None
        self.ssh_rsa_bits = 0
        self.ssh_enabled = False
        self.local_users = {}

        # Static routing table
        self.static_routes = []

        # RIP v2 configuration
        self.rip = {
            "enabled": False,
            "version": 2,
            "networks": [],
            "auto_summary": True,
        }

        self.console = {
            "password": None,
            "login": False,
            "login_local": False,
        }

        self.vty = {
            "password": None,
            "secret_hash": None,
            "login": False,
            "transport_input": "telnet",
            "login_local": False,
        }

        self.interfaces = {}
        self.vlans = {1: "default"}

        if device_type == "Router":
            interface_names = [
                "GigabitEthernet0/0",
                "GigabitEthernet0/1",
                "GigabitEthernet0/0/0",
                "GigabitEthernet0/0/1",
            ]

        elif device_type == "Switch":
            interface_names = [
                *(f"FastEthernet0/{i}" for i in range(1, 9)),
                "GigabitEthernet0/1",
                "GigabitEthernet0/2",
                "Vlan1",
            ]
        else:
            interface_names = ["Ethernet0"]

        for name in interface_names:
            self.interfaces[name] = {
                "ip_address": None,
                "subnet_mask": None,
                "mac_address": self._generate_mac(),
                "description": "",
                "enabled": False,
                "lldp_transmit": True,
                "lldp_receive": True,
                "switchport_mode": "access",
                "access_vlan": 1,
                "trunk_allowed_vlans": [],
            }

        safe_name = re.sub(
            r"[^A-Za-z0-9_.-]",
            "_",
            hostname
        )

        self.startup_path = (
            Path(__file__).resolve().parents[2]
            / "configs"
            / f"{device_type.lower()}_{safe_name}.json"
        )

        self.load_startup_config()

    @staticmethod
    def _generate_mac():
        import secrets
        octets = [0x02] + [secrets.randbelow(256) for _ in range(5)]
        return ":".join(f"{value:02x}" for value in octets)

    def to_dict(self):
        return {
            "device_type": self.device_type,
            "hostname": self.hostname,
            "enable_secret": self.enable_secret,
            "default_gateway": self.default_gateway,
            "domain_name": self.domain_name,
            "ssh_rsa_bits": self.ssh_rsa_bits,
            "ssh_enabled": self.ssh_enabled,
            "local_users": self.local_users,
            "static_routes": self.static_routes,
            "rip": self.rip,
            "console": self.console,
            "vty": self.vty,
            "interfaces": self.interfaces,
            "vlans": {str(k): v for k, v in self.vlans.items()},
        }

    def save_startup_config(self):
        self.startup_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_path = self.startup_path.with_suffix(".tmp")

        temp_path.write_text(
            json.dumps(self.to_dict(), indent=4),
            encoding="utf-8"
        )

        temp_path.replace(self.startup_path)

    def load_startup_config(self):
        if not self.startup_path.exists():
            return

        try:
            data = json.loads(
                self.startup_path.read_text(encoding="utf-8")
            )

            if data.get("device_type") != self.device_type:
                return

            self.hostname = data.get(
                "hostname",
                self.hostname
            )

            self.enable_secret = data.get("enable_secret")

            if self.enable_secret and not is_hashed(
                self.enable_secret
            ):
                self.enable_secret = hash_password(
                    self.enable_secret
                )

            self.default_gateway = data.get("default_gateway")
            self.domain_name = data.get("domain_name")
            self.ssh_rsa_bits = int(data.get("ssh_rsa_bits", 0) or 0)
            self.ssh_enabled = bool(data.get("ssh_enabled", False))
            saved_users = data.get("local_users", {})
            if isinstance(saved_users, dict):
                self.local_users = {
                    str(name): str(value)
                    for name, value in saved_users.items()
                    if name and value
                }

            # Load static routes without breaking old configs.
            saved_routes = data.get("static_routes", [])

            if isinstance(saved_routes, list):
                self.static_routes = [
                    route
                    for route in saved_routes
                    if (
                        isinstance(route, dict)
                        and all(
                            key in route
                            for key in (
                                "network",
                                "mask",
                                "next_hop",
                            )
                        )
                    )
                ]

            saved_rip = data.get("rip", {})
            if isinstance(saved_rip, dict):
                networks = saved_rip.get("networks", [])
                if isinstance(networks, list):
                    self.rip = {
                        "enabled": bool(saved_rip.get("enabled", False)),
                        "version": 2,
                        "networks": list(dict.fromkeys(
                            str(item) for item in networks
                        )),
                        "auto_summary": bool(
                            saved_rip.get("auto_summary", True)
                        ),
                    }

            self.console.update(data.get("console", {}))

            console_password = self.console.get("password")

            if console_password and not is_hashed(
                console_password
            ):
                self.console["password"] = hash_password(
                    console_password
                )

            self.vty.update(data.get("vty", {}))

            vty_password = self.vty.get("password")

            if vty_password and not is_hashed(vty_password):
                self.vty["password"] = hash_password(
                    vty_password
                )

            saved_vlans = data.get("vlans", {"1": "default"})
            if isinstance(saved_vlans, dict):
                self.vlans = {1: "default"}
                for vlan_id, vlan_name in saved_vlans.items():
                    try:
                        vlan_id = int(vlan_id)
                    except (TypeError, ValueError):
                        continue
                    if 1 <= vlan_id <= 4094 and isinstance(vlan_name, str):
                        self.vlans[vlan_id] = vlan_name

            saved_interfaces = data.get("interfaces", {})

            for name, saved in saved_interfaces.items():
                if name in self.interfaces and isinstance(
                    saved,
                    dict
                ):
                    self.interfaces[name].update({
                        key: saved.get(
                            key,
                            self.interfaces[name][key]
                        )
                        for key in (
                            "ip_address",
                            "subnet_mask",
                            "mac_address",
                            "description",
                            "enabled",
                            "lldp_transmit",
                            "lldp_receive",
                            "switchport_mode",
                            "access_vlan",
                            "trunk_allowed_vlans",
                        )
                    })

        except (OSError, ValueError, TypeError):
            return

    def get_prompt(self):
        if self.mode == "password":
            return "Password:"

        if self.mode == "user":
            return f"{self.hostname}>"

        if self.mode == "privileged":
            return f"{self.hostname}#"

        if self.mode == "config":
            return f"{self.hostname}(config)#"

        if self.mode == "router":
            return f"{self.hostname}(config-router)#"

        if self.mode == "interface":
            return f"{self.hostname}(config-if)#"
        if self.mode == "vlan":
            return f"{self.hostname}(config-vlan)#"

        if self.mode in ("vty", "console"):
            return f"{self.hostname}(config-line)#"

        return f"{self.hostname}>"
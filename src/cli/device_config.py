class DeviceConfig:
    def __init__(self, device_type, hostname):
        self.device_type = device_type
        self.hostname = hostname

        self.enable_secret = None
        self.mode = "user"
        self.current_interface = None
        self.auth_return_mode = "privileged"

        self.interfaces = {}

        if device_type == "Router":
            interface_names = [
                "GigabitEthernet0/0",
                "GigabitEthernet0/1",
                "GigabitEthernet0/0/0",
                "GigabitEthernet0/0/1",
            ]

        elif device_type == "Switch":
            interface_names = [
                f"FastEthernet0/{i}"
                for i in range(1, 9)
            ]
            interface_names += [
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
                "description": "",
                "enabled": False,
            }

    def get_prompt(self):
        if self.mode == "password":
            return "Password:"

        if self.mode == "user":
            return f"{self.hostname}>"

        if self.mode == "privileged":
            return f"{self.hostname}#"

        if self.mode == "config":
            return f"{self.hostname}(config)#"

        if self.mode == "interface":
            return f"{self.hostname}(config-if)#"

        return f"{self.hostname}>"
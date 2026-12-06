class DeviceConfig:
    def __init__(self, device_type, hostname):
        self.device_type = device_type
        self.hostname = hostname
        self.enable_secret = None
        self.mode = "user"

    def get_prompt(self):
        if self.mode == "user":
            return f"{self.hostname}>"

        if self.mode == "privileged":
            return f"{self.hostname}#"

        if self.mode == "config":
            return f"{self.hostname}(config)#"

        return f"{self.hostname}>"
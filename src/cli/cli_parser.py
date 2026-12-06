class CLIParser:
    def __init__(self, device_config):
        self.config = device_config

    def execute(self, command):
        command = command.strip()

        if not command:
            return ""

        parts = command.split()
        cmd = command.lower()

        # Help
        if cmd in ("?", "help"):
            return self.show_help()

        # Enable
        if cmd in ("enable", "en"):
            if self.config.mode == "user":
                self.config.mode = "privileged"
                return ""

            return "% Already in privileged mode"

        # Disable
        if cmd == "disable":
            if self.config.mode == "privileged":
                self.config.mode = "user"
                return ""

            return "% Invalid command"

        # Configure terminal
        if cmd in (
            "configure terminal",
            "conf t",
            "config t",
        ):
            if self.config.mode != "privileged":
                return "% Enter privileged mode first"

            self.config.mode = "config"
            return "Enter configuration commands, one per line. End with CNTL/Z."

        # End
        if cmd == "end":
            if self.config.mode == "config":
                self.config.mode = "privileged"
                return ""

            return "% Invalid command"

        # Exit
        if cmd == "exit":
            if self.config.mode == "config":
                self.config.mode = "privileged"
                return ""

            if self.config.mode == "privileged":
                self.config.mode = "user"
                return ""

            return "Closing terminal is not supported by this command."

        # Commands available in configuration mode
        if self.config.mode == "config":

            if parts[0].lower() == "hostname":
                if len(parts) < 2:
                    return "% Incomplete command"

                self.config.hostname = parts[1]
                return ""

            if cmd.startswith("enable secret "):
                secret = command[len("enable secret "):].strip()

                if not secret:
                    return "% Password cannot be empty"

                self.config.enable_secret = secret
                return ""

            if cmd == "enable secret":
                return "% Incomplete command"

            return "% Invalid configuration command"

        # Show commands
        if cmd in ("show running-config", "show run"):
            if self.config.mode == "user":
                return "% Privileged mode required"

            return self.show_running_config()

        if cmd in ("show version", "sh ver"):
            return self.show_version()

        if cmd == "show":
            return "% Incomplete command"

        return f"% Invalid input detected: {command}"

    def show_help(self):
        if self.config.mode == "user":
            return (
                "Available commands:\n"
                "  enable       Enter privileged mode\n"
                "  exit         Close CLI session\n"
                "  help         Show available commands\n"
            )

        if self.config.mode == "privileged":
            return (
                "Available commands:\n"
                "  configure terminal   Enter configuration mode\n"
                "  show running-config  Display configuration\n"
                "  show version         Display device information\n"
                "  disable              Return to user mode\n"
                "  exit                 Return to user mode\n"
            )

        return (
            "Configuration commands:\n"
            "  hostname NAME\n"
            "  enable secret PASSWORD\n"
            "  exit\n"
            "  end\n"
        )

    def show_running_config(self):
        secret_line = (
            "enable secret <configured>\n"
            if self.config.enable_secret
            else ""
        )

        return (
            "Building configuration...\n\n"
            "Current configuration:\n"
            "!\n"
            f"hostname {self.config.hostname}\n"
            "!\n"
            f"{secret_line}"
            "!\n"
            "end"
        )

    def show_version(self):
        return (
            f"NetLab-Simulator Virtual {self.config.device_type}\n"
            "Network Operating System Emulator\n"
            "Software version: 1.0\n"
            f"Device name: {self.config.hostname}\n"
            "System uptime: Not available\n"
        )
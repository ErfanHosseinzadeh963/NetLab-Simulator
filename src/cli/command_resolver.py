from typing import ClassVar


class CommandResolver:

    COMMANDS: ClassVar[dict] = {
        "user": [
            ("enable",),
            ("exit",),
            ("help",),
            ("show", "version"),
            ("show", "running-config"),
            ("show", "startup-config"),
            ("show", "interfaces"),
            ("show", "ip", "interface", "brief"),
        ],

        "privileged": [
            ("configure", "terminal"),
            ("disable",),
            ("exit",),
            ("ping",),
            ("copy", "running-config", "startup-config"),
            ("write", "memory"),
            ("show", "version"),
            ("show", "running-config"),
            ("show", "startup-config"),
            ("show", "interfaces"),
            ("show", "ip", "interface", "brief"),
        ],

        "config": [
            ("hostname",),
            ("enable", "secret"),
            ("interface",),
            ("ip", "default-gateway"),
            ("do", "show", "running-config"),
            ("do", "show", "ip", "interface", "brief"),
            ("do", "show", "interfaces"),
            ("do", "ping"),
            ("exit",),
            ("end",),
        ],

        "interface": [
            ("description",),
            ("shutdown",),
            ("no", "shutdown"),
            ("ip", "address"),
            ("switchport", "mode", "access"),
            ("switchport", "mode", "trunk"),
            ("switchport", "access", "vlan"),
            ("no", "ip", "address"),
            ("exit",),
            ("end",),
        ],
    }

    def __init__(self, mode="user"):
        self.mode = mode

    def set_mode(self, mode):
        self.mode = mode

    def resolve(self, command):
        command = command.strip()

        if not command:
            return ""

        tokens = command.lower().split()
        commands = self.COMMANDS.get(self.mode, [])

        if not commands:
            return command

        candidates = []

        for syntax in commands:
            if len(tokens) > len(syntax):
                continue

            matched = True

            for index, token in enumerate(tokens):
                if not syntax[index].startswith(token):
                    matched = False
                    break

            if matched:
                candidates.append(syntax)

        if not candidates:
            return command

        # Find the common recognized prefix.
        common = []

        for index in range(min(len(tokens), min(map(len, candidates)))):
            words = {syntax[index] for syntax in candidates}

            if len(words) == 1:
                common.append(words.pop())
            else:
                possible = [
                    word for word in words
                    if word.startswith(tokens[index])
                ]

                if len(possible) != 1:
                    return "% Ambiguous command"

                common.append(possible[0])

        # Preserve arguments that come after a complete command.
        if len(tokens) > len(common):
            return command

        return " ".join(common)

from typing import ClassVar


class CommandResolver:
    """Context-aware Cisco-style command abbreviation resolver."""

    COMMANDS: ClassVar[dict] = {
        "user": [
            ("enable",), ("exit",), ("help",),
            ("show", "version"),
        ],
        "privileged": [
            ("configure", "terminal"), ("disable",), ("exit",),
            ("end",), ("help",), ("ping", "*"),
            ("copy", "running-config", "startup-config"),
            ("write",), ("write", "memory"),
            ("show", "version"),
            ("show", "running-config"),
            ("show", "startup-config"),
            ("show", "interfaces"),
            ("show", "interfaces", "trunk"),
            ("show", "ip", "interface", "brief"),
            ("show", "ip", "route"),
            ("show", "ip", "ssh"),
            ("show", "ssh"),
            ("show", "cdp", "neighbors"),
            ("show", "cdp", "neighbors", "detail"),
            ("show", "cdp", "interface"),
            ("show", "lldp", "neighbors"),
            ("show", "lldp", "neighbors", "detail"),
            ("show", "lldp", "interface"),
            ("show", "vlan", "brief"),
            ("show", "mac", "address-table"),
            ("show", "spanning-tree"),
            ("telnet", "*"), ("ssh", "*"),
            ("show", "ip", "protocols"),
        ],
        "config": [
            ("router", "rip"),
            ("no", "router", "rip"),
            ("do", "show", "ip", "protocols"),
            ("hostname", "*"),
            ("vlan", "*"),
            ("no", "vlan", "*"),
            ("enable", "secret", "*"), ("secret", "*"),
            ("username", "*"),
            ("no", "username", "*"),
            ("no", "enable", "secret"),
            ("ip", "domain-name", "*"),
            ("ip", "route", "*"),
            ("no", "ip", "route", "*"),
            ("ip", "default-gateway", "*"),
            ("crypto", "key", "generate", "rsa"),
            ("crypto", "key", "generate", "rsa", "modulus", "*"),
            ("line", "vty", "*"), ("line", "console", "*"),
            ("interface", "*"),
            ("cdp", "run"), ("no", "cdp", "run"),
            ("lldp", "run"), ("no", "lldp", "run"),
            ("exit",), ("end",), ("help",),
            ("do", "show", "version"),
            ("do", "show", "running-config"),
            ("do", "show", "startup-config"),
            ("do", "show", "ip", "interface", "brief"),
            ("do", "show", "ip", "route"),
            ("do", "show", "ip", "ssh"),
            ("do", "show", "cdp", "neighbors"),
            ("do", "show", "lldp", "neighbors"),
            ("do", "ping", "*"),
        ],
        "router": [
            ("version", "2"),
            ("network", "*"),
            ("no", "network", "*"),
            ("no", "auto-summary"),
            ("auto-summary",),
            ("exit",), ("end",), ("help",),
        ],
        "vlan": [
            ("name", "*"), ("exit",), ("end",), ("help",),
        ],
        "interface": [
            ("shutdown",), ("no", "shutdown"),
            ("description", "*"),
            ("ip", "address", "*"), ("no", "ip", "address"),
            ("cdp", "enable"), ("no", "cdp", "enable"),
            ("lldp", "transmit"), ("no", "lldp", "transmit"),
            ("lldp", "receive"), ("no", "lldp", "receive"),
            ("switchport", "*"),
            ("exit",), ("end",), ("help",),
        ],
        "vty": [
            ("password", "*"), ("secret", "*"),
            ("no", "secret"), ("login",), ("login", "local"),
            ("no", "login"), ("transport", "input", "*"),
            ("no", "transport"), ("exit",), ("end",), ("help",),
        ],
        "console": [
            ("password", "*"), ("login",), ("login", "local"),
            ("no", "login"), ("no", "login", "local"),
            ("exit",), ("end",), ("help",),
        ],
    }

    @classmethod
    def resolve(cls, parts, mode):
        if not parts or parts[0] == "?":
            return parts, None

        tokens = list(parts)
        commands = cls.COMMANDS.get(mode, [])
        candidates = commands
        resolved = []

        for index, token in enumerate(tokens):
            token_lower = token.lower()
            keywords = set()
            wildcard = False

            for command in candidates:
                if len(command) <= index:
                    continue
                previous_matches = all(
                    command[i] == "*" or command[i] == resolved[i]
                    for i in range(index)
                )
                if not previous_matches:
                    continue

                word = command[index]
                if word == "*":
                    wildcard = True
                elif word.startswith(token_lower):
                    keywords.add(word)

            if wildcard:
                resolved.extend(tokens[index:])
                return resolved, None

            if not keywords:
                return tokens, None

            if token_lower in keywords:
                selected = token_lower
            elif len(keywords) == 1:
                selected = next(iter(keywords))
            else:
                return None, "% Ambiguous command"

            resolved.append(selected)
            candidates = [
                command for command in candidates
                if len(command) > index
                and (
                    command[index] == "*"
                    or command[index] == selected
                )
            ]

        return resolved, None

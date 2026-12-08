from collections import deque
from ipaddress import IPv4Address, IPv4Interface


class NetworkEngine:
    """Topology-based ICMP simulation for PCs, switches and routers."""

    def _get_ip_configs(self, device):
        configs = []

        # PC configuration
        if device.device_type == "PC":
            network = getattr(device, "network_config", {})

            ip = network.get("ip_address") or device.ip_address
            mask = network.get("subnet_mask") or device.subnet_mask

            if ip and mask:
                try:
                    configs.append(IPv4Interface(f"{ip}/{mask}"))
                except ValueError:
                    pass

            return configs

        # Router and Switch CLI interfaces
        cli_config = getattr(device, "cli_config", None)

        if cli_config is None:
            return configs

        for name, interface in cli_config.interfaces.items():
            ip = interface.get("ip_address")
            mask = interface.get("subnet_mask")

            if not ip or not mask or not interface.get("enabled"):
                continue

            try:
                configs.append(IPv4Interface(f"{ip}/{mask}"))
            except ValueError:
                continue

        return configs

    def _find_path(self, source, destination):
        queue = deque([[source]])
        visited = {source}

        while queue:
            path = queue.popleft()
            current = path[-1]

            if current is destination:
                return path

            for connection in current.connections:
                neighbor = (
                    connection.target
                    if connection.source is current
                    else connection.source
                )

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                visited.add(neighbor)
                queue.append(path + [neighbor])

        return None

    def _find_source_interface(self, source, destination_ip):
        for interface in self._get_ip_configs(source):
            if destination_ip in interface.network:
                return interface

        raise ValueError(
            "Destination is outside the connected subnet. "
            "Gateway-based routing is not implemented yet."
        )

    def _find_destination(self, source, destination_ip):
        queue = deque([source])
        visited = {source}

        while queue:
            current = queue.popleft()

            for interface in self._get_ip_configs(current):
                if str(interface.ip) == str(destination_ip):
                    if current is not source:
                        return current

            for connection in current.connections:
                neighbor = (
                    connection.target
                    if connection.source is current
                    else connection.source
                )

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                visited.add(neighbor)
                queue.append(neighbor)

        return None

    def ping(self, source, destination_ip, count=4):
        try:
            destination_ip = IPv4Address(destination_ip)
        except ValueError:
            raise ValueError("Invalid destination IPv4 address.")

        source_interfaces = self._get_ip_configs(source)

        if not source_interfaces:
            raise ValueError(
                f"{source.name} has no active IP interface."
            )

        for interface in source_interfaces:
            if interface.ip == destination_ip:
                return {
                    "destination": str(destination_ip),
                    "results": [
                        {"success": True, "time_ms": 0.01}
                        for _ in range(count)
                    ],
                }

        source_interface = self._find_source_interface(
            source,
            destination_ip
        )

        destination = self._find_destination(
            source,
            destination_ip
        )

        if destination is None:
            raise ValueError("Destination host is unreachable.")

        path = self._find_path(source, destination)

        if not path:
            raise ValueError("No network path to destination.")

        results = []

        for sequence in range(1, count + 1):
            request = {
                "protocol": "ICMP",
                "type": "echo-request",
                "source_ip": str(source_interface.ip),
                "destination_ip": str(destination_ip),
                "sequence": sequence,
                "payload": b"NetLab-Simulator ICMP Echo Request",
            }

            destination.last_received_packet = request
            destination.received_packets += 1

            for hop in path[1:-1]:
                hop.last_forwarded_packet = request

            reply = {
                "protocol": "ICMP",
                "type": "echo-reply",
                "source_ip": str(destination_ip),
                "destination_ip": str(source_interface.ip),
                "sequence": sequence,
                "payload": request["payload"],
            }

            destination.last_forwarded_packet = reply
            destination.sent_packets += 1

            for hop in reversed(path[1:-1]):
                hop.last_forwarded_packet = reply

            source.last_received_packet = reply
            source.received_packets += 1

            results.append({
                "success": True,
                "time_ms": 0.1,
            })

        return {
            "destination": str(destination_ip),
            "results": results,
        }
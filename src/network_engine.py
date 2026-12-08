from collections import deque
from ipaddress import IPv4Address, IPv4Interface


class NetworkEngine:
    """Basic ICMP simulation for directly connected PCs and switches."""

    def _get_ip_config(self, device):
        config = getattr(device, "network_config", {})

        ip = config.get("ip_address") or getattr(device, "ip_address", "")
        mask = config.get("subnet_mask") or getattr(device, "subnet_mask", "")

        if not ip or not mask:
            raise ValueError(f"{device.name} has no IP configuration.")

        try:
            interface = IPv4Interface(f"{ip}/{mask}")
        except ValueError:
            raise ValueError(f"{device.name} has an invalid IP configuration.")

        return interface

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

                # Only PCs and switches are supported in this phase.
                if neighbor is not destination and neighbor.device_type != "Switch":
                    continue

                if neighbor is destination and neighbor.device_type != "PC":
                    continue

                visited.add(neighbor)
                queue.append(path + [neighbor])

        return None

    def ping(self, source, destination_ip, count=4):
        if source.device_type != "PC":
            raise ValueError("Ping must be started from a PC.")

        try:
            destination_ip = str(IPv4Address(destination_ip))
        except ValueError:
            raise ValueError("Invalid destination IPv4 address.")

        source_interface = self._get_ip_config(source)

        if destination_ip == str(source_interface.ip):
            return {
                "destination": destination_ip,
                "results": [
                    {"success": True, "time_ms": 0.01}
                    for _ in range(count)
                ],
            }

        if IPv4Address(destination_ip) not in source_interface.network:
            raise ValueError(
                "Destination is outside the local subnet. "
                "Router support is not implemented yet."
            )

        destination = None

        # Find a reachable PC with the requested IP.
        queue = deque([source])
        visited = {source}

        while queue:
            current = queue.popleft()

            if current.device_type == "PC" and current is not source:
                try:
                    current_interface = self._get_ip_config(current)
                    if str(current_interface.ip) == destination_ip:
                        destination = current
                        break
                except ValueError:
                    pass

            for connection in current.connections:
                neighbor = (
                    connection.target
                    if connection.source is current
                    else connection.source
                )

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch"):
                    continue

                visited.add(neighbor)
                queue.append(neighbor)

        if destination is None:
            raise ValueError("Destination host is unreachable.")

        destination_interface = self._get_ip_config(destination)

        if destination_interface.network != source_interface.network:
            raise ValueError("Source and destination are not in the same subnet.")

        path = self._find_path(source, destination)

        if not path:
            raise ValueError("No network path to destination.")

        results = []

        for sequence in range(1, count + 1):
            request = {
                "protocol": "ICMP",
                "type": "echo-request",
                "source_ip": str(source_interface.ip),
                "destination_ip": destination_ip,
                "sequence": sequence,
                "payload": b"NetLab-Simulator ICMP Echo Request",
            }

            reply = None

            # Forward the request through the switches.
            for hop in path[1:-1]:
                hop.last_forwarded_packet = request

            reply = destination.receive_packet(request)

            if reply:
                # Return the reply through the same path.
                for hop in reversed(path[1:-1]):
                    hop.last_forwarded_packet = reply

                received = source.receive_packet(reply)
                results.append({
                    "success": bool(received),
                    "time_ms": 0.1,
                })
            else:
                results.append({
                    "success": False,
                    "time_ms": None,
                })

        return {
            "destination": destination_ip,
            "results": results,
        }
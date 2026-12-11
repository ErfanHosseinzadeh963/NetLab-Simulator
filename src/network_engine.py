from collections import deque
from ipaddress import IPv4Address, IPv4Interface


class NetworkEngine:

    def _get_ip_configs(self, device):
        configs = []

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

        cli = getattr(device, "cli_config", None)

        if cli:
            for interface in cli.interfaces.values():
                ip = interface.get("ip_address")
                mask = interface.get("subnet_mask")

                if not ip or not mask or not interface.get("enabled"):
                    continue

                try:
                    configs.append(IPv4Interface(f"{ip}/{mask}"))
                except ValueError:
                    pass

        return configs

    def _get_gateway(self, device):
        if device.device_type == "PC":
            return device.network_config.get("gateway")

        cli = getattr(device, "cli_config", None)

        if cli:
            return cli.default_gateway

        return None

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

    def _find_device(self, source, destination_ip):
        queue = deque([source])
        visited = {source}

        while queue:
            current = queue.popleft()

            for interface in self._get_ip_configs(current):
                if interface.ip == destination_ip and current is not source:
                    return current

            for connection in current.connections:
                neighbor = (
                    connection.target
                    if connection.source is current
                    else connection.source
                )

                if (
                    neighbor not in visited
                    and neighbor.device_type in ("PC", "Switch", "Router")
                ):
                    visited.add(neighbor)
                    queue.append(neighbor)

        return None

    def _check_routing(self, source, destination, source_ip, destination_ip):
        path = self._find_path(source, destination)

        if not path:
            raise ValueError("No network path to destination.")

        routers = [
            device for device in path
            if device.device_type == "Router"
        ]

        if not routers:
            raise ValueError("No router found on the network path.")

        if len(routers) > 1:
            raise ValueError("Multiple-router routing is not supported yet.")

        router = routers[0]
        router_interfaces = self._get_ip_configs(router)

        source_network = source_ip.network
        destination_network = destination_ip.network

        router_source = next(
            (
                interface for interface in router_interfaces
                if interface.network == source_network
            ),
            None
        )

        router_destination = next(
            (
                interface for interface in router_interfaces
                if interface.network == destination_network
            ),
            None
        )

        if not router_source or not router_destination:
            raise ValueError(
                "Router does not have active interfaces "
                "for both networks."
            )

        if source.device_type != "Router":
            gateway = self._get_gateway(source)

            if not gateway:
                raise ValueError("Default gateway is not configured.")

            if str(router_source.ip) != gateway:
                raise ValueError("Incorrect default gateway.")

        return path

    def ping(self, source, destination_ip, count=4):
        try:
            destination_ip = IPv4Address(destination_ip)
        except ValueError:
            raise ValueError("Invalid destination IPv4 address.")

        source_interfaces = self._get_ip_configs(source)

        if not source_interfaces:
            raise ValueError("Source device has no active IP interface.")

        for interface in source_interfaces:
            if interface.ip == destination_ip:
                return {
                    "destination": str(destination_ip),
                    "results": [
                        {"success": True, "time_ms": 0.01}
                        for _ in range(count)
                    ],
                }

        destination = self._find_device(source, destination_ip)

        if destination is None:
            raise ValueError("Destination host is unreachable.")

        destination_interfaces = self._get_ip_configs(destination)

        destination_interface = next(
            (
                interface for interface in destination_interfaces
                if interface.ip == destination_ip
            ),
            None
        )

        if destination_interface is None:
            raise ValueError("Destination has no active IP interface.")

        source_interface = next(
            (
                interface for interface in source_interfaces
                if destination_ip in interface.network
            ),
            None
        )

        # Direct communication inside the same subnet
        if source_interface:
            path = self._find_path(source, destination)

            if not path:
                raise ValueError("No network path to destination.")

        else:
            # Find source interface connected to the router
            path = self._check_routing(
                source,
                destination,
                source_interfaces[0],
                destination_interface
            )

            source_interface = next(
                (
                    interface for interface in source_interfaces
                    if any(
                        router_interface.network == interface.network
                        for router_interface in self._get_ip_configs(
                            next(
                                device for device in path
                                if device.device_type == "Router"
                            )
                        )
                    )
                ),
                None
            )

            if source_interface is None:
                raise ValueError("No valid source interface for routing.")

        results = []

        for sequence in range(1, count + 1):
            packet = {
                "protocol": "ICMP",
                "type": "echo-request",
                "source_ip": str(source_interface.ip),
                "destination_ip": str(destination_ip),
                "sequence": sequence,
            }

            destination.last_received_packet = packet
            destination.received_packets += 1

            for hop in path[1:-1]:
                hop.last_forwarded_packet = packet

            reply = {
                "protocol": "ICMP",
                "type": "echo-reply",
                "source_ip": str(destination_ip),
                "destination_ip": str(source_interface.ip),
                "sequence": sequence,
            }

            source.last_received_packet = reply
            source.received_packets += 1

            results.append({
                "success": True,
                "time_ms": 1.0,
            })

        return {
            "destination": str(destination_ip),
            "results": results,
        }
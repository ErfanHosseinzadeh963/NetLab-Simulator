from collections import deque
from ipaddress import IPv4Address, IPv4Interface, IPv4Network


class NetworkEngine:
    MAX_HOPS = 16

    def _get_ip_configs(self, device):
        configs = []

        if device.device_type == "PC":
            network = getattr(device, "network_config", {})
            ip = network.get("ip_address") or getattr(
                device, "ip_address", None
            )
            mask = network.get("subnet_mask") or getattr(
                device, "subnet_mask", None
            )

            if ip and mask:
                try:
                    configs.append(IPv4Interface(f"{ip}/{mask}"))
                except ValueError:
                    pass

            return configs

        cli = getattr(device, "cli_config", None)
        if not cli:
            return configs

        for data in cli.interfaces.values():
            ip = data.get("ip_address")
            mask = data.get("subnet_mask")

            if not ip or not mask or not data.get("enabled"):
                continue

            try:
                configs.append(IPv4Interface(f"{ip}/{mask}"))
            except ValueError:
                continue

        return configs

    def _get_gateway(self, device):
        if device.device_type == "PC":
            return getattr(device, "network_config", {}).get("gateway")

        cli = getattr(device, "cli_config", None)
        return cli.default_gateway if cli else None

    @staticmethod
    def _neighbor(connection, device):
        return connection.neighbor_for(device)

    def _find_l2_target(self, start, target_ip, egress_interface=None):
        """Find a target through switches without crossing another router."""
        queue = deque([(start, [start])])
        visited = {start}

        while queue:
            current, path = queue.popleft()

            for connection in current.connections:
                if current is start and egress_interface:
                    port = connection.port_for(current)
                    if port and port != egress_interface:
                        continue

                neighbor = self._neighbor(connection, current)

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                new_path = path + [neighbor]

                for interface in self._get_ip_configs(neighbor):
                    if interface.ip == target_ip:
                        return new_path

                if neighbor.device_type == "Switch":
                    visited.add(neighbor)
                    queue.append((neighbor, new_path))

        return None

    def _find_device(self, source, destination_ip):
        """Locate a configured IP in the physical topology."""
        queue = deque([source])
        visited = {source}

        while queue:
            current = queue.popleft()

            if current is not source:
                for interface in self._get_ip_configs(current):
                    if interface.ip == destination_ip:
                        return current

            for connection in current.connections:
                neighbor = self._neighbor(connection, current)

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                visited.add(neighbor)
                queue.append(neighbor)

        return None

    def _connected_route(self, router, destination_ip):
        for interface in self._get_ip_configs(router):
            if destination_ip in interface.network:
                return {
                    "type": "connected",
                    "network": interface.network,
                    "interface": interface,
                    "next_hop": None,
                }

        return None

    def _best_route(self, router, destination_ip):
        """Return the longest-prefix matching connected or static route."""
        candidates = []

        for interface in self._get_ip_configs(router):
            if destination_ip in interface.network:
                candidates.append({
                    "type": "connected",
                    "network": interface.network,
                    "interface": interface,
                    "next_hop": None,
                })

        cli = getattr(router, "cli_config", None)

        if cli:
            for route in cli.static_routes:
                try:
                    network = IPv4Network(
                        f"{route['network']}/{route['mask']}",
                        strict=False,
                    )
                    next_hop = IPv4Address(route["next_hop"])
                except (ValueError, KeyError, TypeError):
                    continue

                if destination_ip not in network:
                    continue

                egress = next(
                    (
                        interface
                        for interface in self._get_ip_configs(router)
                        if next_hop in interface.network
                    ),
                    None,
                )

                if egress is None:
                    continue

                candidates.append({
                    "type": "static",
                    "network": network,
                    "interface": egress,
                    "next_hop": next_hop,
                })

        if not candidates:
            return None

        return max(
            candidates,
            key=lambda item: item["network"].prefixlen,
        )

    def _route_from_router(self, router, destination_ip, visited):
        if router in visited:
            raise ValueError("Routing loop detected.")

        if len(visited) >= self.MAX_HOPS:
            raise ValueError("Maximum routing hop count exceeded.")

        visited = set(visited)
        visited.add(router)

        # A router can be the destination through one of its own interfaces.
        if any(
            interface.ip == destination_ip
            for interface in self._get_ip_configs(router)
        ):
            return [router]

        route = self._best_route(router, destination_ip)

        if route is None:
            raise ValueError(
                f"No route to {destination_ip} on {router.name}."
            )

        interface_name = None

        cli = getattr(router, "cli_config", None)
        if cli:
            for name, data in cli.interfaces.items():
                if (
                    data.get("ip_address") == str(route["interface"].ip)
                    and data.get("subnet_mask")
                ):
                    interface_name = name
                    break

        if route["type"] == "connected":
            path = self._find_l2_target(
                router,
                destination_ip,
                interface_name,
            )

            if path is None:
                raise ValueError(
                    f"Destination {destination_ip} is not reachable "
                    f"on {router.name}'s connected network."
                )

            return path

        next_hop = route["next_hop"]
        path = self._find_l2_target(
            router,
            next_hop,
            interface_name,
        )

        if not path:
            raise ValueError(
                f"Next-hop {next_hop} is not reachable from {router.name}."
            )

        next_router = path[-1]

        if next_router.device_type != "Router":
            raise ValueError(
                f"Next-hop {next_hop} is not a router."
            )

        remaining = self._route_from_router(
            next_router,
            destination_ip,
            visited,
        )

        return path + remaining[1:]

    def _build_path(self, source, destination_ip, source_interface):
        if destination_ip in source_interface.network:
            path = self._find_l2_target(source, destination_ip)
            if path is None:
                raise ValueError("No direct network path to destination.")
            return path

        if source.device_type == "Router":
            return self._route_from_router(
                source,
                destination_ip,
                set(),
            )

        gateway = self._get_gateway(source)

        if not gateway:
            raise ValueError("Default gateway is not configured.")

        try:
            gateway_ip = IPv4Address(gateway)
        except ValueError:
            raise ValueError("Invalid default gateway.")

        if gateway_ip not in source_interface.network:
            raise ValueError("Default gateway is outside the source subnet.")

        first_hop = self._find_l2_target(source, gateway_ip)

        if not first_hop:
            raise ValueError("Default gateway is not reachable.")

        router = first_hop[-1]

        if router.device_type != "Router":
            raise ValueError("Default gateway does not belong to a router.")

        router_interface = next(
            (
                interface
                for interface in self._get_ip_configs(router)
                if interface.ip == gateway_ip
            ),
            None,
        )

        if router_interface is None:
            raise ValueError("Gateway interface is not active.")

        remaining = self._route_from_router(
            router,
            destination_ip,
            set(),
        )

        return first_hop + remaining[1:]

    def ping(self, source, destination_ip, count=4):
        try:
            destination_ip = IPv4Address(destination_ip)
        except ValueError:
            raise ValueError("Invalid destination IPv4 address.")

        if count < 1:
            raise ValueError("Ping count must be at least 1.")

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

        destination_interface = next(
            (
                interface
                for interface in self._get_ip_configs(destination)
                if interface.ip == destination_ip
            ),
            None,
        )

        if destination_interface is None:
            raise ValueError("Destination has no active IP interface.")

        source_interface = next(
            (
                interface
                for interface in source_interfaces
                if destination_ip in interface.network
            ),
            None,
        )

        if source_interface is None:
            gateway = self._get_gateway(source)

            if source.device_type != "Router":
                if not gateway:
                    raise ValueError("Default gateway is not configured.")

                try:
                    gateway_ip = IPv4Address(gateway)
                except ValueError:
                    raise ValueError("Invalid default gateway.")

                source_interface = next(
                    (
                        interface
                        for interface in source_interfaces
                        if gateway_ip in interface.network
                    ),
                    None,
                )

                if source_interface is None:
                    raise ValueError(
                        "No source interface can reach the default gateway."
                    )
            else:
                source_interface = source_interfaces[0]

        path = self._build_path(
            source,
            destination_ip,
            source_interface,
        )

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
